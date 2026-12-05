"""Rashifal refresh - the single entry point for cron / systemd timers, and the Phase 7 "run the scheduler
once manually" command.

    .venv/bin/python scripts/rashifal_refresh.py --period all --force     # regenerate all 60 pages now
    .venv/bin/python scripts/rashifal_refresh.py                          # what the timer runs: only pages whose
                                                                          # stored reading is not for the current window
    .venv/bin/python scripts/rashifal_refresh.py --period today --rashi dhanu --force --verbose   # one page, called
                                                                          # directly (runs under 4 pages never batch)
    .venv/bin/python scripts/rashifal_refresh.py --period today --force --sync   # 12 pages without the Batches API
    .venv/bin/python scripts/rashifal_refresh.py --estimate               # no AI call: prompt sizes, calls/day, cost table
    .venv/bin/python scripts/rashifal_refresh.py --rollback --rashi dhanu --period today   # put the previous reading back

Needs ANTHROPIC_API_KEY in .env (or the environment) for anything but --estimate / --rollback. Settings:
RASHIFAL_MODEL, RASHIFAL_EFFORT, RASHIFAL_LANGUAGES, RASHIFAL_BATCH ... (app/rashifal/config.py).
Every generated page is a real, billed API call; skipped pages cost nothing. Runs of 4+ pages go through the
Message Batches API (RASHIFAL_BATCH=1, the default): half price, but the command then waits for the batch
(usually minutes, at worst RASHIFAL_BATCH_TIMEOUT_MINUTES). Each run writes var/rashifal/runs/<run id>.json
(token usage, cost, per-language rejections, wall-clock) - nothing secret is ever written or printed.

Exit codes: 0 = every requested page is up to date; 1 = at least one page failed (its old content was kept);
2 = the AI is not configured, nothing was generated; 3 = another refresh holds the lease.
"""

import argparse
import datetime as dt
import dataclasses
import json
import logging
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ai.client import AIError, AINotConfigured  # noqa: E402
from app.ai.config import PRICES_PER_MTOK, get_settings  # noqa: E402
from app.rashifal.prompts import TARGET_WORDS as _PROMPT_TARGETS  # noqa: E402
from app.rashifal import store  # noqa: E402
from app.rashifal.brief import build_brief  # noqa: E402
from app.rashifal.config import get_rashifal_settings  # noqa: E402
from app.rashifal.generate import FILLED_COPIED, RefreshBusy, refresh  # noqa: E402
from app.rashifal.periods import (  # noqa: E402
    PERIOD_SLUGS, RASHI_SLUGS, dated_day, dated_week, now_ist, refreshed_periods,
)
from app.rashifal.prompts import SYSTEM_PROMPT, build_user_prompt  # noqa: E402

CALLS_PER_DAY = {"today": 12.0, "weekly": 12 / 7, "monthly": 12 / 30.44, "6-months": 12 / 30.44, "yearly": 12 / 30.44}
# MEASURED, NOT GUESSED, and monthly was the one that had gone stale: it said 400 while a monthly
# page grew to sixteen sections and about 1,250 words. The cost table was therefore reporting the
# OLD monthly price - understating that period's output by 2.9x - which is exactly the shape of a
# silent cost jump. The numbers below are what the live pages and the hand-written January batch
# actually run to, per language before the token multiplier.
# THE TOP OF WHAT THE PROMPT ASKS, per period, which is what a page actually comes back at.
# Derived from prompts.TARGET_WORDS rather than typed, because three of these five had drifted: the
# table said 490 for 6-months against a 580 floor and 560 for yearly against 700, so it was
# reporting prices for pages nobody writes - in the one tool whose job is to show what this costs.
_TARGET_WORDS = {period: upper for period, (_, upper) in _PROMPT_TARGETS.items()}  # incl. the hub summary
_TOKENS_PER_WORD = {"en": 1.4, "mr": 3.5, "hi": 3.5}  # rough; Devanagari is token-hungry
_THINKING_TOKENS = 400  # effort=low; Haiku 4.5 does not think
_DEVANAGARI = re.compile(r"[ऀ-ॿ]")


def _estimate_tokens(text: str) -> int:
    devanagari = len(_DEVANAGARI.findall(text))
    return round(devanagari / 1.5 + (len(text) - devanagari) / 3.3)  # compact JSON is denser than prose


def estimate() -> None:
    now = now_ist()
    system = _estimate_tokens(SYSTEM_PROMPT)
    print(f"ESTIMATE ONLY (no API call; token counts are heuristics - the live run prints real usage).\n"
          f"System prompt ~{system} tokens (cached after the first call of a run).\n")
    inputs = {}
    for period in PERIOD_SLUGS:
        sizes = [_estimate_tokens(build_user_prompt(build_brief(rashi, period, now), ("en", "hi", "mr"))) for rashi in RASHI_SLUGS]
        inputs[period] = sum(sizes) / len(sizes)
        print(f"  {period:9s} user prompt ~{inputs[period]:6.0f} tokens   {CALLS_PER_DAY[period]:5.2f} calls/day")
    calls = sum(CALLS_PER_DAY.values())
    print(f"\nAverage AI calls per day: {calls:.1f}  (12/day + 12/week + 36/month; the budget allows 12-20)\n")
    usd_inr = get_settings().usd_inr
    print(f"{'model':18s} {'languages':10s} {'USD/day':>8s} {'INR/day':>8s} {'INR/month':>10s} {'batch INR/month':>16s}")
    for model in ("claude-opus-5-5", "claude-sonnet-5", "claude-haiku-5-5"):
        price_in, price_out = PRICES_PER_MTOK[model]
        for languages in (("en",), ("en", "hi", "mr")):
            day = 0.0
            for period in PERIOD_SLUGS:
                out = (0 if model.startswith("claude-haiku") else _THINKING_TOKENS) + 150 + sum(_TARGET_WORDS[period] * _TOKENS_PER_WORD[code] for code in languages)
                per_call = (inputs[period] * price_in + system * price_in * 0.1 + out * price_out) / 1_000_000
                day += per_call * CALLS_PER_DAY[period]
            print(f"{model:18s} {','.join(languages):10s} {day:8.2f} {day * usd_inr:8.0f} {day * usd_inr * 30.44:10.0f} "
                  f"{day * usd_inr * 30.44 / 2:16.0f}")
    print("\nA regeneration (checker rejected the first draft) doubles that page's cost; the live run reports attempts.")


def tell_the_admin_now(key: str, subject: str, title: str, detail: str, severity: str = "warning") -> bool:
    """One admin e-mail, AT THE MOMENT the run fails, not when a timer next looks.

    There was already an alert for this - alerts.rashifal_failures - but it is evaluated by
    alerts.timer over a 26-hour window, so the news that tomorrow's readings did not get made could
    arrive many hours after the morning in which something could still have been done about it. On
    4 December that delay cost a day of videos.

    SAME key AND subject AS THE TIMER'S ALERT ON PURPOSE. Dedupe is on (key, subject), so this
    immediate message suppresses the timer's later copy instead of doubling it.

    Best-effort by design: wrapped, and never allowed to turn a finished generation into a failed
    unit. A delivery that fails is not recorded as sent, so the timer still carries it later - which
    is the behaviour fire_due was written for.
    """
    try:
        from app.admin.alerts import Alert, fire_due

        sent = fire_due(alerts=[Alert(key, subject, title, detail, severity)])
        if sent:
            print(f"  admin alerted by e-mail: {title}")
            return True
        print(f"  admin NOT alerted ({title}) - already sent recently, or the mailer is off")
    except Exception as exc:  # noqa: BLE001 - see the docstring
        print(f"  admin alert FAILED to send ({exc.__class__.__name__}: {exc})")
    return False


def midnight() -> int:
    """What the 00:05 timer runs. One line of real work - scheduler.run_midnight() - and then a report.

    THE BUG THIS CLOSES. The copy-not-regenerate design was written on 1 December and has never run
    in production. It lived in app/rashifal/scheduler.py, which only starts when RASHIFAL_SCHEDULER=1,
    and production sets that to 0 on purpose because the systemd timer is meant to do the work. The
    timer, meanwhile, ran `--period all`, and refresh() regenerates today's page. So every midnight
    the site paid for twelve pages of new text about a day whose videos had already been cut from the
    dated row the afternoon before - thirty-six model calls the design had declared free, and a page
    that could disagree with a published reel about the same day for the same reader.

    IT CALLS run_midnight RATHER THAN REIMPLEMENTING IT. That function already copies, falls back to
    generating only what is missing or short of a language, promotes the week on a Monday, refreshes
    the longer periods, and purges dated rows older than a week. A second copy of that sequence here
    would be a second thing to keep in step, and the first one is already tested. What this adds is
    what a cron job needs and an in-process job does not: INFO on stdout for the journal, a report of
    which rashis were copied against which were regenerated, and an e-mail when it mattered.

    REGENERATION IS REPORTED, NOT HIDDEN. A fallback that nobody hears about is how the original
    design was lost: the fallback becomes the behaviour and looks like success. So a run that had to
    regenerate any rashi sends the admin an e-mail naming them - it means the day-ahead run did not
    deliver, the page may now disagree with a video, and the morning timers need looking at.
    """
    import logging as _logging

    from app.rashifal.scheduler import run_midnight

    _logging.getLogger("app.rashifal").setLevel(_logging.INFO)
    handler = _logging.StreamHandler(sys.stdout)
    handler.setFormatter(_logging.Formatter("  %(message)s"))
    _logging.getLogger("app.rashifal").addHandler(handler)

    today = now_ist().date()
    print(f"MIDNIGHT, {today.isoformat()}: copying today's page from the day-ahead row.")
    run_midnight()

    copied, regenerated, missing = [], [], []
    for rashi in RASHI_SLUGS:
        row = store.get_page(rashi, "today")
        if not row or not (row.get("content") or {}):
            missing.append(rashi)
            continue
        filled = (row.get("meta") or {}).get("filled_from")
        (copied if filled == FILLED_COPIED else regenerated).append(rashi)

    print(f"\n  copied from the day-ahead row : {len(copied)}")
    print(f"  regenerated here             : {len(regenerated)}"
          + (f"  <- {', '.join(regenerated)}" if regenerated else ""))
    print(f"  no reading at all            : {len(missing)}"
          + (f"  <- {', '.join(missing)}" if missing else ""))

    if regenerated or missing:
        tell_the_admin_now(
            "rashifal_midnight_regenerated", today.isoformat(),
            f"Rashifal {today.isoformat()}: {len(regenerated)} page(s) regenerated at midnight, "
            f"{len(missing)} missing",
            f"Today's page should have been COPIED from the day-ahead row made yesterday, free. "
            f"Instead {len(regenerated)} rashi(s) had to be generated here"
            + (f" ({', '.join(regenerated)})" if regenerated else "")
            + (f", and {len(missing)} have no reading at all ({', '.join(missing)})" if missing else "")
            + ".\nThat means yesterday's day-ahead run did not deliver those pages, so each one cost a "
              "model call it should not have, and the page may now disagree with a video cut from the "
              "dated row. Check the 06:30 / 09:30 / 11:00 day-ahead timers.",
            severity="critical" if missing else "warning")
    return 0


def day_ahead_shortfall(periods: list[str]) -> list[str]:
    """The rashis whose reading for a dated day is NOT stored and complete. Empty means 12/12.

    THE OUTCOME, NOT THE MECHANISM. Counting failed pages in the summary answers "did anything go
    wrong"; the pipeline's question is "are twelve readings ready for tomorrow", and those differ -
    a run can report zero failures because every page was skipped, with nothing stored at all. This
    reads the store the way /api/video-feed reads it.
    """
    from app.rashifal.periods import RASHI_SLUGS, dated_day

    days = [period for period in periods if dated_day(period) is not None]
    if not days:
        return []
    missing = []
    for day in days:
        for rashi in RASHI_SLUGS:
            row = store.get_page(rashi, day)
            content = (row or {}).get("content") or {}
            if not row or (row.get("period_start") or "") != day or not any(content.values()):
                missing.append(f"{rashi}/{day}")
    return missing


def day_ahead_periods(today: dt.date) -> list[str]:
    """The periods a day-ahead run asks for: tomorrow, plus next Monday's week on a Sunday.

    THE SAME TWO run_day_ahead ASKS FOR, computed here so a systemd unit does not do date arithmetic
    in a shell - and exported so a test can check the Sunday case without waiting for a Sunday or
    spending a model call. On a Sunday tomorrow IS that Monday, so one run produces the day and the
    week a Monday reel needs, for the calls Monday's midnight used to spend.
    """
    tomorrow = today + dt.timedelta(days=1)
    periods = [tomorrow.isoformat()]
    if today.weekday() == 6:
        periods.append(f"week-{tomorrow.isoformat()}")
    return periods


def _period_arg(value: str) -> str:
    """Accept a rolling slug, "all", a dated day (2026-12-05) or a dated week (week-2026-12-07).

    A dated MONTH or YEAR is deliberately not accepted: those are written by hand and refresh() must
    never overwrite one. That distinction already exists in app/rashifal/generate.py; this mirrors it
    at the command line rather than inventing a second rule.
    """
    if value in PERIOD_SLUGS or value == "all":
        return value
    if dated_day(value) is not None or dated_week(value) is not None:
        return value
    raise argparse.ArgumentTypeError(
        f"{value!r} is not a period: use one of {', '.join(PERIOD_SLUGS)}, 'all', a date like "
        "2026-12-05, or a week like week-2026-12-07 (a Monday)")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    # NOT `choices=`, AND THAT IS THE WHOLE POINT OF THIS ARGUMENT. It was
    # choices=PERIOD_SLUGS + ["all"], which accepts today/weekly/monthly/6-months/yearly and REFUSES a
    # date - so the dated day this generator writes for the video feed could be produced by nothing but
    # the in-process scheduler, which production keeps switched off (RASHIFAL_SCHEDULER=0). Tomorrow's
    # reading was therefore unreachable on the live server by any command, which is why the 4 December
    # feed was empty. A validator rather than a list, so a date is accepted and anything else still
    # fails with a message naming what is allowed.
    parser.add_argument("--period", default="all", type=_period_arg, metavar="PERIOD",
                        help="one of " + ", ".join(PERIOD_SLUGS) + ", a date (2026-12-05) for that day's "
                             "reading, week-<monday> for that week, or all")
    parser.add_argument("--midnight", action="store_true",
                        help="00:05 IST: COPY today's page from its day-ahead row (regenerating only what is "
                             "missing or failed), promote the week on a Monday, then refresh the longer "
                             "periods. This is what the 00:05 timer must run - see midnight() for why.")
    parser.add_argument("--day-ahead", action="store_true",
                        help="TOMORROW's reading, which is what the video pipeline needs by noon; on a "
                             "Sunday it adds next Monday's week in the same run. Implies --period.")
    parser.add_argument("--rashi", action="append", choices=RASHI_SLUGS, help="repeatable; default: all 12")
    parser.add_argument("--languages", help="only write these languages, e.g. mr (default: all configured). "
                                           "The versions not named are left untouched, not blanked.")
    parser.add_argument("--force", action="store_true", help="regenerate even if the stored reading covers the current window")
    parser.add_argument("--batch", action="store_true", help="force the Message Batches API on (default: RASHIFAL_BATCH, on)")
    parser.add_argument("--sync", action="store_true", help="never batch: direct API calls, full price, immediate")
    parser.add_argument("--workers", type=int, default=3, help="parallel API calls when not batching (default 3)")
    parser.add_argument("--estimate", action="store_true", help="print prompt sizes, calls/day and a cost table; no AI call")
    parser.add_argument("--rollback", action="store_true", help="restore the previous reading (needs --rashi and --period)")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    if args.estimate:
        estimate()
        return 0
    if args.midnight:
        return midnight()
    # refreshed_periods(), NOT PERIOD_SLUGS: the rolling yearly page redirects to the dated one in
    # every tree, so generating it pays for text nobody can read. Asking for it explicitly with
    # --period yearly still works, which is what a one-off repair needs.
    periods = (day_ahead_periods(now_ist().date()) if args.day_ahead else
               refreshed_periods() if args.period == "all" else [args.period])
    if args.rollback:
        if not args.rashi or args.period == "all":
            parser.error("--rollback needs --rashi and one --period")
        for rashi in args.rashi:
            done = store.rollback(rashi, args.period)
            print(f"{rashi}/{args.period}: {'previous reading restored' if done else 'no previous version stored'}")
        return 0

    settings = get_rashifal_settings()
    if args.batch or args.sync:
        settings = dataclasses.replace(settings, batch=not args.sync)
    rashis = args.rashi or RASHI_SLUGS
    # Per-language, not the base model: printing `settings.model` alone said "claude-haiku-4-5" for a run
    # that put Marathi on Sonnet, which reads as a misconfiguration and was reported as one.
    models = ", ".join(f"{code}={settings.model_for((code,))}" for code in settings.languages)
    print(f"Rashifal refresh: periods={','.join(periods)} rashis={len(rashis)} force={args.force} model={models} "
          f"effort={settings.effort} languages={','.join(settings.languages)} batch={settings.batch}")
    started = time.time()
    try:
        only = tuple(code.strip().lower() for code in args.languages.split(",")) if args.languages else None
        if only:
            unknown = [code for code in only if code not in settings.languages]
            if unknown:
                parser.error(f"--languages: {unknown} not in the configured languages {list(settings.languages)}")
        summary = refresh(periods, rashis, force=args.force, settings=settings, workers=args.workers,
                          only_languages=only)
    except AINotConfigured as exc:
        print(f"\nNOTHING WAS GENERATED: the AI is not configured.\n  {exc}\n"
              "  Stored readings were left untouched; pages without a reading keep serving the engine's transit facts.")
        # THE WORST CASE GETS THE LOUDEST MESSAGE. Nothing was generated and nothing will be until a
        # key is fixed, so a day-ahead run that lands here means tomorrow has no readings at all.
        tell_the_admin_now("rashifal_not_configured", ",".join(periods),
                           f"Rashifal {','.join(periods)}: NOTHING generated - the AI is not configured",
                           f"{exc}\nNo page was written and none will be until this is fixed. If this was "
                           "a day-ahead run, tomorrow's video feed will be empty.", severity="critical")
        return 2
    except RefreshBusy as exc:
        # DELIBERATELY NO E-MAIL. Another run holds the lease, which is what the lease is for - the
        # 09:30 timer finding 06:30 still working is the system behaving, and a mail for it would
        # teach the reader to filter these.
        print(f"\nNothing done: {exc}")
        return 3
    except AIError as exc:
        print(f"\nRefresh stopped: {exc}\n  Stored readings were left untouched.")
        tell_the_admin_now("rashifal_run_error", ",".join(periods),
                           f"Rashifal {','.join(periods)}: the run stopped on a provider error",
                           f"{exc}\nStored readings were left untouched, so no page is blank. A day-ahead "
                           "run that stops here leaves tomorrow's feed short; 06:30 and 09:30 are batched "
                           "and 11:00 is not, so a later run may still recover it.", severity="critical")
        return 1

    # TODAY'S SHARE CARDS, while we are already here at 00:05. A card that names today's date has to
    # be written on today, and this is the one job that runs then. It is deliberately AFTER the
    # readings and wrapped: a card is a picture beside a link, and failing to draw one must never
    # turn a successful refresh into a failed unit.
    if "today" in periods:
        try:
            from app.web.share_cards import build_daily

            cards = build_daily()
            print(f"  share cards: {len(cards)} written for today")
        except Exception as exc:                     # noqa: BLE001 - see above
            print(f"  share cards: NOT written ({exc.__class__.__name__}: {exc})")
            print("    The pages keep their undated cards, so shares still show a picture.")

    # THE E-MAIL THE PROPRIETOR ASKED FOR, 4 December: if a daily generation fails, say so at once.
    failed = summary.count("failed")
    shortfall = day_ahead_shortfall(periods)
    # A CARRIED LANGUAGE IS NEWS, even though the page is not blank and the run did not fail. It
    # means a language kept text written for the PREVIOUS brief while its siblings moved on, so that
    # page's versions now describe slightly different skies - the trade taken on 4 December to stop a
    # page dropping to transit facts. It has to be said out loud or the older language stays older
    # for a month without anybody choosing that.
    kept = [f"{outcome.rashi}/{outcome.period}" for outcome in summary.outcomes
            if outcome.status == "partial" and outcome.detail.startswith("kept previous")]
    if failed or shortfall or kept:
        what = []
        if failed:
            what.append(f"{failed} page(s) failed their checks")
        if shortfall:
            what.append(f"{len(shortfall)} reading(s) are not ready")
        if kept:
            what.append(f"{len(kept)} page(s) kept an older language")
        by_rule: dict[str, int] = {}
        for rejection in summary.rejections:
            first = (rejection.get("message") or "").split(":")[0].strip() or "unnamed"
            by_rule[first] = by_rule.get(first, 0) + 1
        rules = ", ".join(f"{name} x{count}" for name, count in
                          sorted(by_rule.items(), key=lambda item: -item[1])[:6]) or "-"
        tell_the_admin_now(
            "rashifal_failed", summary.run_id or ",".join(periods),
            f"Rashifal {','.join(periods)}: " + " and ".join(what),
            f"{summary.count('generated')} generated, {summary.count('partial')} partial, "
            f"{summary.count('skipped')} skipped, {failed} FAILED.\n"
            f"Rejections by rule: {rules}.\n"
            + (f"NOT READY ({len(shortfall)}): {', '.join(shortfall[:24])}\n" if shortfall else "")
            + (f"KEPT AN OLDER LANGUAGE ({len(kept)}): {', '.join(kept[:24])}\n"
               "Those pages did not lose a reading - the previous text for the failing language was "
               "kept - but it was written for an earlier brief, so that language is describing a "
               "slightly older sky than the others until the next successful run.\n" if kept else "")
            + ("A day-ahead run is what the video pipeline reads at 14:00 IST, so a shortfall here "
               "means tomorrow's videos cannot be made. The next timed run may still fix it: "
               "06:30 and 09:30 are batched, 11:00 is not.\n" if shortfall else "")
            + "The previous content was kept, so no page is blank.",
            severity="critical" if shortfall else "warning")

    for outcome in summary.outcomes:
        if outcome.status != "skipped" or args.verbose:
            cost = "" if outcome.cost_usd is None else f"  ${outcome.cost_usd:.4f}"
            print(f"  {outcome.status:9s} {outcome.rashi:10s} {outcome.period:9s} attempts={outcome.attempts} "
                  f"langs={','.join(outcome.languages) or '-'}{cost}  {outcome.detail}")
    inr = summary.cost_usd * get_settings().usd_inr
    by_language: dict = {}
    for rejection in summary.rejections:
        by_language[rejection["language"]] = by_language.get(rejection["language"], 0) + 1
    report = {
        "run_id": summary.run_id, "periods": periods, "rashis": list(rashis), "force": args.force, "model": settings.model,
        "languages": list(settings.languages), "batch": settings.batch, "batches": summary.batches,
        "split_languages": settings.split_languages, "wall_clock_seconds": round(time.time() - started, 1),
        "calls": summary.calls, "usage": summary.usage, "cost_estimate_usd": summary.cost_usd, "cost_estimate_inr": round(inr, 2),
        "counts": {status: summary.count(status) for status in ("generated", "partial", "skipped", "failed")},
        "failed_checks_by_language": by_language, "rejections": summary.rejections,
        "outcomes": [dataclasses.asdict(outcome) for outcome in summary.outcomes if outcome.status != "skipped"],
    }
    if summary.calls:
        runs = Path(os.getenv("RASHIFAL_RUNS_DIR", ROOT / "var" / "rashifal" / "runs"))  # tests point this at a temp dir
        runs.mkdir(parents=True, exist_ok=True)
        (runs / f"{summary.run_id}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"\nAI calls: {summary.calls} ({summary.batches} batch(es)); tokens in/out: "
              f"{summary.usage['input_tokens'] + summary.usage['cache_read_input_tokens'] + summary.usage['cache_creation_input_tokens']}"
              f"/{summary.usage['output_tokens']}; failed checks by language: {by_language or 'none'}; "
              f"run report: {runs}/{summary.run_id}.json")
    print(f"\nDone in {time.time() - started:.0f}s: {summary.count('generated')} generated, {summary.count('partial')} partial, "
          f"{summary.count('skipped')} skipped (already current), {summary.count('failed')} FAILED. "
          f"Estimated cost ${summary.cost_usd:.2f} (Rs {inr:.0f}).")
    if summary.count("partial"):
        print("Partial = at least one language failed its checks and was not published; the next scheduled run retries it.")
    if not summary.ok:
        print("Failed pages kept their previous content (or the transit-facts view). Re-run the same command to retry them.")
    return 0 if summary.ok else 1


if __name__ == "__main__":
    sys.exit(main())
