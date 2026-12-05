"""The sign-in gate as a browser meets it: fresh context, no cookies, gate ON, all three languages.

This is the guard for a bug that reached the live site. Every other chat test runs with the gate off or
with a session cookie already set, so none of them is ever a VISITOR - and a visitor was the only one who
saw the failure. The whole point of this file is that it has no cookie.
"""

import socket
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

PAGES = {"en": "/ai-astrologer", "hi": "/hi/ai-jyotish", "mr": "/mr/ai-jyotish"}
GENERIC = ("could not calculate", "परिणाम नहीं निकल सका", "निकाल काढता आला नाही")


def pick_date(page, prefix: str, iso: str) -> None:
    """Choose a date the way a reader does: a day, a month BY NAME, and a year.

    The field behind them is hidden, so filling it directly tests nothing anybody can do - and times
    out after thirty seconds while it waits for an element to become visible, which is how this was
    discovered in five separate files at once.
    """
    year, month, day = iso.split("-")
    page.select_option(f"#{prefix}-year", year)
    page.select_option(f"#{prefix}-month", str(int(month)))
    page.select_option(f"#{prefix}-day", str(int(day)))


@pytest.fixture(scope="module", autouse=True)
def _test_mode():
    """Sign-in codes to the journal, so this file needs no mail provider. Set here rather than relied on
    from the environment: a test that only passes when somebody exported a variable is a test that will
    quietly stop running."""
    import os

    before = os.environ.get("MAIL_TEST_MODE")
    os.environ["MAIL_TEST_MODE"] = "1"
    yield
    if before is None:
        os.environ.pop("MAIL_TEST_MODE", None)
    else:
        os.environ["MAIL_TEST_MODE"] = before


@pytest.fixture(scope="module")
def live():
    import uvicorn

    from app.main import app

    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    base = f"http://127.0.0.1:{port}"
    from design_shots import _warm_city_index

    _warm_city_index(base)
    yield base
    server.should_exit = True


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright

    from app.pdf.browser import launch_options
    from design_shots import _fontconfig_env

    options = launch_options()
    options["args"] = [*options.get("args", []), "--no-sandbox"]
    options["env"] = _fontconfig_env(options.get("env"))
    with sync_playwright() as play:
        instance = play.chromium.launch(**options)
        yield instance
        instance.close()


def _fill(page, city="Miraj"):
    """An INVENTED person. No real birth details anywhere in this repository."""
    page.fill("#self-name", "Asha Vernekar")
    pick_date(page, "self", "1988-03-11")
    page.fill("#self-time", "19:30")
    page.fill("#self-city", city)
    option = page.locator("#self-city-list [role=option]").first
    option.wait_for(state="visible", timeout=20_000)
    option.click()


@pytest.mark.parametrize("lang", list(PAGES))
def test_a_visitor_with_no_cookie_is_not_asked_to_sign_in(lang, live, browser):
    """REVERSED 1 Dec 2026, in a real browser this time.

    This used to assert that a cookie-less visitor WAS shown a sign-in, because they were: /start
    returned 401 to anybody without a verified address. That gate was the most expensive line on the
    site - 7,092 visitors in thirty days, 4 paid orders, and the largest referrer chatgpt.com with
    484 people arriving to try an AI astrologer and meeting a form.

    Two answers now cost nothing, so the page must not mention signing in, must not park the
    question behind it, and must give this visitor the composer. No submit here: the journey all the
    way into a reply is the next test, and it costs an AI call.
    """
    context = browser.new_context(viewport={"width": 1366, "height": 900})   # NO cookies, on purpose
    try:
        page = context.new_page()
        page.goto(live + PAGES[lang], wait_until="load")
        page.wait_for_timeout(400)

        gate = page.locator("#chat-signin")
        assert not (gate.count() and gate.is_visible()), "a free visitor is still told to sign in"
        assert not page.locator("#ask-first-box").count(), "the question is still parked behind a sign-in"
        assert page.locator("#submit-btn").is_visible(), "no way to ask anything"
        # And the promise is made, because it is true again for the first two answers.
        note = page.locator(".form-note").first.inner_text().strip()
        assert note, "the form says nothing about what this costs"
    finally:
        context.close()


def test_the_whole_way_through_from_a_cold_browser(live, browser):
    """FRESH CONTEXT -> FORM -> THE CONSULTATION OPENS, with no sign-in anywhere in it.

    The strongest browser-level statement that the wall is down: not that an endpoint returns 200,
    but that a browser which has never been here can fill in its birth details and reach the chat.
    That is exactly what the 401 on /start blocked.

    WHAT IT DOES NOT ASSERT, deliberately: that a reply arrives. /start opens the session without
    calling the model - the answer costs an AI call, and putting one in every suite run would charge
    real money to prove something the API tests already cover. So this waits for the consultation to
    open and stops there, and the docstring says so rather than implying a reply was read.
    """
    context = browser.new_context(viewport={"width": 1366, "height": 900})
    try:
        page = context.new_page()
        page.goto(live + PAGES["en"], wait_until="load")
        page.wait_for_timeout(300)
        gate = page.locator("#chat-signin")
        assert not (gate.count() and gate.is_visible()), "a cold browser is still asked to sign in"

        _fill(page)
        page.click("#submit-btn")
        page.wait_for_selector("#chat-log", timeout=40_000)
        assert page.locator("#result").is_visible(), "a cold browser got no consultation"
    finally:
        context.close()


def test_signing_in_still_works_and_stops_the_prompt(live, browser):
    """The login path did not go away with the wall - it is how somebody keeps their consultations,
    and how they buy more questions once the free two are spent. Kept as its own test so that
    reversing the gate above did not quietly delete the coverage of the sign-in itself."""
    import logging
    import re

    context = browser.new_context(viewport={"width": 1366, "height": 900})
    try:
        page = context.new_page()
        page.goto(live + "/login", wait_until="load")
        page.fill("#login-name", "Asha Vernekar")
        page.fill("#login-email", "cold.browser@example.com")

        records = []
        handler = logging.Handler()
        handler.emit = records.append
        logging.getLogger("app.mailer").addHandler(handler)
        try:
            page.click("#login-send")
            page.wait_for_timeout(900)
            codes = [m for r in records if (m := re.search(r"is (\d{6})", r.getMessage()))]
            assert codes, "test mode did not write a code to the journal"
            page.fill("#login-code", codes[-1].group(1))
            page.click("#login-verify")
            page.wait_for_timeout(900)
        finally:
            logging.getLogger("app.mailer").removeHandler(handler)

        page.goto(live + PAGES["en"], wait_until="load")
        page.wait_for_timeout(300)
        gate = page.locator("#chat-signin")
        assert not (gate.count() and gate.is_visible()), "still asked to sign in after signing in"
        assert page.locator("#submit-btn").is_visible(), "a signed-in reader has no composer"
    finally:
        context.close()
