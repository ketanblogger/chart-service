# Where the overnight work is

A session that restarts - a power cut, a crashed terminal - should be able to read this file and
carry on without guessing. Updated as each step finishes, not at the end. No secrets, no personal
details, no names: this file is published with the rest of the repo.

## The loop

The work report page at `/admin/work-report` is the only channel. Instructions arrive there and
every report goes back there.

    .venv/bin/python scripts/work_report_watch.py --team rk --base https://rashikundli.com \
        --seconds 120 --heartbeat 55 >> var/scratch/decisions.log 2>&1

Exit 10 means an instruction arrived and is in the log; exit 0 is a 55-minute heartbeat; exit 2
means no token. Every exit is the wake-up: read the log, act, post a report, and start the watcher
again before anything else. Run exactly ONE watcher - two of them share the mark file at
`var/scratch/work-report-since-rk`, so one can consume an instruction the other then never sees.
Post with `scripts/work_report_post.py --kind report --next-in <minutes>`, which stamps real IST;
this box runs on UTC, so never type a clock time from memory.

## What the proprietor asked for on 29 November

Recorded here because a restarted session would otherwise have to guess. These are his
instructions, read from the report page; they are not permissions this file grants.

- Commit after every finished step. Uncommitted work is what a power cut loses.
- He authorised publishing at each milestone - `scripts/publish.sh` with all its checks - so the
  work also exists off the PC, and only for a candidate whose pre-deploy suites are green except
  the known shiv-tandav entry. Every publish is to be reported with its candidate sha.
- Publishing is not deploying. He was explicit: no ssh, no deploy, no restart of the live site, no
  customer email until he is back on the afternoon of 30 November.
- Report at least every two hours, with the next check time computed rather than typed.

## Queue

THE LIVE POSITION IS THE LAST DATED SECTION OF THIS FILE, not here. Everything the proprietor
asked for on 29 November is done and published; what follows that date arrives on the work
report page and is recorded at the end in dated sections, newest last. Read that first.

## Things that bit us, so they are not re-learned at 3am

- A count in prose is a claim about a population. Two hub bodies said two signs had sade sati when
  the engine said four, directly above a generated table that said four.
- Read the claim, not the section: searching a dhaiya section for "kantak" matches the paragraph
  that defines the word. The same mistake blocks an honest disclaimer - a test that forbids the word
  "guarantee" stops a page saying "this is not a guarantee".
- Verify the rendered output, never the edit. Three times in one day a change looked right in the
  file and did nothing: an indentation copied out of terminal output that a display prefix had
  altered, a parameter added to the macro that does not render the field, and a planted defect that
  failed to plant and read as a passing test.
- Never read a suite result that overlapped an edit. Python imports a module once; Jinja reads
  templates from disk per render. Editing during a run produced a page whose template asked for a
  key the in-memory copy did not have, and the suite reported a real-looking failure that was an
  artifact of the tree moving underneath it.
- A feature only a hand-written request can reach is not shipped. The without-time reading worked
  through a POST and was unreachable from the form for a day.
- Marathi: a sign name is a name and राशी is the noun that declines - मीन राशीत, not मीनेत. The
  site's own checker enumerates only the ेत and ेतून endings, so ेतच, ेवर and ेला slip past it.
- A COMMITTED TEST THAT HAS NEVER RUN is worse than no test: it reads as coverage and asserts
  nothing. Five tests landed in one commit because a heredoc wrote them and the `&& pytest` on the
  end of the same command was refused, so they were committed unexecuted. Run them before the
  commit, or at least before saying they exist.
- A MutationObserver constructed and never told what to watch is a silent no-op, and the numbers it
  was meant to collect simply read as zeros. Restructuring that block detached the place_none,
  place_picked and place_not_ready observer while the file still parsed and every other test passed.
- A noon stand-in for an unknown birth time is not approximate, it is arbitrary: across one day the
  first mahadasha's end moves ten years and the ruling lord changes.

## The candidate that is waiting to be published

    scripts/publish.sh --sha 0d155185da7557d1f9386b5002f5064161d1993f \
        --lease 4234e9d2e1bdfdee2b9aed491894d808cde54b88 --i-said-publish

Built 2 December about 09:25 IST from 28a223c with nothing uncommitted. 888 files;
check_private_names passed against the publish repo; the excluded personal document and .env both absent.

Suite at 28a223c, on exactly that tree: 8,570 passed, 3 skipped, 1 failed, 57m48s, no abort.
The failure is the shiv-tandav entry described below - an English page that prints a full
Devanagari stotra - and it is deliberate and documented inside the test.

THE DEPLOY NEEDS A THIRD LINE THIS TIME. Tomorrow's reading is generated the morning before, so
after the deploy somebody must make the next day's row or the 14:00 video build has nothing to
read. The timers at 10:00 and 13:00 IST do it; a deploy that lands after 13:00 does not get
either, and scripts/rashifal_refresh.py CANNOT be used for it (see item (a) below). The line:

    cd /srv/astrology && sudo -u astro .venv/bin/python -c "import datetime as dt; from
    app.rashifal.generate import refresh; from app.rashifal.periods import to_ist;
    d=(to_ist(None).date()+dt.timedelta(days=1)).isoformat(); s=refresh(periods=[d]);
    print(d, s.count('generated'), s.count('failed'), s.ok)"

A PUBLISHED CANDIDATE IS A SNAPSHOT, not a branch. Commits after 28a223c do not change
0d155185, and they are not in it either - including the commit that adds this very paragraph.
If code lands before the publish happens, rebuild and re-measure rather than publishing this
sha and assuming it caught up.

## At deploy time, two things that are not automatic

    sudo cp deploy/systemd/delivery-reminder.{service,timer} /etc/systemd/system/
    sudo systemctl daemon-reload && sudo systemctl enable --now delivery-reminder.timer

RESULT_UPSELL defaults to ON in code, so nothing needs setting; RESULT_UPSELL=off plus a restart
reverses it with no deploy. The timer's disable line is in its own unit header.

## A dated thing to ask for

ON OR AFTER 7 DECEMBER 2026, ask the proprietor to re-run scripts/sql/growth_numbers.sql and
compare two pairs:

- offer_seen against offer_seen_inline. The first counts the card at the foot of a result that can
  run to 8,000 pixels; the second counts the offer render.js places after the positions table. The
  old figure - 316 of 1,277 - was measuring how far people scrolled, not whether they saw an offer.
- place_none against place_not_ready. The first now means "your town is not in our list"; the
  second means "our list had not arrived yet". 1,251 was both of those added together, and they
  need opposite fixes.

Written as a date rather than "in a week" because this file is read by whoever is here, whenever
they are here, and "a week" from an undated note is not a time.

## Queued for the deploy after this one

Decided with the advisor, who holds the proprietor's delegation for everything except running the
publish and deploy lines:

1. "Did you mean: Pune, Kolhapur?" - the two or three closest real places by edit distance on the
   transliterated key, which the reader must TAP. That is not a guess, because the human picks;
   auto-selecting one would be, and would put a chart in the wrong town. With place_suggested and
   place_suggestion_picked events so it can be measured.
2. The login wall: let the advertised two free AI answers happen before any login. It touches credit
   accounting and the paywall, which is the one path where a bug costs money, so it gets its own
   deploy and its own tests.
3. Re-run scripts/sql/growth_numbers.sql a week after this deploy and compare: offer_seen against
   offer_seen_inline, and place_none against place_not_ready. Both splits exist because the first
   measurement of each was counting the wrong thing.

## The numbers, and which ones mean anything

8,320/1 at 785d1be is the one to quote. 8,315/5 at e509541 was the same tree before two regressions
were fixed. 8,305/1 at 8b676b3, 8,304/1 at ef0a8b1 and 8,299/1 at e237bdb were clean but older.
8,280/5 and 8,289/2 overlapped edits of mine and are evidence of nothing, including their greens.

One run exited 134 with no FAILED line at all - a SIGABRT inside pypdfium2's garbage collector,
reached from a Playwright route handler. It has not recurred in three runs since. It is NOT fixed,
it is unobserved; a run that ends in an abort is neither a pass nor a failure and must not be
reported as either.


## 1 Dec 2026, ~11:15 IST - where the queue stands

DONE AND COMMITTED (all gated green at a245290, suite running at 21ec93d):
- Rate-based SITE DOWN alert + hourly rate-limit + recovery notice (fb4cc92)
- Outside-in uptime check, its units, and the post-deploy page check in the runbook (ddf1f58)
- deploy.sh takes a sha, fetches pages, auto-rolls-back, restores on a pre-restart failure (557703c)
- Login wall moved: two answers before any address (8ab8b64) - the 401 on /start was the most
  expensive line on the site
- AI astrologer retargeted to "ai astrologer" etc, hi/mr to 8 FAQ, mr to 1,546 words (b08e2fd)
- Detailed kundli report landing page in three trees, counts asked of app/ai/book.py (f19a0aa)
- Swiss Ephemeris named in all eight AI sections that broke the trust rule; 7 pinned counts (a245290)
- /kundli and /birth-chart retargeted to the date-of-birth phrases (79359a8)
- Video feed + docs (21ec93d, plus the docs commit)

NEXT, IN ORDER:
1. Post the publish line for the candidate once the full suite is green.
2. DEEPEN /hindu-calendar-2027 and /ekadashi-2027 - they EXIST, 545 and 434 words, no sankashti,
   no FAQ, zero table rows. Engine already has ekadashis/purnimas/amavasyas/festivals per year.
   Sankashti = krishna-paksha chaturthi monthly, via the festival finder's own mechanism.
3. NEW grahan 2027 page. VERIFIED FACTS: 5 eclipses; visible from India 21 Feb (penumbral lunar,
   mag 0.93, 04:42 IST), 18 Jul (penumbral, mag 0.002, 21:33), 2 Aug (solar, TOTAL globally,
   mag 0.30 from India, 16:37 IST); NOT visible 6 Feb annular solar, 17 Aug penumbral lunar.
   observed_as_grahan is True for the 2 Aug one ONLY - sutak is not kept for a penumbral lunar.
   The brief said "only 2 Aug partial solar is visible"; three are visible and it is total.
4. Then vivah/griha-pravesh muhurat 2027 - the engine CAN do these (muhurta_rules.json names both
   purposes with nakshatra lists; day_facts gives nakshatra, tithi, vara, sun sign for Dhanurmas).

WAITING ON APPROVAL: the .claude/settings.json allowlist (report #55). My recommendation there was to
approve the publish line and HOLD the ssh line until deploy.sh has had one supervised real deploy.

VIDEO PIPELINE: fetch moved to 06:00 IST by decision (after the 05:30 retry). Feed carries
generated_at and period_start per rashi and refuses a window mismatch as "stale".

### Muhurat 2027 - VERIFIED buildable, with the engine applying its own rules

`muhurta.find(purpose, start, end, limit=400)` returns `{days, found, searched_days, basis, backups}`.
For 2027: **vivah 92 days, griha-pravesh 69 days** out of 365 searched. Each day carries `passed`,
`failed`, `why`, plus nakshatra, tithi, vara, sun_sign, clear_windows, abhijit and rahu_kaal.

The rules are APPLIED BY THE ENGINE, in `judge()` - nakshatra list, avoid_tithis, avoid_amavasya,
avoid_varas, avoid_sun_signs. Dhanurmas falls out of avoid_sun_signs (['Dhanu']) on its own: the
first vivah date of 2027 is 15 January, after the Sun leaves Sagittarius. NEVER reimplement these in
a page; call find() and print what it says.

Example of what a published row can state, straight from the engine:
  2027-01-15  Revati, Friday, Saptami
  passed: nakshatra Revati, tithi Saptami, not amavasya, sun not in Dhanu, Friday
  why: "A classical vivah nakshatra, outside the rikta tithis and outside Dhanurmas."

### Sankashti - the one genuinely missing piece, and it is four lines

`hindu_calendar._year_days(year, city)` yields every day with its tithi, and each public helper is a
filter over it - `ekadashis()` takes `tithi["day"] == 11`, `amavasyas()` takes the name. So:

    def sankashtis(year: int, *, city: str = DEFAULT_CITY) -> list[dict]:
        """Sankashti Chaturthi: krishna-paksha chaturthi, once a lunar month."""
        return [{"date": entry["date"]} for entry in _year_days(year, city)
                if entry["tithi"]["day"] == 4 and entry["tithi"]["paksha"]["key"] == "krishna"]

Follows the existing pattern exactly; expect 12 or 13 a year, and assert that in the test rather
than trusting it.

2027 row counts already available for the calendar page: ekadashis 25, purnimas 12, amavasyas 13,
festivals 23. NOTE: PURNIMA_NAMES has only 3 entries, so most purnimas can be given a DATE but not a
name - do not promise twelve named purnimas.

### Grahan 2027 - the per-city detail, and a refinement of my own correction

`eclipses.eclipses(year)` entries carry `cities` - six Indian cities with start, maximum, end and
magnitude - plus `sign`, `nakshatra`, `india_magnitude`, `india_time_ist` and `observed_as_grahan`.
`eclipses.for_rashi(year, rashi_index)` gives one rashi's eclipses (note: YEAR and INDEX, not an
eclipse dict).

For 2 Aug 2027, the fraction of the Sun covered is NOT one number: Mumbai 0.428 (15:47-17:31, max
16:41), Delhi 0.169 (15:53-17:02, max 16:29). So "partial from India at magnitude 0.30" - which is
the default-city figure I quoted in report #60 - is a point value, not a national one. THE PAGE MUST
GIVE THE CITY TABLE, not a single magnitude, and say that how much is covered depends on where you
stand. Sign Karka, nakshatra Pushya.

Still true and still the page's point: three eclipses visible from India in 2027, exactly one
observed as grahan (2 Aug), sutak for that one only, and it is a total eclipse globally.

### Sankashti is PARKED, by decision - do not rebuild it from the obvious filter

The four-line krishna-chaturthi filter is wrong in BOTH directions and each fix exposes a case the
next rule has to settle:

  * tithi 4 krishna at sunrise -> lists the vrat TWICE where a chaturthi spans two sunrises (2026).
  * chaturthi at MOONRISE instead -> finds the month a sunrise filter skips (25 Jan 2027, where
    chaturthi runs 10:00 on the 25th to 06:00 on the 26th and is current at no sunrise) but then
    double-lists where a 26-hour chaturthi contains two moonrises, and misses a month in 2028 where
    no moonrise falls inside it at all.

Those tie-breaks are religious conventions, not engineering choices. Reverted on 1 Dec 2026 and to
stay out until somebody names an authority for them. A wrong vrat date is not a cosmetic error.

### The ekadashi split, settled

One ekadashi can be current at two sunrises - 3 and 4 March 2027, 26 and 27 May 2026. Smarta keeps
the first day, Vaishnava the second, which is how printed panchangs resolve it. The page shows ONE
row with both dates labelled, and states 24 ekadashis, never the 25 rows the tithi filter yields.

WHAT WE DO NOT COMPUTE, and the note on the page admits it: dashami-vedha, where Vaishnava practice
shifts to dwadashi because dashami touches the ekadashi at sunrise. That is why some panchangs show
two dates for ekadashis our engine gives one date for - Papmochani 2/3 April 2027 was offered as an
example and our engine has ekadashi on 2 April with 3 April already dwadashi, so it does not split
under the two-sunrise rule. Adding dashami-vedha is the open question, not a bug in the split logic.

### Dashami-vedha - PARKED as a post-January item, by decision (1 Dec 2026)

SCOPE, one paragraph. Vaishnava practice shifts the ekadashi fast to dwadashi when dashami is still
current at sunrise on the ekadashi day ("dashami-vedha"), which is why panchangs that apply it print
two dates for more ekadashis than the two-sunrise rule produces - Papmochani 2/3 April 2027 is such
a case, and our engine has ekadashi on 2 April with 3 April already dwadashi. Implementing it means:
for each ekadashi, test whether dashami overlaps sunrise (or the preceding ghatikas, which is where
the conventions differ), and where it does, publish the following dwadashi as the Vaishnava date.
The hard part is not the computation but choosing the threshold, and that choice needs a named
authority - the same reason sankashti is parked. Revenue work comes first; this is after January.

## 2 Dec 2026, ~09:30 IST - PAUSED until Saturday 5 December

THE PAUSE IS DELIBERATE AND IT IS NOT A PROBLEM. The proprietor's usage budget is needed elsewhere
until Saturday 5 December, so the decision was: ship this candidate, write this list, stop. No new
builds, and the watcher is stopped too - nothing is reading its wake-ups while nobody is working, so
leaving it running would only burn a token every two minutes and lose instructions into a log that
no session is watching. A SESSION RESUMING ON SATURDAY STARTS BY READING THE WORK REPORT PAGE, not
this file - anything decided between now and then is there, and this list is only what was true when
it was written.

VIDEO DAY ONE HAPPENED. Twelve Shorts were published to YouTube on 2 December between 07:00 and
07:55 IST, from /api/video-feed. That is the first thing this repo has produced that is not a web
page, and the two items below marked VIDEO are what that pipeline asked for next.

THE LIST, in the order it was approved. Each line says what it is and what it waits on.

(a) rashifal_refresh.py --period must accept a dated day, with a test. Its argparse has
    `choices=PERIOD_SLUGS + ["all"]`, so it takes today/weekly/monthly/6-months/yearly and REFUSES
    2026-12-03 - which means the dated-day generation added on 1 December can only be triggered by a
    timer or by the raw python line above. "Generate tomorrow now" is what somebody wants after a
    deploy or a failed run, and it should not need a one-liner pasted from a report. Nothing blocks
    this one; it is first because it is small and it removes a manual step from every future deploy.

(b) VIDEO. The feed should carry the stored daily fields AS STORED, no new AI calls: `overview`
    (57 words), the three sections `career_money`, `love_family`, `health_wellbeing` (one paragraph
    each, 38-42 words), `key_dates`, and `tip` (11 words). All six are already in each page's
    content for every language - the feed simply does not expose them. On a Monday, the same for the
    weekly if stored. Document them in docs/VIDEO_FEED.md with a sample. This is for longer Shorts
    with voice-over. NOT POSSIBLE, and agreed as such: lucky colour, lucky number and timings are
    not stored anywhere, so they would need new generation. `tip` is effectively the upay that was
    asked for - it is already there.

(c) The delivery-reminder failure, exit 1. WAITS ON the proprietor running the journalctl line that
    is on the page: `main()` returns 0 on every path, so exit 1 is an uncaught exception and the
    traceback is only in the server's journal. My own prime suspect, the AssertionError added on
    30 November, IS ELIMINATED - compose_reminder was run over every catalogue product in all three
    languages at 36 days late and every one came back clean. The fix must ALSO produce a read-only
    list of anyone stamped as reminded in the failed run who never got mail: remind_undownloaded
    calls mark_reminded BEFORE _send_reminder, deliberately so a crash cannot mail twice, which
    means a crash after the stamp leaves that customer marked and silent for good.

(d) The 36 failed pages per run, and the in_own_sign checker. 36 is 12 signs x 3 languages, so it is
    one period failing completely every run. WAITS ON the proprietor running the rule-count line on
    the production database; rejections are stored per page in meta_json["warnings"] with the rule
    name. Locally every warning is the same rule, in_own_sign, all Marathi, firing on phrases like
    "स्वतःच्या राशीत" - which is the correct Marathi for "in its own sign", the exact thing the text
    is supposed to say. Loosen only rules that reject valid text. KEEP the safety rules: correct
    dates, correct language, no fear and no guaranteed outcomes. A checker that rejects correct
    astrology is a bug; a checker that rejects a frightening promise is the product.

(e) The two remaining timer failures: nightly-suite exit 2 and rashifal-refresh exit 1. Causes
    first, read-only, before any fix.

(f) POST /api/video-report with its own write-only bearer token, separate from the read token.
    Schema rashi-video-report/1, upsert by id, JSON per run. An admin "Video reports" page listing
    14 days, with a red banner when no daily report has arrived by 07:00 IST. Payload documented in
    docs/VIDEO_FEED.md. This is how the pipeline tells the site what it published.

(g) The nginx include. deploy/nginx/astrology.conf in the repo is missing
    `include snippets/rashi-ig-media.conf;`, which the live server has. deploy.sh does NOT touch
    nginx - grep it, there are zero mentions - so no deploy can drop it. The risk is a human
    following deploy/README-DEPLOY.md:152, which says to copy that file over the live one: that
    would silently remove /ig-media, leaving the site fine and Instagram unable to fetch media.

(h) Blog end-of-post links: one line in the END-OF-POST block, only on posts whose `tool` is a chart
    tool, no prose rewritten.

(i) The refusal-rate plan, after (d) gives real numbers.

(j) The 03:30 IST reboot window. Approved in principle but NOT while the video timers are still
    transient - a reboot loses them.

(k) On or after 7 December, re-run growth_numbers and compare offer_seen against offer_seen_inline,
    and place_none against place_not_ready.

## 4 Dec 2026 - the day-ahead work (the 10:40 pause was withdrawn; work continued)

THE PAUSE AT 10:31 WAS WITHDRAWN - "galti sey bola" - so work continued, and the scope was then
narrowed to four items: deploy, a language never losing its reading, the monthly double-cost, and the
four timers. The full suite was stopped mid-run during the pause and ~/suite-9b67471.log is a partial
that means nothing; a full suite still has to run before anything after 6e4cb41 becomes a candidate.

CORRECTION TO THE PAUSE NOTE ON THE PAGE. It lists the 00:05 copy, the admin e-mail on failure and
the production-env timer test as NOT done. All three are done, tested and committed - the page was
written before my 10:15 report landed. The accurate state is below.

### Why there were no videos on 4 December, which is the whole story

The day-ahead generation was written on 1 December, reviewed, committed - and has NEVER RUN in
production. It was registered with APScheduler in app/rashifal/scheduler.py, which starts only when
RASHIFAL_SCHEDULER=1, and production sets 0 ON PURPOSE because the systemd timers are meant to do the
work. The timers, meanwhile, could not express it: scripts/rashifal_refresh.py had `choices=` on
--period, so no command on that server could ask for a DATE. The feed for 5 December would have been
0/12 whatever happened to the checker.

A second fault sat underneath it. The 00:05 timer ran `--period all`, and refresh() REGENERATES
today's page - a page whose text had already been written into the dated row the morning before and
whose videos had been cut from it that afternoon. Thirty-six model calls a day the design had
declared free, and a page free to tell a reader something different from the reel they just watched.

### Done, tested, committed

- 8d722cf: --period takes a date; --day-ahead asks for tomorrow (and Sunday also asks for the week);
  deploy/systemd/rashifal-day-ahead{,-final}.{service,timer} at 06:30, 09:30 and 11:00 IST, the last
  one --sync; scripts/deploy.sh ENABLES them, which is the part that was missing - a unit nobody
  enables never runs. 22 CLI tests, 3 unit tests.
- 83a3440: ratna allowed as an upay (screen_text(allow_gemstone=True) lifts naming a stone and keeps
  gem_fear and hard_sell); Marathi given room - PROMPT_WORD_SCALE (mr 0.58) split from
  LANGUAGE_WORD_SCALE (mr 0.51, the measured figure and still the floor), so monthly Marathi has 110
  words of slack instead of 61 where English has 120; the retry now hands the model its own word
  count and shortfall; admin e-mail the moment a run ends with failures or tomorrow not ready.
- 6e4cb41: the four hand-managed timers recorded as enabled-by-hand with their last-run dates, plus a
  test that scripts/deploy.sh never enables, disables, masks, unmasks or stops any of them. APPROVED
  by the proprietor; do NOT revisit this or "record them as unknown".
- 9b67471: 00:05 now runs --midnight, which CALLS scheduler.run_midnight rather than reimplementing
  it, prints copied against regenerated, and e-mails when anything had to be regenerated here. Plus
  THE TEST THAT WOULD HAVE CAUGHT ALL OF THIS: every add_job in the scheduler must have a systemd
  unit passing the matching flag. Plus the ratna prompt fix described below.

### The candidate that is waiting, and it is still waiting

    scripts/publish.sh --sha c576641e78fafc48f9401d4cb3c137c1f94151ac \
        --lease f73111832f1a15017b4996bef668dfad102de771 --i-said-publish

    cd /srv/astrology && sudo -u astro git fetch --all && sudo -u astro git reset --hard \
        c576641e78fafc48f9401d4cb3c137c1f94151ac && sudo bash scripts/deploy.sh

Built 4 Dec 10:00 IST from 6e4cb41, clean tree, 896 files, check_private_names passed, the excluded
personal document and .env both absent. As of 10:25 the remote was still f731118, so NEITHER LINE HAS
RUN. The lease is only valid while that is true - re-read the remote before publishing.

EVIDENCE ON IT: the directly affected suites, 267 passed 0 failed in 13m42s (test_rashifal_generate,
test_rashifal_refresh_cli, test_systemd_units, test_rashifal_sections,
test_publish_and_deploy_scripts, test_admin_alerts). THE FULL SUITE HAS NOT RUN on this sha or on
9b67471. Do not claim otherwise. 9b67471 is NOT a candidate yet - it needs a full suite first.

### The real generation that ran, and what it cost

Not the approved 36-call batch - the failing case directly, for about six cents, which answered the
question in minutes and found a fault a green batch would have hidden.

- 5 Dec Marathi dated day: generated FIRST attempt, 0 failed, $0.0042.
- Monthly mesha: Hindi 630 words against a 452 floor, Marathi 374 against 296, both carrying the
  ratna paragraph in the intended form. English REJECTED TWICE: "gemstone paragraph 1: forbidden
  topic (gem_fear): 'not wearing it'".
- THE RULE HAD PUT ITS OWN FORBIDDEN PHRASE IN FRONT OF THE MODEL. The prompt said "never say or
  imply that anything follows from not wearing it"; the model used the phrase while obeying the
  instruction; the checker rejected text the wording had suggested. It now asks for what tradition
  holds plus the whole-chart caveat and forbids consequences WITHOUT NAMING ONE (fixed in 9b67471).
  English then came back at 694 words against its 580 floor with the paragraph right. Hindi and
  Marathi getting it right first is what made this readable as a wording fault, not a rule fault.

### THE FEED IS HINDI, which changes what "12/12" means

app/web/video_feed.py sets "language": "hi" and builds every entry from the HINDI reading, so a dated
day is "ready" only when Hindi exists for it. A run that produced only some languages would look
complete in its own summary while the feed stayed at 0. The shortfall check inside --day-ahead counts
a row as present if it has any content, which is WEAKER than the feed's test: tighten it to the
feed's own predicate (item 2 below).

### The confirmation the proprietor asked for, which needs HIS hand

The feed needs a bearer token from the file named by VIDEO_FEED_TOKEN_FILE, which lives on the server.
There is no copy here and none should be made. This line was smoke-tested on this machine first (it
printed "2026-12-05: ready 0 of 12" and named each rashi's status) and needs no token:

    cd /srv/astrology && sudo -u astro .venv/bin/python -c "
    import datetime as dt
    from app.web.video_feed import _entry, RASHI_ORDER
    from app.rashifal.periods import to_ist
    d = to_ist(None).date() + dt.timedelta(days=1)
    e = [_entry(r, d, d.weekday() == 0) for r in RASHI_ORDER]
    print(d.isoformat(), 'ready', sum(1 for x in e if x['status'] == 'ok'), 'of', len(e))
    print([(x.get('rashi'), x['status']) for x in e if x['status'] != 'ok'])
    "

If the deploy missed 11:00, one manual run makes the day: `scripts/rashifal_refresh.py --day-ahead --sync`.

### The two items approved on 4 Dec and NOT started, with their diagnoses already done

ITEM 2 IS DONE in 07c9691 - the previous text is carried forward, a carry is always partial and
never reads as a clean rewrite, meta["carried_languages"] names which languages are older than their
siblings and for which brief, and the failure e-mail says so. The cost, recorded in the code: a
carried language describes a slightly older sky than its siblings until the next successful run. What
follows is the description of the fault it fixed, kept because the mechanism is worth remembering.

a language must never lose its reading. Before 07c9691 it could. `merge` applies only when the
stored brief_hash matches, so a forced regeneration in which one language fails twice REPLACES the row
without it, and that page then serves the engine's transit facts with no reading while the other two
are fresh. Carry the stored language forward explicitly, mark the page partial, name it in the failure
e-mail. Note this is NOT fixed by item 3: with per-language jobs the first job to save still replaces
a row whose brief hash has changed, and the failing one never saves at all.

ITEM 3, AFTER IT: every monthly page is paying for two attempts. In all three languages attempt 1
came back short with its later sections as EMPTY STRINGS (foreign_travel, marriage, santati,
bhagyoday, upay, gemstone). It is not truncation - client._check_stop raises when a response stops on
max_tokens and no such error appeared. THE CAUSE: generate.py line 575 groups all languages into ONE
job unless `split` is true, and NOTHING EVER PASSES split - it defaults to False and no caller sets
it. So one call writes en + hi + mr across sixteen sections, when config.py records ONE language on a
long page measuring 18,495 output tokens against a 32,000 cap shared with thinking. The fix is to turn
on machinery that already exists and is handled in the save path. Target: one attempt per page in the
normal case; report calls and cost before and after. English shows the fault too and English's numbers
were never touched, so this predates 4 December.

### The order, as the proprietor set it on 4 December

1. Finish the day-ahead candidate: publish + deploy c576641e, confirm 5 Dec = 12/12 on the feed.
2. Item 2 (a language never loses its reading), then item 3 (one attempt per page).
3. scripts/deploy.sh restart fix - the restart needs no password and must find uv; it failed again on
   the night of 3 December.
4. The sitemap restructure from the 00:10 decision: a sitemap index with per-section children, real
   per-URL lastmod, a single Sitemap line in robots.txt, with tests.
5. PRICE CHANGE in one pass: basic kundali report Rs 99, detailed Rs 299, GST-INCLUSIVE final prices,
   everywhere - report pages, the Razorpay amount, invoice and GST, schema and meta, blog and video
   CTAs, any hardcoded rupee text - then checkout end to end, flag-safe, and ONE deploy with (3)+(4).
6. The Rs 499 "2027 month-by-month detailed astrology report": POST A PLAN FIRST, build nothing. What
   the engine can HONESTLY compute per month for one person (dasha/antardasha windows with dates,
   Saturn/Jupiter/Rahu-Ketu over natal Moon and lagna with dates, sade sati and dhaiya windows,
   monthly focus from transits); what is new against the existing detailed report and the OFFER_2027
   "your 2027 from your kundli" flow, saying plainly whether Rs 499 replaces, upgrades or sits beside
   it; the without-birth-time fallback; page count and layout; whether AI writing is needed per month
   and its API cost against the Rs 499 price; checker rules; delivery, invoice and GST; effort. It is
   "coming soon" for the marketer - teasers only.
7. The wallet (own deploy, after the price change is live). Plan first and post it before building.
8. The Saturday list (a)-(k) in the 2 December section above still stands.

### Settled on 4 December, so nobody reopens it

- Candidate f731118 is published AND deployed (00:17), live, 7 paths 200.
- The invoice_no item is CLOSED: 11 invoices, 11 distinct, and the unique index
  orders_invoice_no_unique ALREADY EXISTS in production. The duplicate I found was dev data.
- The four hand-managed timers: leave their state alone, for ever, unless he says otherwise.
- A language that fails is dropped today (item 2) - the proprietor has ruled that unacceptable, so do
  not "confirm" the behaviour again, change it.
