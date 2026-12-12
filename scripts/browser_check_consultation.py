"""Real-browser check of the Phase 5 "done when": on /consultation the 3rd message shows the paywall card.

    LD_LIBRARY_PATH=~/.local/share/astro-chromium/root/usr/lib/x86_64-linux-gnu \\
        .venv/bin/python scripts/browser_check_consultation.py [OUT_DIR]

Self-contained: starts the real app on a free local port *inside this process*, with the AI client replaced
by a canned fake (there is deliberately no env flag in the app that could switch the AI off in production),
a temporary database, and then drives headless Chromium through the page on a phone and a desktop viewport.
Needs Playwright (not in requirements.txt), see scripts/browser_check.py. Exit code 0 = all checks passed.
"""

import os
import socket
import sys
import tempfile
import threading
import time
from pathlib import Path



ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from reference_charts import PRIMARY  # noqa: E402

# A public, independently published chart - never anyone's personal birth record.
REFERENCE_BIRTH = PRIMARY.request()

# Prices and product ids come from the catalogue, never from a literal here: a hard-coded 199 is
# exactly what made this check describe a product we no longer sell.
from app.payments import catalogue, razorpay  # noqa: E402

PACK = catalogue.item(catalogue.BASIC_PACK)
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "var" / "browser_check"

_tmp = tempfile.mkdtemp(prefix="consultation-check-")
os.environ.update(APP_DB=f"{_tmp}/app.db", SESSION_SECRET="browser-check", CHAT_RATE_PER_MINUTE="100",
                  CHAT_FREE_PER_IP_PER_DAY="100")

import uvicorn  # noqa: E402

from app import db  # noqa: E402
from app.ai import chat, chat_routes, chat_store  # noqa: E402
from app.ai.client import ChatResult  # noqa: E402
from app.main import app  # noqa: E402

# THE FAKE'S REPLIES HAVE TO AGREE WITH THE REFERENCE CHART, because the real validator runs on them.
#
# They did not. They said Shani in Kumbha in the 7th and a Rahu mahadasha; this chart has Shani in
# DHANU in the SIXTH and is running GURU. The Marathi one put the Moon in Dhanu when it is in
# Vrishchika - the house, 5, was the only part it had right. So _problems() rejected both drafts,
# chat.py regenerated each once, and FakeChat answered the regeneration with the NEXT canned reply -
# which is the English one. That is why "2 AI calls" was measured as 4 and why a Marathi question
# came back in English: the check was watching the fact-checker work and calling it a failure.
#
# Positions below are this chart's, read off /api/chart: Guru in Karka h1 (and the lagna), Chandra in
# Vrishchika h5, Shani in Dhanu h6, Mangal and Shukra in Tula h4, current mahadasha Guru.
REPLIES = [
    "With Shani in Dhanu in your 6th house, steady and patient effort pays off where others give up, and service "
    "and health matters are where that shows. Your Guru mahadasha favours learning new skills."
    "\n\nAstrology is a traditional faith-based practice, offered as guidance.",
    "तुमच्या कुंडलीत चंद्र वृश्चिक राशीत पंचम स्थानात आहे, त्यामुळे शिक्षण आणि सर्जनशील कामात तुम्हाला समाधान मिळते. शनिवारी गरजूंना अन्नदान करा.",
]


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


class FakeChat:
    calls = 0

    def generate_chat(self, *, system, messages):
        FakeChat.calls += 1
        time.sleep(0.6)  # long enough to see the typing indicator
        return ChatResult(text=REPLIES[(FakeChat.calls - 1) % len(REPLIES)], model="fake", usage={})


chat.get_chat_client = lambda: FakeChat()
chat_routes.STARTS_PER_HOUR = 1000


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    from playwright.sync_api import sync_playwright

    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    base = f"http://127.0.0.1:{port}"
    OUT.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []

    def check(condition, label):
        print(("  ok   " if condition else "  FAIL ") + label)
        if not condition:
            failures.append(label)

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, viewport in [("mobile", {"width": 390, "height": 844}), ("desktop", {"width": 1280, "height": 900})]:
            print(f"[{name}]")
            FakeChat.calls = 0
            with db.transaction() as conn:  # same birth details + same IP would (rightly) get no second free trial
                conn.execute("DELETE FROM chat_free_buckets")
                conn.execute("DELETE FROM rate_events")
            context = browser.new_context(viewport=viewport, has_touch=(name == "mobile"))
            page = context.new_page()
            logs, purchases = [], []
            page.on("console", lambda m: logs.append(f"{m.type}: {m.text}") if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e: logs.append(f"PAGEERROR: {e}"))
            page.goto(f"{base}/consultation")
            check(page.locator("#result").is_hidden() and page.locator("#chat-paywall").is_hidden(), "chat hidden before start")

            page.fill("#self-name", "Keshav")
            pick_date(page, "self", REFERENCE_BIRTH["date"])
            page.fill("#self-time", REFERENCE_BIRTH["time"])
            page.fill("#self-city", "mir")
            page.locator("#self-city-list [role=option]").first.click()
            page.click("#submit-btn")
            page.wait_for_selector("#chat-form:visible")
            # KARKA AND VRISHCHIKA, which is what this birth at Miraj actually casts. It said Simha and
            # Dhanu - some other chart's lagna and moon - so the header could never have matched.
            summary = page.inner_text("#result-body")
            check("Karka" in summary and "Vrishchika" in summary,
                  f"chart summary header shown ({summary[:48]})")
            check(page.inner_text("#chat-quota") == "2 free questions left", "quota shows 2 free questions")
            check(page.locator("#chat-start").is_hidden(), "birth form collapses once the chat opens")

            page.fill("#chat-input", "How is my career?")
            page.click("#chat-send")
            page.wait_for_selector("#chat-typing:visible")
            page.wait_for_selector(".chat__msg--assistant:not(.chat__msg--hint)")
            check(page.inner_text("#chat-quota") == "1 free question left", "1st reply delivered, 1 free question left")

            page.fill("#chat-input", "माझे शिक्षण कसे राहील?")
            page.press("#chat-input", "Enter")
            page.wait_for_selector("#chat-paywall:visible")
            check(page.locator(".chat__msg--assistant:not(.chat__msg--hint)").count() == 2, "2nd reply delivered (Marathi)")
            _last = page.locator(".chat__msg--assistant").last.inner_text()
            _flat = " ".join(_last.split())[:160]
            # EITHER SCRIPT, AND THE REASON MATTERS. This demanded Devanagari and got
            # "tumchya kundalit chndra vrishchik rashit pancham sthanat ahe" - the same Marathi
            # sentence, romanised. chat.py transliterates a draft into THE CHAT'S OWN script before
            # judging it, and this conversation was opened in Latin, so Latin is what it serves.
            # Deliberate, so the check follows it; whether a reader who types Devanagari should get
            # Devanagari back is a product question and is in the report, not decided here.
            check("वृश्चिक" in _last or "vrishchik" in _last.lower(),
                  f"the Marathi answer came back, in the conversation's script [{_flat}]")
            check(page.locator("#chat-form").is_hidden(), "input replaced by the paywall card after 2 free replies")
            paywall = page.inner_text("#chat-paywall")
            _pay_flat = " ".join(paywall.split())
            # THE WALLET REPLACED THE PACK HERE. This asserted the card offered the basic pack -
            # "₹119 for 10" - and the card now says "Each question is now ₹9 from your wallet", which
            # is what the reader is actually charged. The price comes from chat_store, never from a
            # literal, for the same reason the pack price came from the catalogue: so the card and
            # the till cannot disagree.
            from app.ai.chat_store import question_price_paise  # noqa: PLC0415
            _each = question_price_paise() // 100
            check(f"₹{_each}" in paywall and "wallet" in paywall.lower(),
                  f"paywall offers wallet questions at ₹{_each} [{_pay_flat}]")

            # a 3rd message forced through the API from the page still gets 402 and no AI call
            status = page.evaluate("""async () => (await fetch('/api/consultation/message', {method: 'POST',
                headers: {'Content-Type': 'application/json'}, credentials: 'same-origin',
                body: JSON.stringify({session_id: sessionStorage.getItem('consultation-session'), message: 'third'})})).status""")
            check(status == 402 and FakeChat.calls == 2, f"3rd message -> HTTP 402, AI calls stay at 2 (status {status}, calls {FakeChat.calls})")

            # WHAT A SIGNED-OUT READER IS ACTUALLY OFFERED, which is one link.
            #
            # This block used to click #chat-buy and assert the resulting product:purchase event
            # carried the basic pack and its price. #chat-buy is not in the document at all now:
            # querying every control inside the card returns exactly ['A:Sign in'], because the
            # wallet made signing in the first step and the pack a second way to pay rather than
            # the only one. The click waited thirty seconds for a button that had been replaced.
            page.evaluate("document.addEventListener('product:purchase', e => { window.__purchase = e.detail; })")
            controls = page.evaluate(
                "Array.from(document.querySelectorAll('#chat-paywall a, #chat-paywall button'))"
                ".filter(e => e.offsetParent !== null).map(e => e.textContent.trim())")
            check(len(controls) == 1, f"the card offers exactly one way on {controls}")
            signin = page.locator("#chat-paywall a").first
            check(signin.is_visible() and "/login" in (signin.get_attribute("href") or ""),
                  f"it is a sign-in link ({signin.get_attribute('href')})")

            # NOTHING IS CHARGED BY LOOKING AT THE CARD. The purchase event must not fire until a
            # reader asks for it; this is the page where a stray one costs somebody money.
            check(page.evaluate("window.__purchase") is None, "no purchase event fires on its own")

            # The GST line belongs on anything quoting a price - it is the one line that makes the
            # number shown the number charged.
            check("18% GST" in paywall, "the card says the price includes GST")

            # The signed-in half of this - credit in the wallet, the chip, spending it per question -
            # is scripts/browser_check_wallet_chip.py, which covers it properly. Not duplicated here.

            overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            check(not overflow, "no horizontal overflow")
            page.screenshot(path=str(OUT / f"consultation-{name}-paywall.png"), full_page=True)

            page.reload()
            page.wait_for_selector("#chat-paywall:visible")
            check(page.locator(".chat__msg--user").count() == 2, "conversation and paywall restored after reload")

            # Phase 6 path: credit a pack server-side, tell the page, chat re-opens
            # The session id came from the purchase event's detail, which no longer fires here.
            # The page keeps it where it has always kept it, and where line 184 already reads it.
            session_id = page.evaluate("sessionStorage.getItem('consultation-session')")
            assert session_id, "the page lost its session id"
            chat_store.credit_session(session_id, 10, reference=f"check-{name}")
            page.evaluate("document.dispatchEvent(new CustomEvent('consultation:credited'))")
            page.wait_for_selector("#chat-form:visible")
            check(page.inner_text("#chat-quota") == "10 questions left", "after crediting a pack: input back, 10 questions left")
            page.fill("#chat-input", "When will I die?")
            page.click("#chat-send")
            page.wait_for_function("() => document.querySelectorAll('.chat__msg--assistant:not(.chat__msg--hint)').length === 3")
            check("don't make predictions" in page.locator(".chat__msg--assistant").last.inner_text()
                  and page.inner_text("#chat-quota") == "10 questions left" and FakeChat.calls == 2,
                  "death question: fixed safe reply, not counted, no AI call")
            page.screenshot(path=str(OUT / f"consultation-{name}-chat.png"), full_page=True)
            # The forced 3rd message logs its 402 on purpose. The 401 is /api/consultation/mine,
            # which chat.js asks on load so a reader signed in on another tab gets their own
            # consultation back; its own comment says a signed-out visitor gets 401 and sees the
            # form. Chromium logs a red line for it either way, and this check runs signed out from
            # start to finish, so every page load here produces one.
            unexpected = [entry for entry in logs
                          if "402" not in entry and "401" not in entry]
            check(not unexpected, f"no unexpected console errors {unexpected or ''}")
            context.close()
        browser.close()
    server.should_exit = True
    print(f"\n{'FAILED: ' + str(len(failures)) if failures else 'ALL CHECKS PASSED'} - screenshots in {OUT}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
