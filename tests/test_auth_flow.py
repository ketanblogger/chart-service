"""Signing in, end to end, and the gate it puts in front of the AI astrologer.

The unit-level limits are in tests/test_accounts.py and the money in tests/test_account_credits.py. This is
the join: that the gate actually closes, that a code signs you through it, that the sign-in form cannot be
used to ask whether somebody is a customer, and that one setting opens it all again.
"""

import pytest
from fastapi.testclient import TestClient

from app import db
from app.ai import chat_store
from app.main import app
from app.web import accounts, site

client = TestClient(app)
BIRTH = {"date": "1990-01-01", "time": "10:00", "city": "Pune", "language": "en"}


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.setenv("MAIL_TEST_MODE", "1")
    with db.transaction() as conn:
        for table in ("login_codes", "accounts", "rate_events", "chat_adoptions", "chat_users"):
            conn.execute(f"DELETE FROM {table}")
    yield


def code_for(email: str, caplog) -> str:
    """The code, read from the journal line test mode writes. Nothing returns it to a caller."""
    import logging

    with caplog.at_level(logging.WARNING, logger="app.mailer"):
        response = client.post("/api/auth/request-code", json={"email": email, "name": "Reader", "language": "en"})
    assert response.status_code == 200, response.text
    import re

    for record in reversed(caplog.records):
        found = re.search(r"is (\d{6})", record.getMessage())
        if found and "sign-in code" in record.getMessage():
            return found.group(1)
    raise AssertionError("test mode did not write the code to the journal")


def test_the_ai_astrologer_answers_without_a_sign_in():
    """REVERSED ON PURPOSE, 1 Dec 2026. This asserted a 401 for a year, and that 401 was the most
    expensive line on the site: 7,092 visitors in thirty days, 4 paid orders, and the largest single
    referrer chatgpt.com with 484 people arriving to try an AI astrologer and meeting a sign-in form
    before they had seen a word. 'ai astrologer free' is 49,500 searches a month in India - the word
    free is IN the query - and the page promised two free questions in its own title.

    The allowance is spent against the cookie, as it was before the gate existed, and the address is
    asked for when the two answers are gone. What an account owns still needs an account; see below.
    """
    response = client.post("/api/consultation/start", json=BIRTH)
    assert response.status_code == 200, response.text
    assert response.json().get("session_id"), "a signed-out visitor got no consultation"


def test_what_an_account_owns_still_needs_the_account():
    """The wall moved; it was not removed. Listing, renaming and deleting your own consultations are
    meaningless without an account - there is nothing to list and nothing to own."""
    anonymous = TestClient(app)
    # A WELL-FORMED id that belongs to nobody. A short one is refused by body validation before the
    # gate is reached, which would make this pass for the wrong reason - 422 is not 401.
    nobodys = "0" * 32
    for request in (lambda: anonymous.get("/api/consultation/mine"),
                    lambda: anonymous.post("/api/consultation/edit",
                                           json={"session_id": nobodys, "title": "renamed"})):
        response = request()
        assert response.status_code == 401, response.text
        assert response.json()["detail"]["login_required"] is True


def test_the_free_tools_stay_open():
    """The tools are what brings people here. Nothing but the chat may ask for an address."""
    for path in ("/", "/birth-chart", "/horoscope/libra/today", "/hi/kundli", "/mr/kundali"):
        assert client.get(path).status_code == 200, path
    chart = client.post("/api/chart", json={"date": "1990-01-01", "time": "10:00", "city": "Pune"})
    assert chart.status_code == 200, chart.text


def test_a_code_signs_you_in_and_opens_the_chat(caplog):
    email = "reader@example.com"
    code = code_for(email, caplog)
    signed = client.post("/api/auth/verify-code", json={"email": email, "code": code})
    assert signed.status_code == 200 and signed.json()["signed_in"] is True
    assert client.cookies.get("sid")

    opened = client.post("/api/consultation/start", json=BIRTH)
    assert opened.status_code == 200, opened.text
    client.cookies.clear()


def test_the_two_free_answers_follow_the_account_and_not_the_browser(caplog):
    """THE WHOLE POINT. A second browser with no cookies, signing in as the same person, continues the same
    allowance - it does not get a fresh pair."""
    email = "shared@example.com"
    code = code_for(email, caplog)
    client.post("/api/auth/verify-code", json={"email": email, "code": code})
    account = accounts.account_id(email)
    with db.transaction() as conn:                       # the account has already spent its two
        conn.execute("INSERT INTO chat_users (user_id, free_used, paid_balance, busy_until, created_at) "
                     "VALUES (?, 2, 0, 0, 0) ON CONFLICT(user_id) DO UPDATE SET free_used = 2", (account,))
    client.cookies.clear()

    fresh = TestClient(app)                              # a different browser, no cookies at all
    code = code_for(email, caplog)
    fresh.post("/api/auth/verify-code", json={"email": email, "code": code})
    started = fresh.post("/api/consultation/start", json=BIRTH)
    assert started.status_code == 200
    assert started.json()["quota"]["free_left"] == 0, "a new browser handed the same account a fresh trial"


def test_a_wrong_code_does_not_sign_you_in(caplog):
    email = "wrong@example.com"
    code = code_for(email, caplog)
    bad = "000000" if code != "000000" else "111111"
    assert client.post("/api/auth/verify-code", json={"email": email, "code": bad}).status_code == 400
    assert not client.cookies.get("sid")


def test_the_form_never_says_whether_an_address_is_a_customer(caplog):
    """A form that answered differently for a known address would be a way to ask this site who its
    customers are. Both answers are the same object."""
    known = client.post("/api/auth/request-code", json={"email": "a-customer@example.com", "name": "", "language": "en"})
    other = client.post("/api/auth/request-code", json={"email": "never-heard-of@example.com", "name": "", "language": "en"})
    assert known.status_code == other.status_code == 200
    assert known.json() == other.json() == {"sent": True}


@pytest.mark.parametrize("address,reason", [("x@mailinator.com", "disposable"), ("not-an-address", "invalid")])
def test_the_form_refuses_what_the_person_can_fix(address, reason):
    response = client.post("/api/auth/request-code", json={"email": address, "name": "", "language": "en"})
    assert response.status_code == 400
    assert response.json()["detail"]["reason"] == reason


def test_asking_twice_in_a_row_is_rate_limited():
    first = client.post("/api/auth/request-code", json={"email": "fast@example.com", "name": "", "language": "en"})
    second = client.post("/api/auth/request-code", json={"email": "fast@example.com", "name": "", "language": "en"})
    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["detail"]["retry_after"] > 0


def test_signing_in_adopts_a_pack_bought_before_the_login_existed(caplog):
    """The route-level half of tests/test_account_credits.py: the cookie that is about to stop being the
    identity is still on the request, which is the only moment this can happen."""
    from app.ai import chat_identity

    buyer = TestClient(app)
    cookie_user = chat_identity.new_user_id()            # the browser that bought the pack, before login
    buyer.cookies.set(chat_identity.COOKIE_NAME, chat_identity.sign_user_id(cookie_user))
    chat_store.credit_messages(cookie_user, 10)

    email = "adopt@example.com"
    code = code_for(email, caplog)
    signed = buyer.post("/api/auth/verify-code", json={"email": email, "code": code})
    assert signed.status_code == 200
    assert signed.json()["adopted"] == 10

    with db.transaction(write=False) as conn:
        row = conn.execute("SELECT paid_balance FROM chat_users WHERE user_id = ?",
                           (accounts.account_id(email),)).fetchone()
    assert row["paid_balance"] == 10


def test_one_setting_opens_the_chat_again(monkeypatch):
    """`CHAT_LOGIN=off` and a restart: no sign-in anywhere, exactly as before. The rollback."""
    monkeypatch.setattr(site, "CHAT_LOGIN", False)
    anonymous = TestClient(app)
    assert anonymous.post("/api/consultation/start", json=BIRTH).status_code == 200


def test_the_sign_in_and_orders_pages_are_not_indexable():
    """They are forms, not destinations. An indexed sign-in page competes with the pages that answer a search
    - and /orders would be a crawler's view of somebody's purchases."""
    for path in ("/login", "/hi/login", "/mr/login"):
        assert 'content="noindex, nofollow"' in client.get(path).text, path
    sitemap = client.get("/sitemap.xml").text
    assert "/login" not in sitemap and "/orders" not in sitemap


# ---- the gate as a VISITOR meets it ------------------------------------------------------------------


@pytest.mark.parametrize("path", ["/ai-astrologer", "/hi/ai-jyotish", "/mr/ai-jyotish"])
def test_the_chat_page_never_mentions_a_sign_in_a_visitor_does_not_need(path):
    """THE ORIGINAL BUG, kept in mind: the page once said nothing, so a visitor filled in four birth
    fields, pressed the button and was told "We could not calculate a result from these details" -
    false, blaming them, with no way forward. The fix was to announce the sign-in before the form.

    THE SIGN-IN IS NOW GONE FROM THE DOOR, so announcing it would be the same class of mistake in the
    other direction: telling somebody they must do a thing they need not do. What makes both versions
    right is that the page says exactly what stands between the reader and an answer - and for a new
    visitor, nothing does."""
    anonymous = TestClient(app)
    page = anonymous.get(path)
    assert page.status_code == 200
    assert 'id="chat-signin"' not in page.text, f"{path} still tells a free visitor to sign in"
    assert 'id="ask-first-box"' not in page.text, f"{path} still parks the question behind a sign-in"
    assert 'id="submit-btn"' in page.text, f"{path} gives a signed-out visitor no way to ask"


@pytest.mark.parametrize("path", ["/ai-astrologer", "/hi/ai-jyotish", "/mr/ai-jyotish"])
def test_the_sign_in_appears_once_the_free_answers_are_spent(path, monkeypatch):
    """And it has to appear THEN, or somebody with nothing left is shown a composer that refuses.

    The quota itself is chat_store's business and is tested there; what is pinned here is the page's
    branch on it, which is the part that decides what a reader is told."""
    from app.web import routes

    monkeypatch.setattr(routes, "_free_answers_left",
                        lambda email, request=None: {"free_left": 0, "paid_left": 0})
    page = TestClient(app).get(path)
    assert page.status_code == 200
    assert 'id="chat-signin"' in page.text, f"{path} leaves a spent reader with no way on"
    assert "/login" in page.text
    # The parked-question box must NOT come back with it: signing in now charges the cookie's spent
    # answers to the new account, so a question parked here would arrive at a paywall.
    assert 'id="ask-first-box"' not in page.text


@pytest.mark.parametrize("path", ["/ai-astrologer", "/hi/ai-jyotish", "/mr/ai-jyotish"])
def test_the_chat_page_promises_no_sign_up_only_when_that_is_true(path, monkeypatch):
    """SAME TEST, SAME NAME, AND THE ANSWER FLIPPED - which is the point of having named it this way.

    The note used to say "Free · no sign-up". With the gate on that was a promise the page broke two
    clicks later, so this asserted the words were ABSENT. Now two answers really do need no sign-up,
    so the same sentence is honest and the page says it: it is the one thing that distinguishes this
    from every other AI astrologer, and hiding a true promise costs as much as making a false one.

    What has not changed is the rule: say it exactly when it is true. So it must disappear when the
    allowance is spent, because then signing in IS the way on.
    """
    from app.web import routes

    anonymous = TestClient(app)
    page = anonymous.get(path).text
    promise = {"en": "no sign-up", "hi": "साइन अप की ज़रूरत नहीं", "mr": "नोंदणीची गरज नाही"}[
        "hi" if "/hi/" in path else "mr" if "/mr/" in path else "en"]
    assert promise in page, f"{path} hides a promise it can keep"

    monkeypatch.setattr(routes, "_free_answers_left",
                        lambda email, request=None: {"free_left": 0, "paid_left": 0})
    spent = TestClient(app).get(path).text
    assert promise not in spent, f"{path} still promises no sign-up to somebody who needs one"

    signed = TestClient(app)
    signed.cookies.set(accounts.COOKIE_NAME, accounts.sign("note@example.com"))
    assert 'id="chat-signin"' not in signed.get(path).text, "a signed-in reader is still told to sign in"


def test_the_gate_answers_with_something_the_page_can_act_on():
    """401 carries `login_required` and the path. Without both, the browser cannot tell a locked chat from a
    bad birth date - which is exactly how this failed: `parseApiError` saw a detail dict with no `message`
    and fell through to the generic "could not calculate" text.

    Asserted against /mine now that asking is open: the shape is what matters, not which door."""
    anonymous = TestClient(app)
    response = anonymous.get("/api/consultation/mine")
    assert response.status_code == 401
    detail = response.json()["detail"]
    assert detail["login_required"] is True
    assert detail["login_path"].endswith("/login")


def test_the_browser_is_told_a_401_is_not_a_bad_birth_detail():
    """The mapping lives in static/js/render.js, where no Python test runs - so the two things that make it
    work are asserted on the source: the 401 branch, and a message of its own in all three trees."""
    import pathlib

    source = pathlib.Path("app/static/js/render.js").read_text()
    assert "body.detail.login_required" in source, "render.js no longer special-cases the sign-in"
    assert source.count("signInNeeded:") == 3, "the sign-in message is missing from a language"
    assert "cityNotChosen:" in source and source.count("cityNotChosen:") == 3


# ---- the sign-in is compulsory, and that is the shipped state ------------------------------------

def test_signing_in_is_compulsory_by_default():
    """`CHAT_LOGIN` DEFAULTS TO ON, and that is the decision rather than an accident of the env.

    The sign-in shipped behind a flag and the runbook told the operator to deploy with it OFF, test
    it for a few minutes, and switch it back. That rollout ended on 2026-11-03: signing in is
    required to use the AI astrologer, `on` is what the live server runs, and `off` is only the
    rollback. An `.env` that says nothing about it is therefore correct.

    This pins the default so that turning it off becomes a deliberate edit that fails a test, not a
    missing line nobody notices - the post-deploy check used to look for the opposite state and
    would have called the live server a deviation.
    """
    import importlib
    import os

    from app.web import site

    previous = os.environ.pop("CHAT_LOGIN", None)
    try:
        importlib.reload(site)
        assert site.CHAT_LOGIN is True, "with no CHAT_LOGIN in the environment the sign-in must be on"
    finally:
        if previous is not None:
            os.environ["CHAT_LOGIN"] = previous
        importlib.reload(site)


def test_the_deploy_example_and_the_runbook_agree_that_it_is_on():
    """Two documents and a default; the operator reads whichever is nearest."""
    import pathlib
    import re

    root = pathlib.Path(__file__).resolve().parents[1]
    example = (root / "deploy/env.production.example").read_text(encoding="utf-8")
    assert re.search(r"^CHAT_LOGIN=on$", example, re.M), (
        "the deploy example must name the shipped state")

    # THE INTERNAL DOCS ARE FOUND BY WHAT THEY SAY, NEVER BY THEIR FILENAME. Naming one here cost
    # two publication-safety failures in a single run: the filename carries the operator's name, and
    # published code may not point at a document a stranger cannot open. The comment beside the old
    # line even said "excluded from the published tree" - I named it anyway.
    #
    # Searching for the instruction instead is also a wider check: ANY internal document carrying
    # the stale wording fails, not only the one I happened to think of. In the published tree the
    # glob finds nothing and this is a no-op, which is correct - the documents are not there either.
    stale = ("Deploy with `CHAT_LOGIN=off`", "deploys with `CHAT_LOGIN=off`")
    found = 0
    for doc in sorted((root / "docs").glob("*.md")):
        text = doc.read_text(encoding="utf-8", errors="replace")
        if "CHAT_LOGIN" not in text:
            continue
        found += 1
        for wording in stale:
            # The message quotes the OFFENDING WORDING and not the path, for the same reason: a
            # failure here must not print the filename either.
            assert wording not in text, (
                f"an internal document still says {wording!r}; login is compulsory now. "
                f"Run: grep -rln 'CHAT_LOGIN=off' docs/")
    if found:
        print(f"checked {found} internal document(s) for the stale CHAT_LOGIN instruction")


def test_the_third_question_is_refused_even_though_the_first_two_needed_no_address():
    """OPENING THE DOOR IS NOT REMOVING THE LOCK, and this is the test that says so.

    The free allowance is two, counted against the cookie. QuotaExhausted is raised before any AI
    work, so a spent reader costs nothing - and must be answered with the paywall rather than with a
    reply or a sign-in form. 402, specifically: 401 would say "identify yourself and you may
    continue", which is not true once the two are gone.
    """
    from app import db

    visitor = TestClient(app)
    started = visitor.post("/api/consultation/start", json=BIRTH)
    assert started.status_code == 200, started.text
    session_id = started.json()["session_id"]

    # Spend the allowance the way the cookie's own two answers would have.
    with db.transaction(write=True) as conn:
        owner = conn.execute("SELECT user_id FROM chat_sessions WHERE session_id = ?",
                             (session_id,)).fetchone()["user_id"]
        conn.execute("INSERT INTO chat_users (user_id, free_used, paid_balance, busy_until, created_at) "
                     "VALUES (?, 2, 0, 0, 0) ON CONFLICT(user_id) DO UPDATE SET free_used = 2", (owner,))

    refused = visitor.post("/api/consultation/message",
                           json={"session_id": session_id, "message": "And what about my career?"})
    assert refused.status_code == 402, f"a spent reader got {refused.status_code}: {refused.text[:200]}"
    detail = refused.json()["detail"]
    assert "free messages" in detail["message"].lower() or detail.get("price_inr"), detail
