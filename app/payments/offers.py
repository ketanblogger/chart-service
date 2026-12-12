"""Named, dated offers: the only thing that may charge less than the list price in catalogue.py.

WHY THIS IS A TABLE AND NOT A CONSTANT. The proprietor's decision of 5 December 2026 is to run
offers back to back - "New Year offer till 31 Jan 2027", then the next festival one - and to switch
them himself without a deploy. A constant would mean a candidate, a publish and a deploy every time
a festival ends, which is how a "launch price" quietly becomes a permanent fiction.

WHAT MAKES THE DISCOUNT TRUE, which is the part that is not a programming decision:

  * The list price in catalogue.py is the real price. Outside every offer window it is what the
    customer is charged - and because the charge reads THROUGH this module, there is no way to show
    the list price struck through while charging the offer price out of a different variable.
  * An offer has a name and an end date, both shown to the buyer, because "limited time" with no
    date is the thing this is written to avoid.
  * Nothing here invents an MRP. The list price is what the product sold for before the offer and
    what it will sell for after it.
  * No countdown. `ends` is a DATE, inclusive, in IST, and the page prints it as a date.

THE PRICE A CUSTOMER SEES IS THE PRICE THEY PAY, and that is enforced by direction: catalogue.item()
asks this module, so a page cannot display an offer the charge does not honour. The reverse - a
charge the page never showed - is prevented by the same single path.

TWO OFFERS COVERING ONE PRODUCT: the CHEAPER one wins, not the newer. If the proprietor leaves a
festival offer running and starts another, a customer who saw the lower price must not be charged
the higher; overlapping windows are a configuration mistake and the resolution should favour the
person who read the page, never the shop.
"""

from __future__ import annotations

import datetime as dt
import logging
from dataclasses import dataclass

from app import db

log = logging.getLogger(__name__)

db.register_schema("offers", """
CREATE TABLE IF NOT EXISTS offers (
    name       TEXT    NOT NULL,
    product    TEXT    NOT NULL,
    price_inr  INTEGER NOT NULL,
    starts     TEXT    NOT NULL,   -- IST date, inclusive, YYYY-MM-DD
    ends       TEXT    NOT NULL,   -- IST date, inclusive
    PRIMARY KEY (name, product)
);
""")

db.register_schema("offer_seeds", """
CREATE TABLE IF NOT EXISTS offer_seeds (
    name       TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL
);
""")

#: The offer that is live at launch, seeded once into an empty table so a fresh database sells at the
#: prices the proprietor announced rather than at list. After that the table is his, not the code's:
#: seeding never runs again and never overwrites a row he has edited.
LAUNCH_OFFER = ("New Year offer", "2026-12-01", "2027-01-31", {
    "kundali-report-simple": 99,     # Kundli Darshan, list 299
    "kundali-report": 299,           # Jeevan Darpan, list 599
})

#: Varsh Darpan 2027 at Rs 299 against its Rs 799 list. THE END DATE IS THE NEW YEAR OFFER'S, not a
#: date of its own: an annual reading sold into January is the same selling season as the offer above,
#: and two launch windows closing on different mornings is two surprises instead of one. The start is
#: the day the product is meant to go live. Both are one line to change, and `ending_within` warns
#: before either closes.
VARSH_DARPAN_OFFER = ("Varsh Darpan launch", "2026-12-10", "2027-01-31", {
    "varsh-darpan-2027": 299,        # Varsh Darpan 2027, list 799
})

#: (49) RAISED THE MATCHING REPORT: Rs 199 against a Rs 399 list, replacing a flat Rs 119. The list
#: price moved in the catalogue and the sale price lives here, which is what puts the strike-through on
#: the page - the same shape as the two offers above.
#:
#: THE END DATE IS A DECISION AND NOT A DETAIL. Written this way the price REVERTS TO Rs 399 on
#: 1 February 2027, which is a price nobody has ever been charged for this report: it would triple
#: overnight. The alternatives are to extend this window or to make Rs 199 the list price with no
#: strike-through at all, and that is the proprietor's call, not this file's. Flagged on the work
#: report rather than decided here; it is one line either way.
#: STARTS TODAY, NOT ON LAUNCH DAY, which the two offers above can afford and this one cannot. Those
#: are new products with no price yet; this one is a repricing of a report that has been selling at
#: Rs 119. If the list price moved to 399 while the sale was still a day away, every buyer in that gap
#: would be charged 399 - more than three times what the page said yesterday - for a product that was
#: never meant to cost that. There must be no window between the two.
MATCHING_OFFER = ("Matching report sale", "2026-12-08", "2027-01-31", {
    "matching-report": 199,          # Kundali Matching Report, list 399
})

#: Every seed, each with its OWN marker, so ending one never restarts another.
SEEDS = (LAUNCH_OFFER, VARSH_DARPAN_OFFER, MATCHING_OFFER)


@dataclass(frozen=True)
class Offer:
    name: str
    product: str
    price_inr: int
    starts: dt.date
    ends: dt.date

    @property
    def ends_text(self) -> str:
        """"31 January 2027" - the date itself, which is what makes the claim checkable."""
        return f"{self.ends.day} {self.ends:%B %Y}"


def _today_ist() -> dt.date:
    from app.rashifal.periods import to_ist

    return to_ist(None).date()


def live(product: str | None = None, today: dt.date | None = None) -> dict[str, Offer]:
    """Every offer in its window right now, keyed by product. Empty dict = everything is at list.

    Read on every call. An offer that ended yesterday stops applying at midnight IST with no deploy
    and no restart, which is the whole point of the table - and it is also why `ends` being
    INCLUSIVE has to be deliberate rather than accidental: a buyer reading "till 31 January" at
    23:00 on the 31st is entitled to that price.
    """
    today = today or _today_ist()
    sql = "SELECT * FROM offers WHERE starts <= ? AND ends >= ?"
    args: list = [today.isoformat(), today.isoformat()]
    if product:
        sql += " AND product = ?"
        args.append(product)
    best: dict[str, Offer] = {}
    with db.transaction(write=False) as conn:
        for row in conn.execute(sql, args).fetchall():
            offer = Offer(row["name"], row["product"], int(row["price_inr"]),
                          dt.date.fromisoformat(row["starts"]), dt.date.fromisoformat(row["ends"]))
            current = best.get(offer.product)
            if current is None or offer.price_inr < current.price_inr:
                best[offer.product] = offer
    return best


def offer_for(product: str, today: dt.date | None = None) -> Offer | None:
    return live(product, today).get(product)


def all_rows() -> list[dict]:
    """Every offer, past and future, for the admin page. Newest window first."""
    with db.transaction(write=False) as conn:
        rows = conn.execute("SELECT * FROM offers ORDER BY starts DESC, name, product").fetchall()
    return [dict(row) for row in rows]


def save(name: str, product: str, price_inr: int, starts: dt.date, ends: dt.date) -> None:
    """Add or re-price one product within one named offer."""
    if price_inr <= 0:
        raise ValueError("an offer price must be a positive number of rupees")
    if ends < starts:
        raise ValueError(f"the offer ends ({ends}) before it starts ({starts})")
    from .catalogue import list_price_inr

    listed = list_price_inr(product)
    if listed is None:
        raise ValueError(f"{product!r} is not in the price list, so it has no list price to discount")
    if price_inr >= listed:
        # AN "OFFER" AT OR ABOVE THE LIST PRICE IS THE FICTION THIS MODULE EXISTS TO PREVENT. It
        # would print a struck-through number next to the same or a lower one.
        raise ValueError(f"an offer of Rs {price_inr} is not below the Rs {listed} list price of {product}")
    with db.transaction() as conn:
        conn.execute("INSERT INTO offers (name, product, price_inr, starts, ends) VALUES (?, ?, ?, ?, ?) "
                     "ON CONFLICT(name, product) DO UPDATE SET price_inr = excluded.price_inr, "
                     "starts = excluded.starts, ends = excluded.ends",
                     (name.strip(), product, int(price_inr), starts.isoformat(), ends.isoformat()))


def delete(name: str, product: str) -> None:
    with db.transaction() as conn:
        conn.execute("DELETE FROM offers WHERE name = ? AND product = ?", (name, product))


def seed_launch_offer() -> int:
    """Put LAUNCH_OFFER in, ONCE, if the table is empty. Returns how many rows were written.

    A MARKER, NOT AN EMPTINESS TEST, which is the second version of this function. "Seed if the table
    is empty" sounds idempotent and is not: the proprietor ENDING an offer and deleting its rows
    leaves the table empty, so the next restart would put the launch prices back and the shop would
    charge Rs 99 for something he had decided costs Rs 299 again. The marker records that this named
    offer was once seeded, so ending it stays ended.

    And it is still only a seed. Once he has edited offers, this code's opinion about prices is out
    of date by definition; a seeder that "restored defaults" on every deploy would silently undo his
    last change.
    """
    return sum(_seed_one(seed) for seed in SEEDS)


def _seed_one(seed: tuple) -> int:
    """One named seed. Its own marker, and the "already configured" guard applied PER PRODUCT.

    WHY PER PRODUCT NOW. The guard used to ask whether the offers table had ANY row in it, and skip
    the whole seed if so. That reads as caution and is: a seed must never overwrite a price a person
    chose by hand. But it also means that once ANY offer exists - and one does, on every database
    running today - no offer for a NEW product could ever seed itself, because somebody else's row
    was in the table. The protection is about the product whose price might be overwritten, so that
    is what it now asks about: a product that already has an offer row is left exactly as it is, and
    one that has never had an offer gets its seed. The named marker below is untouched, so a seed the
    proprietor has ENDED stays ended whatever else is in the table.
    """
    name, starts, ends = seed[0], dt.date.fromisoformat(seed[1]), dt.date.fromisoformat(seed[2])

    def _mark() -> None:
        with db.transaction() as conn:
            conn.execute("INSERT OR REPLACE INTO offer_seeds (name, applied_at) VALUES (?, datetime('now'))",
                         (name,))

    with db.transaction(write=False) as conn:
        if conn.execute("SELECT 1 FROM offer_seeds WHERE name = ?", (name,)).fetchone():
            return 0
        spoken_for = {row["product"] for row in
                      conn.execute("SELECT DISTINCT product FROM offers").fetchall()}

    written = 0
    for product, price in seed[3].items():
        if product in spoken_for:
            log.info("%s: %s already has an offer; its seed was skipped", name, product)
            continue
        try:
            save(name, product, price, starts, ends)
            written += 1
        except ValueError:
            log.exception("seeding %s for %s failed", name, product)
    _mark()
    if written:
        log.info("seeded the %s offer for %d product(s)", name, written)
    return written


def _buyable(product: str) -> bool:
    """Whether a customer could buy this product today. Imported late: catalogue imports this module."""
    from app.payments import catalogue

    return catalogue.sellable(product) is not None


def ending_within(days: int, today: dt.date | None = None) -> list[Offer]:
    """Live offers whose last day is within `days`. For the alert, and it is not a nicety.

    When the launch offer ends, Kundli Darshan goes from Rs 99 to Rs 299 and Jeevan Darpan from
    Rs 299 to Rs 599 - correctly, because that is what the list price means, and the decision says
    the list price really applies afterwards. But it happens at midnight, to a live shop, from a date
    typed weeks earlier. The proprietor should be told it is coming while extending it is still a
    choice rather than a surprise in the morning's orders.
    """
    today = today or _today_ist()
    # ONLY FOR SOMETHING A CUSTOMER CAN ACTUALLY BUY. A product can be priced and have a dated offer
    # while fulfilment cannot yet write it - that is how a launch gets its price, its sales page and
    # its ad tags deployed before the morning they go live. Warning that such an offer is "ending"
    # tells the proprietor a price is about to rise on a product nobody has been able to buy, which
    # is noise in an alert whose whole value is that it only fires on things that matter. It starts
    # being warned about on the day it becomes sellable, which is the first day the warning is true.
    return [offer for offer in live(today=today).values()
            if (offer.ends - today).days <= days and _buyable(offer.product)]
