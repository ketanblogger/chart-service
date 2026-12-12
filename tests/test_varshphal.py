"""The annual chart: the solar return, the muntha, and the year lord.

Every birth here is SYNTHETIC. No real person's details appear in this repository.
"""

import datetime as dt

import pytest

from app.engine import varshphal as v
from app.engine.core import longitude_and_speed

TZ = "Asia/Kolkata"
BIRTH_DATE, BIRTH_TIME = dt.date(1990, 7, 12), dt.time(9, 30)


def test_the_sun_really_is_back_where_it_started():
    """The DEFINITION, asserted rather than assumed, which no other test here would catch.

    A solar return is the moment the Sun regains its natal sidereal longitude. Every other property -
    that it lands near the birthday, that there is one a year - would still hold for a function that
    returned the birthday at noon, which is the usual wrong answer. So this asks the ephemeris what
    the Sun's longitude actually was at the instant returned, and requires it to match the natal
    longitude to within an arcsecond.
    """
    target = v.natal_sun(BIRTH_DATE, BIRTH_TIME, TZ)
    for year in (2025, 2026, 2027, 2028):
        at_return = longitude_and_speed(v.solar_return(BIRTH_DATE, BIRTH_TIME, year, TZ).jd, "Sun")[0]
        off_arcsec = min(abs(at_return - target), 360 - abs(at_return - target)) * 3600
        assert off_arcsec < 1.0, (
            f"the {year} return puts the Sun {off_arcsec:.2f} arcseconds from its natal "
            f"{target:.6f} deg, so it is not a solar return")


def test_there_is_exactly_one_return_a_year_and_they_are_a_year_apart():
    """The Sun covers about a degree a day and never turns retrograde, so this is a real constraint.

    Consecutive returns must be one sidereal year apart - about 365.25 days. A window bug that caught
    a neighbouring year's crossing would show up here as a gap of 0 or 730, and a function that
    returned the calendar birthday would show up as a gap of exactly 365 or 366.
    """
    jds = [v.solar_return(BIRTH_DATE, BIRTH_TIME, year, TZ).jd for year in (2025, 2026, 2027, 2028)]
    gaps = [b - a for a, b in zip(jds, jds[1:])]
    for gap in gaps:
        assert 365.0 < gap < 365.5, f"consecutive returns {gap:.3f} days apart is not a year"
    assert len({round(g, 1) for g in gaps}) <= 2, f"the gaps wander: {gaps}"


def test_a_window_with_no_single_crossing_refuses_instead_of_choosing(monkeypatch):
    """The failure this function is written to make impossible.

    Picking the first of several crossings is the obvious implementation, and it would cast the whole
    annual chart - every position, the muntha, the year lord, and an AI section written from all of
    them - for the wrong instant, with nothing downstream able to tell. So a window that does not
    contain exactly one crossing is an error carrying its count, not a guess.

    THE COUNT IS FORCED HERE, and the first version of this test tried to provoke it with a far-off
    year instead. That could never work: the Sun crosses every longitude once a year, so the window
    around the 1800 birthday holds exactly one crossing just as 2027 does, and the test passed the
    function a case it handles correctly and then demanded an exception. The guard protects against a
    WINDOW bug - someone widening it to a year, or an off-by-one in the centre - which is a bug in
    this file, so the honest way to test it is to make the count wrong directly.
    """
    for crossings in ([], [2460000.5, 2460365.75]):
        monkeypatch.setattr(v, "degree_crossings", lambda *a, **k: list(crossings))
        with pytest.raises(v.VarshphalError, match="exactly one solar return"):
            v.solar_return(BIRTH_DATE, BIRTH_TIME, 2027, TZ)
    # And the message says how many it found, because "it failed" is not a diagnosis.
    monkeypatch.setattr(v, "degree_crossings", lambda *a, **k: [1.0, 2.0, 3.0])
    with pytest.raises(v.VarshphalError, match="found 3"):
        v.solar_return(BIRTH_DATE, BIRTH_TIME, 2027, TZ)


def test_the_muntha_advances_one_sign_per_completed_year():
    """Arithmetic, and the one thing that can go wrong is the count being off by one.

    An error of one moves the muntha a whole house and changes every statement the report makes about
    it, so the wheel is checked where it wraps rather than only in the easy middle.
    """
    assert v.muntha("Leo", 0)["key"] == "Leo"            # the year of birth: the natal lagna itself
    assert v.muntha("Leo", 1)["key"] == "Virgo"
    assert v.muntha("Leo", 12)["key"] == "Leo"           # all the way round
    assert v.muntha("Leo", 37)["key"] == "Virgo"         # 37 % 12 == 1
    assert v.muntha("Pisces", 1)["key"] == "Aries"       # across the end of the wheel
    assert v.muntha(1, 0)["key"] == "Aries"              # accepts a sign number too
    assert v.muntha("Leo", 37)["lord"] == "Mercury"      # the lord comes from the engine's own table
    with pytest.raises(v.VarshphalError):
        v.muntha("Leo", -1)
    with pytest.raises(v.VarshphalError):
        v.muntha("Pluto", 3)


def test_the_completed_years_count_is_the_return_ordinal_not_an_age_on_a_date():
    """Why the subtraction is right, pinned, because the obvious 'fix' breaks the muntha.

    The 37th return of a 1990 birth IS the moment 37 years are completed, whether that instant falls
    at 23:50 on the 11th or 00:10 on the 13th. Adjusting the count by comparing the return to the
    calendar birthday would move the muntha a whole house for anyone whose return lands near
    midnight.
    """
    for year in (2025, 2026, 2027, 2028):
        sr = v.solar_return(BIRTH_DATE, BIRTH_TIME, year, TZ)
        assert sr.completed_years == year - BIRTH_DATE.year
        assert v.muntha("Leo", sr.completed_years)["index"] == ((4 + year - 1990) % 12) + 1


def test_the_year_lord_is_offered_as_candidates_with_reasons_and_never_one_bare_answer():
    """The honesty constraint, and it is the whole design of this function.

    Published Tajik sources disagree most on how the year lord is finally chosen. An engine that
    picked one school's answer and printed it as a bare fact would be making a claim it cannot
    support, so this returns the candidates WITH the reason each qualifies and lets the report say
    that is what they are. A candidate with no reason attached would be exactly the bare answer this
    avoids.
    """
    when = dt.datetime(2027, 7, 12, 21, 4, tzinfo=dt.timezone.utc)   # a Monday
    candidates = v.year_lord_candidates("Aries", "Virgo", "Leo", when)
    assert candidates, "no candidates at all"
    for candidate in candidates:
        assert candidate["reasons"], f"{candidate['graha']} qualifies for no stated reason"
    grahas = [c["graha"] for c in candidates]
    assert len(grahas) == len(set(grahas)), f"the same graha listed twice: {grahas}"
    # Aries -> Mars, Virgo -> Mercury, Leo -> Sun, and Monday -> Moon.
    assert set(grahas) == {"Mars", "Mercury", "Sun", "Moon"}
    assert v.weekday_lord(when) == "Moon"
    # A graha qualifying twice sorts above one qualifying once, so the list never depends on dict order.
    counts = [len(c["reasons"]) for c in candidates]
    assert counts == sorted(counts, reverse=True), f"candidates are not ordered by weight: {counts}"


def test_a_leap_day_birth_still_has_a_return_every_year():
    """29 February is the calendar's problem, not the Sun's.

    `date.replace(year=...)` raises for 29 February in a common year, and an unhandled one would mean
    this product simply could not be sold to anybody born on a leap day.
    """
    leap = dt.date(1992, 2, 29)
    sr = v.solar_return(leap, dt.time(6, 0), 2027, TZ)
    assert sr.completed_years == 35
    target = v.natal_sun(leap, dt.time(6, 0), TZ)
    at_return = longitude_and_speed(sr.jd, "Sun")[0]
    assert min(abs(at_return - target), 360 - abs(at_return - target)) * 3600 < 1.0
