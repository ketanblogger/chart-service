"""Credit the wallet when a paid order has run out of ways to deliver itself.

THE SAFETY NET BEHIND EVERY OTHER FIX IN THIS AREA. Two customers have paid and received nothing: a
numerology order retried five times on 5 November for an argument no retry could supply, and a Kundali
report retried six times on 6 December because the birth date fell inside the current calendar month.
Both were found by eye. Neither got their money back automatically.

So when an order cannot be delivered, the money goes back to the customer as wallet balance without
anybody noticing first. The refund to the original card or UPI stays available on request - that is
what the wallet terms promise - but the default is that nobody is left out of pocket while a human
works out what happened.

ONE CREDIT PER ORDER, AND THE LEDGER ENFORCES IT RATHER THAN THIS MODULE. `refund_to_wallet` keys the
entry `refund-wallet:<order id>` and `wallet.credit` answers None for a key it has already seen, so a
replay is a no-op and - the part that matters for a customer's inbox - the e-mail is sent only on the
call that actually moved money. This runs every fifteen minutes; without that property it would be a
machine for sending the same apology ninety-six times a day.

WHY TWO CLOCKS. A failure that no retry can fix gets a GRACE PERIOD, because the customer may simply
have mistyped their birth date and the kind thing is to let them correct it and get the report they
wanted rather than a balance they did not ask for. A failure that exhausted its retries is settled at
once: the machinery has already tried everything it has.
"""
from __future__ import annotations

import logging
import time

from app.admin import orders as admin_orders

from . import service, store, wallet, wallet_credits

log = logging.getLogger(__name__)

GRACE_SECONDS = 24 * 3600        # an input error the customer has not corrected within a day
_LOOK_BACK_SECONDS = 30 * 24 * 3600   # far enough back to catch anything; the ledger key stops repeats

# WHAT THE CUSTOMER IS TOLD, in the language they bought in. It names the amount, says where it is,
# and says how to get it back on the card instead - a credit the customer cannot convert is not a
# refund, and the terms already promise the choice.
_MAIL = {
    "en": ("₹{rupees} is back in your RashiKundli wallet",
           "We could not deliver the report you paid for, and we are sorry.\n\n"
           "₹{rupees} has been put into your RashiKundli wallet. You can spend it on any report, "
           "or on questions to the AI astrologer, whenever you like - it does not expire.\n\n"
           "If you would rather have the money back on the card or UPI you paid with, reply to this "
           "e-mail and we will arrange it.\n\n"
           "Order: {order_id}\n"),
    "hi": ("आपके RashiKundli वॉलेट में ₹{rupees} वापस आ गए हैं",
           "हम वह रिपोर्ट नहीं भेज सके जिसके लिए आपने पैसे दिए थे। हमें खेद है।\n\n"
           "₹{rupees} आपके RashiKundli वॉलेट में डाल दिए गए हैं। इनसे आप कभी भी कोई भी रिपोर्ट "
           "या AI ज्योतिषी से सवाल ले सकते हैं - यह राशि कभी समाप्त नहीं होती।\n\n"
           "अगर आप यह पैसा उसी कार्ड या UPI पर वापस चाहते हैं, तो इस ई-मेल का जवाब दें।\n\n"
           "ऑर्डर: {order_id}\n"),
    "mr": ("तुमच्या RashiKundli वॉलेटमध्ये ₹{rupees} परत आले आहेत",
           "तुम्ही पैसे दिलेला अहवाल आम्ही पाठवू शकलो नाही, याबद्दल दिलगीर आहोत.\n\n"
           "₹{rupees} तुमच्या RashiKundli वॉलेटमध्ये जमा केले आहेत. त्यातून तुम्ही केव्हाही कोनताही अहवाल "
           "किंवा AI ज्योतिषाला प्रश्न घेऊ शकता - ही रक्कम कधीही संपत नाही.\n\n"
           "तुम्हाला हे पैसे त्याच कार्ड किंवा UPI वर परत हवे असल्यास, या ई-मेलला उत्तर द्या.\n\n"
           "ऑर्डर: {order_id}\n"),
}


def is_unfulfillable(order: dict, now: float) -> bool:
    """Whether this paid order has run out of ways to deliver itself.

    Reads `service.needs_work` for the retry half rather than restating it: that function's docstring
    says the retry rule lives there once, and this module asking the same question a second way is
    exactly how the two would come to disagree.
    """
    if order.get("status") != "paid" or order.get("fulfilment") == "ready":
        return False
    if order.get("fulfilment") != "failed":
        return False          # still pending or generating: it has not finished trying
    if service.needs_work(order):
        return False          # a retry is still due
    if not order.get("retryable", 1):
        # An input error. The customer may simply have mistyped their birth date, and the report they
        # wanted is better than a balance they did not ask for - so they get a day to correct it.
        failed_at = float(order.get("updated_at") or 0)
        return (now - failed_at) >= GRACE_SECONDS
    return True               # retries exhausted; the machinery has tried everything it has


def settle(order: dict, *, now: float | None = None, deliver=None) -> wallet.Entry | None:
    """Credit the full amount paid, once, and tell the customer. None if it was already credited."""
    now = now or time.time()
    paise = int(order.get("amount_paise") or 0)
    if paise <= 0 or not (order.get("email") or "").strip():
        # No address means no wallet to credit and nobody to write to - this one needs a human and the
        # alert below is the only honest outcome.
        log.error("PAID order %s cannot be settled automatically (amount=%s, e-mail present=%s)",
                  order.get("id"), paise, bool(order.get("email")))
        _raise_ticket(order, "could not be refunded automatically")
        return None
    reason = f"could not be delivered: {(order.get('error') or 'fulfilment failed')[:120]}"
    entry = wallet_credits.refund_to_wallet(order, paise, reason, now=now)
    if entry is None:
        return None           # already credited; the customer has already had the e-mail
    _tell_the_customer(order, paise, deliver=deliver)
    _tell_the_proprietor(order, paise)
    _raise_ticket(order, "refunded to wallet after fulfilment gave up")
    return entry


def _raise_ticket(order: dict, what: str) -> None:
    """Open the ticket this order needs, once, whatever happens to the money.

    A REFUND IS NOT AN ANSWER. The customer paid for a reading and has not got one; giving the money
    back is the least we owe them, not the end of it - somebody still has to find out why and tell
    them. So the ticket is raised on BOTH paths: the one where the wallet was credited and the one
    where it could not be, which is the case that most needs a person.

    NO ERROR TEXT IN THE BODY, deliberately, and this is not fussiness. The failure that prompted all
    of this read `end 2026-12-01 must be after start 2026-12-06` - a message that names the customer's
    BIRTH DATE, because both ends of that range are computed from it. Copying it here would put a date
    of birth into a second table for no gain: /admin/orders/<id> already shows the error to the one
    person allowed to see it, so the ticket points there instead of carrying a copy.

    It never raises. A support ticket that stopped a refund sweep would be a worse bug than the one it
    is reporting.
    """
    from app import tickets

    try:
        email = (order.get("email") or "").strip()
        order_id = str(order.get("id") or "")
        if not email or not order_id:
            return
        # TWO AUDIENCES, TWO FIELDS. `body` is the first message in the thread the CUSTOMER reads
        # at /support; `note` is only ever on /admin/tickets. This used to put the admin pointer in
        # `body`, so the customer whose paid order had just failed opened their own support page
        # and found an /admin/orders URL and themselves in the third person. That is the single
        # worst-timed message on the site, aimed at the one person decision 36 exists for.
        one = tickets.open_ticket(
            email, f"Paid order {what}",
            "Your order could not be delivered, and this ticket was opened automatically so that "
            "nothing waits to be noticed. We are looking at it and will write to you here.",
            note=f"Opened automatically. The order is at /admin/orders/{order_id}, which has the "
                 f"error and the delivery attempts. The customer has not been told anything "
                 f"beyond the refund e-mail, if one was sent.",
            order_id=order_id, source=tickets.AUTOMATIC, language=order.get("language") or "en",
            key=tickets.key_for_failed_order(order_id))
        # THE CASE DECISION 36 WAS WRITTEN FOR. A paid order that cannot be delivered now opens its
        # own ticket AND says so out loud; before this it opened one silently, which is the
        # twenty-five hours of nothing all over again with a row in a table to show for it.
        #
        # `one` is None when the ticket already existed - the idempotent key doing its job - and
        # that is exactly when we must NOT send again: this runs on a timer, so notifying on the
        # no-op would mail him every sweep until somebody closed it.
        if one is not None:
            tickets.notify_owner(one)
    except Exception:
        log.exception("could not raise a support ticket for order %s", order.get("id"))


def settle_unfulfillable(now: float | None = None, deliver=None) -> list[str]:
    """Every paid order that has given up, credited. Returns the ids actually credited this run."""
    now = now or time.time()
    credited = []
    for listed in admin_orders.unfinished_paid(0, now):
        try:
            # RE-READ THE WHOLE ROW. The admin list query selects LIST_COLUMNS, a deliberate subset
            # that carries neither `next_retry_at` nor `retryable` - so `needs_work` raised KeyError on
            # every candidate, which (before the decision moved inside this try) aborted the entire
            # fifteen-minute alerts run, and `retryable` read as its default 1, quietly skipping the
            # grace period for exactly the input errors this exists for. A crash and a wrong answer
            # from the same missing columns.
            order = store.get_order(listed["id"])
            if order is None or not is_unfulfillable(dict(order), now):
                continue
            if settle(dict(order), now=now, deliver=deliver) is not None:
                credited.append(order["id"])
        except Exception:  # noqa: BLE001 - one bad order must not stop the rest being settled
            log.exception("could not settle paid order %s", listed.get("id"))
    return credited


def _tell_the_customer(order: dict, paise: int, *, deliver=None) -> None:
    subject, body = _MAIL.get(order.get("language") or "en") or _MAIL["en"]
    rupees = f"{paise // 100}" if paise % 100 == 0 else f"{paise / 100:.2f}"
    send = deliver
    if send is None:
        from app import mailer

        send = mailer.send
    try:
        send(order["email"], subject.format(rupees=rupees),
             body.format(rupees=rupees, order_id=order["id"]))
    except Exception:  # noqa: BLE001 - the money is already theirs; a failed e-mail must not undo it
        log.exception("wallet refund for %s was credited but the e-mail failed", order["id"])


def _tell_the_proprietor(order: dict, paise: int) -> None:
    from app.admin import alerts

    try:
        alerts.email_delivery(
            f"REFUNDED TO WALLET: {order['id']} (₹{paise / 100:.2f})",
            f"Order:   {order['id']}\n"
            f"Product: {order.get('product')} in {order.get('language')}\n"
            f"Error:   {(order.get('error') or '-')[:200]}\n\n"
            "The full amount is in the customer's wallet and they have been told. They can ask for it "
            "back on the original payment method instead.\n"
            f"\nAdmin: /admin/orders/{order['id']}\n")
    except Exception:  # noqa: BLE001
        log.exception("could not alert about the wallet refund for %s", order["id"])
