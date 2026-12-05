"""How long the report really takes, for the promise printed beside the price.

THE PROMISE IS MEASURED OR IT IS NOT MADE. The proprietor's decision of 5 December 2026 says "PDF
ready in X minutes (measure the real time; competitors promise 3 to 72 hours)", and the measurement
is the whole value of the claim: minutes against hours is the strongest honest advantage this shop
has, and a number somebody typed would be the easiest thing on the page to get wrong - or to leave
true until generation slowed down and nobody edited the page.

So X comes from `ready_at - paid_at` on real paid orders, which app/admin/metrics.py already computes
for the dashboard, at the NINETIETH PERCENTILE rather than the median: a promise the median buyer
meets fails one buyer in ten, and the one who waits is the one who writes in. Rounded UP to the whole
minute, so the printed number is never rosier than what was measured.

LIVE ORDERS ONLY. admin/orders.paid_between excludes rows made while the keys were in test mode -
rehearsals, browser checks, the ones I make myself - because a promise shaped by a developer's own
fake purchases is not a measurement of anything a customer will experience.

WITH TOO FEW ORDERS THERE IS NO MEASUREMENT, and the promise falls back to the lateness threshold the
proprietor is already alerted on (ALERT_READY_MINUTES) rather than to an invented number. `measured`
says which one a caller got, so the page can word it accordingly and the admin page can show that it
is still a fallback.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

#: Below this many usable measurements a percentile is a story about three orders.
MIN_ORDERS = 8

#: How far back to look: long enough to have orders, short enough that a slower model from two
#: months ago does not hold today's promise down.
WINDOW_DAYS = 60

#: Never promise faster than this, whatever was measured. Somebody refreshing after forty seconds
#: has not been failed, and a sub-minute claim invites the page to be read as "instant".
FLOOR_MINUTES = 2

#: Past this, a measured p90 is a problem to fix rather than a number to advertise.
CEILING_MINUTES = 60

_CACHE_SECONDS = 3600
_cache: tuple[float, "Promise"] | None = None


@dataclass(frozen=True)
class Promise:
    minutes: int
    measured: bool            # True = from real paid orders; False = the lateness threshold
    orders: int               # how many usable durations it rests on
    p90_seconds: float | None


def _fallback(orders: int = 0, p90: float | None = None) -> Promise:
    from app.admin.config import get_admin_settings

    minutes = max(FLOOR_MINUTES, int(math.ceil(get_admin_settings().ready_minutes)))
    return Promise(minutes=minutes, measured=False, orders=orders, p90_seconds=p90)


def promise(now: float | None = None) -> Promise:
    """What to print beside the price. Cached for an hour, and it never raises: a landing page must
    not 500 because a metric could not be read, and must not scan the orders table per request."""
    global _cache

    now = now if now is not None else time.time()
    if _cache and now - _cache[0] < _CACHE_SECONDS:
        return _cache[1]
    try:
        result = _measure(now)
    except Exception:
        result = _fallback()
    _cache = (now, result)
    return result


def _measure(now: float) -> Promise:
    from app.admin import metrics, orders as admin_orders

    rows = admin_orders.paid_between(now - WINDOW_DAYS * 86400, now)
    usable = [row for row in rows if metrics.generation_seconds(row) is not None]
    if len(usable) < MIN_ORDERS:
        return _fallback(orders=len(usable))
    spread = metrics.durations(usable)
    if spread.p90 is None:
        return _fallback(orders=len(usable))
    minutes = max(FLOOR_MINUTES, int(math.ceil(spread.p90 / 60)))
    if minutes > CEILING_MINUTES:
        return _fallback(orders=spread.count, p90=spread.p90)
    return Promise(minutes=minutes, measured=True, orders=spread.count, p90_seconds=spread.p90)


def reset_cache() -> None:
    """For tests, and for an admin page that should show what is true now."""
    global _cache
    _cache = None
