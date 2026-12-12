"""The complete fact set a yearly forecast is written from."""

import datetime as dt

import pytest

from app.ai.varsh_darpan_facts import MINOR_CHAPTER_DAYS, report_facts, window_label
from app.engine.chart import compute_chart

TZ = "Asia/Kolkata"


@pytest.fixture(scope="module")
def chart():
    """Born in July, which is what makes the two-varshphal-years case appear at all."""
    return compute_chart(dt.date(1990, 7, 12), dt.time(9, 30), 18.5204, 73.8567, tz=TZ)


def test_a_window_is_twelve_months_from_anywhere_not_a_calendar_year(chart):
    """THE COMMERCIAL DECISION THIS KEEPS OPEN. Selling the calendar year, always the next twelve
    months, or the calendar year in season and a rolling window after it, are the same call with
    different arguments. The engine must not be the reason that choice is hard to reverse."""
    assert window_label(2027, 1, 12) == "January to December 2027"
    assert window_label(2027, 8, 12) == "August 2027 to July 2028"
    assert window_label(2027, 12, 2) == "December 2027 to January 2028"
    assert window_label(2027, 3, 1) == "March to March 2027"

    rolling = report_facts(chart, 2027, 8, 12, TZ)
    assert [m["label"] for m in rolling["months"]][:2] == ["August 2027", "September 2027"]
    assert rolling["months"][-1]["label"] == "July 2028"
    assert rolling["window"]["starts"] == "2027-08-01" and rolling["window"]["ends"] == "2028-07-31"


def test_every_month_arrives_complete(chart):
    facts = report_facts(chart, 2027, 1, 12, TZ)
    assert len(facts["months"]) == 12
    for month in facts["months"]:
        for key in ("label", "starts", "ends", "dasha", "dasha_changes", "standing", "events",
                    "sade_sati", "dhaiya", "status_changes", "favourable_days", "careful_days",
                    "upay"):
            assert key in month, f"{month.get('label')} is missing {key}"
        assert month["upay"]["primary"]["fixed_text"] is True
        assert len(month["favourable_days"]) <= 5 and len(month["careful_days"]) <= 5


def test_a_calendar_year_spans_two_varshphal_years_and_says_which_is_which(chart):
    """A varshphal year runs birthday to birthday. For a July birth, January to December 2027 sits
    half inside the year that began in July 2026 and half inside the next - DIFFERENT annual lagna,
    different muntha, different year lord. One chapter calling itself "your year" would be wrong for
    six months of the report, and choosing the one that covers most of it would be wrong quietly."""
    facts = report_facts(chart, 2027, 1, 12, TZ)
    chapters = facts["annual"]
    assert len(chapters) == 2, [c["span"] for c in chapters]
    first, second = chapters
    assert first["annual_lagna"] != second["annual_lagna"]
    assert first["muntha_house"] != second["muntha_house"]
    # they tile the window without a gap and without overlapping
    assert first["covers_from"] == "2027-01-01"
    assert second["covers_to"] == "2027-12-31"
    assert first["covers_to"] == second["covers_from"]
    assert all(not c["minor"] for c in chapters), "neither half of a calendar year is a sliver"


def test_a_year_that_only_clips_the_window_is_marked_minor_not_dropped(chart):
    """A window ending just past a birthday catches nineteen days of the next varshphal year. It is
    a real year with its own lagna, so dropping it is a silent inaccuracy - and it is nineteen days,
    so giving it the same three pages as one covering eight months is a loud one."""
    chapters = report_facts(chart, 2027, 8, 12, TZ)["annual"]
    minor = [c for c in chapters if c["minor"]]
    assert len(minor) == 1, [(c["covers_days"], c["minor"]) for c in chapters]
    assert minor[0]["covers_days"] < MINOR_CHAPTER_DAYS
    assert minor[0]["annual_lagna"], "a minor chapter is still a real chart, not a stub"
    major = [c for c in chapters if not c["minor"]]
    assert major and major[0]["covers_days"] > 300


def test_the_varshphal_chapter_can_be_left_out(chart):
    """It is a product decision, not an assumption: the chapter is what makes the word "varshphal"
    honest on the page, and it is also three more pages somebody has to want."""
    facts = report_facts(chart, 2027, 1, 12, TZ, include_varshphal=False)
    assert "annual" not in facts
    assert len(facts["months"]) == 12, "dropping the chapter must not touch the months"


def test_a_window_crossing_december_rolls_the_year_properly(chart):
    facts = report_facts(chart, 2027, 11, 4, TZ)
    assert [m["label"] for m in facts["months"]] == [
        "November 2027", "December 2027", "January 2028", "February 2028"]
    assert facts["window"]["label"] == "November 2027 to February 2028"


def test_a_nonsense_window_is_refused(chart):
    with pytest.raises(ValueError, match="at least one month"):
        report_facts(chart, 2027, 1, 0, TZ)
    with pytest.raises(ValueError, match="start_month must be 1-12"):
        report_facts(chart, 2027, 13, 12, TZ)


def test_a_forecast_without_a_birth_time_is_refused_not_quietly_approximated(chart):
    """THE FAILURE MODE THIS CLOSES. Nothing in a computed chart marks its birth time as assumed, so
    a noon-assumed chart is indistinguishable from a real one by the time it reaches here. Almost
    everything this report is made of depends on the hour: dasha dates come from the Moon's exact
    nakshatra, every transit house from the lagna, and the favourable days from tara bala, which
    needs the birth nakshatra. Run on an assumed noon, all three would come out specific, dated and
    wrong - and no check downstream could tell, because they would be well-formed.

    What survives a missing hour is the transits from the Moon SIGN and the sade sati status. That is
    a real product and a much thinner one, so it is a pricing and labelling decision before it is a
    code one - and until it is built, this refuses rather than approximating."""
    with pytest.raises(ValueError, match="needs the birth time"):
        report_facts(chart, 2027, 1, 12, TZ, birth_time_known=False)

    # the default is unchanged, so no existing caller has to say anything
    assert len(report_facts(chart, 2027, 1, 12, TZ)["months"]) == 12


def test_the_facts_state_the_lagna_rather_than_implying_it(chart):
    """ALL THREE SAMPLE REPORTS GOT THE LAGNA WRONG, and this is why.

    The lagna appeared nowhere in the brief as a fact. It was implied - `house_from_lagna: 1` beside a
    graha's sign fixes it, and 77 such entries agreed - and "ascendant" appeared only inside "lord of
    the natal ascendant". So the writer inferred it, and inferred wrong: one report opened "लग्न मीन
    है" (that is the MOON sign), another "लग्न मिथुन है" (that is nothing at all), and a third called
    the ascendant sign itself the second house from the ascendant.

    It is the first thing a reader who knows any astrology checks, and the two annual chapters of the
    same report disagreed with each other about it.
    """
    facts = report_facts(chart, 2027, 1, 12, TZ, include_varshphal=True)

    assert facts["lagna"]["sign"]["name"] == chart["lagna"]["sign"]["name"]
    assert facts["moon_rashi"]["name"] == chart["moon_rashi"]["name"]
    # And the writer must actually RECEIVE it: the facts block is what it reads.
    from app.ai.varsh_darpan_report import system_blocks

    brief = system_blocks(facts)[1]["text"]
    assert chart["lagna"]["sign"]["devanagari"] in brief or chart["lagna"]["sign"]["name"] in brief


def test_the_checker_learns_the_lagna_from_the_same_place_the_writer_does(chart):
    """Named "lagna" at the top level on purpose: validator.collect_facts reads a `lagna` dict's sign.
    So the checker and the writer cannot hold different ideas of whose chart this is - which is what
    made the wrong lagna invisible, because an empty lagna_signs switches off the lagna check AND
    every house<->sign check with it."""
    from app.ai.validator import _SIGN_BY_ALIAS, collect_facts

    facts = report_facts(chart, 2027, 1, 12, TZ, include_varshphal=True)
    expected = _SIGN_BY_ALIAS[chart["lagna"]["sign"]["name"].lower()]
    # collect_facts ALONE, without the judge's own derivation on top of it.
    assert collect_facts(facts).lagna_signs == {expected}


def test_the_natal_positions_are_still_not_in_the_facts(chart):
    """The other half of the decision. Natal positions would populate natal_houses and switch
    check_house to its strict path, which wants a transit cue beside any non-natal house - and these
    briefs hand the writer bare placements like "Saturn stands in your 10th house", so every one of
    them would be refused again. The lagna alone does not do that."""
    from app.ai.validator import collect_facts

    facts = report_facts(chart, 2027, 1, 12, TZ, include_varshphal=True)
    assert collect_facts(facts).natal_houses == {}
