"""How long THIS order should take, right now - one function, so two pages cannot disagree.

WHY THIS IS NOT A CONSTANT ANY MORE. The order page quoted a hardcoded per-tier range (3-5 minutes for
the simple report, 5-10 for the book) and that was a fair description of one report being written on
an idle box. It stops being true the moment several are: with the generation cap at three, what makes
somebody wait is not their own report, it is how many are already being written. The ads will create
exactly that condition, which is also when a customer is most likely to write in.

WHAT THIS DELIBERATELY DOES NOT CLAIM. The cap is a lock, not a queue: whichever waiting order takes a
free slot next wins, and there is no guaranteed order. So this answers "how busy is it, and what does
that make the wait" and never "you are ninth in line" - a position would be a promise the mechanism
does not make. `others` is company, not rank.

IT ROUNDS AGAINST US, ON PURPOSE. Orders already generating are part-finished, and counting them as
whole reports overestimates the wait. That is the safe direction: a customer told twelve minutes who
waits nine is pleased, and the reverse writes in. The same rule picks the per-report figure - the
measured ninetieth percentile when there is one, and the TOP of the old hardcoded range when there is
not, never the bottom.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

#: The per-tier figures the order page quoted before this module existed. They are not inventions:
#: they were set to cover a book that measured 8.8 minutes. They remain the fallback for a shop with
#: too few live sales to measure, and the TOP of each range is what gets used.
#: The measured ranges, owned HERE and re-exported by app/payments/order_page.py, which is where they
#: used to live and where the suite still asserts them. Two copies of this dict existed for a day -
#: one here, one there - which is the precise shape of the problem this module is supposed to solve:
#: the shop must not have two opinions about how long a report takes.
WAIT_RANGE = {"simple": "3-5", "detailed": "5-10"}
DEFAULT_WAIT = WAIT_RANGE["detailed"]      # an unknown product promises the LONGER wait, never the shorter


@dataclass(frozen=True)
class Quote:
    minutes: int              # what to tell the customer
    per_report_minutes: int   # one report on an idle box
    others: int               # other orders competing for a slot right now - company, not rank
    cap: int                  # how many may be written at once on this machine
    measured: bool            # True = the per-report figure came from real paid orders
    busy: bool                # True = the queue is what makes this wait longer than usual


def _as_subject(subject) -> dict:
    """An order dict, or a bare product id for the sales page. -> something the tier rules can read.

    BEFORE PAYMENT THERE IS NO ORDER, which is the only reason this exists. The sales page needs the
    same answer the order page gives, and decision 22 is explicit that it must come from the same
    function rather than from a second one that happens to agree today.
    """
    if isinstance(subject, str):
        return {"product": subject, "kind": "report", "report_id": None}
    return subject or {}


def tier_of(subject) -> str:
    """The report tier this order (or product) entitles, including a consultation's bundled report."""
    from app.ai.products import PRODUCTS
    from app.payments.order_page import report_product

    order = _as_subject(subject)
    product = report_product(order)
    entry = PRODUCTS.get(product) if product else None
    return getattr(entry, "tier", "") or ""


def tier_range(subject) -> str:
    """The measured range for this tier, as a string like "5-10". The fallback when nothing is measured."""
    return WAIT_RANGE.get(tier_of(subject), DEFAULT_WAIT)


def per_report_minutes(subject) -> tuple[int, bool]:
    """(minutes for one report on an idle box, whether that came from a measurement).

    The measured figure is the ninetieth percentile of real paid orders, which app/payments/ready_time.py
    already computes for the price-side promise - so the two promises rest on the same measurement
    rather than on two numbers that drift apart.
    """
    from app.payments import ready_time

    promise = ready_time.promise()
    if promise.measured:
        return max(1, promise.minutes), True

    # NO MEASUREMENT YET, AND THE FALLBACK MUST BE THE SAME NUMBER THE PRICE SIDE USES.
    #
    # This is where "one wait function" was still two. `ready_time.promise()` falls back to the
    # lateness threshold the proprietor is already alerted on - 15 minutes - deliberately, because a
    # promise nobody has measured should not be rosier than the point at which we call a report late.
    # This function fell back to the TOP OF THE TIER RANGE instead, which is 10 for the detailed
    # report. So before any order had been measured, the sales page quoted 15 beside the price and
    # the order page quoted 10 for the same report: the exact two-numbers problem the single function
    # was built to end, surviving inside the function itself.
    #
    # Taking the HIGHER of the two settles it and follows the decision's own words, "conservative
    # fallback, round UP": the tier range is a floor on what we expect, and the alert threshold is a
    # floor on what we would call late. Neither should be undercut by a guess.
    top = tier_range(subject).split("-")[-1]
    try:
        tier_top = int(top)
    except ValueError:
        tier_top = int(DEFAULT_WAIT.split("-")[-1])
    return max(1, tier_top, promise.minutes), False


def competing_orders(now: float | None = None, exclude_id: str | None = None) -> int:
    """How many other paid orders are actually in line for a generation slot right now.

    NOT simply "paid and not ready", which is the query that already exists and would be wrong here:
    that set includes orders whose generation FAILED and which are waiting on a retry timer. One of
    those is not competing for a slot until its retry is due, and counting it would inflate every
    customer's quote with work that is not happening.

    THE RETRY RULE IS NOT RE-IMPLEMENTED HERE. `service.needs_work` already encodes it - failed, with
    attempts left, and the retry due - and a second copy would be a second place to get it wrong. It
    answers "needs picking up" rather than "holds a slot", so a live `generating` order has to be
    added: that one is not waiting to start, it is already using a slot this customer wants.
    """
    from app.payments import service, store

    now = now if now is not None else time.time()
    count = 0
    for row in store.unfinished_paid_orders():
        if exclude_id is not None and row.get("id") == exclude_id:
            continue
        if row.get("fulfilment") == "generating" or service.needs_work(row):
            count += 1
    return count


def wait_for(subject, now: float | None = None) -> Quote:
    """THE one wait figure, for an order after payment or a product id before it.

    One function on purpose. The sales page used to read `ready_time.promise()` directly while the
    order page used a hardcoded range, so the same shop could say "about 6 minutes" on the buy box
    and "5-10 minutes" after payment, and a busy queue was visible in neither. Anything that quotes
    a wait asks this.

    It rounds UP and it never reveals a position in a queue: the count it uses is company, not rank.
    """
    from app.ai.report import generation_limit

    order = _as_subject(subject)
    one, measured = per_report_minutes(order)
    cap = max(1, generation_limit())
    others = competing_orders(now=now, exclude_id=order.get("id"))
    # This order is one of (others + 1) wanting a slot, and `cap` of them proceed at a time. Rounding
    # up counts part-finished reports as whole ones, which overestimates - the safe direction.
    batches = math.ceil((others + 1) / cap)
    minutes = max(one, one * batches)
    return Quote(minutes=minutes, per_report_minutes=one, others=others, cap=cap,
                 measured=measured, busy=minutes > one)


def quote(order: dict, now: float | None = None) -> Quote:
    """The former name of `wait_for`. Kept so nothing has to change in one commit."""
    return wait_for(order, now)


__all__ = ["DEFAULT_WAIT", "Quote", "WAIT_RANGE", "competing_orders", "per_report_minutes",
           "quote", "tier_of", "tier_range", "wait_for"]
