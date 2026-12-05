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
    def _mark() -> None:
        with db.transaction() as conn:
            conn.execute("INSERT OR REPLACE INTO offer_seeds (name, applied_at) VALUES (?, datetime('now'))",
                         (LAUNCH_OFFER[0],))

    with db.transaction(write=False) as conn:
        if conn.execute("SELECT 1 FROM offer_seeds WHERE name = ?", (LAUNCH_OFFER[0],)).fetchone():
            return 0
        already_configured = bool(conn.execute("SELECT 1 FROM offers LIMIT 1").fetchone())
    if already_configured:
        # SOMEBODY HAS ALREADY SET OFFERS UP and there is no marker - an older database, or rows
        # added by hand. Record the marker and write nothing: a seed must never overwrite a price a
        # person chose, and ON CONFLICT would have done exactly that to any row sharing this name.
        _mark()
        log.info("offers already configured; the %s seed was skipped", LAUNCH_OFFER[0])
        return 0
    name, starts, ends = LAUNCH_OFFER[0], dt.date.fromisoformat(LAUNCH_OFFER[1]), dt.date.fromisoformat(LAUNCH_OFFER[2])
    written = 0
    for product, price in LAUNCH_OFFER[3].items():
        try:
            save(name, product, price, starts, ends)
            written += 1
        except ValueError:
            log.exception("seeding the launch offer for %s failed", product)
    _mark()
    if written:
        log.info("seeded the %s launch offer for %d products", LAUNCH_OFFER[0], written)
    return written


def ending_within(days: int, today: dt.date | None = None) -> list[Offer]:
    """Live offers whose last day is within `days`. For the alert, and it is not a nicety.

    When the launch offer ends, Kundli Darshan goes from Rs 99 to Rs 299 and Jeevan Darpan from
    Rs 299 to Rs 599 - correctly, because that is what the list price means, and the decision says
    the list price really applies afterwards. But it happens at midnight, to a live shop, from a date
    typed weeks earlier. The proprietor should be told it is coming while extending it is still a
    choice rather than a surprise in the morning's orders.
    """
    today = today or _today_ist()
    return [offer for offer in live(today=today).values()
            if (offer.ends - today).days <= days]
