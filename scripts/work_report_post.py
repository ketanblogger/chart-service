#!/usr/bin/env python
"""Post a report, a question or a waiting item to /admin/work-report.

    .venv/bin/python scripts/work_report_post.py --kind report --next-check 06:30 <<'TXT'
    What happened since the last report.
    TXT

The body comes from stdin, so it never appears in a command line. The token is read from this
project's own .env and is never printed, never logged, and never passed as an argument - `ps` shows
nothing but the script name and the flags.

Both teams can use this: --team picks which token to read, and the server decides the team from the
token rather than from anything sent.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

def _now_ist() -> "dt.datetime":
    """Now, in IST, through a named zone - never the local clock and never a fixed offset.

    This box runs on UTC, which is how a report came to say "03:02 IST" at 08:32 IST. The project's
    own helper is app/admin/metrics.now_ist(); this falls back to zoneinfo so the script still works
    from a checkout with no app importable.
    """
    try:
        from app.admin.metrics import now_ist

        return now_ist()
    except Exception:  # noqa: BLE001
        from zoneinfo import ZoneInfo

        return dt.datetime.now(dt.timezone.utc).astimezone(ZoneInfo("Asia/Kolkata"))


ROOT = pathlib.Path(__file__).resolve().parents[1]


def token_for(team: str) -> str:
    """The team's bearer token, from the environment or this project's .env. Never echoed."""
    name = f"WORK_REPORT_TOKEN_{team.upper()}"
    found = (os.getenv(name) or "").strip()
    if found:
        return found
    try:
        for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
            key, sep, value = line.partition("=")
            if sep and key.strip() == name:
                return value.strip().strip("\"'")
    except OSError:
        pass
    return ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=os.getenv("BASE_URL") or "https://rashikundli.com")
    parser.add_argument("--team", default="rk", choices=("rk", "ba"))
    parser.add_argument("--kind", default="report", choices=("report", "question", "waiting"))
    parser.add_argument("--detail", default="", help="for a question: what happens if nobody answers")
    parser.add_argument("--next-check", default="", help="HH:MM IST, on a report")
    parser.add_argument("--next-in", type=float, default=None, metavar="MINUTES",
                        help="compute the next check as now + MINUTES, in IST (preferred)")
    parser.add_argument("--no-stamp", action="store_true",
                        help="do not prepend the IST time to the body")
    args = parser.parse_args(argv)

    body = sys.stdin.read().strip()
    if not body:
        print("nothing on stdin; a report needs a body.", file=sys.stderr)
        return 2
    secret = token_for(args.team)
    if not secret:
        print(f"no WORK_REPORT_TOKEN_{args.team.upper()} in the environment or .env", file=sys.stderr)
        return 2

    # THE CLOCK IS COMPUTED, NOT TYPED. Six times in two days a time in one of these reports was
    # wrong - a local reading labelled IST, a manual offset, and three simply typed from memory
    # ("09:40 IST" posted at 08:40). Everything on this page is IST by standing instruction, so the
    # script stamps the body and derives --next-in rather than trusting whatever got typed.
    now_ist = _now_ist()
    next_check = args.next_check
    if args.next_in is not None:
        next_check = (now_ist + dt.timedelta(minutes=args.next_in)).strftime("%H:%M")
    if not args.no_stamp:
        body = f"{now_ist.strftime('%H:%M')} IST, {now_ist.strftime('%d %B')}.\n\n{body}"

    payload = {"kind": args.kind, "body": body, "detail": args.detail,
               "next_check": next_check}
    request = urllib.request.Request(
        f"{args.base.rstrip('/')}/admin/work-report/api/entry",
        data=json.dumps(payload).encode("utf-8"), method="POST",
        headers={"Authorization": f"Bearer {secret}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as answer:
            got = json.loads(answer.read().decode("utf-8"))
    except urllib.error.HTTPError as problem:
        # The body may carry the reason; the token never appears in it.
        print(f"refused: {problem.code} {problem.reason} {problem.read()[:200]!r}", file=sys.stderr)
        return 1
    except Exception as problem:  # noqa: BLE001
        print(f"could not reach {args.base}: {type(problem).__name__}", file=sys.stderr)
        return 1
    print(f"posted {args.kind} #{got.get('id')} as team {got.get('team')}, {len(body.split())} words")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
