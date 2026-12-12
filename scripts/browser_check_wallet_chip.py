"""Real-browser check of the wallet chip: the header pill and the recharge sheet behind it.

    LD_LIBRARY_PATH=~/.local/share/astro-chromium/root/usr/lib/x86_64-linux-gnu \\
        .venv/bin/python scripts/browser_check_wallet_chip.py [OUT_DIR]

WHAT ONLY A BROWSER CAN ANSWER HERE. The tests assert the markup; none of them can say whether the
pill is actually on screen. Two things in particular are invisible to them:

  1. `.site-account` is `display: none` below 760px - the phone header is held to a 140px budget - so
     a chip nested inside it would render in the HTML and be invisible on a phone. The chip is a
     sibling for exactly that reason, and this is what proves it: at 390px the pill is visible, and
     its sheet rises from the bottom edge.
  2. The recent list is filled when the sheet OPENS, by a fetch. A test reading the HTML sees an empty
     <ul> - which is the point of it - so whether three rows ever arrive can only be seen here.

NO PAYMENT, AND NO AMOUNT IS EVER CLICKED. Clicking one posts a top-up and then loads Razorpay's
Checkout from their CDN; the standing rule is that payment checks never run against live keys, and
this process has test keys and no business reaching their API at all. So the run checks what the
sheet OFFERS, and exercises the one path that deliberately sends nothing: the custom amount below the
floor, which must be refused in the sheet without a request. The database is a throwaway temp file.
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

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "var" / "browser_check_wallet_chip"

_tmp = tempfile.mkdtemp(prefix="wallet-chip-check-")
# TEST KEYS, never live ones. They exist only so razorpay.configured() is true: with no keys the chip
# is deliberately a plain link to the wallet page instead of a sheet, and that is the other arm, which
# tests/test_wallet_web.py covers. Nothing in this run reaches their API.
os.environ.update(APP_DB=f"{_tmp}/app.db", SESSION_SECRET="browser-check",
                  RAZORPAY_KEY_ID="rzp_test_browsercheck", RAZORPAY_KEY_SECRET="not-a-real-secret",
                  RAZORPAY_WEBHOOK_SECRET="browser-check-webhook",
                  REPORTS_DIR=f"{_tmp}/reports", PDFS_DIR=f"{_tmp}/pdfs")

import uvicorn  # noqa: E402

from app import mailer  # noqa: E402
from app.main import app  # noqa: E402
from app.payments import wallet  # noqa: E402
from app.web import accounts  # noqa: E402

EMAIL = "chip-check@example.invalid"


def _refuse_mail(*args, **kwargs):
    raise AssertionError("the chip check tried to send mail; nothing here should")


mailer.send = _refuse_mail


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _seed() -> None:
    """A balance with three movements in it, so the recent list has something to show. An empty
    ledger renders the empty line instead and would exercise none of the row code."""
    wallet.credit(EMAIL, 19900, wallet.TOPUP, key="chip-1", note="recharge")
    wallet.credit(EMAIL, 9900, wallet.BONUS, key="chip-2", note="launch bonus")
    wallet.debit(EMAIL, 4900, key="chip-3", note="report")


def main() -> int:
    from playwright.sync_api import sync_playwright

    _seed()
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

    cookie = {"name": accounts.COOKIE_NAME, "value": accounts.sign(EMAIL),
              "domain": "127.0.0.1", "path": "/"}
    balance = wallet.balance_paise(EMAIL) // 100

    with sync_playwright() as p:
        browser = p.chromium.launch()

        for label, size in (("desktop", {"width": 1280, "height": 900}),
                            ("390", {"width": 390, "height": 844})):
            print(f"[the chip at {label}]")
            context = browser.new_context(viewport=size, has_touch=(label == "390"))
            context.add_cookies([cookie])
            page = context.new_page()
            page.goto(f"{base}/")
            page.wait_for_load_state("networkidle")

            pill = page.locator("[data-wallet-chip] > summary")
            check(pill.count() == 1, f"{label}: exactly one pill ({pill.count()})")
            check(pill.is_visible(), f"{label}: the pill is VISIBLE, not just in the markup")
            check(f"₹{balance}" in (pill.inner_text() or ""),
                  f"{label}: the pill reads the balance (₹{balance}, got {pill.inner_text()!r})")

            box = pill.bounding_box() or {}
            check(box.get("height", 0) >= 32 and box.get("width", 0) >= 32,
                  f"{label}: the pill is a real tap target ({round(box.get('width', 0))}"
                  f"x{round(box.get('height', 0))})")
            check(box.get("x", -1) >= 0 and box.get("x", 0) + box.get("width", 0) <= size["width"] + 1,
                  f"{label}: the pill is inside the viewport (x={round(box.get('x', -1))})")

            page.screenshot(path=str(OUT / f"chip-closed-{label}.png"), full_page=False)

            pill.click()
            page.wait_for_timeout(600)      # the sheet fetches its recent rows on open
            sheet = page.locator(".wallet-sheet")
            check(sheet.is_visible(), f"{label}: the sheet opens")

            amounts = page.locator(".wallet-sheet [data-amount]")
            check(amounts.count() == len(wallet.QUICK_TOPUP_INR),
                  f"{label}: {len(wallet.QUICK_TOPUP_INR)} amounts offered ({amounts.count()})")
            badge = page.locator(".wallet-sheet__badge")
            check(badge.count() == 1, f"{label}: one Popular badge ({badge.count()})")

            rows = page.locator("[data-wallet-recent] li")
            check(rows.count() == 3, f"{label}: three recent rows arrived from the API ({rows.count()})")
            first = (rows.first.inner_text() or "").replace("\n", " ") if rows.count() else ""
            check("₹" in first, f"{label}: a row carries an amount ({first!r})")
            # THE KIND'S WORD, not its slug: the map travels from pages.py as an attribute, and
            # `delivery_miss` reaching a screen would mean that broke.
            listed = (page.locator("[data-wallet-recent]").inner_text() or "")
            check("_" not in listed, f"{label}: no raw kind slug in the list ({listed[:60]!r})")

            sheet_box = sheet.bounding_box() or {}
            if label == "390":
                # A BOTTOM SHEET, which is the whole reason the chip is not in the header on a phone.
                bottom = sheet_box.get("y", 0) + sheet_box.get("height", 0)
                check(bottom >= size["height"] - 2,
                      f"390: the sheet sits on the bottom edge (bottom={round(bottom)} of {size['height']})")
                check(sheet_box.get("width", 0) >= size["width"] - 2,
                      f"390: the sheet spans the width ({round(sheet_box.get('width', 0))})")
            check(sheet_box.get("x", -1) >= -1
                  and sheet_box.get("x", 0) + sheet_box.get("width", 0) <= size["width"] + 1,
                  f"{label}: the sheet is inside the viewport")

            width = page.evaluate("() => document.documentElement.scrollWidth")
            check(width <= size["width"], f"{label}: no sideways scroll (scrollWidth {width})")
            spills = page.evaluate("""(limit) => {
                const out = [];
                for (const el of document.querySelectorAll('body *')) {
                    const r = el.getBoundingClientRect();
                    if (r.width > 0 && r.right > limit + 1.5)
                        out.push(el.tagName.toLowerCase() +
                                 (el.className && typeof el.className === 'string'
                                  ? '.' + el.className.split(' ')[0] : '') +
                                 ' right=' + Math.round(r.right));
                }
                return out.slice(0, 5);
            }""", size["width"])
            # THIS CHECK IS ANSWERABLE FOR THE CHIP, so it fails on the chip's own elements and
            # only REPORTS anything else. The home page's panchang strip already spills 5px past 390
            # with no chip on the page at all - verified with an anonymous visitor, who gets no chip -
            # so failing on it here would leave this check permanently red and gate nothing.
            mine = [one for one in spills if "wallet-" in one]
            check(not mine, f"{label}: nothing of the chip's spills out of the viewport ({mine})")
            others = [one for one in spills if "wallet-" not in one]
            if others:
                print(f"  note  {label}: pre-existing spill, not the chip's: {others}")

            page.screenshot(path=str(OUT / f"chip-open-{label}.png"), full_page=False)

            # ---- the custom amount's refusal, which is the one path that sends nothing -----------
            posts: list[str] = []
            page.on("request", lambda r: posts.append(r.url) if r.method == "POST" else None)
            page.fill("[data-wallet-custom-amount]", "10")
            page.click("[data-wallet-custom]")
            page.wait_for_timeout(300)
            said = (page.locator("[data-wallet-say]").first.inner_text() or "")
            check(bool(said.strip()), f"{label}: a below-the-floor amount is refused in the sheet ({said!r})")
            check(not any("topup" in url for url in posts),
                  f"{label}: and nothing was posted for it ({posts})")

            page.screenshot(path=str(OUT / f"chip-refusal-{label}.png"), full_page=False)

            # ---- the ways out, which a screenshot found missing -----------------------------------
            # A <details> closes on its summary and on Esc. On a phone the sheet COVERS its summary,
            # so neither is available there and the close button is the only way out of it.
            page.click("[data-wallet-close]")
            page.wait_for_timeout(200)
            check(not sheet.is_visible(), f"{label}: the close button shuts the sheet")

            pill.click()
            page.wait_for_timeout(200)
            check(sheet.is_visible(), f"{label}: and it opens again afterwards")
            # A click on the page behind, which is what a panel like this is expected to answer to.
            # ABOVE THE SHEET'S OWN TOP EDGE, computed rather than guessed: on a phone the sheet is
            # allowed 78vh, so a click at mid-screen lands ON it and would be testing nothing.
            open_box = sheet.bounding_box() or {}
            page.mouse.click(5, max(2, int(open_box.get("y", 100)) - 20))
            page.wait_for_timeout(200)
            check(not sheet.is_visible(), f"{label}: a click outside shuts it too")
            page.close()
            context.close()

        browser.close()

    print()
    if failures:
        print(f"{len(failures)} FAILED:")
        for line in failures:
            print(f"  - {line}")
    else:
        print("all checks passed")
    print(f"screenshots in {OUT}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
