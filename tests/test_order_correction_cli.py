"""(32c): correcting a paid chart order's birth details from the command line.

The customer can do this on their own order page, and that is the route to prefer. This is for the
case the decision described: the customer replies to an e-mail with the right details and somebody
has to put them in. What these tests hold is that the CLI and the page cannot disagree - the same
refusals, the same re-pinning - and that the values never reach the terminal.
"""
import datetime as dt

import pytest

from app import db
from app.payments import store
from scripts import fulfil_order

PAID_AT = 1796000000.0


def _chart_order(order_id="ord_fixcli", *, fulfilment="failed", attempts=5, status="paid"):
    from app.ai.report import report_id
    from app.payments.service import _birth_from_json

    request = {"births": [{"date": "1998-03-12", "time": "10:30:00", "lat": 18.52, "lon": 73.86,
                           "timezone": "Asia/Kolkata", "city": "Pune"}]}
    births = [_birth_from_json(b) for b in request["births"]]
    rid = report_id("kundali-report-simple", "en", births, dt.date(2026, 12, 6))
    with db.transaction() as conn:
        conn.execute(
            "INSERT INTO orders (id, token, product, kind, status, amount_paise, currency, "
            "razorpay_order_id, user_id, created_at, updated_at, language, as_of, email, "
            "fulfilment, attempts, next_retry_at, paid_at, retryable, error, report_id, request_json) "
            "VALUES (?, ?, 'kundali-report-simple', 'report', ?, 9900, 'INR', ?, 'u1', ?, ?, 'en', "
            "'2026-12-06', 'buyer@example.invalid', ?, ?, 0, ?, 0, 'ValueError: boom', ?, ?)",
            (order_id, f"tok_{order_id}", status, f"rzp_{order_id}", PAID_AT, PAID_AT,
             fulfilment, attempts, PAID_AT, rid, __import__("json").dumps(request)))
    return dict(store.get_order(order_id))


@pytest.fixture(autouse=True)
def _clean():
    with db.transaction() as conn:
        conn.execute("DELETE FROM orders")
    yield


def test_a_corrected_time_is_stored_and_the_order_is_re_queued(capsys):
    order = _chart_order()
    before_rid = order["report_id"]
    assert fulfil_order._correct_chart_birth(order, None, "04:05", None) is not None

    after = store.get_order(order["id"])
    assert after["request"]["births"][0]["time"].startswith("04:05")
    assert after["request"]["births"][0]["date"] == "1998-03-12", "the date must not have moved"
    assert after["fulfilment"] != "failed", "the order was not put back in the queue"
    assert after["report_id"] != before_rid, (
        "the pinned report id did not move - fulfilment would refuse the new chart as 'differs from "
        "the purchased' and write the order off")


def test_the_terminal_never_sees_the_customer_s_details(capsys):
    """It prints into a scrollback, a tmux log or a screen recording. Which FIELDS moved is useful;
    the values are the customer's."""
    order = _chart_order()
    fulfil_order._correct_chart_birth(order, "1999-01-02", "04:05", "Mumbai")
    printed = capsys.readouterr().out
    for secret in ("1999-01-02", "04:05", "1998-03-12", "10:30"):
        assert secret not in printed, f"the terminal printed {secret}"
    assert "time" in printed and "date" in printed, printed


def test_an_unknown_place_is_refused_rather_than_written_in(capsys):
    """The same gate the buying form goes through - a city this system cannot resolve would otherwise
    become an order it can never fulfil."""
    order = _chart_order()
    assert fulfil_order._correct_chart_birth(order, None, None, "Nowhere-at-all-xyzzy") is None
    assert "REFUSED" in capsys.readouterr().out
    assert store.get_order(order["id"])["request"]["births"][0]["city"] == "Pune"


def test_a_delivered_order_is_refused_with_the_page_s_own_reason(capsys):
    """THE TWO ROUTES MUST AGREE. `order_fix.why_not` is what the customer's page asks; asking it here
    too means there is no state in which the page says no and the command line says yes."""
    order = _chart_order(fulfilment="ready")
    assert fulfil_order._correct_chart_birth(order, None, "04:05", None) is None
    assert "REFUSED" in capsys.readouterr().out


def test_an_order_with_no_birth_details_says_so(capsys):
    order = _chart_order()
    with db.transaction() as conn:
        conn.execute("UPDATE orders SET request_json = ? WHERE id = ?", ('{"births": []}', order["id"]))
    assert fulfil_order._correct_chart_birth(dict(store.get_order(order["id"])), None, "04:05", None) is None
    assert "no birth details" in capsys.readouterr().out


def test_correcting_nothing_leaves_the_details_alone():
    """All three arguments absent cannot happen through main (it only calls this when one is given),
    but passing only a place must leave the date and time exactly as sold."""
    order = _chart_order()
    fulfil_order._correct_chart_birth(order, None, None, "Mumbai")
    birth = store.get_order(order["id"])["request"]["births"][0]
    assert birth["date"] == "1998-03-12" and birth["time"].startswith("10:30")
    assert birth["city"] == "Mumbai" and birth["lat"] != 18.52, "the place did not actually move"
