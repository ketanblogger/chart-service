#!/usr/bin/env bash
# Deploy on the VPS, in one line, with the same commands the runbook has always listed.
#
#   sudo -u astro bash /srv/astrology/scripts/deploy.sh                 # whatever was published last
#   sudo -u astro bash /srv/astrology/scripts/deploy.sh <candidate-sha> # that exact candidate
#
# It STOPS at the first thing that goes wrong and says FAIL. The two gates it will not go past are
# `app.hardening` and the smoke check: a service that restarted is not a service that works, and the
# difference between those two has been the whole point of the smoke check since it was written.
#
# It deliberately does NOT run scripts/browser_check_payments.py. That drives a real checkout, and with
# live keys a real charge - it is a build-time gate and never belongs on this machine.
#
# ---------------------------------------------------------------------------------------------------
# THE ORDER BELOW IS NOT A STYLE CHOICE. It was paid for on 30 November 2026.
#
# A deploy was composed by hand as one && chain with the rashifal content load sitting between
# `git reset --hard` and the restart. Two of thirty-six content files were refused for sharing an
# eight-word run with a stored reading - a content check doing its job - so the loader exited
# non-zero and the chain stopped before the restart. The files on disk were the new candidate and the
# process was still running the old code. Python holds its imported modules in memory while Jinja
# reads templates from disk on every render, so every page that renders a template returned 500 for
# NINE AND A HALF HOURS while /api/cities answered 200 the whole time.
#
# So, in this script:
#   * nothing that can fail sits between moving the files and restarting - the dependency install and
#     app.hardening both run BEFORE the reset is acted on by a restart, and both leave the old process
#     serving if they fail;
#   * the pages are FETCHED after the restart, and if they do not answer this rolls itself back,
#     because a rollback has to revert code and templates together and reverting one half is what
#     caused the outage;
#   * everything after the site is confirmed serving - content, units, timers, smoke - runs whatever
#     the step before it did. A duplicated sentence in a horoscope must never again be able to leave
#     the service unrestarted.
# ---------------------------------------------------------------------------------------------------
set -uo pipefail

APP_DIR="${APP_DIR:-/srv/astrology}"
SERVICE="${SERVICE:-astrology}"
SERVICE_USER="${SERVICE_USER:-astro}"
ROOT_HELPER="${ROOT_HELPER:-/usr/local/sbin/astrology-deploy-root}"

# AS ROOT, DO IT DIRECTLY; AS astro, GO THROUGH THE HELPER. Running the whole script with `sudo bash`
# needs no rule at all, which is how it has actually been deployed; the astro form is the documented
# one and the one a timer would use, and that is the form that kept stopping for a password.
as_root() {
  if [ "$(id -u)" = 0 ]; then
    case "$1" in
      restart)       systemctl restart "$SERVICE" ;;
      install-units) cp "$APP_DIR"/deploy/systemd/*.service "$APP_DIR"/deploy/systemd/*.timer /etc/systemd/system/ \
                       && systemctl daemon-reload \
                       && systemctl enable --now alerts.timer nightly-suite.timer delivery-reminder.timer \
                            uptime-check.timer rashifal-day-ahead.timer rashifal-day-ahead-final.timer ;;
      *)             return 64 ;;
    esac
  elif [ -x "$ROOT_HELPER" ]; then
    sudo -n "$ROOT_HELPER" "$1"
  else
    printf '%s is not installed.\n' "$ROOT_HELPER" >&2
    printf 'Install it once, as root:\n' >&2
    printf '  install -m 0755 -o root -g root %s/deploy/astrology-deploy-root %s\n' "$APP_DIR" "$ROOT_HELPER" >&2
    printf '  install -m 0440 -o root -g root %s/deploy/sudoers.d/astrology-deploy /etc/sudoers.d/astrology-deploy\n' "$APP_DIR" >&2
    printf '  visudo -c\n' >&2
    return 1
  fi
}
SITE="${SITE:-https://rashikundli.com}"
WAIT_SECONDS="${WAIT_SECONDS:-15}"

step() { printf '\n== %s\n' "$1"; }
fail() { printf '\nFAIL: %s\n' "$1" >&2; exit 1; }

cd "$APP_DIR" || fail "no $APP_DIR on this machine"

step "what is here now"
BEFORE="$(git rev-parse HEAD 2>/dev/null || echo unknown)"
printf 'currently deployed: %s\n' "$BEFORE"

step "fetch and reset"
# `reset --hard`, never `git pull`: every publication is a new unrelated root commit, so there is nothing
# to fast-forward. Safe because var/ and .env are untracked.
git fetch origin || fail "could not fetch - is the network up?"

# A NAMED SHA IS CHECKED BEFORE ANYTHING MOVES. Deploying "whatever is on origin/main" is right when
# one person publishes and immediately deploys; it is wrong the moment a second candidate is pushed
# while the first is being deployed, and it gives nobody a way to say "put back exactly that one".
# An unknown sha fails here, with the old code still serving.
TARGET="${1:-origin/main}"
if [ "$TARGET" != "origin/main" ]; then
  case "$TARGET" in
    *[!0-9a-f]*) fail "'$TARGET' is not a sha - give the 40 characters scripts/publish.sh reported" ;;
  esac
  git cat-file -e "${TARGET}^{commit}" 2>/dev/null \
    || fail "$TARGET is not a commit on this box after fetching. NOTHING HAS CHANGED - check the sha."
fi
git reset --hard "$TARGET" --quiet || fail "could not reset to $TARGET"
AFTER="$(git rev-parse HEAD)"
printf 'now deployed: %s\n' "$AFTER"
if [ "$BEFORE" = "$AFTER" ]; then
  printf 'NOTE: the sha did not change. Either nothing was published, or this is a re-run.\n'
fi

# PUT THE FILES BACK IF WE CANNOT GO ON. These two steps run after the reset, because both of them
# check the NEW tree - the dependency list and the configuration are the candidate's own. But "the
# old process is still serving" is NOT a safe state once the files have moved: the process holds old
# code while Jinja reads the new templates off disk, which is precisely the nine-and-a-half-hour
# outage. So a failure here restores the tree before it gives up. An earlier version of this script
# said "NOTHING WAS RESTARTED" and left exactly that half-state behind.
restore_and_fail() {
  printf '\n!! %s\n' "$1" >&2
  if [ "$BEFORE" != "unknown" ] && [ "$BEFORE" != "$AFTER" ]; then
    printf 'putting the files back to %s so the running process matches them again\n' "$BEFORE" >&2
    git reset --hard "$BEFORE" --quiet \
      || fail "could not restore $BEFORE. The tree is at $AFTER and the process is older than it -
       every page that renders a template will return 500. Fix this by hand, now."
    printf 'restored. The site is serving the code it was serving before this ran.\n' >&2
  fi
  fail "$1"
}

step "dependencies"
# FINDING uv, WHICH THIS SCRIPT LOOKED FOR IN THE ONE PLACE IT CANNOT BE. The line here was
# `.venv/bin/uv pip install -r requirements.txt`, and .venv/bin/uv has never existed on this box:
# the venv is CREATED BY uv (deploy/README-DEPLOY.md: `uv venv --python 3.11 .venv`), and a
# uv-created venv contains neither uv nor pip. So the dependency step failed on every deploy run as
# astro, and because it is wrapped in restore_and_fail the whole deploy then put the old tree back -
# which is exactly the "it failed again tonight" of 3 December, three nights running.
#
# --python IS REQUIRED, not optional: uv invoked from outside the venv installs into whatever it
# considers active, which as root is not this venv. The README's own line passes it; this one did not.
UV="${UV:-}"
for candidate in "$APP_DIR/.venv/bin/uv" "$(command -v uv 2>/dev/null || true)" \
                 "$HOME/.local/bin/uv" "/home/$SERVICE_USER/.local/bin/uv" \
                 /usr/local/bin/uv /usr/bin/uv; do
  if [ -n "$candidate" ] && [ -x "$candidate" ]; then UV="$candidate"; break; fi
done
[ -n "$UV" ] || restore_and_fail "no uv binary found. Looked in: $APP_DIR/.venv/bin/uv, \$PATH,
       \$HOME/.local/bin/uv, /home/$SERVICE_USER/.local/bin/uv, /usr/local/bin/uv, /usr/bin/uv.
       Install it (curl -LsSf https://astral.sh/uv/install.sh | sh) or run this with UV=/path/to/uv.
       Nothing was restarted and the files have been put back."
printf 'using uv at %s\n' "$UV"
"$UV" pip install --python .venv/bin/python -r requirements.txt \
  || restore_and_fail "uv pip install failed (uv: $UV)"

step "configuration check (app.hardening)"
if ! .venv/bin/python -m app.hardening; then
  restore_and_fail "app.hardening is not happy. Nothing was restarted and the files have been put
       back, so the site is unchanged - read what it listed and fix it first.
       MAIL_TEST_MODE is the one that matters most: with it on, anyone who can read the journal can sign
       in as anyone."
fi

step "restart"
# sudo -n, NOT sudo. The restart needs root while everything else runs as astro, and a bare `sudo`
# under a non-interactive deploy does not "ask or fail loudly" - with no tty it waits, and from cron
# or a timer it hangs until something kills it, with the new files already on disk and the old
# process still serving them. -n refuses immediately and says what to install.
as_root restart || fail "could not restart $SERVICE without a password.
       Install the one-time sudoers rule, as root:
         install -m 0440 -o root -g root $APP_DIR/deploy/sudoers.d/astrology-deploy /etc/sudoers.d/astrology-deploy
         visudo -c
       Until then run the whole deploy as root (sudo bash $APP_DIR/scripts/deploy.sh) - the files are
       already in place, so a plain restart finishes it."
printf 'waiting %ss for it to come up...\n' "$WAIT_SECONDS"
sleep "$WAIT_SECONDS"

if ! systemctl is-active --quiet "$SERVICE"; then
  printf '\n--- the last 40 journal lines ---\n'
  journalctl -u "$SERVICE" -n 40 --no-pager || true
  fail "$SERVICE is not active after the restart"
fi
printf '%s is active\n' "$SERVICE"

step "do the pages actually answer?"
# ACTIVE IS NOT SERVING. On 30 November the unit was active the whole time and every HTML page
# returned 500, because the process held old code and read new templates off disk. `is-active` cannot
# see that; fetching a page can. These three exercise different templates and different stores, and
# there is deliberately no JSON endpoint among them - /api/cities answered 200 throughout that outage
# and would have made a dead site look healthy.
PAGES="/ /horoscope /birth-chart"
check_pages() {
  local bad=0 path code
  for path in $PAGES; do
    code="$(curl -sS -o /dev/null -m 20 -w '%{http_code}' "$SITE$path" 2>/dev/null || echo 000)"
    printf '  %-16s %s\n' "$path" "$code"
    case "$code" in 2*|3*) ;; *) bad=$((bad + 1)) ;; esac
  done
  return "$bad"
}

if ! check_pages; then
  printf '\n!! THE PAGES DO NOT ANSWER AT %s. ROLLING BACK TO %s\n' "$AFTER" "$BEFORE" >&2
  if [ "$BEFORE" = "unknown" ]; then
    printf '\n--- the last 40 journal lines ---\n'
    journalctl -u "$SERVICE" -n 40 --no-pager || true
    fail "there is no previous sha to roll back to. The site is DOWN - read the journal above."
  fi
  # CODE AND TEMPLATES TOGETHER. Reverting one half is precisely what produced the outage this
  # rollback exists for, so it is one reset of the whole tree and then a restart.
  git reset --hard "$BEFORE" --quiet || fail "ROLLBACK FAILED to reset. The site is DOWN at $AFTER."
  .venv/bin/uv pip install -r requirements.txt >/dev/null 2>&1 || true
  as_root restart || fail "ROLLBACK restarted nothing. The site is DOWN."
  sleep "$WAIT_SECONDS"
  printf '\n--- the last 40 journal lines, from the FAILED candidate ---\n'
  journalctl -u "$SERVICE" -n 40 --no-pager || true
  if check_pages; then
    printf '\n=====================================\n'
    printf 'ROLLED BACK. %s is live again and the pages answer.\n' "$BEFORE"
    printf 'The candidate %s was NOT deployed. Read the journal above.\n' "$AFTER"
    printf '=====================================\n'
    exit 1
  fi
  fail "ROLLED BACK AND THE PAGES STILL DO NOT ANSWER. The site is DOWN at $BEFORE, which was
       serving before this ran - so this is not something the rollback can fix. Read the journal."
fi
printf 'the site serves at %s\n' "$AFTER"

# ---- past this line, nothing may take the site down ------------------------------------------------
# Each of these is allowed to fail. None of them gates another, and none of them can leave the service
# unrestarted, because the restart already happened and the pages were already confirmed.
step "content, units and timers - none of these can break the deploy now"

.venv/bin/python scripts/rashifal_handwritten.py load content/rashifal/*2027*.json \
  || printf 'NOTE: some content files were refused. Those pages keep their previous reading - nothing is blank.\n'

# A UNIT FILE NOBODY ENABLES IS A FEATURE THAT DOES NOT RUN, and on 4 December that cost a day of
# videos: the day-ahead generation existed in the application's own scheduler, which production keeps
# switched off, so nothing ever asked for tomorrow's reading. The timers the deploy owns are named in
# as_root above and in deploy/astrology-deploy-root; tests/test_systemd_units.py fails if those two
# lists disagree, and if a timer in deploy/systemd is in neither of them nor recorded as manual.
as_root install-units \
  || printf 'NOTE: units were not installed or a timer did not enable - check systemctl list-timers.\n'

step "smoke check against the live site"
# EXIT CODE, NOT WORD-COUNTING. smoke_check.py returns 1 only when something FAILED; a skip and a warning
# both leave it at 0, which is the distinction that matters here. A skip means a check could not be run -
# the browser click skips when this machine has no browser Playwright can start - and an environment gap
# is not a broken deploy. The skips are printed either way, so they are never silent.
if ! .venv/bin/python scripts/smoke_check.py "$SITE" --chromium --expect-payments; then
  fail "the smoke check FAILED against $SITE. The new code IS deployed and running - read the failures
       above and decide whether to fix forward or roll back (git reset --hard <previous sha> and restart;
       the previous sha was $BEFORE).
       Note: lines marked 'skip' are NOT failures - they are checks that could not run here."
fi

printf '\n=====================================\n'
printf 'PASS: %s is live and the smoke check reported no failures.\n' "$AFTER"
printf 'If it printed any "skip" lines, those are checks this machine could not run - read them, but\n'
printf 'they are not a failed deploy.\n' 
printf '=====================================\n'
