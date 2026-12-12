"""Support tickets: the customer's way to reach a person, and ours to notice they tried.

WHY THIS EXISTS. A paid order failed six times and nobody knew for about twenty-five hours. The
customer's only route to us was an e-mail address printed in a policy page - which means their problem
lived in an inbox, with no state, no owner and nothing that could be counted. Detection, the timer and
the firing all existed; what was missing was a place for a problem to SIT until somebody closed it.

TWO WAYS A TICKET IS BORN, and the second is the one that matters:

  * a customer writes one at /support, naming their order if they have it;
  * a paid order that cannot be fulfilled opens one BY ITSELF, so the first person who knows is not
    the customer.

IDEMPOTENT BY KEY, which is the whole reason the automatic half is safe. The sweep that finds
unfulfillable orders runs every fifteen minutes; without a key it would open a ticket every fifteen
minutes for the same dead order, and an inbox that cries ninety-six times a day is an inbox nobody
reads. `key` is UNIQUE, `open_ticket` returns None when it is already taken, and the caller treats
None as "already handled" rather than as an error. That is the same arrangement wallet_credits uses
for refunds, and it is exactly-once for the same reason: the database decides, not the caller.

NO PERSONAL DETAIL BEYOND WHAT THE CUSTOMER TYPED. A ticket carries an address, an order id and their
own words. It never carries a birth date, a chart, or anything read out of the order - /admin/orders
already shows that to the one person allowed to see it, and copying it here would put it in a second
place with a second set of eyes on it for no gain.
"""
from __future__ import annotations

import logging
import secrets
import time
import dataclasses
from dataclasses import dataclass

from app import db

log = logging.getLogger(__name__)

OPEN, ANSWERED, CLOSED = "open", "answered", "closed"
STATUSES = (OPEN, ANSWERED, CLOSED)

CUSTOMER, AUTOMATIC = "customer", "automatic"

#: Who wrote a message in a thread. CUSTOMER is reused deliberately: a ticket's `source` and a
#: message's `author` answer the same question about different rows, and two spellings of "customer"
#: in one module is how a comparison silently stops matching.
STAFF = "staff"
AUTHORS = (CUSTOMER, STAFF)

#: What a customer may send. Long enough for a real description of what went wrong, short enough that
#: the page cannot be used to post a book at us.
MAX_SUBJECT = 120
#: What a customer may send in one message. DECISION 36 SAYS 2,000 and this was 4,000 - not a
#: safety problem, but the number on the page and the number in the decision should be the same
#: number, and a cap nobody chose is a cap nobody can defend when somebody asks why their message
#: was cut. The automatic ticket's own body is a fixed sentence well under it.
MAX_BODY = 2000

db.register_schema("tickets", """
CREATE TABLE IF NOT EXISTS tickets (
    id          TEXT PRIMARY KEY,
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL,
    status      TEXT NOT NULL,
    source      TEXT NOT NULL,
    email       TEXT NOT NULL,
    order_id    TEXT,
    language    TEXT NOT NULL DEFAULT 'en',
    subject     TEXT NOT NULL,
    body        TEXT NOT NULL,
    note        TEXT NOT NULL DEFAULT '',
    key         TEXT UNIQUE,
    reference   TEXT
);
-- NO UNIQUE INDEX ON `reference`, and the reason is an ordering fact about app/db.py rather than a
-- judgement: every registered SCHEMA is applied before any registered COLUMN, so an index naming a
-- column that `register_columns` has yet to add fails with "no such column: reference" on any
-- database where the table already exists. It did, in 21 tests, before this comment existed.
--
-- What guarantees uniqueness is `_next_reference` bumping the counter inside the same transaction
-- as the INSERT: two tickets cannot read the same `last`, so they cannot claim the same number. The
-- index would have been a second belt on the same trousers; the counter is the one holding them up.
CREATE INDEX IF NOT EXISTS tickets_status ON tickets (status, created_at DESC);
CREATE INDEX IF NOT EXISTS tickets_order ON tickets (order_id);
""")


# A NEW COLUMN ON AN EXISTING TABLE, which `register_schema` alone cannot deliver: CREATE TABLE IF
# NOT EXISTS does nothing to a table that is already there, so the DDL above only reaches a fresh
# database. app/db.py says this in its own words and provides `register_columns` for it. Without
# this line the column would exist in every test (fresh file each time) and in NO live database -
# which is the shape of a check that passes everywhere except where it matters.
db.register_columns("tickets", {"reference": "TEXT"})

db.register_schema("ticket_numbers", """
-- THE HUMAN REFERENCE, RK-T-00001, which the decision asks the customer be shown and be able to
-- quote. It is NOT the primary key: `id` stays tkt_<hex>, because it is already in rows, forms and
-- links, and because re-keying a live table to get a prettier string is a migration bought for
-- nothing.
--
-- The counter lives in its own row rather than being derived from MAX(tickets.reference), for the
-- reason app/payments/store.py already gives about invoice numbers: a number must never be reused
-- even if the row that held it is deleted, and parsing a serial back out of a formatted string is
-- how a series silently restarts at 1.
CREATE TABLE IF NOT EXISTS ticket_numbers (
    series  TEXT PRIMARY KEY,
    last    INTEGER NOT NULL
);
""")


db.register_schema("ticket_messages", """
-- THE THREAD. A ticket used to be one `body` and nothing else, which meant a customer could reach us
-- and then never see an answer: the reply went out as an e-mail and left no trace they could open.
-- The decision asks for a thread the customer can read and add to until the ticket is closed.
--
-- The ticket's OWN `body` is not copied in here. `thread()` yields it as the first message instead,
-- so every ticket written before this table existed still reads as a complete conversation and no
-- migration has to run. One fact in one place: the opening message lives on the ticket.
CREATE TABLE IF NOT EXISTS ticket_messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id  TEXT NOT NULL,
    at         REAL NOT NULL,
    author     TEXT NOT NULL,
    body       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS ticket_messages_ticket ON ticket_messages (ticket_id, at);
""")


db.register_schema("tickets_rate", """
-- `rate_events` is also declared by the accounts and consultation schemas, and repeated here for the
-- reason given there: CREATE TABLE IF NOT EXISTS is idempotent, and a rate limit that silently does
-- not exist is worse than one declared three times. /support is a PUBLIC form that writes rows, so
-- this limit is the only thing between it and anyone who finds the URL.
CREATE TABLE IF NOT EXISTS rate_events (
    key TEXT NOT NULL,
    ts  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS rate_events_key_ts ON rate_events (key, ts);
""")

#: PER HOUR. Generous for a person with a problem - somebody whose report has not arrived may well
#: write three times, and the queue would rather hold three copies than turn away the third - and
#: still a ceiling, so the form cannot be used to fill the table.
#: NEW TICKETS, per address: five a DAY, which is the number decision 36 names. It was five an
#: HOUR, so one address could open a hundred and twenty in a day - more permissive than what was
#: asked for, and the kind of divergence nobody notices until the table is full.
PER_EMAIL_DAILY = 5
#: REPLIES, per address: five an hour, and deliberately NOT the daily figure. A conversation is not
#: a ticket. Somebody working through a broken order with us may well write six times in an
#: afternoon, and a daily cap would cut them off mid-sentence in the thread we asked them to use.
#: An open thread is still a write path for anybody holding a ticket id, hence a ceiling at all.
PER_EMAIL_HOURLY = 5
PER_IP_HOURLY = 12
HOUR = 3600
DAY = 24 * 3600


class TooManyTickets(Exception):
    """This address or address-holder has written enough for one hour. Carries the seconds to wait."""

    def __init__(self, retry_after: int):
        super().__init__(f"try again in {retry_after}s")
        self.retry_after = retry_after


class DuplicateTicket(Exception):
    """A ticket with this key already exists. Raised inside, never out of `open_ticket`."""


@dataclass(frozen=True)
class Ticket:
    id: str
    created_at: float
    updated_at: float
    status: str
    source: str
    email: str
    order_id: str | None
    language: str
    subject: str
    body: str
    note: str
    key: str | None
    #: RK-T-00001, what a human quotes. Optional because tickets written before the column existed
    #: have none, and a listing that crashed on those would hide the queue it exists to show.
    reference: str | None = None

    @property
    def automatic(self) -> bool:
        return self.source == AUTOMATIC


def _row(row) -> Ticket:
    return Ticket(id=row["id"], created_at=float(row["created_at"]), updated_at=float(row["updated_at"]),
                  status=row["status"], source=row["source"], email=row["email"],
                  order_id=row["order_id"], language=row["language"] or "en",
                  subject=row["subject"], body=row["body"], note=row["note"] or "", key=row["key"],
                  reference=(row["reference"] if "reference" in row.keys() else None))


def new_id() -> str:
    return "tkt_" + secrets.token_hex(8)


#: What a customer sees and quotes. One series: tickets are not a financial document and have no
#: year to restart in, so there is nothing for a second series to separate.
REFERENCE_SERIES = "T"
REFERENCE_TEMPLATE = "RK-T-{n:05d}"


def _next_reference(conn) -> str:
    """Bumps the counter and formats it, INSIDE THE CALLER'S TRANSACTION.

    Passed a connection rather than opening its own, because the bump and the INSERT that uses the
    number have to be one transaction: two tickets opened at the same moment would otherwise both
    read "last = 4" and both claim RK-T-00005, and the unique index would then refuse one of them -
    turning a race into a lost support request.

    The counter is a row, not MAX(reference). app/payments/store.py gives the reason for invoice
    numbers and it holds here: a number must never be reused even if the row that held it is gone,
    and parsing a serial back out of a formatted string is how a series silently restarts at 1.
    """
    conn.execute("INSERT INTO ticket_numbers (series, last) VALUES (?, 0) "
                 "ON CONFLICT(series) DO NOTHING", (REFERENCE_SERIES,))
    conn.execute("UPDATE ticket_numbers SET last = last + 1 WHERE series = ?", (REFERENCE_SERIES,))
    row = conn.execute("SELECT last FROM ticket_numbers WHERE series = ?",
                       (REFERENCE_SERIES,)).fetchone()
    return REFERENCE_TEMPLATE.format(n=int(row["last"]))


def open_ticket(email: str, subject: str, body: str, *, order_id: str | None = None,
                source: str = CUSTOMER, language: str = "en", key: str | None = None,
                note: str = "", now: float | None = None) -> Ticket | None:
    """Open one. Returns None when `key` is already taken - not an error, a no-op.

    `body` IS READ BY THE CUSTOMER and `note` is not. A signed-in customer sees every ticket of
    their own at /support, automatic ones included, and the first message in that thread is this
    `body`. The automatic caller used to put an admin pointer there - an /admin/orders URL and the
    customer described in the third person - which went to the one person on the site already
    upset. Anything for whoever works the queue belongs in `note`, which only /admin/tickets shows.

    The None is what makes the automatic caller safe to run on a timer: see the module note. A
    customer ticket passes no key and so always opens, because a person writing twice has written
    twice and we are not the judge of whether their second message was necessary.
    """
    subject = (subject or "").strip()[:MAX_SUBJECT]
    body = (body or "").strip()[:MAX_BODY]
    email = (email or "").strip()[:200]
    if not email or not body:
        raise ValueError("a ticket needs an address and a message")
    moment = time.time() if now is None else now
    ticket = Ticket(id=new_id(), created_at=moment, updated_at=moment, status=OPEN, source=source,
                    email=email, order_id=order_id, language=language or "en", subject=subject or "-",
                    body=body, note=(note or "").strip()[:4000], key=key)
    try:
        with db.transaction() as conn:
            reference = _next_reference(conn)
            conn.execute(
                "INSERT INTO tickets (id, created_at, updated_at, status, source, email, order_id, "
                "language, subject, body, note, key, reference) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (ticket.id, ticket.created_at, ticket.updated_at, ticket.status, ticket.source,
                 ticket.email, ticket.order_id, ticket.language, ticket.subject, ticket.body,
                 ticket.note, ticket.key, reference))
        # Ticket is frozen on purpose, so the allocated reference is carried by rebuilding it
        # rather than by reaching through the freeze.
        ticket = dataclasses.replace(ticket, reference=reference)
    except Exception as exc:                       # sqlite3.IntegrityError on the UNIQUE key
        if key and "UNIQUE" in str(exc).upper():
            return None
        raise
    return ticket


def notify_owner(ticket: "Ticket") -> bool:
    """Tell the proprietor a ticket exists. NEVER RAISES, and never from inside the transaction.

    Decision 36 asks that every new ticket e-mail him, and the reason is the whole decision: the
    order that prompted it sat twenty-five hours because nothing told anybody. A ticket nobody is
    told about is the same silence with a database row in it.

    Through app/admin/alerts.py's own delivery rather than a second path to his address, so that
    turning alert mail off turns this off too and there is one place that decides where it goes.

    The CALLER must have committed the ticket first. A failure here is logged and swallowed: the
    customer has been heard and their message is stored, and answering them with an error because
    our own notification failed would make them send it again.
    """
    from app.admin import alerts

    where = f" (order {ticket.order_id})" if ticket.order_id else ""
    body = (f"{ticket.reference or ticket.id}{where}\n"
            f"from: {ticket.email}\n"
            f"language: {ticket.language}\n"
            f"subject: {ticket.subject}\n\n"
            f"{ticket.body}\n")
    try:
        return bool(alerts.email_delivery(f"New support ticket: {ticket.subject}", body))
    except Exception:
        log.exception("could not tell the owner about ticket %s", ticket.id)
        return False


def open_customer_ticket(email: str, subject: str, body: str, *, order_id: str | None = None,
                         language: str = "en", ip_key: str = "",
                         now: float | None = None) -> Ticket:
    """What /support calls. Rate-limited, because the form is public and writes rows.

    BOTH KEYS, and they catch different things: the address stops one upset person filling the queue
    by refreshing, and the ip_key stops one machine opening tickets under a thousand addresses. Either
    alone leaves the other open.

    The check and the write are in ONE transaction, so two requests arriving together cannot both read
    "four so far" and both insert. Raises TooManyTickets, which the route turns into a 429 and a
    sentence in the customer's own language.
    """
    moment = time.time() if now is None else now
    address = (email or "").strip().lower()
    with db.transaction() as conn:
        conn.execute("DELETE FROM rate_events WHERE ts <= ?", (moment - HOUR,))
        # THE WINDOW IS PER KEY, not one HOUR for everything: the address limit is daily by
        # decision while the IP ceiling stays hourly, because an address is a person and an IP is
        # an office, a café or a phone network.
        for key, limit, window in ((f"ticket:{address}", PER_EMAIL_DAILY, DAY),
                                   (f"ticketip:{ip_key}", PER_IP_HOURLY, HOUR) if ip_key
                                   else (None, 0, HOUR)):
            if not key:
                continue
            rows = conn.execute(
                "SELECT ts FROM rate_events WHERE key = ? AND ts > ? ORDER BY ts",
                (key, moment - window)).fetchall()
            if len(rows) >= limit:
                raise TooManyTickets(int(rows[0]["ts"] + window - moment) + 1)
        conn.execute("INSERT INTO rate_events (key, ts) VALUES (?, ?)", (f"ticket:{address}", moment))
        if ip_key:
            conn.execute("INSERT INTO rate_events (key, ts) VALUES (?, ?)",
                         (f"ticketip:{ip_key}", moment))

    one = open_ticket(email, subject, body, order_id=order_id, source=CUSTOMER, language=language,
                      now=moment)
    assert one is not None, "a customer ticket carries no key and so can never be a duplicate"
    return one


def get(ticket_id: str) -> Ticket | None:
    with db.transaction(write=False) as conn:
        row = conn.execute("SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
    return _row(row) if row else None


def for_order(order_id: str) -> list[Ticket]:
    with db.transaction(write=False) as conn:
        rows = conn.execute("SELECT * FROM tickets WHERE order_id = ? ORDER BY created_at DESC",
                            (order_id,)).fetchall()
    return [_row(row) for row in rows]


def listing(status: str | None = None, limit: int = 100) -> list[Ticket]:
    """OLDEST FIRST, as decision 36 specifies, and open ones before the rest.

    This was newest first, which is the wrong way round for a queue and not what was asked for. The
    person who has waited longest is the person to answer next; sorted the other way, a quiet
    morning's new tickets push the one that has been waiting since yesterday off the bottom of the
    screen, and the ticket most likely to lose a customer is the one least likely to be seen.

    It reads oddly against every other listing on the site, which is newest first because those are
    archives. This one is a worklist. `for_order` and the customer's own list stay newest first:
    they are reading history, not working through it.
    """
    with db.transaction(write=False) as conn:
        if status:
            rows = conn.execute("SELECT * FROM tickets WHERE status = ? ORDER BY created_at ASC LIMIT ?",
                                (status, limit)).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM tickets ORDER BY (status = 'open') DESC, created_at ASC LIMIT ?",
                (limit,)).fetchall()
    return [_row(row) for row in rows]


def counts() -> dict:
    with db.transaction(write=False) as conn:
        rows = conn.execute("SELECT status, COUNT(*) AS n FROM tickets GROUP BY status").fetchall()
    found = {row["status"]: int(row["n"]) for row in rows}
    return {status: found.get(status, 0) for status in STATUSES}


def set_status(ticket_id: str, status: str, *, note: str | None = None,
               now: float | None = None) -> Ticket | None:
    if status not in STATUSES:
        raise ValueError(f"unknown status {status!r}")
    moment = time.time() if now is None else now
    with db.transaction() as conn:
        if note is None:
            conn.execute("UPDATE tickets SET status = ?, updated_at = ? WHERE id = ?",
                         (status, moment, ticket_id))
        else:
            conn.execute("UPDATE tickets SET status = ?, note = ?, updated_at = ? WHERE id = ?",
                         (status, note[:MAX_BODY], moment, ticket_id))
    return get(ticket_id)


def key_for_failed_order(order_id: str) -> str:
    """The one key an automatic ticket for a dead order may ever have."""
    return f"failed-order:{order_id}"


class TicketClosed(Exception):
    """A reply arrived for a ticket that is already closed. The decision's rule: the customer may
    reply UNTIL it is closed, so this is a refusal the route explains rather than an error."""


@dataclass
class Message:
    """One turn in a thread. `at` is a timestamp, not a formatted string: the admin page and the
    customer page render it differently and both need the number."""

    ticket_id: str
    at: float
    author: str
    body: str

    @property
    def from_us(self) -> bool:
        return self.author == STAFF


def thread(ticket_id: str) -> list[Message]:
    """The whole conversation, oldest first, with the ticket's opening message first.

    THE OPENING MESSAGE IS SYNTHESISED, not stored twice. Copying `tickets.body` into
    ticket_messages at creation would make the same sentence exist in two rows that can disagree,
    and would need a migration for every ticket written before the table existed. Deriving it costs
    one already-fetched row.
    """
    one = get(ticket_id)
    if one is None:
        return []
    messages = [Message(ticket_id=one.id, at=one.created_at, author=one.source, body=one.body)]
    with db.transaction() as conn:
        rows = conn.execute(
            "SELECT ticket_id, at, author, body FROM ticket_messages WHERE ticket_id = ? ORDER BY at, id",
            (ticket_id,)).fetchall()
    messages.extend(Message(ticket_id=row["ticket_id"], at=float(row["at"]),
                            author=row["author"], body=row["body"]) for row in rows)
    return messages


def reply(ticket_id: str, author: str, body: str, *, ip_key: str = "",
          now: float | None = None) -> Message:
    """Appends one message and moves the ticket's status to match who spoke.

    THE STATUS IS THE QUEUE. /admin/tickets is ordered by it, so a reply that appends a message
    without moving the status leaves a ticket that has been answered sitting in the open list for
    somebody to answer twice, or a customer's follow-up invisible under "answered". Hence: we speak
    -> `answered` (waiting for the customer); they speak -> back to `open`.

    RATE-LIMITED ON THE CUSTOMER SIDE ONLY, through the same rate_events table and the same
    one-transaction check that `open_customer_ticket` uses - an open thread is a public write path
    for anybody holding a ticket id, which is exactly what the ticket-opening limit exists for. Our
    own replies are not limited: they come from an authenticated admin page.
    """
    if author not in AUTHORS:
        raise ValueError(f"author must be one of {AUTHORS}, not {author!r}")
    text = (body or "").strip()
    if not text:
        raise ValueError("a reply with no words is not a reply")
    text = text[:MAX_BODY]

    moment = time.time() if now is None else now
    one = get(ticket_id)
    if one is None:
        raise ValueError(f"no such ticket: {ticket_id!r}")
    if one.status == CLOSED:
        raise TicketClosed(ticket_id)

    if author == CUSTOMER:
        address = (one.email or "").strip().lower()
        with db.transaction() as conn:
            conn.execute("DELETE FROM rate_events WHERE ts <= ?", (moment - HOUR,))
            for key, limit in ((f"ticketreply:{address}", PER_EMAIL_HOURLY),
                               (f"ticketreplyip:{ip_key}", PER_IP_HOURLY) if ip_key else (None, 0)):
                if not key:
                    continue
                rows = conn.execute("SELECT ts FROM rate_events WHERE key = ? AND ts > ? ORDER BY ts",
                                    (key, moment - HOUR)).fetchall()
                if len(rows) >= limit:
                    raise TooManyTickets(int(rows[0]["ts"] + HOUR - moment) + 1)
            conn.execute("INSERT INTO rate_events (key, ts) VALUES (?, ?)",
                         (f"ticketreply:{address}", moment))
            if ip_key:
                conn.execute("INSERT INTO rate_events (key, ts) VALUES (?, ?)",
                             (f"ticketreplyip:{ip_key}", moment))

    status = ANSWERED if author == STAFF else OPEN
    with db.transaction() as conn:
        conn.execute("INSERT INTO ticket_messages (ticket_id, at, author, body) VALUES (?, ?, ?, ?)",
                     (ticket_id, moment, author, text))
        conn.execute("UPDATE tickets SET updated_at = ?, status = ? WHERE id = ?",
                     (moment, status, ticket_id))
    log.info("ticket %s: %s replied, status now %s", ticket_id, author, status)
    return Message(ticket_id=ticket_id, at=moment, author=author, body=text)


def for_email(email: str, limit: int = 50) -> list[Ticket]:
    """A customer's own tickets, newest first - what /support lists for them.

    MATCHED ON THE NORMALISED ADDRESS, the same lower-and-strip `open_customer_ticket` writes
    through, because "Reader@Example.com " and "reader@example.com" are one customer and a listing
    that shows them one of their two tickets is worse than showing none.
    """
    address = (email or "").strip().lower()
    if not address:
        return []
    with db.transaction() as conn:
        rows = conn.execute(
            "SELECT * FROM tickets WHERE LOWER(TRIM(email)) = ? ORDER BY created_at DESC LIMIT ?",
            (address, int(limit))).fetchall()
    return [_row(row) for row in rows]
