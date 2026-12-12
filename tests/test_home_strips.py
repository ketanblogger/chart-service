"""The two strips the home page gained: today's panchang, and the 2027 banner.

Both are blocks that go stale or go missing silently, which is what these are about. A seasonal
insert that outlives its season, a panchang that prints yesterday's tithi, and a partial that was
added to only one of the two designs - the offers band shipped into the rollback template alone and
was invisible on the live site while every test passed.
"""

import datetime as dt
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.web import offer_2027, panchang

CLIENT = TestClient(app)
HOMES = {"en": "/", "hi": "/hi", "mr": "/mr"}


def _home(lang: str, design: str = "") -> str:
    response = CLIENT.get(HOMES[lang] + design)
    assert response.status_code == 200, (lang, design, response.status_code)
    return response.text


# ---- today's panchang -------------------------------------------------------------------------

def test_the_strip_is_on_the_home_page_in_both_designs_and_every_language():
    for lang in HOMES:
        for design in ("", "?design=v1", "?design=v2"):
            assert 'id="panchang-strip-heading"' in _home(lang, design), (lang, design)


def test_the_strip_shows_all_five_limbs_because_that_is_what_a_panchang_is():
    """"Panchang" means five limbs. Three of them and an ellipsis is a strip of something else."""
    for lang in HOMES:
        built = panchang.strip(lang)
        assert len(built["limbs"]) == 5, (lang, built["limbs"])
        for limb in built["limbs"]:
            assert limb["label"] and limb["name"], (lang, limb)


def test_the_strip_and_the_full_page_can_never_print_different_tithis():
    """NOT A SECOND IMPLEMENTATION. The strip reads the same view() the page renders - the failure
    this prevents is invisible precisely because both would look right on their own."""
    for lang in HOMES:
        city = panchang.resolve_city(None, lang)
        model = panchang.view(dt.date.today(), city, lang)
        built = panchang.strip(lang)
        assert [limb["name"] for limb in built["limbs"]] == [limb["name"] for limb in model["limbs"]]


def test_the_strip_is_todays_and_cannot_serve_yesterdays_from_a_cache():
    """The cache key carries the date, so a process alive across midnight cannot print yesterday."""
    panchang._STRIP_CACHE.clear()
    today = panchang.strip("en")
    yesterday = panchang.strip("en", dt.date.today() - dt.timedelta(days=1))
    assert today["limbs"] != yesterday["limbs"] or today["sunrise"] != yesterday["sunrise"]
    assert panchang.strip("en") == today, "the cache returned the wrong day"


def test_the_devanagari_pages_name_their_city_and_their_dates_in_their_own_script():
    """A lone Latin word in a Devanagari line is the thing a reader notices first, and the home page
    is the most visited page on the site."""
    for lang in ("hi", "mr"):
        built = panchang.strip(lang)
        assert any("ऀ" <= ch <= "ॿ" for ch in built["city"]), built["city"]
        for limb in built["limbs"]:
            if limb["ends_at"] and any(ch.isalpha() for ch in limb["ends_at"]):
                assert any("ऀ" <= ch <= "ॿ" for ch in limb["ends_at"]), limb


def test_the_strips_link_says_where_it_goes():
    """It first read the panchang page's "More for today" heading, which as a link on the home page
    names nothing at all."""
    for lang in HOMES:
        built = panchang.strip(lang)
        assert built["href"] == __import__("app.web.i18n", fromlist=["x"]).url_for("panchang", lang)
        assert len(built["more"].split()) >= 3, built["more"]


# ---- the 2027 banner --------------------------------------------------------------------------

def test_the_banner_is_on_the_home_page_in_both_designs_and_every_language():
    for lang in HOMES:
        for design in ("", "?design=v1", "?design=v2"):
            assert 'id="banner-2027-heading"' in _home(lang, design), (lang, design)


def test_the_banner_says_what_the_2027_page_says():
    """Its words come FROM that page's copy. A banner that promised something the page does not say
    is how a seasonal insert goes stale without anybody noticing."""
    from app.web.offer_2027_copy import COPY

    for lang in HOMES:
        built = offer_2027.banner(lang)
        assert built["heading"] == COPY[lang]["h1"]
        assert built["cta"] == COPY[lang]["cta"]
        assert str(COPY[lang]["lede"]).startswith(built["lede"][:30])


def test_the_banner_links_to_the_page_in_the_readers_own_language():
    from app.web import i18n

    for lang in HOMES:
        assert offer_2027.banner(lang)["href"] == i18n.url_for("offer-2027", lang)


def test_turning_the_season_off_removes_the_banner():
    """One flag in .env takes out every 2027 insert, this one with them - the season ends and the
    home page must not keep advertising it."""
    from app.web import site

    was = site.OFFER_2027
    try:
        site.OFFER_2027 = False
        assert offer_2027.banner("en") == {}
    finally:
        site.OFFER_2027 = was


def test_neither_strip_leaves_an_empty_link_on_the_busiest_page_on_the_site():
    for lang in HOMES:
        empty = re.findall(r"<a [^>]*>\s*</a>", _home(lang))
        assert not empty, (lang, len(empty))
