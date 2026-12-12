# Deploy runbook - fresh Ubuntu 22.04 / 24.04 VPS

Everything that needs the server or the domain is here, in order. Nothing in this file has been run against a real
VPS yet (there was no VPS or domain while it was written); the units were linted with `systemd-analyze verify`, the
smoke script was run against a local uvicorn, nginx could not be tested locally - run `sudo nginx -t` before reload.
Domain: **rashikundli.com** (English at `/`, Hindi under `/hi/`, Marathi under `/mr/` - one app, one certificate). **Minimum 2 GB RAM** / 1 vCPU. Printing the 30-60 page Kundali book is the heaviest thing the server does: about **400 MB and 2-3 s** of Chromium per report (measured; proportional set size, two render passes in one browser). **That 2-3 s is PRINT time, not the time to produce a report** - generating one is minutes of AI (see docs/API.md "How it is generated"), and the render slot is held only for the printing. Conflating the two is how you end up sizing this box for a problem it does not have.

Two measurements worth having before you tune anything here (both `taskset -c 0,1` on a dev box, pinned to two cores to model this VPS):

- **The render is not CPU-bound, so cores buy very little.** The 64-page book is 2.35-2.52 s on two pinned cores against 2.28-2.93 s on twelve - six times the cores for under 20%. The free chart sheet is 0.71 s against 0.62-0.65 s. Two *concurrent* book renders on two pinned cores cost about 28% each, not 2x, so raising `PDF_MAX_CONCURRENT` does not trade wall time away.
- **RSS is the binding constraint, at roughly 450-500 MB per additional concurrent render.** One book peaks at ~620 MB and two at once at ~1240 MB (summed VmRSS across the whole Chromium process tree, which double-counts shared pages - the 400 MB above is the same render as proportional set size). So the `600 MB + 450 MB x PDF_MAX_CONCURRENT` budget below is the number to size against, not the core count.

`PDF_MAX_CONCURRENT` (default 1) is enforced **machine-wide** by a file lock in `var/`, so more uvicorn workers do NOT mean more simultaneous renders - one book at a time whatever `--workers` says. Budget roughly `600 MB + 450 MB x PDF_MAX_CONCURRENT`; `python -m app.hardening` warns when this box cannot cover that, and fails production start if you also raised the limit above 1. A paid book waits its turn for that slot; the free chart PDF waits only `PDF_FREE_WAIT_SECONDS` (2) and then returns a 503, because it is the ungated route and a queued request holds a FastAPI threadpool thread. **On a 2 GB box add swap before anything else** - the first book render is where you would otherwise
meet the OOM killer:

```sh
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab      # survives a reboot
free -h                                                          # confirm it is there
```

Before you start, have the accounts and decisions in place: the Anthropic API key, the Razorpay keys (test
first), the AI model choice, the brand
and domain, legal entity details, and the **Swiss Ephemeris licence decision**.

## 0. NEVER `git push` FROM THIS REPOSITORY

**This working repository has no upstream by design, and it must never gain one.** `git remote -v` shows
an `origin` and the public repository at that URL is live - but it was not produced by pushing this tree.
It was built through a separate publication procedure, so the two histories are unrelated. Confirm it in
two commands: `git ls-remote origin` returns a HEAD that `git cat-file -e <that sha>` cannot find here.

A push from here is therefore rejected as unrelated histories. **The danger is not that command - it is
what a person does next when a push "won't go through", which is `--force`.** Forcing would replace the
public repository with this one's entire history, which is not what the public repository is supposed to
contain, and it cannot be undone by deleting anything afterwards.

**Publishing new work is a re-clone through that procedure, never a push.** The procedure, and the list
of what it holds back and why, are in the launch checklist in the private working copy - deliberately not
in this tree, so whoever publishes needs the private repository to do it.

If you are reading this because a push was rejected: that rejection is the guard working. Stop.

## 1. DNS

| Record | Name | Value |
|---|---|---|
| A | `rashikundli.com` | VPS IPv4 |
| AAAA | `rashikundli.com` | VPS IPv6 (only if the VPS has one) |
| CNAME (or A) | `www` | `rashikundli.com` (nginx redirects www to the apex; `BASE_URL` is the apex) |

Wait until `dig +short rashikundli.com` shows the VPS address before step 7 - certbot fails without it, and
a failed certificate is what strands a first deploy. Check `www` too if you added it to the certificate.

## 2. System packages, user, firewall

```sh
sudo apt update && sudo apt -y upgrade
sudo apt -y install nginx certbot python3-certbot-nginx sqlite3 git curl ufw
sudo adduser --system --group --home /home/astro --shell /bin/bash astro
sudo mkdir -p /srv/astrology && sudo chown astro:astro /srv/astrology
sudo ufw allow OpenSSH && sudo ufw allow "Nginx Full" && sudo ufw --force enable     # 22, 80, 443 only
sudo timedatectl set-timezone Asia/Kolkata                                           # log times; the app itself is timezone-safe
```

## 3. Code, Python 3.11, dependencies

Python 3.11 because `pyswisseph` ships prebuilt wheels for it (no compiler needed). `uv` downloads its own 3.11.

```sh
sudo -iu astro
curl -LsSf https://astral.sh/uv/install.sh | sh && source ~/.local/bin/env
git clone https://github.com/ketanblogger/chart-service /srv/astrology && cd /srv/astrology
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements.txt
mkdir -p var && chmod 750 var
exit
```

## 4. Headless Chromium for the PDFs

The browser goes inside the project (`PLAYWRIGHT_BROWSERS_PATH`, same value as in `.env`); its system libraries need root.

```sh
sudo PLAYWRIGHT_BROWSERS_PATH=/srv/astrology/.playwright /srv/astrology/.venv/bin/playwright install --with-deps chromium-headless-shell
sudo chown -R astro:astro /srv/astrology/.playwright
```

No system fonts are needed: Noto Sans + Noto Sans Devanagari are bundled in `app/pdf/fonts`.

## 5. Configuration

```sh
sudo -u astro cp /srv/astrology/deploy/env.production.example /srv/astrology/.env
sudo -u astro chmod 600 /srv/astrology/.env
sudo -u astro nano /srv/astrology/.env
```

`BASE_URL=https://rashikundli.com`, `SITE_NAME=RashiKundli` and the models are pre-filled. Fill in: `SESSION_SECRET`, the
`LEGAL_*` / `SUPPORT_*` lines, `ANTHROPIC_API_KEY`, the three `RAZORPAY_*` values (`TRUST_PROXY=1` is already set). Leave
`PDF_CHROMIUM_LD_LIBRARY_PATH=` empty. Never add `REPORTS_UNLOCKED`. Then:

```sh
cd /srv/astrology && sudo -u astro .venv/bin/python -m app.hardening      # must print no FATAL line
sudo -u astro .venv/bin/python -m pytest -q -m "not browser"              # optional: the suite on the server
sudo -u astro .venv/bin/python scripts/pdf_sample.py                      # must end with "fallback fonts: none"
```

## 6. Services

```sh
sudo cp /srv/astrology/deploy/systemd/astrology.service /srv/astrology/deploy/systemd/rashifal-refresh.* /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now astrology
sudo systemctl enable --now rashifal-refresh.timer
systemctl status astrology --no-pager ; curl -s localhost:8000/health/ready
```

If `astrology` fails at once, `journalctl -u astrology -n 30` shows the config check's reason (that is the intended
behaviour with `APP_ENV=production`). Logs go to journald: `journalctl -u astrology -f`; cap them with
`SystemMaxUse=500M` in `/etc/systemd/journald.conf` (`sudo systemctl restart systemd-journald`). nginx logs are
rotated by the distro's logrotate.

First rashifal content (60 billed AI calls - see the cost estimate first):

```sh
sudo -u astro .venv/bin/python scripts/rashifal_refresh.py --estimate
sudo -u astro .venv/bin/python scripts/rashifal_refresh.py --period all --force && sudo -u astro .venv/bin/python scripts/rashifal_check.py
```

Until then the 60 pages are live with the engine's transit facts (never empty), so deploy order does not matter.

## 7. HTTPS first, then nginx

**Order matters here and it is the one place a first deploy can strand you.** The shipped config has a 443
block naming `/etc/letsencrypt/live/rashikundli.com/...`, so `nginx -t` **fails until those files exist** - and
the webroot flow needs nginx already serving port 80, which it cannot do while `nginx -t` fails. On a fresh box
that is a circle. Break it with `--standalone`, which runs certbot's own listener for a few seconds:

```sh
sudo systemctl stop nginx                                     # certbot needs port 80 to itself
sudo certbot certonly --standalone -d rashikundli.com -d www.rashikundli.com \
    --agree-tos -m YOUR-EMAIL --no-eff-email
sudo ls /etc/letsencrypt/live/rashikundli.com/fullchain.pem   # must exist before you go on
```

DNS must already resolve to this box (step 1) or certbot fails - that is the check at the end of step 1.

Now install the site config, which can be tested because the certificates exist:

```sh
sudo cp /srv/astrology/deploy/nginx/astrology.conf /etc/nginx/sites-available/astrology      # already written for rashikundli.com
sudo ln -sf /etc/nginx/sites-available/astrology /etc/nginx/sites-enabled/astrology && sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl start nginx
```

**If this host was configured by hand before the shipped file carried a change, copying over it is the
point** - the file in the repository is the reviewed one. The blog image upload exception
(`location = /api/blog/images`, `client_max_body_size 3m`) was applied directly on the server on
23 Oct 2026 and is in the shipped config now; a `cp` that silently reverted it would put the 413 back.
`scripts/smoke_check.py` sends a 1.5 MB body to that route after every deploy and fails on a 413, so a
host that has drifted says so rather than waiting for the next upload to fail.

## 8. Certificate renewal

Renewal is automatic and uses **webroot**, which works from now on because nginx serves
`/.well-known/acme-challenge/` on port 80 (it is in the shipped config). Give it a reload hook so a renewed
certificate is actually picked up:

```sh
sudo mkdir -p /var/www/html
echo 'renew_hook = systemctl reload nginx' | sudo tee -a /etc/letsencrypt/cli.ini
sudo systemctl list-timers | grep certbot        # the timer certbot installed
sudo certbot renew --dry-run                     # proves the renewal path before it matters in 60 days
```

Do the dry run. A renewal that fails silently takes the site down 90 days from now, and that is a worse night
than this one.

## 8a. PRE-DEPLOY GATE: the payments browser check (run this BEFORE you deploy, every time)

```sh
cd /srv/astrology && .venv/bin/python scripts/browser_check_payments.py var/browser-check   # must EXIT 0
GST_INCLUSIVE=1 .venv/bin/python scripts/browser_check_payments.py var/browser-check        # and in the other mode
```

**This is the only end-to-end check of the flow that takes money**, and there are ZERO browser-marked tests in
the unit suite - so if it does not run, nothing covers the purchase path at all. Real Playwright, the real
`pay.js`, the real API, the real order page and a real PDF render; only Razorpay's REST API and the Checkout
script are mocked, inside the process. It buys every product on sale, end to end, and downloads each
deliverable. It is self-contained and offline and cannot touch production data or take a real payment.

**IT WENT DARK ONCE AND COST TWO DAYS OF CONSULTATION SALES.** A multi-step birth form landed and the script
still filled the fields directly, so it failed on a hidden input 30 seconds in and nobody ran it again. In that
window the consultation paywall shipped a button that sent no e-mail address, every purchase was refused 422
before Razorpay opened, and not one unit test went red - because the unit tests pass a hand-written form the
page never produced. On the run that fixed it, the script immediately found two more shipped defects that only
appear under inclusive pricing, and that Google Analytics had been posting fake page views to the LIVE property
on every run since the tag was added.

So: it is a gate, not a nicety. If it fails, do not deploy - and if it fails for a stale assertion rather than
a real defect, fix the assertion in the same sitting. Every hour it stays red is an hour with no coverage of
the code that charges people. Screenshots land in `var/browser-check` for the failing step.

**A GREEN RUN IN THE WRONG GST MODE PROVES NOTHING, so do not read one as approval of the prices.** The second
command above exists to show the breakdown is internally consistent in either mode, and that is all it shows.
Run with `GST_INCLUSIVE=0` against today's tax-inclusive prices, the check passes while printing
`₹59 + ₹10.62 GST = ₹69.62` - an 18% overcharge on every product - because the panel, the Pay button and
Razorpay all agree with each other on that number, and internal agreement is the only thing a browser can see.
It cannot know the catalogue's ₹59 was MEANT as a total. What actually guards the mode is three things, none of
them this check: the inclusive default in `app/payments/gst.py`, its refusal of an unrecognised value, and a
FATAL in `app/hardening.py` if an `.env` sets the mode to a no while the prices are inclusive.

## 9. Smoke check

```sh
cd /srv/astrology && sudo -u astro .venv/bin/python scripts/smoke_check.py https://rashikundli.com --chromium --expect-payments
```

Must end with `0 failure(s)`. It checks readiness, robots + all 249 sitemap URLs of the three language trees (200,
indexable, self-canonical, right `<html lang>`, hreflang in the page == sitemap), the 180 rashifal URLs, that old URLs
(`/janam-kundali`, `/rashifal/...?lang=`) 301 in one hop, the HTTP->HTTPS redirect, HSTS, the Secure cookie, CSP and other headers, the reference kundali from the
free API, that the paid report API answers 402, that `/order/*` is hidden, the payments switch and webhook secret,
static caching, gzip, placeholders left on the policy pages, and a local Marathi PDF ("fallback fonts: none").

## 10. Razorpay webhook + the end-to-end purchase ("done when")

1. Razorpay dashboard > Account & Settings > Webhooks > Add: `https://rashikundli.com/api/payments/webhook`, secret =
   `RAZORPAY_WEBHOOK_SECRET`, events `payment.captured`, `order.paid`, `payment.failed`, `refund.processed`
   (details: `docs/PAYMENTS.md`). FOUR events since 2026-09-29 - `refund.processed` was already subscribed on the
   live webhook and was being silently ignored, so a refund left no trace in our data at all.
> **Read this before the live-key run.** The first order paid with LIVE Razorpay keys starts the **Swiss
> Ephemeris licence clock**: `app/payments/first_sale.py` logs `*** FIRST LIVE SALE ***` at CRITICAL, writes
> `var/first_live_sale.json` and records it in the database, and the professional licence must be bought
> **within 7 days** of that moment (https://www.astro.com/swisseph/swephprice_e.htm). It fires once and cannot
> be reset, and **your own test purchase counts** - it is a real payment with real keys. Do the test-key pass
> first, and only switch to live keys when you are ready for that week to start.
> Check it any time with `sudo -u astro .venv/bin/python scripts/first_sale_status.py`.

2. On a phone, open `https://rashikundli.com/mr/` > the kundali page (English: `/birth-chart`), create a kundali, buy the
   **₹49 simple report** - the cheapest real charge, and the kundali page now offers ₹49 and ₹249 side by side, so
   press the right one. Do the whole sequence with **test** keys and the test card / `success@razorpay` first; then
   swap `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` (and the webhook secret, if the Live webhook has its own) in
   `/srv/astrology/.env`, `sudo systemctl restart astrology`, and repeat once with a real ₹49.
   Keep the browser console open on a
   desktop run: **no Content-Security-Policy errors may appear while Razorpay's window is open**. If one does, set
   `CSP_MODE=report-only`, restart, note the blocked host, add it to `_CSP` in `app/hardening.py`, switch back.
3. Expect: "preparing your report" -> Download PDF -> the PDF opens with correct Marathi -> the `/order/...` link works
   in a private window.
4. Pay again and close the tab right after paying: within a minute `scripts/fulfil_order.py --list` is empty and the
   journal shows `PAID via webhook`.
5. On `/ai-astrologer`, after the 2 free questions, buy the ₹99 consultation: "10 questions left" at once, and within
   3-5 minutes the included Kundali PDF appears above the chat and on the same `/order/...` page (the ₹99 pack
   bundles the simple report, so it is promised the shorter wait; the ₹299 tier promises 5-10).
6. Refund the live test payments in the Razorpay dashboard.

## 11. Google Search Console

1. https://search.google.com/search-console > Add property > **Domain** property for `rashikundli.com` > add the TXT
   record it shows to DNS > Verify.
2. Sitemaps > submit `https://rashikundli.com/sitemap.xml` (one sitemap for all three language trees, hreflang en / hi / mr + x-default).
3. URL inspection > Request indexing for `/`, `/hi/`, `/mr/`, `/birth-chart`, `/horoscope`, `/hi/rashifal`,
   `/mr/rashi-bhavishya` and two or three daily rashifal pages per language. After a week check Pages > "Why pages aren't indexed" and International targeting / hreflang errors.
4. Optional: Bing Webmaster Tools can import the property from Search Console.

## 12. Backups

```sh
sudo -u astro crontab -e      # add:
17 2 * * * /srv/astrology/deploy/backup.sh >> /srv/astrology/var/backup.log 2>&1
```

`deploy/backup.sh` snapshots `var/app.db` with `sqlite3 .backup` (safe while the app writes) and tars `var/reports`,
keeping 14 days in `var/backups`. **Copy them off the server** (rclone / rsync line at the end of the script).
Restore: stop the service, `gunzip -c app-....db.gz > var/app.db`, untar reports into `var/`, start the service.
Also keep a copy of `.env` somewhere safe - losing `SESSION_SECRET` logs every customer out of their paid balance
(purchased reports stay reachable through their `/order/<token>` links).

## 12a. Admin dashboard cron (the alerts, the 9:00 digest and the month-end accounts)

**Nothing in the app schedules these.** The dashboard at `/admin` is live as soon as the service is, but no
alert e-mail, no daily digest and no month-end message is sent until cron calls the module - there is
deliberately no background scheduler inside the web process. Three lines:

```sh
sudo -u astro crontab -e      # add:
*/5 * * * *  cd /srv/astrology && .venv/bin/python -m app.admin.alerts            # the nine alert rules
0 9   * * *  cd /srv/astrology && .venv/bin/python -m app.admin.alerts --digest   # yesterday, 9:00 IST
0 9 1 * *    cd /srv/astrology && .venv/bin/python -m app.admin.accounting --email  # last month's GST records
```

The box's timezone must be IST for the last two lines to mean 9 a.m. locally - `timedatectl` on the
production server says it is.

The third line reports **the month that just ended** and goes to `ADMIN_EMAILS` (not `ALERT_EMAIL_TO`: the
allowlist is who may open the page it links to). It links to `/admin/accounting?month=YYYY-MM` and attaches
nothing - the spreadsheet names every customer of the month, so it stays behind the sign-in. Like the digest
it is deduplicated per month in `admin_alerts_sent`, so a double fire cannot send twice, and `--dry-run`
prints it without sending or recording it. `docs/PAYMENTS.md` ("Month-end") describes the page itself. Five minutes is cheap (a handful of indexed SQLite reads) and the alert deduplication is
what keeps the mailbox quiet: running it more often does not send more e-mail, it only shortens the delay on
the first one.

Both need Resend configured (`RESEND_API_KEY`, `EMAIL_FROM`) and `ALERT_EMAIL_TO`, which falls back to the
support address. Check it once with `--dry-run`, which prints what it would send and sends nothing.

`ADMIN_PASSWORD` must be set or `/admin` answers 401 to everyone, including you - the startup check in
`app/hardening.py` warns about this, so read the service log after the first deploy.

## 12b. Before a deploy, and nightly

```sh
scripts/pre_deploy.sh                      # ~5 min: six suites + one test, then LIVE smoke check
```

The gate. Six suites chosen for what a deploy can break - publication safety, the URL registry,
dated months, the rendered pages and their language signals, reachability, the sitemap and
hreflang - plus the single test that proves a page view never reaches the AI layer (20s on its own;
its suite is 291s, and a regression there spends money per page view). Then `smoke_check.py`
against the live site **before** the deploy line is written.

Deliberately left to the nightly run: `test_rashifal_sections.py` (716s) and the rest of
`test_rashifal_web.py`.
That last part is not optional: the check is code in this repo, so a change to the URL shape can
leave it asserting the old world, and then it fails a deploy that was correct. That has happened
once, printing `FAIL: all 36 permanent year pages are in the sitemap (12)` when 12 was right.

It knows about the tests that fail today for recorded reasons (`KNOWN_FAILURES` in the script) and
is quiet about them, because a gate that is always red is a gate everyone learns to skip. It fails
on a new failure, on a known failure that has started passing (so the list cannot quietly become
permanent), on a known-failure entry whose suite the gate does not actually run, and on a run that
produced no summary line at all - a killed or crashed run is not a pass.

The WHOLE suite runs nightly instead, because it takes over fifty minutes:

```sh
sudo cp deploy/systemd/nightly-suite.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now nightly-suite.timer
```

### The delivery reminder (enabled 30 Nov 2026)

One e-mail, ever, to somebody who paid for a report and never opened it. The once-only stamp is
written before the send, inside the database, so a repeated or overlapping run cannot write to the
same person twice. Read what it WOULD send before enabling it, with
`scripts/reminder_preview.py`, which has no mailer import and cannot send anything.

```sh
sudo cp deploy/systemd/delivery-reminder.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now delivery-reminder.timer
systemctl list-timers delivery-reminder.timer
systemctl list-timers nightly-suite.timer           # 02:40 IST, +/- 10 min
sudo -u astro cat /srv/astrology/var/nightly-suite.log
```

It runs at idle CPU and IO priority with `Nice=19`, so three hours of tests beside a live site never
beat a reader's page render, and with `APP_DB` pointed at a scratch file so it cannot touch the
serving database. Exit 1 means real failures, exit 2 means the run did not finish - which is a
different and worse thing, and the script says which.

## 13. Updates and rollback

```sh
cd /srv/astrology
sudo -u astro git fetch --tags && sudo -u astro git status                   # must be clean
sudo -u astro git pull --ff-only
sudo -u astro ~astro/.local/bin/uv pip install --python .venv/bin/python -r requirements.txt
sudo -u astro .venv/bin/python -m app.hardening && sudo systemctl restart astrology
sudo -u astro .venv/bin/python scripts/smoke_check.py https://rashikundli.com --expect-payments
```

A restart never loses a paid order: report jobs interrupted by it are resumed at startup. Static files get a new
`?v=` hash automatically. If Playwright was upgraded in `requirements.txt`, repeat step 4.

### CHECK THE PAGES AFTER THE RESTART, BEFORE YOU WALK AWAY

The restart is not the end of the deploy; the first successful page load is. Run this immediately
after, and read it:

```sh
for p in / /horoscope /birth-chart; do
  printf '%-14s %s\n' "$p" "$(curl -sS -o /dev/null -w '%{http_code}' "https://rashikundli.com$p")"
done
```

If any of them is not 200, STOP and look at the journal before touching anything else:

```sh
journalctl -u astrology -n 50 --no-pager
```

Do not roll back on a hunch. A rollback has to revert the code AND the templates together, because
reverting one half is what produces the failure described below.

`uptime-check.timer` does this every five minutes on its own once installed, and fails the unit on
the second consecutive bad check so `failed_timers()` reports it. That is the safety net, not the
plan: a human who just restarted the service is the fastest detector available, and ten minutes of
500s is ten minutes nobody needs to serve.

### NOTHING THAT CAN FAIL GOES BETWEEN MOVING THE FILES AND RESTARTING

The sequence above puts `git pull` and `systemctl restart astrology` next to each other on purpose.
Keep it that way in any line you compose by hand, because of what sits in between:

**Python holds its imported modules in memory; Jinja reads templates from disk on every render.** So
between the moment the files move and the moment the service restarts, the running process is old
code rendering new templates. A template that asks for a context variable or a copy key the old code
does not provide raises, and *every page that renders a template returns 500 while the JSON
endpoints keep answering 200*.

That is not theoretical. On 30 November a deploy line was composed as one `&&` chain with the
rashifal content load sitting between `git reset --hard` and the unit copy / restart. Two of
thirty-six content files were refused for sharing an eight-word run with a stored reading - a
content-quality check doing its job - the loader exited non-zero, and the chain stopped before the
restart. The site served 500 on every HTML page for over six hours while `/api/cities` answered
normally, which is the signature of exactly this.

So: move the files, restart, THEN load content, THEN smoke. Content loading is a separate concern
with a separate failure mode, and a duplicated sentence in a horoscope must never be able to prevent
a service restart. If a step between them is unavoidable, join it with `;` rather than `&&` so a
failure does not skip the restart - or run the restart first and the risky step after.

Rollback = check out the previous good commit (tag each release: `git tag release-YYYYMMDD && git push --tags`):

```sh
sudo -u astro git checkout release-YYYYMMDD      # or the commit of the last completed phase
sudo -u astro ~astro/.local/bin/uv pip install --python .venv/bin/python -r requirements.txt
sudo systemctl restart astrology && sudo -u astro .venv/bin/python scripts/smoke_check.py https://rashikundli.com
```

The database only ever gains tables / columns through `CREATE TABLE IF NOT EXISTS`, so older code runs on a newer
`var/app.db`. Take a backup (`deploy/backup.sh`) before any update anyway.

## 14. Operations cheat sheet

```sh
journalctl -u astrology -f                                   # app log ("PAID order" = a paid order needing attention)
journalctl -u astrology --since "20 min ago" | grep -i webhook   # one line per Razorpay event: "webhook <event>: order <id> -> <result>"
journalctl -u rashifal-refresh -n 100 ; systemctl list-timers rashifal-refresh.timer
sudo -u astro .venv/bin/python scripts/fulfil_order.py --list   # paid but not delivered
sudo -u astro .venv/bin/python -m app.hardening              # configuration problems
curl -s https://rashikundli.com/health/ready?chromium=1          # deep health (monitor /health every minute, this hourly)
```

Privacy note: `/order/<token>` and `?token=` URLs are credentials. The nginx log format in
`deploy/nginx/astrology.conf` strips tokens and query strings, and the systemd unit starts uvicorn with
`--no-access-log`, so tokens are not written to any log. Keep both settings.
