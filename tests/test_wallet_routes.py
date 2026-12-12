"""The wallet as a customer meets it: the balance endpoint, a recharge, and buying with a balance.

Invented addresses and birth details throughout.
"""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments import razorpay, service, store, wallet
from app.web import accounts

WHO = "routes-test@example.com"
BORN = {"date": "1991-03-14", "time": "08:20", "city": "Pune"}


@pytest.fixture
def live(tmp_path, monkeypatch):
    monkeypatch.setenv("RAZORPAY_KEY_ID", "rzp_test_routes")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", "secret")
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", "whsecret")
    n = {"i": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        n["i"] += 1
        n["last"] = body["amount"]
        return httpx.Response(200, json={"id": f"order_Rt{n['i']:03d}", "entity": "order",
                                         "amount": body["amount"], "amount_paid": 0,
                                         "amount_due": body["amount"], "currency": body["currency"],
                                         "receipt": body["receipt"], "status": "created",
                                         "attempts": 0, "notes": body["notes"]})

    monkeypatch.setattr(razorpay, "_transport", httpx.MockTransport(handler))
    monkeypatch.setattr(service, "_email_order_link", lambda order: None)
    monkeypatch.setattr(service, "_spawn", lambda fn, *args: None)
    monkeypatch.setattr(service, "fulfil", lambda order, **kw: None)
    with TestClient(app) as client:
        yield client, n


def _signed_in(client, monkeypatch, email=WHO):
    """Sign in by the one seam the routes read: whatever `accounts.session_email` answers."""
    monkeypatch.setattr(accounts, "session_email", lambda request: email)
    return client


def test_a_signed_out_visitor_gets_a_zero_balance_and_not_an_error(live, monkeypatch):
    """The buy panel asks this on every page load. A 401 for a normal state is an error in a console."""
    client, _ = live
    monkeypatch.setattr(accounts, "session_email", lambda request: None)
    reply = client.get("/api/payments/wallet")
    assert reply.status_code == 200, reply.text[:200]
    assert reply.json() == {"signed_in": False, "balance_paise": 0, "balance_inr": 0, "entries": []}


def test_the_statement_never_exposes_the_idempotency_key_or_the_address(live, monkeypatch):
    """The key is the one string that makes a credit exactly-once."""
    client, _ = live
    _signed_in(client, monkeypatch)
    wallet.credit(WHO, 19_900, wallet.TOPUP, key="secret-key-abc", note="wallet recharge")
    body = client.get("/api/payments/wallet").json()
    assert body["signed_in"] is True and body["balance_inr"] == 199
    assert "secret-key-abc" not in json.dumps(body), "the ledger key reached the browser"
    assert WHO not in json.dumps(body["entries"]), "the address was echoed into the statement"


def test_a_recharge_needs_an_account_and_respects_the_limits(live, monkeypatch):
    client, _ = live
    monkeypatch.setattr(accounts, "session_email", lambda request: None)
    assert client.post("/api/payments/wallet/topup", json={"amount_inr": 199}).status_code == 401

    _signed_in(client, monkeypatch)
    assert client.post("/api/payments/wallet/topup", json={"amount_inr": 48}).status_code == 422
    assert client.post("/api/payments/wallet/topup", json={"amount_inr": 10_001}).status_code == 422
    ok = client.post("/api/payments/wallet/topup", json={"amount_inr": 199})
    assert ok.status_code == 200, ok.text[:200]
    assert ok.json()["amount"] == 19_900
    assert wallet.balance_paise(WHO) == 0, "a started recharge moved the balance before it was paid"


def test_a_balance_that_covers_the_price_buys_without_the_gateway(live, monkeypatch):
    """No Razorpay order at all, the order marked paid, and the balance spent exactly once."""
    client, counts = live
    _signed_in(client, monkeypatch)
    wallet.credit(WHO, 50_000, wallet.TOPUP, key="k-full")
    before = counts["i"]

    reply = client.post("/api/payments/order", json={
        "product": "kundali-report", "language": "en", "birth": BORN, "email": WHO,
        "place_of_supply": "27", "use_wallet": True})
    assert reply.status_code == 200, reply.text[:400]
    body = reply.json()
    assert body.get("paid_from_wallet") is True and body["amount"] == 0
    assert counts["i"] == before, "a Razorpay order was created for a purchase needing no gateway"
    assert wallet.balance_paise(WHO) == 50_000 - 29_900
    assert len([e for e in wallet.entries(WHO) if e.kind == wallet.DEBIT]) == 1


def test_a_wallet_purchase_still_gets_its_tax_invoice(live, monkeypatch):
    """No invoice on the recharge, an invoice when the balance BUYS something. That is the rule, and
    a wallet-paid sale is a sale."""
    client, _ = live
    _signed_in(client, monkeypatch)
    wallet.credit(WHO, 50_000, wallet.TOPUP, key="k-inv")
    reply = client.post("/api/payments/order", json={
        "product": "kundali-report", "language": "en", "birth": BORN, "email": WHO,
        "place_of_supply": "27", "use_wallet": True})
    assert reply.status_code == 200, reply.text[:300]
    # `order_id` from public_view is the razorpay id, which for a wallet purchase is the synthetic
    # `wallet_<order id>` - no gateway was involved, and that is the row's own key.
    paid = store.by_razorpay_id(reply.json()["order_id"])
    assert paid is not None, "could not find the order that was just paid"
    assert paid["status"] == "paid"
    assert paid["invoice_no"], "a wallet-paid sale was not invoiced"


def test_too_small_a_balance_refuses_the_purchase_instead_of_half_paying_it(live, monkeypatch):
    """A balance under the price goes down the PART-wallet path, which needs the gateway. Asking for
    wallet-only with too little must not produce a paid order with nothing behind it."""
    client, counts = live
    _signed_in(client, monkeypatch)
    wallet.credit(WHO, 5_000, wallet.TOPUP, key="k-small")
    before = counts["i"]

    reply = client.post("/api/payments/order", json={
        "product": "kundali-report", "language": "en", "birth": BORN, "email": WHO,
        "place_of_supply": "27", "use_wallet": True})
    assert reply.status_code == 200, reply.text[:300]
    body = reply.json()
    assert body["amount"] == 29_900 - 5_000, "the gateway was not asked for the shortfall"
    assert body["wallet_paise"] == 5_000
    assert counts["i"] == before + 1, "no Razorpay order was created for the shortfall"
    assert wallet.balance_paise(WHO) == 5_000, "the balance was spent before the gateway confirmed"


def test_not_asking_for_the_wallet_leaves_it_alone(live, monkeypatch):
    client, _ = live
    _signed_in(client, monkeypatch)
    wallet.credit(WHO, 50_000, wallet.TOPUP, key="k-untouched")
    reply = client.post("/api/payments/order", json={
        "product": "kundali-report", "language": "en", "birth": BORN, "email": WHO,
        "place_of_supply": "27"})
    assert reply.status_code == 200, reply.text[:300]
    assert reply.json()["amount"] == 29_900
    assert wallet.balance_paise(WHO) == 50_000
