"""Real-browser check of /links: the bio-link page and the shop strip under its buttons.

    LD_LIBRARY_PATH=~/.local/share/astro-chromium/root/usr/lib/x86_64-linux-gnu \\
        .venv/bin/python scripts/browser_check_links.py [OUT_DIR]

WHAT ONLY A BROWSER CAN ANSWER HERE. The tests assert the markup and the hrefs; none of them can say
whether a card is on screen, whether the price block collides with the name on a narrow phone, or
whether the page still weighs what this page is supposed to weigh.

  1. ORDER ON SCREEN, not in the file. The instruction is links first, then products. A test can
     check document order; only a browser can say the shop is actually BELOW the buttons once the
     stylesheet has had its say.
  2. THE PAGE IS LEAN ON PURPOSE. It is opened from an in-app browser on mobile data, often as the
     first thing anybody sees of this site. So this counts the requests the page actually makes and
     refuses any image: the strip is built from emoji and text for exactly that reason, and a cover
     per card would be four more requests for decoration.
  3. A PRICE THAT WRAPS is a price that is misread. At 390px the name, the one-line note and the
     price block share a row.

NO PAYMENT AND NO KEYS. Nothing here opens a checkout; the cards link to product pages and this run
only follows them as far as rendering /links itself. The database is a throwaway temp file.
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

_tmp = tempfile.mkdtemp(prefix="links-check-")
os.environ.update(APP_DB=f"{_tmp}/app.db", SESSION_SECRET="browser-check",
                  REPORTS_DIR=f"{_tmp}/reports", PDFS_DIR=f"{_tmp}/pdfs")

import uvicorn  # noqa: E402

from app.main import app  # noqa: E402
from app.web import links_page  # noqa: E402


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

    expected = links_page.product_cards("")
    with sync_playwright() as p:
        browser = p.chromium.launch()

        for label, size in (("390", {"width": 390, "height": 844}),
                            ("desktop", {"width": 1280, "height": 900})):
            print(f"[/links at {label}]")
            context = browser.new_context(viewport=size, has_touch=(label == "390"))
            page = context.new_page()
            errors: list[str] = []
            requests: list[str] = []
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda r: requests.append(r.url))

            page.goto(f"{base}/links?src=ig")
            page.wait_for_load_state("networkidle")

            check(not errors, f"{label}: no console errors ({errors[:2]})")

            # ---- the strip is there, and reads ------------------------------------------------
            heading = page.locator("#shop-h")
            check(heading.is_visible(), f"{label}: the shop heading is on screen")
            check(links_page.COPY["shop_heading"] in (heading.inner_text() or ""),
                  f"{label}: the heading is the proprietor's words")
            gst = page.locator(".shop .gst")
            check(gst.is_visible() and "जीएसटी" in (gst.inner_text() or ""),
                  f"{label}: the GST line the product pages print is on screen")

            cards = page.locator("a.card")
            check(cards.count() == len(expected),
                  f"{label}: {len(expected)} cards on screen (got {cards.count()})")

            # ---- links first, then products ---------------------------------------------------
            nav_box = page.locator("nav").bounding_box() or {}
            shop_box = page.locator(".shop").bounding_box() or {}
            check(shop_box.get("y", 0) > nav_box.get("y", 0) + nav_box.get("height", 0) - 1,
                  f"{label}: the shop sits BELOW the links, on screen and not only in the markup")

            # ---- every card: visible, tappable, inside the viewport, price not wrapped ---------
            for i in range(cards.count()):
                card = cards.nth(i)
                name = (card.locator(".label").inner_text() or "").strip()
                box = card.bounding_box() or {}
                check(box.get("height", 0) >= 44,
                      f"{label}: {name} is a real tap target ({round(box.get('height', 0))}px)")
                check(box.get("x", -1) >= 0
                      and box.get("x", 0) + box.get("width", 0) <= size["width"] + 1,
                      f"{label}: {name} is inside the viewport")
                price = card.locator(".price .now")
                check(price.is_visible() and price.inner_text().strip().startswith("₹"),
                      f"{label}: {name} shows a price ({price.inner_text().strip()!r})")
                price_box = price.bounding_box() or {}
                check(price_box.get("height", 99) < box.get("height", 0),
                      f"{label}: {name}'s price does not wrap onto its own line")

            # ---- the one that cannot be bought yet ---------------------------------------------
            soon = page.locator(".soon")
            waiting = [c for c in expected if c["coming_soon"]]
            check(soon.count() == len(waiting),
                  f"{label}: {len(waiting)}'coming soon' badge(s) (got {soon.count()})")
            if waiting:
                check(soon.first.is_visible(), f"{label}: the badge is on screen, not just in the DOM")

            # ---- where the sale came from ------------------------------------------------------
            hrefs = [cards.nth(i).get_attribute("href") or "" for i in range(cards.count())]
            check(all("utm_source=instagram" in h for h in hrefs),
                  f"{label}: every card carries ?src= onward as utm_source")
            check(all("utm_content=product-" in h for h in hrefs),
                  f"{label}: every card says WHICH card it was")

            # ---- no sideways scroll -------------------------------------------------------------
            width = page.evaluate("() => document.documentElement.scrollWidth")
            check(width <= size["width"], f"{label}: no sideways scroll (scrollWidth {width})")

            # ---- the page is still the lean page it is meant to be ------------------------------
            images = [u for u in requests
                      if u.rsplit("?", 1)[0].lower().endswith(
                          (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif"))]
            check(not images, f"{label}: no images requested ({images[:2]})")
            check(len(requests) <= 3,
                  f"{label}: the whole page is {len(requests)} request(s)")

            page.screenshot(path=str(OUT / f"links-{label}.png"), full_page=True)
            context.close()

        browser.close()

    server.should_exit = True
    if failures:
        print(f"\nFAILED: {len(failures)} - screenshots in {OUT}")
        return 1
    print(f"\nall /links browser checks passed - screenshots in {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
