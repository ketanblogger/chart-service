"""/admin/tickets - the support queue, and the only place an automatic ticket becomes visible.

WHY THIS PAGE IS NOT OPTIONAL. app/tickets.py opens a ticket by itself whenever a paid order cannot be
fulfilled. Without a screen, those accumulate in a table nobody opens - which is the exact failure the
ticket system was built to end, moved one step along: a problem recorded is not a problem noticed. The
queue defaults to OPEN FIRST for the same reason; a complete archive sorted by date would bury the one
thing that still needs a person.

NO JAVASCRIPT AND NO MULTIPART, following app/admin/offers_web.py and work_report_web.py: a plain
urlencoded form parsed with stdlib, because adding python-multipart to a live commercial site for one
admin page is the wrong trade.

IT WRITES `tickets`, AND IT CREDITS A WALLET - the second by decision 36, which asks that a credit be
issuable from the conversation it was agreed in. The narrow exception offers_web takes is argued the
same way: a status is a decision about whether a customer still needs an answer, and that cannot need
a deploy. It cannot touch an order, a price or a customer record. Every write is audited by actor.

The credit does NOT write the ledger here. It calls app/payments/wallet.py, which owns the entry, the
idempotency key and the balance; this module supplies an amount and a reason and records who did it.
That boundary is the point: money has one gatekeeper, and an admin screen is not it.

WHAT IT DELIBERATELY DOES NOT SHOW: anything read out of the order. A ticket carries an address, an
order id and the customer's own words; the order's error, chart and birth details stay on
/admin/orders/<id>, one copy, one screen. The link is right there on the row.
"""
from __future__ import annotations

import time
from urllib.parse import parse_qs

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app import mailer, tickets
from app.admin import audit, auth

router = APIRouter(prefix="/admin/tickets")

PATH = "/admin/tickets"


async def _posted(request: Request) -> dict[str, str]:
    """The fields of a plain urlencoded form. See the module docstring for why it is parsed by hand."""
    raw = (await request.body()).decode("utf-8", "replace")
    return {key: values[-1] for key, values in parse_qs(raw, keep_blank_values=True).items()}


def _view(status: str = "", notice: str = "") -> dict:
    """What the template draws. `status` empty means the default queue: open first, then the rest."""
    wanted = status if status in tickets.STATUSES else ""
    now = time.time()
    rows = tickets.listing(wanted or None, limit=200)
    return {
        "rows": [{
            "id": one.id,
            # The reference the CUSTOMER quotes. Without it on this screen, somebody writing
            # "about RK-T-00042" sends the person reading it hunting through a list keyed on
            # something the customer has never seen.
            "reference": one.reference or one.id,
            "status": one.status,
            "status_label": status_label(one.status),
            "source": one.source,
            "automatic": one.automatic,
            "email": one.email,
            "order_id": one.order_id,
            "order_path": f"/admin/orders/{one.order_id}" if one.order_id else "",
            "language": one.language,
            "subject": one.subject,
            "body": one.body,
            "note": one.note,
            "when": _when(one.created_at),
            # HOW LONG THEY HAVE BEEN WAITING, and whether we have broken the promise the support
            # page makes them. The page now says "we reply within 24 hours" in three languages;
            # a queue that cannot show which tickets are past that turns the promise into a
            # sentence nobody can act on.
            #
            # Measured on `updated_at`, not `created_at`: a ticket we answered an hour ago has not
            # been waiting three days, and colouring it red would teach the reader to ignore red.
            # An ANSWERED ticket is waiting on the customer, so it is never overdue.
            "age": _age(one.updated_at, now),
            # THE WHOLE CONVERSATION, not just the opening message. The customer can reply at
            # /support, and this screen showed only `body` - so somebody answering here could not
            # see what the customer had said since, and would answer a question that had already
            # been withdrawn or restated. Replying blind to a conversation you cannot read is worse
            # than having no reply box.
            "thread": [{"from_us": m.from_us, "when": _when(m.at), "body": m.body}
                       for m in tickets.thread(one.id)],
            # THE LINKED ORDER'S STATUS, which decision 36 asks for: "is it paid, did it deliver"
            # is the first thing anybody reads a support ticket wanting to know. Status and
            # fulfilment only - the error, the chart and the birth details stay on the order page.
            "order_state": _order_state(one.order_id),
            "overdue": one.status == tickets.OPEN and (now - one.updated_at) > OVERDUE_SECONDS,
        } for one in rows],
        "counts": tickets.counts(),
        "filter": wanted,
        "statuses": tickets.STATUSES,
        "status_labels": {k: status_label(k) for k in tickets.STATUSES},
        "notice": notice,
    }


#: The promise app/web/support.py makes the customer, in seconds. One constant, so the screen and
#: the sentence cannot drift apart.
#: The words decision 36 uses, against the words the database uses. `answered` is accurate from our
#: side and misleading from the reader's: the question this screen answers is "who is this waiting
#: on", and "answered" does not say "them, not you". The stored values do not change - renaming a
#: status column to improve a label is how an archive stops matching its own history.
STATUS_LABELS = {"open": "open", "answered": "waiting for customer", "closed": "resolved"}


def status_label(status: str) -> str:
    return STATUS_LABELS.get(status, status)


OVERDUE_SECONDS = 24 * 3600


def _order_state(order_id: str | None) -> str:
    """"paid, delivered" or "paid, FAILED" for the order a ticket is about; "" when there is none.

    DELIBERATELY NOT THE WHOLE ORDER. A ticket carries an address and the customer's own words; the
    order's error text, chart and birth details stay on /admin/orders/<id>, one copy, one screen -
    which is this module's existing rule and the reason guardrail (4) asks that birth details not
    appear in a ticket.
    """
    if not order_id:
        return ""
    from app.payments import store

    order = store.get_order(order_id)
    if order is None:
        return "not in the database"
    if order["status"] != "paid":
        return str(order["status"])
    delivered = {"ready": "delivered", "failed": "FAILED", "generating": "generating",
                 "pending": "not started yet"}.get(order["fulfilment"], order["fulfilment"])
    return f"paid, {delivered}"


def _age(at: float, now: float) -> str:
    """How long it has been waiting, in the largest unit that is still honest."""
    seconds = max(0.0, now - at)
    if seconds < 3600:
        return f"{int(seconds // 60)}m"
    # HOURS UP TO 48, not 24. The threshold this screen exists to police is 24 hours, and "1d"
    # rounds 25 hours and 47 hours to the same word - so the reader cannot tell a promise just
    # broken from one broken almost twice over, which is the whole ordering they need.
    if seconds < 48 * 3600:
        return f"{int(seconds // 3600)}h"
    return f"{int(seconds // 86400)}d"


def _when(at: float) -> str:
    """IST, through metrics.to_ist - the same conversion app/admin/alerts.py uses for a timestamp, so
    this screen cannot disagree with the alert about when something happened."""
    from app.admin import metrics

    return metrics.to_ist(float(at)).strftime("%d %b %H:%M")


def _render(request: Request, actor: str, view: dict, status: int = 200) -> HTMLResponse:
    """Through app/admin/routes._page, not a second renderer - the admin base needs the nav, the
    actor, the IST clock and the insecure-transport warning, and a parallel context here is how one
    admin page ends up without the warning the others have."""
    from app.admin.routes import _page

    response = _page(request, actor, "tickets", "tickets.html", {"view": view, "path": PATH})
    response.status_code = status
    return response


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
def tickets_page(request: Request) -> HTMLResponse:
    actor = auth.require_admin(request)
    return _render(request, actor,
                   _view(request.query_params.get("status", ""),
                         request.query_params.get("saved", "")[:200]))


@router.post("/reply")
async def reply(request: Request):
    """Answer a customer in their own thread, and e-mail them that we have.

    THE THREAD IS WRITTEN FIRST AND THE E-MAIL SECOND, deliberately. The reply the customer can
    open at /support is the record; the e-mail is a notification that one exists. If the order were
    reversed, a provider outage would mean we had told them nothing AND stored nothing, and the
    person answering would have no way to tell which.

    A FAILED E-MAIL IS REPORTED, not swallowed. `send_recorded` returns the provider's id for a
    message it accepted, which is the only thing to look up when a customer says it never arrived -
    so a failure says so on the page rather than leaving the admin believing it went out. The reply
    itself still stands, because it is already in the thread they can read.
    """
    actor = auth.require_admin(request)
    posted = await _posted(request)
    ticket_id = (posted.get("id") or "").strip()
    body = (posted.get("body") or "").strip()

    one = tickets.get(ticket_id)
    if one is None:
        return _render(request, actor, _view(notice="No such ticket."), status=400)
    if not body:
        return _render(request, actor, _view(notice="A reply needs some words."), status=400)

    try:
        tickets.reply(ticket_id, tickets.STAFF, body)
    except tickets.TicketClosed:
        return _render(request, actor,
                       _view(notice="That ticket is closed; reopen it before replying."), status=400)

    audit.record(actor, "ticket-reply", ticket_id, f"{len(body)} chars: {one.subject[:60]}")

    sent = mailer.send_recorded(
        one.email,
        f"Re: {one.subject}" if one.subject else "About your support request",
        f"{body}\n\n--\nYou can read the whole conversation and reply at "
        # THE REFERENCE THEY CAN SEE, not the internal id. tkt_<hex> appears nowhere a customer
        # looks, so quoting it at them in an e-mail asks them to repeat a string they cannot find
        # on their own page - and leaves the person searching the queue for it empty-handed.
        f"https://rashikundli.com/support\nTicket {one.reference or ticket_id}\n")
    if not sent.ok:
        return RedirectResponse(
            f"{PATH}?saved=Reply+saved+in+the+thread+but+the+e-mail+FAILED:+"
            f"{(sent.detail or 'no detail')[:80].replace(' ', '+')}", status_code=303)
    return RedirectResponse(f"{PATH}?saved=Replied+and+e-mailed.", status_code=303)


#: The most one quick action may credit, in paise. NOT a policy about generosity - it is a typo
#: guard. "5000" typed where "500" was meant is a mistake this page should refuse rather than
#: perform, and anything genuinely larger belongs on the wallet screen where the person has to mean
#: it. Raise it by decision, not by habit.
MAX_CREDIT_PAISE = 500_000


def _credit_key(ticket_id: str, paise: int, reason: str) -> str:
    """The idempotency key, and the link back to the ticket in one string.

    IT INCLUDES THE AMOUNT AND THE REASON, not just the ticket. Keyed on the ticket alone, a second
    credit on the same ticket would be silently swallowed as a replay - and a customer with two
    separate problems on one thread would be paid once. Keyed as it is, a double-click or a
    refreshed form credits exactly once, while a deliberate second credit needs a different amount
    or a different reason, which is a sentence the person should be writing anyway.

    The ticket id in the key is also how the ledger entry is linked to the ticket without a new
    column: `SELECT * FROM wallet_entries WHERE key LIKE 'ticket:<id>:%'` finds every credit that
    came out of one conversation.
    """
    import hashlib

    digest = hashlib.sha256(reason.strip().lower().encode("utf-8")).hexdigest()[:12]
    return f"ticket:{ticket_id}:{paise}:{digest}"


@router.post("/refulfil")
async def refulfil_from_ticket(request: Request):
    """Try the delivery again for the order this ticket is about.

    `service.fulfil(force=True)` is the existing entry point and is documented safe to call any
    number of times: an order already `ready` is refused by `needs_work` whatever force says, so
    this cannot deliver twice. What force buys is the thing an admin actually needs - it ignores the
    retry timer and a `failed` order whose automatic attempts are spent, which is exactly the order
    a customer is writing in about.

    BUT FORCE ALSO IGNORES A LIVE LEASE, by design, for the admin CLI where a person is watching.
    As a button that is a hazard: the queue page a person is looking at can be a minute old, so they
    would click "try again" on an order that is generating right now and start a second generation
    of it, paying twice for the same LLM work. So a live lease is refused here with a message saying
    how long is left. That check and the claim are not one transaction - a lease taken in the
    microseconds between them would still get through - but it closes the case that actually
    happens, which is a stale page, not a photo finish.
    """
    from app.payments import service, store

    actor = auth.require_admin(request)
    posted = await _posted(request)
    ticket_id = (posted.get("id") or "").strip()

    one = tickets.get(ticket_id)
    if one is None:
        return _render(request, actor, _view(notice="No such ticket."), status=400)
    if not one.order_id:
        return _render(request, actor,
                       _view(notice="That ticket is not about an order."), status=400)
    order = store.get_order(one.order_id)
    if order is None:
        return _render(request, actor,
                       _view(notice=f"Order {one.order_id} is not in the database."), status=400)
    if order["status"] != "paid":
        return _render(request, actor,
                       _view(notice=f"Order {one.order_id} is {order['status']}, not paid - there "
                                    f"is nothing to deliver."), status=400)
    if order["fulfilment"] == "ready":
        return _render(request, actor,
                       _view(notice="That order is already delivered. Check the order page before "
                                    "re-running it."), status=400)
    left = int(order["lease_until"] - time.time())
    if order["fulfilment"] == "generating" and left > 0:
        return _render(request, actor,
                       _view(notice=f"It is generating right now ({left}s of lease left). Wait for "
                                    f"it rather than starting a second one."), status=409)

    audit.record(actor, "ticket-refulfil", ticket_id, f"order {one.order_id}")
    service.fulfil(order, force=True)
    return RedirectResponse(f"{PATH}?saved=Delivery+started+again+for+{one.order_id}.",
                            status_code=303)


@router.post("/credit")
async def credit_from_ticket(request: Request):
    """Put money in the customer's wallet from the conversation it was agreed in.

    WHY THIS LIVES HERE AT ALL, when this module's rule is that it writes only `tickets`: the
    alternative is reading the address off the ticket, opening the wallet screen, pasting it, and
    typing the reason again - four steps across two pages, each one a chance to credit the wrong
    person. The money still goes through app/payments/wallet.py, which owns the ledger, the
    idempotency key and the balance; this page supplies an amount and a reason and records who did
    it. It does not touch wallet_entries itself.

    THE CUSTOMER IS TOLD, in the thread. A credit nobody mentions is money we spent on nobody's
    goodwill: they find a changed balance with no explanation, which is worse than silence because
    now they have to ask what it was.
    """
    from app.payments import wallet

    actor = auth.require_admin(request)
    posted = await _posted(request)
    ticket_id = (posted.get("id") or "").strip()
    reason = (posted.get("reason") or "").strip()[:200]
    raw = (posted.get("rupees") or "").strip()

    one = tickets.get(ticket_id)
    if one is None:
        return _render(request, actor, _view(notice="No such ticket."), status=400)
    if not reason:
        return _render(request, actor,
                       _view(notice="A credit needs a reason - it goes in the ledger and in the "
                                    "thread the customer reads."), status=400)
    try:
        # int(), not float(): paise arithmetic on a float is how 199.99 becomes 19998.
        rupees = int(raw)
    except ValueError:
        return _render(request, actor,
                       _view(notice=f"{raw!r} is not a whole number of rupees."), status=400)
    paise = rupees * 100
    if paise <= 0:
        return _render(request, actor, _view(notice="A credit must be positive."), status=400)
    if paise > MAX_CREDIT_PAISE:
        return _render(request, actor,
                       _view(notice=f"That is over the {MAX_CREDIT_PAISE // 100} rupee limit for "
                                    f"this button. Use the wallet screen if you mean it."),
                       status=400)

    reference = one.reference or ticket_id
    entry = wallet.credit(one.email, paise, wallet.GOODWILL,
                          _credit_key(ticket_id, paise, reason),
                          note=f"{reference}: {reason}", order_id=one.order_id or None)

    # None means the identical credit was already made - a double-click, a refresh, a second tab.
    # It is not an error and must not credit again, but it must not claim to have credited either,
    # or the person reading the page will believe two credits went out.
    if entry is None:
        audit.record(actor, "ticket-credit-replay", ticket_id, f"{rupees} INR: {reason[:60]}")
        return RedirectResponse(f"{PATH}?saved=Already+credited+-+nothing+sent+twice.",
                                status_code=303)

    audit.record(actor, "ticket-credit", ticket_id, f"{rupees} INR: {reason[:60]}")
    note = f"We have added {rupees} rupees to your RashiKundli wallet: {reason}"
    try:
        tickets.reply(ticket_id, tickets.STAFF, note)
    except tickets.TicketClosed:
        pass          # the money is in; a closed thread is no reason to undo it

    # AND WE TELL THEM, by e-mail, exactly as a reply is told. A credit that exists only in a
    # thread reaches the customer only if they happen to open the page - so the money would be
    # sitting in their wallet, unexplained, discovered at the next purchase if at all. That is the
    # same "spent on nobody's goodwill" the thread note exists to prevent, one step further out.
    #
    # The CREDIT IS ALREADY MADE, so a failed e-mail may not undo or repeat it: the page says the
    # send failed and the money stays put, which is the honest pair of facts.
    sent = mailer.send_recorded(
        one.email,
        f"A credit on your RashiKundli account ({reference})",
        f"{note}\n\nYou can see your balance and the whole conversation at "
        f"https://rashikundli.com/support\nTicket {reference}\n")
    if not sent.ok:
        return RedirectResponse(
            f"{PATH}?saved=Credited+{rupees}+INR+but+the+e-mail+FAILED:+"
            f"{(sent.detail or 'no detail')[:80].replace(' ', '+')}", status_code=303)
    return RedirectResponse(f"{PATH}?saved=Credited+{rupees}+INR,+told+them,+and+noted+it+in+the"
                            f"+thread.", status_code=303)


@router.post("/status")
async def set_status(request: Request):
    actor = auth.require_admin(request)
    posted = await _posted(request)
    ticket_id = (posted.get("id") or "").strip()
    wanted = (posted.get("status") or "").strip()
    note = (posted.get("note") or "").strip()

    one = tickets.get(ticket_id)
    if one is None or wanted not in tickets.STATUSES:
        return _render(request, actor, _view(notice="No such ticket, or no such status."), status=400)

    tickets.set_status(ticket_id, wanted, note=note or None)
    # The subject, never the body: an audit line is read in a list and the customer's whole message
    # does not belong in one. `subject` is already short by construction.
    audit.record(actor, "ticket-status", ticket_id,
                 f"{one.status} -> {wanted}: {one.subject[:60]}")
    return RedirectResponse(f"{PATH}?saved=Ticket+marked+{wanted}.", status_code=303)
