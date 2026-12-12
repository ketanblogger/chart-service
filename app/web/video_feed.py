"""A machine-readable feed of the day's rashifal, for making short videos from.

    GET /api/video-feed/2026-12-01
    Authorization: Bearer <token>

WHAT IT RETURNS: one entry per rashi, in the fixed zodiac order, carrying the Hindi name and symbol,
the IST date and weekday, a short summary, and the URL of the page the text came from. On a MONDAY
each entry also carries `video_points` and the weekly page's URL.

NOTHING HERE IS WRITTEN FOR THE FEED. The summary is the `summary` field already stored for that
page, and the points are the first line of each of its sections. Both are text a reader can see on
the site. That is the whole safety property of this endpoint: it cannot state anything the published
page does not, because it does not compose sentences - it copies them. A feed that rewrote the text
would be a second, unreviewed voice saying things about somebody's year.

The Hindi `summary` runs 28 to 36 words as written, which is already inside the 35-word budget a
voice-over needs; `_clip()` trims a longer one at a word boundary rather than mid-word, and never
pads a shorter one.

IT HAS ITS OWN TOKEN, NOT THE BLOG'S. The gate's shape is copied from app/blog/api.py deliberately -
404 when no token is configured, lockout checked BEFORE the token is compared so a locked-out caller
learns nothing from timing, and a refusal that says nothing about the token itself. But the blog
token can CREATE POSTS, and this caller only needs to read published text; one token for both would
hand a video script the ability to publish to the site. Different capability, different secret.

A RASHI WHOSE PAGE IS NOT WRITTEN YET SAYS SO. `status` is "ok" or "not_generated", and on
"not_generated" the text fields are absent rather than empty - an empty string is how a pipeline
ends up rendering a video with a blank voice-over. `generated_at` is on every entry so the caller
can refuse anything older than the day it is for: generation runs at 00:05 IST with a retry at
05:30, so a fetch between those two can legitimately find yesterday's text.
"""

from __future__ import annotations

import datetime as dt
import hmac
import logging
import os
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request

from app.rashifal.periods import IST
from app.web import i18n

log = logging.getLogger(__name__)
router = APIRouter()

NO_STORE = {"Cache-Control": "no-store"}

#: The zodiac in its own order, never alphabetical: a caller rendering twelve cards in a row should
#: get Mesha first and Meena last without having to sort anything.
RASHI_ORDER = ("mesha", "vrishabha", "mithuna", "karka", "simha", "kanya",
               "tula", "vrishchika", "dhanu", "makara", "kumbha", "meena")

#: The voice-over budget. The stored Hindi summaries are 28-36 words, so this clips rarely.
SUMMARY_WORDS = 35
#: One point per section, which is what the stored `sections` dict holds three of.
MAX_POINTS = 3
#: Only used when a section's opening paragraph has no sentence end at all, which would be a
#: malformed reading. A point is a sentence, not a word budget - see _first_sentence.
POINT_WORDS = 25

WEEKDAY_HI = ("सोमवार", "मंगलवार", "बुधवार", "गुरुवार", "शुक्रवार", "शनिवार", "रविवार")

#: THE UNICODE ZODIAC CHARACTERS, added here because the codebase had no such map: design_v2's
#: SIGN_GLYPHS are SVG path data for drawing the glyph on the site, which a video overlay cannot use.
#: These are the standard characters U+2648..U+2653 in zodiac order, so they line up with RASHI_ORDER
#: by position - asserted in the tests rather than trusted to stay that way.
SIGN_SYMBOLS = ("\u2648", "\u2649", "\u264A", "\u264B", "\u264C", "\u264D",
                "\u264E", "\u264F", "\u2650", "\u2651", "\u2652", "\u2653")

_TOKEN_FILE = os.environ.get("VIDEO_FEED_TOKEN_FILE", "")
_TOKEN_ENV = "VIDEO_FEED_TOKEN"


def _token() -> str:
    """The configured token, or "". The only function here that holds the value.

    Read from the file on every call, like the blog's: rotating the token is "write the file", with
    no restart and no window in which the old one still works.
    """
    if _TOKEN_FILE:
        path = Path(_TOKEN_FILE).expanduser()
        try:
            if not path.is_file():
                return ""
            mode = path.stat().st_mode & 0o777
            if mode not in (0o600, 0o400):
                # Refused rather than used. A token file the whole box can read is not a secret, and
                # using it anyway would hide that from whoever set it up. The MODE is logged, never
                # the contents.
                log.error("VIDEO_FEED_TOKEN_FILE %s is mode %o - it must be 600 or 400, so it is "
                          "ignored", path, mode)
                return ""
            return path.read_text(encoding="utf-8").strip()
        except OSError as exc:
            log.error("VIDEO_FEED_TOKEN_FILE could not be read: %s", exc)
            return ""
    return os.environ.get(_TOKEN_ENV, "").strip()


def _matches(supplied: str) -> bool:
    secret = _token()
    if not secret or not supplied:
        return False
    return hmac.compare_digest(supplied.encode("utf-8"), secret.encode("utf-8"))


def _require_token(request: Request) -> None:
    """Order: configured? -> locked out? -> compare. Copied from app/blog/api.py, including the order.

    The lock is checked before anything is compared so a locked-out caller gets no timing signal
    about whether its guess was close, and an unconfigured box answers 404 to everybody - which makes
    the 404 true rather than decorative, because with no token nothing can authenticate.
    """
    from app.ai.chat_identity import client_ip
    from app.ai.chat_store import RateLimited, check_rate

    if not _token():
        log.info("/api/video-feed: no token is configured - answering 404")
        raise HTTPException(status_code=404, detail="not found")

    ip = client_ip(request)
    try:
        check_rate(f"video-feed:{ip}", 10, 15 * 60)
    except RateLimited as exc:
        raise HTTPException(status_code=429, detail={"error": "locked_out", "message":
                            "too many attempts; try again shortly"},
                            headers={"Retry-After": str(int(getattr(exc, "retry_after", 60)) or 60),
                                     **NO_STORE}) from exc

    header = request.headers.get("authorization") or ""
    scheme, _, supplied = header.partition(" ")
    if scheme.lower() != "bearer" or not _matches(supplied.strip()):
        # Says nothing about the token: not its length, not whether the scheme was right.
        log.warning("/api/video-feed: refused a request with a bad or missing token")
        raise HTTPException(status_code=401, detail={"error": "unauthorised", "message":
                            "a valid bearer token is required"},
                            headers={"WWW-Authenticate": "Bearer", **NO_STORE})


def _clip(text: str, words: int = SUMMARY_WORDS) -> str:
    """At most `words` words, cut at a word boundary. Never padded, never rewritten."""
    parts = (text or "").split()
    if len(parts) <= words:
        return " ".join(parts)
    return " ".join(parts[:words])


def _first_sentence(text: str) -> str:
    """The first sentence, cut at the danda or full stop that ends it.

    A SENTENCE, NOT A WORD COUNT. Clipping a paragraph at 15 words leaves it mid-thought - "this
    week Mercury in your sixth house asks you to" - which is worse than a long bullet. The first
    sentence of a section is a complete statement and runs about 15 words in these readings.
    """
    text = " ".join((text or "").split())
    for stop in ("\u0964", ". ", "! ", "? "):          # danda first: these readings are Devanagari
        at = text.find(stop)
        if at > 0:
            return text[:at + (1 if stop == "\u0964" else 1)].strip()
    # No sentence end found: fall back to a word clip rather than returning a whole paragraph.
    words = text.split()
    return " ".join(words[:POINT_WORDS]) if len(words) > POINT_WORDS else text


def _points(sections) -> list[str]:
    """One SHORT line per section, in the order the page prints them.

    THE FIRST VERSION OF THIS RETURNED PARAGRAPHS. `sections` is a dict of lists, and each list's
    first element is a full paragraph - the one I measured ran to about 70 Hindi words and four
    sentences with dates in it. The brief asked for three short points and the docs promised three
    short lines; what came out was three paragraphs, which is useless as a video bullet and wrong in
    a way nobody would notice until a video was made from it.

    So the first SENTENCE of each section's opening paragraph is taken. It is the section's own
    statement, not a phrase chosen by us from the middle of one, and it is short because a first
    sentence is short.
    """
    found = []
    if isinstance(sections, dict):
        for value in sections.values():
            if isinstance(value, list) and value and isinstance(value[0], str):
                found.append(_first_sentence(value[0]))
            elif isinstance(value, str) and value.strip():
                found.append(_first_sentence(value))
    return [line for line in found if line][:MAX_POINTS]


def _entry(rashi: str, day: dt.date, want_weekly: bool) -> dict:
    """One rashi's entry, or a `not_generated` one when its page has not been written."""
    from app.engine.constants import sign_info
    from app.rashifal import store

    # THE DEVANAGARI NAME FROM THE ENGINE, not a table written here. An earlier draft of this file
    # read app.rashifal.i18n.RASHI_NAMES, which does not exist - getattr with a default meant every
    # entry would have shipped with an empty name and nothing would have complained.
    position = RASHI_ORDER.index(rashi)
    name_hi = sign_info(position)["devanagari"]
    symbol = SIGN_SYMBOLS[position]
    slug = i18n.RASHI_SLUGS["hi"][position]
    out: dict = {
        "rashi": rashi,
        "name_hi": name_hi,
        "symbol": symbol,
        "date": day.isoformat(),
        "weekday_hi": WEEKDAY_HI[day.weekday()],
        "url": f"https://rashikundli.com/hi/rashifal/{slug}/aaj",
    }
    if want_weekly:
        out["weekly_url"] = f"https://rashikundli.com/hi/rashifal/{slug}/saptahik"

    # THE DATED ROW FIRST, which is what makes "tomorrow" answerable at all. A reel for D is made on
    # the afternoon of D-1 from the dated row for D; on D itself that same row is still there (it is
    # purged a week later), so the feed hands over the same bytes on both days and the video and the
    # page cannot drift apart between them.
    #
    # The rolling row is the fallback, for a date generated before this existed or after its dated
    # row was purged. Either way the window is checked below, so a fallback can never pass one day's
    # reading off as another's.
    page = store.get_page(rashi, day.isoformat()) or store.get_page(rashi, "today")
    content = ((page or {}).get("content") or {}).get("hi") or {}
    summary = (content.get("summary") or "").strip()
    if not page or not summary:
        # ABSENT, NOT EMPTY. An empty string is how a pipeline publishes a video with no voice-over.
        out["status"] = "not_generated"
        return out

    # THE STORE HOLDS ONE ROW PER (rashi, period), AND "today" IS A MOVING WINDOW. Asking for a date
    # the store has not reached yet - or has moved past - returns the row it does have, which is a
    # different day's reading. My first version of this function handed that back labelled with the
    # date that was asked for: I asked it for 30 November and it returned 21 October's text as 30
    # November's, and nothing anywhere said so.
    #
    # That is precisely the failure this feed exists in the shadow of. Generation runs at 00:05 IST
    # with a retry at 05:30, so a fetch in between can genuinely find yesterday's row, and a video
    # built from it would state yesterday's transits as today's. So the window is CHECKED, and a
    # mismatch is reported as stale with both dates, never silently served.
    # A DATED ROW CANNOT BE STALE - its window IS the date asked for. This still runs for it, cheaply
    # and on purpose: it is the one assertion standing between a video and the wrong day's transits,
    # and a check that only guards the fallback is a check somebody will move.
    stored_start = (page.get("period_start") or "").strip()
    if stored_start != day.isoformat():
        out["status"] = "stale"
        out["period_start"] = stored_start or None
        out["generated_at"] = page.get("generated_at")
        return out

    out["status"] = "ok"
    out["generated_at"] = page.get("generated_at")
    out["period_start"] = page.get("period_start")
    out["headline"] = (content.get("headline") or "").strip()
    out["video_summary"] = _clip(summary)

    if want_weekly:
        # THE DATED WEEK FIRST, for the same reason as the dated day: a reel made on Sunday from
        # next week's reading must get the same bytes on Monday. The rolling row is the fallback,
        # and the window check below still runs for both.
        weekly = store.get_page(rashi, f"week-{day.isoformat()}") or store.get_page(rashi, "weekly")
        weekly_hi = ((weekly or {}).get("content") or {}).get("hi") or {}
        points = _points(weekly_hi.get("sections"))
        weekly_start = ((weekly or {}).get("period_start") or "").strip()
        # THE WEEKLY WINDOW STARTS ON THE MONDAY, so for a Monday feed the week's own page has that
        # Monday as its period_start. An older one is last week's text, and it goes stale exactly
        # the way the daily does - the weekly store is one row per rashi too, so asking on a Monday
        # the generator has not reached returns the previous week's reading.
        fresh = weekly_start == day.isoformat()
        if points and fresh:
            out["video_points"] = points
            out["weekly_period_start"] = weekly_start
            out["weekly_generated_at"] = (weekly or {}).get("generated_at")
        elif weekly_start and not fresh:
            # Reported with BOTH dates, so a pipeline can see which week it actually has rather
            # than only that something is wrong.
            out["weekly_status"] = "stale"
            out["weekly_period_start"] = weekly_start
            out["weekly_generated_at"] = (weekly or {}).get("generated_at")
        else:
            # The daily text is still usable on a Monday whose weekly page is missing; say which
            # half is absent rather than failing the whole entry. No weekly_period_start here -
            # there is no window to report.
            out["weekly_status"] = "not_generated"
    return out


@router.get("/api/video-feed/{day}")
def video_feed(day: str, request: Request) -> dict:
    """The twelve entries for one IST date. `video_points` appear only on a Monday.

    THE DATE IS THE IST DATE, which is the only date this store knows: every window in
    rashifal_pages is an IST day or week, so a UTC reading of "today" would be wrong for five and a
    half hours of every day.
    """
    _require_token(request)
    try:
        asked = dt.date.fromisoformat(day)
    except ValueError:
        raise HTTPException(status_code=422, detail={"error": "bad_date", "message":
                            "the date must be YYYY-MM-DD, and it is read as an IST date"},
                            headers=NO_STORE) from None

    today_ist = dt.datetime.now(IST).date()
    is_monday = asked.weekday() == 0
    entries = [_entry(rashi, asked, is_monday) for rashi in RASHI_ORDER]
    return {
        "date": asked.isoformat(),
        "timezone": "Asia/Kolkata",
        "weekday_hi": WEEKDAY_HI[asked.weekday()],
        "is_monday": is_monday,
        # So the caller can tell "the day has not come yet" from "the pages are late".
        "today_ist": today_ist.isoformat(),
        "language": "hi",
        "ready": sum(1 for entry in entries if entry["status"] == "ok"),
        "entries": entries,
    }
