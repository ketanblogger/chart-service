"""The refresh CLI's period argument, which is what made tomorrow's reading unreachable.

WHY THIS FILE EXISTS. On 1 December the generator learned to write a dated day, so a reel could be
made the afternoon before. The work was tested, published and deployed - and never ran in
production, because it was driven by the application's in-process scheduler and the live server sets
RASHIFAL_SCHEDULER=0 on purpose. The one thing production does run, rashifal-refresh.timer, calls
this script, and this script's --period argument had choices=PERIOD_SLUGS + ["all"]: it REFUSED a
date. So on the live box there was no command, timer or job that could ask for tomorrow, and the
4 December video feed was empty at 21:00 on the 3rd with every test green.

These tests are about that gap: a date is accepted, a hand-written period is still refused, and
--day-ahead asks for the right two periods on the right days.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "rashifal_refresh_cli", Path(__file__).resolve().parents[1] / "scripts" / "rashifal_refresh.py")
cli = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(cli)


@pytest.mark.parametrize("value", ["today", "weekly", "monthly", "6-months", "yearly", "all"])
def test_the_rolling_slugs_and_all_still_work(value):
    assert cli._period_arg(value) == value


@pytest.mark.parametrize("value", ["2026-12-05", "2027-01-01", "week-2026-12-07"])
def test_a_dated_day_or_week_is_accepted(value):
    """The whole repair. Without this there is no way to ask the live server for tomorrow."""
    assert cli._period_arg(value) == value


@pytest.mark.parametrize("value", ["2026-12", "january-2027", "2027", "week-2026-12-08", "nonsense", ""])
def test_a_hand_written_period_or_rubbish_is_still_refused(value):
    """A DATED MONTH AND A DATED YEAR MUST STAY REFUSED. Those pages are written by hand and
    refresh() must never overwrite one - the distinction already exists in generate.py and this
    mirrors it rather than inventing a second rule. week-2026-12-08 is a Tuesday, and a week key that
    is not a Monday is not a week this store holds."""
    with pytest.raises(argparse.ArgumentTypeError):
        cli._period_arg(value)


def test_the_refusal_message_says_what_is_allowed():
    """A validator that replaces argparse's own choices= has to be as helpful as what it replaced."""
    with pytest.raises(argparse.ArgumentTypeError) as caught:
        cli._period_arg("tomorrow")
    message = str(caught.value)
    assert "today" in message and "2026-12-05" in message and "week-" in message


@pytest.mark.parametrize("today,expected", [
    (dt.date(2026, 12, 4), ["2026-12-05"]),                              # Friday
    (dt.date(2026, 12, 5), ["2026-12-06"]),                              # Saturday
    (dt.date(2026, 12, 6), ["2026-12-07", "week-2026-12-07"]),           # SUNDAY: the day and the week
    (dt.date(2026, 12, 7), ["2026-12-08"]),                              # Monday
    (dt.date(2026, 12, 31), ["2027-01-01"]),                             # across the year
])
def test_day_ahead_asks_for_tomorrow_and_adds_the_week_on_a_sunday(today, expected):
    assert cli.day_ahead_periods(today) == expected


def test_day_ahead_never_asks_for_today():
    """A run that regenerated today's pages would spend thirty-six calls and leave the feed empty for
    tomorrow - the exact failure this is fixing, with a bill attached."""
    for offset in range(14):
        today = dt.date(2026, 12, 1) + dt.timedelta(days=offset)
        periods = cli.day_ahead_periods(today)
        assert today.isoformat() not in periods
        assert periods[0] == (today + dt.timedelta(days=1)).isoformat()


# ---- the immediate failure e-mail ---------------------------------------------------------------


def test_a_shortfall_is_measured_from_the_store_not_from_the_summary():
    """THE OUTCOME, NOT THE MECHANISM. "Zero failures" and "twelve readings ready" are different
    claims: a run where every page was skipped reports no failures and may have stored nothing. The
    pipeline's question is the second one, so that is what is measured - the way the feed measures it."""
    missing = cli.day_ahead_shortfall(["2027-06-01"])
    assert len(missing) == 12, missing
    assert all(entry.endswith("/2027-06-01") for entry in missing)


def test_a_run_with_no_dated_day_reports_no_shortfall():
    """The 00:05 `--period all` run must not raise a day-ahead alarm; it is not a day-ahead run."""
    assert cli.day_ahead_shortfall(["today", "weekly", "monthly"]) == []
    assert cli.day_ahead_shortfall([]) == []


def test_the_alert_reuses_the_timer_s_dedupe_key():
    """Same (key, subject) as alerts.rashifal_failures, so the immediate mail SUPPRESSES the timer's
    later copy rather than doubling it - dedupe in app/admin/alerts.py is on that pair."""
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "scripts" / "rashifal_refresh.py").read_text(encoding="utf-8")
    assert '"rashifal_failed"' in source, "the immediate alert uses a different key from the timer's"
    assert "summary.run_id" in source, "the dedupe subject should be the run id, as the timer's is"


def test_the_alert_is_best_effort_and_cannot_fail_the_run(monkeypatch):
    """A generation that worked must never be reported as a failed unit because an e-mail did not
    send. Same discipline as the share cards: wrapped, and it says so out loud."""
    import app.admin.alerts as alerts

    def explode(*args, **kwargs):
        raise RuntimeError("resend is down")

    monkeypatch.setattr(alerts, "fire_due", explode)
    assert cli.tell_the_admin_now("k", "s", "t", "d") is False       # returned, not raised


def test_a_busy_lease_sends_nothing():
    """The 09:30 timer finding 06:30 still running is the lease working. An e-mail for it would teach
    the reader to filter these, which is how the one that matters gets missed."""
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "scripts" / "rashifal_refresh.py").read_text(encoding="utf-8")
    busy = source.split("except RefreshBusy")[1].split("except ")[0]
    assert "tell_the_admin_now" not in busy, "a busy lease now sends mail"
    assert "DELIBERATELY NO E-MAIL" in busy


def test_the_fatal_paths_do_alert():
    """AINotConfigured and AIError never reach a summary, so without these the loudest failures -
    nothing generated at all - would be the quietest."""
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "scripts" / "rashifal_refresh.py").read_text(encoding="utf-8")
    for marker in ("rashifal_not_configured", "rashifal_run_error"):
        assert marker in source, marker
    assert source.count('severity="critical"') >= 2


# ---- the midnight copy -------------------------------------------------------------------------


def test_midnight_calls_run_midnight_rather_than_reimplementing_it(monkeypatch, capsys):
    """One implementation of copy-then-refresh. The sequence lives in scheduler.run_midnight, which
    was already written and tested on 1 December; what was missing was anything calling it from the
    thing production runs. So this mode calls it - and a reimplementation here would be a second copy
    to keep in step with the first."""
    import app.rashifal.scheduler as scheduler

    called = []
    monkeypatch.setattr(scheduler, "run_midnight", lambda: called.append(True))
    monkeypatch.setattr(cli.store, "get_page", lambda rashi, period: None)
    assert cli.midnight() == 0
    assert called == [True], "midnight() did not call run_midnight"
    assert "copying today's page" in capsys.readouterr().out


def test_midnight_reports_copied_against_regenerated(monkeypatch, capsys):
    """THE FALLBACK MUST BE AUDIBLE. A regeneration at midnight means the day-ahead run did not
    deliver: the page cost a model call it should not have and may now disagree with a video cut from
    the dated row. The original design was lost precisely because a silent fallback looks like
    success, so the count is printed and the rashis are named."""
    import app.rashifal.scheduler as scheduler
    from app.rashifal.generate import FILLED_COPIED
    from app.rashifal.periods import RASHI_SLUGS

    monkeypatch.setattr(scheduler, "run_midnight", lambda: None)
    rows = {rashi: {"content": {"en": {}}, "meta": {"filled_from": FILLED_COPIED}} for rashi in RASHI_SLUGS}
    rows["karka"] = {"content": {"en": {}}, "meta": {"filled_from": "regenerated"}}
    rows["meena"] = {"content": {}, "meta": {}}
    sent = []
    monkeypatch.setattr(cli.store, "get_page", lambda rashi, period: rows[rashi])
    monkeypatch.setattr(cli, "tell_the_admin_now",
                        lambda *a, **k: sent.append((a, k)) or True)

    assert cli.midnight() == 0
    out = capsys.readouterr().out
    assert "copied from the day-ahead row : 10" in out
    assert "regenerated here             : 1" in out and "karka" in out
    assert "no reading at all            : 1" in out and "meena" in out
    assert len(sent) == 1, "a midnight that had to regenerate sent no e-mail"
    assert sent[0][1]["severity"] == "critical", "a rashi with no reading at all is not a warning"


def test_a_clean_midnight_sends_nothing(monkeypatch, capsys):
    """Twelve copies is the ordinary night. An e-mail for it would teach the reader to filter these."""
    import app.rashifal.scheduler as scheduler
    from app.rashifal.generate import FILLED_COPIED
    from app.rashifal.periods import RASHI_SLUGS

    monkeypatch.setattr(scheduler, "run_midnight", lambda: None)
    monkeypatch.setattr(cli.store, "get_page", lambda rashi, period:
                        {"content": {"en": {}}, "meta": {"filled_from": FILLED_COPIED}})
    sent = []
    monkeypatch.setattr(cli, "tell_the_admin_now", lambda *a, **k: sent.append(a) or True)
    assert cli.midnight() == 0
    assert sent == []
    assert "copied from the day-ahead row : 12" in capsys.readouterr().out
