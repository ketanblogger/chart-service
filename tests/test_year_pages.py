"""/horoscope/aries/2027 - a permanent address for one year, which the rolling yearly page has not got.

WHY THESE EXIST. /horoscope/{rashi}/yearly is always "this year", so no link and no search result can
point at 2027, and every January its content quietly becomes a different year's. People start searching
"rashifal 2027" in the autumn before it, which is now.

WHAT IS ON THEM is the part that is true before anybody writes a word: where Guru and Shani stand through
the year, as HOUSES counted from that rashi, and the days they move - so the same sky is a different year
for each of the twelve. Every date is a sidereal ingress or station from the same scan the charts use;
these tests check the pages against that scan, not against dates typed into a test.
"""
from __future__ import annotations

import datetime as dt
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from app.engine import transits
from app.main import app
from app.rashifal import year_facts
from app.rashifal.i18n import format_date
from app.web import i18n

client = TestClient(app, raise_server_exceptions=False)

PATHS = [(path, lang, params["rashi"], int(params["year"]))
         for path, key, lang, params in i18n.all_paths() if key == "rashifal-year"]
YEAR = i18n.YEAR_PAGES[0]


def test_there_is_one_for_every_rashi_in_the_trees_that_publish_it():
    """Not "every tree" any more: Hindi and Marathi 301 /<rashi>/<year> to the rolling yearly
    reading, which carries the same transit table plus the written text. English keeps its pages -
    no English 2027 reading is being written, so there the table is the only answer that tree has.

    Both constants are asserted non-empty first: the multiplication is 0 == 0 if either is emptied,
    so clearing one would delete every page and leave this green.
    """
    assert i18n.YEAR_PAGES, "no years are published; these pages do not exist"
    assert i18n.YEAR_PAGE_LANGS, "no tree publishes them; these pages do not exist"
    assert len(PATHS) == 12 * len(i18n.YEAR_PAGE_LANGS) * len(i18n.YEAR_PAGES), len(PATHS)
    assert {lang for _, lang, _, _ in PATHS} == set(i18n.YEAR_PAGE_LANGS)


@pytest.mark.parametrize("path, lang, rashi, year", PATHS)
def test_every_one_of_them_answers(path, lang, rashi, year):
    assert client.get(path).status_code == 200, path


@pytest.mark.parametrize("path, lang, rashi, year", PATHS)
def test_the_year_is_in_the_title_and_the_heading(path, lang, rashi, year):
    """A permanent page whose title does not name its year is indistinguishable, in a result list, from
    the rolling page it exists to replace."""
    html = client.get(path).text
    title = re.search(r"<title>(.*?)</title>", html, re.S)
    h1 = re.search(r"<h1>(.*?)</h1>", html, re.S)
    assert title and str(year) in title.group(1), (path, title.group(1) if title else None)
    assert h1 and str(year) in h1.group(1), (path, h1.group(1) if h1 else None)


@pytest.mark.parametrize("path, lang, rashi, year", PATHS)
def test_the_title_fits_a_search_result(path, lang, rashi, year):
    title = re.search(r"<title>(.*?)</title>", client.get(path).text, re.S)
    assert title and len(title.group(1).strip()) <= 60, (path, len(title.group(1).strip()))


# ---- the two route families must not shadow each other -----------------------------------------------

@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_a_period_slug_is_still_a_period_and_a_year_is_still_a_year(lang):
    """"/horoscope/aries/2027" and "/horoscope/aries/today" are the same shape. The year route is typed
    as an int and registered first, so neither can be read as the other - rather than relying on an
    unknown period happening to 404, which would make the families depend on registration order."""
    for period in i18n.PERIOD_KEYS:
        path = i18n.url_for("rashifal-reading", lang, rashi="mesha", period=period)
        assert client.get(path).status_code == 200, path
    assert client.get(i18n.url_for("rashifal-year", lang, rashi="mesha", year=YEAR)).status_code == 200


@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_a_year_without_a_page_is_not_served(lang):
    """Only the years in the registry. A page for 2099 would be an empty promise with a real URL -
    and a 301 to one is worse, because it asserts the promise was once kept.

    This test earned its place. The redirect added for the Hindi and Marathi trees matched any
    integer, so /hi/rashifal/mesh/2099 and /hi/rashifal/mesh/9999 both answered "moved permanently",
    inventing an unbounded space of URLs that all claimed to have existed. English was right for
    free because it resolves through the registry. Checked WITHOUT following redirects, since a 301
    to a real page would otherwise read as a 200 here.
    """
    root = i18n.PAGES["rashifal-year"][lang].split("/{rashi}")[0]
    slug = i18n.rashi_slug("mesha", lang)
    for year in (2099, 9999):
        response = client.get(f"{root}/{slug}/{year}", follow_redirects=False)
        assert response.status_code == 404, (lang, year, response.status_code,
                                             response.headers.get("location"))


# ---- the dates are the ephemeris's ------------------------------------------------------------------

@pytest.mark.parametrize("rashi", list(i18n.RASHI_KEYS))
def test_every_turn_on_the_page_is_a_real_ingress_or_station(rashi):
    index = i18n.RASHI_KEYS.index(rashi) + 1
    facts = year_facts.for_rashi(index, YEAR)
    events = transits.transit_events(dt.datetime(YEAR, 1, 1), dt.datetime(YEAR + 1, 1, 1),
                                     grahas=list(year_facts.SLOW))
    real = {dt.datetime.fromisoformat(e["datetime"]).date() for e in events}
    assert facts["turns"], rashi
    for turn in facts["turns"]:
        assert turn["date"] in real, (rashi, turn["date"])


@pytest.mark.parametrize("rashi", list(i18n.RASHI_KEYS))
def test_the_houses_are_counted_from_this_rashi_and_differ_between_signs(rashi):
    """The same transit is a different year for each of the twelve. If the houses came out the same for
    every sign, they would be being read from the sign itself rather than from the reader's rashi."""
    index = i18n.RASHI_KEYS.index(rashi) + 1
    mine = year_facts.for_rashi(index, YEAR)
    other = year_facts.for_rashi((index % 12) + 1, YEAR)
    assert [s["house"] for s in mine["stays"]] != [s["house"] for s in other["stays"]], rashi
    for stay in mine["stays"]:
        assert 1 <= stay["house"] <= 12, stay


@pytest.mark.parametrize("rashi", list(i18n.RASHI_KEYS))
def test_the_stays_cover_the_whole_year_with_no_gap(rashi):
    """A year with a hole in it means a graha vanished for a while."""
    index = i18n.RASHI_KEYS.index(rashi) + 1
    facts = year_facts.for_rashi(index, YEAR)
    for graha in year_facts.SLOW:
        spans = [s for s in facts["stays"] if s["graha"]["key"] == graha or s["graha"].get("name")]
    for graha_name in {s["graha"]["name"] for s in facts["stays"]}:
        spans = sorted((s for s in facts["stays"] if s["graha"]["name"] == graha_name),
                       key=lambda s: s["start"])
        assert spans[0]["start"] == dt.date(YEAR, 1, 1), (rashi, graha_name, spans[0])
        assert spans[-1]["end"] == dt.date(YEAR, 12, 31), (rashi, graha_name, spans[-1])
        for before, after in zip(spans, spans[1:]):
            assert before["end"] == after["start"], (rashi, graha_name, before, after)


@pytest.mark.parametrize("path, lang, rashi, year", PATHS)
def test_the_dates_on_the_page_are_the_dates_the_engine_gave(path, lang, rashi, year):
    index = i18n.RASHI_KEYS.index(rashi) + 1
    facts = year_facts.for_rashi(index, year)
    html = client.get(path).text
    for turn in facts["turns"][:4]:
        assert format_date(turn["date"].isoformat(), lang) in html, (path, turn["date"])


@pytest.mark.parametrize("path, lang, rashi, year", PATHS)
def test_no_iso_date_is_shown_to_a_reader(path, lang, rashi, year):
    """2027-08-02 is not a date a reader should have to parse; "2 August" is.

    THE datetime ATTRIBUTE IS EXEMPT, and only that one. <time datetime="2026-11-28"> exists to put
    a machine-readable date beside a human-readable one - it is what the element is for, and the
    text the reader sees is still the formatted date. Stripping it is narrower than relaxing the
    pattern: an ISO date anywhere else inside <main>, including in any other attribute, still fails.
    """
    body = re.search(r"<main.*?</main>", client.get(path).text, re.S)
    assert body, path
    visible = re.sub(r'\sdatetime="[^"]*"', "", body.group(0))
    assert not re.search(r"\b\d{4}-\d{2}-\d{2}\b", visible), path


@pytest.mark.parametrize("path, lang, rashi, year", [p for p in PATHS if p[1] in ("hi", "mr")])
def test_a_devanagari_page_names_the_grahas_in_devanagari(path, lang, rashi, year):
    """The engine returns "Jupiter", "Guru" and "गुरु", and the first version printed the middle one
    everywhere - so a Hindi page read "Guru Simha" in Latin letters inside a Devanagari table."""
    html = client.get(path).text
    table = re.search(r'<table class="copy-table">(.*?)</table>', html, re.S)
    assert table, path
    assert not re.search(r"<td>(Guru|Shani|Rahu|Simha|Karka|Mesha|Meena)</td>", table.group(1)), path


# ---- what the reader gets ---------------------------------------------------------------------------

@pytest.mark.parametrize("path, lang, rashi, year", PATHS)
def test_it_says_whether_sade_sati_touches_this_sign_in_this_year(path, lang, rashi, year):
    html = client.get(path).text
    assert 'id="sade"' in html, path
    assert i18n.url_for("sade-sati-rashi", lang, rashi=rashi) in html, path


@pytest.mark.parametrize("path, lang, rashi, year", PATHS)
def test_it_does_not_pretend_the_written_reading_exists_yet(path, lang, rashi, year):
    """The dates are final and the prose is not written. Saying which is which is the difference between
    an honest early page and a stub pretending to be a reading."""
    html = client.get(path).text
    assert "Swiss Ephemeris" in html, path


@pytest.mark.parametrize("path, lang, rashi, year", PATHS)
def test_it_offers_the_chart_and_the_astrologer(path, lang, rashi, year):
    html = client.get(path).text
    assert i18n.url_for("kundali", lang) in html, path
    assert i18n.url_for("consultation", lang) in html, path


@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_the_rolling_yearly_page_links_the_permanent_one(lang):
    """A page nothing links to is one the crawler reaches late or never, and the reader of "this year" is
    the likeliest reader of next year."""
    # ONLY WHERE THAT URL IS A PAGE. In Hindi and Marathi it 301s back to the page being rendered,
    # so a link would point the reader at a redirect to where they already are - and an internal
    # link to an unpublished URL is what the link checker exists to catch. Where it IS a page, the
    # link must still be there, which is the half of this test that still bites.
    for rashi in i18n.RASHI_KEYS:
        html = client.get(i18n.url_for("rashifal-reading", lang, rashi=rashi, period="yearly")).text
        for year in i18n.YEAR_PAGES:
            target = i18n.url_for("rashifal-year", lang, rashi=rashi, year=year)
            if lang in i18n.YEAR_PAGE_LANGS:
                assert target in html, (lang, rashi)
            else:
                assert target not in html, (lang, rashi, "links a URL that only redirects")


@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_the_dated_year_url_is_how_every_reading_page_links_the_year(lang):
    """It used to be absent from the other reading pages, because "the year" meant /varshik there.

    The dated url IS the year link now - the rolling slug redirects to it - so finding it in the
    monthly page's period nav is the change working, not clutter. What would be clutter is linking
    both, and tests/test_rashifal_dated_months.py is the one that refuses that.
    """
    from app.rashifal.periods import DATED_YEAR_LANGS

    html = client.get(i18n.url_for("rashifal-reading", lang, rashi="mesha", period="monthly")).text
    dated = i18n.url_for("rashifal-year", lang, rashi="mesha", year=YEAR)
    rolling = i18n.url_for("rashifal-reading", lang, rashi="mesha", period="yearly")
    if lang in (DATED_YEAR_LANGS.get(str(YEAR)) or ()):
        assert dated in html, (lang, "the year link should be the dated page")
        assert f'href="{rolling}"' not in html, (lang, "and not the slug that redirects to it")
    else:
        assert f'href="{rolling}"' in html, (lang, "undeclared trees still link their rolling page")


def test_they_are_in_the_sitemap():
    sitemap = client.get("/sitemap.xml").text
    for path, _lang, _rashi, _year in PATHS:
        assert path in sitemap, path


def test_adding_a_year_is_one_line():
    """YEAR_PAGES is the whole switch: the pages, the sitemap entries, the hreflang and the links from the
    rolling page all follow from it. A second year must not need a second route or a second template."""
    # Same vacuity: sorted(()) == () and all(... for ... in ()) is True.
    assert i18n.YEAR_PAGES, "no years are published"
    assert i18n.YEAR_PAGES == tuple(sorted(i18n.YEAR_PAGES))
    assert all(isinstance(year, int) for year in i18n.YEAR_PAGES)
    refs = [ref for ref in i18n.all_pages() if ref.key == "rashifal-year"]
    assert len(refs) == 12 * len(i18n.YEAR_PAGES) and refs


@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_every_dated_year_page_renders_in_every_tree(lang):
    """All twelve, in this tree, answering 200 with the reading on them.

    THIS IS THE TEST THAT WAS MISSING. Twelve English year readings were written, validated and
    stored, and every one of those pages answered 500: the FAQ had been written as {"q": ..., "a":
    ...} dicts where the renderer wants [question, answer] pairs, and pair[0] on a dict raises
    KeyError. Every content check passed - the prose was right, the dates were right, the similarity
    was clean - because the validators read text and nobody rendered a page.

    A dict with two keys even satisfied the `len(pair) == 2` guard that exists to skip bad entries,
    which is the detail worth remembering: a shape check that counts members is not a shape check.

    generate.structure_problems now refuses that shape at the door. This renders the pages, which is
    the only check that would have caught it whatever shape the next mistake takes.
    """
    from app.rashifal.periods import DATED_YEAR_LANGS, RASHI_SLUGS

    declared = DATED_YEAR_LANGS.get(str(YEAR)) or ()
    for rashi in RASHI_SLUGS:
        path = i18n.url_for("rashifal-year", lang, rashi=rashi, year=YEAR)
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code)
    assert declared, "no tree publishes a dated page; this test would prove less than it looks"


@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_a_stored_dated_year_reading_actually_reaches_the_page(lang):
    """With a real payload in the store, the page carries it - not the transit table alone.

    The suite runs against an empty database, so the test above can only prove that the pages answer
    200. It would have caught the FAQ-shape 500, and it would NOT catch a reading that is stored and
    silently not rendered - which is the other half of the same risk. So this one stores one of the
    twelve real payloads and reads the page back.

    The payload comes from content/rashifal/ rather than being invented here, because a fixture
    written to match the renderer proves only that the fixture matches the renderer.
    """
    import importlib.util
    import json
    import sys

    root = pathlib.Path(__file__).resolve().parents[1]
    path_to_payload = (root / "content" / "rashifal"
                       / ("mesha-2027-en.json" if lang == "en" else "mesha-2027.json"))
    payload = json.loads(path_to_payload.read_text(encoding="utf-8"))
    content = payload["content"].get(lang)
    if content is None:
        pytest.skip(f"no {lang} reading in {path_to_payload.name}")

    # Stored through the LOADER'S OWN path, not a hand-rolled save_page call. save_page needs the
    # window, the brief hash and the model, and a test that assembles those itself is a test of the
    # test's assembly. This is the function the deploy line runs.
    spec = importlib.util.spec_from_file_location(
        "_handwritten_for_test", root / "scripts" / "rashifal_handwritten.py")
    handwritten = importlib.util.module_from_spec(spec)
    sys.modules["_handwritten_for_test"] = handwritten
    spec.loader.exec_module(handwritten)
    handwritten._store({**payload, "content": {lang: content}})

    from app.rashifal.periods import DATED_YEAR_LANGS

    url = i18n.url_for("rashifal-year", lang, rashi="mesha", year=YEAR)
    response = client.get(url)
    assert response.status_code == 200, (url, response.status_code)
    visible = len(re.sub(r"<[^>]+>", " ", response.text).split())
    first_question = content["faq"][0][0]

    if lang not in (DATED_YEAR_LANGS.get(str(YEAR)) or ()):
        # WITHHOLDING HAS TO ACTUALLY WITHHOLD, and this is the half that proves it. The twelve
        # English readings are written and stored while "en" is deliberately absent from the
        # declaration, pending the Saturn check - so the page must show the transit table and NOT
        # the reading. A stored-but-unpublished reading that leaked onto the page would make the
        # declaration decorative.
        assert visible < 1500, f"{url} rendered {visible} words; an undeclared reading is leaking"
        assert first_question[:40] not in response.text, "an undeclared FAQ is on the page"
        return

    assert visible > 1500, f"{url} rendered {visible} words; the stored reading is not reaching it"
    # a question from the stored FAQ is on the page, which is what the dict-shaped payload broke
    assert first_question[:40] in response.text, "the FAQ is stored but not rendered"


def test_a_faq_written_as_dicts_is_refused_before_it_can_be_stored():
    """The door the twelve English pages walked through, now shut.

    Pinned separately from the render test because the two catch it at different moments: this one
    stops a bad payload being stored, and the render test catches whatever the next bad shape is.
    """
    from app.rashifal.generate import structure_problems

    brief = {"period": {"slug": "yearly"}, "events": [], "eclipses": [], "months": [],
             "rashi": {"name": "Mesha"}}
    page = {"headline": "h", "summary": "s", "overview": "o", "sections": {}}

    def faq_problems(faq):
        return [problem for problem in structure_problems({**page, "faq": faq}, "en", brief)
                if "faq" in problem]

    assert faq_problems([{"q": "question", "a": "answer"}]), "a dict FAQ entry must be refused"
    assert not faq_problems([["question", "answer"]]), "a proper pair must pass"
    assert faq_problems([["question", "   "]]), "a blank answer must be refused"
    assert faq_problems([["question", "answer", "extra"]]), "a three-part entry must be refused"
    assert faq_problems("not a list")


def test_a_dated_year_reading_can_never_be_served_as_another_year():
    """THE PROPERTY THE PER-YEAR KEYS EXIST FOR, asserted rather than assumed.

    Before this, a yearly reading was stored under the period "yearly" - one row per rashi, rewritten
    every January. The 2027 pages were written months ahead, so that single row could not hold both
    the reading being served and the one being prepared, and a page dated 2027 could end up showing
    text written for a different year. The fix was to key the row by the year itself: the period IS
    "2027", and base_period() maps it back to "yearly" for everything that cares about shape.

    So the isolation is a property of the key, and this is the test of it: a reading stored for one
    year must not come back when another year asks, and must not come back as the rolling page
    either. Nothing here renders a URL, because a year that is not declared has no route - the
    leak this prevents would happen at the store, not at the router.
    """
    from app.rashifal import store
    from app.rashifal.periods import base_period, is_dated_year

    rashi = "vrishchika"
    marker = "a sentence that exists only in this test's 2027 row"
    saved = store.get_page(rashi, "2027")

    try:
        store.save_page(
            rashi, "2027",
            period_start="2027-01-01", period_end="2027-12-31",
            generated_at="2026-11-29T00:00:00+00:00", model="test", brief_hash="x" * 8,
            content={"en": {"summary": marker, "sections": [], "faq": []}},
            brief={}, meta={})

        # The year it was written for finds it.
        here = store.get_page(rashi, "2027")
        assert here is not None, "the row was not stored at all"
        assert marker in str(here["content"]), "stored under 2027 but not readable as 2027"

        # No other year does, and neither does the rolling page - which is the whole point.
        for other in ("2026", "2028", "2029", "yearly"):
            assert store.get_page(rashi, other) is None or marker not in str(
                store.get_page(rashi, other)["content"]), f"the 2027 reading leaked into {other}"

        # And the shape machinery still treats it as a yearly reading, because that is the other
        # half: isolating the row must not make the page forget what kind of reading it is.
        assert is_dated_year("2027") and base_period("2027") == "yearly"
    finally:
        # Cleaned up whatever the assertions did, so this test cannot change what the next one sees.
        from app import db

        with db.transaction(write=True) as conn:
            conn.execute("DELETE FROM rashifal_pages WHERE rashi = ? AND period = ?",
                         (rashi, "2027"))
        assert saved is None or store.get_page(rashi, "2027") is None


def test_the_year_pages_link_the_report_without_touching_the_generated_reading():
    """TWELVE SIGNS, THREE TREES, AND NOT ONE WORD INSIDE THE READING.

    The per-sign year pages have no prose sections of their own: the career and marriage text IS the
    stored reading, so putting a sentence "at the end of the career section" would have meant
    editing generated content and re-running it through the content checks. The sentence lives in
    the page's own chart block instead - the part that already says your own chart tells you more
    than your sign does - which is chrome, not reading.

    It has to be a real anchor, too. `extra` values are printed escaped, so a plain string with an
    <a> renders as visible angle brackets; this one is a markupsafe.Markup and the test checks the
    rendered page rather than the copy.
    """
    import re

    from fastapi.testclient import TestClient

    from app.main import app
    from app.web import i18n

    client = TestClient(app)
    year = i18n.YEAR_PAGES[0]
    for lang in i18n.LANGS:
        if lang not in i18n.page_langs("rashifal-year"):
            continue
        target = i18n.url_for("kundli-report", lang)
        for rashi in i18n.RASHI_KEYS:
            path = i18n.url_for("rashifal-year", lang, rashi=rashi, year=year)
            html = client.get(path).text
            body = re.sub(r"(?is)<(nav|footer|header)[^>]*>.*?</\1>", " ", html)
            assert f'href="{target}"' in body, f"{path} does not link {target}"
            assert "&lt;a href" not in html, f"{path} renders the anchor as text"
