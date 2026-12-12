#!/usr/bin/env python
"""Watch /admin/work-report for new decisions, and print each one once.

    WORK_REPORT_TOKEN_RK=... python scripts/work_report_watch.py --base https://rashikundli.com

Polls every two minutes by default. An agent runs this beside its own work so a decision typed into
the box reaches it within a couple of minutes rather than at the next report.

WHAT A DECISION MAY DO. It directs ordinary work: what to build next, wording, priorities, ordering,
what to drop. It does NOT authorise a push, a deploy, a payment, a credential change or anything
else outward-facing and hard to undo - those wait for the proprietor directly. This script therefore PRINTS;
it runs nothing, and it is deliberately not wired to anything that could act on its own.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _token_for(team: str) -> str:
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


def _ist(stamp: float) -> str:
    """An epoch second as IST, through a real timezone rather than arithmetic.

    THREE WRONG VERSIONS OF THIS SHIPPED IN ONE EVENING. First time.localtime(), which printed this
    box's clock; then a manual + 5.5 * 3600 on top of a clock whose offset I had assumed; and in a
    report I simply labelled a local reading "IST" without converting at all. A fixed offset is
    always a guess about the machine, and the machine is the one thing a timestamp should not depend
    on - so this converts an AWARE utc instant into a named zone and nothing else.

    The project already had this: app/admin/metrics.py has IST, now_ist() and to_ist(), and every
    daily series is grouped by them. Writing a fourth conversion instead of importing the first was
    the actual mistake.
    """
    import datetime as _dt

    try:
        from app.admin.metrics import to_ist

        moment = to_ist(stamp)
    except Exception:          # noqa: BLE001 - a watcher must not die over a timestamp
        from zoneinfo import ZoneInfo

        moment = _dt.datetime.fromtimestamp(float(stamp), _dt.timezone.utc).astimezone(
            ZoneInfo("Asia/Kolkata"))
    return moment.strftime("%d %b %H:%M")


POLL_SECONDS = 120


def fetch(base: str, token: str, since: float) -> dict:
    request = urllib.request.Request(
        f"{base.rstrip('/')}/admin/work-report/api/decisions?since={since:.3f}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=20) as answer:   # noqa: S310 - our own host
        return json.loads(answer.read().decode("utf-8"))


def main(argv: list[str] | None = None) -> int:
    """Watch until something happens, then EXIT - because the exit is the wake-up.

    THE WATCHER USED TO POLL FOREVER AND THAT WAS THE WHOLE PROBLEM. A long-running background
    process produces no event until it ends, so a session that finished its turn simply slept
    through every decision: the decisions were fetched, printed into a log, and nobody read the log.
    Polling was never the hard part; being woken was.

    So this exits the moment there is something to act on, and exits anyway after the heartbeat so
    that silence also produces an event. Whoever runs it treats every exit as "go and look".

      exit 10  a decision arrived - it is printed above, and the mark is saved first
      exit 0   heartbeat: nothing arrived within --heartbeat minutes, and the page WAS read
      exit 3   the page could not be read even once in that window - the silence means nothing
      exit 2   no token, so nothing could be watched
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=os.getenv("BASE_URL") or "https://rashikundli.com")
    parser.add_argument("--team", default="rk", choices=("rk", "ba"))
    parser.add_argument("--seconds", type=int, default=POLL_SECONDS)
    parser.add_argument("--heartbeat", type=float, default=55.0,
                        help="minutes to wait with no decision before exiting anyway")
    parser.add_argument("--once", action="store_true", help="one poll, then exit")
    parser.add_argument("--lookback", type=float, default=24.0,
                        help="hours to look back on a first run with no saved mark")
    args = parser.parse_args(argv)

    token = _token_for(args.team)
    if not token:
        print(f"no WORK_REPORT_TOKEN_{args.team.upper()} in the environment or .env; "
              f"nothing to watch with.", file=sys.stderr)
        return 2

    mark = ROOT / "var" / "scratch" / f"work-report-since-{args.team}"
    try:
        since = float(mark.read_text().strip())
    except (OSError, ValueError):
        since = time.time() - args.lookback * 3600
        print(f"[{_ist(time.time())} IST] no saved mark; looking back {args.lookback}h",
              file=sys.stderr)

    def remember(value: float) -> None:
        """The mark is saved BEFORE exiting, or a restart re-reports what was just handled."""
        try:
            mark.parent.mkdir(parents=True, exist_ok=True)
            mark.write_text(str(value))
        except OSError:
            pass

    started = time.time()
    # A HEARTBEAT HAS TO KNOW WHETHER IT ACTUALLY LOOKED. This used to print "no decisions in 45
    # minutes" whatever happened, including a window where a poll failed with a DNS error - so
    # "nothing arrived" and "I could not find out" came out as the same sentence, and the second one
    # is the one that needs acting on. A decision has already sat unread for three quarters of an
    # hour in this project because a watcher's silence was taken for an answer.
    polls, failures, last_failure = 0, 0, ""
    while True:
        try:
            answer = fetch(args.base, token, since)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError) as problem:
            # Unreachable is not an event worth waking anybody for - say so and keep waiting until
            # the heartbeat, which turns a long outage into one exit rather than a flood.
            failures += 1
            last_failure = str(problem)
            print(f"[{_ist(time.time())} IST] could not reach the work report: {problem}",
                  file=sys.stderr)
        else:
            polls += 1
            found = list(reversed(answer.get("decisions") or []))
            if found:
                for decision in found:
                    print(f"[{_ist(decision['created_at'])} IST] DECISION ({decision['team']}): "
                          f"{decision['body']}", flush=True)
                remember(float(answer.get("now") or since))
                print(f"[{_ist(time.time())} IST] {len(found)} decision(s); exiting so the caller "
                      f"wakes up", flush=True)
                return 10
            since = float(answer.get("now") or since)
            remember(since)
        if args.once:
            return 0
        if time.time() - started >= args.heartbeat * 60:
            if not polls:
                # Not one successful look in the whole window. Saying "no decisions" here would be a
                # claim about a page nobody read.
                print(f"[{_ist(time.time())} IST] heartbeat: COULD NOT CHECK AT ALL in "
                      f"{args.heartbeat:g} minutes - {failures} failed poll(s), last: {last_failure}",
                      flush=True)
                return 3
            missed = f" ({failures} poll(s) failed, last: {last_failure})" if failures else ""
            print(f"[{_ist(time.time())} IST] heartbeat: no decisions in "
                  f"{args.heartbeat:g} minutes, {polls} successful poll(s){missed}", flush=True)
            return 0
        time.sleep(max(30, args.seconds))


if __name__ == "__main__":
    raise SystemExit(main())
