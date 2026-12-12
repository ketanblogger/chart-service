"""Real-browser look at the Varsh Darpan sales page, in all three languages, before and after launch.

    LD_LIBRARY_PATH=~/.local/share/astro-chromium/root/usr/lib/x86_64-linux-gnu \\
    XDG_DATA_HOME=~/.local/share/astro-chromium/root/usr/share \\
        .venv/bin/python scripts/browser_check_varsh_darpan.py [OUT_DIR]

WHY THIS PAGE NEEDS A BROWSER AND NOT ONLY TESTS. It is 2,400 words with a book cover and three
FULL-PAGE book renders on it - images that are 840x1190, on a phone that is 390 wide. Every test of
it so far has read the HTML, and HTML cannot overflow. The one thing a sales page must not do is
look broken on the device most of its readers will use.

It also walks the pre-launch and post-launch states, because the page says different things in each
and only one of them has ever been seen.

Self-contained: a temporary database and the real app on a free local port inside this process. No
AI call, no payment, nothing written to var/app.db. Exit code 0 = all checks passed.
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

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "var" / "browser_check"

os.environ["APP_DB"] = f"{tempfile.mkdtemp(prefix='varsh-check-')}/app.db"

import uvicorn  # noqa: E402

from app.main import app  # noqa: E402
from app.web import i18n  # noqa: E402
from app.web import i18n, site, varsh_darpan  # noqa: E402

PAGES = [(lang, i18n.PAGES["varsh-darpan"][lang]) for lang in ("en", "hi", "mr")]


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
        for stage in ("staged", "launched"):
            site.VARSH_DARPAN = (stage == "launched")
            varsh_darpan.window_range.cache_clear()
            for viewport_name, viewport in (("mobile", {"width": 390, "height": 844}),
                                            ("desktop", {"width": 1280, "height": 900})):
                context = browser.new_context(viewport=viewport,
                                              has_touch=(viewport_name == "mobile"))
                for lang, path in PAGES:
                    print(f"[{stage}/{viewport_name}] {path}")
                    page = context.new_page()
                    logs = []
                    page.on("console", lambda m: logs.append(f"{m.type}: {m.text}")
                            if m.type in ("error", "warning") else None)
                    page.on("pageerror", lambda e: logs.append(f"PAGEERROR: {e}"))
                    response = page.goto(base + path)
                    check(response.status == 200, "HTTP 200")
                    check(page.locator("h1").count() == 1, "one H1")
                    check(not logs, f"no console errors {logs}")

                    # THE REASON THIS SCRIPT EXISTS: three 840px-wide page renders on a 390px phone.
                    overflow = page.evaluate(
                        "document.documentElement.scrollWidth - document.documentElement.clientWidth")
                    check(overflow <= 0, f"no horizontal overflow ({overflow}px)")

                    # SCROLL FIRST, THEN ASK. The sample pages are `loading="lazy"` and sit a long
                    # way down a 2,400-word page, so asking straight after load reports three
                    # perfectly good images as broken - which it did, and the images were fine. A
                    # measurement that does not account for lazy loading is not a measurement of
                    # whether the images work.
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    page.wait_for_timeout(700)
                    page.evaluate("window.scrollTo(0, 0)")

                    # EVERY IMAGE ACTUALLY LOADED. A cover or a sample that 404s leaves a broken
                    # icon on the one page that has to sell the book, and the HTML looks perfect.
                    broken = page.evaluate(
                        "Array.from(document.images)"
                        ".filter(i => !i.complete || i.naturalWidth === 0).map(i => i.currentSrc || i.src)")
                    check(not broken, f"every image loaded {broken}")

                    # AND NO IMAGE IS WIDER THAN ITS READER.
                    too_wide = page.evaluate(
                        "Array.from(document.images)"
                        ".filter(i => i.getBoundingClientRect().width > document.documentElement.clientWidth + 1)"
                        ".map(i => i.currentSrc || i.src)")
                    check(not too_wide, f"no image wider than the viewport {too_wide}")

                    soon = page.locator(".vd__soon")
                    if stage == "staged":
                        check(soon.count() == 1, "the pre-launch line is shown while staged")
                    else:
                        check(soon.count() == 0, "the pre-launch line is gone after launch")

                    cta = page.locator("a.btn.btn--primary").first
                    check(cta.is_visible(), "the call to action is visible")

                    page.screenshot(path=str(OUT / f"varsh-{stage}-{lang}-{viewport_name}.png"),
                                    full_page=True)
                    page.close()
                context.close()
        # ---- the advertising consent strip ---------------------------------------------------
        # It appears on EVERY page the moment the identifiers exist, so a strip that is broken, or
        # that cannot be dismissed, is a broken site rather than a broken feature. Its stylesheet
        # was dead for an hour with nothing noticing, which is reason enough to look at it here.
        os.environ["META_PIXEL_ID"] = "0000000000000000"
        os.environ["GOOGLE_ADS_CONVERSION_ID"] = "AW-000000000"
        os.environ["GOOGLE_ADS_PURCHASE_LABEL"] = "testLabel"
        try:
            for viewport_name, viewport in (("mobile", {"width": 390, "height": 844}),
                                            ("desktop", {"width": 1280, "height": 900})):
                print(f"[consent/{viewport_name}] {i18n.PAGES['varsh-darpan']['hi']}")
                context = browser.new_context(viewport=viewport)
                page = context.new_page()
                logs = []
                page.on("console", lambda m: logs.append(f"{m.type}: {m.text}")
                        if m.type == "error" else None)
                page.goto(base + i18n.PAGES["varsh-darpan"]["hi"])
                page.wait_for_timeout(400)
                strip = page.locator("#ad-consent")
                check(strip.count() == 1 and strip.is_visible(), "the consent strip is shown")
                check(not logs, f"no console errors {logs}")

                # THE IDENTIFIERS ARE NOT ON THE PAGE YET, asserted in the browser as well as in
                # the tests, because this is the promise the whole feature rests on.
                body = page.content()
                check("0000000000000000" not in body and "ad-tags.js" not in body,
                      "no tag and no identifier before the reader answers")

                if strip.count():
                    box = strip.bounding_box()
                    check(box["height"] < viewport["height"] * 0.4,
                          f"the strip leaves most of the screen ({round(box['height'])}px)")
                    style = page.evaluate(
                        "() => {const e = document.getElementById('ad-consent');"
                        "const b = e.querySelector(\"[data-consent='yes']\");"
                        "return {bg: getComputedStyle(e).backgroundColor,"
                        " btnBg: getComputedStyle(b).backgroundColor,"
                        " btnColor: getComputedStyle(b).color};}")
                    # ITS STYLESHEET IS ACTUALLY LOADED. An unstyled strip inherits whatever the
                    # page gives it, which is how this one would have shipped: the rules spent an
                    # hour in design-v2.css, a sheet no public page links.
                    check(style["bg"] == "rgb(255, 253, 248)",
                          f"the strip is styled, not inheriting ({style['bg']})")
                    # Never cream on gold - the brand rule tests/test_brand_css.py enforces.
                    check(style["btnColor"] != style["btnBg"] and style["btnColor"] == "rgb(30, 27, 46)",
                          f"dark text on the gold button ({style['btnColor']} on {style['btnBg']})")

                page.screenshot(path=str(OUT / f"varsh-consent-{viewport_name}.png"))
                page.locator("[data-consent='yes']").click()
                page.wait_for_timeout(900)
                after = page.content()
                check("ad-tags.js" in after, "saying yes loads the tags")
                check('id="ad-consent"' not in after, "the strip does not come back after an answer")
                page.close()
                context.close()
        finally:
            for name in ("META_PIXEL_ID", "GOOGLE_ADS_CONVERSION_ID", "GOOGLE_ADS_PURCHASE_LABEL"):
                os.environ.pop(name, None)

        browser.close()
    server.should_exit = True
    print(f"\nscreenshots in {OUT}/varsh-*.png")
    print("FAILED: " + "; ".join(failures) if failures
          else "all Varsh Darpan browser checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
