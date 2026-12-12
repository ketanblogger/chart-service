"""/admin/tickets - the screen that makes an automatic ticket visible.

app/tickets.py opens a ticket by itself when a paid order cannot be fulfilled. Without this page those
pile up in a table nobody opens, which is the failure the ticket system was built to end, moved one
step along: a problem recorded is not a problem noticed.
"""
import base64
import pathlib
import time

import pytest
from fastapi.testclient import TestClient

from app import db, tickets
from app.main import app

AUTH = {"Authorization": "Basic " + base64.b64encode(b"t:t").decode()}


def mailer_result(ok: bool, detail: str = ""):
    """The real send_recorded returns a MailResult, not a bool.

    A double that returned True passed every assertion in a browser check tonight while two
    AttributeErrors were swallowed underneath it. Build the real shape.
    """
    from app.mailer import MailResult

    return MailResult(ok, "msg_test" if ok else "", detail)


@pytest.fixture(autouse=True)
def _admin_credentials(monkeypatch):
    monkeypatch.setenv("ADMIN_USER", "t")
    monkeypatch.setenv("ADMIN_PASSWORD", "t")


@pytest.fixture
def client():
    with db.transaction() as conn:
        conn.execute("DELETE FROM tickets")
    with TestClient(app) as made:
        yield made


def test_nothing_without_credentials_can_read_or_change_a_ticket(client):
    """The gate on every verb, not just the page: a ticket carries a customer's address and their own
    words about a problem, which is not something a stranger may read or close."""
    one = tickets.open_ticket("buyer@example.invalid", "No report", "I paid and got nothing.")
    bare = TestClient(app)
    # 401 rather than 404, which is what /admin answers once credentials are CONFIGURED - the 404 is
    # the other case, an admin area with no password set at all. Asserted on the real codes the gate
    # returns rather than on a guess, because a test that accepts any non-200 would also pass on a
    # 500 from a broken page and call that security.
    assert bare.get("/admin/tickets").status_code == 401
    assert bare.post("/admin/tickets/status",
                     data={"id": one.id, "status": "closed"}).status_code == 401
    assert tickets.get(one.id).status == tickets.OPEN, "a stranger closed a ticket"

    # THE THREE NEW VERBS, one of which moves money. The gate was already there - they all call
    # `require_admin` first - but a door test that names only the verbs that existed when it was
    # written stops covering the ones added after it, silently, which is the whole hazard.
    from app.payments import wallet

    assert bare.post("/admin/tickets/credit",
                     data={"id": one.id, "rupees": "500", "reason": "x"}).status_code == 401
    assert bare.post("/admin/tickets/refulfil", data={"id": one.id}).status_code == 401
    assert bare.post("/admin/tickets/reply", data={"id": one.id, "body": "x"}).status_code == 401
    assert wallet.balance_paise("buyer@example.invalid") == 0, "a stranger credited a wallet"
    assert len(tickets.thread(one.id)) == 1, "a stranger wrote into a thread"


def test_the_queue_answers_is_anything_waiting_before_anything_else(client):
    tickets.open_ticket("buyer@example.invalid", "No report", "I paid and got nothing.")
    body = client.get("/admin/tickets", headers=AUTH).text
    assert "1 open" in body


def test_an_automatic_ticket_is_marked_as_one(client):
    """A ticket somebody wrote and a ticket a dead order raised need different reading, so the screen
    says which it is."""
    tickets.open_ticket("buyer@example.invalid", "Paid order refunded", "Opened automatically.",
                        order_id="ord_z", source=tickets.AUTOMATIC,
                        key=tickets.key_for_failed_order("ord_z"))
    body = client.get("/admin/tickets", headers=AUTH).text
    assert "automatic" in body
    assert "/admin/orders/ord_z" in body, "the order must be reachable from its ticket"


def test_the_row_links_to_the_order_rather_than_copying_it(client):
    """THE ONE COPY RULE. The error, the chart and the birth details live on /admin/orders/<id>. This
    screen shows the customer's own words and a link - a second copy would be a second place a date of
    birth can be read from, for no gain."""
    tickets.open_ticket("buyer@example.invalid", "Paid order refunded",
                        "Opened automatically. The order is at /admin/orders/ord_q, which has the "
                        "error and the delivery attempts.", order_id="ord_q",
                        source=tickets.AUTOMATIC, key=tickets.key_for_failed_order("ord_q"))
    body = client.get("/admin/tickets", headers=AUTH).text
    assert "2026-12-06" not in body and "ValueError" not in body


def test_marking_a_ticket_changes_it_and_is_audited(client):
    from app.admin import audit

    one = tickets.open_ticket("buyer@example.invalid", "No report", "I paid and got nothing.")
    reply = client.post("/admin/tickets/status",
                        data={"id": one.id, "status": "answered", "note": "Refunded and e-mailed."},
                        headers=AUTH, follow_redirects=False)
    assert reply.status_code == 303
    after = tickets.get(one.id)
    assert after.status == tickets.ANSWERED and "Refunded" in after.note

    # UNCONDITIONALLY. This read was first written as `if lines: assert ...`, which asserts nothing
    # when the audit log is empty - a check that passes hardest exactly when it is broken.
    lines = audit.recent(20)
    assert any(line.get("action") == "ticket-status" for line in lines), \
        f"the status change was not audited: {[line.get('action') for line in lines]}"


def test_an_unknown_ticket_or_status_changes_nothing(client):
    one = tickets.open_ticket("buyer@example.invalid", "No report", "I paid and got nothing.")
    assert client.post("/admin/tickets/status", data={"id": "tkt_nope", "status": "closed"},
                       headers=AUTH).status_code == 400
    assert client.post("/admin/tickets/status", data={"id": one.id, "status": "banana"},
                       headers=AUTH).status_code == 400
    assert tickets.get(one.id).status == tickets.OPEN


def test_the_page_is_in_the_admin_nav_because_one_nobody_links_to_is_one_nobody_opens(client):
    body = client.get("/admin", headers=AUTH).text
    assert "/admin/tickets" in body


def test_the_page_carries_the_no_index_and_no_store_headers(client):
    headers = client.get("/admin/tickets", headers=AUTH).headers
    assert "no-store" in headers.get("Cache-Control", "")
    assert "noindex" in headers.get("X-Robots-Tag", "")


# --- replying ------------------------------------------------------------------------------------


def test_replying_writes_the_thread_and_e_mails_the_customer(client, monkeypatch):
    """Both halves, and in that order. The reply the customer can open at /support is the RECORD;
    the e-mail is a notification that one exists."""
    sent = []
    monkeypatch.setattr("app.mailer.send_recorded",
                        lambda to, subject, text: (sent.append((to, subject, text)),
                                                   mailer_result(True))[1])
    one = tickets.open_customer_ticket("reader@example.test", "Report not received",
                                       "Nothing arrived after paying.")

    answer = client.post("/admin/tickets/reply", data={"id": one.id, "body": "Re-run, it is on its way."},
                         headers=AUTH, follow_redirects=False)
    assert answer.status_code == 303, answer.text[:300]

    conversation = tickets.thread(one.id)
    assert [m.author for m in conversation] == [tickets.CUSTOMER, tickets.STAFF]
    assert conversation[-1].body == "Re-run, it is on its way."
    assert tickets.get(one.id).status == tickets.ANSWERED
    assert len(sent) == 1 and sent[0][0] == "reader@example.test"
    assert "Re-run, it is on its way." in sent[0][2]


def test_a_failed_e_mail_says_so_instead_of_leaving_us_believing_it_went(client, monkeypatch):
    """THE FAILURE THAT HID TWICE TONIGHT in a browser check: a mail call whose result nobody read.
    The reply still stands, because it is already in the thread the customer can open - but the
    person who sent it is told the notification did not go."""
    monkeypatch.setattr("app.mailer.send_recorded",
                        lambda to, subject, text: mailer_result(False, "provider refused"))
    one = tickets.open_customer_ticket("reader@example.test", "Refund", "Please refund.")

    answer = client.post("/admin/tickets/reply", data={"id": one.id, "body": "Refunded today."},
                         headers=AUTH, follow_redirects=False)
    assert answer.status_code == 303
    assert "FAILED" in answer.headers["location"], answer.headers["location"]
    # the reply is NOT lost
    assert tickets.thread(one.id)[-1].body == "Refunded today."


def test_an_empty_reply_and_an_unknown_ticket_are_both_refused(client):
    one = tickets.open_customer_ticket("reader@example.test", "Other", "A question.")
    blank = client.post("/admin/tickets/reply", data={"id": one.id, "body": "   "}, headers=AUTH)
    assert blank.status_code == 400
    missing = client.post("/admin/tickets/reply", data={"id": "tkt_nope", "body": "hello"}, headers=AUTH)
    assert missing.status_code == 400
    assert len(tickets.thread(one.id)) == 1


def test_a_closed_ticket_is_refused_with_a_reason_rather_than_a_crash(client, monkeypatch):
    monkeypatch.setattr("app.mailer.send_recorded", lambda to, subject, text: mailer_result(True))
    one = tickets.open_customer_ticket("reader@example.test", "Other", "A question.")
    tickets.set_status(one.id, tickets.CLOSED)
    answer = client.post("/admin/tickets/reply", data={"id": one.id, "body": "Too late."}, headers=AUTH)
    assert answer.status_code == 400
    assert "closed" in answer.text.lower()


def test_replying_needs_an_admin(client):
    """The thread is a write path that e-mails a customer. Signed out it must not be reachable."""
    one = tickets.open_customer_ticket("reader@example.test", "Other", "A question.")
    answer = client.post("/admin/tickets/reply", data={"id": one.id, "body": "hello"})
    assert answer.status_code in (401, 403), answer.status_code
    assert len(tickets.thread(one.id)) == 1


def test_the_queue_shows_the_reference_the_customer_quotes(client):
    """Somebody writing "about RK-T-00042" must be findable. Without this the person reading the
    queue is hunting through a list keyed on a string the customer has never seen."""
    one = tickets.open_customer_ticket("reader@example.test", "Refund", "Please refund.")
    page = client.get("/admin/tickets", headers=AUTH)
    assert page.status_code == 200
    assert one.reference in page.text, one.reference


def test_a_ticket_past_the_promised_day_is_marked_late(client, monkeypatch):
    """The support page promises a reply within 24 hours in three languages. A queue that cannot
    show which tickets are past that turns the promise into a sentence nobody can act on."""
    from app.admin import tickets_web

    one = tickets.open_customer_ticket("waiting@example.test", "Refund", "Still nothing.")
    old = time.time() - (25 * 3600)
    with db.transaction() as conn:
        conn.execute("UPDATE tickets SET created_at = ?, updated_at = ? WHERE id = ?",
                     (old, old, one.id))

    page = client.get("/admin/tickets", headers=AUTH)
    assert 'class="tag tag--late"' in page.text, "25 hours waiting and nothing says so"
    assert "25h waiting" in page.text, page.status_code
    # AND THE RULE REACHES THIS PAGE. My first version of this read site.css and passed - while
    # the admin pages do not load site.css at all, so the red never appeared and the assertion
    # could not tell. Asserting against the DELIVERED page is the only version that means
    # anything: a class the reader's browser never receives a rule for is no marker at all.
    assert ".tag--late {" in page.text, "the rule does not reach the page that uses it"
    assert ".tag {" in page.text, "the plain tag has no rule either"


def test_a_ticket_inside_the_day_is_not_marked_late(client):
    one = tickets.open_customer_ticket("fresh@example.test", "Refund", "Just now.")
    page = client.get("/admin/tickets", headers=AUTH)
    # THE ATTRIBUTE, not the bare string: the rule itself now lives in the page's style block,
    # so "tag--late" appears on every render and a substring test would pass for the wrong reason.
    assert 'class="tag tag--late"' not in page.text, "a ticket minutes old was marked late"
    assert one.reference in page.text


def test_an_answered_ticket_is_never_late(client):
    """It is waiting on the CUSTOMER. Colouring it red teaches the reader to ignore red."""
    one = tickets.open_customer_ticket("answered@example.test", "Refund", "Question.")
    tickets.reply(one.id, tickets.STAFF, "We have refunded it.")
    old = time.time() - (40 * 3600)
    with db.transaction() as conn:
        conn.execute("UPDATE tickets SET updated_at = ? WHERE id = ?", (old, one.id))
    page = client.get("/admin/tickets", headers=AUTH)
    assert 'class="tag tag--late"' not in page.text


# --- credit from the ticket ----------------------------------------------------------------------


def _credit(client, ticket_id, rupees, reason="Delivery was three days late"):
    return client.post("/admin/tickets/credit", headers=AUTH, follow_redirects=False,
                       data={"id": ticket_id, "rupees": str(rupees), "reason": reason})


def test_a_credit_from_a_ticket_reaches_the_wallet_and_the_thread(client):
    from app.payments import wallet

    one = tickets.open_customer_ticket("late@example.test", "Refund", "Three days late.")
    r = _credit(client, one.id, 200)
    assert r.status_code == 303, r.status_code
    assert wallet.balance_paise("late@example.test") == 20000
    # and the customer can read why, where the conversation is
    bodies = [m.body for m in tickets.thread(one.id)]
    assert any("200" in b for b in bodies), bodies


def test_the_same_credit_twice_pays_once(client):
    """THE IDEMPOTENCY DECISION 36 ASKS FOR BY NAME. A double-clicked button, a refreshed form and a
    second tab all send identical values; each one must credit once in total, and the page must not
    claim it credited again."""
    from app.payments import wallet

    one = tickets.open_customer_ticket("twice@example.test", "Refund", "Late.")
    first = _credit(client, one.id, 200)
    second = _credit(client, one.id, 200)
    assert first.status_code == second.status_code == 303
    assert wallet.balance_paise("twice@example.test") == 20000, "paid twice"
    assert "Already" in second.headers["location"], second.headers["location"]


def test_a_second_different_credit_on_one_ticket_still_works(client):
    """Keyed on the ticket alone, a customer with two separate problems on one thread would be paid
    once and we would never know."""
    from app.payments import wallet

    one = tickets.open_customer_ticket("two@example.test", "Refund", "Two problems.")
    _credit(client, one.id, 200, reason="Delivery was late")
    _credit(client, one.id, 100, reason="The PDF had the wrong name")
    assert wallet.balance_paise("two@example.test") == 30000


def test_the_ledger_entry_is_findable_from_the_ticket(client):
    """"Linked to the ticket" has to mean somebody can actually find it later."""
    from app import db

    one = tickets.open_customer_ticket("link@example.test", "Refund", "Late.")
    _credit(client, one.id, 200)
    with db.transaction(write=False) as conn:
        rows = conn.execute("SELECT note, key FROM wallet_entries WHERE key LIKE ?",
                            (f"ticket:{one.id}:%",)).fetchall()
    assert len(rows) == 1, rows
    assert one.reference in rows[0]["note"], rows[0]["note"]


def test_a_credit_needs_a_reason(client):
    from app.payments import wallet

    one = tickets.open_customer_ticket("noreason@example.test", "Refund", "Late.")
    r = client.post("/admin/tickets/credit", headers=AUTH,
                    data={"id": one.id, "rupees": "200", "reason": "  "})
    assert r.status_code == 400
    assert wallet.balance_paise("noreason@example.test") == 0


def test_a_typo_is_refused_rather_than_performed(client):
    """"5000" typed where "500" was meant. This button refuses it; the wallet screen is where
    somebody has to mean it."""
    from app.payments import wallet

    one = tickets.open_customer_ticket("typo@example.test", "Refund", "Late.")
    r = _credit(client, one.id, 50000)
    assert r.status_code == 400
    assert wallet.balance_paise("typo@example.test") == 0


def test_a_credit_is_audited_by_actor(client):
    one = tickets.open_customer_ticket("audited@example.test", "Refund", "Late.")
    _credit(client, one.id, 200)
    from app.admin import audit

    assert any(e["action"] == "ticket-credit" for e in audit.recent(50)), "no audit line"


# --- trying the delivery again -------------------------------------------------------------------


def _paid_order(email="buyer@example.test", fulfilment="failed", lease=0.0):
    from app.payments import store

    order_id = store.new_order_id()
    store.insert_order(order_id=order_id, product="kundali-report", kind="report",
                       amount_paise=29900, currency="INR", razorpay_order_id=f"order_{order_id}",
                       user_id="u_test", report_id="0" * 32, language="en", email=email)
    store.mark_paid(f"order_{order_id}", f"pay_{order_id}", "test")
    with db.transaction() as conn:
        conn.execute("UPDATE orders SET fulfilment = ?, lease_until = ?, attempts = 6 WHERE id = ?",
                     (fulfilment, lease, order_id))
    return order_id


def test_a_spent_failed_order_can_be_tried_again_from_the_ticket(client, monkeypatch):
    """The order a customer is writing in about is precisely the one whose automatic attempts are
    spent, so the button has to get past that or it is no use on the only ticket that needs it."""
    called = []
    monkeypatch.setattr("app.payments.service.fulfil",
                        lambda order, **kw: called.append((order["id"], kw)))
    order_id = _paid_order()
    one = tickets.open_customer_ticket("buyer@example.test", "Order failed", "Nothing arrived.",
                                       order_id=order_id)
    r = client.post("/admin/tickets/refulfil", headers=AUTH, follow_redirects=False,
                    data={"id": one.id})
    assert r.status_code == 303, r.status_code
    assert called == [(order_id, {"force": True})], called


def test_it_refuses_to_start_a_second_generation_of_the_same_order(client, monkeypatch):
    """The queue page can be a minute old. Clicking "try again" on an order that is generating right
    now would pay twice for the same LLM work."""
    called = []
    monkeypatch.setattr("app.payments.service.fulfil", lambda order, **kw: called.append(order["id"]))
    order_id = _paid_order(fulfilment="generating", lease=time.time() + 300)
    one = tickets.open_customer_ticket("buyer@example.test", "Order failed", "Nothing.",
                                       order_id=order_id)
    r = client.post("/admin/tickets/refulfil", headers=AUTH, data={"id": one.id})
    assert r.status_code == 409, r.status_code
    assert called == [], "started a second generation"


def test_an_expired_lease_is_not_treated_as_live(client, monkeypatch):
    """A worker that died mid-generation leaves `generating` behind with a stale lease. That order
    needs picking up, not protecting."""
    called = []
    monkeypatch.setattr("app.payments.service.fulfil", lambda order, **kw: called.append(order["id"]))
    order_id = _paid_order(fulfilment="generating", lease=time.time() - 10)
    one = tickets.open_customer_ticket("buyer@example.test", "Order failed", "Nothing.",
                                       order_id=order_id)
    r = client.post("/admin/tickets/refulfil", headers=AUTH, follow_redirects=False,
                    data={"id": one.id})
    assert r.status_code == 303
    assert called == [order_id]


def test_a_delivered_order_is_not_re_run(client, monkeypatch):
    called = []
    monkeypatch.setattr("app.payments.service.fulfil", lambda order, **kw: called.append(order["id"]))
    order_id = _paid_order(fulfilment="ready")
    one = tickets.open_customer_ticket("buyer@example.test", "Question", "Where is it?",
                                       order_id=order_id)
    r = client.post("/admin/tickets/refulfil", headers=AUTH, data={"id": one.id})
    assert r.status_code == 400
    assert called == []


def test_a_ticket_with_no_order_says_so_instead_of_breaking(client):
    one = tickets.open_customer_ticket("asker@example.test", "Other", "A general question.")
    r = client.post("/admin/tickets/refulfil", headers=AUTH, data={"id": one.id})
    assert r.status_code == 400
    assert "not about an order" in r.text


def test_the_admin_sees_the_whole_conversation_not_just_the_opening_message(client):
    """The customer can reply at /support. This screen showed only `body`, so somebody answering
    here could not see what they had said since - and would answer a question already withdrawn.
    Replying blind to a conversation you cannot read is worse than having no reply box."""
    one = tickets.open_customer_ticket("talker@example.test", "Refund", "My order failed.")
    tickets.reply(one.id, tickets.STAFF, "Which order was it?")
    tickets.reply(one.id, tickets.CUSTOMER, "Actually it arrived - please ignore me.")

    page = client.get("/admin/tickets", headers=AUTH)
    assert "My order failed." in page.text
    assert "Which order was it?" in page.text
    assert "please ignore me" in page.text, "the customer's latest message is invisible here"


def test_the_linked_order_s_state_is_on_the_ticket(client):
    """"is it paid, did it deliver" is the first thing anybody reads a support ticket wanting to
    know."""
    order_id = _paid_order(fulfilment="failed")
    one = tickets.open_customer_ticket("buyer@example.test", "Order failed", "Nothing came.",
                                       order_id=order_id)
    page = client.get("/admin/tickets", headers=AUTH)
    assert "paid, FAILED" in page.text, "the order's state is not shown"


def test_the_ticket_still_does_not_carry_the_order_s_birth_details(client):
    """Guardrail (4): no birth date or time in the ticket unless the customer typed it. The order's
    details stay on the order page, one copy, one screen."""
    order_id = _paid_order(fulfilment="ready")
    one = tickets.open_customer_ticket("buyer@example.test", "Question", "Where is my report?",
                                       order_id=order_id)
    page = client.get("/admin/tickets", headers=AUTH)
    assert "paid, delivered" in page.text
    # the state, and nothing more out of the order
    for leak in ("1995", "births", "latitude", "longitude"):
        assert leak not in page.text, leak


def test_the_queue_uses_the_words_the_decision_uses(client):
    """`answered` is accurate from our side and misleading from the reader's. The question this
    screen answers is "who is this waiting on", and "answered" does not say "them, not you"."""
    one = tickets.open_customer_ticket("waiting@example.test", "Refund", "Please refund.")
    tickets.reply(one.id, tickets.STAFF, "Refunded - please check.")
    page = client.get("/admin/tickets", headers=AUTH)
    assert "waiting for customer" in page.text
    assert "resolved" in page.text          # the filter and the button for `closed`


def test_the_stored_status_values_are_untouched(client):
    """Renaming a status column to improve a label is how an archive stops matching its own
    history. The words are a display concern and live in the web module."""
    one = tickets.open_customer_ticket("x@example.test", "Refund", "Hello.")
    tickets.reply(one.id, tickets.STAFF, "Hello back.")
    assert tickets.get(one.id).status == "answered"
    assert tickets.STATUSES == ("open", "answered", "closed")


def test_the_queue_has_a_form_to_actually_reply_with(client):
    """THE ENDPOINT AND THE THREAD BOTH SHIPPED WITH NO FORM ON THE PAGE. The reply route existed,
    was tested, and could not be reached by the person it was built for - because nothing that goes
    through TestClient ever needs a form to exist. A browser check found it; this keeps it found."""
    tickets.open_customer_ticket("asker@example.test", "Refund", "Please refund.")
    page = client.get("/admin/tickets", headers=AUTH)
    assert 'action="/admin/tickets/reply"' in page.text, "no way to reply from the queue"
    assert 'name="body"' in page.text


def test_every_action_the_decision_names_has_a_form_here(client):
    """re-run fulfilment, credit wallet, mark resolved - and a reply. All four, on the page."""
    order_id = _paid_order(fulfilment="failed")
    tickets.open_customer_ticket("buyer@example.test", "Order failed", "Nothing came.",
                                 order_id=order_id)
    page = client.get("/admin/tickets", headers=AUTH)
    for action in ("reply", "credit", "refulfil", "status"):
        assert f'action="/admin/tickets/{action}"' in page.text, action


def test_the_reply_email_quotes_the_reference_the_customer_can_see(client, monkeypatch):
    """tkt_<hex> appears nowhere a customer looks. Quoting it at them asks them to repeat a string
    they cannot find on their own page, and leaves whoever searches the queue for it empty-handed."""
    sent = {}
    monkeypatch.setattr("app.mailer.send_recorded",
                        lambda to, subject, body: sent.update(to=to, body=body)
                        or mailer_result(True))
    one = tickets.open_customer_ticket("reader@example.test", "Refund", "Please refund.")
    client.post("/admin/tickets/reply", headers=AUTH, data={"id": one.id, "body": "Done."})
    assert one.reference in sent["body"], sent["body"]
    assert one.id not in sent["body"], "the internal id went to a customer"


def test_a_credit_is_e_mailed_as_well_as_threaded(client, monkeypatch):
    """A credit that exists only in a thread reaches the customer only if they happen to open the
    page - so the money sits in their wallet unexplained, found at the next purchase if at all."""
    sent = {}
    monkeypatch.setattr("app.mailer.send_recorded",
                        lambda to, subject, body: sent.update(to=to, subject=subject, body=body)
                        or mailer_result(True))
    one = tickets.open_customer_ticket("told@example.test", "Refund", "Late.")
    r = _credit(client, one.id, 200, reason="Delivery was three days late")
    assert r.status_code == 303
    assert sent["to"] == "told@example.test"
    assert one.reference in sent["subject"]
    assert "200" in sent["body"] and "three days late" in sent["body"]


def test_a_failed_credit_e_mail_says_so_and_keeps_the_money(client, monkeypatch):
    """The credit is already made. A failed send may not undo it or repeat it - the page says the
    send failed and the money stays put, which is the honest pair of facts."""
    from app.payments import wallet

    monkeypatch.setattr("app.mailer.send_recorded",
                        lambda to, subject, body: mailer_result(False, "provider refused"))
    one = tickets.open_customer_ticket("quiet@example.test", "Refund", "Late.")
    r = _credit(client, one.id, 200)
    assert r.status_code == 303
    assert "FAILED" in r.headers["location"], r.headers["location"]
    assert wallet.balance_paise("quiet@example.test") == 20000, "the credit was lost with the e-mail"


def test_a_replayed_credit_does_not_e_mail_again(client, monkeypatch):
    """A double-click must not send a second "we have credited you" for one credit."""
    mails = []
    monkeypatch.setattr("app.mailer.send_recorded",
                        lambda to, subject, body: mails.append(to) or mailer_result(True))
    one = tickets.open_customer_ticket("once@example.test", "Refund", "Late.")
    _credit(client, one.id, 200)
    _credit(client, one.id, 200)
    assert len(mails) == 1, f"{len(mails)} e-mails for one credit"


def test_the_admin_still_gets_the_pointer_the_customer_must_not_see(client):
    """Moving it out of `body` is only right if it still reaches the queue."""
    from app.payments import settle

    settle._raise_ticket({"id": "ord_note", "email": "x@example.test", "language": "en"},
                         "could not be delivered")
    page = client.get("/admin/tickets", headers=AUTH)
    assert "/admin/orders/ord_note" in page.text, "the pointer was lost, not moved"
    assert "the error and the delivery attempts" in page.text
