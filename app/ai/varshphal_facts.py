"""What the model is shown about somebody's year, and nothing it has to work out for itself.

This is the varshphal equivalent of `engine_facts`: it turns an `AnnualChart` into a flat, JSON-safe
dict of facts already in words. The shaping is the point. A model handed a datetime will reformat it,
and a model handed `muntha_house: 9` will sometimes write about the 9th house of the natal chart,
which is a different house and a different statement.

TWO THINGS ARE DELIBERATELY NOT HERE.

There is no single year lord. The engine explains at length why it offers candidates instead, and the
honest shape of that has to survive into the prompt: the candidates arrive as a list, each with its
reasons, and the brief tells the writer to present them as what they are. Flattening them to one name
here would make the whole argument pointless one layer down.

There is no prediction of lifespan, illness or death, and the brief says so in those words. The annual
chart is where classical texts are most tempting on exactly those subjects, and a paid report that
frightens somebody about their health is a worse product than one that says less.
"""

from __future__ import annotations

from app.engine.varshphal_chart import AnnualChart

#: What each house of the ANNUAL chart is about, for the muntha's placement. Deliberately mundane: the
#: muntha's house is the one fact this report leans on hardest, so the writer gets a plain subject
#: rather than a classical epithet it would have to interpret.
MUNTHA_HOUSE_THEMES = {
    1: "the person themselves - health, energy, how the year feels from inside",
    2: "money earned and held, family, speech",
    3: "courage, effort, siblings, short journeys, communication",
    4: "home, mother, property, peace of mind",
    5: "children, learning, creative work, what is enjoyed",
    6: "work and routine, competition, debts, discipline over health",
    7: "partnership - marriage and business both",
    8: "what is hidden or inherited, research, sudden change",
    9: "fortune, father, teachers, travel, belief and study",
    10: "work in the world, standing, responsibility, recognition",
    11: "income and gains, networks, elder siblings, things hoped for",
    12: "letting go, expense, distant places, rest and inner life",
}


def varshphal_facts(annual: AnnualChart) -> dict:
    """The year's facts, in words, for the prompt and for the fact validator.

    Every date is a string already written the way the report should write it, so the model never
    formats one and the PDF and the prose cannot disagree about when somebody's year begins.
    """
    muntha_house = annual.muntha_house
    return {
        "year": annual.year,
        "span": annual.span_text,
        "starts": f"{annual.starts.day} {annual.starts:%B %Y}",
        "ends": f"{annual.ends.day} {annual.ends:%B %Y}",
        # BOTH FORMS, AND THE ISO ONE IS NOT FOR THE MODEL. This docstring says these facts are for
        # the prompt "and for the fact validator", and they were not: collect_facts indexes dates with
        # _RE_DATA_DATE, which is ISO only, so "12 July 2026" went into the prompt and never into the
        # authorised set. The model then quoted the year boundary it had been handed and the judge
        # refused it as untraceable - five times in the first generated report, every one of them the
        # checker's fault and not the model's. The prose stays because the PDF and the text must not
        # disagree about when somebody's year begins; these two exist so the index can see it.
        "starts_on": f"{annual.starts:%Y-%m-%d}",
        "ends_on": f"{annual.ends:%Y-%m-%d}",
        # The clock time of the return, which is a real fact about the chart and the one thing that
        # makes an annual chart different from a birth chart cast the same day.
        "begins_at": f"{annual.starts:%H:%M}",
        "age_during_year": annual.completed_years,
        "natal_lagna": annual.natal_lagna["name"],
        "annual_lagna": annual.annual_lagna["name"],
        "annual_lagna_lord": annual.annual_lagna["lord"],
        "muntha_sign": annual.muntha["name"],
        "muntha_house": muntha_house,
        "muntha_house_theme": MUNTHA_HOUSE_THEMES[muntha_house],
        # A LIST, WITH REASONS, because that is what the tradition actually supports. See the module
        # docstring: collapsing this to one name would undo the engine's whole argument.
        "year_lord_candidates": [
            {"graha": c["graha"], "reasons": list(c["reasons"])} for c in annual.year_lord_candidates
        ],
        "year_lord_is_disputed": True,
    }


__all__ = ["MUNTHA_HOUSE_THEMES", "varshphal_facts"]
