"""Invariants for deploy/systemd/*.service - the file class that fails silently.

A unit is not exercised by any other test: it is a text file that systemd reads on a server, in an
environment that is not a developer's shell. Both defects pinned here shipped, ran daily, and were
invisible from outside:

  * blog-release.service set ProtectHome=true. The interpreter at .venv/bin/python is a symlink into
    /home/astro, so systemd could not exec it: 203/EXEC every day from about 24 October, with a green
    timer and blog posts appearing only when somebody published by hand.
  * nightly-suite.service ran a script that called `uv`, which lives in ~astro/.local/bin and is NOT
    on systemd's default PATH: exit 127 in 0s, every night for ten days, from the night it was
    installed. It had been tested in a shell where uv was on PATH.

The second is the sharper lesson, and it is why this file checks the SCRIPTS a unit runs and not
only its ExecStart: the unit's own command was an absolute path and perfectly correct.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

UNITS = sorted((Path(__file__).resolve().parents[1] / "deploy" / "systemd").glob("*.service"))
REPO = Path(__file__).resolve().parents[1]

#: What systemd gives a unit when the unit says nothing. Not the user's PATH, not the shell's.
DEFAULT_PATH = ("/usr/local/sbin", "/usr/local/bin", "/usr/sbin", "/usr/bin", "/sbin", "/bin")

#: Tools this project installs under a home directory. A bare call to one of these from a unit, or
#: from a script a unit runs, is the exit-127 defect. uv is the one that actually happened.
HOME_INSTALLED = ("uv", "uvx", "poetry", "pipx", "node", "npm", "npx", "pnpm", "yarn")


def _directives(unit: Path, key: str) -> list[str]:
    values = []
    for line in unit.read_text(encoding="utf-8").splitlines():
        bare = line.strip()
        if bare.startswith("#") or "=" not in bare:
            continue
        name, _, value = bare.partition("=")
        if name.strip() == key and value.strip():
            values.append(value.strip())
    return values


def test_units_exist_at_all():
    """Otherwise every test below passes by describing an empty set."""
    assert UNITS, "no unit files found in deploy/systemd/"


@pytest.mark.parametrize("unit", UNITS, ids=lambda u: u.name)
def test_every_exec_command_is_absolute_or_on_the_default_path(unit: Path):
    for key in ("ExecStart", "ExecStartPre", "ExecStartPost", "ExecStop"):
        for value in _directives(unit, key):
            command = value.lstrip("-+!@").split()[0]
            if command.startswith("/"):
                continue
            assert any((Path(folder) / command).exists() for folder in DEFAULT_PATH), (
                f"{unit.name}: {key}={command!r} is neither an absolute path nor a binary on "
                f"systemd's default PATH. systemd does not read a login shell's PATH, which is how "
                f"nightly-suite.service failed 127 every night.")


@pytest.mark.parametrize("unit", UNITS, ids=lambda u: u.name)
def test_no_script_a_unit_runs_calls_a_home_installed_tool_bare(unit: Path):
    """The defect was one level below ExecStart, so this follows the script.

    nightly-suite.service pointed at an absolute path - correctly - and the SCRIPT there called
    `uv run pytest`. Checking only the unit would have called that unit clean.
    """
    for value in _directives(unit, "ExecStart"):
        command = value.lstrip("-+!@").split()[0]
        if not command.endswith((".sh", ".bash")):
            continue
        script = REPO / Path(command).relative_to("/srv/astrology") if command.startswith("/srv/astrology") \
            else REPO / command.lstrip("/")
        if not script.exists():
            continue
        offenders = []
        for number, line in enumerate(script.read_text(encoding="utf-8").splitlines(), 1):
            bare = line.strip()
            if bare.startswith("#") or not bare:
                continue
            for tool in HOME_INSTALLED:
                # ANYWHERE IN THE COMMAND, not only at its start. The first version of this matched
                # the tool only in command position and therefore MISSED the line that actually
                # failed - `timeout 10800 uv run pytest`, where uv is an argument to timeout. It
                # reported the planted defect as clean, which is the one thing a regression test
                # must never do. A bare word not part of a path or a longer identifier is the rule:
                # it matches `uv run` and `| uv`, and leaves UV_CACHE_DIR and /usr/bin/uv alone.
                if re.search(rf"(?<![\w/.\-]){re.escape(tool)}(?![\w/.\-])", bare):
                    offenders.append(f"{script.name}:{number}: {bare[:70]}")
                    break
        assert not offenders, (
            f"{unit.name} runs {script.name}, which calls a home-installed tool by bare name: "
            f"{offenders}. systemd's PATH does not include ~/.local/bin, and ProtectHome=read-only "
            f"would block its cache even with an absolute path. Use .venv/bin/python directly.")


@pytest.mark.parametrize("unit", UNITS, ids=lambda u: u.name)
def test_no_unit_hides_the_interpreter_from_systemd(unit: Path):
    """ProtectHome=true plus a venv symlinked into /home is 203/EXEC, every time.

    Checked as a DIRECTIVE, not a substring: the first version of this matched the word anywhere in
    the file and failed on the comment explaining why not to use it.
    """
    assert "true" not in [v.lower() for v in _directives(unit, "ProtectHome")], (
        f"{unit.name} sets ProtectHome=true while running an interpreter under /home/astro; "
        "use read-only (see blog-release.service, which failed 203/EXEC for a month)")


def test_the_delivery_reminder_is_enabled_and_documented():
    """THE REPLACEMENT FOR test_the_delivery_reminder_is_shipped_but_not_enabled_anywhere.

    That test asserted nothing in the repository enabled this timer, and its docstring said to
    delete it in the same commit that enabled it, so that turning the reminder on would be
    deliberate and visible in one diff. This is that commit: the proprietor read the counts - 6 paid
    orders, 5 collected, 1 never opened and old enough - and decided to turn it on.

    What is asserted now is the other direction. A timer nobody documents is a timer that gets
    copied onto a rebuilt server and forgotten, and this one sends e-mail to customers.
    """
    from pathlib import Path

    repo = Path(__file__).resolve().parents[1]
    unit = (repo / "deploy" / "systemd" / "delivery-reminder.service").read_text(encoding="utf-8")
    timer = (repo / "deploy" / "systemd" / "delivery-reminder.timer").read_text(encoding="utf-8")
    deploy = (repo / "deploy" / "README-DEPLOY.md").read_text(encoding="utf-8")

    # The flag that makes it a mailing job rather than a report.
    assert "--remind" in unit

    # The deploy document says how to install AND enable it, and how to stop it again.
    assert "delivery-reminder" in deploy
    assert "enable --now delivery-reminder.timer" in deploy
    assert "disable --now delivery-reminder.timer" in unit, \
        "the unit should carry the one line that stops it, where somebody looking at it will find it"

    # And it is still daily, because "once per order, ever" is enforced in the database and not by
    # the schedule - but a timer that fired every minute would still be a timer firing every minute.
    assert "OnCalendar=*-*-* " in timer and "Persistent=true" in timer


def test_the_reminder_preview_cannot_send_anything():
    """It is the thing the proprietor reads before the mail goes, so it must not be able to send
    one. Asserted on the file rather than by running it: a script with no mailer import cannot mail
    anybody however it is called."""
    from pathlib import Path

    # READ THE CODE, NOT THE PROSE. The first version searched the file text and failed on "--send"
    # - a string inside the docstring that says there IS no --send flag. That is the same mistake
    # as grepping a sade sati page for "sade sati" and matching the sentence that denies it, and it
    # is the third time today it has caught me. The AST has no comments or docstrings in it.
    import ast

    tree = ast.parse((Path(__file__).resolve().parents[1] / "scripts"
                      / "reminder_preview.py").read_text(encoding="utf-8"))
    imported, called = set(), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
            imported.update(f"{node.module}.{alias.name}" for alias in node.names)
        elif isinstance(node, ast.Call):
            target = node.func
            if isinstance(target, ast.Attribute):
                called.add(target.attr)
            elif isinstance(target, ast.Name):
                called.add(target.id)

    for module in imported:
        assert "mailer" not in module and "smtp" not in module.lower(), module
    for name in ("send", "send_recorded", "sendmail", "remind_undownloaded"):
        assert name not in called, f"reminder_preview.py calls {name}()"


def test_the_uptime_check_does_not_import_the_application():
    """THE WHOLE POINT OF IT. Every check that lives inside the application shares the
    application's fate: if the code on disk cannot be imported, a checker that imports it cannot run
    either - and the failure that takes every page down at once is exactly that kind. On 30 November
    the app was serving 500 on every template for nine and a half hours.

    Asserted on the AST rather than the text, so a mention in the docstring does not fail it and a
    real import cannot hide in one.
    """
    import ast
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "scripts" / "uptime_check.py").read_text(
        encoding="utf-8")
    tree = ast.parse(source)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add((node.module or "").split(".")[0])
    assert "app" not in imported, f"uptime_check imports the application: {sorted(imported)}"
    # Standard library only, so it runs on a box where the virtualenv's packages are broken too.
    assert imported <= {"argparse", "json", "os", "sys", "time", "urllib", "pathlib", "__future__"}, \
        sorted(imported)


def test_the_uptime_check_is_watched_by_the_failed_timer_alert():
    """It reports by exit status and nothing else, so something has to be watching the unit. The
    alert's list is globbed from deploy/systemd, which is why adding the file is enough."""
    from app.admin.alerts import _shipped_units

    assert "uptime-check.service" in _shipped_units()


def test_the_runbook_tells_you_to_check_the_pages_after_restarting():
    """The restart is not the end of a deploy; the first successful page load is. A human who just
    restarted is the fastest detector available, and the five-minute timer is the net rather than
    the plan."""
    from pathlib import Path

    doc = " ".join((Path(__file__).resolve().parents[1] / "deploy" / "README-DEPLOY.md")
                   .read_text(encoding="utf-8").split())
    assert "CHECK THE PAGES AFTER THE RESTART, BEFORE YOU WALK AWAY" in doc
    assert "journalctl -u astrology -n 50" in doc
    assert "Do not roll back on a hunch" in doc


# ---- every timer is either enabled by the deploy or recorded as manual ---------------------------

#: Timers the deploy deliberately does NOT enable, with the reason. rashifal-refresh is enabled once
#: by hand at install time (deploy/README-DEPLOY.md), because it predates the enable line and is
#: already running on the live box; re-enabling it on every deploy would be harmless but the README
#: is where its history is written down.
MANUAL_TIMERS = {
    "rashifal-refresh.timer": "enabled once at install time, see deploy/README-DEPLOY.md",
    # THESE FOUR WERE FOUND BY THIS TEST ON ITS FIRST RUN, 4 December 2026, and the answer came back
    # from the server the same day: ALL FOUR ARE ENABLED AND RUNNING. They were enabled by hand, not
    # by the installer, which is why nothing in this repository names them. Evidence, from
    # `systemctl list-timers` on 4 December: daily-summary ran 08:00 that morning and sent the
    # digest, blog-release 3 Dec 09:30, unpaid-mail 3 Dec 10:34, accounts-email 1 Dec 09:00.
    #
    # So the instruction here is PRESERVE, not enable. The installer must never enable or disable
    # these: one writes to customers who abandoned a checkout, and an installer that decided their
    # state could start or silence customer mail as a side effect of a deploy. Copying a unit file
    # over an existing one and running daemon-reload does not touch enablement - `systemctl enable`
    # is a symlink under <target>.wants, and nothing in scripts/deploy.sh removes one - so the
    # current behaviour is already correct and this list is what keeps it that way.
    #
    # If one of these should ever stop, that is done on the server, deliberately, by somebody who
    # means it. Not here.
    "accounts-email.timer": "ENABLED BY HAND on the server (last run 1 Dec 09:00): month-end accounts "
                            "e-mail to the proprietor. The installer must not touch its state.",
    "daily-summary.timer": "ENABLED BY HAND on the server (ran 08:00 on 4 Dec, digest sent): daily "
                           "business digest. The installer must not touch its state.",
    "unpaid-mail.timer": "ENABLED BY HAND on the server (last run 3 Dec 10:34): writes to a CUSTOMER "
                         "who abandoned checkout. The installer must never enable or disable this.",
    "blog-release.timer": "ENABLED BY HAND on the server (last run 3 Dec 09:30): publishes the blog "
                          "queue, which is how the 28 Nov - 1 Dec posts appeared. Preserve.",
}


def test_every_timer_is_enabled_by_the_deploy_or_recorded_as_manual():
    """THIS IS THE 4 DECEMBER BUG AS A TEST.

    The day-ahead generation was written, tested, published and deployed - and never ran, because it
    lived in the application's own APScheduler and production sets RASHIFAL_SCHEDULER=0 on purpose.
    Nothing asked for tomorrow's reading, the video feed was 0/12 at 21:00 the evening before, and no
    test anywhere went red. The repair was a timer; the thing that makes a timer real is a line in
    scripts/deploy.sh that enables it.

    So: a timer file in deploy/systemd must be named in that enable line, or listed above with a
    reason. A unit nobody enables is a feature that does not run, and it fails silently - which is
    the most expensive kind of failure this project has had.
    """
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    deploy = (root / "scripts" / "deploy.sh").read_text(encoding="utf-8")
    enable_lines = " ".join(line for line in deploy.splitlines()
                            if "systemctl enable" in line or line.strip().endswith(".timer \\")
                            or ".timer" in line and not line.strip().startswith("#"))
    missing = []
    for timer in sorted((root / "deploy" / "systemd").glob("*.timer")):
        if timer.name in MANUAL_TIMERS or timer.name in enable_lines:
            continue
        missing.append(timer.name)
    assert not missing, (
        "these timers exist but no deploy enables them, so they will never run on the server: "
        f"{missing}. Add them to the enable line in scripts/deploy.sh, or to MANUAL_TIMERS with the "
        "reason they are enabled by hand.")


def test_the_day_ahead_timers_fire_before_the_noon_deadline():
    """The pipeline needs 12/12 by 12:00 IST. A batch may take up to three hours
    (RASHIFAL_BATCH_TIMEOUT_MINUTES=180), so what matters is not that a run exists but that it starts
    early enough, and that the LAST one cannot be waiting on a batch when noon arrives."""
    from pathlib import Path

    systemd = Path(__file__).resolve().parents[1] / "deploy" / "systemd"
    batched = (systemd / "rashifal-day-ahead.timer").read_text(encoding="utf-8")
    final = (systemd / "rashifal-day-ahead-final.timer").read_text(encoding="utf-8")

    hours = [int(line.split("* ")[1].split(":")[0]) for line in batched.splitlines()
             if line.startswith("OnCalendar=")]
    assert hours, "the day-ahead timer schedules nothing"
    assert min(hours) <= 7, f"the first day-ahead run is at {min(hours)}:00; a 3-hour batch would miss noon"
    assert all(hour < 12 for hour in hours), f"a day-ahead run is scheduled at or after noon: {hours}"

    final_hours = [int(line.split("* ")[1].split(":")[0]) for line in final.splitlines()
                   if line.startswith("OnCalendar=")]
    assert final_hours and all(hour < 12 for hour in final_hours), final_hours
    # And it must be the non-batched one, or it cannot promise anything by noon.
    assert "--sync" in (systemd / "rashifal-day-ahead-final.service").read_text(encoding="utf-8")
    assert "Asia/Kolkata" in batched and "Asia/Kolkata" in final, "a UTC schedule would drift 5.5 hours"


def test_the_day_ahead_units_ask_for_tomorrow_and_not_for_today():
    """--day-ahead, not --period today. A unit that regenerated today's pages at 06:30 would pay for
    thirty-six calls and still leave the feed empty for tomorrow, which is the failure being fixed."""
    from pathlib import Path

    systemd = Path(__file__).resolve().parents[1] / "deploy" / "systemd"
    for name in ("rashifal-day-ahead.service", "rashifal-day-ahead-final.service"):
        unit = (systemd / name).read_text(encoding="utf-8")
        exec_line = [line for line in unit.splitlines() if line.startswith("ExecStart=")][0]
        assert "--day-ahead" in exec_line, name
        assert "--period today" not in exec_line, name
        assert "rashifal_refresh.py" in exec_line, name


def test_the_installer_never_enables_or_disables_a_hand_managed_timer():
    """PRESERVE, NOT DECIDE. Four timers are enabled on the server by hand and one of them writes to
    customers who abandoned a checkout. An installer that took a view on their state could start or
    silence customer mail as a side effect of deploying something unrelated, so scripts/deploy.sh
    must not name them at all - in either direction.

    What makes preserving them the default: `systemctl enable` is a symlink under <target>.wants, so
    copying a newer unit file over the old one and running daemon-reload leaves enablement exactly as
    it was. The deploy does only those two things to these units, which is why no change was needed
    on the server - and this test is what stops that quietly becoming untrue."""
    from pathlib import Path

    deploy = (Path(__file__).resolve().parents[1] / "scripts" / "deploy.sh").read_text(encoding="utf-8")
    hand_managed = [name for name, why in MANUAL_TIMERS.items() if "BY HAND" in why]
    assert len(hand_managed) == 4, hand_managed
    for timer in hand_managed:
        unit = timer[: -len(".timer")]
        for verb in ("enable", "disable", "mask", "unmask", "stop"):
            offenders = [line.strip() for line in deploy.splitlines()
                         if f"systemctl {verb}" in line and unit in line]
            assert not offenders, f"deploy.sh {verb}s {timer}, which is managed by hand: {offenders}"
    # And it must still do the two harmless things, or a new unit file would never reach the server.
    assert "deploy/systemd/*.service" in deploy and "daemon-reload" in deploy


def test_every_in_app_scheduled_job_is_also_reachable_from_systemd():
    """THE TEST THAT WOULD HAVE CAUGHT THE 4 DECEMBER BUG, and it is the one test here worth reading.

    The day-ahead generation was written, reviewed, committed and never ran. It was registered with
    APScheduler in app/rashifal/scheduler.py, which only starts when RASHIFAL_SCHEDULER=1 - and
    production sets that to 0 deliberately, because the systemd timers are meant to do the work. So
    the code existed, its tests passed, and nothing on the server ever called it. Tomorrow's feed was
    0/12 for as long as that was true, and the first anyone knew was a day with no videos.

    Both halves of that are fine on their own. What is not fine is a job that exists in only one of
    them. This test enumerates every add_job in the scheduler and insists each has a systemd unit
    that invokes the same work, so the next job written for the in-process scheduler cannot quietly
    be absent from the thing production actually runs."""
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    scheduler = (root / "app" / "rashifal" / "scheduler.py").read_text(encoding="utf-8")
    jobs = dict(re.findall(r'add_job\((\w+),.*?id="([\w-]+)"', scheduler, re.S))
    assert jobs, "no add_job calls found - did the scheduler move?"

    exec_lines = " ".join(
        line for unit in (root / "deploy" / "systemd").glob("*.service")
        for line in unit.read_text(encoding="utf-8").splitlines()
        if line.startswith("ExecStart="))

    # WHAT COUNTS AS REACHABLE, written as the mapping from a scheduler function to the flag a unit
    # must pass. A startup job is excluded by name and by reason: it fires 90 seconds after a worker
    # boots to heal a server that was down, which a timer cannot express and does not need to.
    needs = {"run_midnight": "--midnight", "run_day_ahead": "--day-ahead", "run_once": "--period all"}
    for function, job_id in jobs.items():
        if job_id == "rashifal-startup":
            continue
        flag = needs.get(function)
        assert flag, (f"{function} is scheduled in-process as {job_id} but this test does not know "
                      "which systemd flag covers it - add it to `needs`, after checking a unit runs it")
        assert flag in exec_lines, (
            f"{function} runs in-process as {job_id} but NO systemd unit passes {flag!r}. "
            "Production runs RASHIFAL_SCHEDULER=0, so this job would never run there - which is "
            "exactly how the day-ahead generation was lost.")


def test_the_midnight_unit_copies_and_does_not_regenerate():
    """`--period all` at 00:05 regenerated a page that had already been written and filmed. The unit
    must ask for the copy, and the reason has to stay next to the line that does it."""
    from pathlib import Path

    unit = (Path(__file__).resolve().parents[1] / "deploy" / "systemd"
            / "rashifal-refresh.service").read_text(encoding="utf-8")
    # THE EXEC LINE, not the file: the file also explains in a comment what `--period all` did
    # wrong, and a test that greps the whole unit would read that explanation as the offence.
    execs = [line for line in unit.splitlines() if line.startswith("ExecStart=")]
    assert len(execs) == 1, execs
    assert "--midnight" in execs[0]
    assert "--period all" not in execs[0], "00:05 is regenerating today's page again"
    assert "disagree" in unit, "the reason for the copy is no longer written beside it"


def _timers_named_in(text: str) -> set:
    import re

    return set(re.findall(r"\b[\w-]+\.timer\b", text))


def test_the_two_places_that_enable_timers_agree():
    """ONE LIST, IN TWO FILES, WHICH IS THE PRICE OF THE sudo FIX. The deploy's root half had to move
    into deploy/astrology-deploy-root - visudo refuses wildcards in command arguments, and the shell
    expands `cp .../*.service` before sudo sees it, so a rule-per-command would have had to name
    every unit file and would break the next time one was added.

    That leaves the owned-timer list written twice: in deploy.sh for the run-as-root path, and in the
    helper for the run-as-astro path. Two lists drift, and the way this one would drift is the way
    that cost a day of videos - a new timer added to the list somebody happened to be looking at.
    So they are pinned equal here."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    deploy = (root / "scripts" / "deploy.sh").read_text(encoding="utf-8")
    helper = (root / "deploy" / "astrology-deploy-root").read_text(encoding="utf-8")

    in_deploy = _timers_named_in(deploy.split("as_root()")[1].split("}")[0])
    in_helper = _timers_named_in(helper.split("OWNED_TIMERS=")[1].split('"')[1])
    assert in_deploy, "deploy.sh's as_root no longer names any timer"
    assert in_deploy == in_helper, (f"the two enable lists disagree: only in deploy.sh "
                                    f"{sorted(in_deploy - in_helper)}, only in the helper "
                                    f"{sorted(in_helper - in_deploy)}")


def test_the_root_helper_cannot_be_edited_by_the_user_it_serves():
    """The helper runs as root on astro's request, so where it LIVES is the whole security argument:
    astro owns /srv/astrology, so a copy inside the repository would be a file astro could rewrite
    and have root execute. The sudoers rule therefore points at /usr/local/sbin, and the repo copy is
    only the thing you install FROM. This test pins the rule's path and that it is absolute - a
    relative command in sudoers matches any binary of that name on $PATH."""
    from pathlib import Path

    rule = (Path(__file__).resolve().parents[1] / "deploy" / "sudoers.d"
            / "astrology-deploy").read_text(encoding="utf-8")
    grants = [line for line in rule.splitlines() if line.strip() and not line.startswith("#")]
    assert len(grants) == 1, f"the grant is no longer a single command: {grants}"
    assert "/usr/local/sbin/astrology-deploy-root" in grants[0]
    assert "/srv/astrology" not in grants[0], "the rule points into the tree astro can write"
    for forbidden in ("disable", "mask", "ALL)", "NOPASSWD: ALL", "/bin/sh", "/bin/bash"):
        assert forbidden not in grants[0], f"the grant now includes {forbidden}"


def test_the_helper_never_disables_a_hand_managed_timer():
    """Four timers are enabled by hand on the server and one of them writes to customers who
    abandoned a checkout. The helper runs as root, so it is the one file that COULD silence them."""
    from pathlib import Path

    helper = (Path(__file__).resolve().parents[1] / "deploy" / "astrology-deploy-root").read_text(encoding="utf-8")
    for verb in ("disable", "mask", "stop"):
        assert f"systemctl {verb}" not in helper, f"the root helper now {verb}s units"
    for timer in MANUAL_TIMERS:
        unit = timer[: -len(".timer")]
        assert unit not in helper.split("# WHAT IT WILL NOT DO")[-1].split("set -eu")[-1], \
            f"the helper names the hand-managed {timer}"


def test_every_unit_has_a_memory_guard_and_only_the_app_is_spared_a_hard_cap():
    """Who the kernel kills when the box runs short, which nothing on it used to decide.

    Nice was already right - the app runs at 0 and every background unit at 10 or 19 - but nice is
    about CPU and says nothing about who dies. Not one unit set a memory limit or an OOM score, so
    the kernel chose its victim on its own heuristic, and an app holding twenty-five report threads
    and a 613 MB Chromium is the fattest target on the machine. A paid order being killed is the one
    outcome here worth spending a setting on.

    The asymmetry is the claim, and it is why this is one test and not two: the app gets MemoryHigh,
    which applies reclaim pressure, and NEVER MemoryMax, which kills inside the cgroup - a hard cap on
    the unit that answers payments turns a busy minute into a dead site. The batch units get the hard
    caps, because a killed nightly suite costs nothing and a killed report costs a sale.
    """
    missing, app_hard_capped = [], []
    for unit in UNITS:
        text = unit.read_text(encoding="utf-8")
        high = _directives(unit, "MemoryHigh")
        hard = _directives(unit, "MemoryMax")
        if unit.name == "astrology.service":
            assert _directives(unit, "OOMScoreAdjust"), (
                "the app must tell the kernel to look elsewhere first")
            if not high:
                missing.append(f"{unit.name}: no MemoryHigh")
            if hard:
                app_hard_capped.append(f"{unit.name}: MemoryMax={hard} would kill the site under load")
            continue
        if not hard:
            missing.append(f"{unit.name}: no MemoryMax")
    assert not missing, "units with no memory guard:\n  " + "\n  ".join(missing)
    assert not app_hard_capped, "\n  ".join(app_hard_capped)


def test_the_measured_limits_say_what_they_were_measured_from():
    """A number nobody can retrace gets 'tuned' by the next person who sees a kill in the journal.

    Both limits that came from a measurement carry it in the file: the app's from the PSS figures
    behind 1.6 GB at twenty-five concurrent orders, the suite's from the 905 MB its own process tree
    reached while it ran. The provisional ones say THAT, so nobody reads 2G as a measurement.
    """
    app = (Path(__file__).resolve().parents[1] / "deploy/systemd/astrology.service").read_text(encoding="utf-8")
    suite = (Path(__file__).resolve().parents[1] / "deploy/systemd/nightly-suite.service").read_text(encoding="utf-8")
    assert "PSS" in app and "613 MB" in app, "the app's limit lost the measurement behind it"
    assert "905 MB" in suite, "the suite's cap lost the measurement behind it"
    provisional = [u.name for u in UNITS
                   if _directives(u, "MemoryMax") == ["2G"] and "PROVISIONAL" not in u.read_text(encoding="utf-8")]
    assert not provisional, f"these caps are guesses and do not admit it: {provisional}"
