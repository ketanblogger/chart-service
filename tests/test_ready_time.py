"""The delivery promise: what "PDF ready in about N minutes" is allowed to be.

THE FALLBACK IS WHAT A DEV DATABASE EXERCISES, which is exactly why these tests exist. Locally there
are no live paid orders, so every page test sees the 15-minute fallback and would stay green no
matter what the measuring code did. Each test here hands the module a POPULATION of orders and
checks the number that comes out.
"""

import math

import pytest

from app.payments import ready_time


def _orders(*minutes, live=1):
    """Paid orders whose generation took the given numbers of minutes."""
    return [{"paid_at": 1_000_000.0, "ready_at": 1_000_000.0 + m * 60, "live": live,
             "status": "paid", "fulfilment": "ready"} for m in minutes]


@pytest.fixture(autouse=True)
def _no_cache():
    ready_time.reset_cache()
    yield
    ready_time.reset_cache()


def _with(monkeypatch, orders):
    from app.admin import orders as admin_orders

    monkeypatch.setattr(admin_orders, "paid_between", lambda start, end: orders)


def test_the_promise_is_the_ninetieth_percentile_and_not_the_median(monkeypatch):
    """A promise the median buyer meets fails one buyer in ten, and the one who waits is the one who
    writes in. Here half the orders take 2 minutes and half take 9: the median says 2 and the page
    says 9.

    (My first version of this test asserted that nine orders at 2 minutes and one at 7 would promise
    7. It promises 2, and correctly - nearest-rank p90 of ten samples is the ninth of them, and only
    a tenth of buyers are above it. The arithmetic was mine to get wrong, not the module's.)"""
    _with(monkeypatch, _orders(2, 2, 2, 2, 2, 9, 9, 9, 9, 9))
    promise = ready_time.promise(now=2_000_000.0)
    assert promise.measured is True
    assert promise.orders == 10
    assert promise.minutes == 9

    from app.admin import metrics

    assert metrics.percentile([2, 2, 2, 2, 2, 9, 9, 9, 9, 9], 0.5) == 2, "the median would have promised 2"


def test_a_part_minute_rounds_up_so_the_page_is_never_rosier_than_the_measurement(monkeypatch):
    _with(monkeypatch, _orders(*[3.2] * 10))
    assert ready_time.promise(now=2_000_000.0).minutes == math.ceil(3.2)


def test_too_few_orders_is_not_a_measurement(monkeypatch):
    """Seven orders is a story about seven orders. It falls back and SAYS it fell back, so a page can
    word the claim honestly and the admin page can show it is not measured yet."""
    _with(monkeypatch, _orders(*[3] * (ready_time.MIN_ORDERS - 1)))
    promise = ready_time.promise(now=2_000_000.0)
    assert promise.measured is False
    assert promise.orders == ready_time.MIN_ORDERS - 1
    assert promise.minutes == 15, "the lateness threshold, not an invented number"


def test_a_measured_promise_is_never_faster_than_the_floor(monkeypatch):
    """Everything generated in twenty seconds. "Ready in about 0 minutes" invites the page to be read
    as instant, and somebody refreshing after forty seconds has not been failed."""
    _with(monkeypatch, _orders(*[0.3] * 12))
    assert ready_time.promise(now=2_000_000.0).minutes == ready_time.FLOOR_MINUTES


def test_a_measured_promise_that_is_bad_is_not_advertised(monkeypatch):
    """Past the ceiling the number is a problem to fix, not a claim to print. It reverts to the
    fallback wording while keeping the measurement, so the admin page can still see the truth."""
    _with(monkeypatch, _orders(*[90] * 12))
    promise = ready_time.promise(now=2_000_000.0)
    assert promise.measured is False
    assert promise.minutes == 15
    assert promise.p90_seconds == 90 * 60, "the bad measurement is still reported, just not printed"


def test_orders_with_no_recorded_duration_are_dropped_not_counted_as_fast(monkeypatch):
    """ready_at is NULL on every order placed before the column existed. Treating those as zero
    would make the promise faster the more unmeasured orders there were."""
    rows = _orders(4, 4, 4, 4, 4, 4, 4, 4, 4) + [{"paid_at": 1_000_000.0, "ready_at": None,
                                                  "live": 1, "status": "paid"}] * 50
    _with(monkeypatch, rows)
    promise = ready_time.promise(now=2_000_000.0)
    assert promise.orders == 9
    assert promise.minutes == 4


def test_the_number_is_cached_so_a_landing_page_does_not_scan_the_table(monkeypatch):
    calls = []

    from app.admin import orders as admin_orders

    def counting(start, end):
        calls.append(1)
        return _orders(*[5] * 10)

    monkeypatch.setattr(admin_orders, "paid_between", counting)
    first = ready_time.promise(now=2_000_000.0)
    again = ready_time.promise(now=2_000_000.0 + 60)
    assert first == again
    assert len(calls) == 1
    # An hour later it is read again, because generation does get slower and the promise has to
    # follow it rather than being pinned by the first page view after a restart.
    ready_time.promise(now=2_000_000.0 + ready_time._CACHE_SECONDS + 1)
    assert len(calls) == 2


def test_a_broken_metric_never_takes_the_page_down(monkeypatch):
    """A landing page must not 500 because a duration could not be read."""
    from app.admin import orders as admin_orders

    def boom(start, end):
        raise RuntimeError("no such column")

    monkeypatch.setattr(admin_orders, "paid_between", boom)
    promise = ready_time.promise(now=2_000_000.0)
    assert promise.measured is False and promise.minutes == 15
