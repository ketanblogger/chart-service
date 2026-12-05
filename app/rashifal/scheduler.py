"""Optional in-process scheduler (APScheduler), enabled with RASHIFAL_SCHEDULER=1.

The recommended production set-up is the systemd timer in deploy/systemd/ calling
scripts/rashifal_refresh.py; this is the no-extra-moving-parts alternative for a single box.

Cadence (IST): one job, daily at 00:05, plus 05:30 as a retry, plus once shortly after start-up.
Every run asks for ALL periods; `refresh` regenerates only pages whose stored content does not cover the
current window, so the effective cadence is exactly: today daily, weekly on Monday, 3/6/12-month pages on
the 1st - and anything that failed (or a server that was down at midnight) heals on the next run instead
of waiting a week or a month.

Several uvicorn workers may each start a scheduler; the lease in the database (store.acquire_lease) lets
only one of them run a refresh at a time, and the others find nothing left to do.
"""

import logging

from app.ai.client import AIError

from .config import scheduler_enabled
from .generate import RefreshBusy, promote_dated_day, promote_dated_week, refresh
from . import store

log = logging.getLogger(__name__)
_scheduler = None


def run_once() -> None:
    try:
        summary = refresh()
    except RefreshBusy as exc:
        log.info("rashifal refresh skipped: %s", exc)
    except AIError as exc:
        log.error("rashifal refresh did not run: %s", exc)
    except Exception:  # a scheduler thread must never die silently
        log.exception("rashifal refresh crashed")
    else:
        log.info("rashifal refresh: %d generated, %d partial, %d skipped, %d failed (est. $%.2f)",
                 summary.count("generated"), summary.count("partial"), summary.count("skipped"),
                 summary.count("failed"), summary.cost_usd)


def run_midnight() -> None:
    """00:05 IST: fill today's page from its day-ahead row, then the longer periods, then tidy up.

    THE DAILY PAGE IS COPIED, NOT REWRITTEN. A reel for today was made yesterday afternoon from the
    dated row; generating fresh text here would make the site disagree with a published video and
    charge us for the privilege. promote_dated_day falls back to generating only when the dated row
    is missing or short of a language, and records which happened so the alert can say so.

    The other periods are refreshed exactly as they always were - weekly on a Monday, monthly on the
    1st, and so on. "today" is left out of that call because the promotion above has already
    handled it; if the promotion had to regenerate, the page is current and this skips it anyway.
    """
    from .periods import PERIOD_SLUGS, to_ist

    today = to_ist(None).date()
    try:
        outcome = promote_dated_day(today)
        log.info("promotion for %s: %d copied, %d regenerated, %d failed", outcome["day"],
                 len(outcome["copied"]), len(outcome["regenerated"]), len(outcome["failed"]))
    except RefreshBusy as exc:
        log.info("promotion skipped: %s", exc)
    except Exception:
        log.exception("promotion crashed; the longer periods are still refreshed below")

    # ON A MONDAY THE WEEK IS COPIED TOO, from the row generated on Sunday - for the same reason as
    # the daily one: a reel made yesterday from the week's reading and the page read today must say
    # the same thing. On any other day this does nothing and "weekly" is refreshed normally below.
    if today.weekday() == 0:
        try:
            weekly = promote_dated_week(today)
            log.info("weekly promotion for %s: %d copied, %d regenerated, %d failed",
                     weekly["day"], len(weekly["copied"]), len(weekly["regenerated"]),
                     len(weekly["failed"]))
        except RefreshBusy as exc:
            log.info("weekly promotion skipped: %s", exc)
        except Exception:
            log.exception("weekly promotion crashed; the refresh below still runs")

    others = [period for period in PERIOD_SLUGS if period != "today"]
    try:
        summary = refresh(periods=others)
    except RefreshBusy as exc:
        log.info("rashifal refresh skipped: %s", exc)
    except AIError as exc:
        log.error("rashifal refresh did not run: %s", exc)
    except Exception:
        log.exception("rashifal refresh crashed")
    else:
        log.info("rashifal refresh (%s): %d generated, %d partial, %d skipped, %d failed (est. $%.2f)",
                 ",".join(others), summary.count("generated"), summary.count("partial"),
                 summary.count("skipped"), summary.count("failed"), summary.cost_usd)

    # A WEEK OF DATED ROWS IS KEPT, not a day: it leaves room to answer "what did last Tuesday's
    # video actually say". Nothing reads them after their day otherwise, and twelve rows a day would
    # grow for ever.
    try:
        import datetime as _dt

        gone = store.purge_dated_days((today - _dt.timedelta(days=7)).isoformat())
        if gone:
            log.info("purged %d dated-day row(s) older than a week", gone)
    except Exception:
        log.exception("purging the dated-day rows failed; nothing else is affected")


def run_day_ahead() -> None:
    """10:00 IST, retried at 13:00: generate TOMORROW's reading so a reel can be made this afternoon.

    THIS DOES NOT ADD A MODEL CALL. It makes the same thirty-six the midnight job used to make, a day
    earlier, and the midnight job then copies them. The second run at 13:00 is a retry: a page that
    is already complete is skipped, so it costs nothing when the morning run worked.

    It writes to the DATED row, which no route reads and no sitemap lists, so nothing published
    changes until the promotion copies it at midnight.
    """
    import datetime as _dt

    from .periods import to_ist

    today = to_ist(None).date()
    tomorrow = (today + _dt.timedelta(days=1)).isoformat()
    wanted = [tomorrow]
    # ON A SUNDAY, NEXT MONDAY'S WEEK AS WELL - tomorrow IS that Monday, so one run produces both
    # the day and the week a reel for Monday needs. Same thirty-six calls for the week that Monday
    # at 00:05 used to make, moved to Sunday morning.
    if today.weekday() == 6:
        wanted.append(f"week-{tomorrow}")
    try:
        summary = refresh(periods=wanted)
    except RefreshBusy as exc:
        log.info("day-ahead generation skipped: %s", exc)
    except AIError as exc:
        log.error("day-ahead generation did not run: %s", exc)
    except Exception:
        log.exception("day-ahead generation crashed")
    else:
        log.info("day-ahead %s: %d generated, %d partial, %d skipped, %d failed (est. $%.2f)",
                 ",".join(wanted), summary.count("generated"), summary.count("partial"),
                 summary.count("skipped"), summary.count("failed"), summary.cost_usd)


def start_if_enabled():
    """FastAPI start-up hook. Returns the scheduler, or None when RASHIFAL_SCHEDULER is off."""
    global _scheduler
    if not scheduler_enabled() or _scheduler is not None:
        return _scheduler
    import datetime as dt

    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    from apscheduler.triggers.date import DateTrigger

    from .periods import IST

    scheduler = BackgroundScheduler(timezone=IST, job_defaults={"coalesce": True, "max_instances": 1, "misfire_grace_time": 3600})
    # 00:05 COPIES rather than generates - see run_midnight.
    scheduler.add_job(run_midnight, CronTrigger(hour=0, minute=5, timezone=IST), id="rashifal-midnight")
    scheduler.add_job(run_once, CronTrigger(hour=5, minute=30, timezone=IST), id="rashifal-retry")
    # TOMORROW'S READING, MADE THIS MORNING, so a reel can be scheduled by hand in the afternoon.
    # 10:00 with a 13:00 retry, and the retry costs nothing when the morning run worked. Earlier
    # than the first plan (14:00/16:00) because a batch may take up to three hours by configuration.
    scheduler.add_job(run_day_ahead, CronTrigger(hour=10, minute=0, timezone=IST), id="rashifal-day-ahead")
    scheduler.add_job(run_day_ahead, CronTrigger(hour=13, minute=0, timezone=IST), id="rashifal-day-ahead-retry")
    scheduler.add_job(run_once, DateTrigger(run_date=dt.datetime.now(IST) + dt.timedelta(seconds=90)), id="rashifal-startup")
    scheduler.start()
    _scheduler = scheduler
    log.info("rashifal scheduler started (00:05 copy, 05:30 retry, 10:00 and 13:00 day-ahead IST)")
    return scheduler


def stop() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
