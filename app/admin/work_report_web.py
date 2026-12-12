"""/admin/work-report - both projects on one screen, and the decisions box.

Two authorities, kept apart on purpose (see app/admin/work_report.py for why):

  * a signed-in PERSON reads the page and writes decisions
  * a TEAM TOKEN posts that team's reports, questions and waiting items, and reads the decisions
    addressed to it

A person reaches the page either through the ordinary admin credentials or through the long-lived
work-report cookie, which only a one-time link can mint. That cookie grants this page and nothing
else - its path is scoped to /admin/work-report - so a stolen cookie is not the admin area.
"""
from __future__ import annotations

import time
from urllib.parse import parse_qs

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from app.admin import auth, work_report
from app.admin import routes as admin_routes
from app.admin.routes import NO_STORE, TEMPLATES_DIR

router = APIRouter(prefix="/admin/work-report")
# NO SECOND JINJA ENVIRONMENT. The first version of this built its own Jinja2Templates and copied the
# filters across, and the page still 500'd on render: the admin base template also wants now_ist,
# admin_nav and insecure, which the shared _page() helper supplies. Duplicating a page shell means
# re-discovering every one of its context variables through a stack trace. _page() is the shell.

PATH = "/admin/work-report"


def _person(request: Request) -> str:
    """Whoever is allowed to READ this page and write decisions.

    The work-report cookie first, because that is the point of it: the proprietor's own browser should
    not be asked for basic auth every time. Falling back to require_admin keeps the page reachable from the admin
    area itself, and keeps the existing rate limiting and lockout on the credential path.
    """
    if work_report.session_is_valid(request):
        return "work-report cookie"
    return auth.require_admin(request)


def _team(request: Request) -> str:
    """Whichever team's token this request carries. 401 for anything else, with no detail."""
    header = request.headers.get("authorization") or ""
    offered = header[7:] if header.lower().startswith("bearer ") else ""
    team = work_report.team_for_token(offered)
    if not team:
        raise HTTPException(status_code=401, detail="a team token is required",
                            headers={**NO_STORE, "WWW-Authenticate": "Bearer"})
    return team


async def _posted(request: Request) -> dict[str, str]:
    """The fields of a plain urlencoded form.

    Neither FastAPI's Form(...) nor Starlette's own form parser is used here: BOTH need
    python-multipart, which this project does not depend on and no other route in it asks for.
    Adding a dependency to a live commercial site for one admin page is the wrong trade when the
    body is three lines of stdlib. A form needing no JavaScript is the right shape for a page opened
    in Chrome to type two lines into.
    """
    raw = (await request.body()).decode("utf-8", "replace")
    return {key: values[-1] for key, values in parse_qs(raw, keep_blank_values=True).items()}


@router.get("/login")
def login(request: Request, t: str = Query("", max_length=200)):
    """Burn a one-time link and mint the 30-day cookie.

    Rate limited on the same counter as the admin credentials, so guessing tokens here is as
    expensive as guessing a password. A failure says nothing about why.
    """
    ip_key = request.client.host if request.client else "unknown"
    if auth.lock_state(ip_key):
        raise HTTPException(status_code=429, detail="too many attempts", headers=NO_STORE)
    if not work_report.redeem_login_token(t):
        auth.note_failure(ip_key)
        raise HTTPException(status_code=403, detail="this link is not valid", headers=NO_STORE)
    response = RedirectResponse(PATH, status_code=303)
    work_report.issue_session(response)
    response.headers.update(NO_STORE)
    return response


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
def page(request: Request):
    actor = _person(request)
    teams = []
    for team in work_report.TEAMS:
        teams.append({
            "key": team,
            "label": {"rk": "RashiKundli (rk)", "ba": "Blogauto (ba)"}.get(team, team),
            "reports": work_report.entries("report", team=team, limit=5, include_resolved=True),
            "questions": work_report.entries("question", team=team, limit=20),
            "configured": team in work_report.configured_teams(),
            "next_check": work_report.next_check(team),
        })
    context = {
        "teams": teams,
        "waiting": work_report.entries("waiting", limit=30),
        "decisions": work_report.decisions(limit=30),
        "decision_teams": work_report.DECISION_TEAMS,
        "path": PATH,
    }
    return admin_routes._page(request, actor, "work-report", "work_report.html", context)


@router.post("/decision")
async def post_decision(request: Request):
    """A plain HTML form post. See _posted for why it is parsed by hand."""
    _person(request)
    posted = await _posted(request)
    try:
        work_report.add_decision(str(posted.get("team") or ""), str(posted.get("body") or ""),
                                 author="owner")
    except ValueError as problem:
        raise HTTPException(status_code=400, detail=str(problem), headers=NO_STORE) from problem
    response = RedirectResponse(PATH, status_code=303)
    response.headers.update(NO_STORE)
    return response


@router.post("/resolve")
async def post_resolve(request: Request):
    _person(request)
    posted = await _posted(request)
    raw = str(posted.get("entry_id") or "")
    if not raw.isdigit():
        raise HTTPException(status_code=400, detail="entry_id must be a number", headers=NO_STORE)
    work_report.resolve_entry(int(raw))
    response = RedirectResponse(PATH, status_code=303)
    response.headers.update(NO_STORE)
    return response


# ---- the teams' own narrow API ------------------------------------------------------------------


@router.post("/api/entry")
def api_entry(request: Request, payload: dict):
    """A team posts a report, a question or a waiting item. It may only ever ADD, and only for itself.

    The team comes from the TOKEN, never from the body: a token that could name its own team could
    post as the other one.
    """
    team = _team(request)
    try:
        entry_id = work_report.add_entry(team, str(payload.get("kind") or ""),
                                         str(payload.get("body") or ""),
                                         str(payload.get("detail") or ""),
                                         str(payload.get("next_check") or ""))
    except ValueError as problem:
        raise HTTPException(status_code=400, detail=str(problem), headers=NO_STORE) from problem
    return JSONResponse({"ok": True, "id": entry_id, "team": team}, headers=NO_STORE)


@router.get("/api/decisions")
def api_decisions(request: Request, since: float = Query(0.0, ge=0.0)):
    """What this team has been told, for the watcher. Its own decisions and the shared ones only."""
    team = _team(request)
    found = work_report.decisions(team=team, since=since)
    return JSONResponse({"team": team, "now": time.time(), "decisions": found}, headers=NO_STORE)
