"""/support - the customer's half of the ticket system, in all three trees.

/contact already existed and printed an address. That is how a paid order's six failures sat unnoticed
for about twenty-five hours: an e-mail has no state, no owner and nothing countable. These tests hold
the things that make the form worth having over the address it replaces.
"""
import pytest
from fastapi.testclient import TestClient

from app import db, tickets
from app.main import app
from app.web import i18n

PATHS = i18n.PAGES["support"]


@pytest.fixture(autouse=True)
def _clean():
    with db.transaction() as conn:
        conn.execute("DELETE FROM tickets")
        conn.execute("DELETE FROM rate_events")
    yield


@pytest.fixture
def client():
    with TestClient(app) as made:
        yield made


@pytest.mark.parametrize("lang", sorted(PATHS))
def test_the_form_exists_in_every_tree(client, lang):
    """A customer whose report failed is not going to be asked to write to us in English."""
    page = client.get(PATHS[lang])
    assert page.status_code == 200
    assert "<form" in page.text and 'name="body"' in page.text
    assert f'lang="{i18n.HTML_LANG[lang]}"' in page.text


@pytest.mark.parametrize("lang", sorted(PATHS))
def test_writing_one_puts_a_real_ticket_in_the_queue(client, lang):
    """The whole point: not an e-mail, a row the admin queue counts."""
    reply = client.post(PATHS[lang], data={"email": "buyer@example.invalid", "subject": "No report",
                                           "body": "I paid and nothing arrived.", "order_id": "ord_x"})
    assert reply.status_code == 200
    made = tickets.listing()
    assert len(made) == 1
    assert made[0].language == lang, "the ticket remembers which tree they wrote from"
    assert made[0].order_id == "ord_x" and made[0].status == tickets.OPEN


def test_the_order_number_is_optional_because_their_problem_is_the_order(client):
    """Asking somebody to prove which order they mean, when their complaint is that the order did not
    work, is how a support form becomes a second problem."""
    reply = client.post(PATHS["en"], data={"email": "buyer@example.invalid", "body": "It failed."})
    assert reply.status_code == 200 and tickets.listing()[0].order_id is None


@pytest.mark.parametrize("lang", sorted(PATHS))
def test_a_refusal_hands_back_what_they_typed(client, lang):
    """A form that empties itself when it complains has taken somebody who already has one problem
    and given them a second. The long message is the thing you must not make them write twice."""
    story = "My report never arrived and I have waited two days for it."
    reply = client.post(PATHS[lang], data={"email": "not-an-address", "body": story})
    assert reply.status_code == 400
    assert story in reply.text, "their message was thrown away"
    assert not tickets.listing(), "a refused post still wrote a ticket"


def test_an_empty_message_is_refused_because_there_is_nothing_to_answer(client):
    assert client.post(PATHS["en"], data={"email": "a@example.invalid", "body": "   "}).status_code == 400
    assert not tickets.listing()


def test_the_public_form_is_rate_limited(client):
    """THE ONLY THING BETWEEN A PUBLIC WRITER AND ANYONE WHO FINDS THE URL. Five an hour per address
    is generous for a person with a problem - somebody whose report has not come may well write three
    times - and still a ceiling."""
    codes = [client.post(PATHS["en"], data={"email": "flood@example.invalid", "body": f"n{n}"}
                         ).status_code for n in range(tickets.PER_EMAIL_HOURLY + 2)]
    assert codes.count(200) == tickets.PER_EMAIL_HOURLY
    assert codes[-1] == 429
    assert len(tickets.listing()) == tickets.PER_EMAIL_HOURLY


def test_the_limit_says_so_in_the_reader_s_own_language(client):
    from app.web.support import COPY

    for _ in range(tickets.PER_EMAIL_HOURLY):
        client.post(PATHS["mr"], data={"email": "flood2@example.invalid", "body": "n"})
    reply = client.post(PATHS["mr"], data={"email": "flood2@example.invalid", "body": "n"})
    assert reply.status_code == 429
    assert COPY["mr"]["too_many"][:20] in reply.text


def test_every_tree_has_the_footer_link_because_nobody_looks_until_it_breaks(client):
    """IN THE CHROME OF EVERY PAGE, not just on a page about support. The customer whose report failed
    is wherever they landed when they came back to find out why."""
    for lang, home in (("en", "/"), ("hi", "/hi/"), ("mr", "/mr/")):
        body = client.get(home).text
        assert PATHS[lang] in body, f"the {lang} footer does not reach the support form"


def test_the_page_carries_structured_data_that_parses():
    """A bare dict handed to base.html renders a PYTHON repr - single quotes - and the structured data
    silently fails to parse while the page looks perfect."""
    import json

    from app.web import seo

    block = seo.contact_page("Support", "/support", "d", "en-IN")
    assert json.loads(json.dumps(block))["@type"] == "ContactPage"


def test_the_copy_says_the_same_things_in_all_three_languages():
    """A language whose refusal message is missing would fall back to a KeyError at the worst moment -
    somebody with a problem, mid-complaint. Asserted over the keys, not a sample."""
    from app.web.support import COPY

    keys = {lang: set(copy) for lang, copy in COPY.items()}
    assert keys["en"] == keys["hi"] == keys["mr"], "the three copy tables have drifted apart"
    for lang, copy in COPY.items():
        assert all(str(value).strip() for value in copy.values()), f"{lang} has an empty string"
