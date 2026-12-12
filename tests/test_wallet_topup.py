"""Money INTO the wallet: a Razorpay payment becoming exactly one ledger credit.

Every address here is synthetic.
"""

import hashlib
import hmac
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments import razorpay, wallet, wallet_topup

KEY_ID, KEY_SECRET, WEBHOOK_SECRET = "rzp_test_wallet", "secret", "whsecret"
WHO = "recharge-test@example.com"


@pytest.fixture
def live(tmp_path, monkeypatch):
    """Payments configured and Razorpay faked. APP_DB is already this test's own, from conftest."""
    monkeypatch.setenv("RAZORPAY_KEY_ID", KEY_ID)
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", KEY_SECRET)
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", WEBHOOK_SECRET)
    counter = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        counter["n"] += 1
        return httpx.Response(200, json={"id": f"order_Wallet{counter['n']:03d}", "entity": "order",
                                         "amount": body["amount"], "amount_paid": 0,
                                         "amount_due": body["amount"], "currency": body["currency"],
                                         "receipt": body["receipt"], "status": "created",
                                         "attempts": 0, "notes": body["notes"]})

    monkeypatch.setattr(razorpay, "_transport", httpx.MockTransport(handler))
    with TestClient(app) as client:
        yield client


def _webhook(client, razorpay_order_id: str, amount: int, *, payment_id="pay_Wallet01",
             event_id=None, currency="INR"):
    payload = {"entity": "event", "account_id": "acc_Test", "event": "payment.captured",
               "contains": ["payment"], "created_at": 1790000000,
               "payload": {"payment": {"entity": {"id": payment_id, "entity": "payment",
                                                  "amount": amount, "currency": currency,
                                                  "status": "captured",
                                                  "order_id": razorpay_order_id,
                                                  "captured": True}}}}
    body = json.dumps(payload, separators=(",", ":")).encode()
    headers = {"Content-Type": "application/json",
               "X-Razorpay-Signature": hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()}
    if event_id is not None:
        headers["X-Razorpay-Event-Id"] = event_id
    return client.post("/api/payments/webhook", content=body, headers=headers)


def test_a_verified_recharge_credits_the_wallet_once(live):
    """The path the whole feature rests on, end to end through the signed webhook."""
    started = wallet_topup.start(WHO, 19_900)
    assert wallet.balance_paise(WHO) == 0, "the balance moved before anything was paid"

    reply = _webhook(live, started["razorpay_order_id"], 19_900)
    assert reply.status_code == 200, reply.text[:300]
    assert reply.json().get("status") == "wallet_credited", reply.text[:300]
    assert wallet.balance_paise(WHO) == 19_900
    assert wallet_topup.by_razorpay_id(started["razorpay_order_id"])["status"] == wallet_topup.PAID


def test_a_replayed_webhook_does_not_credit_twice(live):
    """Razorpay retries. The second delivery must leave the balance alone.

    Sent with NO event id on purpose, so the store's event-id de-duplication cannot be what saves us
    and the ledger's own key has to do the work. With an event id this test would pass even if the
    credit were not idempotent at all.
    """
    started = wallet_topup.start(WHO, 49_900)
    first = _webhook(live, started["razorpay_order_id"], 49_900)
    again = _webhook(live, started["razorpay_order_id"], 49_900)
    assert first.json().get("status") == "wallet_credited"
    assert again.json().get("status") == "wallet_already_credited", again.text[:300]
    assert wallet.balance_paise(WHO) == 49_900
    assert len([e for e in wallet.entries(WHO) if e.kind == wallet.TOPUP]) == 1


def test_a_payment_for_the_wrong_amount_credits_nothing(live):
    """The webhook's signature proves Razorpay sent it. It does not prove the amount.

    Without this check the wallet would be a place to pay one rupee against a thousand-rupee order
    and be credited the thousand.
    """
    started = wallet_topup.start(WHO, 99_900)
    reply = _webhook(live, started["razorpay_order_id"], 100)
    assert reply.json().get("status") == "amount_mismatch", reply.text[:300]
    assert wallet.balance_paise(WHO) == 0
    assert wallet_topup.by_razorpay_id(started["razorpay_order_id"])["status"] == wallet_topup.CREATED


def test_a_payment_in_another_currency_credits_nothing(live):
    """Same reasoning as the amount: the signature says nothing about what was actually paid."""
    started = wallet_topup.start(WHO, 19_900)
    reply = _webhook(live, started["razorpay_order_id"], 19_900, currency="USD")
    assert reply.json().get("status") == "amount_mismatch"
    assert wallet.balance_paise(WHO) == 0


def test_an_event_for_an_unrelated_order_is_still_ignored(live):
    """The recharge lookup must not turn every unknown order on the Razorpay account into a credit."""
    reply = _webhook(live, "order_SomebodyElse", 19_900)
    assert reply.json().get("status") == "ignored", reply.text[:300]
    assert wallet.balance_paise(WHO) == 0


def test_a_recharge_is_not_an_order_so_nothing_invoices_or_fulfils_it(live):
    """The reason this lives outside `orders`, asserted rather than left as a comment.

    An orders row is invoiced and is picked up by fulfilment. A recharge is money in, not a supply:
    an invoice for it would be an invoice for something that has not been bought, and a fulfilment
    pass over it would either write a report nobody ordered or wait forever for one that cannot
    exist.
    """
    from app.payments import store

    started = wallet_topup.start(WHO, 19_900)
    _webhook(live, started["razorpay_order_id"], 19_900)
    assert store.by_razorpay_id(started["razorpay_order_id"]) is None, (
        "the recharge created an order row; it will be invoiced and fulfilled")
    assert wallet.balance_paise(WHO) == 19_900


def test_the_recharge_limits_are_enforced_before_razorpay_is_asked_for_anything(live):
    """Rs 49 to Rs 10,000, as decided. Checked before a Razorpay order exists, so a refused amount
    leaves nothing half-created for a webhook to find later."""
    with pytest.raises(wallet.WalletError, match="smallest"):
        wallet_topup.start(WHO, 4_800)
    with pytest.raises(wallet.WalletError, match="largest"):
        wallet_topup.start(WHO, 1_000_100)
    assert wallet_topup.for_email(WHO) == [], "a refused recharge was recorded anyway"
    # The boundaries themselves are allowed.
    assert wallet_topup.validate_amount(4_900) == 4_900
    assert wallet_topup.validate_amount(1_000_000) == 1_000_000


def test_one_inbox_is_one_wallet_however_the_recharge_was_addressed(live):
    """The top-up normalises its address the same way the ledger and the accounts table do."""
    started = wallet_topup.start("Recharge.Test+top@googlemail.com", 19_900)
    _webhook(live, started["razorpay_order_id"], 19_900)
    assert wallet.balance_paise("rechargetest@gmail.com") == 19_900
