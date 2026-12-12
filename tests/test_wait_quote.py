"""How long THIS order should take, right now - the number the waiting page will quote.

NOT WIRED TO THE PAGE YET. The copy that uses it is one wording decision away, so this covers the
arithmetic and the counting, which are what the wording will rest on.
"""

import pytest

from app.payments import wait_quote

BOOK = {"product": "kundali-report", "kind": "report", "report_id": "r1", "id": "o-book"}
SIMPLE = {"product": "kundali-report-simple", "kind": "report", "report_id": "r2", "id": "o-simple"}


def test_an_unmeasured_quote_uses_the_TOP_of_the_old_range_never_the_bottom():
    """The direction of every rounding in this module, asserted where it is easiest to get backwards.

    With no live sales there is nothing to measure, so the fallback is the hardcoded per-tier range -
    and it must be the top of it. A customer told five minutes who waits ten writes in; one told ten
    who waits five does not.
    """
    assert wait_quote.tier_range(BOOK) == "5-10"
    assert wait_quote.tier_range(SIMPLE) == "3-5"

    # The fallback is now the HIGHER of the tier's top and the price-side promise, which falls back to
    # the lateness threshold the proprietor is alerted on. Before that, this module fell back to the
    # tier top alone while `ready_time` fell back to the threshold, so the shop quoted two different
    # numbers for the same unmeasured report. Both of those are floors and the rule is the same one
    # this test is named for, so the assertion is on the DIRECTION rather than on a number that
    # belongs to whichever floor happens to be higher today.
    from app.payments import ready_time

    threshold = ready_time.promise().minutes
    for subject, top in ((BOOK, 10), (SIMPLE, 5)):
        minutes, measured = wait_quote.per_report_minutes(subject)
        assert measured is False
        assert minutes == max(top, threshold), (subject, minutes, top, threshold)
        assert minutes >= top, "the fallback undercuts the tier's own range"
    # An unknown product gets the longer promise, not the shorter.
    assert wait_quote.tier_range({"product": "nonesuch", "kind": "report", "report_id": "x"}) == "5-10"


def test_the_quote_grows_with_the_queue_and_never_shrinks_below_one_report(monkeypatch):
    """The whole reason this module exists: with a cap, the wait is a property of the queue.

    Checked at the batch boundaries, because that is where an off-by-one hides. With a cap of three,
    this order plus two others is still one batch; plus three others is two.
    """
    monkeypatch.setattr(wait_quote, "competing_orders", lambda **k: 0)
    # ASKED OF THE MODULE, not hardcoded: this test is about the BATCH ARITHMETIC, and writing the
    # per-report figure in by hand made it fail when the fallback changed - for a reason that has
    # nothing to do with batches, which is the thing an off-by-one would hide behind.
    per_report = wait_quote.per_report_minutes(BOOK)[0]
    assert wait_quote.quote(BOOK).minutes == per_report
    assert wait_quote.quote(BOOK).busy is False

    for others, expected_batches in ((1, 1), (2, 1), (3, 2), (5, 2), (6, 3), (26, 9)):
        monkeypatch.setattr(wait_quote, "competing_orders", lambda _o=others, **k: _o)
        quote = wait_quote.quote(BOOK)
        assert quote.minutes == per_report * expected_batches, (
            f"{others} others at a cap of {quote.cap} should be {expected_batches} batch(es), "
            f"got {quote.minutes} minutes for a {quote.per_report_minutes}-minute report")
        assert quote.busy is (expected_batches > 1)
        assert quote.others == others


def test_the_quote_reports_company_and_not_a_position_in_a_line(monkeypatch):
    """The honesty constraint the mechanism forces, pinned so the wording cannot outrun it.

    The cap is a lock, not a queue: whichever waiting order takes a free slot next wins, and there is
    no guaranteed order. So this may say how many are being written alongside, and must never expose
    anything a page could word as "you are ninth". The field is called `others` for that reason, and
    there is deliberately no `position`.
    """
    monkeypatch.setattr(wait_quote, "competing_orders", lambda **k: 8)
    quote = wait_quote.quote(BOOK)
    assert quote.others == 8
    assert not hasattr(quote, "position"), "a position is a promise the lock does not make"
    assert not hasattr(quote, "rank")


def test_an_order_waiting_on_a_retry_timer_is_not_counted_as_competing(monkeypatch):
    """Counting work that is not happening inflates every other customer's quote.

    "Paid and not ready" is the query that already exists and it includes orders whose generation
    FAILED and which are waiting on a retry. One of those is not in line for a slot until its retry
    is due. The rule for that is `service.needs_work`, which this asks rather than re-implements - a
    second copy of the retry condition would be a second place to get it wrong.
    """
    import time

    from app.payments import store

    now = time.time()
    rows = [
        {"id": "a", "fulfilment": "generating", "status": "paid", "lease_until": now + 300,
         "attempts": 0, "next_retry_at": 0},                      # holds a slot
        {"id": "b", "fulfilment": "pending", "status": "paid", "lease_until": 0,
         "attempts": 0, "next_retry_at": 0},                      # in line
        {"id": "c", "fulfilment": "failed", "status": "paid", "lease_until": 0,
         "attempts": 1, "next_retry_at": now + 600},               # NOT in line: retry is not due
        {"id": "d", "fulfilment": "failed", "status": "paid", "lease_until": 0,
         "attempts": 1, "next_retry_at": now - 10},                # in line: retry is due
        {"id": "me", "fulfilment": "pending", "status": "paid", "lease_until": 0,
         "attempts": 0, "next_retry_at": 0},                       # the asking order itself
    ]
    monkeypatch.setattr(store, "unfinished_paid_orders", lambda: rows)
    assert wait_quote.competing_orders(now=now, exclude_id="me") == 3, (
        "expected the live generation, the pending one and the due retry - not the order waiting on "
        "its retry timer, and not the asking order")


def test_the_asking_order_does_not_count_itself(monkeypatch):
    """Otherwise every quote is one report too long, which at a cap of three is a whole batch."""
    from app.payments import store

    rows = [{"id": "me", "fulfilment": "pending", "status": "paid", "lease_until": 0,
             "attempts": 0, "next_retry_at": 0}]
    monkeypatch.setattr(store, "unfinished_paid_orders", lambda: rows)
    assert wait_quote.competing_orders(exclude_id="me") == 0
    assert wait_quote.competing_orders(exclude_id=None) == 1
