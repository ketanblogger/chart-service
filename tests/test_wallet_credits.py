"""Credits we issue: the bonus, the late-delivery apology, goodwill, and a refund paid as balance.

Invented addresses throughout.
"""

import pytest

from app.payments import store, wallet, wallet_credits, wallet_settings


WHO = "credit-test@example.com"


def _eligible(product="jeevanpath-report", paise=5_000):
    """Switch the credit on for one product, the way the admin page would."""
    wallet_settings.set(wallet_settings.BONUS_ENABLED, "1")
    wallet_settings.set(wallet_settings.BONUS_PRODUCTS, product)
    wallet_settings.set(wallet_settings.BONUS_PAISE, str(paise))


def _order(amount=29_900, kind="report", email=WHO, product="kundali-report"):
    return store.insert_order(order_id=store.new_order_id(), product=product, kind=kind,
                              amount_paise=amount, currency="INR",
                              razorpay_order_id="rzp_" + store.new_order_id()[4:14],
                              user_id="u_test", email=email)


def test_the_bonus_is_off_until_somebody_turns_it_on():
    """A credit that starts paying itself out the moment the code ships is one nobody chose."""
    assert wallet_credits.bonus_enabled() is False
    assert wallet_credits.report_bonus(_order()) is None
    assert wallet.balance_paise(WHO) == 0


def test_the_switch_alone_pays_nothing_until_a_product_is_named():
    """TWO GUARDS, with different reasons: the switch is "we have not launched this", the empty
    product list is "nobody has said which products earn it". Either one alone defaulting to yes
    would turn the credit on the moment somebody changed the other."""
    wallet_settings.set(wallet_settings.BONUS_ENABLED, "1")
    assert wallet_settings.bonus_products() == frozenset()
    assert wallet_credits.report_bonus(_order()) is None
    assert wallet.balance_paise(WHO) == 0


def test_only_the_named_product_earns_the_credit():
    """The rule is a product list, not a price threshold. A threshold would have made any future
    Rs 349 product eligible without anybody deciding so - and it is the Rs 99, Rs 199 and Rs 299
    reports that must never pay it, by name."""
    _eligible("jeevanpath-report")
    for cheap in ("kundali-report-simple", "numerology-report", "kundali-report"):
        assert wallet_credits.report_bonus(_order(product=cheap)) is None, cheap
    assert wallet.balance_paise(WHO) == 0
    assert wallet_credits.report_bonus(_order(amount=99_900, product="jeevanpath-report")) is not None
    assert wallet.balance_paise(WHO) == 5_000


def test_the_amount_comes_from_the_settings_table():
    """So changing it is not a deploy."""
    _eligible("jeevanpath-report", paise=7_500)
    wallet_credits.report_bonus(_order(amount=99_900, product="jeevanpath-report"))
    assert wallet.balance_paise(WHO) == 7_500


def test_a_paid_report_earns_one_bonus_however_many_times_the_payment_is_confirmed():
    """Keyed on the order, because verify, the webhook and a reconcile all run this."""
    _eligible("jeevanpath-report")
    order = _order(amount=99_900, product="jeevanpath-report")
    first = wallet_credits.report_bonus(order)
    again = wallet_credits.report_bonus(order)
    assert first is not None and again is None
    assert wallet.balance_paise(WHO) == 5_000
    assert len([e for e in wallet.entries(WHO) if e.kind == wallet.BONUS]) == 1


def test_a_pack_of_questions_is_not_a_report():
    _eligible("jeevanpath-report")
    assert wallet_credits.report_bonus(_order(kind="pack", product="jeevanpath-report")) is None


def test_a_missed_promise_credits_once_and_cannot_be_switched_off():
    """A promise we made and broke is not a marketing feature."""
    assert wallet_credits.bonus_enabled() is False       # the bonus switch must not reach this
    order = _order()
    assert wallet_credits.delivery_miss_credit(order) is not None
    assert wallet_credits.delivery_miss_credit(order) is None, "a second apology for one miss"
    assert wallet.balance_paise(WHO) == 5_000
    assert [e.kind for e in wallet.entries(WHO)] == [wallet.DELIVERY_MISS]


def test_a_refund_paid_as_balance_needs_a_reason_and_cannot_exceed_what_was_paid():
    order = _order(amount=29_900)
    with pytest.raises(wallet.WalletError, match="reason"):
        wallet_credits.refund_to_wallet(order, 10_000, "")
    with pytest.raises(wallet.WalletError, match="more than"):
        wallet_credits.refund_to_wallet(order, 50_000, "changed their mind")
    entry = wallet_credits.refund_to_wallet(order, 29_900, "report was wrong")
    assert entry is not None and wallet.balance_paise(WHO) == 29_900
    assert "report was wrong" in [e.note for e in wallet.entries(WHO)][0]


def test_a_gateway_refund_does_not_also_credit_the_wallet(tmp_path, monkeypatch):
    """THE EXPENSIVE MISTAKE THIS GUARDS. Razorpay refunding a payment sends the money back to the
    card; `refund.processed` is the bookkeeping for that. If it ALSO credited the wallet we would
    have paid the same refund twice, and nothing would look wrong until the month's numbers were
    short. Asserted against the real webhook path, not against the intention."""
    import hashlib
    import hmac
    import json

    from fastapi.testclient import TestClient

    from app.main import app

    monkeypatch.setenv("RAZORPAY_KEY_ID", "rzp_test_ref")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", "secret")
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", "whsecret")
    payload = {"entity": "event", "event": "refund.processed", "created_at": 1790000000,
               "payload": {"refund": {"entity": {"id": "rfnd_001", "amount": 29_900,
                                                 "currency": "INR", "status": "processed",
                                                 "payment_id": "pay_Refunded01"}}}}
    body = json.dumps(payload, separators=(",", ":")).encode()
    with TestClient(app) as client:
        # Created INSIDE the running app on purpose. Built before startup, this paid order is picked
        # up by the resume-unfinished-orders pass that runs when the app starts, which then tries to
        # fulfil a fixture that has no report attached - a crash in the test's own scaffolding that
        # says nothing about refunds.
        order = _order(amount=29_900)
        store.mark_paid(order["razorpay_order_id"], "pay_Refunded01", "webhook")
        client.post("/api/payments/webhook", content=body, headers={
            "Content-Type": "application/json",
            "X-Razorpay-Signature": hmac.new(b"whsecret", body, hashlib.sha256).hexdigest()})
    assert wallet.balance_paise(WHO) == 0, (
        "a gateway refund credited the wallet as well - the customer was paid twice")


def test_a_manual_adjustment_records_who_and_why_and_can_take_balance_back():
    wallet_credits.goodwill(WHO, 20_000, "apology for the delay", by="admin")
    assert wallet.balance_paise(WHO) == 20_000
    with pytest.raises(wallet.WalletError, match="reason"):
        wallet_credits.goodwill(WHO, 5_000, "   ")
    with pytest.raises(wallet.WalletError, match="zero"):
        wallet_credits.goodwill(WHO, 0, "nothing")
    wallet_credits.goodwill(WHO, -5_000, "credited in error", by="admin")
    assert wallet.balance_paise(WHO) == 15_000
    assert all("admin" in (e.note or "") for e in wallet.entries(WHO))


def test_taking_back_more_than_the_balance_is_refused():
    """A manual adjustment must not be a way to push somebody negative."""
    wallet_credits.goodwill(WHO, 5_000, "small credit")
    with pytest.raises(wallet.InsufficientBalance):
        wallet_credits.goodwill(WHO, -9_000, "clawback")
    assert wallet.balance_paise(WHO) == 5_000
