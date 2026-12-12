"""/admin/wallet: what we owe, whose balance is whose, and the one form here that moves money.

Invented addresses throughout.
"""

import base64

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments import wallet, wallet_settings

PASSWORD = "an-admin-password-for-tests"
ONE, TWO = "holder-one@example.com", "holder-two@example.com"


@pytest.fixture(autouse=True)
def admin_env(monkeypatch):
    monkeypatch.setenv("ADMIN_USER", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD", PASSWORD)
    monkeypatch.setenv("SESSION_SECRET", "test-admin-session-secret")
    monkeypatch.setenv("BASE_URL", "https://admin.test")
    monkeypatch.setenv("ADMIN_ALERTS_ON_VIEW", "0")
    monkeypatch.setenv("REPORT_EMAIL_ENABLED", "")
    monkeypatch.delenv("RESEND_API_KEY", raising=False)


@pytest.fixture
def client():
    return TestClient(app, base_url="https://admin.test")


def header() -> dict:
    return {"Authorization": "Basic " + base64.b64encode(f"admin:{PASSWORD}".encode()).decode()}


def test_the_page_needs_the_admin_password(client):
    assert client.get("/admin/wallet").status_code in (401, 404)


def test_it_shows_what_we_owe_and_calls_it_owed(client):
    """A wallet total shown beside sales figures reads like income. It is a liability: money taken
    for something not yet delivered."""
    wallet.credit(ONE, 50_000, wallet.TOPUP, key="p1")
    wallet.credit(TWO, 19_900, wallet.TOPUP, key="p2")
    wallet.debit(ONE, 9_900, key="p3")

    page = client.get("/admin/wallet", headers=header())
    assert page.status_code == 200, page.text[:300]
    body = page.text
    assert "600.00" in body, "the total owed is wrong or missing"
    assert "owed" in body.lower()
    assert "liability" in body.lower()
    assert ONE in body and TWO in body


def test_a_statement_shows_the_entries_but_never_the_ledger_key(client):
    wallet.credit(ONE, 19_900, wallet.TOPUP, key="a-very-secret-ledger-key", note="wallet recharge")
    page = client.get(f"/admin/wallet?email={ONE}", headers=header())
    assert page.status_code == 200
    assert "wallet recharge" in page.text
    assert "a-very-secret-ledger-key" not in page.text


def test_an_adjustment_requires_a_reason_and_records_who_made_it(client):
    refused = client.post("/admin/wallet/adjust", headers=header(),
                          data={"email": ONE, "amount_inr": "25", "reason": "  "})
    assert refused.status_code == 400
    assert "reason" in refused.text.lower()
    assert wallet.balance_paise(ONE) == 0, "a balance moved without a reason"

    ok = client.post("/admin/wallet/adjust", headers=header(), follow_redirects=False,
                     data={"email": ONE, "amount_inr": "25", "reason": "apology for the delay"})
    assert ok.status_code == 303, ok.text[:200]
    assert wallet.balance_paise(ONE) == 2_500
    entry = wallet.entries(ONE)[0]
    assert "apology for the delay" in entry.note and "admin" in entry.note


def test_an_adjustment_cannot_take_a_balance_below_zero(client):
    wallet.credit(ONE, 2_000, wallet.TOPUP, key="small")
    reply = client.post("/admin/wallet/adjust", headers=header(),
                        data={"email": ONE, "amount_inr": "-50", "reason": "clawback"})
    assert reply.status_code == 400
    assert wallet.balance_paise(ONE) == 2_000


def test_switching_the_credit_on_with_no_products_is_refused(client):
    """It would pay nothing, and it would start paying the moment somebody added a product."""
    reply = client.post("/admin/wallet/settings", headers=header(),
                        data={"bonus_inr": "50", "bonus_products": "", "bonus_enabled": "1"})
    assert reply.status_code == 400
    assert "no eligible products" in reply.text or "name the products" in reply.text
    assert wallet_settings.bonus_enabled() is False


def test_an_absurd_credit_is_refused_as_a_typing_mistake(client):
    reply = client.post("/admin/wallet/settings", headers=header(),
                        data={"bonus_inr": "5000", "bonus_products": "jeevanpath-report",
                              "bonus_enabled": "1"})
    assert reply.status_code == 400
    assert "typing mistake" in reply.text
    assert wallet_settings.bonus_paise() == 5_000      # unchanged default of Rs 50


def test_the_credit_settings_save_and_take_effect_without_a_deploy(client):
    reply = client.post("/admin/wallet/settings", headers=header(), follow_redirects=False,
                        data={"bonus_inr": "50", "bonus_products": "jeevanpath-report",
                              "bonus_enabled": "1"})
    assert reply.status_code == 303, reply.text[:200]
    assert wallet_settings.bonus_enabled() is True
    assert wallet_settings.bonus_paise() == 5_000
    assert wallet_settings.bonus_products() == frozenset({"jeevanpath-report"})
    # And the rule itself, read back through the thing that decides it.
    assert wallet_settings.bonus_applies_to("jeevanpath-report") is True
    assert wallet_settings.bonus_applies_to("kundali-report") is False
