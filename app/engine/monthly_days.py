"""A month's favourable and careful days, for ONE person's chart.

THE CLAIM THIS MAKES IS THAT THE DATES ARE PERSONAL, and the engine has to earn that. A panchang is
the same for everybody in a city, so a report that printed the month's ekadashis and amavasyas would
be selling a calendar. What makes a date personal is where the day's Moon stands relative to the
buyer's own birth Moon and birth nakshatra, and that is exactly what tara bala and chandra bala
measure - `muhurta.tara_bala` says so itself: "this is half of why two people are given different
dates for the same purpose".

So each day of the month is judged on two personal counts, and the verdict carries BOTH REASONS. A
date with no reason attached is an opinion; one that names its tara and its chandra bala can be
argued with by anybody who knows the system, which is the only kind of claim this product should make.

WHAT THIS IS NOT. It is not muhurta. `muhurta.judge` applies a purpose's full rule set - rahu kaal,
tithi, the lot - to answer "may I do this specific thing at this hour". A monthly forecast is a
coarser question, "which days of this month suit me and which ask for care", and answering it with the
muhurta machinery would imply an hour-level precision the report does not give. The two must not be
confused, so this module deliberately does not import `judge`.
"""

from __future__ import annotations

import calendar
import datetime as dt

from app.engine.muhurta import chandra_bala, day_facts, tara_bala

#: Tara verdicts the tradition treats as favourable and as needing care. `tara_bala` returns a
#: verdict string per tara; these are the two ends of it, and anything else is an ordinary day.
GOOD_TARA = ("good", "very good", "best")
HARD_TARA = ("avoid", "bad", "danger")


def _place_of(chart: dict) -> dict:
    birth = chart["input"]
    return {"lat": birth["lat"], "lon": birth["lon"], "tz": birth["timezone"]}


def day_quality(day: dt.date, chart: dict) -> dict:
    """One day judged against one chart, with both reasons named."""
    facts = day_facts(day, _place_of(chart))
    tara = tara_bala(facts["nakshatra"]["index"], chart["janma_nakshatra"]["index"])
    chandra = chandra_bala(facts["moon_sign"]["index"], chart["grahas"]["Moon"]["sign"]["index"])

    # BOTH MEASURES MUST AGREE to call a day either way. They are two independent classical tests,
    # so a day both of them like is genuinely favourable and a day both dislike genuinely asks for
    # care; anything mixed is an ordinary day, and saying so is more use to a reader than a verdict
    # that turns on whichever measure was read first.
    #
    # This rule is strict ON PURPOSE. Accepting one good measure beside one neutral one - which is
    # what this code did first, while the comment above it already claimed otherwise - marked 13 of
    # March 2027's 31 days favourable. A report calling 42% of the month lucky is not telling anybody
    # anything, and the five it then prints would not be the five strongest.
    tara_good = tara["verdict"] in GOOD_TARA
    tara_hard = tara["verdict"] in HARD_TARA
    chandra_good = chandra["verdict"] == "good"
    chandra_hard = chandra["verdict"] == "avoid"
    if tara_good and chandra_good:
        verdict = "favourable"
    elif tara_hard and chandra_hard:
        verdict = "careful"
    else:
        verdict = "ordinary"
    return {
        "date": day.isoformat(),
        "verdict": verdict,
        "tara": tara["name"],
        "tara_verdict": tara["verdict"],
        "chandra_house": chandra["house"],
        "chandra_verdict": chandra["verdict"],
        "nakshatra": facts["nakshatra"]["name"],
        "moon_sign": facts["moon_sign"]["name"],
    }


def month_days(chart: dict, year: int, month: int) -> dict:
    """Every day of the month judged, and the two short lists the report prints.

    The lists are capped at five each. A month that named fifteen favourable days would be telling
    the reader nothing - and the cap keeps what is printed to the days whose two counts agree, which
    are genuinely the strongest.
    """
    last = calendar.monthrange(year, month)[1]
    days = [day_quality(dt.date(year, month, d), chart) for d in range(1, last + 1)]
    return {
        "year": year,
        "month": month,
        "days": days,
        "favourable": [d["date"] for d in days if d["verdict"] == "favourable"][:5],
        "careful": [d["date"] for d in days if d["verdict"] == "careful"][:5],
    }


__all__ = ["GOOD_TARA", "HARD_TARA", "day_quality", "month_days"]
