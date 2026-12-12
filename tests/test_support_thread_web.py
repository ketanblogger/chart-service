"""/support, signed in: the page where a customer reads our answer.

A ticket used to be a one-way message. The customer wrote, we replied by e-mail, and the page they
had written on showed them nothing - so "has anybody looked at this?" had no answer they could
reach. Decision 36 asks for a thread they can read and add to until it is closed.

The security of it is one comparison: the ticket's address against the SESSION's. Ticket ids travel
in e-mail, so anybody ever forwarded one could otherwise post into a stranger's conversation and
read our reply to them on the next page load. Two of these tests exist only to hold that line.
"""
import pathlib
import pytest
from fastapi.testclient import TestClient

from app import db, tickets
from app.main import app
from app.web import accounts, i18n

MINE = "reader@example.test"
STRANGER = "someone-else@example.test"


@pytest.fixture
def client():
    with db.transaction() as conn:
        conn.execute("DELETE FROM tickets")
        conn.execute("DELETE FROM ticket_messages")
        conn.execute("DELETE FROM rate_events")
    with TestClient(app) as made:
        yield made


def sign_in(client, email=MINE):
    client.cookies.set(accounts.COOKIE_NAME, accounts.sign(email))
    return client


@pytest.mark.parametrize("lang", ("en", "hi", "mr"))
def test_a_signed_out_visitor_sees_the_form_and_no_threads(client, lang):
    """The page is exactly what it was for anybody we cannot identify - decision 36 keeps the
    e-mail route for them rather than showing a ticket list that cannot be theirs."""
    page = client.get(i18n.PAGES["support"][lang])
    assert page.status_code == 200
    assert "support-threads" not in page.text
    assert 'name="body"' in page.text          # the form itself is still there


@pytest.mark.parametrize("lang", ("en", "hi", "mr"))
def test_signed_in_they_read_their_own_ticket_and_our_answer(client, lang):
    one = tickets.open_customer_ticket(MINE, "Report not received", "I paid and nothing arrived.")
    tickets.reply(one.id, tickets.STAFF, "Re-run now, it is on its way.")

    page = sign_in(client).get(i18n.PAGES["support"][lang])
    assert page.status_code == 200
    assert "support-threads" in page.text
    assert "I paid and nothing arrived." in page.text
    assert "Re-run now, it is on its way." in page.text
    # and the reply box, because the ticket is not closed
    assert f'value="{one.id}"' in page.text


def test_a_stranger_s_ticket_is_not_on_their_page(client):
    """for_email is matched on the normalised address. A listing that leaked by order id or by
    recency would put somebody else's words on this page."""
    theirs = tickets.open_customer_ticket(STRANGER, "Not yours", "Private words.")
    page = sign_in(client).get(i18n.PAGES["support"]["en"])
    assert "Private words." not in page.text
    assert theirs.id not in page.text


def test_they_can_reply_and_it_lands_in_the_thread(client):
    one = tickets.open_customer_ticket(MINE, "Wrong birth details", "The time is wrong.")
    tickets.reply(one.id, tickets.STAFF, "Which time should it be?")

    answer = sign_in(client).post(i18n.PAGES["support"]["en"],
                                  data={"reply_to": one.id, "body": "06:29, not 18:29."})
    assert answer.status_code == 200, answer.text[:300]
    conversation = tickets.thread(one.id)
    assert [m.author for m in conversation] == [tickets.CUSTOMER, tickets.STAFF, tickets.CUSTOMER]
    assert conversation[-1].body == "06:29, not 18:29."
    # and it is back in the open queue for us to answer
    assert tickets.get(one.id).status == tickets.OPEN


def test_posting_into_a_stranger_s_thread_is_refused(client):
    """THE LINE THIS WHOLE FILE EXISTS FOR. Ticket ids travel in e-mail; holding one must not be
    enough to write into the conversation it names."""
    theirs = tickets.open_customer_ticket(STRANGER, "Not yours", "Private words.")
    answer = sign_in(client).post(i18n.PAGES["support"]["en"],
                                  data={"reply_to": theirs.id, "body": "I should not be here."})
    assert answer.status_code == 404, answer.status_code
    assert len(tickets.thread(theirs.id)) == 1


def test_a_signed_out_post_cannot_reply_at_all(client):
    one = tickets.open_customer_ticket(MINE, "Other", "A question.")
    answer = client.post(i18n.PAGES["support"]["en"],
                         data={"reply_to": one.id, "body": "no session here"})
    assert answer.status_code == 403, answer.status_code
    assert len(tickets.thread(one.id)) == 1


def test_an_unknown_ticket_id_gets_the_same_answer_as_a_stranger_s(client):
    """Deliberately indistinguishable: a different message for each would confirm which ids are
    real to anybody willing to try a few."""
    theirs = tickets.open_customer_ticket(STRANGER, "Not yours", "Private words.")
    signed = sign_in(client)
    missing = signed.post(i18n.PAGES["support"]["en"],
                          data={"reply_to": "tkt_doesnotexist", "body": "hello"})
    stranger = signed.post(i18n.PAGES["support"]["en"],
                           data={"reply_to": theirs.id, "body": "hello"})
    assert missing.status_code == stranger.status_code == 404


def test_a_closed_thread_shows_no_reply_box_and_refuses_a_posted_reply(client):
    one = tickets.open_customer_ticket(MINE, "Refund", "Please refund.")
    tickets.set_status(one.id, tickets.CLOSED)
    signed = sign_in(client)

    page = signed.get(i18n.PAGES["support"]["en"])
    assert "Please refund." in page.text              # they can still read it
    assert f'value="{one.id}"' not in page.text       # but there is no box to type in

    answer = signed.post(i18n.PAGES["support"]["en"],
                         data={"reply_to": one.id, "body": "one more thing"})
    assert answer.status_code == 409
    assert len(tickets.thread(one.id)) == 1


def test_an_empty_reply_says_so_rather_than_appending_nothing(client):
    one = tickets.open_customer_ticket(MINE, "Other", "A question.")
    answer = sign_in(client).post(i18n.PAGES["support"]["en"],
                                  data={"reply_to": one.id, "body": "   "})
    assert answer.status_code == 400
    assert len(tickets.thread(one.id)) == 1


def test_a_reply_does_not_open_a_second_ticket(client):
    """The reply arrives at the same URL as the new-ticket form, so the branch has to be taken on
    `reply_to` before any of the ticket-opening path runs. Missing it would file a fresh ticket for
    every follow-up and bury the thread it belonged to."""
    one = tickets.open_customer_ticket(MINE, "Other", "A question.")
    before = len(tickets.for_email(MINE))
    sign_in(client).post(i18n.PAGES["support"]["en"],
                         data={"reply_to": one.id, "body": "a follow-up"})
    assert len(tickets.for_email(MINE)) == before
    assert len(tickets.thread(one.id)) == 2


# --- the six categories --------------------------------------------------------------------------
#
# The decision replaces a free-text "what is it about?" with six named choices, because a queue
# sorted by whatever people typed cannot be triaged.


@pytest.mark.parametrize("lang", ("en", "hi", "mr"))
def test_the_six_choices_are_offered_in_every_tree(client, lang):
    from app.web import support

    page = client.get(i18n.PAGES["support"][lang])
    assert page.text.count("<option") == len(support.CATEGORIES) == 6
    for key in support.CATEGORIES:
        assert f'value="{key}"' in page.text, key
        # and the label is in THAT language, not English leaking into the Devanagari trees
        assert support.COPY[lang][f"cat_{key}"] in page.text, (lang, key)


def test_the_chosen_category_becomes_the_subject_in_the_queue(client):
    """THE KEY IS SENT, THE ENGLISH LABEL IS STORED. A Marathi customer's ticket has to sort beside
    an English one on /admin/tickets, so the stored subject is stable across trees."""
    answer = client.post(i18n.PAGES["support"]["mr"],
                         data={"email": MINE, "category": "wrong_birth_details",
                               "body": "Marathi reader, wrong birth time."})
    assert answer.status_code == 200, answer.text[:300]
    mine = tickets.for_email(MINE)
    assert len(mine) == 1
    assert mine[0].subject == "Wrong birth details"
    assert mine[0].language == "mr"


def test_a_category_nobody_offered_falls_to_other_rather_than_being_stored_raw(client):
    """The select is the only thing that should produce one of these, so anything else arrived by
    hand - and naming it in our own queue would be repeating a stranger's text back at us."""
    client.post(i18n.PAGES["support"]["en"],
                data={"email": MINE, "category": "<script>alert(1)</script>", "body": "odd."})
    mine = tickets.for_email(MINE)
    assert len(mine) == 1
    assert mine[0].subject == "Other"


def test_a_missing_category_is_still_a_ticket_rather_than_a_lost_message(client):
    """The select is `required`, but a form can always be posted without it. A person with a problem
    must never lose their words to a validation rule we could have defaulted."""
    client.post(i18n.PAGES["support"]["en"], data={"email": MINE, "body": "No category sent."})
    mine = tickets.for_email(MINE)
    assert len(mine) == 1 and mine[0].subject == "Other"
    assert mine[0].body == "No category sent."


def test_their_choice_comes_back_when_the_form_complains(client):
    """A support form that empties itself when it complains has taken somebody who already has one
    problem and given them a second."""
    answer = client.post(i18n.PAGES["support"]["en"],
                         data={"email": "not-an-address", "category": "refund",
                               "body": "Please refund."})
    assert answer.status_code == 400
    assert 'value="refund" selected' in answer.text, answer.text[answer.text.find("select"):][:400]
    assert "Please refund." in answer.text


# --- reaching us FROM an order -------------------------------------------------------------------
#
# The customer who prompted decision 36 had a paid order that died six times, and their only route
# to us was an address printed in a policy page.


@pytest.mark.parametrize("lang", ("en", "hi", "mr"))
def test_every_order_page_offers_a_way_to_tell_us_something_is_wrong(client, lang):
    """THE LINK, ON THE PAGE, not just a label in a dictionary.

    A label that exists and a template that renders it are different things - a banner tested only
    through its helper passed here tonight with the helper unwired from every page that used it. So
    this builds an order, fetches its page, and reads the anchor.
    """
    from app.payments import store

    order_id = store.new_order_id()
    store.insert_order(order_id=order_id, product="kundali-report", kind="report",
                       amount_paise=29900, currency="INR",
                       razorpay_order_id=f"order_{order_id}", user_id="u_test",
                       # a report order's page reads its report id and requires 32 alphanumerics
                       report_id="0" * 32,
                       language=lang, email=MINE)
    # ONLY PAID ORDERS HAVE A PAGE - the route 404s otherwise, which is how this test first failed.
    store.mark_paid(f"order_{order_id}", f"pay_{order_id}", "test")
    order = store.get_order(order_id)
    assert order["status"] == "paid", order["status"]

    page = client.get(f"/order/{order['token']}")
    assert page.status_code == 200, page.status_code

    from app.payments.order_page import LABELS
    from app.web import i18n

    label = LABELS[lang]["problem"]
    assert label in page.text, (lang, label)
    # and it points at THIS order's support form, in the reader's own tree
    assert f'href="{i18n.PAGES["support"][lang]}?order={order_id}"' in page.text, lang


def test_following_that_link_opens_the_form_already_naming_the_order(client):
    """Pre-filled, because asking somebody who is already annoyed to copy a reference out of a
    payment e-mail is how a complaint turns into a second problem."""
    page = client.get("/support?order=ord_abc123")
    assert page.status_code == 200
    assert 'value="ord_abc123"' in page.text


def test_the_order_in_the_query_string_is_only_ever_prefilled_text(client):
    """It is an unauthenticated query parameter, so it decides nothing: not what the customer may
    read, not whose ticket it is. It lands in one form field, escaped."""
    page = client.get('/support?order="><script>alert(1)</script>')
    assert page.status_code == 200
    assert "<script>alert(1)</script>" not in page.text
    assert "support-threads" not in page.text          # it cannot conjure somebody's tickets


# --- reaching help from the chrome ---------------------------------------------------------------


@pytest.mark.parametrize("lang", ("en", "hi", "mr"))
def test_a_signed_in_customer_finds_help_in_the_account_menu(client, lang):
    """THROUGH THE REGISTRY, not a language prefix. These three paths are not a prefix apart -
    /support, /hi/madad and /mr/madat - so building them by pattern would 404 two readers in
    three."""
    page = sign_in(client).get(i18n.PAGES["home"][lang])
    assert page.status_code == 200
    assert f'"{i18n.PAGES["support"][lang]}"' in page.text, lang


def test_the_account_menu_is_not_drawn_for_a_visitor_with_no_account(client):
    """The menu is the signed-in chrome; a signed-out visitor gets the sign-in link instead. This
    is here so the Help entry cannot start rendering a half-menu for anonymous traffic, which is
    nearly all of it."""
    page = client.get(i18n.PAGES["home"]["en"])
    assert page.status_code == 200
    assert "site-account__menu" not in page.text


# --- what the customer is told -------------------------------------------------------------------


@pytest.mark.parametrize("lang,path", (("en", "/support"), ("hi", "/hi/madad"), ("mr", "/mr/madat")))
def test_they_are_promised_a_day_and_given_a_reference(client, monkeypatch, lang, path):
    """ON THE PAGE, not only in the e-mail, which may take minutes or land in a spam folder while
    this is what they are looking at now."""
    from app.web.support import COPY

    monkeypatch.setattr("app.mailer.send", lambda to, subject, body: True)
    monkeypatch.setattr("app.admin.alerts.email_delivery", lambda subject, body: True)
    page = client.post(path, data={"email": MINE, "category": "refund", "body": "My order failed."})
    assert page.status_code == 200
    assert COPY[lang]["within_24"] in page.text, lang
    assert "RK-T-00001" in page.text, lang


def test_the_confirmation_goes_out_in_the_language_they_wrote_in(client, monkeypatch):
    mails = []
    monkeypatch.setattr("app.mailer.send",
                        lambda to, subject, body: mails.append((to, subject, body)) or True)
    monkeypatch.setattr("app.admin.alerts.email_delivery", lambda subject, body: True)
    client.post("/mr/madat", data={"email": MINE, "category": "refund", "body": "Order failed."})
    assert len(mails) == 1
    to, subject, body = mails[0]
    assert to == MINE
    assert "RK-T-00001" in subject and "RK-T-00001" in body
    assert any("ऀ" <= ch <= "ॿ" for ch in body), "a Marathi reader got an English e-mail"
    # the brand is Latin everywhere on this site, including inside Devanagari copy
    assert "RashiKundli" in body


def test_a_confirmation_that_fails_does_not_cost_them_the_ticket(client, monkeypatch):
    """A customer told "something went wrong" after we have their message sends it again - and now
    there are two tickets about one problem and still no answer."""
    def explode(to, subject, body):
        raise RuntimeError("the mail provider is down")

    monkeypatch.setattr("app.mailer.send", explode)
    monkeypatch.setattr("app.admin.alerts.email_delivery", lambda subject, body: True)
    page = client.post("/support", data={"email": MINE, "category": "refund", "body": "Failed."})
    assert page.status_code == 200, page.status_code
    assert tickets.for_email(MINE), "the ticket was lost when the confirmation failed"


def test_the_confirmation_does_not_repeat_their_own_words_back_at_them(client, monkeypatch):
    """The page they are looking at already has it, and a support e-mail is not the place to put
    somebody's sentence about a payment problem into another mailbox."""
    mails = []
    monkeypatch.setattr("app.mailer.send",
                        lambda to, subject, body: mails.append(body) or True)
    monkeypatch.setattr("app.admin.alerts.email_delivery", lambda subject, body: True)
    secret = "the card ending 4242 was charged twice"
    client.post("/support", data={"email": MINE, "category": "payment", "body": secret})
    assert mails and secret not in mails[0]


# --- picking one of their own orders --------------------------------------------------------------


def _an_order(email, product="kundali-report"):
    from app.payments import store

    order_id = store.new_order_id()
    store.insert_order(order_id=order_id, product=product, kind="report", amount_paise=29900,
                       currency="INR", razorpay_order_id=f"order_{order_id}", user_id="u_test",
                       report_id="0" * 32, language="en", email=email)
    store.mark_paid(f"order_{order_id}", f"pay_{order_id}", "test")
    return order_id


def test_a_signed_in_customer_picks_from_their_own_orders(client):
    """The free-text box asked somebody who already has a problem to find an order id in a payment
    e-mail and copy it correctly - the friction that turns a complaint into a shrug."""
    mine = _an_order(MINE)
    page = sign_in(client).get("/support")
    assert page.status_code == 200
    assert "<select" in page.text, "still a free-text box for a signed-in customer"
    assert mine in page.text


def test_the_picker_shows_only_their_orders(client):
    """Somebody else's order id in my dropdown is somebody else's purchase history in my browser."""
    mine = _an_order(MINE)
    theirs = _an_order("stranger@example.test")
    page = sign_in(client).get("/support")
    assert mine in page.text
    assert theirs not in page.text, "another customer's order is in this picker"


def test_the_picker_carries_no_birth_details(client):
    """Guardrail (4): a dropdown spelling somebody's date of birth would put it in the page on every
    visit, without anybody choosing to."""
    _an_order(MINE)
    page = sign_in(client).get("/support")
    for leak in ("1995", "latitude", "births"):
        assert leak not in page.text, leak


def test_the_order_page_link_preselects_that_order(client):
    """Following "Problem with this order?" should land on the form with that purchase chosen, not
    with a dropdown the customer has to search."""
    mine = _an_order(MINE)
    page = sign_in(client).get(f"/support?order={mine}")
    assert f'value="{mine}" selected' in page.text, "the linked order is not preselected"


def test_a_signed_out_visitor_still_gets_the_plain_field(client):
    """That route still works for somebody who has an order and no account."""
    page = client.get("/support")
    assert "<select" not in page.text or 'name="order_id"' not in page.text.split("<select")[1][:200]
    assert 'name="order_id"' in page.text


def test_a_marathi_reader_sees_their_category_in_marathi(client):
    """The stored subject is English on purpose - the admin screen is English and a stable string
    there is worth more than a translated one. But showing a Marathi reader "Report not received"
    on a page otherwise entirely in Marathi is us forgetting which side of the conversation they
    are on. A screenshot showed this; no test compares a label against the language of its page."""
    from app.web.support import COPY

    client.post("/mr/madat", data={"email": MINE, "category": "report_not_received",
                                   "body": "Order failed."})
    page = sign_in(client).get("/mr/madat")
    assert COPY["mr"]["cat_report_not_received"] in page.text
    assert "Report not received" not in page.text, "the English label is on a Marathi page"
    # and the stored subject is untouched, because the admin queue sorts on it
    assert tickets.for_email(MINE)[0].subject == "Report not received"


def test_an_automatic_ticket_s_subject_is_left_alone(client):
    """It has no category. Inventing a translation for a string the system wrote about itself would
    make two names for one thing in the audit trail."""
    from app.web.support import local_subject, COPY

    assert local_subject("Paid order could not be delivered", COPY["mr"]) == \
        "Paid order could not be delivered"


def test_the_customer_sees_the_status_in_their_own_language(client):
    """The page showed the stored `open` on a page otherwise entirely in Marathi - the same
    oversight as the subject beside it, and just as invisible to every test."""
    from app.web.support import COPY

    client.post("/mr/madat", data={"email": MINE, "category": "refund", "body": "Order failed."})
    page = sign_in(client).get("/mr/madat")
    assert COPY["mr"]["st_open"] in page.text
    assert "&middot; open" not in page.text and "· open" not in page.text
    # the stored value is untouched: the admin queue sorts on it, the audit trail is written in it
    assert tickets.for_email(MINE)[0].status == "open"


def test_the_automatic_ticket_does_not_show_the_customer_an_admin_note(client):
    """THE SINGLE WORST-TIMED MESSAGE ON THE SITE. A signed-in customer sees every ticket of their
    own at /support, automatic ones included, and the first message in that thread is the ticket's
    body. The automatic caller put an admin pointer there - an /admin/orders URL and the customer
    described in the third person - so the one person whose paid order had just failed opened their
    support page and read our internal note about them."""
    from app.payments import settle

    settle._raise_ticket({"id": "ord_leak", "email": MINE, "language": "en"},
                         "could not be delivered")
    page = sign_in(client).get("/support")
    assert page.status_code == 200
    assert "/admin/orders/" not in page.text, "an admin URL is on a customer's page"
    assert "The customer has not been told" not in page.text, "our internal note about them"
    assert "will write to you here" in page.text, "and they are told nothing useful instead"


def test_an_automatic_ticket_reads_in_the_customers_language_too(client):
    """Its subject is composed - "Paid order could not be delivered", "...refunded to wallet after
    fulfilment gave up" - so there is no fixed string to translate, and the distinction they draw
    is operational. From the customer's side both mean the same thing."""
    from app.payments import settle
    from app.web.support import COPY

    settle._raise_ticket({"id": "ord_mr", "email": MINE, "language": "mr"},
                         "refunded to wallet after fulfilment gave up")
    page = sign_in(client).get("/mr/madat")
    assert COPY["mr"]["auto_subject"] in page.text
    assert "Paid order" not in page.text, "the internal subject is on a Marathi page"
    # stored untouched: the admin queue sorts on it
    assert tickets.for_order("ord_mr")[0].subject.startswith("Paid order")


def test_no_stored_text_field_is_rendered_straight_onto_a_translated_page():
    """THE GUARD FOR A CLASS OF BUG I HIT THREE TIMES IN ONE MORNING.

    The category, then the status, then the automatic ticket's subject - each one a string stored in
    English for the admin queue and printed, unchanged, onto a page that was otherwise entirely
    Marathi or Hindi. Every one of them passed every test, because no assertion compares a word on a
    page against the language of the page it is on.

    So: the customer's template may reach into `item.ticket` only for fields that carry no English
    of ours. `reference` is RK-T-00001 and `id` is tkt_<hex>; both are identifiers, not words.
    Anything else has to come through the context as a localised value - `item.subject`,
    `item.status` - which is a deliberate act somebody has to perform.
    """
    import re

    allowed = {"reference", "id"}
    html = pathlib.Path("app/web/templates/support.html").read_text(encoding="utf-8")
    reached = set(re.findall(r"item\.ticket\.(\w+)", html))
    assert reached <= allowed, (
        f"{sorted(reached - allowed)} is stored English going straight onto a translated page; "
        f"localise it in support.py and pass it through the context instead")


def test_every_thread_rule_matches_a_class_the_page_actually_renders(client):
    """CSS FOR MARKUP THAT DOES NOT EXIST, twice in one morning. The admin queue's `.tag` rules
    lived in a stylesheet that page never loads; then I wrote this very block against `is-us` /
    `is-them`, which are the ADMIN template's class names and appear nowhere on the customer's page.

    Both are invisible to every other kind of test: the markup is valid, the stylesheet parses, the
    page returns 200, and nothing is styled. So this pairs the two - each `ticket__*` rule in
    site.css against the RENDERED page, because two of these classes are built by Jinja and are not
    in the template source at all.
    """
    import re

    one = tickets.open_customer_ticket(MINE, "Refund", "Please refund.")
    tickets.reply(one.id, tickets.STAFF, "Done.")
    html = sign_in(client).get("/support").text
    css = pathlib.Path("app/static/css/site.css").read_text(encoding="utf-8")

    styled = set(re.findall(r"\.(ticket__[\w-]+)", css))
    assert styled, "the thread lost its styling entirely"
    missing = sorted(c for c in styled if c not in html)
    assert not missing, f"site.css styles {missing}, which this page never renders"
