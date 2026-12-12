"""The wallet ledger: stored customer money, so every test here is about a number being wrong.

No real person's email appears here. The addresses are synthetic.
"""

import threading
import time

import pytest

from app.payments import wallet

WHO = "wallet-test@example.com"


def test_the_balance_is_the_sum_of_the_entries_and_there_is_no_other_copy_of_it():
    """The first design rule, asserted directly.

    If a balance column is ever added, the two can disagree, and the day they disagree is the day
    somebody's money is wrong with no way to say which number was right. So the balance is a SUM, and
    the schema is checked for the absence of a stored total rather than trusted to stay that way.
    """
    from app import db

    wallet.credit(WHO, 10_000, wallet.TOPUP, key="t:1")
    wallet.credit(WHO, 5_000, wallet.BONUS, key="b:1")
    wallet.debit(WHO, 2_500, key="d:1")
    assert wallet.balance_paise(WHO) == 12_500
    assert sum(e.delta_paise for e in wallet.entries(WHO)) == 12_500

    with db.transaction(write=False) as conn:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(wallet_entries)").fetchall()}
    assert "balance" not in columns and "balance_paise" not in columns, (
        "a stored balance has appeared beside the ledger; they can now disagree")


def test_a_replayed_webhook_credits_once(monkeypatch):
    """Razorpay retries webhooks. The second delivery must change nothing.

    The key is built from the payment id, so the retry builds the same key and the UNIQUE constraint
    refuses it in the database - not in a code path that has to remember to look first.
    """
    first = wallet.credit(WHO, 19_900, wallet.TOPUP, key="pay:pay_ABC123",
                          razorpay_payment_id="pay_ABC123")
    again = wallet.credit(WHO, 19_900, wallet.TOPUP, key="pay:pay_ABC123",
                          razorpay_payment_id="pay_ABC123")
    assert first is not None, "the first credit did not happen"
    assert again is None, "the replay was treated as a new credit"
    assert wallet.balance_paise(WHO) == 19_900
    assert len([e for e in wallet.entries(WHO) if e.kind == wallet.TOPUP]) == 1


def test_a_double_clicked_purchase_debits_once():
    """Two clicks on a slow connection carry the same order id, so they build the same key."""
    wallet.credit(WHO, 60_000, wallet.TOPUP, key="t:dc")
    first = wallet.debit(WHO, 29_900, key="order:o-123", order_id="o-123")
    again = wallet.debit(WHO, 29_900, key="order:o-123", order_id="o-123")
    assert first is not None and again is None
    assert wallet.balance_paise(WHO) == 30_100


def test_two_tabs_cannot_spend_the_same_rupees_even_with_different_keys():
    """THE TEST THE DESIGN EXISTS FOR, and the only one the idempotency key cannot pass for us.

    Two different keys means the UNIQUE constraint has nothing to say: both inserts are legitimate on
    their own. The only thing standing between them and a negative balance is that the check and the
    write happen inside ONE transaction. Read-decide-write would let both threads see the same
    balance and both spend it.

    Real threads and a balance that covers exactly one of the two debits, so if both land the balance
    goes negative - which is the bug stated as a number rather than as a race.
    """
    wallet.credit(WHO, 10_000, wallet.TOPUP, key="t:race")
    results: list = []
    barrier = threading.Barrier(2)

    def spend(n: int) -> None:
        barrier.wait(timeout=10)
        try:
            results.append(("ok", n, wallet.debit(WHO, 10_000, key=f"race:{n}", allow_repeat=False)))
        except Exception as exc:                       # noqa: BLE001 - the refusal is the pass
            results.append(("refused", n, type(exc).__name__))

    threads = [threading.Thread(target=spend, args=(n,)) for n in (1, 2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)

    assert wallet.balance_paise(WHO) >= 0, (
        f"the balance went negative: two tabs spent the same rupees. results={results}")
    succeeded = [r for r in results if r[0] == "ok" and r[2] is not None]
    assert len(succeeded) == 1, f"expected exactly one of the two debits to land, got {results}"
    assert wallet.balance_paise(WHO) == 0


def test_a_debit_beyond_the_balance_is_refused_and_says_both_numbers():
    """Refused, and the exception carries what is held and what was wanted, so the page can offer a
    top-up of exactly the shortfall rather than making the customer work it out."""
    wallet.credit(WHO, 5_000, wallet.TOPUP, key="t:short")
    with pytest.raises(wallet.InsufficientBalance) as caught:
        wallet.debit(WHO, 29_900, key="order:too-big", allow_repeat=False)
    assert caught.value.balance_paise == 5_000
    assert caught.value.wanted_paise == 29_900
    assert wallet.balance_paise(WHO) == 5_000, "a refused debit changed the balance"


def test_a_refund_is_a_new_credit_and_never_an_edited_debit():
    """The debit really happened, so the history must still show it.

    Reversing by deleting or updating the debit would make a customer's statement describe a purchase
    that never occurred, and would make a disputed balance a matter of opinion rather than a list.
    """
    wallet.credit(WHO, 30_000, wallet.TOPUP, key="t:ref")
    wallet.debit(WHO, 29_900, key="order:o-ref", order_id="o-ref")
    wallet.credit(WHO, 29_900, wallet.REFUND, key="refund:o-ref", order_id="o-ref",
                  note="report could not be delivered")
    kinds = [e.kind for e in wallet.entries(WHO)]
    assert kinds.count(wallet.DEBIT) == 1, "the debit was removed; the history no longer matches"
    assert kinds.count(wallet.REFUND) == 1
    assert wallet.balance_paise(WHO) == 30_000


def test_one_inbox_is_one_balance_however_the_address_is_spelled():
    """The identity is the normalised email, the same string the accounts table keys on.

    Without this, a Gmail address with dots or a +tag is a second wallet for the same inbox - and the
    normalisation is what closes the free-trial hole elsewhere, so the two must agree.
    """
    wallet.credit("Asha.Test+wallet@googlemail.com", 10_000, wallet.TOPUP, key="t:norm")
    assert wallet.balance_paise("ashatest@gmail.com") == 10_000


def test_a_zero_entry_is_refused_because_it_would_burn_its_key():
    """A zero says nothing, and it would consume the key - so the real entry that follows with the
    same key would be silently refused, and the money would never arrive."""
    with pytest.raises(wallet.WalletError):
        wallet.credit(WHO, 0, wallet.TOPUP, key="t:zero")
    with pytest.raises(wallet.WalletError):
        wallet.debit(WHO, 0, key="d:zero")


def test_an_unknown_kind_is_refused():
    """`kind` is what the statement and the admin page read; a typo would make an entry nobody can
    explain to a customer."""
    with pytest.raises(wallet.WalletError):
        wallet.credit(WHO, 100, "freebie", key="t:kind")
