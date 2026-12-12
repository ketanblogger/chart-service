"""Rs 9 a question, after the free ones and after any credits the customer already owns.

Invented addresses throughout.
"""

import pytest

from app.ai import chat_store
from app.payments import wallet

WHO = "chatpay-test@example.com"
USER = "u" * 32
BUCKET, IP = "bucket-chatpay", "ip-chatpay"


@pytest.fixture(autouse=True)
def _user():
    chat_store.ensure_user(USER)


def _session():
    return chat_store.create_session(USER, BUCKET, IP, "Asha", "en",
                                     {"lat": 18.52, "lon": 73.86, "city": "Pune",
                                      "timezone": "Asia/Kolkata"},
                                     "2026-12-06", {}, {}, {})


def _ask(session_id, email=WHO):
    """One delivered AI answer, charged the way the live path charges it."""
    return chat_store.record_exchange(session_id, USER, BUCKET, IP, "will I travel?",
                                      "An answer.", "ai", {"language": "en"}, email=email)


def test_a_balance_buys_questions_and_the_quota_says_how_many():
    """Rs 45 is five questions at Rs 9. The gate reads this, so it has to be right."""
    wallet.credit(WHO, 4_500, wallet.TOPUP, key="k-five")
    q = chat_store.quota(USER, BUCKET, IP, WHO)
    assert q["wallet_left"] == 5
    assert q["question_paise"] == 900
    assert q["messages_left"] == q["free_left"] + q["paid_left"] + 5


def test_a_balance_that_cannot_cover_one_question_buys_none():
    """Rs 8 is not a question. Rounding this up would promise an answer we then could not charge for."""
    wallet.credit(WHO, 800, wallet.TOPUP, key="k-eight")
    assert chat_store.quota(USER, BUCKET, IP, WHO)["wallet_left"] == 0


def test_credits_the_customer_already_paid_for_are_spent_before_their_money():
    """THE ORDER IS THE CUSTOMER'S INTEREST. A pack is questions they have already bought; the wallet
    is money they could spend on anything. Taking the money first would strand what they own behind a
    choice they never made."""
    chat_store.credit_messages(USER, 2, reference="pack-test")
    wallet.credit(WHO, 4_500, wallet.TOPUP, key="k-order")
    session = _session()
    free = chat_store.quota(USER, BUCKET, IP, WHO)["free_left"]
    for _ in range(free):
        _ask(session)                      # use the free allowance up first

    assert chat_store.quota(USER, BUCKET, IP, WHO)["paid_left"] == 2
    _ask(session)
    assert chat_store.quota(USER, BUCKET, IP, WHO)["paid_left"] == 1
    assert wallet.balance_paise(WHO) == 4_500, "money was taken while owned credits remained"
    _ask(session)
    assert chat_store.quota(USER, BUCKET, IP, WHO)["paid_left"] == 0
    assert wallet.balance_paise(WHO) == 4_500, "money was taken while owned credits remained"

    _ask(session)                          # now, and only now, money
    assert wallet.balance_paise(WHO) == 4_500 - 900


def test_each_further_question_costs_another_nine_rupees():
    wallet.credit(WHO, 2_700, wallet.TOPUP, key="k-three")
    session = _session()
    for _ in range(chat_store.quota(USER, BUCKET, IP, WHO)["free_left"]):
        _ask(session)
    for expected in (1_800, 900, 0):
        _ask(session)
        assert wallet.balance_paise(WHO) == expected
    assert chat_store.quota(USER, BUCKET, IP, WHO)["messages_left"] == 0


def test_the_free_allowance_is_still_free_for_somebody_with_a_balance():
    """A customer who tops up must not start paying for the free questions they had not used."""
    wallet.credit(WHO, 4_500, wallet.TOPUP, key="k-free")
    session = _session()
    free = chat_store.quota(USER, BUCKET, IP, WHO)["free_left"]
    assert free > 0
    for _ in range(free):
        _ask(session)
    assert wallet.balance_paise(WHO) == 4_500, "a free question was charged"


def test_a_signed_out_visitor_is_never_charged_and_never_promised_a_paid_question():
    """No account, no ledger to charge: the quota must not count questions nobody can pay for."""
    assert chat_store.quota(USER, BUCKET, IP, None)["wallet_left"] == 0
    session = _session()
    for _ in range(chat_store.quota(USER, BUCKET, IP, None)["free_left"]):
        _ask(session, email=None)
    assert chat_store.quota(USER, BUCKET, IP, None)["messages_left"] == 0


def test_a_balance_that_drains_mid_answer_still_leaves_the_answer_given():
    """The answer exists before this charge runs, so a failure here cannot un-give it. The customer
    keeps what they were told and the shortfall is logged, rather than an exception rolling back a
    conversation that already happened."""
    import logging

    wallet.credit(WHO, 900, wallet.TOPUP, key="k-drain")
    session = _session()
    for _ in range(chat_store.quota(USER, BUCKET, IP, WHO)["free_left"]):
        _ask(session)
    wallet.debit(WHO, 900, key="spent-elsewhere")      # gone before the charge lands

    logging.getLogger("app.ai.chat_store").setLevel(logging.ERROR)
    quota = _ask(session)                               # must not raise
    assert quota is not None
    assert wallet.balance_paise(WHO) == 0
    stored = chat_store.get_messages(session)
    assert any(m["role"] == "assistant" for m in stored), "the delivered answer was lost"


def test_a_screened_or_muhurta_reply_costs_nothing():
    """Neither calls the model, so neither spends money. `kind` is what decides it."""
    wallet.credit(WHO, 4_500, wallet.TOPUP, key="k-safe")
    session = _session()
    for _ in range(20):
        chat_store.record_exchange(session, USER, BUCKET, IP, "help", "Helpline.", "safe",
                                   {"language": "en"}, email=WHO)
    assert wallet.balance_paise(WHO) == 4_500
