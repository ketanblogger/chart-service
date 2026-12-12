"""/admin/work-report: both teams on one screen, and who is allowed to write what.

The page exists so the proprietor can see both projects without reading a terminal, and so the
teams can leave him a question with a stated default instead of blocking on him.

WHAT THESE TESTS ARE REALLY ABOUT. The page carries two different authorities and they must not
collapse into one: a bearer token in a file on a server posts REPORTS, and a signed-in person writes
DECISIONS. A decision tells an agent what to do next, so whatever can write one holds authority over
the work. Most of what follows is proving a token cannot cross that line, cannot act as the other
team, and cannot read the other team's decisions.
"""
from __future__ import annotations

import base64

import pytest
from fastapi.testclient import TestClient

from app.main import app

PASSWORD = "an-invented-admin-password-for-tests"
RK_TOKEN = "rk-token-invented-for-tests"
BA_TOKEN = "ba-token-invented-for-tests"


@pytest.fixture(autouse=True)
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("APP_DB", str(tmp_path / "work-report.db"))
    monkeypatch.setenv("ADMIN_USER", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    monkeypatch.setenv("SESSION_SECRET", "test-work-report-secret")
    monkeypatch.setenv("BASE_URL", "https://admin.test")
    monkeypatch.setenv("WORK_REPORT_TOKEN_RK", RK_TOKEN)
    monkeypatch.setenv("WORK_REPORT_TOKEN_BA", BA_TOKEN)


@pytest.fixture
def client():
    """Over https: the work-report cookie is Secure, exactly as it must be."""
    return TestClient(app, base_url="https://admin.test")


def admin_header(password: str = PASSWORD, user: str = "admin") -> dict:
    return {"Authorization": "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()}


def team_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# ---- who may read the page ----------------------------------------------------------------------


def test_the_page_is_closed_to_anyone_without_credentials(client):
    answer = client.get("/admin/work-report")
    assert answer.status_code in (401, 403), answer.status_code


def test_the_page_opens_for_the_admin_credentials(client):
    answer = client.get("/admin/work-report", headers=admin_header())
    assert answer.status_code == 200, answer.status_code
    assert "Decisions" in answer.text
    assert "Waiting for you" in answer.text


def test_the_page_is_never_indexable(client):
    answer = client.get("/admin/work-report", headers=admin_header())
    assert "noindex" in answer.headers.get("x-robots-tag", "")
    assert answer.headers.get("cache-control") == "no-store"


# ---- the one-time link --------------------------------------------------------------------------


def test_a_one_time_link_mints_a_long_lived_cookie_and_then_stops_working(client):
    """Opened once in the proprietor's own browser, it keeps him signed in for thirty days.

    The link is single use: the second visit must fail even though the token is spelled correctly,
    because a link that keeps working is a password sitting in a browser history.
    """
    from app.admin import work_report

    token = work_report.mint_login_token()
    first = client.get(f"/admin/work-report/login?t={token}", follow_redirects=False)
    assert first.status_code == 303, first.status_code
    assert work_report.COOKIE_NAME in first.cookies, first.cookies

    cookie = first.cookies[work_report.COOKIE_NAME]
    fresh = TestClient(app, base_url="https://admin.test")
    fresh.cookies.set(work_report.COOKIE_NAME, cookie)
    assert fresh.get("/admin/work-report").status_code == 200, "the cookie should open the page"

    again = TestClient(app, base_url="https://admin.test").get(
        f"/admin/work-report/login?t={token}", follow_redirects=False)
    assert again.status_code == 403, "a one-time link must not work twice"


def test_the_cookie_is_httponly_secure_and_scoped_to_this_page_alone(client):
    from app.admin import work_report

    token = work_report.mint_login_token()
    answer = client.get(f"/admin/work-report/login?t={token}", follow_redirects=False)
    header = answer.headers.get("set-cookie", "")
    assert "HttpOnly" in header, header
    assert "Secure" in header, header
    assert "SameSite=strict" in header.replace("samesite", "SameSite"), header
    # SCOPED. A stolen work-report cookie must not be the whole admin area.
    assert "Path=/admin/work-report" in header, header


def test_a_made_up_login_token_is_refused(client):
    assert client.get("/admin/work-report/login?t=not-a-real-token",
                      follow_redirects=False).status_code == 403


# ---- what a team token may do -------------------------------------------------------------------


def test_a_team_posts_a_report_and_it_appears_on_the_page(client):
    posted = client.post("/admin/work-report/api/entry", headers=team_header(RK_TOKEN),
                         json={"kind": "report", "body": "Per-year keys landed.",
                               "detail": "changed since last report: 13 payloads re-keyed"})
    assert posted.status_code == 200, posted.text
    assert posted.json()["team"] == "rk"

    page = client.get("/admin/work-report", headers=admin_header())
    assert "Per-year keys landed." in page.text
    assert "13 payloads re-keyed" in page.text


def test_a_question_shows_the_default_that_applies_if_he_says_nothing(client):
    client.post("/admin/work-report/api/entry", headers=team_header(RK_TOKEN),
                json={"kind": "question", "body": "Load past the eclipse-date disagreement?",
                      "detail": "default: no - investigate the engine first"})
    page = client.get("/admin/work-report", headers=admin_header())
    assert "Load past the eclipse-date disagreement?" in page.text
    assert "investigate the engine first" in page.text, "a question without its default is a blocker"


def test_a_token_cannot_post_as_the_other_team(client):
    """The team comes from the TOKEN, never from the body.

    A token that could name its own team could post as the other project, and then one compromised
    server speaks for both.
    """
    posted = client.post("/admin/work-report/api/entry", headers=team_header(RK_TOKEN),
                         json={"kind": "report", "body": "posted with rk's token", "team": "ba"})
    assert posted.status_code == 200
    assert posted.json()["team"] == "rk", "the body must not be able to choose the team"


def test_no_token_and_a_wrong_token_are_both_refused(client):
    body = {"kind": "report", "body": "should never be stored"}
    assert client.post("/admin/work-report/api/entry", json=body).status_code == 401
    assert client.post("/admin/work-report/api/entry", headers=team_header("wrong"),
                       json=body).status_code == 401
    page = client.get("/admin/work-report", headers=admin_header())
    assert "should never be stored" not in page.text


def test_an_unconfigured_team_cannot_be_authenticated_as(client, monkeypatch):
    """With WORK_REPORT_TOKEN_BA unset, an empty bearer token must not match it.

    Comparing an offered secret against an unset one is how "no credentials" becomes "valid
    credentials for whichever team has not been set up yet".
    """
    monkeypatch.delenv("WORK_REPORT_TOKEN_BA", raising=False)
    for offered in ("", " ", "None"):
        answer = client.post("/admin/work-report/api/entry", headers=team_header(offered),
                             json={"kind": "report", "body": "nope"})
        assert answer.status_code == 401, (offered, answer.status_code)


def test_a_team_token_cannot_write_a_decision(client):
    """THE LINE THIS PAGE IS BUILT AROUND.

    A decision directs the work. A bearer token lives in a file on a server; if it could write one,
    anything that could read that file could direct both projects.
    """
    answer = client.post("/admin/work-report/decision", headers=team_header(RK_TOKEN),
                         data={"team": "both", "body": "deploy everything now"})
    assert answer.status_code in (401, 403), answer.status_code
    page = client.get("/admin/work-report", headers=admin_header())
    assert "deploy everything now" not in page.text


# ---- what a person may do -----------------------------------------------------------------------


def test_a_person_writes_a_decision_and_the_right_team_can_read_it(client):
    written = client.post("/admin/work-report/decision", headers=admin_header(),
                          data={"team": "rk", "body": "Do the per-year keys first."},
                          follow_redirects=False)
    assert written.status_code == 303, written.status_code

    mine = client.get("/admin/work-report/api/decisions", headers=team_header(RK_TOKEN))
    assert mine.status_code == 200, mine.text
    assert any("per-year keys" in d["body"] for d in mine.json()["decisions"])

    # and the OTHER team must not see it
    theirs = client.get("/admin/work-report/api/decisions", headers=team_header(BA_TOKEN))
    assert not any("per-year keys" in d["body"] for d in theirs.json()["decisions"])


def test_a_decision_for_both_reaches_both_teams(client):
    client.post("/admin/work-report/decision", headers=admin_header(),
                data={"team": "both", "body": "No deploys until I am back."})
    for token in (RK_TOKEN, BA_TOKEN):
        answer = client.get("/admin/work-report/api/decisions", headers=team_header(token))
        assert any("No deploys" in d["body"] for d in answer.json()["decisions"]), token


def test_the_watcher_can_ask_for_only_what_is_new(client):
    """`since` is what makes a two-minute poll cheap and idempotent."""
    client.post("/admin/work-report/decision", headers=admin_header(),
                data={"team": "rk", "body": "first decision"})
    first = client.get("/admin/work-report/api/decisions", headers=team_header(RK_TOKEN)).json()
    assert len(first["decisions"]) == 1

    nothing_new = client.get(f"/admin/work-report/api/decisions?since={first['now']}",
                             headers=team_header(RK_TOKEN)).json()
    assert nothing_new["decisions"] == [], nothing_new

    client.post("/admin/work-report/decision", headers=admin_header(),
                data={"team": "rk", "body": "second decision"})
    after = client.get(f"/admin/work-report/api/decisions?since={first['now']}",
                       headers=team_header(RK_TOKEN)).json()
    assert [d["body"] for d in after["decisions"]] == ["second decision"], after


def test_waiting_items_can_be_closed_from_the_page(client):
    client.post("/admin/work-report/api/entry", headers=team_header(RK_TOKEN),
                json={"kind": "waiting", "body": "Astrodienst licence after the first paid sale"})
    page = client.get("/admin/work-report", headers=admin_header())
    assert "Astrodienst licence" in page.text

    from app.admin import work_report
    items = work_report.entries("waiting")
    client.post("/admin/work-report/resolve", headers=admin_header(),
                data={"entry_id": items[0]["id"]}, follow_redirects=False)
    assert work_report.entries("waiting") == []


def test_the_page_never_shows_a_team_token(client):
    """A token belongs in each project's .env and nowhere else - never in a report or on a screen."""
    client.post("/admin/work-report/api/entry", headers=team_header(RK_TOKEN),
                json={"kind": "report", "body": "a report"})
    page = client.get("/admin/work-report", headers=admin_header())
    assert RK_TOKEN not in page.text
    assert BA_TOKEN not in page.text


def test_a_team_states_when_it_will_next_report_and_the_page_shows_it(client):
    """"Next check: HH:MM IST" - the thing somebody opens this page to find out.

    It comes from the TEAM, in its own report, because only the team knows when it will next look.
    A page that computed it would be guessing, and a page that omits it leaves the reader counting
    backwards from timestamps to decide whether anything is still running.
    """
    client.post("/admin/work-report/api/entry", headers=team_header(RK_TOKEN),
                json={"kind": "report", "body": "Per-year keys landed.", "next_check": "17:40"})
    page = client.get("/admin/work-report", headers=admin_header())
    assert "Next check: 17:40 IST" in page.text


def test_a_team_that_states_no_next_check_says_so_rather_than_showing_nothing(client):
    """An absent next check is information too, and it should read as absent rather than as blank."""
    client.post("/admin/work-report/api/entry", headers=team_header(BA_TOKEN),
                json={"kind": "report", "body": "Reindexed the archive."})
    page = client.get("/admin/work-report", headers=admin_header())
    assert "No next check stated" in page.text


def test_the_latest_report_that_states_a_next_check_is_the_one_shown(client):
    """A newer report without one must not blank out the time the previous report gave."""
    for body, when in (("first", "10:00"), ("second", "14:30")):
        client.post("/admin/work-report/api/entry", headers=team_header(RK_TOKEN),
                    json={"kind": "report", "body": body, "next_check": when})
    client.post("/admin/work-report/api/entry", headers=team_header(RK_TOKEN),
                json={"kind": "report", "body": "third, no time given"})
    page = client.get("/admin/work-report", headers=admin_header())
    assert "Next check: 14:30 IST" in page.text
    assert "10:00" not in page.text


def test_ist_conversion_never_depends_on_this_machines_clock():
    """THREE WRONG VERSIONS OF ONE TIMESTAMP SHIPPED IN AN EVENING.

    time.localtime() printed the box's own clock; a manual + 5.5 * 3600 assumed an offset; and one
    report simply labelled a local reading "IST" without converting at all. The decision that caught
    it diagnosed the opposite cause - that the clock was already IST and I had added to it - and the
    prescribed fix was right either way: convert an AWARE utc instant into a named zone.

    So this asserts the property rather than a number: whatever this machine's offset is, the
    conversion agrees with Asia/Kolkata, and it must still agree if the box is UTC, IST, or anything
    else. The three offsets below stand in for those cases.
    """
    import datetime as dt
    import importlib.util
    import pathlib
    import sys
    from zoneinfo import ZoneInfo

    root = pathlib.Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(
        "_watch_for_test", root / "scripts" / "work_report_watch.py")
    watch = importlib.util.module_from_spec(spec)
    sys.modules["_watch_for_test"] = watch
    spec.loader.exec_module(watch)

    kolkata = ZoneInfo("Asia/Kolkata")
    for stamp in (1795921250.0,                 # the evening this went wrong
                  1767225600.0,                 # a new year boundary, where an offset error shows
                  dt.datetime.now(dt.timezone.utc).timestamp()):
        expected = dt.datetime.fromtimestamp(stamp, dt.timezone.utc).astimezone(kolkata)
        assert watch._ist(stamp) == expected.strftime("%d %b %H:%M"), stamp

    # AND IT MUST NOT BE A FIXED OFFSET APPLIED TO LOCAL TIME - checked over the parsed CODE, not
    # the text. The first version of this assertion searched the file for "time.localtime(" and
    # failed on the docstring that explains why not to use it, and searched for "since =
    # time.time()" which matched the correct lookback expression. Both were my own prose and my own
    # fix reported as defects, which is the same mistake four times over in one day: a keyword is
    # not a claim.
    import ast

    tree = ast.parse((root / "scripts" / "work_report_watch.py").read_text(encoding="utf-8"))
    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
    localtime = [c for c in calls
                 if isinstance(c.func, ast.Attribute) and c.func.attr == "localtime"]
    assert not localtime, "a timestamp must not be read through the local clock"
    offsets = [node for node in ast.walk(tree)
               if isinstance(node, ast.Constant) and node.value in (19800, 5.5, 19800.0)]
    assert not offsets, "a fixed offset is a guess about the machine; use the named zone"


def test_the_watcher_resumes_rather_than_starting_from_now():
    """A watcher that starts at time.time() cannot see what is already waiting.

    The first decision ever written to the page was missed exactly that way: posted seconds before
    the watcher launched, so it fell before `since` and the watcher printed a reassuring nothing. It
    would also have dropped every decision arriving during a restart.
    """
    import pathlib

    import ast

    root = pathlib.Path(__file__).resolve().parents[1]
    source = (root / "scripts" / "work_report_watch.py").read_text(encoding="utf-8")
    tree = ast.parse(source)

    # EVERY assignment to `since` whose value is a BARE call to time.time() - that is the defect.
    # `time.time() - lookback * 3600` is the fix and must not be flagged, which a substring search
    # cannot distinguish and the parsed tree can.
    bare = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        if "since" not in names:
            continue
        value = node.value
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) \
                and value.func.attr == "time":
            bare.append(node.lineno)
    assert not bare, f"a first run must look back, not forward (bare since=time.time() at {bare})"
    assert "work-report-since-" in source, "the resume mark must be persisted"
    assert "--lookback" in source
