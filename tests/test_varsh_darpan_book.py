"""Varsh Darpan's parts and calls."""

import datetime as dt

import pytest

from app.ai.varsh_darpan_book import AREA_BRIEFS, build_year, plan_year
from app.ai.varsh_darpan_facts import report_facts
from app.engine.chart import compute_chart
from app.engine.monthly_areas import AREA_HOUSES

TZ = "Asia/Kolkata"


@pytest.fixture(scope="module")
def facts():
    chart = compute_chart(dt.date(1990, 7, 12), dt.time(9, 30), 18.5204, 73.8567, tz=TZ)
    return report_facts(chart, 2027, 1, 12, TZ)


def test_every_call_writes_exactly_one_chapter(facts):
    """THE RULE THAT IS NOT NEGOTIABLE, and `book.plan` paid to learn it: asked for two chapters in
    one call, Sonnet writes the first in full and abandons the second - an empty body in Marathi, a
    part named `..._placeholder_unused` in English - with stop_reason `end_turn` and output at a
    sixth of the cap, so nothing was truncated and nothing was too long. It is the SECOND CHAPTER
    that gets dropped.

    For twelve months the temptation to batch three a call is obvious, and it would ship reports
    quietly missing eight of the twelve months. The extra calls read the same cached prefix, which is
    85% of each call's input, so they cost very little."""
    calls = plan_year(build_year(facts))
    for call in calls:
        chapters = [c for part in call.parts for c in part.chapters]
        assert len(chapters) == 1, f"{call.key} writes {len(chapters)} chapters"


def test_there_is_a_call_for_every_month_and_nothing_is_lost(facts):
    parts = build_year(facts)
    calls = plan_year(parts)
    chapter_ids = {c.id for part in parts for c in part.chapters}
    called_ids = {c.id for call in calls for part in call.parts for c in part.chapters}
    assert called_ids == chapter_ids, chapter_ids ^ called_ids
    months = [c for c in called_ids if c.startswith("month_")]
    assert len(months) == 12
    assert len(calls) == 14, "twelve months plus two annual chapters"


def test_exactly_one_call_writes_the_front_matter(facts):
    """Two would race to name the book; none would leave it untitled."""
    calls = plan_year(build_year(facts))
    assert sum(1 for c in calls if c.wants_front_matter) == 1
    assert calls[0].wants_front_matter, "the title should be written by a call that has read the year"


def test_the_front_matter_still_lands_when_the_varshphal_chapter_is_left_out(facts):
    """It hung off the annual part, so turning that off used to leave the book with no title."""
    chart = compute_chart(dt.date(1990, 7, 12), dt.time(9, 30), 18.5204, 73.8567, tz=TZ)
    without = report_facts(chart, 2027, 1, 12, TZ, include_varshphal=False)
    calls = plan_year(build_year(without))
    assert len(calls) == 12
    assert sum(1 for c in calls if c.wants_front_matter) == 1


def test_a_month_brief_names_only_that_month(facts):
    parts = build_year(facts)
    months = next(p for p in parts if p.id == "months")
    for chapter, month in zip(months.chapters, facts["months"]):
        assert month["label"].upper() in chapter.brief
        assert month["starts"] in chapter.brief and month["ends"] in chapter.brief
        other_labels = [m["label"] for m in facts["months"] if m["label"] != month["label"]]
        for label in other_labels:
            assert label not in chapter.brief, f"{month['label']}'s brief mentions {label}"


def test_a_month_brief_asks_for_its_own_areas_and_not_all_of_them(facts):
    """A brief listing all eleven areas every month is how twelve chapters come to read the same."""
    parts = build_year(facts)
    months = next(p for p in parts if p.id == "months")
    sizes = []
    for chapter, month in zip(months.chapters, facts["months"]):
        asked = [area for area in AREA_HOUSES if f"  - {area}:" in chapter.brief]
        assert set(asked) == set(month["areas"]), (month["label"], set(asked) ^ set(month["areas"]))
        sizes.append(len(asked))
    assert max(sizes) < len(AREA_HOUSES), "some month asks for every area there is"
    assert len(set(sizes)) > 1, "every month asks for the same number of areas"


def test_the_month_a_long_sade_sati_ends_is_told_to_say_so_early(facts):
    """June 2027 for this chart. The engine knows the date; the brief has to make the writer use it."""
    months = next(p for p in build_year(facts) if p.id == "months")
    june = next(c for c in months.chapters if c.id == "month_2027_06")
    assert "sade sati ends on 2027-06-03" in june.brief
    assert "most important line" in june.brief
    quiet = next(c for c in months.chapters if c.id == "month_2027_08")
    assert "PLAINLY AND EARLY" not in quiet.brief, "a month with no change should not claim one"


def test_the_health_travel_and_vehicle_briefs_forbid_prediction():
    """The spec's rule, carried into the words the writer actually reads - not left to the safety
    screen to catch after the fact. A rejection there is a retry, and retries are this product's
    largest cost variable."""
    assert "ONLY" in AREA_BRIEFS["health"] and "Never a prediction" in AREA_BRIEFS["health"]
    assert "reassurance" in AREA_BRIEFS["health"], "a denial of illness is also forbidden"
    for area in ("travel", "vehicle"):
        assert "CAUTION ADVICE ONLY" in AREA_BRIEFS[area]
        assert "Never a prediction of an accident" in AREA_BRIEFS[area]


def test_every_brief_is_plain_text_in_the_languages_we_write():
    """A stray character from another script in a brief is a typo the model would try to honour. I
    had left a CJK character at the start of the family brief."""
    for area, brief in AREA_BRIEFS.items():
        stray = [ch for ch in brief if ord(ch) > 0x2200 and not (0x0900 <= ord(ch) <= 0x097F)]
        assert not stray, f"{area} brief contains {stray}"


def test_the_writer_is_told_not_to_repeat_other_months(facts):
    months = next(p for p in build_year(facts) if p.id == "months")
    for chapter in months.chapters:
        assert "DO NOT repeat a sentence" in chapter.brief


def test_a_sliver_of_a_varshphal_year_is_briefed_as_a_paragraph(facts):
    """A chapter covering nineteen days must not be asked for 550 words about them."""
    chart = compute_chart(dt.date(1990, 7, 12), dt.time(9, 30), 18.5204, 73.8567, tz=TZ)
    rolling = report_facts(chart, 2027, 8, 12, TZ)
    annual = next(p for p in build_year(rolling) if p.id == "annual")
    minor = [c for c in annual.chapters if "short paragraph" in c.brief]
    assert len(minor) == 1
    assert minor[0].words == "120-200 words"
