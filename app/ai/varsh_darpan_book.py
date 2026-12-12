"""Varsh Darpan as a book: one part for the year, one chapter per month, one call per chapter.

ONE CHAPTER PER CALL IS NOT A COST CHOICE, it is the only thing that works, and `book.plan` already
paid to find that out. Its note records the measurement: asked for two chapters in one call, Sonnet
writes the first in full and abandons the second - an empty body in Marathi, a part named
`..._placeholder_unused` in English - with `stop_reason: end_turn` and output at a sixth of the cap, so
nothing was truncated and nothing was too long. It is the SECOND CHAPTER that gets dropped. For a
twelve-month product the temptation to batch three months a call is obvious and it would silently ship
reports with months 2, 3, 5, 6, 8, 9, 11 and 12 missing. The extra calls are nearly free anyway: they
read the same cached prefix, which is 85% of each call's input.

THE BRIEF FOR A MONTH IS BUILT FROM THAT MONTH'S FACTS, not from a template. Each month names the
areas it should cover - chosen by `engine.monthly_areas` from the month's own events and
pratyantardasha - with the reason each one is in, and the writer is told to cover exactly those. A
brief that listed all eleven areas every month would produce twelve chapters that read the same, which
is this product's first and largest quality risk.
"""

from __future__ import annotations

from app.ai.book import Call, Chapter, Part

#: What the writer is told about each area, in the order a chapter should take them.
AREA_BRIEFS = {
    "career": "work and standing: what this month asks of them at work, and what it rewards",
    "money": "money earned and spent this month, and what to plan for",
    "health": "WELLBEING ADVICE ONLY - exercise, routine, sleep, diet, a check-up. Never a prediction "
              "of illness, and never a reassurance about one either",
    "family": "home and family: the people around them, and the month's mood at home",
    "business": "business and dealings with others, where the chart's factors show it",
    "love_marriage": "love and marriage, as the month's factors actually indicate",
    "children": "children and learning",
    "property": "home, land and property matters",
    "travel": "travel: which stretches of the month suit a journey and which ask for care. CAUTION "
              "ADVICE ONLY - allow time, keep plans simple. Never a prediction of an accident",
    "vehicle": "the vehicle: servicing, care and sensible driving. CAUTION ADVICE ONLY. Never a "
               "prediction of an accident",
    "partnerships": "partnerships, where the chart's partnership factors show it",
}

MONTH_WORDS = "700-950 words"


def _month_brief(month: dict) -> str:
    """What the writer is told for one month, assembled from that month's own facts."""
    lines = [
        f"THIS CHAPTER IS {month['label'].upper()} ONLY, {month['starts']} to {month['ends']}. "
        "Every date you name must fall inside it.",
        "",
        "Open with the running dasha and any change inside the month, using the dates given. "
        "Then the transits: say where the slow grahas stand, from the Moon and from the lagna, and "
        "name the dated events where there are any. A month with no event is a steady month - say "
        "what is steady rather than inventing news.",
    ]
    if month.get("status_changes"):
        lines.append(
            "SAY THIS PLAINLY AND EARLY: " + "; ".join(
                f"{c['what'].replace('_', ' ')} "
                + ("ends" if c["becomes"] == "over" else "begins")
                + f" on {c['date']}"
                for c in month["status_changes"])
            + ". For a reader who has lived with it, this is the most important line in the book.")
    areas = month.get("areas") or {}
    if areas:
        lines += ["", f"COVER EXACTLY THESE {len(areas)} AREAS, and no others - each is here because "
                      "of a fact in this month's chart:"]
        for area, why in areas.items():
            brief = AREA_BRIEFS.get(area, area.replace("_", " "))
            lines.append(f"  - {area}: {brief}. In this month because {why[0]}")
    lines += [
        "",
        f"Then the month's dates: favourable {', '.join(month.get('favourable_days') or []) or 'none stand out'}"
        f"; asking for care {', '.join(month.get('careful_days') or []) or 'none stand out'}. "
        "Say what they are good for, not merely that they are good.",
        "",
        "Close with the month's upay EXACTLY as given in the facts - the deity, the mantra and the "
        "simple act. Do not substitute a mantra, do not translate one, and do not add another.",
        "",
        "DO NOT repeat a sentence or an observation from another month. Each month has its own facts; "
        "if you find yourself writing what you wrote in another chapter, write this month's instead.",
    ]
    return "\n".join(lines)


def build_year(facts: dict) -> tuple[Part, ...]:
    """The parts for one Varsh Darpan: the annual chapter(s) if present, then one per month."""
    parts: list[Part] = []

    annual = facts.get("annual") or []
    if annual:
        chapters = []
        for index, chapter in enumerate(annual, start=1):
            minor = chapter.get("minor")
            chapters.append(Chapter(
                id=f"annual_{index}",
                brief=(
                    f"The varshphal year {chapter['span']}, which covers {chapter['covers_from']} to "
                    f"{chapter['covers_to']} of this report. Annual ascendant {chapter['annual_lagna']} "
                    f"(lord {chapter['annual_lagna_lord']}); muntha in {chapter['muntha_sign']}, the "
                    f"{chapter['muntha_house']}th house of the annual chart - {chapter['muntha_house_theme']}. "
                    "The year lord is given as CANDIDATES with the reason each qualifies: present them "
                    "as that, name the reasons, and do not pick one. Schools disagree and we do not "
                    "pretend otherwise."
                    + (" Keep this to a short paragraph: it covers only a few days of this report."
                       if minor else "")),
                words="120-200 words" if minor else "350-550 words",
            ))
        parts.append(Part("annual", "A", "Your year's own chart", tuple(chapters)))

    months = [
        Chapter(id=f"month_{month['year']}_{month['month']:02d}",
                brief=_month_brief(month),
                words=MONTH_WORDS,
                labels={"en": month["label"]})
        for month in facts["months"]
    ]
    parts.append(Part("months", "B", "Month by month", tuple(months)))
    return tuple(parts)


def plan_year(parts: tuple[Part, ...]) -> list[Call]:
    """One call per chapter. See the module docstring: this is measured, not frugal."""
    calls: list[Call] = []
    by_id = {part.id: part for part in parts}

    annual = by_id.get("annual")
    if annual:
        for index, chapter in enumerate(annual.chapters):
            calls.append(Call(
                key=f"VD-annual-{index + 1}",
                parts=(Part(annual.id, annual.label, annual.brief, (chapter,)),),
                # The first call carries the front matter, so the title and summary are written by
                # something that has already read the year rather than by a thirteenth call.
                wants_front_matter=(index == 0),
            ))

    months = by_id["months"]
    for position, chapter in enumerate(months.chapters):
        calls.append(Call(
            key=f"VD-{chapter.id}",
            parts=(Part(months.id, months.label, months.brief, (chapter,)),),
            wants_front_matter=(not annual and position == 0),
        ))
    return calls


__all__ = ["AREA_BRIEFS", "MONTH_WORDS", "build_year", "plan_year"]
