"""One wait figure for the whole shop: the buy box and the order page ask the same function.

The decision this tests: never a queue position, round up, and admit a queue only when there is one.
"""

import pytest

from app.payments import order_page, wait_quote


def _order(product="kundali-report", order_id="ord_wait1"):
    return {"id": order_id, "product": product, "kind": "report", "report_id": "r_wait",
            "fulfilment": "pending", "status": "paid", "paid_at": 1796600000.0,
            "language": "en", "amount_paise": 29_900, "messages": 0}


def test_the_two_modules_share_one_range_rather_than_two_copies():
    """These constants lived in both modules for a day. Two dicts with one name in two files is how a
    shop ends up quoting two different waits for one report."""
    assert order_page.WAIT_RANGE is wait_quote.WAIT_RANGE
    assert order_page.DEFAULT_WAIT == wait_quote.WAIT_RANGE["detailed"]


def test_the_buy_box_can_ask_before_an_order_exists():
    """Before payment there is no order, which is the whole reason `wait_for` takes a product id too."""
    quoted = wait_quote.wait_for("kundali-report")
    assert quoted.minutes >= 1
    assert quoted.per_report_minutes >= 1
    assert quoted.minutes == wait_quote.wait_for(_order()).minutes, (
        "the buy box and the order page disagree about the same product")


def test_a_quiet_box_quotes_the_usual_time_and_admits_no_queue():
    quoted = wait_quote.wait_for(_order())
    assert quoted.others == 0
    assert quoted.busy is False
    assert quoted.minutes == quoted.per_report_minutes


def test_a_busy_box_quotes_longer_and_rounds_up(monkeypatch):
    """Nine others at a cap of three is four batches including this one, so four times one report."""
    monkeypatch.setattr(wait_quote, "competing_orders", lambda **kw: 9)
    from app.ai import report as report_module

    monkeypatch.setattr(report_module, "generation_limit", lambda: 3)
    quoted = wait_quote.wait_for(_order())
    one = quoted.per_report_minutes
    assert quoted.cap == 3 and quoted.others == 9
    assert quoted.minutes == one * 4, "the count was not divided across the cap, or not rounded up"
    assert quoted.busy is True


def test_the_quote_never_carries_a_position_in_a_queue():
    """A customer told they are fourth has a number they can only watch, and one a retry can break."""
    quoted = wait_quote.wait_for(_order())
    assert not hasattr(quoted, "position")
    assert "position" not in vars(quoted)


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_every_language_has_the_busy_wording_and_renders_all_three_numbers(lang):
    """The sentence names the others, the adjusted minutes and the usual range. A language missing it
    would silently fall back to wording that denies the queue exists."""
    assert "preparing_busy" in order_page.STATUS[lang], f"{lang} has no busy wording"
    text = order_page.STATUS[lang]["preparing_busy"][1]
    for token in ("{others}", "{minutes}", "{wait}"):
        assert token in text, f"{lang} busy wording is missing {token}"
    rendered = text.replace("{others}", "3").replace("{minutes}", "20").replace("{wait}", "5-10")
    assert "{" not in rendered, f"{lang} left a placeholder unfilled"


def test_the_order_page_says_the_usual_thing_when_nothing_else_is_running():
    """Mentioning a queue of nobody would be noise dressed up as transparency."""
    view = {"kind": "report", "messages": 0, "fulfilment": "pending", "status": "paid",
            "product_name": "Jeevan Darpan"}
    context = order_page.context(_order(), view)
    assert context["info"]["text"], "no wording at all"
    assert "other reports" not in context["info"]["text"]
    assert "{" not in context["info"]["text"], "an unfilled placeholder reached the customer"


def test_the_order_page_admits_the_queue_when_there_is_one(monkeypatch):
    monkeypatch.setattr(wait_quote, "competing_orders", lambda **kw: 7)
    from app.ai import report as report_module

    monkeypatch.setattr(report_module, "generation_limit", lambda: 3)
    view = {"kind": "report", "messages": 0, "fulfilment": "pending", "status": "paid",
            "product_name": "Jeevan Darpan"}
    context = order_page.context(_order(), view)
    text = context["info"]["text"]
    assert "7 other reports" in text, text[:160]
    assert "{" not in text, "an unfilled placeholder reached the customer"
    assert "position" not in text.lower() and "queue" not in text.lower(), (
        "the customer was given a rank")


def test_the_price_side_and_the_order_side_agree_before_anything_is_measured(monkeypatch):
    """WHERE "ONE WAIT FUNCTION" WAS STILL TWO, caught by the sales page's own test failing.

    When there is no measurement yet, `ready_time.promise()` falls back to the lateness threshold the
    proprietor is alerted on, deliberately: a promise nobody has measured should not be rosier than
    the point at which we would call a report late. `wait_quote` fell back to the top of the tier
    range instead. For the detailed report those are 15 and 10, so the shop quoted 15 beside the
    price and 10 on the order page for the same report - the two-numbers problem the single function
    exists to end, surviving inside the function itself.
    """
    from app.payments import ready_time, wait_quote

    minutes, measured = wait_quote.per_report_minutes("kundali-report")
    promise = ready_time.promise()
    if promise.measured:
        import pytest
        pytest.skip("this box has measured orders; the fallback is not in play")

    assert measured is False
    assert minutes >= promise.minutes, (
        f"the order side would quote {minutes} where the price side promises {promise.minutes}")
    top = int(wait_quote.tier_range("kundali-report").split("-")[-1])
    assert minutes >= top, "the fallback undercuts the tier's own range"
    assert minutes == max(promise.minutes, top)


# --- the buy box's second wording, the other half of the decision ----------------------------------
#
# "Usually about Y; right now about X." The buy box has always asked the same function as the order
# page - kundli_report_page's own comment says so - but it used only `minutes`, so while reports were
# being written it quoted ONE number that was quietly the slow one, with nothing to say that it was
# not the usual time. Both figures now come from the same Quote: `per_report_minutes` is the measured
# time for one report alone, `minutes` is what this one would take given the work already in hand.


def _busy(minutes=38, per_report=15, others=4):
    return wait_quote.Quote(minutes=minutes, per_report_minutes=per_report, others=others,
                            cap=3, measured=True, busy=True)


def _ready_line(client, lang):
    from app.web import i18n

    html = client.get(i18n.url_for("kundli-report", lang)).text
    assert 'class="buybox__ready"' in html, f"the buy box line is gone from {lang}"
    return html.split('class="buybox__ready">', 1)[1].split("<", 1)[0]


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_when_nothing_is_being_written_the_plain_line_stands(lang, monkeypatch):
    """The order page's reasoning, applied to the buy box: mentioning a queue of nobody would be noise
    dressed as transparency. An idle box must read as one time, not as a comparison."""
    from fastapi.testclient import TestClient

    from app.main import app

    quiet = wait_quote.Quote(minutes=15, per_report_minutes=15, others=0, cap=3,
                             measured=True, busy=False)
    monkeypatch.setattr(wait_quote, "wait_for", lambda *a, **k: quiet)
    line = _ready_line(TestClient(app), lang)
    assert "15" in line
    for comparison in ("Usually", "आम तौर पर", "सामान्यपणे"):
        assert comparison not in line, line


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_when_reports_are_being_written_both_figures_are_shown(lang, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    monkeypatch.setattr(wait_quote, "wait_for", lambda *a, **k: _busy())
    line = _ready_line(TestClient(app), lang)
    assert "15" in line and "38" in line, line


def test_both_figures_follow_the_quote_rather_than_being_written_down(monkeypatch):
    """BOTH ARMS. A hardcoded pair passes the test above; moving the quote has to move the sentence,
    because the whole point is that the buy box and the order page cannot disagree."""
    from fastapi.testclient import TestClient

    from app.main import app

    monkeypatch.setattr(wait_quote, "wait_for", lambda *a, **k: _busy(minutes=52, per_report=9))
    line = _ready_line(TestClient(app), "en")
    assert "9" in line and "52" in line, line
    assert "38" not in line and "15" not in line, line


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_buy_box_never_implies_a_queue_position(lang, monkeypatch):
    """THE DECISION'S OWN LIMIT, and the reason `others` is documented as company rather than rank. A
    time cannot be read as "you are Nth in line"; a count of other reports beside it invites exactly
    that reading on a page the customer has not paid on yet. The order page may name the count - it is
    talking to somebody whose report is already being written - and this page may not."""
    from fastapi.testclient import TestClient

    from app.main import app

    monkeypatch.setattr(wait_quote, "wait_for", lambda *a, **k: _busy(others=7))
    line = _ready_line(TestClient(app), lang)
    assert "7" not in line, line
    for rank in ("queue", "position", "ahead", "कतार", "रांग", "क्रमांक"):
        assert rank not in line.lower(), line


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_neither_wording_leaves_a_brace_on_the_page(lang, monkeypatch):
    """`usual_minutes` is provided even when nothing is busy, for the reason pages.py already records
    about the small pack: a copy string with an unfilled placeholder is a brace on a live page, and the
    i18n guard fails the whole tree for one. Both states, because only one of them fills it."""
    import re

    from fastapi.testclient import TestClient

    from app.main import app

    for quote in (_busy(), wait_quote.Quote(minutes=15, per_report_minutes=15, others=0, cap=3,
                                            measured=True, busy=False)):
        monkeypatch.setattr(wait_quote, "wait_for", lambda *a, **k: quote)
        assert not re.search(r"\{[a-z_]+\}", _ready_line(TestClient(app), lang))
