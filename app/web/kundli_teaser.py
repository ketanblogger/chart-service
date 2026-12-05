"""The free teaser under a cast chart: the dasha running now, and the next three dated transits.

THE DECISION, 5 December (3 of 3) item 5: a free teaser of the current dasha and the next three
dated transits, with the rest behind Jeevan Darpan. This module is the honest half of that - it
computes what we give away, and names what it does not include.

WHY THESE TWO THINGS AND NOT A SAMPLE OF THE PROSE. Somebody who has just cast a chart has seen
positions and houses; what they cannot see from a chart alone is WHEN - and when is the whole
reason to buy a reading. The dasha running today and the next three transit dates are the smallest
honest demonstration that this site computes timing rather than describing personalities. They are
also both verifiable: the dates are arithmetic, and a reader who knows their chart can check them.

WHAT IS NOT HERE, and must never quietly appear: no interpretation, no "this will be a difficult
period", no adjective attached to a graha. The teaser states what is running and what is coming.
The reading of it is the product, and a free sentence of prediction would be both the wrong side of
the paywall and the wrong side of the wording rules.

IT NEVER RAISES. A teaser that fails must cost the reader nothing - the chart they asked for is
already computed, and no part of this is worth a 500. Every entry point returns an empty dict on
failure and the template renders nothing.
"""

from __future__ import annotations

import datetime as dt
import logging

log = logging.getLogger(__name__)

#: How far ahead to look for transits. A year is long enough that the slow grahas always produce
#: something - Saturn alone changes sign every two and a half years, so a shorter window would
#: leave some charts with an empty teaser and no explanation.
WINDOW_DAYS = 400

#: The grahas the teaser reports. The Moon changes sign every two and a bit days and would fill all
#: three slots with noise by tomorrow; Mercury, Venus and the Sun move fast enough to be nearly as
#: uninformative. These five are the ones a reading would actually discuss.
SLOW_GRAHAS = ("Saturn", "Jupiter", "Rahu", "Ketu", "Mars")

#: How many events to show. Three is the decision's number, and it is also about right: enough to
#: show that the dates are real and specific, not enough to be the product.
COUNT = 3


def _names(entry: dict | None) -> dict:
    """A graha or a sign as ALL THREE of its names, which is what the rest of the site does.

    THE API DOES NOT KNOW THE READER'S LANGUAGE and should not pretend to: /api/chart has no
    language field, the page that calls it does, and render.js already picks `devanagari` or `name`
    from every other block in the response. My first version localised here against
    `details.language` - a field that does not exist on BirthDetails, so Pydantic dropped it and
    every Marathi request got English names back with nothing raising. Returning all three names
    means the teaser cannot be in the wrong script, because it is not in a script at all.
    """
    if not entry:
        return {}
    return {k: entry.get(k, "") for k in ("key", "name", "devanagari") if entry.get(k)}


def localised(entry: dict | None, lang: str) -> str:
    """One name out of `_names`, for a server-side caller (a test, a PDF, an e-mail)."""
    if not entry:
        return ""
    if lang in ("hi", "mr"):
        return entry.get("devanagari") or entry.get("name") or ""
    return entry.get("name") or entry.get("key") or ""


def dasha_now(chart: dict) -> dict:
    """The mahadasha and antardasha running today, with their dates. {} if the chart has none."""
    try:
        current = (chart.get("dasha") or {}).get("current") or {}
        maha, antar = current.get("mahadasha") or {}, current.get("antardasha") or {}
        if not maha:
            return {}
        return {
            "maha": {"lord": _names(maha.get("lord")),
                     "start": maha.get("start"), "end": maha.get("end")},
            "antar": ({"lord": _names(antar.get("lord")),
                       "start": antar.get("start"), "end": antar.get("end")} if antar else None),
        }
    except Exception:                      # noqa: BLE001 - see the module docstring
        log.exception("the dasha teaser could not be built")
        return {}


#: The scan costs about 25ms, which is most of a chart request again - but it depends ONLY on the
#: Moon sign and the day, so twelve entries cover every visitor on the site. Keyed by (rashi, date,
#: count) and dropped when the date rolls, which also means the dates in it can never go stale.
_CACHE: dict[tuple, list[dict]] = {}


def reset_cache() -> None:
    """For tests, and for anything that moves the clock."""
    _CACHE.clear()


def next_transits(chart: dict, now: dt.datetime | None = None,
                  count: int = COUNT) -> list[dict]:
    """The next `count` dated transits of the slow grahas, as houses from this chart's Moon sign.

    FROM THE MOON SIGN, because that is what every other dated page on this site counts from - the
    rashifal, the sade sati page, the gochar pages. A teaser that counted from the lagna would be
    correct in its own terms and inconsistent with everything the same reader sees next.
    """
    try:
        from app.engine import transits

        rashi = (chart.get("moon_rashi") or {}).get("index")
        if rashi is None:
            # NO MOON SIGN, NO TEASER. Without it transit_events still returns events, but with no
            # house - so the block would show real dates that are true of everybody alive while
            # sitting under this person's chart, which reads as personal and is not. A chart cast
            # without a birth time is exactly when this happens, and exactly when it matters.
            return []
        start = now or dt.datetime.now(dt.timezone.utc)
        # One scan serves every reader: the event carries all three scripts and the page picks.
        key = (rashi, start.date().isoformat(), count)
        events = _CACHE.get(key)
        if events is None:
            events = transits.transit_events(
                start, start + dt.timedelta(days=WINDOW_DAYS),
                rashi=rashi, include_moon=False, grahas=SLOW_GRAHAS)[:count]
            _CACHE[key] = events
    except Exception:                      # noqa: BLE001
        log.exception("the transit teaser could not be built")
        return []
    out = []
    for event in events:
        lord = event.get("graha") or {}
        out.append({
            "graha": _names(lord),
            "type": event.get("type"),
            "date": (event.get("datetime") or "")[:10],
            "sign": _names(event.get("to_sign") or event.get("sign") or {}),
            "house": event.get("house"),
        })
    return out


def teaser(chart: dict, now: dt.datetime | None = None) -> dict:
    """Everything the free result shows beyond the chart itself. {} when there is nothing to show."""
    dasha = dasha_now(chart)
    events = next_transits(chart, now)
    if not dasha and not events:
        return {}
    return {"dasha": dasha, "transits": events, "window_days": WINDOW_DAYS}


__all__ = ["COUNT", "SLOW_GRAHAS", "WINDOW_DAYS", "dasha_now", "localised",
           "next_transits", "reset_cache", "teaser"]
