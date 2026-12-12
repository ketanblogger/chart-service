"""The matching report costs what the page says it costs, in all three languages.

DECISION (49): Rs 199 against a Rs 399 list, replacing a flat Rs 119. The list price moved in
app/payments/catalogue.py and the sale price is an offer row seeded by app/payments/offers.py, which is
what puts the strike-through on the page.

WHY THIS FILE EXISTS RATHER THAN ONE MORE ASSERTION SOMEWHERE. app/ai/chat.py:50 records what happens
without it: a paywall and a catalogue that "both happened to say 99", and the morning the catalogue moved
to 119 the page would have ADVERTISED 99 while checkout CHARGED 119. Nobody would have noticed until a
customer did. So this asks one question in three places at once - the catalogue, the page, and the till -
and it asks it for every language, because the page is rendered per tree and a price can go missing from
one of them alone.
"""
import datetime as dt
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments import catalogue, offers, razorpay, store
from app.web import i18n

SLUG = "matching-report"
BIRTH = {"date": "1991-04-03", "time": "10:12", "lat": 18.5204, "lon": 73.8567, "tz": "Asia/Kolkata"}
PLACE = "27"   # the state code the API wants: two characters, not a label


#: Obviously fake, and never read by anything that talks to Razorpay: the transport below is replaced,
#: so no request leaves this process. The standing rule on this project is that payment paths are never
#: exercised against live keys, and the way to keep it is to make the keys unusable rather than to
#: remember not to use them.
KEY_ID, KEY_SECRET, WEBHOOK_SECRET = "rzp_test_matching", "secret_matching", "whsec_matching"


@pytest.fixture
def client(monkeypatch):
    """Payments configured with fake keys and Razorpay replaced by a transport that never leaves here.

    The fake order endpoint ECHOES the amount it was sent, which is the whole point: whatever it
    reports is what OUR side computed and would have charged, so the assertion still catches a page
    and a till that disagree."""
    monkeypatch.setenv("RAZORPAY_KEY_ID", KEY_ID)
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", KEY_SECRET)
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", WEBHOOK_SECRET)

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        return httpx.Response(200, json={"id": f"order_Match{body['amount']}", "entity": "order",
                                         "amount": body["amount"], "amount_paid": 0,
                                         "amount_due": body["amount"], "currency": body["currency"],
                                         "receipt": body["receipt"], "status": "created",
                                         "attempts": 0, "notes": body["notes"]})

    monkeypatch.setattr(razorpay, "_transport", httpx.MockTransport(handler))
    with TestClient(app) as ready:
        yield ready


def test_the_sale_price_and_the_list_price_are_what_the_decision_asked_for(client):
    assert catalogue.price_inr(SLUG) == 199
    assert catalogue.list_price_inr(SLUG) == 399


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_page_the_catalogue_and_the_till_all_say_the_same_number(client, lang):
    """THE THREE PLACES A PRICE CAN DISAGREE. A page read from one source, a checkout read from
    another, and a catalogue nobody reads at all is how a customer is charged more than they agreed."""
    page = client.get(i18n.url_for("matching", lang)).text
    sale, listed = catalogue.price_inr(SLUG), catalogue.list_price_inr(SLUG)

    assert str(sale) in page, f"{lang}: the page does not show the price it charges ({sale})"
    assert str(listed) in page, f"{lang}: the struck-through list price {listed} is missing"
    assert "119" not in page, f"{lang}: the old price is still printed somewhere on the page"

    made = client.post("/api/payments/order", json={
        "product": SLUG, "language": lang, "birth": BIRTH, "boy": BIRTH, "girl": BIRTH,
        "email": "buyer@example.invalid", "place_of_supply": PLACE})
    assert made.status_code == 200, made.text[:400]
    order = store.by_razorpay_id(made.json()["order_id"])
    assert order["amount_paise"] == sale * 100, (
        f"{lang}: the page says {sale} and the till asks {order['amount_paise'] / 100}")


def test_an_order_already_placed_at_the_old_price_is_still_honoured_at_it(client):
    """(49) IN AS MANY WORDS: "Any order already placed at Rs 119 is honoured at Rs 119; only new
    orders get Rs 199."

    THE FIRST VERSION OF THIS TEST WAS WORTHLESS - it asserted the amount was "in (19900, 11900)",
    which is true whichever happens, so it would have passed a repricing that reached backwards into
    old orders. What follows asserts a CONSEQUENCE instead, one that can only come out right if the
    stored row and not today's catalogue decides what the buyer paid: a refund is capped at what they
    actually paid, so against a Rs 119 order a Rs 199 refund must be REFUSED and a Rs 119 one allowed.
    If anything recomputed the amount from the catalogue, the refused call would succeed.
    """
    from app.payments import wallet, wallet_credits

    made = client.post("/api/payments/order", json={
        "product": SLUG, "language": "en", "birth": BIRTH, "boy": BIRTH, "girl": BIRTH,
        "email": "buyer@example.invalid", "place_of_supply": PLACE})
    order = store.by_razorpay_id(made.json()["order_id"])
    assert order["amount_paise"] == 19900, "a new order should be at today's price"

    old = dict(order, amount_paise=11900)   # the same order as it would have been placed last week

    assert catalogue.price_inr(SLUG) == 199, "the catalogue has moved on, which is the point"
    with pytest.raises(wallet.WalletError) as refused:
        wallet_credits.refund_to_wallet(old, 19900, "testing the ceiling")
    assert "11900" in str(refused.value), (
        "the ceiling was not taken from the order: today's price reached backwards into an old sale")

    entry = wallet_credits.refund_to_wallet(old, 11900, "refunded at the price actually paid")
    assert entry is not None and entry.delta_paise == 11900


# ---- the end of the sale, which (62) made a real date rather than a decoration ----------------------
#
# (62)(A): "Rs 199 sale, Rs 399 list with strike-through, ending 31 January 2027 23:59 IST; from
# 1 Feb 2027 00:00 IST the price becomes Rs 399 automatically." A strike-through against a price that
# is never charged is a misleading reference price and a countdown is false urgency, so the honest
# version is a real end date shown as plain text - and a real end date is only honest if it actually
# happens. These check that it does, on the right side of the right midnight.


FLIP = dt.date(2027, 2, 1)


@pytest.mark.parametrize("day,expected,on_sale", [
    (FLIP - dt.timedelta(days=2), 199, True),    # 30 January, plainly inside
    (FLIP - dt.timedelta(days=1), 199, True),    # 31 January, the LAST day, still Rs 199
    (FLIP, 399, False),                          # 1 February, the first morning at list
    (FLIP + dt.timedelta(days=1), 399, False),   # and it stays there
])
def test_the_sale_ends_on_the_day_it_says_it_ends(client, day, expected, on_sale):
    live = offers.live(today=day)
    assert ("matching-report" in live) is on_sale, f"{day}: the offer is on the wrong side of its end"
    if on_sale:
        assert live["matching-report"].price_inr == expected
        assert live["matching-report"].ends == FLIP - dt.timedelta(days=1), "the end date moved"


def test_the_strike_through_goes_when_the_sale_does(client, monkeypatch):
    """THE PRICE AND THE PROMISE HAVE TO MOVE TOGETHER. A page that drops to Rs 399 while still
    showing "Regular price Rs 399" struck through is claiming a discount it is not giving, which is
    the exact thing a struck-through reference price must never do."""
    page_url = i18n.url_for("matching", "en")

    on = client.get(page_url).text
    # NAMED BY ITS CLASS, not by "<s". That substring also matches <span>, <script> and <section>,
    # so it is true of every page ever rendered here - it would have passed with no struck-through
    # price anywhere, and then the "it is gone afterwards" check below would have been proving
    # nothing about nothing.
    assert "cta__offer-was" in on, "there is no struck-through price while the sale is running"
    assert str(catalogue.list_price_inr(SLUG)) in on, "the list price is not shown while on sale"

    real = offers.offer_for
    monkeypatch.setattr(offers, "offer_for", lambda slug, when=None: real(slug, FLIP))
    after = client.get(page_url).text
    assert "cta__offer-was" not in after, (
        "the struck-through 'regular price' is still on the page after the sale ended")
    assert str(catalogue.list_price_inr(SLUG)) in after, "the page should now simply charge the list price"


def test_the_sale_ends_at_an_IST_midnight_and_not_a_UTC_one(client):
    """FIVE AND A HALF HOURS OF WRONG PRICE, if this is read in the wrong zone. 1 February 00:05 IST is
    still 31 January 18:35 UTC, so a shop that asks the server's clock for "today" would go on selling
    at Rs 199 for most of the evening of the 31st and then charge Rs 399 while the page still said
    Rs 199. The catalogue asks for the IST date; this is the test that says so."""
    from app.rashifal.periods import to_ist

    just_after_ist_midnight = dt.datetime(2027, 1, 31, 18, 35, tzinfo=dt.timezone.utc)
    assert to_ist(just_after_ist_midnight).date() == FLIP, "to_ist is not reading the Indian date"
    assert "matching-report" not in offers.live(today=to_ist(just_after_ist_midnight).date()), (
        "the sale is still running at five past midnight in India")

    just_before = dt.datetime(2027, 1, 31, 18, 25, tzinfo=dt.timezone.utc)   # 23:55 IST on the 31st
    assert to_ist(just_before).date() == FLIP - dt.timedelta(days=1)
    assert offers.live(today=to_ist(just_before).date())["matching-report"].price_inr == 199
