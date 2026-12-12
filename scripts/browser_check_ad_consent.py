"""Real-browser check of the advertising consent strip: it must not cover what people click.

    LD_LIBRARY_PATH=~/.local/share/astro-chromium/root/usr/lib/x86_64-linux-gnu \
        .venv/bin/python scripts/browser_check_ad_consent.py [OUT_DIR]

WHY THIS EXISTS AT ALL. The strip is fixed to the bottom edge of the window - and so are the sticky
"get your report" bar and the wallet chip. For as long as the site had no Pixel or Ads identifier the
strip was never rendered, so nothing ever saw the three of them in one window; the afternoon the
identifiers arrived, two browser checks failed at once with

    <div role="region" id="ad-consent" ...> intercepts pointer events

because the strip was sitting on top of the buyer's own call to action and swallowing the click.

AND WHY IT SETS ITS OWN IDENTIFIERS. Those two checks now pass - but only because this machine has
identifiers in .env. On a clean clone they would pass by rendering no strip at all, which is the
shape of a green that means nothing. This check configures its own PLACEHOLDER identifiers, so the
strip is always rendered and the question is always really asked. They are obvious fakes and reach
nobody: the page is never allowed to load the partners' scripts, because consent is never given.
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

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "var" / "browser_check_ad_consent"

_tmp = tempfile.mkdtemp(prefix="ad-consent-check-")
# PLACEHOLDERS, NOT THE REAL IDENTIFIERS. They only have to be non-empty for the server to decide
# there is something to ask about. No partner script is ever fetched here: that needs a yes.
os.environ.update(
    APP_DB=f"{_tmp}/app.db", SESSION_SECRET="browser-check",
    REPORTS_DIR=f"{_tmp}/reports", PDFS_DIR=f"{_tmp}/pdfs",
    META_PIXEL_ID="1234567890123456",
    GOOGLE_ADS_CONVERSION_ID="AW-000000000",
    GOOGLE_ADS_PURCHASE_LABEL="abcDEF_ghi",
)

import uvicorn  # noqa: E402

from app import mailer  # noqa: E402
from app.main import app  # noqa: E402
from app.web import i18n  # noqa: E402


def _refuse_mail(*args, **kwargs):
    raise AssertionError("the consent check tried to send mail; nothing here should")


mailer.send = _refuse_mail


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


# What sits at a point, and whether the strip is the thing that would take the click there.
_AT_POINT = """(sel) => {
    const el = document.querySelector(sel);
    if (!el) { return {missing: true}; }
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) { return {hidden: true}; }
    const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
    const strip = document.getElementById('ad-consent');
    return {
        taken: hit ? !el.contains(hit) && el !== hit : false,
        byStrip: !!(hit && strip && (strip === hit || strip.contains(hit))),
        bottom: Math.round(r.bottom),
        viewport: window.innerHeight,
    };
}"""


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

    with sync_playwright() as play:
        browser = play.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})

        # ---- the strip is really there, on a phone, before anything is answered ----------------
        page.goto(f"{base}{i18n.url_for('numerology', 'en')}", wait_until="networkidle")
        strip = page.locator("#ad-consent")
        check(strip.is_visible(), "the strip is shown when identifiers are configured")
        published = page.evaluate(
            "() => getComputedStyle(document.documentElement).getPropertyValue('--ad-consent-h')")
        check(published.strip() not in ("", "0px"),
              f"its height is published to the stylesheet (--ad-consent-h: {published.strip()!r})")

        # NO ADVERTISING SCRIPT, because nothing has been consented to yet.
        #
        # THE GOOGLE TAG IS TWO DIFFERENT THINGS AND ONLY ONE OF THEM IS ASKED ABOUT HERE. The site
        # loads its own GA4 analytics (googletagmanager.com/gtag/js?id=G-...) on every page, and has
        # done since long before there were advertising identifiers; the strip asks about ADVERTISING
        # cookies, which is the Ads conversion tag (id=AW-...) and the Meta pixel. So the host alone
        # is not the question - the first version of this check asserted on the host and failed
        # against GA4, which was never what the strip gates. These look for the two tags themselves.
        loaded = page.evaluate("""() => Array.from(document.scripts).map(s => s.src).join(' ')""")
        check("connect.facebook.net" not in loaded, "no Meta pixel is fetched before a yes")
        check("id=AW-" not in loaded, "no Google Ads tag is fetched before a yes")
        page.screenshot(path=str(OUT / "strip-390.png"))

        # ---- the sticky bar, which shares the same edge ------------------------------------------
        # A calculation, because the sticky bar only appears after one. No real person's details:
        # an invented name and date, which is the standing rule for every check in here.
        page.fill("#num-name", "Asha Vernekar")
        page.select_option("select[name=year]", "1988")
        page.select_option("select[name=month]", "3")
        page.select_option("select[name=day]", "29")
        page.click("button[type=submit]")
        page.wait_for_selector(".numerology-result")
        page.wait_for_timeout(400)
        bar = page.locator("#report-bar")
        check(bar.is_visible(), "the sticky bar is shown after a calculation")
        seen = page.evaluate(_AT_POINT, "#report-bar")
        check(not seen.get("taken"), "nothing takes the click meant for the sticky bar")
        check(not seen.get("byStrip"), "the consent strip in particular does not cover it")
        at = page.evaluate(_AT_POINT, "#ad-consent")
        check(not at.get("taken"), "and nothing covers the strip's own buttons either")
        page.screenshot(path=str(OUT / "strip-and-bar-390.png"))

        # ---- the two can both be used, which is the whole point ---------------------------------
        page.click("#ad-consent [data-consent='no']")
        page.wait_for_timeout(300)
        check(not page.locator("#ad-consent").is_visible(), "saying no takes the strip away")
        back = page.evaluate(
            "() => getComputedStyle(document.documentElement).getPropertyValue('--ad-consent-h')")
        check(back.strip() in ("0px", "0"), f"and gives the edge back (--ad-consent-h: {back.strip()!r})")
        flush = page.evaluate("""() => {
            const bar = document.getElementById('report-bar');
            if (!bar) { return null; }
            const r = bar.getBoundingClientRect();
            return Math.abs(r.bottom - window.innerHeight) <= 1;
        }""")
        check(flush is True, "the sticky bar sits back on the bottom edge")
        page.screenshot(path=str(OUT / "after-no-390.png"))

        # STILL NOTHING: a no must fetch neither advertising tag, now or later.
        page.wait_for_timeout(500)
        after = page.evaluate("""() => Array.from(document.scripts).map(s => s.src).join(' ')""")
        check("connect.facebook.net" not in after and "id=AW-" not in after,
              "a no fetches neither advertising tag")

        browser.close()

    print()
    if failures:
        print(f"{len(failures)} FAILED:")
        for f in failures:
            print(f"  - {f}")
    else:
        print("all consent-strip browser checks passed")
    print(f"screenshots in {OUT}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
