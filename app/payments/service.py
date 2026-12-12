"""Orders: create -> (signature-verified) paid -> fulfilled. Every step is idempotent and survives a restart.

A paid order is never lost: `mark_paid` and the fulfilment state live in SQLite before anything slow happens.
- consultation purchase (the bundle): the questions are credited at once (`chat_store.credit_messages`, idempotent
  per payment id) AND it carries a Kundali report for the birth details of that consultation, which is then
  handled exactly like a report order (below) - same order row, same /order/{token} page.
- report: entitlement is simply "a paid order with this report_id exists" (app/ai/entitlement.py), so the customer
  is entitled the moment the payment is verified; generating the report (~9 min for the book, may fail when the AI is down)
  runs in a background thread with a lease. A failure leaves the order `paid` + `fulfilment = failed` with a
  retry time; the next status poll after that time starts it again (up to MAX_AUTO_ATTEMPTS), and
  `scripts/fulfil_order.py` retries by hand. Refunds are manual (Razorpay dashboard) for the MVP.
"""

import datetime as dt
import json
import logging
import os
import threading
import time
from urllib.parse import urlencode

from app.ai import chat_store
from app.ai.report import Birth, generate_report, load_report, report_id, today_ist, as_of_for as report_as_of
from app.web import site

from . import (credit_note, first_sale, gst, invoice, razorpay, states, store, wallet,
               wallet_credits, wallet_pay)
from .catalogue import CURRENCY, Item, report_product

log = logging.getLogger(__name__)

LEASE_SECONDS = 15 * 60          # a generation job that has not finished by then is considered dead
RETRY_DELAYS = (30, 120, 600, 1800, 3600)  # seconds to wait after the 1st, 2nd ... failed attempt
ALERT_AFTER_ATTEMPTS = 3         # a paid order this deep into retries is e-mailed, not left to be noticed

# FAILURES NO RETRY CAN FIX, and the reason this classification exists at all.
#
# It has now cost two paying customers. A numerology order was retried five times on 5 November for a
# missing argument no retry could supply; a Kundali order was retried six times on 6 December because
# the birth date fell inside the current calendar month. Every attempt after the first was certain to
# fail, and the delays between them pushed discovery past a day while the customer waited.
#
# MATCHED ON THE MESSAGE, which is unlovely, and deliberately NOT the inverse rule. Classifying by
# "only retry what looks transient" would read better and would have caught both of these - but it
# would also stop retrying any provider error whose wording we have not seen, and abandoning a paid
# order is a worse mistake than retrying one too often. So: a known-hopeless signature stops at once,
# everything else keeps today's behaviour and is e-mailed at ALERT_AFTER_ATTEMPTS instead.
_HOPELESS_SIGNS = (
    "must be after start",        # an inverted date window - the birth date sits inside it
    "needs `numerology_facts`",   # the 5 November failure: the caller passed none
    "differs from the purchased",  # the report id recipe moved between purchase and generation
    "unknown city",
    "not a known place",
    "needs a birth time",
    # The September shape: building birth details out of a birth that has none. The chart tiers were
    # offered to a numerology session, and the till raised exactly this - deterministic, so hopeless.
    "keyerror: 'time'",
)


def failure_is_retryable(exc: BaseException) -> bool:
    """Whether trying this same order again, unchanged, could ever produce a different answer."""
    text = f"{type(exc).__name__}: {exc}".lower()
    return not any(sign.lower() in text for sign in _HOPELESS_SIGNS)


def _alert_failed_order(order_id: str, order: dict, exc: BaseException, *, retryable: bool) -> None:
    """E-mail the proprietor about a PAID order that is not going to deliver itself.

    NO PERSONAL DATA. The order id is enough to find everything in the admin, and an alert is a place
    personal details leak into a mailbox and a log for no gain - the birth details are precisely what
    is wrong in the case this exists for.
    """
    from app.admin import alerts

    why = "input error, not retried" if not retryable else f"attempt {order['attempts']} of {MAX_AUTO_ATTEMPTS}"
    subject = f"PAID ORDER NOT DELIVERED: {order_id} ({why})"
    body = (f"Order:    {order_id}\n"
            f"Product:  {order.get('product')} in {order.get('language')}\n"
            f"Attempts: {order['attempts']}\n"
            f"Error:    {type(exc).__name__}: {exc}\n\n"
            + ("This failure cannot succeed on a retry, so no further attempts will be made "
               "automatically. The customer's details need correcting, or the order needs a refund.\n"
               if not retryable else
               "Automatic retries are continuing, but this order has now failed several times.\n")
            + f"\nAdmin: /admin/orders/{order_id}\n"
              f"Re-run after a fix: sudo -u astro /srv/astrology/.venv/bin/python "
              f"/srv/astrology/scripts/fulfil_order.py {order_id}\n")
    try:
        alerts.email_delivery(subject, body)
    except Exception:  # noqa: BLE001 - an alert must never be the reason fulfilment crashes
        log.exception("could not send the failed-order alert for %s", order_id)
MAX_AUTO_ATTEMPTS = len(RETRY_DELAYS) + 1   # after that only scripts/fulfil_order.py retries


class OrderError(ValueError):
    """The order cannot be created as asked (bad session, ...). `code` goes to the client."""

    def __init__(self, code: str, message: str, status: int = 422):
        super().__init__(message)
        self.code, self.status = code, status


def _spawn(function, *args) -> None:
    """Background job runner. Tests replace this to run jobs inline or not at all."""
    threading.Thread(target=function, args=args, daemon=True, name="order-fulfilment").start()


# ---- create ----------------------------------------------------------------------------------------


def _birth_json(birth: Birth) -> dict:
    return {"date": birth.date.isoformat(), "time": birth.time.isoformat(timespec="seconds"), "lat": birth.lat,
            "lon": birth.lon, "timezone": birth.timezone, "city": birth.city}


def _birth_from_json(data: dict) -> Birth:
    return Birth(dt.date.fromisoformat(data["date"]), dt.time.fromisoformat(data["time"]), data["lat"], data["lon"],
                 data.get("timezone"), data.get("city"))


def _is_numerology(session: dict) -> bool:
    """Whether this consultation is the date-only kind.

    TWO SIGNALS, and the structural one decides. The summary says {"kind": "numerology"} when the
    session was started that way, and the birth details of such a session carry no "time" - which is
    the very thing a bundled report needs. A session that somehow carries one but not the other is
    still treated as numerology, because refusing a sale is recoverable and selling a report that
    cannot be written is not.
    """
    summary = session.get("summary") or {}
    if isinstance(summary, str):
        try:
            summary = json.loads(summary)
        except (TypeError, ValueError):
            summary = {}
    birth = session.get("birth") or {}
    return summary.get("kind") == "numerology" or "time" not in birth


def create_order(item: Item, user_id: str, *, language: str = "en", births: list[Birth] | None = None,
                 subject: str | None = None, numerology: dict | None = None,
                 session_id: str | None = None, names: dict | None = None, email: str | None = None,
                 phone: str | None = None, place_of_supply: str | None = None,
                 entry: str | None = None, use_wallet: bool = False) -> dict:
    """Creates the Razorpay order and our row. Returns what Checkout needs (never a secret).
    The amount comes from `item` (the server catalogue) - callers have no way to pass one."""
    fields: dict = {}
    if item.kind == "pack":
        session = chat_store.get_session(session_id) if session_id else None
        if session is None:
            raise OrderError("session_not_found", "This consultation has expired. Please start it again, then buy the pack.", 404)
        user_id = session["user_id"]  # the pack goes to whoever owns the conversation, even if the cookie was lost
        # A NUMEROLOGY SESSION MAY NEVER BUY A PACK THAT BUNDLES A REPORT.
        #
        # It was started from a name and a date, with no birth time and no place, so it cannot cast a
        # chart - and the bundled Kundali report is a reading of one. Before this, the paywall offered
        # it and the purchase raised KeyError('time') two lines below, building birth details out of a
        # birth that has none: a 500 on a payment path.
        #
        # The check is HERE and not only in the offer list, because the offer list is a view and this
        # is the till. A client posting the product id directly must get the same answer.
        if item.bundled_report and _is_numerology(session):
            raise OrderError(
                "not_for_this_consultation",
                "This plan includes a Kundali report, which needs a birth time and place. This "
                "consultation was started from a name and a date of birth. Please choose a "
                "questions-only plan.", 422)
        fields = {"session_id": session_id, "messages": item.messages}
        if item.bundled_report:  # the consultation purchase always includes the Kundali PDF for this consultation's birth details
            births = [_birth_from_json(session["birth"])]
            language = session.get("language") if session.get("language") in ("en", "hi", "mr") else "en"
            names = {"self": session["name"]} if session.get("name") else {}
            fields.update(_bundled_report_fields(item.bundled_report, user_id, language, births))
    else:
        # PINNED NOW AND STORED: the purchased report is this exact one, forever - and for a
        # year-scoped product "this exact one" is the year on its cover, not the day of the sale.
        # `as_of_for` is the single place that decides, because the generator asks it too: when this
        # line computed one date and the generator another, the id stored on the order could never
        # match the id the report was saved under, and a paying customer's order page would look for
        # a report that does not exist.
        as_of = report_as_of(item.product, today_ist())
        # `subject` is what identifies a report with no birth details - see report.facts_digest.
        # Without it every numerology report in one language on one day shared an id, so the
        # already-paid check below would match a DIFFERENT person's order.
        rid = report_id(item.product, language, births, as_of, subject)
        for paid in store.paid_orders_owning_report(rid):
            # same person, same report, already bought today (alone, or inside a consultation purchase): never charge twice
            if paid["user_id"] == user_id and report_product(paid) == item.product:
                return {"already_paid": True, **public_view(paid, reveal_token=True)}
        fields = {"report_id": rid, "language": language, "as_of": as_of.isoformat(),
                  "request": {"births": [_birth_json(birth) for birth in births]}}
        if subject is not None:      # so the generator can be handed the same subject it was sold
            fields["request"]["subject"] = subject
        if numerology is not None:
            # THE INPUTS, NOT JUST THEIR FINGERPRINT. `subject` is a digest and cannot be reversed,
            # so an order carrying only that can never be fulfilled: the numbers the report is
            # written from are unrecoverable. A chart order stores its births here for the same
            # reason. Storing these is what makes a retry possible at all.
            fields["request"]["numerology"] = numerology

    order_id = store.new_order_id()
    # ONE split, read once, used for all three of: what Razorpay is told to charge, what is stored on the
    # order, and what is quoted back to the browser. Calling `item.gst` three times would read the setting
    # three times, and a rate change landing between two of those reads charges one figure and invoices
    # another - a difference of paise that is nevertheless a wrong invoice.
    # The place of supply decides the TREATMENT, not just which heads the tax is filed under: a sale outside
    # India is a zero-rated export (states.tax_settings), and `item.gst` can only ever answer for a domestic
    # one because it reads the rate setting and has never seen the buyer. Still ONE read and ONE split, for
    # the reason above - `tax` is used for all three of the charge, the stored row and the browser's quote.
    tax = gst.split(item.base_paise, states.tax_settings(place_of_supply))
    # HOW MUCH OF THIS THE BALANCE PAYS, decided once, here, from the price that was just computed.
    # The gateway is asked only for the remainder: see app/payments/wallet_pay.py for why nothing is
    # reserved and why the wallet is never spent unless it was asked for.
    from_wallet, from_gateway = wallet_pay.split(tax.total_paise, email, use_wallet)
    if from_gateway > 0:
        remote_id = razorpay.create_order(from_gateway, receipt=order_id,
                                          notes={"product": item.product, "order": order_id})["id"]
    else:
        # NO GATEWAY AT ALL. `razorpay_order_id` is NOT NULL UNIQUE and every lookup goes through it,
        # so the row still needs one; a `wallet_` prefix can never collide with a Razorpay id and the
        # webhook will never match it, which is exactly right - no payment is coming.
        remote_id = f"wallet_{order_id}"
    order = store.insert_order(order_id=order_id, product=item.product, kind=item.kind, amount_paise=tax.total_paise,
                               currency=CURRENCY, razorpay_order_id=remote_id, user_id=user_id, names=names,
                               email=email, phone=phone, base_paise=tax.base_paise, gst_paise=tax.gst_paise,
                               gst_rate_bp=tax.rate_bp, place_of_supply=place_of_supply, entry=entry,
                               wallet_paise=from_wallet, **fields)
    if from_gateway <= 0:
        return _settle_entirely_from_wallet(order, tax)
    log.info("order %s created: %s %s paise (base %s + GST %s at %s%%), %s from the wallet, razorpay %s",
             order_id, item.product, tax.total_paise, tax.base_paise, tax.gst_paise, tax.rate_text,
             from_wallet, remote_id)
    prefill = {"name": next(iter((names or {}).values()), "") or "", "email": email or "", "contact": phone or ""}
    # `amount` is the CHARGE, as it always was - the browser hands it to nothing but a sanity check, and
    # Razorpay is the authority on it anyway. The three-way split rides alongside so the page that is about
    # to open Checkout can show the customer what the total is made of without doing tax arithmetic in JS.
    return {"already_paid": False, "order_id": order["razorpay_order_id"], "amount": from_gateway, "currency": CURRENCY,
            # WHAT THE GATEWAY IS BEING ASKED FOR is `amount`, which for a part-wallet order is the
            # shortfall and not the price. The two wallet figures ride alongside so the panel can
            # show "Rs 300 from your balance, Rs 699 to pay" without doing the subtraction in JS.
            "wallet_paise": from_wallet, "wallet_inr": from_wallet / 100,
            "key_id": razorpay.key_id(), "product": item.product, "description": item.name,
            # WHAT RAZORPAY'S WINDOW SHOWS AS THE MERCHANT. From configuration (site.SITE_NAME), sent by the
            # server rather than read in the browser: pay.js used to take it from the page's og:site_name meta,
            # so a page shipped without that tag would have put its <title> on the payment window. Hard-coding
            # it in pay.js instead was the wrong repair and the suite caught it - the brand name is
            # configuration on purpose (tests/test_seo.py), so a rebrand stays an env change.
            "merchant": site.SITE_NAME,
            "base_inr": tax.base_inr, "gst_inr": tax.gst_inr, "total_inr": tax.total_inr, "gst_rate": tax.rate_text,
            "prefill": {key: value for key, value in prefill.items() if value}}


def _settle_entirely_from_wallet(order: dict, tax) -> dict:
    """A purchase with no gateway: the balance covers the whole price.

    THE DEBIT COMES FIRST, which is the opposite of the part-wallet order and deliberately so. There
    is no payment to confirm, so the debit IS the payment: taking it after marking the order paid
    would mean a failed debit left a paid order with nothing behind it, which is a free report. If it
    fails the order stays unpaid and the customer is told, which is recoverable.

    `confirm_payment` then runs the same path every sale runs - invoice, e-mail, fulfilment - and the
    settle inside it is a no-op, because it uses this same `order:<id>` key and a repeat of a credit
    or debit under an existing key does nothing.
    """
    share = int(order["wallet_paise"])
    try:
        wallet.debit(order["email"], share, key=f"order:{order['id']}", order_id=order["id"],
                     note="paid from wallet")
    except wallet.InsufficientBalance as exc:
        # The order row stays `created`, which is what an unpaid order is. Nothing to undo: no
        # gateway order was made, no money moved, and the row is as inert as an abandoned checkout.
        raise OrderError("insufficient_balance",
                         f"Your balance is Rs {exc.balance_paise / 100:g} and this costs "
                         f"Rs {share / 100:g}. Please add money to your wallet, or pay by card.",
                         422) from exc
    paid = confirm_payment(order["razorpay_order_id"], f"wallet:{order['id']}", "wallet")
    log.info("order %s PAID ENTIRELY FROM WALLET (%s paise)", order["id"], share)
    return {"already_paid": False, "paid_from_wallet": True, "amount": 0,
            "wallet_paise": share, "wallet_inr": share / 100,
            "currency": CURRENCY, "total_inr": tax.total_inr,
            **public_view(paid or order, reveal_token=True)}


def _bundled_report_fields(product: str, user_id: str, language: str, births: list[Birth]) -> dict:
    """Report part of a consultation order. If this person already owns that Kundali report (bought alone, or with an
    earlier consultation purchase) for the same birth details and language, the new order points at the SAME report:
    nothing is generated twice and they keep one PDF. Otherwise the report is pinned to today, like any report order."""
    request = {"births": [_birth_json(birth) for birth in births]}
    for earlier in store.orders_of_user(user_id):
        if report_product(earlier) == product and earlier["language"] == language and earlier["request"] == request:
            return {"report_id": earlier["report_id"], "language": language, "as_of": earlier["as_of"], "request": request}
    # THE SAME HELPER AS THE ORDER PATH ABOVE, and for the same reason: the id stored here must be
    # the id the generator will save under. No consultation bundles a year-scoped report today, so
    # this is not a live bug - it is the second half of a pair that must not be allowed to drift,
    # because the failure it produces is silent and lands on a paying customer.
    as_of = report_as_of(product, today_ist())
    return {"report_id": report_id(product, language, births, as_of), "language": language, "as_of": as_of.isoformat(),
            "request": request}


# ---- paid + fulfilment -----------------------------------------------------------------------------


def confirm_payment(razorpay_order_id: str, payment_id: str, via: str) -> dict | None:
    """Call ONLY after a signature (checkout or webhook) or the Razorpay API has proven the payment.
    Idempotent: verify + webhook + a retry all end in one credit / one report job."""
    order, newly_paid = store.mark_paid(razorpay_order_id, payment_id, via)
    if order is None:
        return None
    if newly_paid:
        log.info("order %s PAID via %s (payment %s, %s paise)", order["id"], via, payment_id, order["amount_paise"])
        # THE WALLET SHARE IS SPENT HERE, after the gateway has confirmed and before anything is
        # delivered. `newly_paid` is not what makes it safe - the debit is keyed on the order id, so
        # verify, the webhook and a reconcile cannot take the money three times between them - but it
        # is what keeps it in step with the invoice and the e-mail. Ordinary orders have a wallet
        # share of zero and this does nothing at all.
        wallet_pay.settle(order)
        # The thank-you credit, if it is switched on. After the debit, because a customer who paid
        # from their balance should not have the bonus counted as part of what they just spent.
        wallet_credits.report_bonus(order)
        _count_sale(order, "sold", (order.get("amount_paise") or 0) / 100)
        # The tax invoice's number, allocated here and nowhere else. `newly_paid` is what makes the series
        # consecutive in PAYMENT order: this function runs two or three times per sale (checkout-verify, the
        # webhook, sometimes a reconcile) and only the first flip gets here. Synchronous, unlike the e-mail
        # below, because it is one local SQLite transaction and because the invoice must exist by the time
        # the order page it is linked from renders - which happens immediately after this returns.
        number = invoice.assign(order)
        if number:
            order = store.get_order(order["id"]) or order
            log.info("order %s: tax invoice %s", order["id"], number)
        first_sale.note_paid(order)  # the very first LIVE-key payment starts the Swiss Ephemeris licence week
        # The permanent link, by e-mail, once per order - `newly_paid` is what makes it once, because
        # checkout-verify and the webhook both land here. In the background: it is a network call to a
        # third party on the path that answers a payment, and nothing about it may delay that answer.
        _spawn(_email_order_link, order)
    fulfil(order)
    return store.get_order(order["id"])


def _email_order_link(order: dict) -> None:
    """Send the order-link e-mail, swallowing everything. Runs in a daemon thread off the payment path.

    A paid order must never fail because an e-mail did. The customer already has the link on screen and
    the order page is permanent, so the worst case here is a message that never arrives, which is why
    this catches rather than retries."""
    from . import order_email

    try:
        order_email.send_order_link(order)
    except Exception:  # noqa: BLE001 - a third party's failure may not reach a paid order
        log.exception("order %s: sending the order-link e-mail failed", order["id"])


def needs_work(order: dict, force: bool = False) -> bool:
    """Does this order still need generation work picked up? The retry rule lives here, once.

    PUBLIC BECAUSE THE WAIT QUOTE NEEDS THE SAME RULE. app/payments/wait_quote.py counts how many
    orders are in line for a generation slot, and the hard part of that count is exactly this: a
    `failed` order is not competing until its retry is due and its attempts are not spent. A second
    copy of that condition would be a second place to get it wrong, so the quote asks this instead.
    Note it means "needs picking up", NOT "holds a slot" - an order generating under a live lease
    answers False here and is nonetheless occupying one, which is the quote's business to add.
    """
    if order["status"] != "paid" or order["fulfilment"] == "ready":
        return False
    if force or order["fulfilment"] == "pending":
        return True
    now = time.time()
    if order["fulfilment"] == "generating":
        return order["lease_until"] <= now
    # `retryable` is 0 only for a failure whose own message says a retry cannot help. It defaults to 1,
    # so every order that existed before the column keeps competing exactly as it did.
    if not order.get("retryable", 1):
        return False
    return order["fulfilment"] == "failed" and order["attempts"] < MAX_AUTO_ATTEMPTS and order["next_retry_at"] <= now


def fulfil(order: dict, *, sync: bool = False, force: bool = False) -> None:
    """Deliver what was bought, if it still needs delivering. Safe to call any number of times."""
    if not needs_work(order, force):
        return
    if order["kind"] == "pack":
        # idempotent per payment id, so re-running it for the report part below never credits twice
        balance = chat_store.credit_messages(order["user_id"], order["messages"], reference=order["payment_id"])
        log.info("order %s: +%s consultation messages (paid balance now %s)", order["id"], order["messages"], balance)
        if not order["report_id"]:  # a pack sold before the bundle existed
            store.finish_fulfilment(order["id"], ok=True)
            return
    if load_report(order["report_id"]) is not None:  # generated earlier (e.g. same details bought twice): nothing to do
        store.finish_fulfilment(order["id"], ok=True)
        log.info("order %s fulfilled: report %s already generated", order["id"], order["report_id"])
    elif sync:
        _generate(order["id"], force)
    else:
        _spawn(_generate, order["id"], force)


def _count_sale(order: dict, action: str, rupees: float) -> None:
    """A sale or a refund, as a line on the dashboard. The order id is structural; no name, no address.

    The COST comes from the order's own `cost_inr`, which the generation pipeline already writes - it was
    simply never carried onto the usage event, so every report showed revenue against a cost of zero and
    the margin was the revenue. An order that has not been generated yet has no cost to report, and says
    so rather than claiming it was free.
    """
    try:
        from app import analytics

        cost = order.get("cost_inr")
        analytics.record_event("report", action, account_id=order.get("user_id") or "",
                               cost_inr=None if cost is None else float(cost),
                               revenue_inr=rupees, lang=order.get("language") or "",
                               detail=order.get("product") or "",
                               # The channel that brought this customer, from their account's first
                               # touch - so revenue can be read against it rather than guessed at.
                               source=_source_of_order(order))
    except Exception:  # noqa: BLE001 - never let counting touch a payment path
        log.exception("sale not counted")


def _source_of_order(order: dict) -> str:
    """Where the buyer first arrived from, or "" when they bought without an account."""
    try:
        from app.web import accounts

        email = order.get("email") or ""
        return accounts.source_of(email) if email else ""
    except Exception:  # noqa: BLE001 - never let attribution touch a payment path
        return ""


def _numerology_facts(order: dict) -> dict | None:
    """The numbers a numerology order's report is written from, rebuilt from the order itself.

    None for every other product, which is what generate_report expects of a chart.

    IT VERIFIES ITSELF AGAINST THE PURCHASE. The order also stores `subject`, the digest of the
    facts that produced the report id the customer paid for. Recomputing the facts and checking the
    digest proves these are the same numbers - not a different person's report generated under a
    paid order's id, which is the one mistake here that would be worse than failing.
    """
    from app.ai.report import facts_digest
    from app.numerology import core

    if report_product(order) != "numerology-report":
        return None
    inputs = (order.get("request") or {}).get("numerology")
    if not inputs or not inputs.get("born"):
        raise ValueError(
            "this numerology order carries no name and date of birth, so its report cannot be "
            "rebuilt - it was placed before the order stored them. Re-run it with "
            "scripts/fulfil_order.py <order> --born YYYY-MM-DD [--name ...]")
    born, name = dt.date.fromisoformat(inputs["born"]), inputs.get("name") or ""
    # THE DIGEST IS CHECKED AGAINST for_chat AND NOTHING ELSE. That is what the order's id was
    # computed from at the moment of sale, so it is what must still match - adding a field to the
    # facts must never be able to invalidate an order somebody has already paid for.
    expected = (order.get("request") or {}).get("subject")
    if expected and facts_digest(core.for_chat(born, name)) != expected:
        raise RuntimeError("the stored name and date no longer produce the numbers this order was "
                           "sold; refusing to generate a different report under a paid order's id")
    # ...and the WRITER gets the fuller set, which carries the computed spelling alternatives. The
    # first real report promised those and gave none, because nothing had worked them out.
    return core.for_report(born, name)


def _generate(order_id: str, force: bool = False) -> None:
    order = store.claim_fulfilment(order_id, LEASE_SECONDS, force=force)
    if order is None:
        return  # another worker has it, or it is done
    try:
        births = [_birth_from_json(birth) for birth in order["request"]["births"]]
        # NUMEROLOGY IS WRITTEN FROM ITS NUMBERS, so fulfilment must hand them over. This call
        # passed no numerology_facts at all, so a paid numerology order raised
        # "numerology-report needs `numerology_facts`" on every attempt - five times for a real
        # customer on 5 November, with no attempt that could ever have worked. The browser check
        # stopped at Razorpay's door, so nothing exercised a single step past payment.
        report = generate_report(report_product(order), order["language"], births,
                                 as_of=dt.date.fromisoformat(order["as_of"]),
                                 numerology_facts=_numerology_facts(order))
        if report["id"] != order["report_id"]:  # would mean the id recipe changed between purchase and generation
            raise RuntimeError(f"generated report id {report['id']} differs from the purchased {order['report_id']}")
    except Exception as exc:  # noqa: BLE001 - whatever went wrong, the paid order must not be lost
        retryable = failure_is_retryable(exc)
        delay = RETRY_DELAYS[min(order["attempts"], len(RETRY_DELAYS)) - 1]
        store.finish_fulfilment(order_id, ok=False, error=f"{type(exc).__name__}: {exc}",
                                retry_in=delay, retryable=retryable)
        final = not retryable or order["attempts"] >= MAX_AUTO_ATTEMPTS
        log.error("PAID order %s: report generation failed (attempt %s/%s): %s: %s -- %s", order_id, order["attempts"],
                  MAX_AUTO_ATTEMPTS, type(exc).__name__, exc,
                  "input error - no further automatic attempts; run scripts/fulfil_order.py %s once the "
                  "details are corrected" % order_id if not retryable
                  else ("automatic retries exhausted; run scripts/fulfil_order.py %s" % order_id if final
                        else f"retry in {delay}s"))
        # SOMEBODY IS TOLD, EVERY TIME IT MATTERS. The order that prompted this sat failed for nearly 25
        # hours and was found by eye on the admin overview; nothing e-mailed anybody. An input error is
        # sent at once because no retry will rescue it, and anything else once it has failed
        # ALERT_AFTER_ATTEMPTS times.
        if not retryable or order["attempts"] >= ALERT_AFTER_ATTEMPTS:
            _alert_failed_order(order_id, order, exc, retryable=retryable)
        return
    # The dashboard's margin joins cost to a SALE, and a report file is shared by every order for the same
    # chart, so the figure is copied onto the order. A cache hit has no cost of its own and is left NULL
    # rather than 0: the sale really did cost nothing extra, but the book it serves was paid for elsewhere,
    # and a 100% margin row would be a lie either way.
    meta = report.get("meta") or {}
    cached = bool(meta.get("cache_hit"))
    store.finish_fulfilment(order_id, ok=True,
                            cost_inr=None if cached else meta.get("cost_estimate_inr"),
                            usage=None if cached else {"usage": meta.get("usage"), "calls": meta.get("calls"),
                                                       "model": meta.get("model"), "attempts": meta.get("attempts")})
    log.info("order %s fulfilled: report %s generated (attempt %s, cost %s)", order_id, order["report_id"],
             order["attempts"], "cached" if cached else meta.get("cost_estimate_inr"))


# ---- what the customer sees --------------------------------------------------------------------------


def _name_query(order: dict) -> dict:
    names = order.get("names") or {}
    if "boy" in names or "girl" in names:
        return {key: value for key, value in (("boy_name", names.get("boy")), ("girl_name", names.get("girl"))) if value}
    return {"name": names["self"]} if names.get("self") else {}


def report_email_enabled() -> bool:
    """True when the "we will also e-mail this to you" promise can actually be kept.

    OFF by default, deliberately. The waiting screen offers to say that a copy is coming by e-mail, and
    the sending side does not exist yet - no provider, no verified sender domain, no key. A screen that
    promises an e-mail nobody sends is worse than one that promises nothing, because the customer stops
    watching the page that IS delivering. So the copy ships now, in three languages, and appears the day
    the sender does. Turn it on with REPORT_EMAIL_ENABLED=1 once report e-mail actually sends.
    """
    return os.getenv("REPORT_EMAIL_ENABLED", "").strip().lower() in {"1", "true", "yes", "on"}


def _wait_extras(order: dict) -> dict:
    """{report_wait_minutes, report_wait_others} for a report order that is still being prepared.

    Empty for anything already finished: a ready order has no wait to quote, and a delayed one is
    not waiting on a queue - it is waiting on us, which the delayed wording says instead.
    """
    if order.get("fulfilment") in ("ready", "none") or order.get("status") != "paid":
        return {}
    from app.payments import wait_quote

    try:
        quoted = wait_quote.wait_for(order)
    except Exception:  # noqa: BLE001 - a wait figure must never be what stops an order view rendering
        log.exception("could not quote a wait for order %s", order.get("id"))
        return {}
    return {"report_wait_minutes": quoted.minutes, "report_wait_others": quoted.others}


def public_view(order: dict, *, reveal_token: bool = False) -> dict:
    """Status for the page. Tokened URLs only appear when `reveal_token` (caller proved payment or ownership)."""
    from . import order_page
    from .catalogue import item as catalogue_item

    entry = catalogue_item(order["product"])
    paid = order["status"] == "paid"
    view = {"order_id": order["razorpay_order_id"], "status": order["status"], "product": order["product"],
            "product_name": entry.name if entry else order["product"], "kind": order["kind"],
            "amount_inr": order["amount_paise"] / 100, "fulfilment": order["fulfilment"] if paid else "none",
            # NOT "retrying" WHEN NOTHING WILL RETRY. This duplicated the retry rule and so kept
            # telling a customer their report was being retried after an input error had taken it out
            # of the queue - the one case where the honest answer is that somebody has to act. It asks
            # `needs_work` for the parts of the rule that are the rule, rather than restating them.
            "retrying": paid and order["fulfilment"] == "failed" and bool(order.get("retryable", 1))
                        and order["attempts"] < MAX_AUTO_ATTEMPTS,
            "messages": order["messages"], "includes_report": bool(order["report_id"]),
            # How long to tell this customer the report takes. Computed here from the tier the order entitles,
            # so the browser never has to work it out: pay.js prints what the server says.
            "report_wait": order_page.wait_range(order),
            # THE BUSY FIGURE, so the panel pay.js draws straight after payment says what the order
            # page says. Without these the browser would print "takes 5-10 minutes" and the order
            # page, one click later, would admit a queue - two numbers for one report, which is the
            # thing decision 22 exists to stop. `others` is company and never a rank.
            **_wait_extras(order),
            # When this order was paid, so the waiting screen can show real elapsed time rather than time
            # since this tab opened - the order page is reachable from any device, days later.
            # `.get`, not `[...]`: this builder is handed sparse dicts too, and a missing timestamp just
            # means "no real elapsed time" - the waiting screen then shows stage one, which is the truth
            # for a payment that has only just happened.
            "paid_at": order.get("paid_at") if paid else None,
            "order_url": None, "report_url": None, "pdf_url": None, "email_copy": None, "invoice_url": None,
            "credit_notes": [], "invoice_pdf_url": None}
    # What the charge is made of, or None for a sale paid before GST was charged at all. None rather than
    # zeros: the order page then shows the single amount row it always showed, which is the truth for those
    # orders, instead of a breakdown claiming a ₹0.00 tax line. `amount_inr` stays the CHARGE either way.
    tax = gst.recorded(order)
    view["gst"] = ({"base_inr": tax.base_inr, "gst_inr": tax.gst_inr, "total_inr": tax.total_inr,
                    "rate": tax.rate_text} if tax and tax.gst_paise else None)
    if paid and reveal_token:
        view["order_url"] = f"/order/{order['token']}"
        # Behind the token for the same reason the download is: an invoice carries the buyer's e-mail address
        # and what they bought. Offered only when a number was actually allocated - `invoice.context()` would
        # return None otherwise, and a link that renders a 404 is worse than no link on a page about money.
        if order.get("invoice_no") and tax:
            view["invoice_url"] = f"/api/payments/invoice/{order['token']}"
            # Both, deliberately: the PDF is what a customer forwards to an accountant, the HTML is what can
            # be read on a phone and copied out of. app/payments/invoice.py argues the HTML case; the file is
            # what was missing from it.
            view["invoice_pdf_url"] = f"/api/payments/invoice/{order['token']}/pdf"
        # A refund's credit note, one per refund, newest information last. Listed rather than a single link
        # because Razorpay allows several partial refunds against one payment and each one is its own
        # document with its own number and date. Only notes that were actually ISSUED appear - a refund on a
        # pre-GST sale has nothing to reverse, and a link that 404s on a page about money is worse than none.
        view["credit_notes"] = [
            {"number": item["note"]["number"], "date": item["note"]["date"],
             "amount_inr": item["note"]["line"]["total"],
             "url": f"/api/payments/credit-note/{order['token']}/{item['refund']['refund_id']}",
             "pdf_url": f"/api/payments/credit-note/{order['token']}/{item['refund']['refund_id']}/pdf"}
            for item in credit_note.for_order(order)]
        # Behind the token like the URLs are: an e-mail address is the customer's personal data, and this
        # view is also served to callers who have only proved nothing.
        if report_email_enabled() and (order.get("email") or "").strip():
            view["email_copy"] = order["email"].strip()
        if order["report_id"] and order["fulfilment"] == "ready":
            view["report_url"] = f"/api/report/{order['report_id']}?{urlencode({'token': order['token']})}"
            view["pdf_url"] = f"/api/report/{order['report_id']}/pdf?{urlencode({**_name_query(order), 'token': order['token']})}"
    return view


def status(order: dict, *, reveal_token: bool) -> dict:
    """public_view + the self-healing poke: a paid order whose job is due (pending / retry time reached / dead lease)
    is started again by the customer's own status poll."""
    if needs_work(order):
        fulfil(order)
        order = store.get_order(order["id"]) or order
    return public_view(order, reveal_token=reveal_token)


def resume_unfinished() -> int:
    """At startup: paid orders whose job is due (the process was restarted mid-generation, or a retry is due).
    Returns how many were (re)started. Orders that are not due yet wait for the customer's poll or the admin script."""
    started = 0
    for order in store.unfinished_paid_orders():
        if needs_work(order):
            log.info("resuming paid order %s (fulfilment=%s, attempts=%s)", order["id"], order["fulfilment"], order["attempts"])
            fulfil(order)
            started += 1
    return started
