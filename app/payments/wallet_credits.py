"""Credits we ISSUE: the loyalty bonus, a late-delivery apology, goodwill, and a refund paid as balance.

These are the entries that cost us money rather than earning it, so each one is keyed on the thing
that justifies it - an order id, usually - and the key is a UNIQUE column. A loop that retries, a
webhook that arrives twice and an admin who clicks twice all converge on one credit.

A REFUND PAID AS BALANCE IS NOT THE SAME EVENT AS A REFUND PAID BY RAZORPAY, and conflating them
would pay a customer twice. When Razorpay refunds a payment the money is already going back to the
card, and `refund.processed` is bookkeeping for that; it must NEVER also credit a wallet.
`refund_to_wallet` is the other thing entirely - the deliberate choice to settle a refund as balance
INSTEAD of sending it to the card, which is instant for the customer and keeps the money with us.
The test suite asserts the gateway path credits nothing, because that mistake is invisible until the
month's numbers are short.
"""

from __future__ import annotations

import logging

from . import wallet, wallet_settings

log = logging.getLogger(__name__)


def bonus_paise() -> int:
    """The thank-you credit, from the settings table. Rs 50 unless changed."""
    return wallet_settings.bonus_paise()


def bonus_enabled() -> bool:
    """OFF until somebody turns it on, and then only for the products they have named."""
    return wallet_settings.bonus_enabled()


def report_bonus(order: dict, *, now: float | None = None) -> wallet.Entry | None:
    """The Rs 50 after a paid report. Keyed on the order, so it can be offered exactly once."""
    email = (order.get("email") or "").strip()
    if not email:
        return None
    if (order.get("kind") or "") not in ("report", "download"):
        return None          # a pack of questions is not a report
    # THE PRODUCT DECIDES, not the price. `bonus_applies_to` is false unless the switch is on AND
    # this product is on the named list, so a new product is never silently eligible.
    if not wallet_settings.bonus_applies_to(order.get("product") or ""):
        return None
    return wallet.credit(email, bonus_paise(), wallet.BONUS, key=f"bonus:{order['id']}",
                         order_id=order["id"], note="thank-you credit for your report", now=now)


def delivery_miss_credit(order: dict, paise: int | None = None, *,
                         now: float | None = None) -> wallet.Entry | None:
    """We promised a time and missed it. One credit per order, whatever notices the miss.

    Deliberately not conditional on a switch: a promise we made and broke is not a marketing
    feature, and the apology should not be something that can be quietly turned off.
    """
    email = (order.get("email") or "").strip()
    if not email:
        return None
    return wallet.credit(email, int(paise if paise is not None else bonus_paise()),
                         wallet.DELIVERY_MISS, key=f"late:{order['id']}", order_id=order["id"],
                         note="credit because your report was later than we promised", now=now)


def refund_to_wallet(order: dict, paise: int, reason: str, *,
                     now: float | None = None) -> wallet.Entry | None:
    """Settle a refund as balance INSTEAD of returning it to the card. Never called by the webhook.

    The reason is required and stored: a refund with no recorded reason is one nobody can explain to
    the customer who asks about it a month later.
    """
    email = (order.get("email") or "").strip()
    if not email:
        raise wallet.WalletError("a refund to a wallet needs the order's e-mail address")
    if not (reason or "").strip():
        raise wallet.WalletError("a refund to a wallet needs a recorded reason")
    if int(paise) > int(order.get("amount_paise") or 0):
        raise wallet.WalletError(
            f"a refund of {paise} paise is more than the {order.get('amount_paise')} paise paid")
    return wallet.credit(email, int(paise), wallet.REFUND, key=f"refund-wallet:{order['id']}",
                         order_id=order["id"], note=f"refund to wallet: {reason.strip()}"[:200],
                         now=now)


def goodwill(email: str, paise: int, reason: str, *, by: str = "admin",
             now: float | None = None) -> wallet.Entry:
    """A manual adjustment. Requires a reason, and the reason is what the admin page shows back."""
    if not (reason or "").strip():
        raise wallet.WalletError("a manual wallet adjustment needs a reason")
    if int(paise) == 0:
        raise wallet.WalletError("a manual adjustment of zero changes nothing")
    kind = wallet.GOODWILL
    if int(paise) < 0:
        # Taking balance BACK is a debit, and it must not be able to go below zero.
        return wallet.debit(email, -int(paise), key=f"adjust:{wallet.new_key()}",
                            note=f"adjusted by {by}: {reason.strip()}"[:200], now=now)
    return wallet.credit(email, int(paise), kind, key=f"adjust:{wallet.new_key()}",
                         note=f"adjusted by {by}: {reason.strip()}"[:200], now=now)


__all__ = ["bonus_enabled", "bonus_paise", "delivery_miss_credit",
           "goodwill", "refund_to_wallet", "report_bonus"]
