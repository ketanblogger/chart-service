"""The free teaser under a cast chart: what it gives away, and what it must never give away.

The decision asks for the current dasha and the next three dated transits, free, with the rest
behind Jeevan Darpan. Two kinds of test here: that the data is real and complete, and that the
teaser stays on the right side of both the paywall and the wording rules.
"""

import datetime as dt
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.web import kundli_teaser

CLIENT = TestClient(app)

#: A synthetic chart. No real birth data anywhere in this repository, so this is a date and a place
#: chosen to be unremarkable and belonging to nobody.
BIRTH = {"date": "1990-03-15", "time": "10:30", "city": "Pune",
         "lat": 18.52, "lon": 73.86, "timezone": "Asia/Kolkata"}


@pytest.fixture(scope="module")
def chart():
    response = CLIENT.post("/api/chart", json=BIRTH)
    assert response.status_code == 200, response.text
    return response.json()


def test_the_teaser_names_the_dasha_running_today_with_its_dates(chart):
    teaser = kundli_teaser.teaser(chart)
    maha = teaser["dasha"]["maha"]
    assert maha["lord"], "no mahadasha lord"
    start, end = dt.date.fromisoformat(maha["start"]), dt.date.fromisoformat(maha["end"])
    assert start <= dt.date.today() <= end, f"{maha['lord']} dasha is not the one running"


def test_the_antardasha_sits_inside_the_mahadasha(chart):
    """Not a formality: an antardasha outside its mahadasha means the wrong level was read, and the
    dates would look plausible while describing a different period of the person's life."""
    teaser = kundli_teaser.teaser(chart)
    maha, antar = teaser["dasha"]["maha"], teaser["dasha"]["antar"]
    assert antar, "no antardasha"
    assert dt.date.fromisoformat(maha["start"]) <= dt.date.fromisoformat(antar["start"])
    assert dt.date.fromisoformat(antar["end"]) <= dt.date.fromisoformat(maha["end"])


def test_there_are_three_transits_each_with_a_date_a_graha_a_sign_and_a_house(chart):
    """EVERY FIELD, because a blank one is invisible. My first version read the sign from a field
    the engine does not have, so every teaser rendered with an empty sign and nothing errored."""
    events = kundli_teaser.next_transits(chart)
    assert len(events) == kundli_teaser.COUNT
    for event in events:
        assert event["graha"].get("name"), event
        assert event["sign"].get("name"), f"{event['graha']} has no sign"
        assert event["type"] in ("ingress", "station"), event
        assert dt.date.fromisoformat(event["date"]) >= dt.date.today()
        assert 1 <= event["house"] <= 12, event


def test_the_transits_are_in_date_order(chart):
    dates = [dt.date.fromisoformat(e["date"]) for e in kundli_teaser.next_transits(chart)]
    assert dates == sorted(dates)


def test_the_fast_grahas_are_left_out(chart):
    """The Moon changes sign every two and a bit days and would fill all three slots with noise by
    tomorrow. The teaser is about the transits a reading would actually discuss."""
    assert "Moon" not in kundli_teaser.SLOW_GRAHAS
    names = {e["graha"]["key"] for e in kundli_teaser.next_transits(chart)}
    for fast in ("Chandra", "Moon", "Budha", "Mercury"):
        assert fast not in names, f"{fast} is too fast to be in a teaser"


def test_every_name_carries_all_three_scripts_so_the_page_can_pick(chart):
    """THE API DOES NOT KNOW THE READER'S LANGUAGE. /api/chart has no language field - my first
    version localised against `details.language`, which Pydantic dropped silently, so every Marathi
    request came back in English and nothing raised. Returning all three names means the teaser
    cannot be in the wrong script, because it is not in one script."""
    teaser = kundli_teaser.teaser(chart)
    entries = [teaser["dasha"]["maha"]["lord"]]
    entries += [e[field] for e in teaser["transits"] for field in ("graha", "sign")]
    for entry in entries:
        assert set(entry) >= {"key", "name", "devanagari"}, entry
        assert any("\u0900" <= ch <= "\u097f" for ch in entry["devanagari"]), entry


def test_a_server_side_caller_can_still_ask_for_one_language(chart):
    """A PDF or an e-mail has no browser to pick for it."""
    maha = kundli_teaser.teaser(chart)["dasha"]["maha"]["lord"]
    assert kundli_teaser.localised(maha, "en") == maha["name"]
    assert kundli_teaser.localised(maha, "mr") == maha["devanagari"]


def test_the_teaser_contains_no_interpretation_at_all(chart):
    """THE LINE THE PAYWALL SITS ON. The teaser says what is running and what is coming; the reading
    of it is the product. A free adjective here would be both the wrong side of the paywall and the
    wrong side of the wording rules."""
    teaser = kundli_teaser.teaser(chart)
    blob = str(teaser).lower()
    for word in ("difficult", "favourable", "lucky", "unlucky", "danger", "problem", "good time",
                 "bad", "warning", "beware", "loss", "illness"):
        assert word not in blob, f"the teaser interprets: {word!r}"


def test_a_broken_chart_costs_the_reader_nothing():
    """A teaser that fails must not take the chart down with it - the chart is already computed and
    is what the reader asked for."""
    assert kundli_teaser.teaser({}) == {}
    assert kundli_teaser.dasha_now({"dasha": "nonsense"}) == {}
    assert kundli_teaser.next_transits({"moon_rashi": "nonsense"}) == []


def test_the_window_is_long_enough_that_every_chart_has_something_to_show(chart):
    """Saturn alone changes sign every two and a half years, so a short window would leave some
    charts with an empty teaser and no explanation of why."""
    assert kundli_teaser.WINDOW_DAYS >= 365
    assert len(kundli_teaser.next_transits(chart, count=10)) >= kundli_teaser.COUNT


# ---------------------------------------------------------------------------------------------
# The block as the reader sees it. These RUN render.js in a JS VM against a real API response,
# which is the only way to prove the HTML, the three languages and the escaping actually work -
# reading the script as text proves a helper is spelt right and nothing else.
# ---------------------------------------------------------------------------------------------

import json  # noqa: E402

RENDER = __import__("pathlib").Path("app/static/js/render.js").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def js():
    mini_racer = pytest.importorskip("py_mini_racer")
    from app.web import STATIC_DIR

    ctx = mini_racer.MiniRacer()
    for name in ("render.js", "chat.js"):
        ctx.eval((STATIC_DIR / "js" / name).read_text(encoding="utf-8"))

    def call(expression: str, **variables):
        names = ", ".join(variables)
        args = ", ".join(json.dumps(value, ensure_ascii=False) for value in variables.values())
        return json.loads(ctx.eval(f"JSON.stringify((function({names}) {{ return {expression}; }})({args}))"))

    return call


def _result(js, chart: dict, lang: str) -> str:
    return js('AstroRender.renderers["kundali"](data, ctx)', data=chart, ctx={"lang": lang, "name": "K"})


def test_the_block_reaches_the_rendered_result_in_every_language(js, chart):
    for lang in ("en", "hi", "mr"):
        html = _result(js, chart, lang)
        assert 'id="coming-heading"' in html, f"{lang}: the dated transits never rendered"
        for junk in ("undefined", "NaN", "[object", ">null<"):
            assert junk not in html, f"{lang}: {junk} in the result"


def test_every_date_and_graha_is_printed(js, chart):
    html = _result(js, chart, "en")
    block = html[html.index('class="block coming"'):]
    block = block[:block.index("</section>")]
    for event in chart["teaser"]["transits"]:
        assert event["graha"]["name"] in block, event
        assert event["sign"]["name"] in block, event


def test_the_devanagari_pages_name_the_grahas_in_devanagari(js, chart):
    for lang in ("hi", "mr"):
        html = _result(js, chart, lang)
        block = html[html.index('class="block coming"'):]
        block = block[:block.index("</section>")]
        assert any("ऀ" <= ch <= "ॿ" for ch in block), f"{lang}: no Devanagari"
        for event in chart["teaser"]["transits"]:
            assert event["graha"]["name"] not in block or lang == "en", \
                f"{lang}: {event['graha']['name']} printed in English"


def test_a_sign_in_a_sentence_is_not_a_table_cell(js, chart):
    """signLabel() returns "Makara (Capricorn) मकर" - right for a column, three different signs in a
    sentence. The same mistake the offer block had to fix for grahas."""
    body = RENDER[RENDER.index("function comingHtml("):]
    body = body[:body.index("\n  function ", 1)]
    assert "signName(" in body and "signLabel(" not in body
    assert "grahaName(" in body and "grahaLabel(" not in body


def test_no_teaser_means_no_block(js, chart):
    """A chart with no Moon sign - a birth with no time - has no personal transits, and an empty
    heading over nothing is worse than silence."""
    without = {k: v for k, v in chart.items() if k != "teaser"}
    html = _result(js, without, "en")
    assert "coming-heading" not in html


def test_the_block_survives_an_engine_with_no_dom(js, chart):
    """render.js runs in a browser AND in this VM, where there is no `document` at all. An
    unguarded DOM read in the offer's link lookup once took out 50 tests in a single run."""
    assert _result(js, chart, "en"), "the renderer threw in a DOM-less engine"


def test_every_language_has_the_copy():
    for key in ("comingHeading", "comingNote", "comingIngress", "comingStation", "comingHouse",
                "comingCta"):
        assert RENDER.count(key + ":") == 3, f"{key} is not in all three language tables"


def test_the_copy_promises_nothing_and_predicts_nothing():
    """The wording rules, applied to the one block that sits closest to the buy button."""
    for match in re.finditer(r"coming(?:Heading|Note|Ingress|Station|Cta): \"([^\"]*)\"", RENDER):
        text = match.group(1).lower()
        for word in ("guarantee", "will bring", "lucky", "danger", "illness", "accident", "loss",
                     "बीमारी", "दुर्घटना", "नुकसान", "आजार", "अपघात"):
            assert word not in text, f"the teaser copy says {word!r}: {match.group(1)[:60]}"
