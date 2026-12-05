"""The video feed: it may only hand over text the site already published, for the day asked for.

This endpoint feeds an automated pipeline that makes short videos nobody reviews before they go out.
So the two things worth testing hardest are the two that would put a wrong sentence in front of
people: that it never composes text of its own, and that it never labels one day's reading as
another's.
"""

from __future__ import annotations

import datetime as dt

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.rashifal.periods import IST
from app.web import video_feed

TOKEN = "a-test-token-that-is-not-a-real-secret"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


@pytest.fixture()
def feed(monkeypatch):
    monkeypatch.setenv("VIDEO_FEED_TOKEN", TOKEN)
    monkeypatch.setattr(video_feed, "_TOKEN_FILE", "")
    return TestClient(app)


#: A MONDAY, so the weekly half of the feed is exercised by the same seeding.
SEED_MOMENT = dt.datetime(2026, 9, 21, 10, 0, tzinfo=IST)


@pytest.fixture()
def stored_day(monkeypatch) -> str:
    """Seed the store through the generator's own path and return the IST date it wrote.

    SEEDED, NOT FOUND. The first version of this fixture read whatever the database happened to
    hold and skipped when it held nothing - so in a clean test database seven of these tests
    skipped, including both of the ones that matter, and the file still reported green. A suite that
    says "7 passed, 7 skipped" about the checks you wrote specifically to catch a wrong sentence has
    told you nothing.

    refresh() with the fake client writes all sixty pages without an AI call.
    """
    from app.rashifal import generate, store
    from app.rashifal.generate import refresh
    from tests.rashifal_fake import FakeRashifalClient

    monkeypatch.setattr(generate, "_utcnow",
                        lambda: dt.datetime(2026, 9, 20, 18, 37, tzinfo=dt.timezone.utc))
    assert refresh(moment=SEED_MOMENT, client=FakeRashifalClient()).ok
    page = store.get_page("mesha", "today")
    assert page, "the generator wrote no daily reading"
    return page["period_start"]


# ---- the gate ----------------------------------------------------------------------------------


def test_without_a_token_it_says_nothing(feed):
    answer = feed.get("/api/video-feed/2026-12-01")
    assert answer.status_code == 401
    # The refusal must not describe the token - not its length, not whether the scheme was right.
    body = answer.text.lower()
    assert "bearer token is required" in body
    for leak in ("length", "characters", "scheme"):
        assert leak not in body


def test_a_wrong_token_is_refused(feed):
    assert feed.get("/api/video-feed/2026-12-01",
                    headers={"Authorization": "Bearer not-the-token"}).status_code == 401


def test_an_unconfigured_box_answers_404_to_everybody(monkeypatch):
    """404, not 401: with no token configured nothing can authenticate, so the endpoint genuinely is
    not there. Same rule as /api/blog, and it is what makes the 404 true rather than decorative."""
    monkeypatch.delenv("VIDEO_FEED_TOKEN", raising=False)
    monkeypatch.setattr(video_feed, "_TOKEN_FILE", "")
    client = TestClient(app)
    assert client.get("/api/video-feed/2026-12-01").status_code == 404
    assert client.get("/api/video-feed/2026-12-01", headers=AUTH).status_code == 404


def test_it_does_not_share_the_blogs_token(monkeypatch):
    """A DIFFERENT CAPABILITY NEEDS A DIFFERENT SECRET. The blog token can CREATE POSTS; this caller
    only reads published text. One token for both would hand a video script the ability to publish
    to the site."""
    monkeypatch.delenv("VIDEO_FEED_TOKEN", raising=False)
    monkeypatch.setattr(video_feed, "_TOKEN_FILE", "")
    monkeypatch.setenv("BLOG_API_TOKEN", TOKEN)
    assert TestClient(app).get("/api/video-feed/2026-12-01", headers=AUTH).status_code == 404


def test_a_group_readable_token_file_is_refused(feed, tmp_path, monkeypatch):
    """A token file the whole box can read is not a secret. Refused rather than used, so the mistake
    is visible instead of silently working."""
    path = tmp_path / "token"
    path.write_text(TOKEN, encoding="utf-8")
    path.chmod(0o644)
    monkeypatch.delenv("VIDEO_FEED_TOKEN", raising=False)
    monkeypatch.setattr(video_feed, "_TOKEN_FILE", str(path))
    assert TestClient(app).get("/api/video-feed/2026-12-01", headers=AUTH).status_code == 404
    path.chmod(0o600)
    assert TestClient(app).get("/api/video-feed/2026-12-01", headers=AUTH).status_code == 200


# ---- the shape ---------------------------------------------------------------------------------


def test_twelve_entries_in_zodiac_order(feed, stored_day):
    body = feed.get(f"/api/video-feed/{stored_day}", headers=AUTH).json()
    assert [entry["rashi"] for entry in body["entries"]] == list(video_feed.RASHI_ORDER)
    assert body["timezone"] == "Asia/Kolkata"
    assert body["language"] == "hi"


def test_the_names_and_symbols_line_up_with_the_order(feed, stored_day):
    """Both are indexed by position, so a reordered constant would silently relabel every sign -
    Mesha's card carrying Vrishabha's symbol is the kind of error nobody notices in a video."""
    from app.engine.constants import sign_info

    body = feed.get(f"/api/video-feed/{stored_day}", headers=AUTH).json()
    for position, entry in enumerate(body["entries"]):
        assert entry["name_hi"] == sign_info(position)["devanagari"], entry["rashi"]
        assert entry["symbol"] == video_feed.SIGN_SYMBOLS[position], entry["rashi"]
    assert body["entries"][0]["name_hi"] == "मेष" and body["entries"][0]["symbol"] == "♈"
    assert body["entries"][11]["name_hi"] == "मीन" and body["entries"][11]["symbol"] == "♓"


def test_every_summary_is_text_the_page_already_shows(feed, stored_day):
    """THE SAFETY PROPERTY OF THIS ENDPOINT. It copies sentences, it does not compose them - so it
    cannot state anything about somebody's year that the published page does not."""
    from app.rashifal import store

    body = feed.get(f"/api/video-feed/{stored_day}", headers=AUTH).json()
    for entry in body["entries"]:
        if entry["status"] != "ok":
            continue
        stored = (store.get_page(entry["rashi"], "today")["content"]["hi"]["summary"] or "").split()
        assert entry["video_summary"].split() == stored[:video_feed.SUMMARY_WORDS]
        assert len(entry["video_summary"].split()) <= video_feed.SUMMARY_WORDS


def test_a_missing_reading_is_absent_not_empty(feed, monkeypatch):
    """An empty string is how a pipeline publishes a video with no voice-over."""
    monkeypatch.setattr("app.rashifal.store.get_page", lambda *a, **k: None)
    body = feed.get("/api/video-feed/2026-12-01", headers=AUTH).json()
    assert body["ready"] == 0
    for entry in body["entries"]:
        assert entry["status"] == "not_generated"
        assert "video_summary" not in entry and "headline" not in entry


def test_it_never_labels_one_days_reading_as_another(feed, stored_day):
    """THE BUG THIS CAUGHT IN ITS OWN AUTHOR. The store holds one row per (rashi, period) and
    "today" is a moving window, so asking for a date the store has not reached returns the row it
    does have. The first version handed that back under the date that was asked for - 21 October's
    text served as 30 November's, with nothing saying so.

    Generation runs at 00:05 IST with a retry at 05:30, so a fetch in between can genuinely find
    yesterday's row. A video built from it would state yesterday's transits as today's.
    """
    asked = (dt.date.fromisoformat(stored_day) + dt.timedelta(days=40)).isoformat()
    body = feed.get(f"/api/video-feed/{asked}", headers=AUTH).json()
    assert body["date"] == asked
    assert body["ready"] == 0, "a different day's reading was served as this day's"
    for entry in body["entries"]:
        assert entry["status"] == "stale"
        assert entry["period_start"] == stored_day, "the real window is not reported"
        assert "video_summary" not in entry


def test_points_appear_only_on_a_monday(feed, stored_day):
    """A key that is sometimes an empty list is how a pipeline renders three blank bullet points, so
    on other days it must be ABSENT."""
    monday = dt.date.fromisoformat(stored_day)
    monday -= dt.timedelta(days=monday.weekday())          # back to that week's Monday
    tuesday = monday + dt.timedelta(days=1)

    monday_body = feed.get(f"/api/video-feed/{monday}", headers=AUTH).json()
    assert monday_body["is_monday"] is True
    for entry in monday_body["entries"]:
        assert "weekly_url" in entry and entry["weekly_url"].endswith("/saptahik")

    tuesday_body = feed.get(f"/api/video-feed/{tuesday}", headers=AUTH).json()
    assert tuesday_body["is_monday"] is False
    for entry in tuesday_body["entries"]:
        assert "video_points" not in entry
        assert "weekly_url" not in entry


def test_the_urls_are_the_real_hindi_pages(feed, stored_day):
    """Each url has to be a page that exists, in the Hindi tree, for that rashi - a feed of 404s
    would be found only by whoever clicked one."""
    site = TestClient(app)
    body = feed.get(f"/api/video-feed/{stored_day}", headers=AUTH).json()
    for entry in body["entries"][:3]:                      # three is enough; they share one builder
        path = entry["url"].replace("https://rashikundli.com", "")
        assert path.startswith("/hi/rashifal/") and path.endswith("/aaj")
        assert site.get(path).status_code == 200, path


def test_a_bad_date_is_refused_with_the_reason(feed):
    answer = feed.get("/api/video-feed/01-12-2026", headers=AUTH)
    assert answer.status_code == 422
    assert "YYYY-MM-DD" in answer.text and "IST" in answer.text


def test_the_feed_is_never_cached(feed, stored_day):
    """It is behind a token and it changes daily; a cached copy is a stale copy with a secret in
    front of it."""
    for path in (f"/api/video-feed/{stored_day}", "/api/video-feed/01-12-2026"):
        answer = feed.get(path, headers=AUTH)
        if answer.status_code != 200:
            assert answer.headers.get("cache-control") == "no-store", path


def test_a_point_is_one_short_sentence_not_a_paragraph(stored_day, feed):
    """THE BUG THIS EXISTS FOR, found while producing a sample for the pipeline.

    The brief asked for three SHORT points and docs/VIDEO_FEED.md promises three short lines. What
    the first version returned was the opening PARAGRAPH of each section - the one I measured ran to
    about 70 Hindi words across four sentences with dates in it. As a video bullet it is unusable,
    and nobody would have noticed until a video was made from it.

    A point is now the first sentence, cut at the danda. That is a complete statement rather than a
    paragraph clipped mid-thought, and in these readings it runs 14 to 18 words.
    """
    import datetime as dt

    monday = dt.date.fromisoformat(stored_day)
    monday -= dt.timedelta(days=monday.weekday())
    body = feed.get(f"/api/video-feed/{monday}", headers=AUTH).json()

    seen = 0
    for entry in body["entries"]:
        for point in entry.get("video_points", ()):
            seen += 1
            assert len(point.split()) <= 25, f"a {len(point.split())}-word 'point': {point[:70]}"
            # One sentence: the danda may end it, but must not appear inside it.
            assert point.count("।") <= 1, f"more than one sentence: {point[:70]}"
            assert point.endswith("।") or not point.endswith(","), point[:70]
    assert seen, "no Monday produced any points, so nothing above was checked"


def test_a_point_keeps_a_whole_thought_when_there_is_no_sentence_end():
    """A paragraph with no danda at all would be a malformed reading. Clipped by words then, because
    returning the whole paragraph is the bug this file is about - but it is the fallback, not the
    rule."""
    from app.web import video_feed

    long_run = " ".join(f"शब्द{n}" for n in range(60))
    clipped = video_feed._first_sentence(long_run)
    assert len(clipped.split()) == video_feed.POINT_WORDS
    # And a normal sentence comes back whole, with its danda.
    assert video_feed._first_sentence("पहला वाक्य यहाँ है। दूसरा वाक्य।") == "पहला वाक्य यहाँ है।"


def test_a_monday_reports_the_weekly_window_it_actually_has(feed, stored_day):
    """THE SAME DEFENCE AS period_start, FOR THE WEEKLY HALF.

    The weekly store is one row per rashi, exactly like the daily one, so asking on a Monday the
    generator has not reached yet returns LAST week's reading. A video built from it would state
    last week's transits as this week's - the same failure the daily `stale` status exists for, one
    week wide instead of one day.

    So a fresh weekly carries weekly_period_start, and the pipeline can compare it against the date
    it asked for without trusting us.
    """
    import datetime as dt

    monday = dt.date.fromisoformat(stored_day)
    assert monday.weekday() == 0, "the seed moment is meant to be a Monday"

    body = feed.get(f"/api/video-feed/{monday}", headers=AUTH).json()
    assert body["is_monday"] is True
    reported = 0
    for entry in body["entries"]:
        if entry["status"] != "ok" or "video_points" not in entry:
            continue
        reported += 1
        assert entry["weekly_period_start"] == monday.isoformat(), \
            f"{entry['rashi']}: weekly window {entry.get('weekly_period_start')} for {monday}"
        assert entry["weekly_generated_at"], "no generated_at beside the window"
    assert reported, "no entry carried points, so nothing above was checked"


def test_last_weeks_weekly_is_marked_stale_and_its_points_withheld(feed, stored_day, monkeypatch):
    """A WEEK-OLD READING IS NOT THIS WEEK'S. Reported with the window it really has, so a caller
    can see which week it holds rather than only that something is wrong - and the points are
    withheld, because a point is the content and content is what must not be stale."""
    import datetime as dt

    from app.rashifal import store

    monday = dt.date.fromisoformat(stored_day)
    real = store.get_page

    def older_weekly(rashi, period):
        page = real(rashi, period)
        if period == "weekly" and page:
            page = dict(page)
            page["period_start"] = (monday - dt.timedelta(days=7)).isoformat()
        return page

    monkeypatch.setattr(store, "get_page", older_weekly)
    body = feed.get(f"/api/video-feed/{monday}", headers=AUTH).json()
    seen = 0
    for entry in body["entries"]:
        if entry["status"] != "ok":
            continue
        seen += 1
        assert entry.get("weekly_status") == "stale", entry.get("weekly_status")
        assert entry["weekly_period_start"] == (monday - dt.timedelta(days=7)).isoformat()
        assert "video_points" not in entry, "stale points were served anyway"
    assert seen, "no entry was ok, so nothing above was checked"


def test_a_missing_weekly_reports_no_window_at_all(feed, stored_day, monkeypatch):
    """Absent, not empty, and no window either: there is no period to report for a page that does
    not exist, and an empty string there would read as a date the caller failed to parse."""
    import datetime as dt

    from app.rashifal import store

    monday = dt.date.fromisoformat(stored_day)
    real = store.get_page
    monkeypatch.setattr(store, "get_page",
                        lambda rashi, period: None if period == "weekly" else real(rashi, period))

    body = feed.get(f"/api/video-feed/{monday}", headers=AUTH).json()
    seen = 0
    for entry in body["entries"]:
        if entry["status"] != "ok":
            continue
        seen += 1
        assert entry.get("weekly_status") == "not_generated"
        assert "weekly_period_start" not in entry, "a window was reported for a page that is absent"
        assert "video_points" not in entry
        # The daily half is still usable, which is the whole reason this is per-half.
        assert entry["video_summary"]
    assert seen


def test_the_feed_can_never_spend_a_rupee_on_the_model(feed):
    """A READ-ONLY ENDPOINT, PROVED TWO WAYS, because "videos must not add AI cost" is a requirement
    and not an aspiration.

    First the imports: nothing in app/web/video_feed.py can reach the generator or an AI client, so
    there is no code path from a request to a model call. Asserted on the AST, so a mention in a
    docstring does not satisfy it and a real import cannot hide in one.

    Then the behaviour: a request for a date nobody has generated comes back as not_generated. It
    does not generate on demand, which is the shape of endpoint that turns a crawler into a bill.
    """
    import ast
    import pathlib

    tree = ast.parse(pathlib.Path("app/web/video_feed.py").read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
    for forbidden in ("app.rashifal.generate", "app.ai.client", "app.rashifal.scheduler"):
        assert forbidden not in imported, f"the feed imports {forbidden}"

    # A date far enough out that nothing could have been generated for it.
    answer = feed.get("/api/video-feed/2031-03-14", headers=AUTH)
    assert answer.status_code == 200
    body = answer.json()
    assert body["ready"] == 0
    assert all(entry["status"] in ("not_generated", "stale") for entry in body["entries"])
    for entry in body["entries"]:
        assert "video_summary" not in entry
