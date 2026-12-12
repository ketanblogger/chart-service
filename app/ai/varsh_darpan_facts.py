"""Everything a yearly forecast is written from, assembled for one chart and one window of months.

A WINDOW, NOT A CALENDAR YEAR, and that is on purpose. "Varsh Darpan 2027" covering January to
December is worth most in December and January and nearly worthless by September, when nine months of
it are the past. Whether we sell the calendar year, always the next twelve months, or the calendar
year in season and a rolling window after it, is a commercial decision and not the engine's to make.
So this takes a START MONTH and a COUNT, and all three of those products are the same call with
different arguments. The engine cannot be the reason a decision is hard to reverse.

Each month arrives complete: the running dasha and its changes, where the slow grahas stand from the
natal Moon and lagna, the events dated, sade sati and dhaiya with the day they change, the month's
favourable and careful days, and the month's upay chosen from the fixed library. Nothing here is
written by a model; everything here is what the model is given.
"""

from __future__ import annotations

import calendar

from app.ai.compact import lordships
from app.ai.varshphal_facts import varshphal_facts
from app.engine.core import DEFAULT_TZ

#: Below this many days, a varshphal year that clips the window gets a sentence, not a chapter.
MINOR_CHAPTER_DAYS = 45
from app.engine.monthly_areas import areas_for
from app.engine.monthly_days import month_days
from app.engine.monthly_upay import monthly_upay
from app.engine.varshphal_chart import annual_chart
from app.engine.year_months import month_facts


def _walk(start_year: int, start_month: int, count: int):
    """(year, month) pairs, `count` of them, rolling over December properly."""
    for step in range(count):
        index = (start_month - 1) + step
        yield start_year + index // 12, (index % 12) + 1


def window_label(start_year: int, start_month: int, count: int) -> str:
    """"January to December 2027", or "August 2027 to July 2028" when it crosses a year.

    Written here rather than in the templates so the cover, the landing page and the prose cannot
    describe the same window three different ways.
    """
    months = list(_walk(start_year, start_month, count))
    (first_year, first_month), (last_year, last_month) = months[0], months[-1]
    first, last = calendar.month_name[first_month], calendar.month_name[last_month]
    if first_year == last_year:
        return f"{first} to {last} {first_year}"
    return f"{first} {first_year} to {last} {last_year}"


def report_facts(chart: dict, start_year: int, start_month: int = 1, count: int = 12,
                 tz: str = DEFAULT_TZ, include_varshphal: bool = True,
                 birth_time_known: bool = True) -> dict:
    """The complete fact set for one yearly forecast.

    `include_varshphal` adds the annual chart chapter - annual lagna, muntha and its house, year-lord
    candidates. It is a flag rather than an assumption because it is a product decision: the chapter
    is what makes the word "varshphal" honest on the page, and it is also three more pages that
    somebody has to want.
    """
    if not birth_time_known:
        # REFUSED RATHER THAN DEGRADED SILENTLY, until the thinner product is actually built.
        #
        # Nothing in the engine's chart marks a birth time as assumed - a noon-assumed chart is
        # indistinguishable from a real one once computed - so this is the only place the distinction
        # can be enforced, and the caller has to say. Everything most of this report is made of
        # depends on the hour: the dasha dates come from the Moon's exact nakshatra, the house of
        # every transit comes from the lagna, and the favourable days come from tara bala, which needs
        # the birth nakshatra. Run on an assumed noon, all three would come out specific, dated and
        # wrong, and nothing downstream could tell. What genuinely survives a missing hour is the
        # transits from the Moon SIGN and the sade sati status - a real but much thinner product,
        # which is a pricing and labelling decision before it is a code one.
        raise ValueError(
            "a monthly forecast needs the birth time: the dasha dates come from the Moon's nakshatra, "
            "every transit house from the lagna, and the favourable days from tara bala. "
            "See engine.without_time for what can honestly be said without it")
    if count < 1:
        raise ValueError(f"a forecast needs at least one month, got {count}")
    if not 1 <= start_month <= 12:
        raise ValueError(f"start_month must be 1-12, got {start_month}")

    # Computed once for the whole report rather than per month: house lordship is a property of the
    # chart, and recomputing it twelve times would invite twelve chances to pass a different table.
    house_lords = lordships(chart)

    months = []
    for year, month in _walk(start_year, start_month, count):
        block = month_facts(chart, year, month, tz)
        days = month_days(chart, year, month)
        months.append({
            **block,
            "favourable_days": days["favourable"],
            "careful_days": days["careful"],
            "upay": monthly_upay(block),
            # WHICH AREAS THIS MONTH SPEAKS ABOUT, with the reason each one is in. The writer is given
            # this list and told to cover exactly it - the alternative is eleven areas every month and
            # twelve chapters that read the same.
            "areas": areas_for(block, house_lords),
        })

    facts = {
        # WHOSE CHART THIS IS. Nothing said so before, and the writer guessed - wrongly in all three
        # sample reports. The lagna appeared only by implication, as `house_from_lagna: 1` beside a
        # graha's sign, and "ascendant" only in "lord of the natal ascendant". So one report opened
        # with "लग्न मीन है" (that is the MOON sign), another with "लग्न मिथुन है" (that is nothing),
        # and a third called the ascendant sign itself the second house. The lagna is the most basic
        # fact in a chart and the one a reader checks first, so it is now stated rather than implied.
        #
        # Named "lagna" at this level on purpose: validator.collect_facts reads a `lagna` dict's sign
        # into lagna_signs, so the checker learns it from the same place the writer does, and the two
        # cannot drift apart. natal positions are deliberately NOT added - they would switch
        # check_house to its strict path, which these briefs' bare placements do not satisfy.
        "lagna": chart["lagna"],
        "moon_rashi": chart["moon_rashi"],
        "window": {
            "label": window_label(start_year, start_month, count),
            "starts": months[0]["starts"],
            "ends": months[-1]["ends"],
            "months": count,
        },
        "months": months,
    }
    if include_varshphal:
        facts["annual"] = _annual_chapters(chart, months[0]["starts"], months[-1]["ends"])
    return facts


def _annual_chapters(chart: dict, window_starts: str, window_ends: str) -> list[dict]:
    """Every varshphal year that overlaps the window, each labelled with what it covers.

    A CALENDAR YEAR USUALLY OVERLAPS TWO OF THEM. The varshphal year runs birthday to birthday, so
    for somebody born in July, January-to-December 2027 sits half inside the year that began in July
    2026 and half inside the one beginning July 2027 - different annual lagna, different muntha,
    different year lord. Carrying one of them and calling it "your year" would be wrong for six
    months of the report, and picking "the one that covers most of it" would be wrong quietly.
    """
    import datetime as dt

    birth = chart["input"]
    birth_date = dt.date.fromisoformat(birth["date"])
    birth_time = dt.time.fromisoformat(birth["time"])
    first_year = int(window_starts[:4]) - 1
    last_year = int(window_ends[:4]) + 1

    chapters = []
    for year in range(first_year, last_year + 1):
        annual = annual_chart(birth_date, birth_time, birth["lat"], birth["lon"], year,
                              tz=birth["timezone"])
        starts, ends = annual.starts.date().isoformat(), annual.ends.date().isoformat()
        if ends <= window_starts or starts > window_ends:
            continue
        chapter = varshphal_facts(annual)
        # WHICH PART OF THE REPORT THIS CHAPTER SPEAKS FOR, so the writer can say "from July" rather
        # than implying the whole book.
        chapter["covers_from"] = max(starts, window_starts)
        chapter["covers_to"] = min(ends, window_ends)
        covered = (dt.date.fromisoformat(chapter["covers_to"])
                   - dt.date.fromisoformat(chapter["covers_from"])).days
        chapter["covers_days"] = covered
        # A SLIVER IS FLAGGED, NOT DROPPED. A window ending just past a birthday can clip nineteen
        # days off the next varshphal year - a real year with its own lagna and muntha, but not worth
        # the same three pages as one covering eight months. Dropping it would be a small silent
        # inaccuracy; giving it equal weight would be a disproportionate one. The writer gets the fact
        # and the proportion, and gives it a sentence.
        chapter["minor"] = covered < MINOR_CHAPTER_DAYS
        chapters.append(chapter)
    return chapters


__all__ = ["MINOR_CHAPTER_DAYS", "report_facts", "window_label"]
