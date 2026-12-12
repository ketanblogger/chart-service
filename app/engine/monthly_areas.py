"""Which areas of life a given month should actually speak about.

THE PROBLEM THIS SOLVES IS PADDING, and for a twelve-chapter product it is the main quality risk.
The spec lists eleven areas - career, business, money, health, love and marriage, children, family,
property, travel, vehicle, partnerships - and a writer handed all eleven every month will produce
twelve nearly identical chapters, because for most months most areas have nothing new in them. The
spec already says as much in two places: Mars appears "where it matters", and partnerships appear
"only where the chart's partnership factors show it".

So an area earns its place in a month by one of two routes, both of them facts from the chart rather
than a model's sense of what to write about:

  * a forecast graha STANDS in one of the area's houses this month, counted from the lagna or from
    the Moon - the month's own transit activity, which is why the area list changes month to month;
  * the month's dasha lord RULES one of the area's houses - a connection that holds for as long as
    that period runs, which is why some areas stay in for several months together.

FOUR AREAS ARE ALWAYS IN. Career, money, health and family are what people buy a yearly forecast
for; a chapter silent on all four because no graha happened to transit those houses would read as a
gap rather than as restraint. The other seven are gated, and a month typically keeps three or four of
them - which is what makes twelve chapters different from each other.
"""

from __future__ import annotations

#: area -> (the house it is PRIMARILY read from, supporting houses). Ordinary assignments; nothing
#: here is novel. The split matters: gating on the whole set let almost every area in every month,
#: because five forecast grahas counted from two reference points cover most of the twelve houses
#: between them. An area earns its place on its PRIMARY house and nothing else; the supporting houses
#: only add reasons to an area that is already in.
AREA_HOUSES = {
    "career":        (10, (6, 1)),
    "money":         (2, (11,)),
    "health":        (6, (1,)),
    "family":        (4, (2,)),
    "business":      (7, (10, 11, 3)),
    "love_marriage": (7, (5,)),
    "children":      (5, ()),
    "property":      (4, ()),
    "travel":        (9, (3, 12)),
    "vehicle":       (4, ()),
    "partnerships":  (7, ()),
}

#: Always written, whatever the month holds. See the module docstring.
ALWAYS = ("career", "money", "health", "family")


def _lord_key(period: dict | None) -> str | None:
    return ((period or {}).get("lord") or {}).get("key")


def areas_for(month: dict, lordships: dict) -> dict:
    """{area: [reasons]} for the areas this month should cover.

    `lordships` is `app.ai.compact.lordships(chart)` - the engine's own house-lordship lookup, so
    nothing here works out a lordship from memory.
    """
    reasons: dict[str, list[str]] = {area: [] for area in ALWAYS}

    def note(area: str, why: str, *, opens: bool) -> None:
        """`opens` says whether this reason is strong enough to bring a gated area IN at all."""
        if area not in reasons and not opens:
            return
        reasons.setdefault(area, []).append(why)

    # WHAT OPENS AN AREA MUST BE SPECIFIC TO THIS MONTH. Standing positions cannot be: a slow graha
    # sits in the same house for months, which is precisely why they exist, so gating on them gave
    # three distinct area-sets across a whole year and put property and vehicle in all twelve. The
    # month's own news is its transit EVENTS and its pratyantardasha, which changes every month or two.
    for event in month.get("events", ()):
        for area, (primary, supporting) in AREA_HOUSES.items():
            if event["house_from_lagna"] == primary:
                note(area, f"{event['graha']} {event['type']} on {event['date']} in your {primary}th house",
                     opens=True)
            elif event["house_from_lagna"] in supporting:
                note(area, f"{event['graha']} {event['type']} on {event['date']}", opens=False)

    # THE PRATYANTARDASHA OPENS, the antardasha only supports. The antardasha here runs thirteen
    # months, so letting it open areas would hold the same ones open all year.
    dasha = month.get("dasha") or {}
    pratyantar = _lord_key(dasha.get("pratyantardasha"))
    if pratyantar:
        ruled = set(lordships.get(pratyantar, {}).get("rules_houses") or ())
        for area, (primary, _) in AREA_HOUSES.items():
            if primary in ruled:
                note(area, f"the pratyantardasha lord {pratyantar} rules your {primary}th house",
                     opens=True)

    # MARS IS THE VEHICLE GRAHA, which is the spec's "Mars where it matters" read literally. Property
    # and vehicle are both read from the 4th in tradition, so gating them identically put both in
    # every month; vehicle is the one that needs a reason of its own.
    mars = next((s for s in month.get("standing", ()) if s["graha"] == "Mars"), None)
    if mars and (mars["house_from_lagna"] in (4, 3, 12) or mars["retrograde"]):
        where = "retrograde" if mars["retrograde"] else f"in your {mars['house_from_lagna']}th house"
        note("vehicle", f"Mars is {where} this month", opens=True)

    # Supporting reasons from the standing positions, for areas already in.
    for standing in month.get("standing", ()):
        for area, (primary, supporting) in AREA_HOUSES.items():
            if standing["house_from_lagna"] == primary:
                note(area, f"{standing['graha']} stands in your {primary}th house", opens=False)
            elif standing["house_from_moon"] == primary:
                note(area, f"{standing['graha']} stands in the {primary}th from your Moon", opens=False)

    antar = _lord_key(dasha.get("antardasha"))
    if antar:
        ruled = set(lordships.get(antar, {}).get("rules_houses") or ())
        for area, (primary, _) in AREA_HOUSES.items():
            if primary in ruled:
                note(area, f"the antardasha lord {antar} rules your {primary}th house", opens=False)

    for area in ALWAYS:
        if not reasons[area]:
            reasons[area] = ["a standing area of the report, with nothing specific active this month"]
    return {area: why for area, why in reasons.items() if why}


__all__ = ["ALWAYS", "AREA_HOUSES", "areas_for"]
