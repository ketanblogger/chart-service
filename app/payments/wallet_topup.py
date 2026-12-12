"""Putting money INTO the wallet: a Razorpay payment that becomes one ledger credit.

WHY THIS IS NOT A ROW IN `orders`, which was the cheaper option and the wrong one. Reusing the orders
table would have given the whole paid path for free - the webhook, the amount check, the retries. It
would also have made a recharge a SALE, and a recharge is not one. Two consequences decide it:

  * GST. A top-up is money in, not a supply: the tax point and the invoice belong to the moment the
    balance BUYS something. An `orders` row is invoiced, so a recharge there would issue an invoice for
    a supply that has not happened, which is the one thing the decision on this was explicit about.
  * Fulfilment. Every paid order is picked up by `service.fulfil`, which writes a report. A top-up has
    nothing to fulfil, and a product id that happened to mean "no report" would be one typo away from
    generating one - or, worse, from an order that waits forever for a report that cannot exist.

So money-in lives here, separately, and the only thing it produces is a ledger entry.

THE CREDIT HAPPENS ON THE VERIFIED WEBHOOK, NEVER ON THE BROWSER COMING BACK. The return from
checkout is the one signal a customer can replay; the webhook is signed over its raw bytes with a
secret only Razorpay and this server hold. A retried webhook is harmless because the ledger key is
built from the payment id, so the second delivery cannot insert.
"""

from __future__ import annotations

import time
import uuid

from app import db

from . import wallet

#: What a top-up can be waiting on. There is no "failed": an abandoned payment simply stays `created`,
#: because Razorpay telling us nothing is indistinguishable from a customer closing the tab, and
#: inventing a failure for it would be a claim we cannot support.
CREATED, PAID = "created", "paid"

db.register_schema("wallet_topups", """
CREATE TABLE IF NOT EXISTS wallet_topups (
    id                TEXT PRIMARY KEY,
    email             TEXT NOT NULL,          -- NORMALISED, as the ledger and accounts are
    amount_paise      INTEGER NOT NULL,
    currency          TEXT NOT NULL DEFAULT 'INR',
    razorpay_order_id TEXT NOT NULL UNIQUE,
    status            TEXT NOT NULL,
    created_at        REAL NOT NULL,
    paid_at           REAL
);
CREATE INDEX IF NOT EXISTS wallet_topups_email ON wallet_topups (email, created_at);
""")


def validate_amount(paise: int) -> int:
    """The recharge limits, as decided. They bound money IN and say nothing about credits we issue."""
    paise = int(paise)
    if paise < wallet.MIN_TOPUP_PAISE:
        raise wallet.WalletError(
            f"the smallest recharge is Rs {wallet.MIN_TOPUP_PAISE // 100}, got Rs {paise / 100:g}")
    if paise > wallet.MAX_TOPUP_PAISE:
        raise wallet.WalletError(
            f"the largest recharge is Rs {wallet.MAX_TOPUP_PAISE // 100}, got Rs {paise / 100:g}")
    return paise


def start(email: str, paise: int, *, now: float | None = None) -> dict:
    """Create the Razorpay order for a recharge and record it so the webhook can find it.

    Recorded BEFORE the customer is sent to pay, never after: a payment whose row does not exist yet
    is a payment the webhook will call "ignored", and the money would be taken with nothing crediting
    the balance.
    """
    from app.web import accounts

    from . import razorpay

    who = accounts.normalise((email or "").strip())
    if not who:
        raise wallet.WalletError("a recharge needs a signed-in account")
    amount = validate_amount(paise)
    topup_id = uuid.uuid4().hex
    created = razorpay.create_order(amount, receipt=f"wallet-{topup_id[:18]}",
                                    notes={"kind": "wallet_topup", "topup_id": topup_id})
    with db.transaction() as conn:
        conn.execute("INSERT INTO wallet_topups (id, email, amount_paise, currency, "
                     "razorpay_order_id, status, created_at) VALUES (?, ?, ?, 'INR', ?, ?, ?)",
                     (topup_id, who, amount, created["id"], CREATED,
                      now if now is not None else time.time()))
    return {"id": topup_id, "razorpay_order_id": created["id"], "amount_paise": amount}


def by_razorpay_id(razorpay_order_id: str) -> dict | None:
    if not razorpay_order_id:
        return None
    with db.transaction(write=False) as conn:
        row = conn.execute("SELECT * FROM wallet_topups WHERE razorpay_order_id = ?",
                           (razorpay_order_id,)).fetchone()
    return dict(row) if row else None


def for_email(email: str, limit: int = 50) -> list[dict]:
    from app.web import accounts

    who = accounts.normalise((email or "").strip())
    with db.transaction(write=False) as conn:
        rows = conn.execute("SELECT * FROM wallet_topups WHERE email = ? ORDER BY created_at DESC "
                            "LIMIT ?", (who, int(limit))).fetchall()
    return [dict(row) for row in rows]


def credit_paid(topup: dict, payment_id: str, *, now: float | None = None) -> wallet.Entry | None:
    """Turn a verified payment into one ledger credit. Safe to call any number of times.

    THE LEDGER IS THE RECORD, NOT THE STATUS COLUMN. The entry is written first and keyed on the
    payment id; `status` is then updated for the admin page's benefit. If this call dies between the
    two, the customer has their money and the row looks unpaid - which is the right way round, and a
    repeat of this call fixes the row without crediting twice. The other order would show a paid
    top-up with no money in it.
    """
    entry = wallet.credit(topup["email"], int(topup["amount_paise"]), wallet.TOPUP,
                          key=f"topup:{payment_id}", razorpay_payment_id=payment_id,
                          note="wallet recharge", now=now)
    with db.transaction() as conn:
        conn.execute("UPDATE wallet_topups SET status = ?, paid_at = COALESCE(paid_at, ?) "
                     "WHERE id = ?", (PAID, now if now is not None else time.time(), topup["id"]))
    return entry


__all__ = ["CREATED", "PAID", "by_razorpay_id", "credit_paid", "for_email", "start",
           "validate_amount"]
