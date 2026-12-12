#!/usr/bin/env python3
"""Runs every browser check and reports by EXIT CODE, not by reading their output.

WHY THIS EXISTS. There are eight of these scripts and they announce success five different ways:
"ALL CHECKS PASSED", "all checks passed", "all rashifal browser checks passed", "all Varsh Darpan
browser checks passed", and analytics' bare "0 failure(s)". I swept all eight with one grep for the
first spelling, got silence from five of them, and read the silence as five crashes - then reported
to the proprietor that only three were verified. Every one of the eight had in fact passed.

A grep for a success sentence cannot tell "it passed, differently worded" from "it died before it
got there". The exit code can: each script already ends in sys.exit(0) on pass and a non-zero on
failure, which is the one signal they all agree on. So this runner never parses their prose. It
also prints each script's own last lines, so a human reading the log sees what the script said
rather than this file's summary of it.

Usage:  python scripts/browser_check_all.py [outdir] [--only name,name]

It sets nothing up: run it with the same environment the individual checks need, i.e.
  TMPDIR="$HOME/claude-tmp/sys" \
  LD_LIBRARY_PATH=~/.local/share/astro-chromium/root/usr/lib/x86_64-linux-gnu \
  XDG_DATA_HOME=~/.local/share/astro-chromium/root/usr/share
"""

from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
TAIL_LINES = 3


def scripts() -> list[pathlib.Path]:
    """Every check there is, found rather than listed, so a new one is never silently left out."""
    return sorted(p for p in HERE.glob("browser_check_*.py") if p.name != pathlib.Path(__file__).name)


def _verdict(lines: list[str]) -> str:
    """The check's own closing word, not whatever the logger said last.

    uvicorn and the app log to stderr, so the final line is routinely "INFO app.main: launch offer
    seeded for 3 products" - true, and nothing to do with whether the check passed. This walks back
    to the last line that is the script talking rather than a log record.
    """
    for line in reversed(lines):
        bare = line.strip()
        if not bare or bare.split(":", 1)[0] in {"INFO", "WARNING", "ERROR", "DEBUG", "CRITICAL"}:
            continue
        if bare.startswith(("INFO ", "WARNING ", "ERROR ", "DEBUG ")):
            continue
        return bare
    return lines[-1].strip() if lines else "(no output)"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("outdir", nargs="?", default="var/browser_check")
    parser.add_argument("--only", default="", help="comma-separated names, e.g. payments,i18n")
    parser.add_argument("--timeout", type=int, default=3600, help="seconds per check")
    args = parser.parse_args(argv)

    chosen = [s.strip() for s in args.only.split(",") if s.strip()]
    todo = [p for p in scripts()
            if not chosen or p.stem.removeprefix("browser_check_") in chosen]
    if not todo:
        print(f"no checks matched --only {args.only!r}; available: "
              f"{', '.join(p.stem.removeprefix('browser_check_') for p in scripts())}", file=sys.stderr)
        return 2

    results: list[tuple[str, int, float, str]] = []
    for path in todo:
        name = path.stem.removeprefix("browser_check_")
        print(f"=== {name} ===", flush=True)
        started = time.monotonic()
        try:
            done = subprocess.run([sys.executable, str(path), args.outdir],
                                  capture_output=True, text=True, timeout=args.timeout)
            code, out = done.returncode, (done.stdout or "") + (done.stderr or "")
        except subprocess.TimeoutExpired:
            code, out = 124, f"TIMED OUT after {args.timeout}s"
        took = time.monotonic() - started
        lines = [line for line in out.splitlines() if line.strip()]
        for line in lines[-TAIL_LINES:]:
            print(f"    {line}", flush=True)
        # A failing check's own FAIL lines are the useful part, so show those too.
        if code != 0:
            for line in lines:
                if line.lstrip().startswith("FAIL"):
                    print(f"  >> {line.strip()}", flush=True)
        print(f"    -> exit {code} in {took:.0f}s", flush=True)
        results.append((name, code, took, _verdict(lines)))

    print()
    width = max(len(name) for name, *_ in results)
    for name, code, took, last in results:
        mark = "ok  " if code == 0 else "FAIL"
        print(f"  {mark} {name:<{width}}  exit {code:<3} {took:5.0f}s  {last[:70]}")

    bad = [name for name, code, *_ in results if code != 0]
    print()
    if bad:
        print(f"{len(bad)} of {len(results)} FAILED: {', '.join(bad)}")
        return 1
    print(f"all {len(results)} browser checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
