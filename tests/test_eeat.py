"""Who wrote a page, when it was last touched, and how its numbers were worked out.

These are the signals search guidelines file under experience, expertise, authoritativeness and
trust. The reason to test them is plainer than the acronym: every claim in that block is a factual
claim about how this site works, and a block that keeps asserting the Swiss Ephemeris after somebody
swapped the engine is worse than no block at all.

So these tests check the claims against the code that would make them false, not merely that some
text is present.
"""
from __future__ import annotations

import json
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.rashifal import periods
from app.web import eeat, i18n

client = TestClient(app, base_url="https://rashikundli.com")
YEAR = 2027
ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_every_tree_has_its_own_byline_updated_label_and_method_copy():
    """No tree falls back to English on a live page. The mantra byline had only en and hi."""
    for table in (eeat.BYLINE, eeat.UPDATED_LABEL, eeat.METHOD_HEADING, eeat.METHOD_POINTS):
        assert set(table) == set(i18n.LANGS), (sorted(table), sorted(i18n.LANGS))
    for lang in i18n.LANGS:
        assert len(eeat.METHOD_POINTS[lang]) == len(eeat.METHOD_POINTS["en"]), lang


@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_every_dated_year_page_carries_the_block(lang):
    for rashi in periods.RASHI_SLUGS:
        url = i18n.url_for("rashifal-year", lang, rashi=rashi, year=YEAR)
        html = client.get(url).text
        assert eeat.BYLINE[lang] in html, (url, "byline")
        assert eeat.METHOD_HEADING[lang] in html, (url, "method heading")
        for point in eeat.METHOD_POINTS[lang]:
            assert point[:40] in html, (url, point[:40])


def test_the_byline_names_no_person():
    """The site's standing rule: attribute the decision, not the individual.

    A byline is the obvious place for that rule to be broken, because a byline is where a name
    normally goes - and this repository is public.
    """
    for lang, line in eeat.BYLINE.items():
        assert "editorial" in line.lower() or "संपादकीय" in line, (lang, line)
    assert "Organization" in json.dumps(
        __import__("app.web.seo", fromlist=["seo"]).article("h", "https://x/y", "en", "2027-01-01T00:00:00"))


def test_the_method_box_describes_what_the_engine_actually_does():
    """THE POINT OF THIS FILE. Each claim is checked against the module that would falsify it.

    If somebody switches the ayanamsa or the ephemeris, this fails - which is the only thing that
    stops a trust block from becoming a lie that nobody re-reads.
    """
    core = (ROOT / "app" / "engine" / "core.py").read_text(encoding="utf-8")
    assert "SIDM_LAHIRI" in core, "the method box claims the Lahiri ayanamsa"
    assert "import swisseph" in core, "the method box claims the Swiss Ephemeris"
    english = " ".join(eeat.METHOD_POINTS["en"])
    assert "Swiss Ephemeris" in english and "Lahiri" in english
    # and the claim about eclipse visibility, which the engine computes separately for India
    assert "_seen_from_india" in (ROOT / "app" / "engine" / "eclipses.py").read_text(encoding="utf-8")
    assert "visible" in english.lower()


def test_the_article_schema_carries_datemodified_and_only_where_there_is_an_article(monkeypatch):
    """dateModified is the reason this schema is here: a year page is read months after writing.

    And it is claimed only where a written reading exists. A transit table with no prose on it is not
    an article, and saying it is in markup is exactly what the guidelines single out.
    """
    from app.web import seo

    data = seo.article("Aries 2027", "https://rashikundli.com/horoscope/aries/2027", "en",
                       "2026-11-28T10:00:00", description="d")
    assert data["@type"] == "Article"
    assert data["dateModified"] == "2026-11-28T10:00:00"
    assert data["author"]["name"] == eeat.AUTHOR_NAME
    assert data["inLanguage"] == "en"
    assert len(data["headline"]) <= 110

    # on a page with no stored reading, there is no Article block
    html = client.get(i18n.url_for("rashifal-year", "en", rashi="mesha", year=YEAR)).text
    types = set(re.findall(r'"@type": ?"(\w+)"', html))
    assert "BreadcrumbList" in types
    if "Article" in types:
        # a reading IS stored in this run: then the date must be present, not an empty string
        found = re.search(r'"dateModified": ?"([^"]+)"', html)
        assert found and len(found.group(1)) >= 10, "Article claimed without a usable dateModified"


@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_the_visible_date_and_the_schema_date_are_the_same_value(lang):
    """Two dates on one page is how one of them goes stale.

    Both come from the store's own last_modified, so this asserts the wiring rather than the
    formatting: if the visible date exists, the schema's dateModified exists and starts with the
    same calendar day.
    """
    html = client.get(i18n.url_for("rashifal-year", lang, rashi="mesha", year=YEAR)).text
    visible = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})"', html)
    schema = re.search(r'"dateModified": ?"(\d{4}-\d{2}-\d{2})', html)
    if visible is None and schema is None:
        pytest.skip("no reading stored for this tree in this run")
    assert visible and schema, (bool(visible), bool(schema))
    assert visible.group(1) == schema.group(1)


@pytest.mark.parametrize("lang", list(i18n.LANGS))
def test_the_block_reaches_the_reading_pages_too(lang):
    """A dated month is as much a 2027 page as the year one, and a daily page needs it most.

    THIS TEST WAS ADDED AFTER THE FIRST ONE PASSED WHILE THE SITE WAS WRONG. The block went into
    rashifal_page.html, DESIGN_V2 is on by default, and rashifal_page_v2.html is what readers get -
    so the byline, the date and the method box were invisible on every reading page while
    test_every_dated_year_page_carries_the_block went green against the year page, which has no v2
    variant and therefore served the template I had edited.
    """
    for period in ("today", "monthly", "2027-01"):
        from app.rashifal.periods import DATED_MONTH_LANGS

        if period == "2027-01" and lang not in (DATED_MONTH_LANGS.get(period) or ()):
            continue
        url = i18n.url_for("rashifal-reading", lang, rashi="mesha", period=period)
        html = client.get(url).text
        assert eeat.BYLINE[lang] in html, (url, "byline")
        assert eeat.METHOD_HEADING[lang] in html, (url, "method heading")


def test_both_designs_carry_the_block_wherever_a_reading_is_rendered():
    """Every template that includes the reading body must include the EEAT block as well.

    Derived from the templates on disk rather than from a list typed here, because a list typed here
    is how rashifal_page_v2.html came to be missed. A new design variant is caught the day it lands.
    """
    folder = ROOT / "app" / "web" / "templates"
    renders_a_reading = sorted(
        path for path in folder.glob("*.html")
        if "_rashifal_reading_body.html" in path.read_text(encoding="utf-8"))
    assert len(renders_a_reading) >= 2, [p.name for p in renders_a_reading]
    missing = [path.name for path in renders_a_reading
               if "_eeat.html" not in path.read_text(encoding="utf-8")]
    assert not missing, f"these templates render a reading with no byline or method box: {missing}"


@pytest.mark.parametrize("design", ["v1", "v2"])
def test_the_block_survives_the_design_switch(design):
    """?design=v1 is the rollback path and it has to carry the trust block too."""
    url = i18n.url_for("rashifal-reading", "en", rashi="mesha", period="today")
    html = client.get(f"{url}?design={design}").text
    assert eeat.BYLINE["en"] in html, design
    assert eeat.METHOD_HEADING["en"] in html, design
