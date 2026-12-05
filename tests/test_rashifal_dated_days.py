"""A dated day: one reading, generated early, stored under its own date.

WHY THIS EXISTS. Instagram reels have to be scheduled by hand, so tomorrow's reading must exist this
afternoon. The store holds ONE row per (rashi, period) and the daily key is the rolling slug "today",
so generating with tomorrow's moment used to overwrite today's row - the site would have served
tomorrow's reading today, which is worse than having no advance copy at all.

A dated day is a second row, keyed by the date, that the site never reads and no URL points at. The
rolling row is filled FROM it at midnight by copying, so the number of model calls a day does not
change: the same thirty-six, made earlier.

THE THREE BUGS THIS FILE EXISTS TO HOLD DOWN were all found by generating one end to end rather than
by unit-testing the key, and every one of them would have failed in production at 10:00:

  * base_period() did not know a dated day, so prompts.py raised KeyError on the slug. Dated months
    and years never reach the generator - they are written by hand - so a dated day is the first
    generated period that is not its own kind.
  * build_user_prompt read the raw slug rather than asking base_period what KIND of page it was.
  * the outcome sort was built from PERIOD_SLUGS, so it raised KeyError AFTER every model call had
    been made and paid for. A cosmetic sort must not be able to throw away completed work.
"""

from __future__ import annotations

import datetime as dt

import pytest

from app.rashifal import generate, store
from app.rashifal.periods import (IST, ALL_PERIODS, base_period, dated_day, is_dated_day,
                                  is_page_period, window_for)
from tests.rashifal_fake import FakeRashifalClient

TOMORROW = (dt.datetime.now(IST).date() + dt.timedelta(days=1)).isoformat()


# ---- the key ------------------------------------------------------------------------------------


@pytest.mark.parametrize("period,expected", [
    ("2026-12-02", dt.date(2026, 12, 2)),
    ("2030-01-01", dt.date(2030, 1, 1)),
    ("2027-01", None),          # a dated month has two parts
    ("2027", None),             # a dated year has one
    ("today", None),
    ("2027-02-30", None),       # matches the shape, is not a date
    ("2026-13-01", None),
    ("", None),
])
def test_what_counts_as_a_dated_day(period, expected):
    assert dated_day(period) == expected
    assert is_dated_day(period) is (expected is not None)


def test_a_dated_day_is_matched_and_never_enumerated():
    """THE DESIGN DECISION. Dated months and years are tuples - ALL_DATED_MONTHS is the twelve of
    2027 - but any enumerated window of dated DAYS would have to be relative to today, and then a
    row written yesterday would stop being a legal key tomorrow: unreadable, and unpurgeable. So
    membership is a property of the string, not of when you ask.
    """
    assert "2026-12-02" not in ALL_PERIODS, "a dated day must not be enumerated"
    assert is_page_period("2026-12-02"), "but it must still be a period the store accepts"
    # Every enumerated period stays one.
    assert all(is_page_period(period) for period in ALL_PERIODS)


def test_the_window_ignores_when_you_ask():
    """The row for 2 December is the 2nd of December whether it is generated on the 1st, read on the
    2nd or purged on the 9th. The rolling "today" window is the one that moves."""
    first = window_for("2026-12-02")
    assert (first.start.date(), first.end.date()) == (dt.date(2026, 12, 2), dt.date(2026, 12, 3))
    years_later = window_for("2026-12-02", dt.datetime(2030, 6, 1, tzinfo=dt.timezone.utc))
    assert years_later.start == first.start and years_later.end == first.end


def test_a_dated_day_is_a_daily_page():
    """base_period answers "what KIND of page is this" - how long, how many sections, what shape -
    and every one of those callers is fixed by this one mapping. prompts.py raised KeyError on the
    slug until it was added."""
    assert base_period("2026-12-02") == "today"
    assert base_period("2027-01") == "monthly"
    assert base_period("2027") == "yearly"
    assert base_period("today") == "today"


# ---- the store and the generator ----------------------------------------------------------------


@pytest.mark.parametrize("period,allowed", [
    ("2026-12-02", True), ("today", True), ("2027-01", True),
    ("2027-02-30", False), ("nonsense", False),
])
def test_the_store_validates_a_dated_day_on_the_write_path(period, allowed):
    from app.rashifal.store import _check_key

    if allowed:
        _check_key("mesha", period)
    else:
        with pytest.raises(ValueError):
            _check_key("mesha", period)


def test_refresh_accepts_a_dated_day_and_refuses_a_handwritten_period():
    """A dated day is this generator's own output. A dated month or year is written by hand and
    refresh() must never touch one - which is what the old PERIOD_SLUGS check was protecting."""
    for period in ("2027-01", "2027", "nonsense"):
        with pytest.raises(ValueError):
            generate.refresh(periods=[period], rashis=["mesha"], use_lease=False)


def test_generating_a_dated_day_leaves_the_live_page_alone():
    """THE WHOLE POINT. Generating tomorrow must not touch the row the site is serving today."""
    before = store.get_page("mesha", "today")
    summary = generate.refresh(periods=[TOMORROW], rashis=["mesha"], client=FakeRashifalClient(),
                               use_lease=False, force=True)
    assert summary.ok, [outcome.note for outcome in summary.outcomes]

    stored = store.get_page("mesha", TOMORROW)
    assert stored, "no row was written for the dated day"
    assert stored["period"] == TOMORROW
    assert stored["period_start"] == TOMORROW
    assert set(stored["languages"]) == {"en", "hi", "mr"}
    assert (stored["content"]["hi"]["summary"] or "").strip(), "no Hindi text in the dated row"

    after = store.get_page("mesha", "today")
    if before is None:
        assert after is None, "generating a dated day created a rolling row"
    else:
        assert after["period_start"] == before["period_start"]
        assert after["generated_at"] == before["generated_at"], "the live row was rewritten"


def test_a_finished_refresh_is_never_lost_to_the_summary_sort():
    """It raised KeyError on an unexpected (rashi, period) AFTER every call had been paid for. The
    sort is for display; it must not be able to discard work that cost money."""
    summary = generate.refresh(periods=[TOMORROW], rashis=["mesha"], client=FakeRashifalClient(),
                               use_lease=False, force=True)
    assert summary.outcomes, "no outcomes survived"
    assert all(outcome.period == TOMORROW for outcome in summary.outcomes)


# ---- the midnight promotion ---------------------------------------------------------------------


def _seed_dated(day: dt.date, rashis: list[str]) -> None:
    generate.refresh(periods=[day.isoformat()], rashis=rashis, client=FakeRashifalClient(),
                     use_lease=False, force=True)


def test_the_promotion_copies_the_text_rather_than_writing_new_text():
    """THE REQUIREMENT THIS WHOLE SLICE EXISTS FOR: the reel made yesterday and the page read today
    must say the same thing. Copying is the only way to guarantee that - a second generation would
    produce different words about the same day, and charge us to disagree with ourselves."""
    day = dt.date(2026, 12, 2)
    _seed_dated(day, ["mesha"])
    out = generate.promote_dated_day(day, rashis=["mesha"], client=None, use_lease=False)

    assert out["copied"] == ["mesha"] and not out["regenerated"] and not out["failed"]
    dated = store.get_page("mesha", day.isoformat())
    rolling = store.get_page("mesha", "today")
    assert rolling["content"] == dated["content"], "the page is not what the video was made from"
    assert rolling["generated_at"] == dated["generated_at"]
    assert rolling["meta"]["filled_from"] == generate.FILLED_COPIED
    assert rolling["meta"]["filled_from_period"] == day.isoformat()
    # The rolling row carries the ROLLING window, not the dated key as its period.
    assert rolling["period"] == "today" and rolling["period_start"] == day.isoformat()


def test_the_promotion_needs_no_client_when_everything_copies():
    """A copy must not touch the model. Passing client=None proves it: if the promotion tried to
    generate, it would fail rather than quietly spend money."""
    day = dt.date(2026, 12, 3)
    _seed_dated(day, ["mesha", "vrishabha"])
    out = generate.promote_dated_day(day, rashis=["mesha", "vrishabha"], client=None,
                                     use_lease=False)
    assert sorted(out["copied"]) == ["mesha", "vrishabha"]


def test_first_published_at_survives_the_copy():
    """It exists to survive refreshes, and a copied page is not newly published - the sitemap must
    not claim it is. No special handling: save_page keeps the existing row's value."""
    day = dt.date(2026, 12, 4)
    _seed_dated(day, ["mesha"])
    before = store.get_page("mesha", "today")
    generate.promote_dated_day(day, rashis=["mesha"], client=None, use_lease=False)
    after = store.get_page("mesha", "today")
    if before:
        assert after["first_published_at"] == before["first_published_at"]


def test_a_missing_dated_row_is_regenerated_and_recorded():
    """The right fallback - a stale or blank page is worse than one that disagrees with a video -
    but it must never be silent."""
    day = dt.date(2026, 12, 9)
    out = generate.promote_dated_day(day, rashis=["kanya"], client=FakeRashifalClient(),
                                     use_lease=False)
    assert out["regenerated"] == ["kanya"] and not out["copied"]
    assert store.get_page("kanya", "today")["meta"]["filled_from"] == generate.FILLED_REGENERATED


def test_a_dated_row_short_of_a_language_is_not_usable():
    """Two of three languages is not the page. Copying it would publish a page missing a tree, so
    it counts as missing and is regenerated."""
    import json

    from app import db

    day = dt.date(2026, 12, 10)
    _seed_dated(day, ["tula"])
    with db.transaction(write=True) as conn:
        stored = conn.execute("SELECT content_json FROM rashifal_pages WHERE rashi='tula' "
                              "AND period=?", (day.isoformat(),)).fetchone()["content_json"]
        conn.execute("UPDATE rashifal_pages SET languages='en', content_json=? WHERE rashi='tula' "
                     "AND period=?", (json.dumps({"en": json.loads(stored)["en"]}), day.isoformat()))

    out = generate.promote_dated_day(day, rashis=["tula"], client=FakeRashifalClient(),
                                     use_lease=False)
    assert out["regenerated"] == ["tula"], out


def test_one_rashi_failing_does_not_stop_the_others():
    day = dt.date(2026, 12, 5)
    _seed_dated(day, ["mesha"])          # only mesha has a dated row
    out = generate.promote_dated_day(day, rashis=["mesha", "kanya"],
                                     client=FakeRashifalClient(), use_lease=False)
    assert out["copied"] == ["mesha"] and out["regenerated"] == ["kanya"]


# ---- the alert ----------------------------------------------------------------------------------


def test_the_alert_fires_only_when_the_page_and_a_video_could_disagree(monkeypatch):
    """PROVED BOTH WAYS. It must say nothing when every page was copied - and nothing at all on a
    server that has never run the promotion, where `filled_from` is simply absent."""
    from app.admin import alerts

    today = dt.datetime.now(IST).date()
    _seed_dated(today, ["mesha"])
    generate.promote_dated_day(today, rashis=["mesha"], client=None, use_lease=False)
    assert alerts.page_disagrees_with_a_published_video() == [], "fired on a clean copy"

    # Now the case it exists for.
    store.note_meta("mesha", "today", filled_from=generate.FILLED_REGENERATED)
    found = alerts.page_disagrees_with_a_published_video()
    assert len(found) == 1, found
    assert "mesha" in found[0].detail
    assert today.isoformat() in found[0].detail

    # And a row with no filled_from at all - the state of every server before this ships.
    store.note_meta("mesha", "today", filled_from=None)
    assert alerts.page_disagrees_with_a_published_video() == []


# ---- the schedule, the feed and the purge -------------------------------------------------------


def test_a_copied_page_is_not_generated_again_later_the_same_day():
    """THE ASSERTION THE WHOLE COST CLAIM RESTS ON. If the 05:30 retry decided a copied page was
    stale, the day would cost thirty-six calls twice and the design would be worse than doing
    nothing. is_current() compares the window and the languages, not the brief hash - and the brief
    hash DOES differ, because the brief carries the period slug and a dated day's slug is its date.
    So this is proved with a client that raises on any call rather than reasoned about.
    """
    class RefusingClient:
        def generate_json(self, *args, **kwargs):
            raise AssertionError("the model was called after a copy")

        def generate_json_batch(self, *args, **kwargs):
            raise AssertionError("a batch was started after a copy")

    day = dt.datetime.now(IST).date()
    _seed_dated(day, ["mesha"])
    generate.promote_dated_day(day, rashis=["mesha"], client=None, use_lease=False)

    summary = generate.refresh(periods=["today"], rashis=["mesha"], client=RefusingClient(),
                               use_lease=False)
    assert summary.count("generated") == 0
    assert summary.count("skipped") == 1


def test_the_purge_takes_only_old_dated_days():
    """Dated days are working copies; pages are not. A week is kept so "what did last Tuesday's
    video say" is still answerable, and nothing that IS a page may be touched - which is why the
    rolling and dated-month rows are seeded here rather than assumed to exist: an empty database
    would have made this pass without testing anything.
    """
    from app import db

    for day in ("2026-11-01", "2026-11-24", "2026-12-02"):
        _seed_dated(dt.date.fromisoformat(day), ["simha"])
    # A real page, so "nothing else is touched" has something to be true about.
    generate.refresh(periods=["today"], rashis=["simha"], client=FakeRashifalClient(),
                     use_lease=False, force=True)

    gone = store.purge_dated_days("2026-11-24")
    assert gone == 1, f"expected to remove exactly 2026-11-01, removed {gone}"
    with db.transaction(write=False) as conn:
        left = {row[0] for row in conn.execute(
            "SELECT period FROM rashifal_pages WHERE rashi='simha'").fetchall()}
    assert "2026-11-01" not in left, "the old dated day survived"
    assert "2026-11-24" in left, "the boundary date was taken; the comparison must be strict"
    assert "2026-12-02" in left, "a future dated day was purged"
    assert "today" in left, "the purge took a real page"


def test_the_feed_serves_a_date_from_its_dated_row():
    """So the bytes a reel was made from on D-1 are the bytes the feed gives on D as well - the
    dated row outlives its day by a week, and the feed prefers it over the rolling one."""
    import os

    from fastapi.testclient import TestClient

    from app.main import app
    from app.web import video_feed

    token = "a-test-token-that-is-not-a-real-secret"
    os.environ["VIDEO_FEED_TOKEN"] = token
    video_feed._TOKEN_FILE = ""
    try:
        day = dt.datetime.now(IST).date() + dt.timedelta(days=1)
        _seed_dated(day, ["mesha"])
        body = TestClient(app).get(f"/api/video-feed/{day}",
                                   headers={"Authorization": f"Bearer {token}"}).json()
        entry = next(e for e in body["entries"] if e["rashi"] == "mesha")
        assert entry["status"] == "ok", entry
        assert entry["period_start"] == day.isoformat()
        dated = store.get_page("mesha", day.isoformat())
        assert entry["video_summary"].split() == (dated["content"]["hi"]["summary"]).split()[:35]
    finally:
        os.environ.pop("VIDEO_FEED_TOKEN", None)


def test_the_scheduler_copies_at_midnight_and_generates_the_day_before():
    """Asserted on the source because starting a real scheduler in a test would schedule real jobs.
    The 00:05 slot must call the promotion, not a plain refresh - that difference is the whole
    feature."""
    import inspect

    from app.rashifal import scheduler

    source = inspect.getsource(scheduler.start_if_enabled)
    assert "run_midnight" in source and "id=\"rashifal-midnight\"" in source
    assert "run_day_ahead" in source
    assert "hour=10" in source and "hour=13" in source
    midnight = inspect.getsource(scheduler.run_midnight)
    assert "promote_dated_day" in midnight
    assert "purge_dated_days" in midnight
    # "today" must be left out of the refresh that follows, or the copy is pointless.
    assert 'period != "today"' in midnight


# ---- the weekly equivalent ----------------------------------------------------------------------


@pytest.mark.parametrize("period,expected", [
    ("week-2026-12-07", dt.date(2026, 12, 7)),     # a Monday
    ("week-2026-12-08", None),                     # a Tuesday is not a week this store holds
    ("2026-12-07", None),                          # the bare date is a dated DAY
    ("week-2026-13-01", None),
    ("week-rubbish", None),
])
def test_what_counts_as_a_dated_week(period, expected):
    from app.rashifal.periods import dated_week

    assert dated_week(period) == expected


def test_a_dated_week_cannot_collide_with_a_dated_day():
    """THE REASON THE KEY IS PREFIXED. "2026-12-07" is already the dated DAY for that Monday. If the
    week used the same key, the daily and weekly readings would overwrite each other in a table
    keyed on (rashi, period) - whichever generated last would win, and the daily text would be
    served as the week's."""
    from app.rashifal.periods import base_period, dated_day, dated_week

    assert dated_day("2026-12-07") == dt.date(2026, 12, 7)
    assert dated_week("2026-12-07") is None
    assert dated_day("week-2026-12-07") is None
    assert base_period("2026-12-07") == "today"
    assert base_period("week-2026-12-07") == "weekly"


def test_a_dated_weeks_window_is_monday_to_monday():
    from app.rashifal.periods import window_for

    window = window_for("week-2026-12-07")
    assert window.start.date() == dt.date(2026, 12, 7)
    assert window.end.date() == dt.date(2026, 12, 14)
    # Like the dated day, it ignores when you ask.
    later = window_for("week-2026-12-07", dt.datetime(2030, 1, 1, tzinfo=dt.timezone.utc))
    assert later.start == window.start


def test_the_week_is_copied_onto_the_rolling_row_without_a_model_call():
    monday = dt.date(2026, 12, 7)
    key = f"week-{monday.isoformat()}"
    generate.refresh(periods=[key], rashis=["mesha"], client=FakeRashifalClient(),
                     use_lease=False, force=True)
    out = generate.promote_dated_week(monday, rashis=["mesha"], client=None, use_lease=False)

    assert out["copied"] == ["mesha"], out
    dated = store.get_page("mesha", key)
    rolling = store.get_page("mesha", "weekly")
    assert rolling["content"] == dated["content"]
    assert rolling["period_start"] == monday.isoformat()
    assert rolling["period_end"] == dated["period_end"]
    assert rolling["meta"]["filled_from"] == generate.FILLED_COPIED
    assert rolling["meta"]["filled_from_period"] == key


def test_both_promotions_share_one_implementation():
    """The fallback, the recording and the alert must not exist twice and drift apart. Asserted on
    the source rather than hoped at: two copies of a fallback is how one of them stops recording."""
    import inspect

    day = inspect.getsource(generate.promote_dated_day)
    week = inspect.getsource(generate.promote_dated_week)
    assert "_promote(" in day and "_promote(" in week
    for source in (day, week):
        assert "FILLED_REGENERATED" not in source, "the fallback was copied instead of shared"


def test_nothing_feed_only_is_announced_to_a_search_engine():
    """ONE PREDICATE, NOT A LIST OF SHAPES. I excluded the dated day from IndexNow, then added the
    dated week and it was submitted on its first run - the same KeyError, from the same best-effort
    try, because the first fix named a shape instead of asking the question."""
    import inspect

    from app.rashifal.periods import is_feed_only

    assert is_feed_only("2026-12-02") and is_feed_only("week-2026-12-07")
    assert not is_feed_only("today") and not is_feed_only("weekly")
    assert not is_feed_only("2027") and not is_feed_only("2027-01")
    source = inspect.getsource(generate._tell_the_search_engines)
    assert "is_feed_only" in source
    assert "is_dated_day" not in source, "a shape is named again where the question belongs"


def test_the_purge_takes_old_weeks_as_well_but_keeps_this_one():
    """A week's row is still the answer to "what did Monday's video say" on the Friday of that week,
    so it only goes once the whole week is behind us."""
    from app import db

    for monday in ("2026-11-02", "2026-11-30"):
        generate.refresh(periods=[f"week-{monday}"], rashis=["kumbha"],
                         client=FakeRashifalClient(), use_lease=False, force=True)
    store.purge_dated_days("2026-11-30")
    with db.transaction(write=False) as conn:
        left = {row[0] for row in conn.execute(
            "SELECT period FROM rashifal_pages WHERE rashi='kumbha'").fetchall()}
    assert "week-2026-11-02" not in left, "an old week survived"
    assert "week-2026-11-30" in left, "the boundary week was taken; the comparison must be strict"


def test_the_schedule_generates_the_week_on_sunday_and_copies_it_on_monday():
    import inspect

    from app.rashifal import scheduler

    ahead = inspect.getsource(scheduler.run_day_ahead)
    assert "weekday() == 6" in ahead, "the week is not generated on a Sunday"
    assert 'f"week-{tomorrow}"' in ahead, "the Sunday run does not ask for next Monday's week"
    midnight = inspect.getsource(scheduler.run_midnight)
    assert "weekday() == 0" in midnight and "promote_dated_week" in midnight
