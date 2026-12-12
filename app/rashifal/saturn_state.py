"""What Shani is actually doing to a rashi in a given year, computed rather than remembered.

THIS MODULE EXISTS BECAUSE FIVE PAGES WERE WRONG. The Taurus page said "no sade sati" while the
engine dated its rising phase from 3 June; Kanya and Makara denied a dhaiya while Shani sat in their
eighth and fourth houses; Simha and Dhanu said their dhaiya ended on 3 June when it resumes on 20
October. One cause behind all five: the engine's `sade_sati.active` and `dhaiya.active` flags are
computed AS OF A MOMENT - 1 January by default - so a sign that acquires an affliction in June reads
as having none, and one whose affliction resumes in October reads as finished.

The fix is not to read those flags more carefully. It is to derive the state from where Shani
actually is across the whole year, and to make every page DECLARE what it claims so the loader can
compare the claim with the calculation instead of a human comparing prose with a flag.

The classification is the standard one:

    Shani in the 12th, 1st or 2nd house from the Moon sign -> sade sati (the three phases)
    Shani in the 4th                                       -> dhaiya, kantak shani
    Shani in the 8th                                       -> dhaiya, ashtama shani

A window is a stretch of the year with one of those positions. 2027 has three Shani windows for
every sign - Meena, then Mesha from 3 June, then Meena again from 20 October - so a sign can have
an affliction that starts mid-year, ends mid-year, or pauses and resumes. All three shapes occur.
"""
from __future__ import annotations

SADE_SATI_HOUSES = (12, 1, 2)
KANTAK_HOUSE = 4
ASHTAMA_HOUSE = 8


def _phase_for(cycle_periods: list[dict], start: str, end: str) -> str | None:
    """The sade sati phase the engine gives for a window, or None if it names none.

    Matched by overlap rather than by equality: the engine's phases and Shani's sign-changes do not
    fall on the same days, and a window inside a longer rising phase is still rising.
    """
    for period in cycle_periods or ():
        if period.get("start", "") <= start < period.get("end", "") or \
           period.get("start", "") < end <= period.get("end", ""):
            return period.get("phase")
    return None


def saturn_state(rashi: str, period: str) -> dict:
    """The authoritative Saturn state for a rashi-year: what applies, and over which dates.

    Shape, and it is deliberately boring so a payload can state the same thing:

        {"sade_sati": {"phase": "rising", "windows": [["2027-06-03", "2027-10-20"]]} | None,
         "dhaiya":    {"kind": "ashtama", "windows": [[...], [...]]} | None,
         "houses":    [[house, start, end], ...]}
    """
    from app.rashifal.brief import build_brief

    brief = build_brief(rashi, period)
    stays = [stay for stay in brief["slow_graha_stays"] if stay["graha"]["name"] == "Shani"]
    cycle = ((brief["saturn"].get("sade_sati") or {}).get("cycle") or {}).get("periods") or []

    houses = [[stay["house"], stay["from"], stay["to"]] for stay in stays]
    sade, kantak, ashtama, phases = [], [], [], []
    for house, start, end in houses:
        if house in SADE_SATI_HOUSES:
            sade.append([start, end])
            found = _phase_for(cycle, start, end)
            if found:
                phases.append(found)
        elif house == KANTAK_HOUSE:
            kantak.append([start, end])
        elif house == ASHTAMA_HOUSE:
            ashtama.append([start, end])

    state: dict = {"houses": houses, "sade_sati": None, "dhaiya": None}
    if sade:
        # The phase a reader needs is the one that applies: a peak if any window peaks, because that
        # is the part worth planning around, and otherwise whatever the engine named.
        phase = "peak" if "peak" in phases else (phases[0] if phases else None)
        state["sade_sati"] = {"phase": phase, "windows": sade}
    if kantak or ashtama:
        # Both cannot apply in one year - the 4th and the 8th are never both occupied by one graha -
        # so whichever occurs is the kind.
        state["dhaiya"] = {"kind": "kantak" if kantak else "ashtama",
                           "windows": kantak or ashtama}
    return state


def declaration(rashi: str, period: str) -> dict:
    """Just the part a payload declares: the claim, without the house working."""
    full = saturn_state(rashi, period)
    return {"sade_sati": full["sade_sati"], "dhaiya": full["dhaiya"]}
