"""The monthly remedy: selected from a fixed library, never written by a model."""

import datetime as dt

import pytest

from app.engine.chart import compute_chart
from app.engine.constants import GRAHA_KEYS
from app.engine.gemstone import STONES
from app.engine.monthly_upay import (GRAHA_DEITY, GRAHA_TEXT_SLUGS, SHANI_TEXT_SLUGS, monthly_upay,
                                     upay_for)
from app.engine.year_months import year_months
from app.mantra import texts as mantra_texts

TZ = "Asia/Kolkata"


@pytest.fixture(scope="module")
def months():
    chart = compute_chart(dt.date(1990, 7, 12), dt.time(9, 30), 18.5204, 73.8567, tz=TZ)
    return year_months(chart, 2027, TZ)


def test_every_graha_can_be_given_a_remedy():
    """COMPLETENESS, not a sample. Any of the nine can be a dasha lord, so a graha missing from the
    deity table is a crash in a paid report - and it would only happen to the buyers whose dasha
    happens to land on it, which is the worst way to find out."""
    for graha in GRAHA_KEYS:
        assert graha in GRAHA_DEITY, graha
        assert graha in STONES and STONES[graha]["mantra"], graha
        block = upay_for(graha)
        assert block["deity"] and block["puja"] and block["mantras"] and block["weekday"]


def test_nothing_offered_is_invented_text():
    """Every text a month points at must exist in our own reviewed library AND be marked verified.
    A dangling slug is a report linking to a page that is not there; an unverified one is a text
    nobody checked, which is the thing the spec forbids in so many words."""
    offered = set(SHANI_TEXT_SLUGS)
    for slugs in GRAHA_TEXT_SLUGS.values():
        offered.update(slugs)
    assert offered, "no texts are wired up at all"
    for slug in offered:
        text = mantra_texts.BY_SLUG.get(slug)
        assert text is not None, f"{slug} is not in the mantra library"
        assert mantra_texts.is_verified(text), f"{slug} is in the library but not verified"


def test_what_a_month_offers_is_only_ever_verified_text(months):
    for month in months:
        upay = monthly_upay(month)
        for part in (upay["primary"], upay.get("also")):
            if part is None:
                continue
            assert part["fixed_text"] is True
            for slug in part["texts"]:
                text = mantra_texts.BY_SLUG.get(slug)
                assert text is not None and mantra_texts.is_verified(text), slug


def test_saturn_conditions_outrank_the_dasha_and_bring_the_shani_set(months):
    """The spec names these texts together: Hanuman Chalisa for sade sati and Shani periods, with
    'Om Sham Shanaishcharaya Namah'."""
    saturn_months = [m for m in months if monthly_upay(m)["primary"]["because"] != "dasha"]
    assert saturn_months, "this chart has no Saturn condition in 2027; the test proves nothing"
    for month in saturn_months:
        primary = monthly_upay(month)["primary"]
        assert primary["graha"] == "Saturn" and primary["deity"] == "Shani"
        assert set(primary["texts"]) == set(SHANI_TEXT_SLUGS)
        assert any("शनैश्चराय" in m for m in primary["mantras"]), "the Shani japa mantra is missing"


def test_the_primary_remedy_does_not_change_month_to_month_for_the_sake_of_it(months):
    """Somebody in Saturn's passage should be told the same thing every month. A remedy that moved
    monthly for variety would be advice we did not mean."""
    stretch = [monthly_upay(m)["primary"]["graha"] for m in months
               if monthly_upay(m)["primary"]["because"] == "sade_sati"]
    assert stretch and set(stretch) == {"Saturn"}


def test_the_month_also_gets_the_part_of_the_dasha_that_actually_moves(months):
    """The antardasha for this chart runs from November 2026 to December 2027, so the primary remedy
    is identical for five consecutive months. The pratyantardasha moved through six grahas in 2027,
    and that is the part that belongs to the month rather than to the year."""
    seconds = [monthly_upay(m).get("also", {}).get("graha") for m in months]
    assert len({s for s in seconds if s}) >= 4, f"the secondary barely moves: {seconds}"


def test_the_secondary_is_dropped_rather_than_repeating_the_primary(months):
    for month in months:
        upay = monthly_upay(month)
        if "also" in upay:
            assert upay["also"]["graha"] != upay["primary"]["graha"], month["label"]
    assert any("also" not in monthly_upay(m) for m in months), (
        "no month dropped a duplicate secondary; this chart cannot show the behaviour")


def test_an_unknown_graha_is_refused():
    with pytest.raises(ValueError, match="unknown graha"):
        upay_for("Pluto")


def test_a_month_with_no_saturn_condition_and_no_dasha_is_refused():
    """The nested lord path (period["lord"]["key"], two levels down) got this wrong twice, in both
    directions: reading `period["lord"]` passes a DICT along as a graha name, and reading
    `period["key"]` reads as "no dasha at all". Neither failed on a chart in sade sati until the
    seventh month of the year."""
    with pytest.raises(ValueError, match="neither a Saturn condition nor a running dasha"):
        monthly_upay({"label": "nowhere", "sade_sati": {}, "dhaiya": {}, "dasha": None})
    # and a period whose lord is shaped right resolves rather than raising
    good = monthly_upay({"sade_sati": {}, "dhaiya": {},
                         "dasha": {"antardasha": {"lord": {"key": "Jupiter"}}}})
    assert good["primary"]["graha"] == "Jupiter" and good["primary"]["deity"] == "Brihaspati"
