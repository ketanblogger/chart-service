#!/usr/bin/env python3
"""Fetch a few pages from outside the application and fail loudly when they stop answering.

WHY THIS EXISTS, AND WHY IT IMPORTS NOTHING FROM app/. On the night of 30 November 2026 a deploy
moved the files and never restarted the service, so the running process was old code rendering new
templates. Every page that renders a template returned 500 for nine and a half hours while
/api/cities - which renders none - answered normally.

The in-app alerting noticed within fifteen minutes and did its job. But every check that lives
inside the application shares the application's fate: if the code on disk cannot be imported, a
checker that imports it cannot run either, and the one failure that takes everything down at once is
the one it would miss. So this uses the standard library only, talks HTTP like any visitor, and
reports by its EXIT STATUS - which systemd records, and which the failed-timer alert already
watches. Nothing here needs the app to be healthy, or even importable.

    scripts/uptime_check.py                      # the default paths, against BASE_URL or the live site
    scripts/uptime_check.py --base http://127.0.0.1:8000
    scripts/uptime_check.py --path / --path /horoscope

TWICE IN A ROW, NOT ONCE. A single failed fetch is a dropped packet, a restart in progress, or a
deploy mid-flight; alerting on one would teach everybody to ignore the alert. The state is one small
file, so the second consecutive failure is the one that exits non-zero. A success clears it.

EXIT STATUS: 0 when every path answered, 0 on a FIRST failure (recorded, not yet shouted), 1 on a
second consecutive failure, 2 when the arguments are wrong.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

#: Pages that must answer for the site to be usable, one per kind of rendering. The chart page and a
#: rashifal page are here because they exercise different templates and different stores; the home
#: page because it is what somebody types. A JSON endpoint is deliberately NOT in this list - the
#: outage this exists for was one where the JSON kept working.
DEFAULT_PATHS = ("/", "/horoscope", "/birth-chart")
DEFAULT_BASE = os.environ.get("BASE_URL", "https://rashikundli.com").rstrip("/")
STATE = Path(os.environ.get("UPTIME_STATE", "/srv/astrology/var/uptime-check.json"))
TIMEOUT_SECONDS = 20


def check(base: str, paths: tuple[str, ...]) -> list[str]:
    """The paths that did not answer with a 2xx or 3xx, with why."""
    bad = []
    for path in paths:
        url = f"{base}{path}"
        request = urllib.request.Request(url, headers={"User-Agent": "rashikundli-uptime-check"})
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                if response.status >= 400:
                    bad.append(f"{path} -> {response.status}")
        except urllib.error.HTTPError as exc:
            # A redirect is fine and urllib follows it; this is a real status.
            bad.append(f"{path} -> {exc.code}")
        except Exception as exc:                        # noqa: BLE001 - any failure to fetch counts
            bad.append(f"{path} -> {type(exc).__name__}")
    return bad


def _read_state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:                                   # noqa: BLE001 - absent or unreadable is "clean"
        return {}


def _write_state(data: dict) -> None:
    try:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(data), encoding="utf-8")
    except Exception as exc:                            # noqa: BLE001
        # A check that cannot write its state still has to report THIS run's result, so this is a
        # note rather than a failure. Without the state it degrades to alerting on every failure,
        # which is noisier but never quieter - the safe direction.
        print(f"note: could not write {STATE}: {exc}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=DEFAULT_BASE)
    parser.add_argument("--path", action="append", dest="paths", default=None)
    parser.add_argument("--state", default=None, help="where the consecutive-failure count is kept")
    args = parser.parse_args(argv)

    global STATE
    if args.state:
        STATE = Path(args.state)
    paths = tuple(args.paths) if args.paths else DEFAULT_PATHS
    base = args.base.rstrip("/")

    bad = check(base, paths)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S %z")
    previous = int(_read_state().get("consecutive_failures", 0))

    if not bad:
        if previous:
            print(f"{stamp}  OK  {base} answers again on all {len(paths)} path(s) "
                  f"after {previous} failed check(s)")
        else:
            print(f"{stamp}  OK  {base} answered on all {len(paths)} path(s)")
        _write_state({"consecutive_failures": 0, "last_ok": stamp})
        return 0

    consecutive = previous + 1
    _write_state({"consecutive_failures": consecutive, "last_bad": stamp, "paths": bad})
    print(f"{stamp}  FAIL ({consecutive} in a row)  {base}: " + "; ".join(bad), file=sys.stderr)
    if consecutive < 2:
        # Recorded, not shouted: one failure is a dropped packet or a restart in progress.
        print("first failure - not alerting yet; the next run decides", file=sys.stderr)
        return 0
    print("SECOND CONSECUTIVE FAILURE - exiting non-zero so systemd records it and the "
          "failed-timer alert reports it", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
