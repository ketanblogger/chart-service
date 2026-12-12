"""Spending the wallet: all of a price, or part of it with the gateway paying the rest.

THE ORDER OF OPERATIONS IS THE WHOLE DESIGN, and it is chosen so that no failure can leave a customer
worse off than before they clicked.

  * Nothing is reserved or held. A balance is debited only when the purchase actually completes, so a
    customer who abandons the payment page has lost nothing. A reservation that leaks is a balance
    somebody cannot spend and cannot get an explanation for.
  * For a part-wallet order, the gateway is confirmed FIRST and the wallet is debited after. The
    reverse would take the balance and then discover the card was declined.
  * For a wallet-only order there is no gateway at all, so the debit IS the payment and it happens
    before the order is marked paid. A paid order with no debit behind it would be a free report.

WHAT HAPPENS IF THE DEBIT FAILS ON A PART-WALLET ORDER - the customer spent the balance in another tab
between checkout and payment - is the one case with no good answer, so it has an explicit bad one: the
order is fulfilled anyway and an alert is raised. The customer paid the gateway exactly what we asked
of them, and refusing to deliver would punish them for our race. The shortfall is ours to reconcile,
and the alert is what stops it being silent.
"""

from __future__ import annotations

import logging

from . import wallet

log = logging.getLogger(__name__)


def split(price_paise: int, email: str | None, use_wallet: bool) -> tuple[int, int]:
    """-> (from the wallet, from the gateway). Together they always equal the price.

    `use_wallet` false, or no account, means the whole price goes to the gateway: the wallet is never
    spent without being asked for, because a balance silently consumed is a balance the customer was
    saving for something else.
    """
    price = int(price_paise)
    if not use_wallet or not email:
        return 0, price
    from_wallet = wallet.spendable_paise(email, price)
    return from_wallet, price - from_wallet


def settle(order: dict, *, now: float | None = None) -> wallet.Entry | None:
    """Debit the wallet part of an order that has just been paid. Safe to call repeatedly.

    Keyed on the order id, so the three paths that can confirm one payment - checkout verify, the
    webhook, a reconcile - cannot debit a customer twice between them.
    """
    share = int(order.get("wallet_paise") or 0)
    if share <= 0:
        return None
    email = (order.get("email") or "").strip()
    if not email:
        log.error("order %s has a wallet share of %s paise and no e-mail to debit", order["id"], share)
        return None
    try:
        return wallet.debit(email, share, key=f"order:{order['id']}", order_id=order["id"],
                            note="paid from wallet", now=now)
    except wallet.InsufficientBalance as exc:
        # The balance went elsewhere between checkout and payment. Fulfil anyway: they paid the
        # gateway what we asked of them. Loud, because an unrecoverable rupee must never be a quiet
        # one - and ERROR from an `app.payments` logger is classified as a `payment` error by
        # app/admin/errors.py, so this lands on the admin errors page and in its counts without
        # needing an alert of its own. The first version of this called an `alerts.raise_alert` that
        # does not exist: that module is PULL-based - its checks scan for conditions and `fire_due`
        # mails them - so there is nothing to push to, and inventing one here would have failed at
        # the worst possible moment, inside the handler for a payment that had already succeeded.
        log.error("order %s: wallet share of %s paise could not be debited (balance %s) - the order "
                  "IS being fulfilled and the shortfall of Rs %g needs reconciling",
                  order["id"], share, exc.balance_paise, share / 100)
        return None


__all__ = ["settle", "split"]
