"""Twelve monthly fact blocks for one calendar year, from one birth chart.

THE SHAPE OF THIS COMES FROM A MEASUREMENT, not from a guess about what a month contains. The approved
product asks for each month's "Saturn, Jupiter, Rahu-Ketu (and Mars where it matters) transits over
natal Moon and lagna with dates". Read literally as change events, that section is EMPTY for a quarter
of the year: the slow grahas produced 17 events across 2027, and February, May and September had none
at all. A report with three blank months in it is not what was asked for either.

So each month carries two different things:

  * `standing` - where those grahas SIT during the month, and which house that is from the natal Moon
    and from the natal lagna. This is true all month and is what a monthly reading is actually about.
    Gochar is judged from the Moon in the tradition this product follows, and from the lagna as well
    because buyers who know their lagna look for it; both are given rather than one being chosen.
  * `events` - the ingresses and stations that genuinely fall inside the month, with their dates. Some
    months have none, and in those months the report says what is steady rather than inventing news.

Dasha boundaries are matched BY LOCAL DATE (`by_local_date=True`), because the report prints dates and
nothing else. A month beginning on the day an antardasha changes must be given the new antardasha even
though the change happens at some hour of that afternoon, or the month's heading and its dates tell
the reader two different stories.
"""

from __future__ import annotations

import calendar
import datetime as dt

from app.engine.constants import sign_info
from app.engine.core import DEFAULT_TZ, as_utc, parse_tz
from app.engine.dasha import boundaries_between, running_dasha
from app.engine.sadesati import dhaiya, sade_sati
from app.engine.transits import current_transits, transit_events

#: The grahas a yearly forecast is built on. Mars is included because the product asks for it "where
#: it matters" - it is carried as a fact and the brief decides when to speak about it - and the Moon
#: and the fast grahas are left out on purpose: at one block per month, a graha that changes sign
#: every few days has nothing to say that is true for the whole month.
FORECAST_GRAHAS = ("Saturn", "Jupiter", "Rahu", "Ketu", "Mars")

LEVEL_NAMES = {0: "mahadasha", 1: "antardasha", 2: "pratyantardasha"}


def _house_from(sign_index_1: int, reference_1: int) -> int:
    """Whole-sign house of a sign counted from a reference sign. Both arguments 1-12, result 1-12."""
    return ((sign_index_1 - reference_1) % 12) + 1


def _month_bounds(year: int, month: int) -> tuple[dt.date, dt.date]:
    last = calendar.monthrange(year, month)[1]
    return dt.date(year, month, 1), dt.date(year, month, last)



def _status_changes(moon_sign: int, first: dt.date, last: dt.date, tz: str) -> list[dict]:
    """Sade sati and dhaiya starting or ending inside this month, with the day it happens.

    Found by walking the month a day at a time, which is cheap at 28-31 readings and - unlike
    inferring it from Saturn's ingress dates - cannot be wrong about a retrograde re-entry. Saturn
    can leave the window and come back within one cycle, so the only reliable question is what the
    status actually is on each day."""
    zone = parse_tz(tz)
    changes: list[dict] = []
    days = (last - first).days + 1
    readings = []
    for offset in range(days):
        when = as_utc(dt.datetime.combine(first + dt.timedelta(days=offset), dt.time(12, 0),
                                          tzinfo=zone))
        readings.append((first + dt.timedelta(days=offset),
                         bool(sade_sati(moon_sign, when, tz).get("active")),
                         bool(dhaiya(moon_sign, when, tz).get("active"))))
    for (_, prev_ss, prev_dh), (day, ss, dh) in zip(readings, readings[1:]):
        if ss != prev_ss:
            changes.append({"what": "sade_sati", "date": day.isoformat(),
                            "becomes": "active" if ss else "over"})
        if dh != prev_dh:
            changes.append({"what": "dhaiya", "date": day.isoformat(),
                            "becomes": "active" if dh else "over"})
    return changes

def month_facts(chart: dict, year: int, month: int, tz: str = DEFAULT_TZ) -> dict:
    """One month's engine facts. Everything dated, nothing interpreted."""
    zone = parse_tz(tz)
    first, last = _month_bounds(year, month)
    start_local = dt.datetime.combine(first, dt.time(0, 0), tzinfo=zone)
    # The month ENDS at the first instant of the next day, so an event late on the 31st is inside it.
    end_local = dt.datetime.combine(last, dt.time(0, 0), tzinfo=zone) + dt.timedelta(days=1)
    start_utc, end_utc = as_utc(start_local), as_utc(end_local)

    moon_longitude = chart["grahas"]["Moon"]["longitude"]
    moon_sign = chart["grahas"]["Moon"]["sign"]["index"]
    lagna_sign = chart["lagna"]["sign"]["index"]
    birth_utc = dt.datetime.fromisoformat(chart["input"]["datetime_utc"])

    running = running_dasha(moon_longitude, birth_utc, zone, start_utc, by_local_date=True)
    changes = [
        {"date": when.isoformat(), "level": LEVEL_NAMES[level], "lord": lord}
        for when, level, lord in boundaries_between(moon_longitude, birth_utc, zone,
                                                    start_utc, end_utc)
    ]

    # Standing positions, read at MID-MONTH so a graha that changes sign on the 2nd is described where
    # it spends the month rather than where it began it. The change itself is in `events` with its date.
    middle = dt.datetime.combine(first + dt.timedelta(days=14), dt.time(12, 0), tzinfo=zone)
    positions = current_transits(middle, rashi=moon_sign)["grahas"]
    standing = []
    for key in FORECAST_GRAHAS:
        entry = positions.get(key)
        if entry is None:          # a graha the ephemeris did not return; say nothing rather than guess
            continue
        sign = entry["sign"]["index"]
        standing.append({
            "graha": key,
            "sign": sign_info(sign - 1)["name"],
            "house_from_moon": _house_from(sign, moon_sign),
            "house_from_lagna": _house_from(sign, lagna_sign),
            "retrograde": bool(entry.get("retrograde")),
        })

    events = []
    for event in transit_events(start_local, end_local, rashi=moon_sign, include_moon=False,
                               tz=tz, grahas=list(FORECAST_GRAHAS)):
        # TWO SHAPES. A station carries `sign` - where it stood still; an ingress carries `from_sign`
        # and `to_sign` and no `sign` at all. For an ingress the sign that matters to a forecast is
        # the one being ENTERED, because that is where the graha then spends its time. My own probe
        # of this landed on a month with no events, so it exercised neither shape.
        where = event.get("sign") or event["to_sign"]
        sign = where["index"]
        events.append({
            "date": event["datetime"][:10],
            "type": event["type"],
            "graha": event["graha"]["key"],
            "sign": where["name"],
            "from_sign": event["from_sign"]["name"] if "from_sign" in event else None,
            "direction": event.get("direction"),
            "house_from_moon": _house_from(sign, moon_sign),
            "house_from_lagna": _house_from(sign, lagna_sign),
        })

    return {
        "year": year,
        "month": month,
        "label": f"{calendar.month_name[month]} {year}",
        "starts": first.isoformat(),
        "ends": last.isoformat(),
        "dasha": running,
        "dasha_changes": changes,
        "standing": standing,
        "events": events,
        # STATUS AT MID-MONTH, the same moment `standing` is read at, so the chapter cannot say
        # "sade sati is running" beside "Saturn is in your 3rd" and mean both.
        "sade_sati": sade_sati(moon_sign, as_utc(middle), tz),
        "dhaiya": dhaiya(moon_sign, as_utc(middle), tz),
        # AND WHETHER IT CHANGES INSIDE THIS MONTH, with the date. Saturn enters Mesha on 3 June 2027
        # for a Kumbha Moon, which ends a sade sati that began in January 2020. That is the single
        # most important sentence in such a buyer's whole report, and a block carrying only one
        # month-end reading would hand the writer a flat status and lose it entirely.
        "status_changes": _status_changes(moon_sign, first, last, tz),
    }


def year_months(chart: dict, year: int, tz: str = DEFAULT_TZ) -> list[dict]:
    """All twelve months of `year`, in order."""
    return [month_facts(chart, year, month, tz) for month in range(1, 13)]


__all__ = ["FORECAST_GRAHAS", "LEVEL_NAMES", "month_facts", "year_months"]
