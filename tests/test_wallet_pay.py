"""Spending a balance: all of a price, part of it, and what happens when the two races.

Every address and name here is invented.
"""

import hashlib
import hmac
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments import razorpay, service, store, wallet, wallet_pay

KEY_ID, KEY_SECRET, WEBHOOK_SECRET = "rzp_test_wpay", "secret", "whsecret"
WHO = "spender-test@example.com"


@pytest.fixture
def live(tmp_path, monkeypatch):
    monkeypatch.setenv("RAZORPAY_KEY_ID", KEY_ID)
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", KEY_SECRET)
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", WEBHOOK_SECRET)
    seen = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        seen["n"] += 1
        seen["last_amount"] = body["amount"]
        return httpx.Response(200, json={"id": f"order_Pay{seen['n']:03d}", "entity": "order",
                                         "amount": body["amount"], "amount_paid": 0,
                                         "amount_due": body["amount"], "currency": body["currency"],
                                         "receipt": body["receipt"], "status": "created",
                                         "attempts": 0, "notes": body["notes"]})

    monkeypatch.setattr(razorpay, "_transport", httpx.MockTransport(handler))
    monkeypatch.setattr(service, "_email_order_link", lambda order: None)
    monkeypatch.setattr(service, "_spawn", lambda fn, *args: None)   # no background fulfilment
    monkeypatch.setattr(service, "fulfil", lambda order, **kw: None)  # the report itself is not the subject
    with TestClient(app) as client:
        yield client, seen


def _order(amount=99_900, wallet_paise=0, rzp="order_Fixed01"):
    return store.insert_order(order_id=store.new_order_id(), product="kundali-report", kind="report",
                              amount_paise=amount, currency="INR", razorpay_order_id=rzp,
                              user_id="u_test", email=WHO, wallet_paise=wallet_paise)


def _webhook(client, rzp_id, amount, *, payment_id="pay_Spend01", event_id=None):
    payload = {"entity": "event", "event": "payment.captured", "created_at": 1790000000,
               "payload": {"payment": {"entity": {"id": payment_id, "amount": amount,
                                                  "currency": "INR", "status": "captured",
                                                  "order_id": rzp_id}}}}
    body = json.dumps(payload, separators=(",", ":")).encode()
    headers = {"Content-Type": "application/json",
               "X-Razorpay-Signature": hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()}
    if event_id:
        headers["X-Razorpay-Event-Id"] = event_id
    return client.post("/api/payments/webhook", content=body, headers=headers)


def test_the_split_asks_the_gateway_only_for_what_the_wallet_cannot_cover(live):
    """The arithmetic the whole feature rests on, including the two boundaries."""
    wallet.credit(WHO, 30_000, wallet.TOPUP, key="k-split")
    assert wallet_pay.split(99_900, WHO, True) == (30_000, 69_900)
    assert wallet_pay.split(20_000, WHO, True) == (20_000, 0), "a balance that covers it should pay it all"
    assert wallet_pay.split(99_900, WHO, False) == (0, 99_900), "a wallet not asked for is not spent"
    assert wallet_pay.split(99_900, None, True) == (0, 99_900), "no account, no balance"


def test_a_part_wallet_order_is_fulfilled_and_the_balance_is_debited_once(live):
    """THE CASE THAT WOULD HAVE BROKEN SILENTLY. The webhook compares what Razorpay says was paid
    against the order's price, and for a part-wallet order the gateway was only ever asked for the
    shortfall - so without the gateway-share check this payment is called an amount mismatch and a
    paid order is never fulfilled."""
    client, _ = live
    wallet.credit(WHO, 30_000, wallet.TOPUP, key="k-part")
    order = _order(amount=99_900, wallet_paise=30_000, rzp="order_Part01")

    reply = _webhook(client, "order_Part01", 69_900)       # the shortfall, not the price
    assert reply.json().get("status") not in ("amount_mismatch", "ignored"), reply.text[:300]
    assert store.get_order(order["id"])["status"] == "paid"
    assert wallet.balance_paise(WHO) == 0, "the wallet share was not debited"
    assert len([e for e in wallet.entries(WHO) if e.kind == wallet.DEBIT]) == 1


def test_paying_the_shortfall_twice_over_debits_the_wallet_once(live):
    """Double click, or verify and the webhook both landing. The debit is keyed on the order id, so
    the three paths that can confirm one payment cannot take the money three times."""
    client, _ = live
    wallet.credit(WHO, 50_000, wallet.TOPUP, key="k-dbl")
    _order(amount=99_900, wallet_paise=50_000, rzp="order_Dbl01")

    _webhook(client, "order_Dbl01", 49_900, payment_id="pay_A")
    _webhook(client, "order_Dbl01", 49_900, payment_id="pay_A")
    service.confirm_payment("order_Dbl01", "pay_A", "verify")   # the third path, for good measure
    assert wallet.balance_paise(WHO) == 0
    assert len([e for e in wallet.entries(WHO) if e.kind == wallet.DEBIT]) == 1


def test_an_ordinary_card_order_is_unaffected_by_any_of_this(live):
    """`wallet_paise` is 0 for every sale that existed before this feature, so the amount check has
    to behave exactly as it did - including still refusing a wrong amount."""
    client, _ = live
    _order(amount=29_900, wallet_paise=0, rzp="order_Card01")
    assert _webhook(client, "order_Card01", 29_900).json().get("status") != "amount_mismatch"
    _order(amount=29_900, wallet_paise=0, rzp="order_Card02")
    assert _webhook(client, "order_Card02", 100).json().get("status") == "amount_mismatch", (
        "a wrong amount stopped being refused")


def test_a_balance_spent_elsewhere_still_delivers_the_order_and_says_so(live, caplog):
    """The one case with no good answer. The customer paid the gateway what we asked; the balance
    went somewhere else in between. Refusing to deliver would punish them for our race, so the order
    is fulfilled and the shortfall is logged as a payment error for reconciliation."""
    import logging

    client, _ = live
    wallet.credit(WHO, 30_000, wallet.TOPUP, key="k-race")
    _order(amount=99_900, wallet_paise=30_000, rzp="order_Race01")
    wallet.debit(WHO, 30_000, key="spent-in-another-tab")     # gone before the payment lands

    with caplog.at_level(logging.ERROR, logger="app.payments.wallet_pay"):
        _webhook(client, "order_Race01", 69_900)
    assert store.get_order(store.by_razorpay_id("order_Race01")["id"])["status"] == "paid", (
        "a paid order was held hostage to our own race")
    assert any("could not be debited" in r.message or "could not be debited" in r.getMessage()
               for r in caplog.records), "the unrecoverable rupees were not reported"
    assert wallet.balance_paise(WHO) == 0, "the balance went negative"


def test_the_wallet_is_never_spent_without_being_asked_for(live):
    """A balance quietly consumed is a balance the customer was saving for something else."""
    client, _ = live
    wallet.credit(WHO, 99_900, wallet.TOPUP, key="k-unasked")
    _order(amount=29_900, wallet_paise=0, rzp="order_Unasked01")
    _webhook(client, "order_Unasked01", 29_900)
    assert wallet.balance_paise(WHO) == 99_900, "the balance was spent on an order that did not ask"
