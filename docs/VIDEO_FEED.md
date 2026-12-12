# The video feed

A read-only JSON feed of one IST day's Hindi rashifal, for making short videos and 4:5 carousels
from. It serves text the site has already published and nothing else.

```
GET https://rashikundli.com/api/video-feed/2026-12-01
Authorization: Bearer <token>
```

## Tomorrow is answerable: ask for D on D-1

The reading for a date is generated the morning BEFORE, at 10:00 IST with a 13:00 retry, into a row
keyed by that date. So `/api/video-feed/2026-12-02` answers on the 1st, which is what makes a reel
schedulable by hand the afternoon before.

At 00:05 on the day itself, the site's rolling page is filled by COPYING that row - not by generating
again - so the video and the page say the same thing about the same day. The dated row is kept for a
week, so asking for D on D itself returns the same bytes the reel was made from.

A MONDAY'S WEEKLY WORKS THE SAME WAY. Next Monday's week is generated on the Sunday morning, in the
same run as that Monday's day, and copied onto the rolling weekly page at 00:05 on the Monday. So a
reel made on Sunday and the page read on Monday carry the same text, and `weekly_period_start` is
there to check it. Dated weeks are kept until the whole week is behind us.

The feed accepts any date. A date nothing has been generated for comes back `not_generated`; it never
triggers generation.

## Fetch at 06:00 IST, not before

Generation runs at **00:05 IST** with a retry at **05:30 IST** (`app/rashifal/scheduler.py`). A
fetch between those two can legitimately find yesterday's reading, because the midnight pass can
fail or come back partial - two runs with failures are already on record, one of 36 pages and one of
9. 06:00 sits after the retry, which is why the pipeline fetches then.

The feed refuses to help you get this wrong: an entry whose stored window is not the date you asked
for comes back as `"status": "stale"` with both dates, never as text. Check `status` anyway, and
check `period_start` against the date you asked for - the belt and the braces are cheap and a wrong
day's transits read as confidently as the right day's.

## Configuring the token

Either an environment variable or, preferably, a file:

```sh
VIDEO_FEED_TOKEN_FILE=/srv/astrology/.video-feed-token   # mode 600 or 400, or it is IGNORED
VIDEO_FEED_TOKEN=...                                     # the fallback
```

The file is read on every request, so rotating the token is "write the file" - no restart, and no
window in which the old one still works. A file the whole box can read is not a secret, so a mode
other than 600 or 400 is refused rather than used, and the mode (never the contents) is logged.

**This is not the blog's token.** `BLOG_API_TOKEN` can create posts; this caller only reads
published text. Sharing one secret would hand a video script the ability to publish to the site.

With no token configured the endpoint answers **404 to everybody**, which is true rather than
decorative: with nothing to compare against, nothing can authenticate.

## What comes back

```json
{
  "date": "2026-12-01", "timezone": "Asia/Kolkata", "weekday_hi": "मंगलवार",
  "is_monday": false, "today_ist": "2026-12-01", "language": "hi", "ready": 12,
  "entries": [
    {
      "rashi": "mesha", "name_hi": "मेष", "symbol": "♈",
      "date": "2026-12-01", "weekday_hi": "मंगलवार",
      "status": "ok",
      "generated_at": "2026-12-01T00:07:11+00:00",
      "period_start": "2026-12-01",
      "headline": "मेष राशिफल: साझेदारी और संवाद में संतुलन का दिन",
      "video_summary": "आज सप्तम भाव में सूर्य और बुध के कारण …",
      "url": "https://rashikundli.com/hi/rashifal/mesh/aaj"
    }
  ]
}
```

Entries are always twelve, in zodiac order - Mesha first, Meena last - so twelve cards can be
rendered without sorting anything.

| Field | Always? | What it is |
|---|---|---|
| `status` | yes | `ok`, `not_generated`, or `stale` |
| `name_hi`, `symbol` | yes | from the engine's `sign_info()`, and the Unicode zodiac character |
| `weekday_hi` | yes | the Hindi weekday of the date asked for |
| `url` | yes | the Hindi daily page the text came from |
| `generated_at`, `period_start` | `ok` and `stale` | so you can refuse anything not for this date |
| `headline` | `ok` | 9-10 Hindi words; a ready-made video title |
| `video_summary` | `ok` | at most 35 words, copied from the page |
| `weekly_url` | Mondays | the Hindi weekly page |
| `video_points` | Mondays, when written | three short lines, one per section - the FIRST
SENTENCE of each, 14-18 words in practice |
| `weekly_period_start` | Mondays, when the weekly page exists | that page's IST week start - compare it with the Monday you asked for |
| `weekly_status` | Mondays, when not this week's | `not_generated` (no page) or `stale` (last week's) - the daily half is still usable |

**The weekly half goes stale on its own.** The weekly store is one row per rashi, like the daily
one, so asking on a Monday the generator has not reached returns LAST week's reading - the same
failure `period_start` guards against for the daily, one week wide instead of one day. A weekly that
is not this week's comes back as `"weekly_status": "stale"` with the window it really has in
`weekly_period_start`, and its `video_points` withheld. The daily summary on that entry is still
good: the two halves are judged separately.

**Absent, not empty.** On `not_generated` or `stale` the text fields are missing rather than `""`,
and `video_points` is missing rather than `[]` on days that are not Monday. An empty string is how a
pipeline publishes a video with no voice-over, and an empty list is how it renders three blank
bullet points.

## The 4:5 carousel

Same fields, nothing extra. A card per rashi: `symbol` and `name_hi` as the heading, `headline` as
the title, `video_summary` as the body, `url` as the link. On a Monday, `video_points` gives three
bullets for a second card.

## What it will not do

It does not compose sentences. Every string in it is text a reader can see on the page `url` points
at, which is the whole safety property: the feed cannot state anything about somebody's year that
the published page does not. If a summary needs rewriting, rewrite the page.

## Errors

| Status | Meaning |
|---|---|
| 401 | no token, or the wrong one. The body describes nothing about the token |
| 404 | no token is configured on this server |
| 422 | the date was not `YYYY-MM-DD`. It is read as an **IST** date |
| 429 | too many failed attempts from this address; `Retry-After` says how long |
