"""The wallet a customer can actually reach.

THE GAP THIS CLOSES, and it is the same shape as the one the account menu closed. The ledger, the four
top-up tiers, the gateway split, "pay from wallet" in the order API and the admin screen all went live
working - and NOTHING on the site said the wallet existed. /wallet was a 404, no template carried the
word, and the only way to a balance was to POST JSON to /api/payments/wallet/topup by hand. A wallet
nobody can find earns nothing.

EVERY LEDGER HERE HAS ENTRIES IN IT. "My orders" was a 500 for every customer who actually had one,
because the tests had an empty list and an empty list exercises none of the display code. So these
tests put a credit, a debit, a refund and a bonus in the ledger before asking for the page.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments import wallet
from app.web import accounts

EMAIL = "ashav@gmail.com"
# The same page population the account-menu test walks, so the wallet entry is held to the whole site
# rather than to the one page it was written against.
PAGES = ["/", "/hi/", "/mr/", "/birth-chart", "/hi/kundli", "/mr/kundali",
         "/horoscope/libra/today", "/ai-astrologer", "/orders"]
WALLET_PATHS = {"/wallet": "en", "/hi/wallet": "hi", "/mr/wallet": "mr"}


def signed_in(email: str = EMAIL) -> TestClient:
    client = TestClient(app)
    client.cookies.set(accounts.COOKIE_NAME, accounts.sign(email))
    return client


@pytest.fixture
def ledger():
    """A balance with one of every kind of movement in it, and the key used for each."""
    keys = {}
    for paise, kind, note in ((19900, wallet.TOPUP, "recharge"),
                              (9900, wallet.BONUS, "launch bonus"),
                              (4900, wallet.REFUND, "cancelled order")):
        keys[kind] = wallet.new_key()
        wallet.credit(EMAIL, paise, kind, keys[kind], note=note)
    keys[wallet.DEBIT] = wallet.new_key()
    wallet.debit(EMAIL, 9900, keys[wallet.DEBIT], note="detailed kundli")
    return keys


# --- the entrance ------------------------------------------------------------------------------


@pytest.mark.parametrize("path", PAGES)
def test_a_signed_in_visitor_can_reach_the_wallet_from_every_page(path, ledger):
    html = signed_in().get(path).text
    assert "/wallet" in html, f"{path} gives no way to the wallet"


@pytest.mark.parametrize("path,lang", [("/", "en"), ("/hi/", "hi"), ("/mr/", "mr")])
def test_the_header_shows_the_balance_in_every_language(path, lang, ledger):
    """THE AMOUNT, NOT JUST THE WORD. "Wallet" alone does not tell a customer that money is already
    sitting there, which is the whole reason the entry exists."""
    from app.web import pages

    html = signed_in().get(path).text
    expected = f"{wallet.balance_paise(EMAIL) // 100}"
    assert pages.auth_copy(lang)["wallet_menu"] in html
    assert f"₹{expected}" in html, f"{path} does not show the balance"


def test_a_zero_balance_still_shows_the_way_in():
    """A plain truth test would have hidden the entry from exactly the people who need to find it:
    somebody with nothing in the wallet yet. The template tests `is not none`."""
    html = signed_in("nobody@example.com").get("/").text
    assert "/wallet" in html and "₹0" in html


def test_a_signed_out_visitor_is_shown_no_wallet():
    html = TestClient(app).get("/").text
    assert "/wallet" not in html


# --- the page ----------------------------------------------------------------------------------


@pytest.mark.parametrize("path,lang", WALLET_PATHS.items())
def test_the_page_renders_in_every_language_with_a_real_ledger(path, lang, ledger):
    from app.web import pages

    response = signed_in().get(path)
    assert response.status_code == 200, response.status_code
    html = response.text
    copy = pages.auth_copy(lang)
    assert copy["wallet_h1"] in html
    assert copy["wallet_balance_label"] in html
    # 199 + 99 + 49 credited, 99 debited.
    assert "₹248" in html, "the balance is not on the page"
    for kind in (wallet.TOPUP, wallet.DEBIT, wallet.REFUND, wallet.BONUS):
        assert copy[f"wallet_kind_{kind}"] in html, f"{kind} has no label on {path}"


@pytest.fixture
def with_gateway(monkeypatch):
    """Razorpay is NOT configured in the test environment, which is right - no test may reach it. But
    it means the recharge buttons are absent by default, and the first version of the test below
    asserted they were absent WITHOUT turning the gateway on first: it would have passed if the
    buttons could never render at all. Both arms are checked together now."""
    from app.payments import razorpay

    monkeypatch.setattr(razorpay, "configured", lambda: True)


def test_the_four_amounts_are_the_ones_the_code_defines(ledger, with_gateway):
    """NOT A HAND-TYPED LIST IN A TEMPLATE. app/payments/wallet.QUICK_TOPUP_INR is the tiers the API
    validates against, so a button the API would refuse cannot be rendered."""
    html = signed_in().get("/wallet").text
    assert "wallet-topup" in html
    for amount in wallet.QUICK_TOPUP_INR:
        assert f'data-amount="{amount}"' in html, amount


def test_every_message_the_script_can_show_is_translated(ledger, with_gateway):
    """THE SCRIPT COMPOSES NO USER-FACING TEXT. Every line it can display is a data- attribute put
    there by the server, so the recharge flow is as translated as the rest of the page - including the
    one that matters most, the honest "the webhook has not caught up yet" line."""
    from app.web import pages

    for path, lang in WALLET_PATHS.items():
        html = signed_in().get(path).text
        copy = pages.auth_copy(lang)
        for key in ("wallet_js_starting", "wallet_js_confirming", "wallet_js_done",
                    "wallet_js_slow", "wallet_js_cancelled", "wallet_js_failed"):
            assert copy[key] in html, f"{path} is missing {key}"


def test_the_page_never_prints_the_idempotency_key(ledger):
    """`key` IS THE EXACTLY-ONCE GUARANTEE. Entry.public() leaves it out and says why; this holds the
    page to that, because a leaked key is the one string that lets a credit be replayed."""
    html = signed_in().get("/wallet").text
    for key in ledger.values():
        assert key not in html, "a wallet idempotency key reached the page"


def test_a_signed_out_visitor_is_sent_to_sign_in_and_back(ledger):
    for path, _ in WALLET_PATHS.items():
        response = TestClient(app).get(path, follow_redirects=False)
        assert response.status_code == 303
        assert f"next={path}" in response.headers["location"], path


def test_the_amounts_appear_only_when_a_gateway_is_configured(ledger, monkeypatch):
    """A button with no gateway behind it is a button that fails: the API answers 503 when Razorpay is
    not configured, so the page must not offer the amounts at all. BOTH ARMS IN ONE TEST, because the
    absent arm passes on its own even if the buttons are unreachable in every case."""
    from app.payments import razorpay

    monkeypatch.setattr(razorpay, "configured", lambda: True)
    on = signed_in().get("/wallet").text
    monkeypatch.setattr(razorpay, "configured", lambda: False)
    off = signed_in().get("/wallet").text

    assert "wallet-topup" in on and 'data-amount="99"' in on
    assert "wallet-topup" not in off and "data-amount=" not in off
    # The rest of the page is unaffected: a customer with a balance must still be able to read it.
    assert "₹248" in off


def test_the_debit_reads_as_money_out(ledger):
    """A ledger prints a sign. Showing a spend as "₹99" beside a credit of "₹99" makes the page
    unreadable, and this is money."""
    html = signed_in().get("/wallet").text
    assert "−₹99" in html, "the debit is not shown as an outgoing amount"
    assert "+₹199" in html, "the top-up is not shown as an incoming amount"


# --- the terms that govern the money ------------------------------------------------------------
#
# Stored value with no written terms is a gap that only surfaces in a complaint, so these were made a
# condition of the wallet UI going live. Every clause was checked against the code before it was
# published, and the one that could not be backed is NOT published - see below.


def test_the_terms_page_carries_the_wallet_section():
    from app.web.policies import TERMS

    section = next((s for s in TERMS.sections if s.anchor == "wallet"), None)
    assert section is not None, "the terms have no wallet section"
    body = " ".join(b if isinstance(b, str) else " ".join(b) for b in section.blocks)
    for clause in ("closed prepaid balance", "cannot be withdrawn", "does not expire",
                   "does not earn interest", "not when you add money", "within 7 days",
                   "recorded entry"):
        assert clause in body, f"the wallet terms do not state: {clause}"


def test_the_wallet_page_links_to_those_terms_in_every_language(ledger):
    """BOTH ENDS, so the link cannot rot into a 404 fragment. The terms page is English-only -
    /hi/terms and /mr/terms are 404 - so the LABEL is translated and the destination is the one
    English page."""
    from app.web import pages
    from app.web.policies import TERMS

    assert any(s.anchor == "wallet" for s in TERMS.sections), "the anchor the link points at is gone"
    for path, lang in WALLET_PATHS.items():
        html = signed_in().get(path).text
        assert "/terms#wallet" in html, f"{path} does not link to the wallet terms"
        assert pages.auth_copy(lang)["wallet_terms"] in html, f"{path} has an untranslated label"


def test_the_terms_link_survives_the_gateway_being_off(ledger, monkeypatch):
    """The recharge buttons are hidden when Razorpay is not configured, and a customer holding a
    balance in exactly that situation still needs the terms that govern it. So the link sits outside
    that gate, while still reading as "under the buttons" when they are shown."""
    from app.payments import razorpay

    monkeypatch.setattr(razorpay, "configured", lambda: False)
    html = signed_in().get("/wallet").text
    assert "wallet-topup" not in html
    assert "/terms#wallet" in html


def test_the_terms_promise_an_automatic_refund_only_because_something_now_does_one():
    """THE CLAUSE THAT WAS ASKED FOR, HELD BACK, AND IS NOW KEPT - with the test still two-sided.

    The instruction was that a failed report is "refunded to the wallet automatically". When the
    wallet page was written that was false of the code, so the clause was not published: a promise the
    code does not keep, in the one document a customer can hold us to, is worse than a clause that is
    merely less generous. app/payments/settle.py is now the caller, so the clause is published.

    STILL TWO-SIDED, in the other direction now. If the caller is ever deleted or commented out, this
    fails and names the clause that has silently become false - which is the failure mode the first
    version of this test existed to prevent, and the one that outlives the feature.
    """
    import pathlib
    import re

    from app.web.policies import TERMS

    root = pathlib.Path(__file__).resolve().parents[1] / "app"
    callers = []
    for path in root.rglob("*.py"):
        if path.name == "wallet_credits.py":
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if re.search(r"\b(refund_to_wallet|delivery_miss_credit)\s*\(", line):
                callers.append(f"{path.name}: {line.strip()[:70]}")

    section = next(s for s in TERMS.sections if s.anchor == "wallet")
    body = " ".join(b if isinstance(b, str) else " ".join(b) for b in section.blocks)
    claims_automatic = "automatic" in body.lower()

    if claims_automatic:
        assert callers, (
            "the wallet terms promise an automatic refund and nothing in app/ calls refund_to_wallet "
            "or delivery_miss_credit any more - restore the caller, or take the promise back out")
    else:
        # The fallback promise must still be one we can keep: ask us and we put it right.
        assert "write to" in body.lower(), body


def test_a_report_that_is_merely_late_is_not_promised_an_automatic_refund():
    """THE LINE BETWEEN THE TWO HALVES, which the wording has to hold. A FAILED order is settled by
    settle.py. A LATE one is not: delivery_miss_credit has no caller, and its credit is bonus_paise()
    - Rs 50, an apology - rather than the price. So the late sentence asks the customer to write to us,
    and if somebody ever merges the two sentences into one automatic promise, this fails."""
    from app.web.policies import TERMS

    section = next(s for s in TERMS.sections if s.anchor == "wallet")
    blocks = [b for block in section.blocks for b in ([block] if isinstance(block, str) else block)]
    late = [b for b in blocks if "later than the time we promised" in b]
    assert len(late) == 1, blocks
    assert "automatic" not in late[0].lower(), late[0]
    assert "write to" in late[0].lower(), late[0]

    cannot = [b for b in blocks if "cannot deliver it" in b]
    assert len(cannot) == 1 and "automatically" in cannot[0], cannot
    # and it names the amount honestly: the full price, tax included
    assert "full amount" in cannot[0] and "including tax" in cannot[0], cannot[0]


# ---- the header chip and its recharge sheet ---------------------------------------------------------
#
# The balance was reachable only by opening the account menu and reading a list item: two taps for the
# one number a customer with money wants at a glance, and invisible to the customer who HAS money and
# does not know it. The chip shows the amount in the header and offers the recharge without leaving
# the page.


@pytest.fixture
def gateway(monkeypatch):
    """A CONFIGURED GATEWAY, because the sheet is not rendered without one and the test environment
    has no keys. Every test below that asserts on the sheet says so by asking for this; the one that
    checks what happens WITHOUT it is the flat-pill test, which is the other arm of the same rule."""
    from app.payments import razorpay

    monkeypatch.setattr(razorpay, "configured", lambda: True)
    monkeypatch.setattr("app.web.routes._razorpay_configured", lambda: True)
    return True


def _chip_html(path: str = "/") -> str:
    return signed_in().get(path).text


def test_the_chip_is_on_every_page_with_the_balance_in_it(ledger, gateway):
    """THE POPULATION, not one page: the chip is in the shared header, so it is held to the same page
    list the account-menu test walks."""
    client = signed_in()
    for path in PAGES:
        html = client.get(path).text
        assert 'data-wallet-chip' in html, path
        assert f'data-wallet-balance>₹{wallet.balance_paise(EMAIL) // 100}' in html, path


def test_an_anonymous_visitor_gets_no_chip():
    """Nearly all the traffic. A pill reading ₹0 for somebody with no account is noise, and the
    balance query behind it must not run for them either."""
    client = TestClient(app)
    for path in PAGES[:4]:
        assert "data-wallet-chip" not in client.get(path).text, path


def test_a_zero_balance_still_shows_the_chip(gateway):
    """`is not none`, not a truth test. A customer at zero is exactly who the recharge sheet is for,
    and hiding it from them would leave the wallet as invisible as it was before any of this."""
    html = _chip_html()
    assert "data-wallet-chip" in html
    assert "data-wallet-balance>₹0" in html


def test_the_sheet_offers_what_the_api_will_accept(ledger, gateway):
    """A SHEET THAT OFFERED AN AMOUNT THE API REFUSES IS A DEAD BUTTON. Both ends come from wallet.py
    rather than from the template, so neither can go stale when a tier or a bound moves."""
    html = _chip_html()
    for amount in wallet.QUICK_TOPUP_INR:
        assert f'data-amount="{amount}"' in html, amount
    assert f'data-min="{wallet.MIN_TOPUP_PAISE // 100}"' in html
    assert f'data-max="{wallet.MAX_TOPUP_PAISE // 100}"' in html


def test_exactly_one_amount_is_called_popular_and_it_is_one_we_offer(ledger, gateway):
    """An honest nudge points at a real button. Two badges would be no nudge at all, and a badge on an
    amount the sheet does not offer would be a label attached to nothing."""
    import re

    html = _chip_html()
    badged = re.findall(r'data-amount="(\d+)"[^>]*>[^<]*<span class="wallet-sheet__badge"', html)
    assert len(badged) == 1, badged
    assert int(badged[0]) in wallet.QUICK_TOPUP_INR, badged


def test_no_purchase_history_travels_in_the_page(ledger, gateway):
    """THE HEADER IS ON EVERY PAGE, so three lines of somebody's ledger in it would be three lines on
    every page they load - and in any shared cache that kept one. The list is filled when the sheet
    opens, from an endpoint that already exists."""
    html = _chip_html()
    assert '<ul class="wallet-sheet__recent" data-wallet-recent></ul>' in html
    for note in ("recharge", "launch bonus", "cancelled order"):
        assert note not in html, note


def test_every_kind_the_ledger_can_write_has_a_word_in_the_sheet(ledger):
    """A kind added to the ledger must not surface as a raw slug like `delivery_miss` in a customer's
    recent list. The map is built from the wallet_kind_* copy, so this fails the moment a KIND exists
    without one - which is the only way that slug could reach a screen."""
    import json

    from app.web import pages

    for lang in ("en", "hi", "mr"):
        words = json.loads(pages.auth_copy(lang)["wallet_kinds_json"])
        missing = [kind for kind in wallet.KINDS if not words.get(kind)]
        assert not missing, f"{lang}: no word for {missing}"


def test_the_chip_is_not_inside_the_element_the_phone_hides():
    """THE REGRESSION THAT WOULD COST THE PHONE ITS WALLET, and it is invisible in a desktop
    screenshot. `.site-account` is `display: none` below 760px - the phone header is held to a 140px
    budget and the account entries move into the nav menu there - so a chip nested inside it would not
    exist on a phone at all, which is the width the sheet was designed for. It is a sibling instead,
    and this fails if anybody tucks it back in."""
    import pathlib
    import re

    html = pathlib.Path("app/web/templates/base.html").read_text(encoding="utf-8")
    account = html.index('<nav class="site-account"')
    chip = html.index('<details class="wallet-chip"')
    assert chip < account, "the chip moved inside the account nav, which the phone hides"

    css = pathlib.Path("app/static/css/site.css").read_text(encoding="utf-8")
    assert re.search(r"@media \(max-width: 760px\) \{[^@]*\.site-account \{ display: none", css), (
        "the rule this test is about has changed; re-read whether the chip can live inside it now")


def test_one_script_drives_both_the_sheet_and_the_wallet_page():
    """Two copies of a recharge flow is how one of them goes stale. Both roots carry the attribute the
    script selects on, and the script selects ALL of them rather than one id."""
    import pathlib

    js = pathlib.Path("app/static/js/wallet.js").read_text(encoding="utf-8")
    assert 'querySelectorAll("[data-wallet-topup]")' in js
    for template in ("base.html", "wallet.html"):
        body = pathlib.Path("app/web/templates", template).read_text(encoding="utf-8")
        assert "data-wallet-topup" in body, template


def test_the_sheet_composes_no_user_facing_text_in_javascript(ledger, gateway):
    """The rule the wallet page already follows, extended to the three strings the sheet adds: every
    message is an attribute the template filled, so the copy stays in pages.py and stays translated."""
    html = _chip_html()
    for attribute in ("data-starting", "data-confirming", "data-done", "data-slow", "data-cancelled",
                      "data-failed", "data-bad-amount", "data-empty", "data-kinds"):
        assert f"{attribute}=" in html, attribute


@pytest.mark.parametrize("path,lang", list(WALLET_PATHS.items()))
def test_the_chip_speaks_each_language(path, lang, gateway):
    """Including the refusal for an out-of-range amount, which is the one string here that carries
    numbers - so a language whose copy lost the placeholders would show a sentence with holes in it."""
    from app.web import pages

    html = signed_in().get(path).text
    words = pages.auth_copy(lang)
    assert words["wallet_popular"] in html, lang
    assert words["wallet_custom_add"] in html, lang
    assert "{min}" not in html and "{max}" not in html, lang
    assert f'data-min="{wallet.MIN_TOPUP_PAISE // 100}"' in html


def test_without_a_gateway_the_pill_is_a_link_and_offers_no_amount(ledger, monkeypatch):
    """THE OTHER ARM, and the defect the wallet page's own test caught in this chip before it shipped:
    the sheet offered four amounts whatever the gateway's state, and /api/payments/wallet/topup answers
    503 without keys - four buttons that fail. With the gateway off the pill becomes a link to the
    wallet page. The balance is still shown either way, because a customer holding one needs to read
    it whether or not they can add to it today."""
    from app.payments import razorpay

    monkeypatch.setattr(razorpay, "configured", lambda: False)
    monkeypatch.setattr("app.web.routes._razorpay_configured", lambda: False)
    html = signed_in().get("/").text

    assert "wallet-chip--flat" in html
    assert "data-wallet-chip" not in html and "data-amount=" not in html
    assert f'data-wallet-balance>₹{wallet.balance_paise(EMAIL) // 100}' in html


def test_the_sheet_has_a_way_out_in_every_language(gateway):
    """A <details> closes on its own summary and on Esc. On a phone the sheet COVERS that summary -
    it rises from the bottom edge and the pill is beneath it - so neither gesture exists there and
    this button is the only way out. A screenshot found that missing; nothing in the markup said so.
    The label is asserted per language because it is what a screen reader reads out: an ✕ glyph with
    no label is a button that announces nothing."""
    from app.web import pages

    for path, lang in WALLET_PATHS.items():
        html = signed_in().get(path).text
        assert "data-wallet-close" in html, lang
        assert f'aria-label="{pages.auth_copy(lang)["wallet_close"]}"' in html, lang


def test_the_marathi_date_is_written_with_the_digits_the_server_uses():
    """`mr-IN` renders digits in Devanagari - "१२ मार्च, १९९८" - beside a time the same line writes as
    "10:30". The server settled this everywhere else: order_page.py writes the month in the language
    and the numbers in Latin digits, and a buyer confirming a date they typed in Latin digits should
    be shown it back the same way. Hindi already does this, so only Marathi carries the tag."""
    import pathlib

    for name in ("pay.js", "wallet.js"):
        js = pathlib.Path("app/static/js", name).read_text(encoding="utf-8")
        assert '"mr-IN"' not in js, f"{name}: bare mr-IN renders Devanagari digits"
        assert '"mr-IN-u-nu-latn"' in js, name
