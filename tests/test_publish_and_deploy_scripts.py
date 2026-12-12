"""The two scripts that now do the publishing and the deploying.

THE TOKEN IS THE WHOLE POINT of most of this. `scripts/publish.sh` must be unable to show it, unable to
put it in a command line that `ps` would reveal, and unable to run at all when the person has not asked
for a publish. Those are properties worth a test rather than a careful reading, because the next edit to
that file will be made in a hurry.

`scripts/deploy.sh` is not run here - there is no VPS on this machine - so what is checked is its shape:
that it stops at the two gates, and that it never runs the payment check.
"""

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PUBLISH = ROOT / "scripts" / "publish.sh"
DEPLOY = ROOT / "scripts" / "deploy.sh"


def test_both_scripts_exist_and_are_executable():
    for script in (PUBLISH, DEPLOY):
        assert script.is_file(), script
        assert script.stat().st_mode & 0o111, f"{script.name} is not executable"


@pytest.mark.parametrize("script", [PUBLISH, DEPLOY])
def test_they_parse(script):
    assert subprocess.run(["bash", "-n", str(script)], capture_output=True).returncode == 0


# ---- the token ---------------------------------------------------------------------------------------


def test_publish_never_puts_the_token_on_a_command_line_or_in_output():
    """`ps` shows arguments. A token passed as one is a token every process on the box can read, and a
    token echoed is a token in the scrollback and in whatever captured it."""
    text = PUBLISH.read_text(encoding="utf-8")
    code = "\n".join(line for line in text.split("\n") if not line.lstrip().startswith("#"))
    assert "set -x" not in code, "tracing would print the token's surroundings"
    # The token is only ever read by the helper, from the file, by git.
    assert 'cat "$GH_PUBLISH_TOKEN_FILE"' in text
    for forbidden in ("echo $TOKEN", 'echo "$TOKEN"', "--password", "x-access-token:$",
                      "https://$TOKEN", "${TOKEN}@"):
        assert forbidden not in code, f"{forbidden!r} would expose the token"
    # ...and nothing prints a variable that holds it. The FILE PATH may be printed; the contents may not.
    scrubbed = code.replace("GH_PUBLISH_TOKEN_FILE", "FILE").replace("TOKEN_FILE", "FILE")
    assert not re.search(r"(echo|printf)[^\n]*\bTOKEN\b", scrubbed), \
        "something prints a token-shaped variable"


def test_publish_demands_a_token_file_that_only_the_owner_can_read():
    text = PUBLISH.read_text(encoding="utf-8")
    assert "600|400" in text, "a world-readable token file must be refused"


# ---- what it refuses ---------------------------------------------------------------------------------


@pytest.fixture
def sandbox(tmp_path):
    """A bare repo and a working copy, so nothing here can ever reach the real remote."""
    remote = tmp_path / "remote.git"
    work = tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    subprocess.run(["git", "init", "-q", str(work)], check=True)
    run = lambda *args: subprocess.run(args, cwd=work, check=True, capture_output=True)
    run("git", "config", "user.email", "x@y")
    run("git", "config", "user.name", "x")
    (work / "a.txt").write_text("one")
    run("git", "add", "-A")
    run("git", "commit", "-q", "-m", "one")
    run("git", "push", "-q", str(remote), "HEAD:main")
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=work, capture_output=True,
                          text=True).stdout.strip()
    (work / "a.txt").write_text("two")
    run("git", "commit", "-qam", "two")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=work, capture_output=True,
                          text=True).stdout.strip()
    token = tmp_path / "token"
    token.write_text("ghp_NOT_A_REAL_SECRET_abc123")
    token.chmod(0o600)
    return {"remote": remote, "work": work, "base": base, "head": head, "token": token}


def _publish(sandbox, *args, token=None, names=None):
    """Run publish.sh against the sandbox.

    `names` is the private-names list the script checks the candidate against before pushing. A real one
    is given by default - NOT the opt-out - so these tests exercise the check rather than skipping it.
    Pass a list containing a name that IS in the candidate to prove the publish is refused.
    """
    listing = names if names is not None else sandbox["work"].parent / "no-such-names.txt"
    if names is None:
        listing.write_text("# nobody to block in this sandbox\nNobodyNamedThis\n")
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin", "HOME": str(sandbox["work"].parent),
           "PUBLISH_DIR": str(sandbox["work"]), "PUBLISH_REMOTE": str(sandbox["remote"]),
           "PRIVATE_NAMES_FILE": str(listing),
           "PYTHON_BIN": sys.executable,
           "GH_PUBLISH_TOKEN_FILE": str(token or sandbox["token"])}
    return subprocess.run(["bash", str(PUBLISH), *args], capture_output=True, text=True, env=env)


def _remote_head(sandbox):
    out = subprocess.run(["git", "ls-remote", str(sandbox["remote"]), "refs/heads/main"],
                         capture_output=True, text=True).stdout
    return out.split()[0] if out.strip() else ""


def test_it_refuses_unless_the_person_asked_for_a_publish(sandbox):
    """THE GATE. Everything else here is a safety net; this is the rule."""
    done = _publish(sandbox, "--sha", sandbox["head"], "--lease", sandbox["base"])
    assert done.returncode != 0
    assert "has not said" in done.stderr
    assert _remote_head(sandbox) == sandbox["base"], "it pushed anyway"


def test_it_refuses_a_lease_that_is_not_what_is_live(sandbox):
    done = _publish(sandbox, "--sha", sandbox["head"], "--lease", "0" * 40, "--i-said-publish")
    assert done.returncode != 0
    assert "NOTHING WAS PUSHED" in done.stderr
    assert _remote_head(sandbox) == sandbox["base"]


def test_it_refuses_a_candidate_that_is_not_the_one_reported(sandbox):
    done = _publish(sandbox, "--sha", "1" * 40, "--lease", sandbox["base"], "--i-said-publish")
    assert done.returncode != 0
    assert "not the one that was reported" in done.stderr
    assert _remote_head(sandbox) == sandbox["base"]


def test_it_refuses_when_the_token_file_is_missing(sandbox, tmp_path):
    done = _publish(sandbox, "--sha", sandbox["head"], "--lease", sandbox["base"], "--i-said-publish",
                    token=tmp_path / "nowhere")
    assert done.returncode != 0
    assert "no token file" in done.stderr
    assert _remote_head(sandbox) == sandbox["base"]


def test_it_refuses_a_token_file_anyone_can_read(sandbox):
    sandbox["token"].chmod(0o644)
    done = _publish(sandbox, "--sha", sandbox["head"], "--lease", sandbox["base"], "--i-said-publish")
    assert done.returncode != 0 and "must be 600 or 400" in done.stderr
    assert _remote_head(sandbox) == sandbox["base"]


def test_it_publishes_and_says_whether_the_remote_matches(sandbox):
    done = _publish(sandbox, "--sha", sandbox["head"], "--lease", sandbox["base"], "--i-said-publish")
    assert done.returncode == 0, done.stderr
    assert "PASS" in done.stdout
    assert sandbox["head"] in done.stdout, "it does not print the remote sha after pushing"
    assert _remote_head(sandbox) == sandbox["head"]


def test_the_token_never_appears_in_anything_it_prints(sandbox):
    secret = sandbox["token"].read_text()
    done = _publish(sandbox, "--sha", sandbox["head"], "--lease", sandbox["base"], "--i-said-publish")
    assert secret not in done.stdout and secret not in done.stderr
    # ...and not even a fragment of it
    assert "NOT_A_REAL_SECRET" not in (done.stdout + done.stderr)


# ---- the deploy script ---------------------------------------------------------------------------------


def test_deploy_stops_at_the_two_gates_and_never_charges_anybody():
    """Not run here - there is no VPS on this machine - so its SHAPE is what is checked."""
    text = DEPLOY.read_text(encoding="utf-8")
    assert "browser_check_payments" in text and "deliberately does NOT run" in text, \
        "the payment check must be named and refused, not merely absent - absence is not a decision"
    # The hardening gate now RESTORES the tree before giving up, because leaving new files in front
    # of an old process is the outage state - so the message moved into restore_and_fail().
    assert text.count("app.hardening is not happy") == 1
    assert "restore_and_fail" in text
    assert "the smoke check FAILED" in text
    for required in ("git fetch origin", 'git reset --hard "$TARGET"',
                     "uv pip install -r requirements.txt",
                     "-m app.hardening", "systemctl restart", "is-active", "smoke_check.py",
                     "--chromium --expect-payments"):
        assert required in text, f"the deploy is missing: {required}"
    # origin/main is still the default target, so a deploy with no argument behaves as it always did.
    assert 'TARGET="${1:-origin/main}"' in text
    assert "PASS:" in text and "FAIL:" in text
    # SKIP IS NOT A FAILURE. The smoke check's exit code already says so - 1 only when something failed -
    # and the deploy must read it that way rather than counting words in the output, because the browser
    # click skips on a machine with no browser Playwright can start.
    assert "skip" in text.lower(), "the deploy must say what a skip line means"
    assert "EXIT CODE, NOT WORD-COUNTING" in text


def test_deploy_refuses_a_machine_that_is_not_the_vps():
    done = subprocess.run(["bash", str(DEPLOY)], capture_output=True, text=True,
                          env={"PATH": "/usr/bin:/bin", "APP_DIR": "/nonexistent-on-purpose"})
    assert done.returncode != 0 and "no /nonexistent-on-purpose" in done.stderr


def test_publish_refuses_a_candidate_that_names_somebody_private(sandbox, tmp_path):
    """THE WHOLE POINT OF THE CHECK. A real reader's given name and rashi were published in two code
    comments and sat there for weeks; nothing in this script was looking for them."""
    (sandbox["work"] / "leak.py").write_text("# a note about Meera, who is real\n")
    subprocess.run(["git", "add", "-A"], cwd=sandbox["work"], check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "leak"], cwd=sandbox["work"], check=True,
                   capture_output=True)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=sandbox["work"], capture_output=True,
                          text=True).stdout.strip()
    listing = tmp_path / "private-names.txt"
    listing.write_text("Meera\n")

    result = _publish(sandbox, "--i-said-publish", "--sha", head, "--lease", sandbox["base"],
                      names=listing)
    assert result.returncode != 0
    assert "private list" in (result.stdout + result.stderr)
    # and the remote must be untouched
    assert _remote_head(sandbox) == sandbox["base"], "the push happened despite the refusal"


# ---------------------------------------------------------------------------
# THE DEPLOY SCRIPT'S ORDER, which was paid for with a nine-and-a-half-hour outage on 30 November.
# A deploy was composed by hand with the content load between `git reset --hard` and the restart; two
# content files were refused, the && chain stopped, and the process held old code while Jinja read the
# new templates off disk. Every HTML page returned 500; /api/cities answered 200 throughout.
# ---------------------------------------------------------------------------

def _deploy_source() -> str:
    from pathlib import Path

    return (Path(__file__).resolve().parents[1] / "scripts" / "deploy.sh").read_text(encoding="utf-8")


def test_the_pages_are_fetched_after_the_restart_and_before_anything_else():
    """`is-active` cannot see the failure this exists for: the unit was active for all nine and a
    half hours. Fetching a page can."""
    source = _deploy_source()
    restart = source.index("systemctl restart")
    check = source.index("check_pages()")
    content = source.index("rashifal_handwritten.py load")
    assert restart < check < content, "the page check must sit between the restart and the content load"
    # Three different templates, and deliberately no JSON endpoint - /api/cities answered 200
    # throughout the outage and would have made a dead site look healthy.
    assert 'PAGES="/ /horoscope /birth-chart"' in source
    assert "/api/cities" not in source.split("check_pages()")[1][:400]


def test_a_failure_after_the_files_move_puts_them_back():
    """The half-state is the whole problem. "The old process is still serving" is only safe while the
    files still match it - once they have moved, the process holds old code against new templates."""
    source = _deploy_source()
    assert "restore_and_fail" in source
    reset = source.index('git reset --hard "$TARGET"')
    for step in ("uv pip install -r requirements.txt", "-m app.hardening"):
        at = source.index(step, reset)
        # Each of these runs after the reset, so each must restore rather than merely fail.
        tail = source[at:at + 400]
        assert "restore_and_fail" in tail, f"{step} can fail without putting the files back"


def test_the_steps_after_the_site_is_confirmed_cannot_gate_each_other():
    """A duplicated sentence in a horoscope must never again leave the service unrestarted. Content,
    units, timers and smoke all run whatever the step before them did."""
    source = _deploy_source()
    tail = source[source.index("nothing may take the site down"):]
    # THE UNIT STEPS ARE NOW ONE CALL. They were three lines here - cp, daemon-reload, enable - and
    # each needed its own sudo, which is what stalled an astro-run deploy. They moved into as_root /
    # deploy/astrology-deploy-root, so this file now asserts the call and tests/test_systemd_units.py
    # asserts what the call does and that its timer list matches the helper's.
    for step in ("rashifal_handwritten.py load", "as_root install-units"):
        assert step in tail, step
    for forbidden in ("&& as_root", "as_root install-units &&"):
        assert forbidden not in tail, f"a late step is gated on another: {forbidden}"
    # Each prints a NOTE and carries on rather than stopping the deploy.
    assert tail.count("NOTE:") >= 2, tail.count("NOTE:")


def test_an_unknown_sha_is_refused_before_the_files_move():
    source = _deploy_source()
    verify = source.index("git cat-file -e")
    reset = source.index('git reset --hard "$TARGET"')
    assert verify < reset, "the sha must be verified before the tree is moved"
    assert "NOTHING HAS CHANGED" in source


def test_the_rollback_reverts_code_and_templates_together():
    """Reverting one half is what caused the outage, so the rollback is one reset of the whole tree
    followed by a restart - never a template revert or a code revert on its own."""
    source = _deploy_source()
    rollback = source[source.index("ROLLING BACK"):]
    assert 'git reset --hard "$BEFORE"' in rollback
    # as_root restart, not a bare `systemctl restart`: the root half of the deploy moved behind one
    # reviewed helper so the astro-run form stops waiting for a password nobody types. What this
    # test cares about is unchanged - the rollback restarts the service.
    assert "as_root restart" in rollback
    assert "check_pages" in rollback, "a rollback that is not re-checked is a hope"
