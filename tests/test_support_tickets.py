"""Support tickets: the place a problem sits until somebody closes it.

A paid order failed six times and nobody knew for about twenty-five hours. The customer's only route
to us was an address printed in a policy page, so their problem lived in an inbox - no state, no
owner, nothing that could be counted. These tests hold the two things that make the replacement worth
having: a failed order opens its OWN ticket, and it opens exactly one however often the sweep runs.
"""
import time

import pytest

from app import db, tickets


@pytest.fixture(autouse=True)
def _clean():
    with db.transaction() as conn:
        conn.execute("DELETE FROM tickets")
    yield


def test_a_customer_can_write_twice_because_they_wrote_twice():
    """No key on a customer ticket, deliberately. A person who writes again has written again, and we
    are not the judge of whether their second message was necessary - silently swallowing it is how a
    support queue teaches people that writing to it does nothing."""
    first = tickets.open_ticket("buyer@example.invalid", "No report", "I paid and got nothing.")
    second = tickets.open_ticket("buyer@example.invalid", "Still nothing", "It has been a day.")
    assert first and second and first.id != second.id
    assert tickets.counts()["open"] == 2


def test_an_automatic_ticket_for_one_order_opens_exactly_once():
    """THE PROPERTY THE TIMER DEPENDS ON. The sweep that finds unfulfillable orders runs every fifteen
    minutes; without this it would open a ticket every fifteen minutes for the same dead order - 96 a
    day for one problem, which is an inbox nobody reads. The UNIQUE key decides, not the caller."""
    key = tickets.key_for_failed_order("ord_dead")
    made = [tickets.open_ticket("buyer@example.invalid", "Failed", "n", order_id="ord_dead",
                                source=tickets.AUTOMATIC, key=key) for _ in range(96)]
    assert sum(1 for one in made if one is not None) == 1
    assert len(tickets.for_order("ord_dead")) == 1


def test_a_second_order_gets_its_own_ticket():
    """The key is per ORDER, not per customer: the same buyer's two failures are two problems."""
    for order_id in ("ord_a", "ord_b"):
        tickets.open_ticket("buyer@example.invalid", "Failed", "n", order_id=order_id,
                            source=tickets.AUTOMATIC, key=tickets.key_for_failed_order(order_id))
    assert tickets.counts()["open"] == 2


def test_open_tickets_come_first_because_that_is_what_the_screen_is_for():
    older = tickets.open_ticket("a@example.invalid", "old", "x", now=time.time() - 9000)
    newer = tickets.open_ticket("b@example.invalid", "new", "y")
    tickets.set_status(newer.id, tickets.CLOSED)
    assert [one.id for one in tickets.listing()][0] == older.id


def test_a_ticket_refuses_to_be_opened_with_nothing_in_it():
    with pytest.raises(ValueError):
        tickets.open_ticket("", "subject", "body")
    with pytest.raises(ValueError):
        tickets.open_ticket("a@example.invalid", "subject", "   ")


def test_long_input_is_cut_rather_than_stored_whole():
    one = tickets.open_ticket("a@example.invalid", "s" * 500, "b" * 99999)
    assert len(one.subject) <= tickets.MAX_SUBJECT and len(one.body) <= tickets.MAX_BODY


# ---- the automatic half, through settle() -------------------------------------------------------


def test_a_failed_paid_order_opens_its_own_ticket(monkeypatch):
    """The point of the whole thing: the first person who knows is not the customer."""
    from app.payments import settle

    order = {"id": "ord_auto1", "email": "buyer@example.invalid", "amount_paise": 9900,
             "language": "hi", "error": "ValueError: boom"}
    settle._raise_ticket(order, "refunded to wallet after fulfilment gave up")
    made = tickets.for_order("ord_auto1")
    assert len(made) == 1 and made[0].automatic and made[0].language == "hi"


def test_the_ticket_carries_no_error_text_and_so_no_birth_date():
    """NOT FUSSINESS. The failure that prompted all of this read "end 2026-12-01 must be after start
    2026-12-06" - a message that names the customer's BIRTH DATE, because both ends of that range are
    computed from it. A ticket that pasted the error in would copy a date of birth into a second table
    for no gain, when /admin/orders/<id> already shows it to the one person allowed to see it."""
    from app.payments import settle

    order = {"id": "ord_auto2", "email": "buyer@example.invalid", "amount_paise": 9900,
             "language": "en",
             "error": "ValueError: end 2026-12-01 must be after start 2026-12-06"}
    settle._raise_ticket(order, "refunded to wallet after fulfilment gave up")
    one = tickets.for_order("ord_auto2")[0]
    # NEITHER FIELD may carry it: `note` is admin-only, but a date of birth copied into a second
    # table is a date of birth in a second table whoever reads it.
    for leaked in ("2026-12-06", "2026-12-01", "ValueError"):
        assert leaked not in one.body, f"the ticket body leaked {leaked}"
        assert leaked not in one.note, f"the ticket note leaked {leaked}"
    # and it must still say where the error IS - in `note`, which only /admin/tickets shows. It
    # used to be in `body`, which is the first message of the thread the CUSTOMER reads, so the
    # person whose order had just failed was shown our internal pointer about them.
    assert "/admin/orders/ord_auto2" in one.note, "the pointer was lost rather than moved"
    assert "/admin/orders" not in one.body, "the admin pointer is still in the customer's thread"


def test_a_broken_ticket_system_can_never_stop_a_refund(monkeypatch):
    """A support ticket that aborted the refund sweep would be a worse bug than the one it reports."""
    from app.payments import settle

    def explode(*args, **kwargs):
        raise RuntimeError("tickets are down")

    monkeypatch.setattr(tickets, "open_ticket", explode)
    settle._raise_ticket({"id": "ord_auto3", "email": "buyer@example.invalid"}, "x")  # must not raise


def test_an_order_with_no_address_raises_nothing():
    """There is nobody to write to and nothing to key on; the alert is the honest outcome there."""
    from app.payments import settle

    settle._raise_ticket({"id": "ord_auto4", "email": "", "amount_paise": 9900}, "x")
    assert tickets.counts()["open"] == 0


# --- the thread ---------------------------------------------------------------------------------
#
# A ticket used to be one `body`: the customer could reach us and then never see an answer, because
# the reply went out as an e-mail and left nothing they could open. These cover the conversation.


def test_a_new_ticket_already_reads_as_a_thread():
    """THE OPENING MESSAGE IS NOT STORED TWICE. `thread()` derives it from the ticket's own body, so
    every ticket written before ticket_messages existed still reads as a complete conversation and
    no migration has to run. If that derivation were dropped, an old ticket would open empty."""
    one = tickets.open_customer_ticket("reader@example.test", "Report not received",
                                       "I paid an hour ago and nothing arrived.")
    conversation = tickets.thread(one.id)
    assert len(conversation) == 1
    assert conversation[0].body == "I paid an hour ago and nothing arrived."
    assert conversation[0].author == tickets.CUSTOMER
    assert conversation[0].from_us is False
    assert conversation[0].at == one.created_at


def test_our_reply_appears_in_the_thread_and_moves_the_ticket_out_of_the_open_queue():
    """THE STATUS IS THE QUEUE. /admin/tickets is ordered by it, so appending a message without
    moving the status leaves an answered ticket sitting in the open list to be answered twice."""
    one = tickets.open_customer_ticket("reader@example.test", "Wrong birth details",
                                       "The time of birth on my report is wrong.")
    assert tickets.get(one.id).status == tickets.OPEN

    tickets.reply(one.id, tickets.STAFF, "We have corrected it and re-run the report.")
    conversation = tickets.thread(one.id)
    assert [m.author for m in conversation] == [tickets.CUSTOMER, tickets.STAFF]
    assert conversation[-1].from_us is True
    assert tickets.get(one.id).status == tickets.ANSWERED


def test_the_customer_answering_puts_it_back_in_the_open_queue():
    """The other direction, which is the one that strands people: a follow-up that left the status
    on `answered` would sit under a heading saying we had already dealt with it."""
    one = tickets.open_customer_ticket("reader@example.test", "Payment or wallet",
                                       "My wallet was debited twice.")
    tickets.reply(one.id, tickets.STAFF, "Could you send the two timestamps?")
    assert tickets.get(one.id).status == tickets.ANSWERED

    tickets.reply(one.id, tickets.CUSTOMER, "10:42 and 10:44 this morning.")
    assert tickets.get(one.id).status == tickets.OPEN
    assert len(tickets.thread(one.id)) == 3


def test_a_closed_ticket_takes_no_more_replies():
    """The decision's rule is that a customer may reply UNTIL it is closed. A refusal, not a crash:
    the route turns it into a sentence in their own language."""
    one = tickets.open_customer_ticket("reader@example.test", "Refund", "Please refund this order.")
    tickets.set_status(one.id, tickets.CLOSED)
    with pytest.raises(tickets.TicketClosed):
        tickets.reply(one.id, tickets.CUSTOMER, "Actually, one more thing.")
    assert len(tickets.thread(one.id)) == 1


def test_an_empty_reply_is_not_a_reply():
    one = tickets.open_customer_ticket("reader@example.test", "Other", "A question.")
    for blank in ("", "   ", "\n\t "):
        with pytest.raises(ValueError):
            tickets.reply(one.id, tickets.CUSTOMER, blank)
    assert len(tickets.thread(one.id)) == 1


def test_an_unknown_author_is_refused_rather_than_stored():
    """`author` decides which side of the conversation a message is drawn on and what the status
    becomes. A typo stored as-is would render as neither."""
    one = tickets.open_customer_ticket("reader@example.test", "Other", "A question.")
    with pytest.raises(ValueError):
        tickets.reply(one.id, "admin", "typo for staff")


def test_a_reply_is_capped_at_the_same_length_as_a_ticket():
    one = tickets.open_customer_ticket("reader@example.test", "Other", "A question.")
    message = tickets.reply(one.id, tickets.CUSTOMER, "x" * (tickets.MAX_BODY + 500))
    assert len(message.body) == tickets.MAX_BODY
    assert len(tickets.thread(one.id)[-1].body) == tickets.MAX_BODY


def test_replies_are_rate_limited_on_the_customer_side_but_not_ours():
    """An open thread is a public write path for anybody holding a ticket id, which is what the
    ticket-opening limit already exists for. Our own replies come from an authenticated page."""
    one = tickets.open_customer_ticket("reader@example.test", "Other", "A question.")
    for n in range(tickets.PER_EMAIL_HOURLY):
        tickets.reply(one.id, tickets.CUSTOMER, f"follow-up {n}")
    with pytest.raises(tickets.TooManyTickets):
        tickets.reply(one.id, tickets.CUSTOMER, "one too many")
    # ours still goes through on the same ticket
    tickets.reply(one.id, tickets.STAFF, "Answering now.")
    assert tickets.thread(one.id)[-1].from_us is True


def test_a_customer_sees_their_own_tickets_and_only_those():
    """What /support lists. MATCHED ON THE NORMALISED ADDRESS, the same lower-and-strip the writer
    uses: "Reader@Example.test " and "reader@example.test" are one customer, and showing them one of
    their two tickets is worse than showing none."""
    mine_a = tickets.open_customer_ticket("reader@example.test", "Refund", "First problem.")
    mine_b = tickets.open_customer_ticket(" Reader@Example.test ", "Other", "Second problem.")
    theirs = tickets.open_customer_ticket("someone@example.test", "Other", "Not mine.")

    ids = [t.id for t in tickets.for_email("reader@example.test")]
    assert mine_a.id in ids and mine_b.id in ids
    assert theirs.id not in ids
    assert [t.id for t in tickets.for_email("READER@example.test ")] == ids
    assert tickets.for_email("") == []


def test_a_thread_for_a_ticket_that_does_not_exist_is_empty_not_an_error():
    assert tickets.thread("tkt_nothing") == []
    with pytest.raises(ValueError):
        tickets.reply("tkt_nothing", tickets.STAFF, "into the void")


# --- the human reference -------------------------------------------------------------------------


def test_each_ticket_gets_the_reference_a_customer_can_quote():
    a = tickets.open_customer_ticket("a@example.test", "Refund", "first")
    b = tickets.open_customer_ticket("b@example.test", "Other", "second")
    assert a.reference == "RK-T-00001"
    assert b.reference == "RK-T-00002"
    assert tickets.get(a.id).reference == "RK-T-00001"


def test_the_reference_is_not_the_primary_key():
    """`id` stays tkt_<hex>: it is already in rows, forms and links, and re-keying a live table to
    get a prettier string is a migration bought for nothing."""
    one = tickets.open_customer_ticket("a@example.test", "Other", "a message")
    assert one.id.startswith("tkt_")
    assert one.reference != one.id


def test_a_number_is_never_reused_even_when_its_ticket_is_deleted():
    """The counter is a row, not MAX(reference). Deriving it is how a series silently restarts and
    two tickets end up quoting the same number at two different customers."""
    first = tickets.open_customer_ticket("a@example.test", "Other", "first")
    with db.transaction() as conn:
        conn.execute("DELETE FROM tickets WHERE id = ?", (first.id,))
    second = tickets.open_customer_ticket("b@example.test", "Other", "second")
    assert second.reference != first.reference
    assert second.reference == "RK-T-00002"


def test_the_automatic_ticket_gets_one_too():
    """A failed order's ticket is the one most likely to be quoted back at us, because it is the one
    the customer never asked for and wants explained."""
    one = tickets.open_ticket("a@example.test", "Order failed", "automatic", source=tickets.AUTOMATIC,
                              key=tickets.key_for_failed_order("ord_abc"))
    assert one is not None and one.reference == "RK-T-00001"
    # and the idempotent second attempt neither opens a ticket nor burns a number
    again = tickets.open_ticket("a@example.test", "Order failed", "automatic",
                                source=tickets.AUTOMATIC, key=tickets.key_for_failed_order("ord_abc"))
    assert again is None
    nxt = tickets.open_customer_ticket("b@example.test", "Other", "next")
    assert nxt.reference == "RK-T-00002", "a refused duplicate consumed a reference"


# --- somebody is actually told ------------------------------------------------------------------


def test_a_new_ticket_tells_the_owner_once(monkeypatch):
    """The order that prompted decision 36 sat twenty-five hours because nothing told anybody. A
    ticket nobody is told about is that same silence with a database row in it."""
    sent = []
    monkeypatch.setattr("app.admin.alerts.email_delivery",
                        lambda subject, body: sent.append((subject, body)) or True)
    one = tickets.open_customer_ticket("a@example.test", "Refund", "My order failed.")
    assert tickets.notify_owner(one) is True
    assert len(sent) == 1
    subject, body = sent[0]
    assert one.reference in body, body
    assert "a@example.test" in body


def test_the_automatic_ticket_notifies_on_the_first_sweep_only(monkeypatch):
    """`_raise_ticket` runs on a TIMER. Notifying when the idempotent key refuses a duplicate would
    mail him every sweep until somebody closed the ticket - which is how a person learns to ignore
    the alert that matters."""
    from app.payments import settle

    sent = []
    monkeypatch.setattr("app.admin.alerts.email_delivery",
                        lambda subject, body: sent.append(subject) or True)
    order = {"id": "ord_sweep", "email": "a@example.test", "language": "en"}
    settle._raise_ticket(order, "could not be delivered")
    settle._raise_ticket(order, "could not be delivered")
    settle._raise_ticket(order, "could not be delivered")
    assert len(sent) == 1, f"three sweeps sent {len(sent)} e-mails"


def test_a_mail_failure_never_loses_the_ticket(monkeypatch):
    """The customer has been heard and their message is stored. Answering them with an error
    because OUR notification broke would only make them send it again."""
    def explode(subject, body):
        raise RuntimeError("the mail provider is down")

    monkeypatch.setattr("app.admin.alerts.email_delivery", explode)
    one = tickets.open_customer_ticket("a@example.test", "Refund", "My order failed.")
    assert tickets.notify_owner(one) is False      # swallowed, not raised
    assert tickets.get(one.id) is not None         # and the ticket is still there


# --- the numbers the decision actually names ------------------------------------------------------


def test_five_tickets_a_day_not_five_an_hour():
    """DECISION 36 SAYS FIVE A DAY. The limit was five an HOUR, so one address could open a hundred
    and twenty in a day - more permissive than what was asked for, which is the kind of divergence
    nobody notices until the table is full."""
    for i in range(5):
        assert tickets.open_customer_ticket("a@example.test", "Other", f"message {i}")
    with pytest.raises(tickets.TooManyTickets) as refused:
        tickets.open_customer_ticket("a@example.test", "Other", "the sixth")
    # and the wait it quotes is a day, not an hour
    assert refused.value.retry_after > 23 * 3600, refused.value.retry_after


def test_a_reply_is_not_held_to_the_daily_ticket_limit():
    """A conversation is not a ticket. Somebody working through a broken order with us may write six
    times in an afternoon, and a daily cap would cut them off mid-sentence in the thread we asked
    them to use."""
    one = tickets.open_customer_ticket("b@example.test", "Other", "start")
    for i in range(4):
        tickets.reply(one.id, tickets.CUSTOMER, f"reply {i}", ip_key="1.2.3.4")
    # four replies plus the ticket itself is already past five in a day; the hourly reply ceiling
    # is what governs here, and it has not been reached
    assert len(tickets.thread(one.id)) == 5


def test_a_customer_message_is_capped_at_the_two_thousand_the_decision_names():
    one = tickets.open_customer_ticket("c@example.test", "Other", "x" * 5000)
    assert len(tickets.get(one.id).body) == 2000
    assert tickets.MAX_BODY == 2000


def test_the_queue_is_oldest_first():
    """The person who has waited longest is the person to answer next. Sorted the other way, a quiet
    morning's new tickets push yesterday's off the bottom of the screen, and the ticket most likely
    to lose a customer is the one least likely to be seen."""
    now = time.time()
    first = tickets.open_ticket("old@example.test", "First", "waited longest",
                                key="k1", now=now - 90000)
    middle = tickets.open_ticket("mid@example.test", "Second", "waited a while",
                                 key="k2", now=now - 40000)
    last = tickets.open_ticket("new@example.test", "Third", "just arrived", key="k3", now=now)
    ids = [t.id for t in tickets.listing()]
    assert ids == [first.id, middle.id, last.id], ids


def test_a_closed_ticket_does_not_outrank_an_open_one(client=None):
    """Oldest first, but OPEN first: the screen exists to show what still needs a person."""
    now = time.time()
    old_closed = tickets.open_ticket("a@example.test", "Done", "handled", key="c1", now=now - 90000)
    tickets.set_status(old_closed.id, tickets.CLOSED)
    fresh_open = tickets.open_ticket("b@example.test", "New", "needs work", key="c2", now=now)
    ids = [t.id for t in tickets.listing()]
    assert ids[0] == fresh_open.id, ids
