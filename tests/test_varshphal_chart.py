"""The annual chart: cast for the solar return, running return to return.

Synthetic birth throughout: 12 July 1990, 09:30, Pune.
"""

import datetime as dt

import pytest

from app.engine.varshphal_chart import annual_chart

BORN, AT = dt.date(1990, 7, 12), dt.time(9, 30)
LAT, LON, TZ = 18.5204, 73.8567, "Asia/Kolkata"


@pytest.fixture(scope="module")
def year_2027():
    return annual_chart(BORN, AT, LAT, LON, 2027, TZ)


def test_the_annual_chart_really_is_cast_for_the_suns_return(year_2027):
    """THE CENTRAL CLAIM OF THE MODULE, checked by derivation rather than against a number I typed.

    A varshphal chart is an ordinary chart erected for the instant the Sun regains its natal
    longitude. So the Sun's longitude in the annual chart must equal the Sun's longitude at birth. If
    the moment were computed wrongly - a day out, a timezone out - this is what would show it, and
    nothing else in the output would look odd at all.
    """
    from app.engine.chart import compute_chart

    natal = compute_chart(BORN, AT, LAT, LON, tz=TZ)
    natal_sun = natal["grahas"]["Sun"]["longitude"]
    annual_sun = year_2027.chart["grahas"]["Sun"]["longitude"]
    gap = min(abs(annual_sun - natal_sun), 360 - abs(annual_sun - natal_sun))
    assert gap < 0.05, f"the annual chart is not at the solar return: {gap:.4f} degrees out"


def test_the_year_runs_return_to_return_and_not_january_to_december(year_2027):
    """A report that says "your year" without saying which days it covers is unreadable a month
    after it is bought - and for a July birth, most of "2027" falls outside calendar 2027."""
    assert year_2027.starts.year == 2027
    assert year_2027.ends.year == 2028, "the year did not run to the NEXT return"
    assert (year_2027.ends - year_2027.starts).days > 360
    assert (year_2027.ends - year_2027.starts).days < 370
    assert "2027" in year_2027.span_text and "2028" in year_2027.span_text


def test_the_age_is_taken_from_the_return_and_not_from_subtracting_years(year_2027):
    """The muntha counts completed years, so an age one out moves it a whole house and changes every
    statement made about it."""
    assert year_2027.completed_years == 2027 - 1990


def test_the_muntha_advances_exactly_one_sign_per_year():
    """Arithmetic, asserted across a boundary so a wrap at Pisces is included."""
    seen = []
    for year in range(2027, 2031):
        chart = annual_chart(BORN, AT, LAT, LON, year, TZ)
        seen.append(chart.muntha["index"])
    for earlier, later in zip(seen, seen[1:]):
        assert later == (earlier % 12) + 1, f"{earlier} -> {later} is not one sign on"


def test_the_muntha_house_is_measured_from_the_annual_lagna(year_2027):
    """The sign alone says little; which house of the YEAR's chart it falls in is what the classical
    statements are about. Derived here the long way round and compared."""
    expected = ((year_2027.muntha["index"] - year_2027.annual_lagna["index"]) % 12) + 1
    assert year_2027.muntha_house == expected
    assert 1 <= year_2027.muntha_house <= 12


def test_the_year_lord_is_offered_as_candidates_and_never_as_one_answer(year_2027):
    """The classical scoring is where published sources disagree most. An engine printing one
    school's pick as a bare fact would be making a claim it cannot support."""
    candidates = year_2027.year_lord_candidates
    assert len(candidates) >= 2, "a single candidate reads as a verdict"
    # `reasons`, plural: one graha can qualify on more than one ground, and the report says which.
    assert all(c.get("reasons") for c in candidates), "a candidate with no reasons is just an assertion"
    assert all(isinstance(c["reasons"], list) for c in candidates)
    assert not hasattr(year_2027, "year_lord"), "something exposes a single year lord"


def test_the_chart_is_cast_for_the_birth_place_not_a_current_address():
    """Traditionally the annual chart uses the birth place. Casting it for where somebody lives now
    would silently change the lagna and every house statement with it - including the muntha's house,
    which is the one fact this report leans on hardest. The engine must not make that choice for
    them, so the coordinates are a parameter and this records what they do."""
    pune = annual_chart(BORN, AT, LAT, LON, 2027, TZ)
    far = annual_chart(BORN, AT, 51.5074, -0.1278, 2027, TZ)   # same instant, different place
    assert pune.starts == far.starts, "the solar return moment should not depend on the place"
    assert pune.annual_lagna["name"] != far.annual_lagna["name"], (
        "the lagna did not move with the place, so one of these charts is wrong")


def test_two_people_born_days_apart_get_different_years():
    """A smoke check against the whole thing being pinned to something that is not the birth date."""
    a = annual_chart(dt.date(1990, 7, 12), AT, LAT, LON, 2027, TZ)
    b = annual_chart(dt.date(1990, 11, 30), AT, LAT, LON, 2027, TZ)
    assert a.starts.month != b.starts.month
    assert a.annual_lagna["name"] != b.annual_lagna["name"] or a.muntha["name"] != b.muntha["name"]
