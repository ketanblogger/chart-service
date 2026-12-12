"""The annual chart (varshphal / Tajik): the solar return, the muntha, and the year lord.

WHY THIS EXISTS AT ALL, since it is the only part of the 2027 product that needed new engine code.
The decision of 5 December sets the Hindi and Marathi primary keyword for the personal 2027 report to
"वर्षफल 2027", and the same decision forbids using the word unless the report really contains a
varshphal. Both cannot hold without this file, and dropping the word means dropping the primary
keyword in two of our three languages for the peak-season product. So the keyword did not justify the
feature - it made the absence of the feature a lie we would have been telling in two languages.

WHAT A SOLAR RETURN IS, precisely, because "the birthday chart" is the usual wrong answer: the moment
the Sun regains the exact sidereal longitude it held at birth. That is not the birthday - it drifts by
up to a day either way - and it is not midnight on it either. It happens once per year and exactly
once, which is the property this module checks rather than assumes.

WHAT THIS MODULE DOES NOT DO: it does not interpret. The AI section reads these as facts the way every
other section does, and the year lord comes from a fixed rule table, never from a model.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .constants import resolve_sign, sign_info, sign_lord
from .core import from_julian_day, julian_day, longitude_and_speed, parse_tz
from .transits import degree_crossings


class VarshphalError(ValueError):
    """The annual chart could not be cast, with the reason. Never a guess."""


@dataclass(frozen=True)
class SolarReturn:
    """One instant, and the civil time it corresponds to at the place the chart is cast for."""

    jd: float
    utc: dt.datetime
    local: dt.datetime
    tz: str
    natal_sun_longitude: float
    completed_years: int


def natal_sun(birth_date: dt.date, birth_time: dt.time, tz: str | None = None) -> float:
    """The sidereal longitude of the Sun at birth - the target the return is defined by."""
    from .core import to_utc

    return longitude_and_speed(julian_day(to_utc(birth_date, birth_time, tz)), "Sun")[0]


def solar_return(birth_date: dt.date, birth_time: dt.time, year: int,
                 tz: str | None = None) -> SolarReturn:
    """The moment in `year` when the Sun regains its natal sidereal longitude.

    EXACTLY ONE CROSSING IS THE CORRECT ANSWER, and this raises rather than choosing when it does not
    get one. The Sun covers about a degree a day and never turns retrograde, so a window of a year
    around the birthday contains one crossing and one only; two would mean the window is wrong, and
    zero would mean the longitude is. Picking the first of several - the obvious implementation - would
    silently cast the whole report for the wrong instant, and nothing downstream could tell.

    The window is deliberately generous (the birthday plus or minus twenty days) because the return
    drifts away from the calendar birthday, and deliberately not a whole year, because a whole year
    would contain two crossings and this function would then refuse every chart it was asked for.
    """
    target = natal_sun(birth_date, birth_time, tz)
    # The birthday in the requested year. 29 February is handled by stepping back to the 28th: a
    # person born on a leap day has a solar return every year, and it is not the calendar's business.
    try:
        birthday = birth_date.replace(year=year)
    except ValueError:
        birthday = birth_date.replace(year=year, day=birth_date.day - 1)
    zone = parse_tz(tz)
    midnight = dt.datetime.combine(birthday, dt.time(0, 0), tzinfo=zone).astimezone(dt.timezone.utc)
    centre = julian_day(midnight)
    crossings = degree_crossings("Sun", target, centre - 20, centre + 20)
    if len(crossings) != 1:
        raise VarshphalError(
            f"expected exactly one solar return for {year}, found {len(crossings)} in the window "
            f"around {birthday.isoformat()} for a natal Sun at {target:.4f}deg - "
            "the window or the longitude is wrong, and guessing which crossing to use would cast "
            "the whole annual chart for the wrong instant")
    jd = crossings[0]
    utc = from_julian_day(jd)
    local = utc.astimezone(zone)
    # COMPLETED YEARS IS THE RETURN'S ORDINAL, and that is not the same statement as somebody's age
    # on a calendar date. The muntha advances one sign per completed year of life from the natal
    # lagna, so what it needs is "which return is this" - the 37th return of a 1990 birth is the
    # moment 37 years are completed, by definition, whether that instant lands at 23:50 on the 11th
    # or 00:10 on the 13th. So the subtraction is correct here precisely BECAUSE it is indexed on the
    # return rather than on a date, and an `age_on(date)` helper would be the wrong question asked
    # carefully. It is written down because the obvious "fix" is to adjust it by the birthday, and
    # that adjustment would move the muntha a whole house for anyone whose return falls near midnight.
    completed = year - birth_date.year
    return SolarReturn(jd=jd, utc=utc, local=local, tz=tz or "Asia/Kolkata",
                       natal_sun_longitude=target, completed_years=completed)


def muntha(natal_lagna_sign, completed_years: int) -> dict:
    """The natal lagna sign advanced one sign per completed year of age.

    Arithmetic, and the only place it can go wrong is the count - which is why `completed_years` is
    taken from the solar return above and never from `today.year - birth.year`. The muntha of the
    year a person turns 32 is the natal lagna advanced 32 signs, which is 8 signs round the wheel;
    getting the age wrong by one moves it a whole house and changes every statement made about it.
    """
    if completed_years < 0:
        raise VarshphalError(f"completed_years cannot be negative, got {completed_years}")
    try:
        start = resolve_sign(natal_lagna_sign)
    except ValueError as exc:
        raise VarshphalError(str(exc)) from exc
    return sign_info((start + completed_years) % 12)


#: THE YEAR LORD (VARSHESH), as a reviewed table rather than a computation or a model's opinion.
#:
#: Tajik practice assigns the year's lordship by examining five candidates - the lords of the annual
#: lagna, the muntha sign, the natal lagna, the day of the week of the return, and the tri-rashi lord
#: of the annual lagna - and choosing among those that qualify. The full classical scoring (panchadha
#: maitri and the rest) is NOT reproduced here, deliberately: it is where published sources disagree
#: most, and an engine that picked one school's answer and printed it as a bare fact would be making a
#: claim it cannot support.
#:
#: So this returns the CANDIDATES with the reason each one qualifies, and the report says that is what
#: they are. A reader who follows one school can see which candidate their school would pick; a reader
#: who follows none learns what the year's chart emphasises. That is less than a single confident
#: answer and it is the most that is honestly available.
WEEKDAY_LORDS = ("Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun")  # Monday first


def weekday_lord(when: dt.datetime) -> str:
    """The graha ruling the weekday of the solar return. `when` must already be in the local zone."""
    return WEEKDAY_LORDS[when.weekday()]


def year_lord_candidates(annual_lagna_sign, muntha_sign, natal_lagna_sign,
                         return_local: dt.datetime) -> list[dict]:
    """The year-lord candidates, each with the reason it qualifies. Never one bare answer.

    Rulerships come from the engine's own table (`constants.sign_lord`) rather than a second copy
    kept here, so a candidate can never be computed from a rulership the rest of the chart disagrees
    with.
    """
    try:
        signs = {name: resolve_sign(value) for name, value in
                 (("annual lagna", annual_lagna_sign), ("muntha", muntha_sign),
                  ("natal lagna", natal_lagna_sign))}
    except ValueError as exc:
        raise VarshphalError(str(exc)) from exc
    seen: dict[str, dict] = {}
    for reason, key in (("lord of the annual ascendant", "annual lagna"),
                        ("lord of the muntha sign", "muntha"),
                        ("lord of the natal ascendant", "natal lagna")):
        lord = sign_lord(signs[key])
        seen.setdefault(lord, {"graha": lord, "reasons": []})["reasons"].append(reason)
    day = weekday_lord(return_local)
    seen.setdefault(day, {"graha": day, "reasons": []})["reasons"].append(
        f"ruler of {return_local:%A}, the weekday of the solar return")
    # Stable order: most reasons first, then the wheel's own order, so the list never depends on dict
    # insertion or on which candidate happened to be computed first.
    order = {graha: n for n, graha in enumerate(
        ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"))}
    return sorted(seen.values(), key=lambda c: (-len(c["reasons"]), order.get(c["graha"], 99)))


__all__ = ["SolarReturn", "VarshphalError", "muntha", "natal_sun", "solar_return",
           "weekday_lord", "year_lord_candidates"]
