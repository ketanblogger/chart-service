"""The wallet: a ledger of entries, whose SUM is the balance. Stored customer money.

TWO RULES DECIDE THIS WHOLE FILE, and both are about money being wrong rather than about tidiness.

THE LEDGER IS THE BALANCE. There is no balance column. The balance is `SUM(delta_paise)` over a
customer's entries, computed at read time. A design with both a ledger and a stored total can have
them disagree, and the day they disagree is the day somebody's money is wrong and nobody can say
which number was right. If the sum is ever too slow - it will not be at this volume - a cached
balance is a later optimisation with its own reconciliation, and never the source of truth.

IDEMPOTENCY IS A KEY, NOT A CHECK. "Read the balance, decide, then write" double-spends under two
tabs, and it does it most reliably on a slow connection where the customer clicks twice. Every entry
carries a `key` with a UNIQUE constraint, so a repeat is refused by the DATABASE rather than by a code
path that has to remember to look. The same property makes a replayed Razorpay webhook harmless: it
carries the same payment id, so it builds the same key, so the second one cannot insert.

NOTHING IS EVER UPDATED OR DELETED. A correction is another entry. The history is the record, which is
what makes a disputed balance answerable - "here is every line, and here is the sum" - rather than a
matter of opinion.

THE IDENTITY IS THE NORMALISED EMAIL, the same string app/web/accounts.py uses as its primary key, via
the same `normalise` function. Keying this on anything else would let one inbox hold two balances.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass

from app import db

#: What an entry can be. `delta_paise` is positive for money in and negative for money out; the kind
#: says WHY, which is what the customer's statement and the admin page read.
TOPUP = "topup"                  # a verified Razorpay recharge
DEBIT = "debit"                  # spent on a report, a question, or part of a purchase
REFUND = "refund"                # money back for something bought, as a credit
BONUS = "bonus"                  # the standing credit after a paid report
GOODWILL = "goodwill"            # a manual adjustment by the proprietor, with a reason
DELIVERY_MISS = "delivery_miss"  # we missed the delivery promise the page showed

KINDS = (TOPUP, DEBIT, REFUND, BONUS, GOODWILL, DELIVERY_MISS)

#: The limits, as set by decision. Recharge only - they do not constrain credits we issue ourselves.
MIN_TOPUP_PAISE = 4_900          # Rs 49
MAX_TOPUP_PAISE = 1_000_000      # Rs 10,000
QUICK_TOPUP_INR = (99, 199, 499, 999)

db.register_schema("wallet", """
CREATE TABLE IF NOT EXISTS wallet_entries (
    id                  TEXT PRIMARY KEY,
    email               TEXT NOT NULL,            -- NORMALISED, as accounts.email is
    delta_paise         INTEGER NOT NULL,         -- + in, - out. Never zero.
    kind                TEXT NOT NULL,
    key                 TEXT NOT NULL UNIQUE,     -- THE idempotency guarantee. Not an index: a constraint.
    note                TEXT NOT NULL DEFAULT '',
    razorpay_payment_id TEXT,
    order_id            TEXT,
    at                  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS wallet_entries_email_at ON wallet_entries (email, at);
""")


class WalletError(Exception):
    """Something about a wallet operation was refused. The message is safe to log, not to show."""


class InsufficientBalance(WalletError):
    """The balance does not cover this debit. Carries both numbers for the caller to offer a top-up."""

    def __init__(self, balance_paise: int, wanted_paise: int) -> None:
        super().__init__(f"balance {balance_paise} does not cover {wanted_paise}")
        self.balance_paise, self.wanted_paise = balance_paise, wanted_paise


class DuplicateEntry(WalletError):
    """This exact entry already exists. NOT an error the caller should usually surface.

    A replayed webhook and a double-clicked button both land here, and in both cases the right
    behaviour is to carry on as if this call had done the work - because an earlier identical call
    did. Callers that want that should use `credit`/`debit`'s `allow_repeat`.
    """


@dataclass(frozen=True)
class Entry:
    id: str
    email: str
    delta_paise: int
    kind: str
    key: str
    note: str
    razorpay_payment_id: str | None
    order_id: str | None
    at: float

    #: What a customer may see about their own money. NOT the whole row: `key` is the idempotency
    #: token this ledger is built on - publishing it would hand out the one string that makes a
    #: credit exactly-once - and `email` is the account asking the question, so echoing it back adds
    #: nothing and puts an address in a response body that did not need to carry one.
    def public(self) -> dict:
        return {"at": self.at, "kind": self.kind, "delta_paise": self.delta_paise,
                "delta_inr": self.delta_paise / 100, "note": self.note or "",
                "order_id": self.order_id}


def _row_to_entry(row) -> Entry:
    return Entry(id=row["id"], email=row["email"], delta_paise=int(row["delta_paise"]),
                 kind=row["kind"], key=row["key"], note=row["note"] or "",
                 razorpay_payment_id=row["razorpay_payment_id"], order_id=row["order_id"],
                 at=float(row["at"]))


def _identity(email: str) -> str:
    from app.web import accounts

    if not email or not email.strip():
        raise WalletError("a wallet entry needs an account")
    return accounts.normalise(email.strip())


def balance_paise(email: str) -> int:
    """The balance: a SUM over entries, never a stored number."""
    who = _identity(email)
    with db.transaction(write=False) as conn:
        row = conn.execute("SELECT COALESCE(SUM(delta_paise), 0) AS total FROM wallet_entries "
                           "WHERE email = ?", (who,)).fetchone()
    return int(row["total"] if row and row["total"] is not None else 0)


def entries(email: str, limit: int = 200) -> list[Entry]:
    """This customer's statement, newest first. The whole history is the record of their money."""
    who = _identity(email)
    with db.transaction(write=False) as conn:
        rows = conn.execute("SELECT * FROM wallet_entries WHERE email = ? ORDER BY at DESC, id DESC "
                            "LIMIT ?", (who, int(limit))).fetchall()
    return [_row_to_entry(row) for row in rows]


def _insert(email: str, delta_paise: int, kind: str, key: str, *, note: str = "",
            razorpay_payment_id: str | None = None, order_id: str | None = None,
            now: float | None = None) -> Entry:
    """One entry, or DuplicateEntry if this key has been used. The UNIQUE constraint decides."""
    import sqlite3

    if kind not in KINDS:
        raise WalletError(f"unknown wallet kind {kind!r}; use one of {KINDS}")
    if not key or not key.strip():
        raise WalletError("every wallet entry needs an idempotency key")
    if delta_paise == 0:
        # A zero entry says nothing and would still consume its key, so a later real entry with the
        # same key would be silently refused.
        raise WalletError("a wallet entry cannot be for zero")
    entry = Entry(id=uuid.uuid4().hex, email=email, delta_paise=int(delta_paise), kind=kind,
                  key=key.strip(), note=note, razorpay_payment_id=razorpay_payment_id,
                  order_id=order_id, at=now if now is not None else time.time())
    try:
        with db.transaction() as conn:
            conn.execute(
                "INSERT INTO wallet_entries (id, email, delta_paise, kind, key, note, "
                "razorpay_payment_id, order_id, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (entry.id, entry.email, entry.delta_paise, entry.kind, entry.key, entry.note,
                 entry.razorpay_payment_id, entry.order_id, entry.at))
    except sqlite3.IntegrityError as exc:
        raise DuplicateEntry(f"wallet entry {key!r} already exists") from exc
    return entry


def balances(limit: int = 200, *, with_zero: bool = False) -> list[dict]:
    """Every account holding a balance, largest first, for the admin page.

    Summed from the entries rather than read from a stored total, for the same reason
    `balance_paise` is: there is no stored total, and a cached one would be a second answer to a
    question the ledger already answers exactly.
    """
    having = "" if with_zero else "HAVING SUM(delta_paise) <> 0"
    with db.transaction(write=False) as conn:
        rows = conn.execute(
            f"SELECT email, SUM(delta_paise) AS balance, COUNT(*) AS entries, MAX(at) AS last_at "  # noqa: S608
            f"FROM wallet_entries GROUP BY email {having} "
            f"ORDER BY SUM(delta_paise) DESC, MAX(at) DESC LIMIT ?", (int(limit),)).fetchall()
    return [{"email": r["email"], "balance_paise": int(r["balance"] or 0),
             "balance_inr": int(r["balance"] or 0) / 100, "entries": int(r["entries"]),
             "last_at": r["last_at"]} for r in rows]


def total_liability_paise() -> int:
    """WHAT WE OWE. Every rupee of unspent balance is a service the customer has paid for and not
    yet received, so this is a liability and not revenue - which is also why the GST invoice belongs
    to the moment the balance is SPENT. The admin page shows it as money owed, deliberately, because
    a wallet total shown beside sales figures reads like income.

    Negative balances cannot exist (`debit` refuses them), so this is a plain sum.
    """
    with db.transaction(write=False) as conn:
        row = conn.execute("SELECT COALESCE(SUM(delta_paise), 0) AS total FROM wallet_entries").fetchone()
    return int(row["total"] or 0)


def new_key() -> str:
    """A fresh ledger key, for an entry with no natural one.

    MOST ENTRIES MUST NOT USE THIS. The key is what makes a credit exactly-once, so it has to be
    derived from the thing being paid for - `topup:<payment id>`, `bonus:<order id>` - and a random
    key would make a retried webhook pay twice. It is right only where the act itself is the event
    and repeating it is a second, deliberate decision: a manual adjustment an admin makes, with a
    reason, having looked at the balance.
    """
    return uuid.uuid4().hex


def credit(email: str, paise: int, kind: str, key: str, *, note: str = "",
           razorpay_payment_id: str | None = None, order_id: str | None = None,
           allow_repeat: bool = True, now: float | None = None) -> Entry | None:
    """Money in. `allow_repeat=True` (the default) makes a replay a no-op rather than an error.

    THE DEFAULT IS DELIBERATE. Every credit path here is driven by something that can legitimately
    arrive twice - a Razorpay webhook retry, a re-fulfilled order, a double-clicked admin button -
    and in all of them "this was already credited" is success, not failure. Returns None when the
    entry already existed, so a caller that cares can tell.
    """
    if paise <= 0:
        raise WalletError(f"a credit must be positive, got {paise}")
    try:
        return _insert(_identity(email), paise, kind, key, note=note,
                       razorpay_payment_id=razorpay_payment_id, order_id=order_id, now=now)
    except DuplicateEntry:
        if allow_repeat:
            return None
        raise


def debit(email: str, paise: int, key: str, *, note: str = "", order_id: str | None = None,
          allow_repeat: bool = True, now: float | None = None) -> Entry | None:
    """Money out, refused if the balance does not cover it.

    THE CHECK AND THE WRITE ARE IN ONE TRANSACTION, which is the only reason this is safe. Reading the
    balance, deciding, and then writing is two statements with a gap, and the gap is where a second
    tab spends the same rupees. The UNIQUE key is the second guard and the stronger one: two clicks
    carrying the same order id cannot both insert, whatever the balances said.
    """
    import sqlite3

    if paise <= 0:
        raise WalletError(f"a debit must be positive, got {paise}")
    who = _identity(email)
    if not key or not key.strip():
        raise WalletError("every wallet entry needs an idempotency key")
    entry = Entry(id=uuid.uuid4().hex, email=who, delta_paise=-int(paise), kind=DEBIT,
                  key=key.strip(), note=note, razorpay_payment_id=None, order_id=order_id,
                  at=now if now is not None else time.time())
    try:
        with db.transaction() as conn:
            row = conn.execute("SELECT COALESCE(SUM(delta_paise), 0) AS total FROM wallet_entries "
                               "WHERE email = ?", (who,)).fetchone()
            held = int(row["total"] if row and row["total"] is not None else 0)
            if held < paise:
                raise InsufficientBalance(held, int(paise))
            conn.execute(
                "INSERT INTO wallet_entries (id, email, delta_paise, kind, key, note, "
                "razorpay_payment_id, order_id, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (entry.id, entry.email, entry.delta_paise, entry.kind, entry.key, entry.note,
                 None, entry.order_id, entry.at))
    except sqlite3.IntegrityError as exc:
        if allow_repeat:
            return None
        raise DuplicateEntry(f"wallet entry {key!r} already exists") from exc
    return entry


def spendable_paise(email: str, price_paise: int) -> int:
    """How much of `price_paise` this balance can cover - for the partial-payment path at checkout.

    Never more than the price and never negative, so a caller can always subtract it from the price
    to get what Razorpay must be asked for.
    """
    return max(0, min(int(price_paise), balance_paise(email)))


__all__ = ["balances", "total_liability_paise", "BONUS", "DEBIT", "DELIVERY_MISS", "DuplicateEntry", "Entry", "GOODWILL",
           "InsufficientBalance", "KINDS", "MAX_TOPUP_PAISE", "MIN_TOPUP_PAISE", "QUICK_TOPUP_INR",
           "REFUND", "TOPUP", "WalletError", "balance_paise", "credit", "debit", "entries",
           "spendable_paise"]
