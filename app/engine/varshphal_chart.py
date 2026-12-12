"""The annual chart (varshphal / varsha kundali) for one person and one year, assembled.

THE CENTRAL FACT, which makes this module thin: a varshphal chart is not a new kind of chart. It is an
ordinary sidereal chart erected for the INSTANT THE SUN RETURNS to its natal longitude, at the place
the person was born. So the whole of `app/engine/chart.compute_chart` applies unchanged - the same
lagna arithmetic, the same graha positions, the same accuracy warnings - and this module's only job is
to work out that instant, cast the chart for it, and add the three things that belong to the year
rather than to the chart: the muntha, the year-lord candidates, and how the annual chart sits against
the natal one.

WHAT THIS DELIBERATELY DOES NOT DO is pick a single year lord. `varshphal.year_lord_candidates`
explains why at length: the classical scoring is where published sources disagree most, and an engine
printing one school's answer as a bare fact would make a claim it cannot support. The candidates and
their reasons are carried through to the report, which says that is what they are.

THE YEAR RUNS FROM RETURN TO RETURN, not from January. A varshphal for "2027" is the year that begins
at the 2027 solar return and ends at the 2028 one, which for a person born in October means most of it
falls in 2028. Both ends are computed and carried, because a report that says "your year" without
saying which days it covers is unreadable a month after it is bought.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from app.engine import varshphal
from app.engine.chart import compute_chart


@dataclass(frozen=True)
class AnnualChart:
    """One person's year: when it starts and ends, the chart for it, and the year's own markers."""

    year: int
    starts: dt.datetime          # the solar return, local to the birth place
    ends: dt.datetime            # the NEXT return: the year runs return to return
    completed_years: int         # age at the start of this year, which is what the muntha counts
    chart: dict                  # an ordinary chart, cast for `starts`
    natal_lagna: dict
    annual_lagna: dict
    muntha: dict
    muntha_house: int            # which house of the ANNUAL chart the muntha falls in, 1-12
    year_lord_candidates: list[dict]

    @property
    def span_text(self) -> str:
        """"14 March 2027 to 14 March 2028" - the days the year actually covers."""
        return (f"{self.starts.day} {self.starts:%B %Y} to "
                f"{self.ends.day} {self.ends:%B %Y}")


def _house_of(sign_index: int, lagna_index: int) -> int:
    """Which house a sign occupies in a chart with `lagna_index` rising. 1-12."""
    return ((sign_index - lagna_index) % 12) + 1


def annual_chart(birth_date: dt.date, birth_time: dt.time, lat: float, lon: float,
                 year: int, tz: str | None = None) -> AnnualChart:
    """The varshphal for the year beginning at `year`'s solar return.

    `lat`/`lon` are the BIRTH place, not where the person lives now. The annual chart is traditionally
    cast for the birth place; casting it for a current address would silently change the lagna and
    every house statement with it, and it is not a choice this engine should make on someone's behalf.
    """
    this_return = varshphal.solar_return(birth_date, birth_time, year, tz)
    next_return = varshphal.solar_return(birth_date, birth_time, year + 1, tz)

    # The annual chart: an ordinary chart for an unusual moment. `as_of` is that same moment, so the
    # "current dasha" it carries is the dasha running when the year BEGINS rather than the dasha
    # running on the day the report happened to be generated.
    cast_for = this_return.local
    chart = compute_chart(cast_for.date(), cast_for.time(), lat, lon, tz=this_return.tz,
                          as_of=this_return.utc)

    natal = compute_chart(birth_date, birth_time, lat, lon, tz=tz)
    # `chart["lagna"]["sign"]` is already the sign_info dict the rest of the engine passes around,
    # so it is used as-is rather than resolved back to an index and rebuilt.
    natal_lagna = natal["lagna"]["sign"]
    annual_lagna = chart["lagna"]["sign"]

    muntha_sign = varshphal.muntha(natal_lagna["name"], this_return.completed_years)
    candidates = varshphal.year_lord_candidates(annual_lagna["name"], muntha_sign["name"],
                                                natal_lagna["name"], cast_for)
    return AnnualChart(
        year=year,
        starts=cast_for,
        ends=next_return.local,
        completed_years=this_return.completed_years,
        chart=chart,
        natal_lagna=natal_lagna,
        annual_lagna=annual_lagna,
        muntha=muntha_sign,
        # THE MUNTHA'S HOUSE IS THE POINT OF IT. The sign alone says little; which house of the
        # year's own chart it lands in is what the classical statements are about.
        muntha_house=_house_of(muntha_sign["index"], annual_lagna["index"]),
        year_lord_candidates=list(candidates),
    )


__all__ = ["AnnualChart", "annual_chart"]
