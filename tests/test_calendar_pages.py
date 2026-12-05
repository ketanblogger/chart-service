"""Diwali, the year's calendar and the ekadashi list as pages - plus the printable PDF."""
import io
import re

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfReader

from app.engine import festivals as festival_engine
from app.engine import hindu_calendar as calendar
from app.main import app
from app.web import calendar_pages as pages
from app.web.muhurat_year import MONTH_NAMES
from app.web import i18n

YEAR = 2027


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.mark.parametrize("key", ["diwali-year", "hindu-calendar", "ekadashi-year"])
@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_every_page_answers_in_every_tree(client, key, lang):
    response = client.get(i18n.url_for(key, lang, year=YEAR))
    assert response.status_code == 200
    h1 = pages.TITLES[key][lang][0].format(year=YEAR)
    assert f"<h1>{h1}</h1>" in response.text


def test_the_diwali_page_gives_a_window_per_city(client):
    """One time printed for the whole country is wrong for almost all of it: the window is set by
    sunset and the rising sign, and neither is the same in Mumbai and Kolkata."""
    html = client.get(i18n.url_for("diwali-year", "en", year=YEAR)).text
    for city in festival_engine.MAJOR_CITIES:
        assert city in html, city
    times = re.findall(r"<td>(\d{2}:\d{2})</td>", html)
    assert len(times) >= 2 * len(festival_engine.MAJOR_CITIES)
    # ...and they are genuinely different, which is the entire reason for the table.
    assert len(set(times)) > 2


def test_the_diwali_date_is_the_one_the_engine_decided(client):
    answer = festival_engine.windows("lakshmi-puja", YEAR, "Ujjain")
    html = client.get(i18n.url_for("diwali-year", "en", year=YEAR)).text
    assert str(answer["date"].day) in html and str(YEAR) in html


def test_the_calendar_lists_every_festival_the_engine_found(client):
    found = calendar.festivals(YEAR)
    months = pages.by_month(YEAR, "en")
    assert sum(len(month["festivals"]) for month in months) == len(found)
    assert [m["number"] for m in months] == list(range(1, 13))
    html = client.get(i18n.url_for("hindu-calendar", "en", year=YEAR)).text
    for item in found:
        assert item["names"]["en"] in html, item["key"]


def test_the_month_key_is_not_called_items():
    """Jinja resolves `month.items` to the DICT'S OWN .items method before it looks at the key, so a
    template iterating it gets a bound method and raises. A key named after something every mapping
    already has works everywhere except where it is used."""
    month = pages.by_month(YEAR, "en")[0]
    assert "festivals" in month and "items" not in month


def test_the_calendar_carries_the_amavasyas_and_purnimas(client):
    """THE DOT-JOINED RUN IS GONE ON PURPOSE. This asserted at least twenty " · " separators,
    because the dates were printed as "7 Jan · 5 Feb · ..." - the right information in a shape
    nobody can scan, with no weekday, which is the column people actually plan around. They are
    rows now, so the separator count is no longer the evidence; the row count is."""
    html = client.get(i18n.url_for("hindu-calendar", "mr", year=YEAR)).text
    assert pages.COPY["mr"]["amavasya_heading"] in html
    assert pages.COPY["mr"]["purnima_heading"] in html
    dates = len(calendar.amavasyas(YEAR)) + len(calendar.purnimas(YEAR))
    assert len(re.findall(r'<td class="mu-date">', html)) >= dates, "not every date is a row"


def test_the_ekadashi_page_lists_them_all_with_their_paksha(client):
    """ONE ROW PER EKADASHI, NOT PER SUNRISE. This compared the row count against
    len(calendar.ekadashis(YEAR)), which is the number of DAYS the tithi was current at a sunrise -
    25 for 2027, where the year has 24 ekadashis, because 3 and 4 March share one. The pair is now
    a single row carrying both dates, so the row count is the real count."""
    items = calendar.ekadashis(YEAR)
    dates = [item["date"] for item in items]
    shared = sum(1 for first, second in zip(dates, dates[1:]) if (second - first).days == 1)
    html = client.get(i18n.url_for("ekadashi-year", "en", year=YEAR)).text
    assert len(re.findall(r'<td class="mu-date">', html)) == len(items) - shared
    assert "Shukla" in html and "Krishna" in html


def test_every_page_says_which_convention_decided_the_date(client):
    """A family acts on these. Where a panchang can differ by a day, the page says so rather than
    picking one and sounding certain."""
    import html as html_module

    for key in ("diwali-year", "hindu-calendar", "ekadashi-year"):
        for lang in i18n.LANGS:
            page = html_module.unescape(client.get(i18n.url_for(key, lang, year=YEAR)).text)
            assert pages.COPY[lang]["convention"] in page, (key, lang)


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_printable_calendar_is_one_a4_page_with_the_same_dates(client, lang):
    response = client.get(i18n.url_for("hindu-calendar", lang, year=YEAR) + "?print=1")
    assert response.status_code == 200 and response.content.startswith(b"%PDF")
    reader = PdfReader(io.BytesIO(response.content))
    assert len(reader.pages) == 1
    box = reader.pages[0].mediabox
    assert round(float(box.width) / 72 * 25.4) == 210      # A4 and not shrunk to fit
    assert round(float(box.height) / 72 * 25.4) == 297
    text = reader.pages[0].extract_text()
    # PROBES THAT SURVIVE EXTRACTION, not the prettiest names. pypdf reconstructs text from glyph
    # codes, and a Devanagari conjunct often comes back with a replacement character where the
    # ligature was - "मकर संक्रांत" extracts as "मकर  सं\x00ां\x00त". That is a limit of reading
    # the PDF back, not of what is printed on it: the same file renders correctly and the font
    # coverage is asserted elsewhere. So the probes are a month name and a simple word.
    first_month = MONTH_NAMES[lang][0]
    assert first_month in text, f"{first_month!r} missing from the {lang} calendar"
    assert str(YEAR) in text


def test_the_new_pages_are_in_the_internal_link_map():
    from app.blog import links

    for lang in ("en", "hi", "mr"):
        targets = {key for key, _ in links.TERMS[lang].values()}
        assert {"biodata", "muhurat-year", "hindu-calendar", "ekadashi-year",
                "diwali-year"} <= targets, lang


# ---------------------------------------------------------------------------
# ONE EKADASHI IS ONE EKADASHI, however many dates it has.
#
# The page listed twenty-five rows for 2027 where a year has twenty-four, because the tithi on 3 and
# 4 March is current at both sunrises; 2026 has the same on 26 and 27 May. Two unexplained rows side
# by side is the one presentation that is certainly wrong - a reader cannot tell whether they have
# found two fasts or one, and the count on the page contradicted every panchang.
# ---------------------------------------------------------------------------


def _split_days(year: int) -> list[tuple]:
    """Ekadashi dates one day apart, from the engine - the pairs that share one ekadashi."""
    from app.engine import hindu_calendar as hc

    items = [item["date"] for item in hc.ekadashis(year)]
    return [(first, second) for first, second in zip(items, items[1:])
            if (second - first).days == 1]


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_a_split_ekadashi_is_one_row_with_both_dates_labelled(lang, client):
    year = i18n.YEAR_PAGES[0]
    pairs = _split_days(year)
    if not pairs:
        pytest.skip(f"no ekadashi in {year} is current at two sunrises")

    html = client.get(i18n.url_for("ekadashi-year", lang, year=year)).text
    rows = re.findall(r"(?s)<tr>.*?</tr>", html)
    for first, second in pairs:
        holding = [row for row in rows if str(first.day) in row and str(second.day) in row]
        assert holding, f"{first} and {second} are not in one row together"
        row = holding[0]
        # Both traditions named, so a reader knows which date is theirs.
        from app.web.calendar_pages import COPY

        assert COPY[lang]["smarta"] in row, f"the first date is not marked Smarta: {row[:120]}"
        assert COPY[lang]["vaishnava"] in row, f"the second is not marked Vaishnava: {row[:120]}"
        # And no row anywhere holds one of those dates alone.
        alone = [other for other in rows
                 if other is not row and (str(first) in other or str(second) in other)]
        assert not alone, "a split date also appears as a row of its own"


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_page_states_the_number_of_ekadashis_not_the_number_of_rows(lang, client):
    """NEVER TWENTY-FIVE. The tithi filter yields a row per sunrise the tithi was current at, which
    is 25 for 2027; the year has 24 ekadashis. The lede and the meta description both carried the
    filter's number."""
    from app.engine import hindu_calendar as hc

    year = i18n.YEAR_PAGES[0]
    rows_from_filter = len(hc.ekadashis(year))
    real = rows_from_filter - len(_split_days(year))

    html = client.get(i18n.url_for("ekadashi-year", lang, year=year)).text
    assert str(real) in html, f"the page never states {real}"
    if real != rows_from_filter:
        head = html[:html.index("</head>")] if "</head>" in html else html
        assert str(rows_from_filter) not in head, \
            f"the title or meta still claims {rows_from_filter} ekadashis"


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_split_is_explained_in_words_as_well_as_labels(lang, client):
    """A label without an explanation is a puzzle. And the note must NOT imply our single date is
    the only one anyone observes: Vaishnava practice can also shift to dwadashi where dashami
    touches the sunrise, and we do not compute dashami-vedha - so it says to follow your own
    panchang for anything you are fasting on."""
    year = i18n.YEAR_PAGES[0]
    if not _split_days(year):
        pytest.skip("nothing split this year")
    html = client.get(i18n.url_for("ekadashi-year", lang, year=year)).text
    from app.web.calendar_pages import COPY

    note = COPY[lang]["same_ekadashi_note"]
    assert note[:40] in html, "the pair is labelled but never explained"
    marker = {"en": "dashami", "hi": "दशमी", "mr": "दशमी"}[lang]
    assert marker in note, "the note does not admit what we do not compute"


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_tithi_dates_are_a_table_with_the_weekday(lang, client):
    """These were a dot-joined run - "7 Jan · 5 Feb · ..." - with no weekday at all, which is the
    column people plan around. The tithis have no individual names in our panchang, so the weekday
    is the honest second column rather than a name we would have to invent."""
    from app.engine import hindu_calendar as hc

    year = i18n.YEAR_PAGES[0]
    html = client.get(i18n.url_for("hindu-calendar", lang, year=year)).text
    assert "·" not in html.split("fp-tithis")[-1][:2000], "the dates are still a joined run"
    rows = re.findall(r"(?s)<tr>.*?</tr>", html)
    expected = len(hc.amavasyas(year)) + len(hc.purnimas(year))
    assert len(rows) >= expected, f"{len(rows)} rows for {expected} dates"
    # A real weekday, in the reader's own language - not strftime's English.
    from app.engine.muhurta import vara_info

    sample = vara_info(hc.purnimas(year)[0]["date"])
    assert (sample["name"] if lang == "en" else sample["devanagari"]) in html
