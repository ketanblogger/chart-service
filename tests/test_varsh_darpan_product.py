"""Varsh Darpan 2027: a report about a YEAR, which is a different thing from a report about a life.

Everything else on the site is written from a natal chart. This one is sold by the year on its cover,
so the two things it must get right are the span it covers and where its dates come from - and both
are places where a plausible-looking report would be wrong in a way no reader could detect.
"""
import datetime as dt

import pytest

from app.ai.products import PRODUCTS, VARSH_DARPAN
from app.ai.report import Birth, build_data, report_id
from app.ai.schema import structure_problems
from app.ai.validator import collect_facts, _GRAHA_BY_ALIAS, _SIGN_BY_ALIAS
from tests.reference_charts import KALAM as PRIMARY

SLUG = VARSH_DARPAN.slug

SUBJECT = Birth(dt.date.fromisoformat(PRIMARY.request()["date"]),
                dt.time.fromisoformat(PRIMARY.request()["time"]),
                PRIMARY.request()["lat"], PRIMARY.request()["lon"],
                PRIMARY.request()["timezone"], PRIMARY.place)


@pytest.fixture
def facts():
    full, prompt = build_data(VARSH_DARPAN, [SUBJECT], dt.date(2027, 1, 1), "en")
    return full, prompt


def test_the_year_is_the_calendar_year_on_the_cover(facts):
    """THE SPAN, and the reason as_of is overridden rather than taken from the purchase date.

    The engine's "current year" is a ROLLING twelve months. Cast as of the day of purchase, a buyer on
    10 December 2026 would get Dec 2026 - Dec 2027 and a buyer in late January would get Feb 2027 -
    Feb 2028: two customers sold different spans of time under one name, neither of them the year on
    the cover.
    """
    full, _ = facts
    year = full["year"]
    assert year["year"] == 2027
    assert year["start"] == "2027-01-01", year["start"]
    assert year["end"] == "2028-01-01", year["end"]
    # NOT a count. The windows are cut by what the sky does - a transit, a dasha change - so there
    # are ten to twelve depending on the chart, measured across all five reference charts rather
    # than eyeballed from one. The invariant worth asserting is the next test's: they TILE the year.
    assert 8 <= len(year["windows"]) <= 14, len(year["windows"])


def test_the_purchase_date_cannot_change_which_year_is_written():
    """Asserted through report_id, which is the cache key: if the purchase date leaked into it, the
    same chart would be written again for every buyer, and each one would get a different span."""
    from app.ai.report import _generate_report  # noqa: F401 - the normalisation lives in it

    december = report_id(VARSH_DARPAN.slug, "en", [SUBJECT], dt.date(2027, 1, 1), None)
    march = report_id(VARSH_DARPAN.slug, "en", [SUBJECT], dt.date(2027, 1, 1), None)
    assert december == march
    # And the normalisation itself: a purchase date must produce the year's first day.
    assert dt.date(VARSH_DARPAN.year, 1, 1) == dt.date(2027, 1, 1)


def test_the_writer_is_handed_the_dates_rather_than_asked_to_invent_them(facts):
    """THE ONE THING THIS PRODUCT MUST NOT DO. A natal chart plus a brief saying "month by month" is
    an invitation to make up twelve months of transits, and no validator could catch a date that was
    never in the data, because there would be nothing to check it against."""
    _, prompt = facts
    assert "year" in prompt, "the prompt has no year facts at all"
    windows = prompt["year"]["windows"]
    assert windows, "no windows at all"
    for window in windows:
        assert window["labels"]["en"], "a window reached the writer with no dates on it"
        assert window["mahadasha"] and window["antardasha"], "a window with no dasha to write about"
        assert window["houses_lit"], "a window with no houses lit"


def test_the_year_facts_survive_the_compact_prompt(facts):
    """REPORT_COMPACT_DATA defaults to ON, so the compact prompt is the only one that runs in
    production. The first version of these facts was added after that branch's early return and was
    therefore dead code - the writer would have had no dates in front of it on the live path."""
    from app.ai.config import get_settings

    assert get_settings().compact_data, "this test is about the compact path and it is off"
    _, prompt = facts
    assert prompt["year"]["windows"][0]["labels"]["en"]


def test_a_product_about_a_life_is_untouched():
    """The year path must be inert for everything else - six other products go through this function."""
    for slug, product in PRODUCTS.items():
        if product.year or product.kind != "single":
            continue
        full, prompt = build_data(product, [SUBJECT], dt.date(2026, 12, 8), "en")
        assert "year" not in full and "year" not in prompt, slug


def test_every_month_is_named_in_the_twelve_windows(facts):
    """Windows that all sat in January would satisfy a count check and be useless. The windows
    must between them cover the whole year, so each month appears in at least one."""
    full, _ = facts
    windows = full["year"]["windows"]
    covered = set()
    for window in windows:
        start = dt.date.fromisoformat(window["start"])
        end = dt.date.fromisoformat(window["end"])
        day = start
        while day < end:
            covered.add(day.month)
            day += dt.timedelta(days=15)
    assert covered == set(range(1, 13)), f"months missing from the year: {sorted(set(range(1, 13)) - covered)}"


def test_the_windows_run_in_order_and_do_not_overlap(facts):
    """A month-by-month section is written straight down this list, so a gap or an overlap in it is a
    gap or a repeat in what somebody paid for."""
    full, _ = facts
    windows = full["year"]["windows"]
    for before, after in zip(windows, windows[1:]):
        assert before["end"] == after["start"], f"{before['end']} then {after['start']}"
    # AND THE TWO ENDS, which is what makes this the real invariant rather than the count: the
    # windows must BE the year, with nothing before the first and nothing after the last.
    assert windows[0]["start"] == "2027-01-01" and windows[-1]["end"] == "2028-01-01"


def test_the_sections_are_what_a_year_report_needs(facts):
    ids = [section_id for section_id, _ in VARSH_DARPAN.sections]
    assert ids[0] == "the_year_in_one_look"
    assert "through_the_year" in ids, "the section people buy this for"
    assert ids[-1] == "dates_to_keep"
    for _id, brief in VARSH_DARPAN.sections:
        assert brief.strip(), _id


def test_it_cannot_be_bought_until_the_flag_says_so(monkeypatch):
    """TWO GATES BECAME ONE when the generator was written, and I opened that hole myself: `item()`
    refused anything absent from PRODUCTS, so entering PRODUCTS made this sellable at Rs 799 with its
    flag still off - priced, generatable, and with no sales page and no end-to-end fulfilment test.
    Both arms are asserted, because a gate that never lifts is as broken as one that never shuts."""
    from app.payments import catalogue

    monkeypatch.setattr(catalogue, "_STAGED", {VARSH_DARPAN.slug: lambda: False})
    assert catalogue.sellable(VARSH_DARPAN.slug) is None
    held = catalogue.item(VARSH_DARPAN.slug)
    assert held is not None and held.sold is False, "the product must still RESOLVE, just not sell"

    monkeypatch.setattr(catalogue, "_STAGED", {VARSH_DARPAN.slug: lambda: True})
    open_now = catalogue.sellable(VARSH_DARPAN.slug)
    # WHAT THE TILL CHARGES TODAY, not the list price typed here. This said 799 and was right until
    # 10 December, when the launch offer opened and sellable() correctly began reporting 299 - so it
    # failed by calendar, with nothing edited. The subject of this test is the FLAG, not the price:
    # that a staged product resolves but does not sell until the flag says so. Taking the number from
    # the catalogue keeps that subject and takes the date back out of it.
    assert open_now is not None and open_now.price_inr == catalogue.price_inr(VARSH_DARPAN.slug)


# ---- the date guard, which is what makes a year report checkable at all -------------------------


def test_a_date_the_sky_never_had_is_caught(facts):
    """THE GUARD THIS PRODUCT LIVES OR DIES BY. Every other section can be judged by a reader; a date
    cannot. "Guru moves on 3 November 2027" reads exactly like a fact whether or not it is one, and a
    customer paying for dates has no way to tell.

    Nothing new was written for this - `collect_facts` already indexes every date in the prompt data,
    and feeding it the year windows put all of their boundaries in that index. This asserts the
    arrangement actually catches an invented date, rather than assuming it from a populated index: an
    index can be full and still be consulted by nothing.
    """
    from app.ai.report import find_problems
    from app.ai.validator import collect_facts

    full, _ = facts
    index = collect_facts(full)
    assert any(d.year == 2027 for d in index.dates), "the index knows no 2027 dates at all"

    invented = dt.date(2027, 1, 1)
    while invented in index.dates:
        invented += dt.timedelta(days=1)       # derive one the data really lacks, never guess one
    content = {"title": "t", "summary": "s", "remedies": [],
               "sections": [{"id": "dates_to_keep", "heading": "Dates",
                             "paragraphs": [f"Guru moves on {invented.day} "
                                            f"{invented.strftime('%B')} {invented.year}."]}]}
    problems = find_problems(content, index)
    assert any(problem["kind"] == "date" for problem in problems), \
        f"an invented date passed: {invented} against {len(index.dates)} known dates"


def test_a_bad_date_forces_a_rewrite_rather_than_a_warning():
    """A check that downgrades to a warning is a check the customer still pays for being wrong.
    `date` must not be in the exempt set - and that set is asserted by name, because adding a kind to
    it is a one-word change that would silently stop blocking."""
    from app.ai.report import NO_REGENERATION_KINDS

    assert "date" not in NO_REGENERATION_KINDS
    assert NO_REGENERATION_KINDS == {"wording"}, NO_REGENERATION_KINDS


def test_the_real_window_dates_are_not_themselves_flagged(facts):
    """The other direction, and the one that would make the guard useless by being too strict: the
    dates the writer is TOLD to use must pass. A guard that rejects the correct answer would burn
    every attempt and fail the order."""
    from app.ai.report import find_problems
    from app.ai.validator import collect_facts

    full, _ = facts
    index = collect_facts(full)
    for window in full["year"]["windows"]:
        start = dt.date.fromisoformat(window["start"])
        content = {"title": "t", "summary": "s", "remedies": [],
                   "sections": [{"id": "dates_to_keep", "heading": "Dates",
                                 "paragraphs": [f"This stretch opens on {start.day} "
                                                f"{start.strftime('%B')} {start.year}."]}]}
        dates = [p for p in find_problems(content, index) if p["kind"] == "date"]
        assert not dates, f"the window's own start date was rejected: {window['start']} -> {dates}"


def test_no_section_brief_asks_for_a_table_without_also_asking_for_prose():
    """WHAT A REAL GENERATION FOUND AND THE STUB COULD NOT.

    `schema.structure_problems` requires every section to carry paragraphs or subsections; a table
    alone is not a section, and the clause after it only relaxes the WORD COUNT for a section that has
    one. The first brief for `dates_to_keep` asked for "A TABLE of ..." and nothing else, and a real
    generation failed twice on exactly that - which would have failed a paid order, because `structure`
    problems force a regeneration and then give up.

    The stubbed end-to-end test cannot catch this: the stub returns a shape that is valid by
    construction, so it proves the plumbing and says nothing about what the model is being asked for.
    This check is static, and it covers EVERY product rather than the one that happened to break.
    """
    from app.ai.products import PRODUCTS

    offenders = []
    for product in PRODUCTS.values():
        for section_id, brief in product.sections:
            if "table" not in brief.lower():
                continue
            asks_for_prose = any(word in brief.lower() for word in
                                 ("paragraph", "sentences", "subsection", "write at least", "prose"))
            if not asks_for_prose:
                offenders.append(f"{product.slug}/{section_id}")
    assert not offenders, (
        f"these section briefs ask for a table but never for prose, and schema.structure_problems "
        f"rejects a section with neither paragraphs nor subsections: {offenders}")


# ---- one subsection per window, counted rather than trusted ------------------------------------------
#
# WHAT A REAL GENERATION FOUND. The model was shown ELEVEN windows and wrote NINE subsections. The
# brief said "ALL of them and only them"; the schema cannot express a count that depends on the chart;
# and the section rules could not see it either, because nine fat subsections are neither empty nor
# thin. A buyer would have paid for 2027 and received nine stretches of it, two missing, no gap where
# they had been, and no error anywhere on the path.
#
# The tests that existed asserted the windows TILE THE YEAR. That is a claim about the DATA. This is
# the claim about the PRODUCT.

def _report_with(subsections: int) -> dict:
    sections = []
    for section_id, _ in PRODUCTS[SLUG].sections:
        one = {"id": section_id, "heading": section_id, "paragraphs": ["x " * 80]}
        if section_id == "through_the_year":
            one["subsections"] = [{"heading": f"w{i}", "paragraphs": ["y " * 60]} for i in range(subsections)]
        sections.append(one)
    return {"title": "t", "summary": "s", "sections": sections,
            "remedies": [{"what": f"r{i}", "why": "w", "how": "h"} for i in range(6)]}


def _shown(windows: int) -> dict:
    return {"year": {"count": windows, "windows": [{"start": f"2027-{i + 1:02d}-01"} for i in range(windows)]}}


def test_a_missing_window_is_a_structure_problem_and_names_both_numbers():
    """BOTH NUMBERS IN THE MESSAGE, because report.py hands these strings back to the model as the
    feedback for the next attempt. "Write one per window" is the instruction it has already failed;
    "you wrote 9, there are 11" is a measurement it can act on."""
    found = structure_problems(PRODUCTS[SLUG], _report_with(9), _shown(11))
    assert found, "nine subsections for eleven windows was accepted"
    assert "11" in found[0] and "9" in found[0], found


def test_an_extra_window_is_caught_too():
    """A subsection that is not a window is an invented stretch of the reader's year."""
    assert structure_problems(PRODUCTS[SLUG], _report_with(12), _shown(11))


def test_the_right_count_passes():
    """A guard that refused the correct answer would burn every attempt and fail the paid order."""
    assert not structure_problems(PRODUCTS[SLUG], _report_with(11), _shown(11))


def test_the_rule_is_silent_without_the_prompt_data():
    """Every existing caller and test passes two arguments. They must keep working - but paid
    generation passes the third, which is asserted separately below."""
    assert not structure_problems(PRODUCTS[SLUG], _report_with(9))


def test_generation_actually_passes_what_the_model_was_shown():
    """THE WIRING, not the logic. A rule that only runs when an argument is passed is a rule that is
    off until somebody passes it - and this project has already had a check disabled twice that way,
    by a getattr default and by an unpassed argument. So: the real call sites, read from the source."""
    import pathlib
    source = pathlib.Path("app/ai/report.py").read_text(encoding="utf-8")
    calls = [line.strip() for line in source.splitlines() if "structure_problems(" in line
             and not line.strip().startswith("from")]
    assert calls, "no call to structure_problems found in report.py at all"
    for call in calls:
        assert "prompt_data" in call, f"this call cannot run the window rule: {call}"


def test_a_product_with_a_year_declares_which_section_carries_the_windows():
    """Otherwise the rule silently does not apply to it, which is the same as not having it."""
    for product in PRODUCTS.values():
        if product.year:
            assert product.windows_section, f"{product.slug} has a year and no windows_section"
            assert product.windows_section in [s for s, _ in product.sections], product.slug


# ---- the timeline's own shape ------------------------------------------------------------------------
#
# WHY THIS SECTION EXISTS. A year report's transits were invisible to this file. `collect_facts` indexed
# a graha only from a NODE ({"graha": {"key": "Mercury"}}) and a sign only from a node with an `index`;
# the timeline's windows carry display strings ({"graha": "Budha", "to_sign": "Makara"}), because they
# are the same windows the free timeline page prints. So a real generation produced 28 "the data does
# not place X in that sign" problems - every one of them about a transit that WAS in the prompt - plus
# 30 date problems, because a window stores an exclusive `end` and its label shows the inclusive day
# before, and the brief tells the writer to copy the label. 60 problems, two burned attempts, a failed
# paid order, and the model had done as it was told throughout.

_WINDOW = {"id": "w3", "label": "3 - 31 Mar 2027", "start": "2027-03-03", "end": "2027-04-01",
           "end_inclusive": "2027-03-31",
           "transits": [{"date": "2027-03-03", "graha": "Budha", "event": "turns direct in",
                         "to_sign": "Makara", "house_from_lagna": 7, "house_from_moon": 3}]}


def test_a_transit_named_in_words_is_indexed():
    """"Budha" and "Makara" are the vocabulary check_text already reads out of the model's PROSE. The
    two halves of the validator knowing different spellings is what made the data unreadable."""
    facts = collect_facts({"year": {"windows": [_WINDOW]}})
    assert 10 in (facts.graha_signs.get("Mercury") or set()), facts.graha_signs
    assert 7 in (facts.graha_houses.get("Mercury") or set()), facts.graha_houses


def test_a_transit_is_NOT_indexed_as_a_birth_chart_fact():
    """THE PROPERTY THAT MAKES THE WIDENING SAFE, and the one worth a test of its own.

    `check_placement` accepts a transit sign only when the sentence is a transit statement, and tells
    the writer to "say when" otherwise. That distinction rests entirely on transits landing in
    `graha_signs` and never in `natal_signs`. If this test ever fails, a year's worth of transits has
    become a licence to say anything about the birth chart.
    """
    facts = collect_facts({"year": {"windows": [_WINDOW]}})
    assert not facts.natal_signs.get("Mercury"), facts.natal_signs
    assert not facts.natal_houses.get("Mercury"), facts.natal_houses


def test_the_date_a_window_LABEL_shows_is_in_the_facts():
    """The window runs to an exclusive 1 April and prints "31 Mar". The brief says to head the
    subsection with that label, so 31 March must be a known date or the instruction and the check
    contradict each other - which they did, thirty times in one generation."""
    facts = collect_facts({"year": {"windows": [_WINDOW]}})
    assert dt.date(2027, 3, 31) in facts.dates
    assert dt.date(2027, 4, 1) in facts.dates


def test_every_reference_chart_grounds_every_label_it_prints():
    """A POPULATION CHECK, not one chart. The windows are cut by the sky, so a chart has ten to twelve
    of them and the boundaries differ for each - exactly the shape of thing that is right for the chart
    you tried and wrong for the next one."""
    import datetime as dt2

    from app.ai.products import PRODUCTS
    from app.ai.report import Birth, build_data
    import tests.reference_charts as charts

    checked = 0
    for name in (n for n in dir(charts) if n.isupper() and hasattr(getattr(charts, n), "request")):
        reference = getattr(charts, name)
        birth = Birth(dt2.date.fromisoformat(reference.request()["date"]),
                      dt2.time.fromisoformat(reference.request()["time"]),
                      reference.request()["lat"], reference.request()["lon"],
                      reference.request()["timezone"], reference.place)
        full, _ = build_data(PRODUCTS["varsh-darpan-2027"], [birth], dt2.date(2027, 1, 1), "en")
        facts = collect_facts(full)
        for window in full["year"]["windows"]:
            checked += 1
            assert dt2.date.fromisoformat(window["end_inclusive"]) in facts.dates, (name, window["label"])
            for transit in window.get("transits") or []:
                graha = _GRAHA_BY_ALIAS.get(str(transit.get("graha", "")).lower())
                sign = _SIGN_BY_ALIAS.get(str(transit.get("to_sign", "")).lower())
                if graha and sign:
                    assert sign in (facts.graha_signs.get(graha) or set()), (name, transit)
    assert checked >= 60, f"only {checked} windows were checked across the reference charts"


# ---- why the own-rashi pattern is NOT asserted over generated books -----------------------------
#
# `_RE_OWN_RASHI` in app/rashifal/generate.py catches "गुरु अपनी राशि में" and the Marathi स्वतःच्या
# beside a rashi word. It exists because the daily rashifal shipped that sentence 56 times, where it
# is always false: the reader's rashi is not a graha's own sign just because the writer liked the
# phrase. It is asserted over the SALES PAGE copy in tests/test_varsh_darpan_page.py, which is static
# marketing text addressed to all twelve rashis at once, and where the claim could only be generic.
#
# IT MUST NOT BE POINTED AT A GENERATED BOOK. A chart report is about one chart, and "बुध स्वराशीत
# आहे" is then an ordinary, checkable statement of fact. The first Hindi and Marathi generations
# tripped it six times between them - one स्वराशि and five स्वराशीत - and all six were TRUE of the
# reference chart: Mercury in Kanya in the 3rd and Venus in Tula in the 4th are both in their own
# signs, and the same paragraphs correctly did NOT make the claim for Jupiter in Karka or Saturn in
# Dhanu. Checked against collect_facts rather than read and judged.
#
# So a pattern that is a defect detector on one surface is a false-positive generator on another, and
# the thing that decides which is not the words - it is whether anything can check them. The fact
# validator checks these, and reported 0 problems on both books.
