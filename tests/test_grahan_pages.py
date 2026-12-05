"""The eclipse year pages: every figure on them has to be the engine's, and the two questions a
reader actually has must be answered separately.

WHY THIS FILE IS STRICT ABOUT NUMBERS. An eclipse page is checkable: anybody can hold it against an
almanac, and a wrong date or a wrong time is found immediately and remembered. So nothing here
accepts "the page says something plausible" - each assertion compares the page against
app/engine/eclipses.py, which is where the figure came from.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app.engine import eclipses
from app.main import app
from app.web import i18n

client = TestClient(app)
YEAR = i18n.YEAR_PAGES[0]
PATHS = {lang: i18n.url_for("grahan-year", lang, year=YEAR) for lang in ("en", "hi", "mr")}


def _flat(html: str) -> str:
    return " ".join(re.sub(r"(?s)<[^>]+>", " ", html).split())


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_the_page_answers(lang, path):
    page = client.get(path)
    assert page.status_code == 200
    assert len(_flat(page.text).split()) >= 700, "too thin for the query it is for"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_every_eclipse_of_the_year_is_listed_with_its_real_date(lang, path):
    html = client.get(path).text
    computed = eclipses.eclipses(YEAR)
    assert computed, "the engine returned no eclipses for this year"
    for item in computed:
        assert item["date"] in html, f"{path} is missing {item['date']}"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_visible_and_grahan_are_answered_as_two_questions(lang, path):
    """THE WHOLE POINT OF THE PAGE. They are different questions: a penumbral lunar eclipse is
    visible from India and is NOT kept as a grahan, which is why 2027 has three visible and one
    grahan. A page that collapses them into "eclipses in India" is the page everyone else has."""
    html = client.get(path).text
    visible = sum(1 for item in eclipses.eclipses(YEAR) if item["visible_in_india"])
    grahan = sum(1 for item in eclipses.eclipses(YEAR) if item["observed_as_grahan"])
    # The counts must both appear, and the page must not claim they are the same thing.
    assert str(visible) in html and str(grahan) in html
    if visible != grahan:
        # There is at least one visible non-grahan, so the explanation has to be present.
        penumbral = {"en": "penumbral", "hi": "उपच्छाया", "mr": "उपछाया"}[lang]
        assert penumbral in html, f"{path} never explains why a visible eclipse is not a grahan"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_the_city_table_is_there_and_the_national_figure_is_not(lang, path):
    """I GOT THIS WRONG IN WRITING FIRST, which is why it is a test. I reported "partial from India
    at magnitude 0.30" and it was approved back to me as the line the page should carry. It is the
    default city's number: for 2 August 2027 the engine gives Mumbai 0.428 and Delhi 0.169 - two and
    a half times apart for the same eclipse. A single national figure is wrong for both cities.
    """
    html = client.get(path).text
    for item in eclipses.eclipses(YEAR):
        if not item["visible_in_india"] or not item.get("cities"):
            continue
        for city in item["cities"]:
            percent = round(float(city["magnitude"] or 0) * 100)
            assert f"{percent}%" in html, f"{path} lacks {city['city']}'s figure ({percent}%)"
        # And no page-wide magnitude pretending to be the country's.
        flat = _flat(html)
        assert "magnitude 0.3" not in flat and "0.30" not in flat
        break


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_an_eclipse_nobody_here_can_see_gets_no_local_time(lang, path):
    """An em dash, not a time. An eclipse below this horizon has no time here, and printing one
    copied from where it IS visible would send somebody outside to look at nothing."""
    html = client.get(path).text
    hidden = [item for item in eclipses.eclipses(YEAR) if not item["visible_in_india"]]
    if not hidden:
        pytest.skip("every eclipse this year is visible from India")
    for item in hidden:
        assert not (item.get("india_time_ist") or ""), \
            "the engine gave a local time for an eclipse it says is not visible"
    assert "—" in html, "no empty-cell marker anywhere, so a missing time may be rendering blank"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_no_count_is_written_into_the_prose(lang, path):
    """A NUMBER IN PROSE IS A PIN NOBODY TESTS. 2027 has five eclipses, three visible and one
    grahan; 2028 has five, two and two. A sentence built from one year's figures is false on the
    other year's page, and no test would catch it - so the copy must contain no such sentence.
    """
    from app.web.grahan_copy import COPY

    for key, value in COPY[lang].items():
        if not isinstance(value, str):
            continue
        # The only digits allowed in the copy are in a placeholder or a general fact about eclipses
        # ("four to seven a year", "eighteen years" - written as words, not digits).
        digits = re.findall(r"\d+", value.replace("{year}", "").replace("{count}", "")
                            .replace("{solar}", "").replace("{lunar}", "")
                            .replace("{visible}", "").replace("{grahan}", ""))
        assert not digits, f"{lang}.{key} states a number in prose: {digits}"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_it_says_how_to_look_at_a_solar_eclipse_safely(lang, path):
    """The one line on the page that is not about tradition. A page that tells people when to look
    at the Sun owes them this, and it has to be in their own language."""
    html = client.get(path).text
    marker = {"en": "certified solar filter", "hi": "सोलर फ़िल्टर", "mr": "सोलर फिल्टर"}[lang]
    assert marker in html, f"{path} does not say how to look safely"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_it_sells_nothing_against_an_eclipse(lang, path):
    """Eclipse pages are where remedies get sold. This one says plainly that it will not, so the
    promise is worth pinning - and there must be no buy button on it at all."""
    html = client.get(path).text
    assert "data-product" not in html, "something is for sale on an eclipse page"
    flat = _flat(html).lower()
    for claim in ("guaranteed", "will protect you", "दोष दूर"):
        assert claim.lower() not in flat, f"{path} promises {claim!r}"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_faq_schema_and_a_way_into_the_reader_own_chart(lang, path):
    html = client.get(path).text
    assert '"@type": "FAQPage"' in html
    assert html.count('"@type": "Question"') >= 8
    # The honest answer to "does it affect my rashi" needs a chart, so there has to be a route to one.
    assert f'href="{i18n.url_for("kundali", lang)}"' in html
