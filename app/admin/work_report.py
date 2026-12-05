"""What the two teams report, what the proprietor is waiting on, and what he has decided.

The page this backs is at /admin/work-report. It exists so the proprietor can see both projects' state
on one screen from his own browser without reading a terminal, and so the teams can leave him questions
with a recommended default rather than blocking on him.

TWO AUTHORITIES, DELIBERATELY NOT THE SAME ONE.

  * A TEAM TOKEN posts reports, questions and waiting items. It is a bearer secret in each project's
    own .env, it may only ever ADD rows for its own team, and it can read decisions addressed to that
    team. It cannot write a decision, cannot read the other team's token, and cannot change anything
    already stored.
  * A PERSON, signed in, writes decisions. That is the admin cookie, or the long-lived work-report
    cookie issued by a one-time link.

The separation is the point. A decision tells an agent what to do next, so whatever can write one
holds authority over the work; a token that sits in a file on a server must not be able to do that.
The proprietor asked that decisions carry the same weight as his messages in the terminal. They
do for ordinary work:
what to build next, wording, priorities, ordering, what to drop. They do not authorise a push, a
deploy, a payment, a credential change or anything else outward-facing and hard to undo, because the
box is reachable by anything that can write this page, and the waiting list on it already treats
those as his to say. Nothing here enforces that - it is a rule about how the decisions are
acted on, and it is written down so it cannot quietly drift.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time

from app import db
from app.admin import auth

TEAMS = ("rk", "ba")
#: A decision may be addressed to one team or to both.
DECISION_TEAMS = (*TEAMS, "both")
KINDS = ("report", "question", "waiting")

#: The work-report cookie, separate from admin_session: it is deliberately long-lived (30 days) and
#: grants ONLY this page, so losing it is not losing the admin area.
COOKIE_NAME = "work_report"
COOKIE_MAX_AGE = 30 * 24 * 3600

#: A one-time link is single use and short-lived. It is the only thing that mints the cookie.
LOGIN_LINK_TTL = 30 * 60

db.register_schema("work_report_entries", """
CREATE TABLE IF NOT EXISTS work_report_entries (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  team       TEXT NOT NULL,
  kind       TEXT NOT NULL,
  body       TEXT NOT NULL,
  detail     TEXT NOT NULL DEFAULT '',
  resolved   INTEGER NOT NULL DEFAULT 0,
  next_check TEXT NOT NULL DEFAULT '',
  created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS work_entries_by_team ON work_report_entries (team, kind, created_at DESC);
""")

#: next_check landed after the table did, so an existing database needs the column added rather than
#: the CREATE TABLE rewritten - register_schema is CREATE TABLE IF NOT EXISTS and would skip it.
db.register_columns("work_report_entries", {"next_check": "TEXT NOT NULL DEFAULT ''"})

db.register_schema("work_report_decisions", """
CREATE TABLE IF NOT EXISTS work_report_decisions (
  id         INTEGER PRIMARY KEY AUTOINCREMENT,
  team       TEXT NOT NULL,
  body       TEXT NOT NULL,
  author     TEXT NOT NULL DEFAULT '',
  created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS work_decisions_by_time ON work_report_decisions (created_at DESC);
""")

#: A one-time login link, burned on use. Stored as a HASH: a leaked database must not hand somebody a
#: working link, the same reason a password is never stored as itself.
db.register_schema("work_report_links", """
CREATE TABLE IF NOT EXISTS work_report_links (
  token_hash TEXT PRIMARY KEY,
  created_at REAL NOT NULL,
  used_at    REAL
);
""")


# ---- teams and their tokens ---------------------------------------------------------------------


def _env_token(team: str) -> str:
    return (os.getenv(f"WORK_REPORT_TOKEN_{team.upper()}") or "").strip()


def team_for_token(offered: str) -> str | None:
    """Which team this bearer token belongs to, or None.

    Compared with compare_digest against every configured team, and an unconfigured team is skipped
    rather than matching an empty string - otherwise a request with no token would authenticate as
    whichever team had not been set up yet.
    """
    offered = (offered or "").strip()
    if not offered:
        return None
    for team in TEAMS:
        expected = _env_token(team)
        if expected and hmac.compare_digest(offered, expected):
            return team
    return None


def configured_teams() -> tuple[str, ...]:
    return tuple(team for team in TEAMS if _env_token(team))


# ---- the one-time login link --------------------------------------------------------------------


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def mint_login_token() -> str:
    """A fresh single-use token. The caller prints it ONCE; nothing stores the token itself."""
    token = secrets.token_urlsafe(32)
    with db.transaction() as conn:
        conn.execute("INSERT INTO work_report_links (token_hash, created_at) VALUES (?, ?)",
                     (_hash(token), time.time()))
    return token


def redeem_login_token(token: str, now: float | None = None) -> bool:
    """Burn the token if it is unused and unexpired. False for anything else, with no detail.

    Single use is enforced in the UPDATE itself - `used_at IS NULL` in the WHERE clause - so two
    requests arriving together cannot both win it.
    """
    moment = now or time.time()
    if not (token or "").strip():
        return False
    with db.transaction() as conn:
        row = conn.execute(
            "UPDATE work_report_links SET used_at = ? "
            "WHERE token_hash = ? AND used_at IS NULL AND created_at > ? RETURNING token_hash",
            (moment, _hash(token), moment - LOGIN_LINK_TTL)).fetchone()
    return row is not None


# ---- the page's own session ---------------------------------------------------------------------


def _sign(issued_at: int) -> str:
    return hmac.new(auth._secret(), f"work-report:{issued_at}".encode(),
                    hashlib.sha256).hexdigest()[:32]


def issue_session(response, now: float | None = None) -> None:
    issued = int(now or time.time())
    response.set_cookie(
        COOKIE_NAME, f"{issued}:{_sign(issued)}",
        max_age=COOKIE_MAX_AGE, httponly=True, samesite="strict",
        secure=not auth.insecure_transport(), path="/admin/work-report")


def session_is_valid(request, now: float | None = None) -> bool:
    raw = request.cookies.get(COOKIE_NAME) or ""
    issued, _, signature = raw.partition(":")
    if not issued.isdigit() or not signature:
        return False
    if (now or time.time()) - int(issued) > COOKIE_MAX_AGE:
        return False
    return hmac.compare_digest(signature, _sign(int(issued)))


# ---- what the teams write -----------------------------------------------------------------------


def add_entry(team: str, kind: str, body: str, detail: str = "", next_check: str = "") -> int:
    if team not in TEAMS:
        raise ValueError(f"unknown team {team!r}")
    if kind not in KINDS:
        raise ValueError(f"unknown kind {kind!r}")
    body = (body or "").strip()
    if not body:
        raise ValueError("an entry needs a body")
    with db.transaction() as conn:
        row = conn.execute(
            "INSERT INTO work_report_entries (team, kind, body, detail, next_check, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?) RETURNING id",
            (team, kind, body, (detail or "").strip(), (next_check or "").strip(),
             time.time())).fetchone()
    return int(row[0])


def entries(kind: str, team: str | None = None, limit: int = 5, include_resolved: bool = False):
    sql = ["SELECT id, team, kind, body, detail, next_check, resolved, created_at "
           "FROM work_report_entries",
           "WHERE kind = ?"]
    args: list = [kind]
    if team:
        sql.append("AND team = ?")
        args.append(team)
    if not include_resolved:
        sql.append("AND resolved = 0")
    sql.append("ORDER BY created_at DESC LIMIT ?")
    args.append(max(1, min(int(limit), 50)))
    with db.transaction(write=False) as conn:
        rows = conn.execute(" ".join(sql), args).fetchall()
    return [dict(row) for row in rows]


def next_check(team: str) -> str:
    """When this team says it will next report. "" if its last reports did not say.

    Shown in the team's heading so the page answers the question somebody opens it to ask - is
    anything coming, or has this gone quiet - without them having to read the timestamps and guess.
    """
    with db.transaction(write=False) as conn:
        row = conn.execute(
            "SELECT next_check FROM work_report_entries "
            "WHERE team = ? AND kind = 'report' AND next_check <> '' "
            "ORDER BY created_at DESC LIMIT 1", (team,)).fetchone()
    return (row["next_check"] if row else "") or ""


def resolve_entry(entry_id: int) -> None:
    with db.transaction() as conn:
        conn.execute("UPDATE work_report_entries SET resolved = 1 WHERE id = ?", (int(entry_id),))


# ---- what the proprietor decides -------------------------------------------------------------------------


def add_decision(team: str, body: str, author: str = "") -> int:
    if team not in DECISION_TEAMS:
        raise ValueError(f"unknown team {team!r}")
    body = (body or "").strip()
    if not body:
        raise ValueError("a decision needs a body")
    with db.transaction() as conn:
        row = conn.execute(
            "INSERT INTO work_report_decisions (team, body, author, created_at) "
            "VALUES (?, ?, ?, ?) RETURNING id", (team, body, author, time.time())).fetchone()
    return int(row[0])


def decisions(team: str | None = None, since: float = 0.0, limit: int = 50):
    """Decisions for a team, newest first. `since` lets a watcher ask only for what is new.

    A team asking gets its own decisions AND the ones addressed to both - never the other team's.
    """
    sql = ["SELECT id, team, body, author, created_at FROM work_report_decisions WHERE created_at > ?"]
    args: list = [float(since or 0.0)]
    if team:
        sql.append("AND team IN (?, 'both')")
        args.append(team)
    sql.append("ORDER BY created_at DESC LIMIT ?")
    args.append(max(1, min(int(limit), 200)))
    with db.transaction(write=False) as conn:
        rows = conn.execute(" ".join(sql), args).fetchall()
    return [dict(row) for row in rows]
