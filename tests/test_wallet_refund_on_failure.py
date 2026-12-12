"""A paid order that cannot be delivered puts the money back, without anybody noticing first.

Two customers have paid and received nothing. A numerology order was retried five times on 5 November
for an argument no retry could supply; a Kundali report was retried six times on 6 December because
the birth date fell inside the current calendar month. Both were found by eye, a day late, and neither
was refunded automatically.

The ledger is what makes this safe to run every fifteen minutes: `refund_to_wallet` keys the entry
`refund-wallet:<order id>`, `wallet.credit` answers None for a key it has seen, and the customer's
e-mail is sent only on the call that actually moved money.
"""
import time

import pytest

from app import db
from app.payments import service, settle, wallet

PAID_AT = 1_796_000_000.0


@pytest.fixture(autouse=True)
def _db(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_DB", str(tmp_path / "settle.db"))
    yield


def _order(order_id="ord_settle1", *, email="buyer@example.invalid", paise=9900,
           fulfilment="failed", attempts=5, retryable=1, updated_at=PAID_AT, language="en"):
    from app.payments import store  # noqa: F401 - imported for its schema registration

    with db.transaction() as conn:
        conn.execute(
            "INSERT INTO orders (id, token, product, kind, status, amount_paise, currency, "
            "razorpay_order_id, user_id, created_at, updated_at, language, as_of, email, "
            "fulfilment, attempts, next_retry_at, paid_at, retryable, error) "
            "VALUES (?, ?, 'kundali-report-simple', 'report', 'paid', ?, 'INR', ?, 'u1', ?, ?, ?, "
            "'2026-12-06', ?, ?, ?, 0, ?, ?, 'ValueError: boom')",
            (order_id, f"tok_{order_id}", paise, f"rzp_{order_id}", PAID_AT, updated_at, language,
             email, fulfilment, attempts, PAID_AT, retryable))
    from app.payments import store as _store

    return dict(_store.get_order(order_id))


def _sent(box):
    def deliver(to, subject, text):
        box.append((to, subject, text))
        return True
    return deliver


def test_a_failure_that_ran_out_of_retries_is_credited_in_full():
    order = _order()
    box = []
    entry = settle.settle(order, deliver=_sent(box))
    assert entry is not None
    assert wallet.balance_paise("buyer@example.invalid") == 9900
    assert entry.kind == wallet.REFUND
    assert len(box) == 1 and "99" in box[0][1]


def test_settling_twice_credits_once_and_e_mails_once():
    """THE TEST THE DECISION ASKS FOR, and the reason this can run every fifteen minutes. Without it
    this module would be a machine for sending the same apology ninety-six times a day."""
    order = _order()
    box = []
    first = settle.settle(order, deliver=_sent(box))
    second = settle.settle(order, deliver=_sent(box))
    assert first is not None and second is None
    assert wallet.balance_paise("buyer@example.invalid") == 9900
    assert len(box) == 1, box


def test_an_order_that_was_delivered_is_never_credited():
    """The other direction: a report that arrived must not also be refunded."""
    order = _order(fulfilment="ready")
    assert settle.is_unfulfillable(order, time.time()) is False
    assert settle.settle_unfulfillable() == []
    assert wallet.balance_paise("buyer@example.invalid") == 0


def test_the_credit_is_keyed_to_the_e_mail_so_it_is_there_after_signing_in():
    """A customer who paid without an account has no user id to credit. The wallet is keyed by the
    verified order e-mail, so signing in with that address finds the balance already waiting - which
    is what the decision asks for, and it needs no attaching step."""
    order = _order(email="Later.Signin@Example.Invalid")
    assert settle.settle(order, deliver=_sent([])) is not None
    # the same address, however they type it when they sign in
    for typed in ("later.signin@example.invalid", "Later.Signin@Example.Invalid", "  later.signin@example.invalid  "):
        assert wallet.balance_paise(typed) == 9900, typed


def test_an_input_error_gets_a_day_to_be_corrected_first():
    """A mistyped birth date is better fixed than refunded: the customer wanted the report. So a
    failure no retry can fix waits GRACE_SECONDS, and is settled after that."""
    now = PAID_AT + 3600
    fresh = _order("ord_input1", retryable=0, attempts=1, updated_at=PAID_AT)
    assert settle.is_unfulfillable(fresh, now) is False

    stale = _order("ord_input2", retryable=0, attempts=1, updated_at=PAID_AT)
    assert settle.is_unfulfillable(stale, PAID_AT + settle.GRACE_SECONDS + 1) is True


def test_an_order_still_due_a_retry_is_left_alone():
    """It asks service.needs_work rather than restating the retry rule - a second copy of that
    condition is how the two would come to disagree, which is what needs_work's docstring warns."""
    order = _order("ord_retry1", attempts=1, retryable=1)
    assert service.needs_work(order) is True
    assert settle.is_unfulfillable(order, time.time()) is False


def test_an_order_with_no_e_mail_is_not_silently_swallowed():
    """Nothing to credit and nobody to write to. It must not look settled."""
    order = _order("ord_noemail", email="")
    assert settle.settle(order, deliver=_sent([])) is None
    assert settle.settle_unfulfillable() == []


def test_the_full_amount_comes_back_including_gst():
    """`amount_paise` is what was charged, tax included - the customer is not out of pocket for the
    tax on a report they never received."""
    order = _order("ord_gst", paise=29900)
    settle.settle(order, deliver=_sent([]))
    assert wallet.balance_paise("buyer@example.invalid") == 29900


@pytest.mark.parametrize("language", ["en", "hi", "mr"])
def test_the_customer_is_written_to_in_the_language_they_bought_in(language):
    order = _order(f"ord_lang_{language}", language=language)
    box = []
    settle.settle(order, deliver=_sent(box))
    assert len(box) == 1
    _to, subject, body = box[0]
    assert "99" in subject
    # and it offers the original method back, which the wallet terms promise
    assert ("UPI" in body), body


def test_the_sweep_reads_the_whole_order_row():
    """THE BUG THIS FILE FOUND. `unfinished_paid` selects LIST_COLUMNS, which carries neither
    `next_retry_at` nor `retryable`. Passing those rows to `service.needs_work` raised KeyError on
    every candidate - aborting the whole fifteen-minute alerts run, because this sweep runs before
    fire_due - and `retryable` read as its default 1, so an input error would have been settled
    immediately instead of being given its day to be corrected. Both from the same missing columns.
    """
    from app.admin import orders as admin_orders

    _order("ord_sweep1", retryable=0, attempts=1)
    listed = [row for row in admin_orders.unfinished_paid(0, PAID_AT + 10) if row["id"] == "ord_sweep1"]
    assert listed, "the sweep's own query must still find it"
    assert "next_retry_at" not in listed[0] and "retryable" not in listed[0], (
        "if the admin list ever carries these, this test is the record of why the sweep re-reads")
    # and the sweep itself neither raises nor settles it early
    assert settle.settle_unfulfillable(PAID_AT + 10) == []
    assert wallet.balance_paise("buyer@example.invalid") == 0
    # after the grace period it does settle, through the same code path
    assert settle.settle_unfulfillable(PAID_AT + settle.GRACE_SECONDS + 10) == ["ord_sweep1"]
    assert wallet.balance_paise("buyer@example.invalid") == 9900
