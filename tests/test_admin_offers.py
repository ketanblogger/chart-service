"""/admin/offers - the page that lets a festival price itself without a deploy.

WHAT THESE TESTS ARE ABOUT: this is the first page in /admin that writes outside the admin package's
own tables, and what it writes is the price a customer is charged. So the tests are about the gate
(nothing unauthenticated may change a price), about refusals being honest, and about the page saying
what a customer will now pay rather than reporting a row count.
"""

import base64
import datetime as dt

import pytest
from starlette.testclient import TestClient

from app.main import app
from app.payments import catalogue, offers

AUTH = {"Authorization": "Basic " + base64.b64encode(b"t:t").decode()}
DARSHAN = "kundali-report-simple"


@pytest.fixture(autouse=True)
def _admin_credentials(monkeypatch):
    monkeypatch.setenv("ADMIN_USER", "t")
    monkeypatch.setenv("ADMIN_PASSWORD", "t")


@pytest.fixture
def client():
    with TestClient(app) as made:
        offers.seed_launch_offer()
        yield made


def test_nothing_without_credentials_can_change_a_price(client):
    """The gate, asserted on every verb rather than on the page. A price list that can be edited by
    anybody who finds the URL is worse than one that needs a deploy."""
    bare = TestClient(app)
    assert bare.get("/admin/offers").status_code == 401
    assert bare.post("/admin/offers/save",
                     data="name=x&product=kundali-report&price_inr=1&starts=2027-01-01&ends=2027-01-02"
                     ).status_code == 401
    assert bare.post("/admin/offers/delete", data="name=New+Year+offer&product=" + DARSHAN).status_code == 401
    assert catalogue.price_inr(DARSHAN) == 99, "an unauthenticated request changed the price"


def test_the_page_shows_what_each_product_charges_today(client):
    body = client.get("/admin/offers", headers=AUTH).text
    assert "Kundli Darshan" in body and "Jeevan Darpan" in body
    assert "Rs 99" in body and "Rs 299" in body
    assert "New Year offer" in body


def test_starting_an_offer_changes_what_the_till_charges(client):
    posted = client.post("/admin/offers/save", headers=AUTH, follow_redirects=False,
                         data="name=Makar+Sankranti+offer&product=" + DARSHAN
                              + "&price_inr=79&starts=2026-12-01&ends=2027-01-20")
    assert posted.status_code == 303
    assert catalogue.price_inr(DARSHAN) == 79, "the page saved an offer the till did not honour"


def test_an_offer_at_or_above_the_list_price_is_refused_and_says_why(client):
    """A struck-through Rs 299 beside a "special" Rs 399 is the fiction the whole mechanism exists to
    prevent, and the form comes back with the real sentence rather than a bare 400."""
    refused = client.post("/admin/offers/save", headers=AUTH,
                          data="name=Fake+sale&product=" + DARSHAN
                               + "&price_inr=399&starts=2026-12-01&ends=2027-01-20")
    assert refused.status_code == 400
    assert "not below the Rs 299 list price" in refused.text
    assert catalogue.price_inr(DARSHAN) == 99, "a refused offer still changed the price"


def test_an_offer_with_no_name_is_refused(client):
    """The name is printed beside the price. An unnamed offer is the "limited time" banner this
    decision exists to avoid."""
    refused = client.post("/admin/offers/save", headers=AUTH,
                          data="name=+&product=" + DARSHAN + "&price_inr=89&starts=2026-12-01&ends=2027-01-20")
    assert refused.status_code == 400
    assert "needs a name" in refused.text


def test_dates_the_wrong_way_round_are_refused(client):
    refused = client.post("/admin/offers/save", headers=AUTH,
                          data="name=Typo&product=" + DARSHAN + "&price_inr=89&starts=2027-01-20&ends=2027-01-10")
    assert refused.status_code == 400
    assert "before it starts" in refused.text


def test_ending_an_offer_is_reported_as_the_price_rise_it_is(client):
    """"Deleted" is not what happened. Kundli Darshan going back to Rs 299 is what happened, and the
    notice says so - including after the redirect, because that is the sentence worth reading before
    closing the tab."""
    ended = client.post("/admin/offers/delete", headers=AUTH, follow_redirects=False,
                        data="name=New+Year+offer&product=" + DARSHAN)
    assert ended.status_code == 303
    assert catalogue.price_inr(DARSHAN) == 299
    page = client.get(ended.headers["location"], headers=AUTH).text
    assert "now costs Rs 299" in page


def test_an_offer_about_to_end_is_flagged_with_what_the_price_becomes(client):
    """Ending happens at midnight, from a date typed weeks earlier. The band says what the price
    becomes and when, while extending it is still a choice."""
    soon = dt.date.today() + dt.timedelta(days=3)
    offers.save("Short offer", DARSHAN, 89, dt.date.today() - dt.timedelta(days=1), soon)
    body = client.get("/admin/offers", headers=AUTH).text
    assert "Ending within 14 days" in body
    assert "returns to Rs 299" in body


def test_every_write_is_audited_by_actor(client):
    """Who changed a price, and to what. The admin package audits its reads of customer data; a
    write that changes what people are charged is at least as worth recording."""
    client.post("/admin/offers/save", headers=AUTH,
                data="name=Audited+offer&product=" + DARSHAN + "&price_inr=69&starts=2026-12-01&ends=2027-01-20")
    from app import db

    with db.transaction(write=False) as conn:
        rows = [dict(row) for row in conn.execute("SELECT * FROM admin_audit ORDER BY rowid DESC LIMIT 5")]
    actions = " ".join(f"{row.get('action')} {row.get('subject')} {row.get('detail')}" for row in rows)
    assert "offer-save" in actions
    assert DARSHAN in actions, "the row does not say WHICH product was re-priced"
    assert "Rs 69" in actions and "Audited offer" in actions, "the row does not say what the price became"


def test_the_page_carries_the_no_index_and_no_store_headers(client):
    """Same as every other admin page: a price-editing form must not be cached by a proxy or found
    by a crawler."""
    headers = client.get("/admin/offers", headers=AUTH).headers
    assert headers["X-Robots-Tag"] == "noindex, nofollow"
    assert headers["Cache-Control"] == "no-store"
