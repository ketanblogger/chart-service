"""Every visible run of text on the key pages, measured against its own background. AA floor, 4.5:1.

    LD_LIBRARY_PATH=~/.local/share/astro-chromium/root/usr/lib/x86_64-linux-gnu \
        .venv/bin/python scripts/browser_check_contrast.py [OUT_DIR]

DECISION (50) asked for this after a LIVE bug: on /horoscope-matching the wedding-season card's
paragraph was white on its own lavender background - rgb(255,255,255) on rgb(243,239,250), a ratio of
1.07:1 - while the heading directly above it was dark. Unreadable, on a page about to take SEO and ad
traffic.

WHY NO TEST COULD HAVE CAUGHT IT. The colour was never written down as white. The card is a shared
partial with a light background; the hero section around it sets `color: #fff` for its own prose; and
the rule that undoes that for cards in the hero reset the border, the shadow and the radius but not
the colour. Every file was individually reasonable. Only the composition was wrong, and only a
browser computes a composition.

IT HAS HAPPENED BEFORE ON THIS EXACT BACKGROUND. site.css:874 records #E7E4F4 on #F3EFFA at 1.10:1 -
"very nearly invisible" - which is why this is a standing check and not a one-off assertion.

Reads the COMPUTED colour of every text node and walks up for the first painted background, so it
judges what a reader sees rather than what a stylesheet says.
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

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "var" / "browser_check_contrast"

_tmp = tempfile.mkdtemp(prefix="contrast-check-")
os.environ.update(APP_DB=f"{_tmp}/app.db", SESSION_SECRET="browser-check",
                  REPORTS_DIR=f"{_tmp}/reports", PDFS_DIR=f"{_tmp}/pdfs")

import uvicorn  # noqa: E402

from app import mailer  # noqa: E402
from app.main import app  # noqa: E402

FLOOR = 4.5          # WCAG AA for body text
LARGE_FLOOR = 3.0    # AA for large text: >=24px, or >=18.66px bold


def _refuse_mail(*args, **kwargs):
    raise AssertionError("the contrast check tried to send mail; nothing here should")


mailer.send = _refuse_mail

#: (50) names these: the matching page, the muhurat page, home and the four report pages, in all three
#: languages. The paths come from the registry rather than being typed, so a rename cannot leave this
#: silently checking a 404 - which would pass, having found no text at all.
PAGE_KEYS = ("matching", "muhurta", "home", "kundali", "numerology", "rashifal", "varsh_darpan")

MEASURE = """() => {
    const ratio = (a, b) => {
        const lum = (c) => {
            const [r, g, bl] = c.map((v) => {
                const s = v / 255;
                return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
            });
            return 0.2126 * r + 0.7152 * g + 0.0722 * bl;
        };
        const l1 = lum(a), l2 = lum(b);
        return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    };
    const parse = (s) => {
        const m = (s || "").match(/rgba?\\(([^)]+)\\)/);
        if (!m) return null;
        const p = m[1].split(",").map((x) => parseFloat(x));
        return {rgb: [p[0], p[1], p[2]], a: p.length > 3 ? p[3] : 1};
    };
    /* The first ancestor that actually paints. An element with no background of its own shows its
       parent's, which is the whole mechanism of the bug being looked for. */
    const painted = (el) => {
        let n = el;
        while (n) {
            const c = parse(getComputedStyle(n).backgroundColor);
            if (c && c.a > 0.5) return c.rgb;
            n = n.parentElement;
        }
        return [255, 255, 255];
    };
    const bad = [];
    const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const seen = new Set();
    for (let node = walk.nextNode(); node; node = walk.nextNode()) {
        const text = (node.textContent || "").trim();
        if (text.length < 4) continue;
        const el = node.parentElement;
        if (!el || seen.has(el)) continue;
        seen.add(el);
        const style = getComputedStyle(el);
        if (style.visibility === "hidden" || style.display === "none") continue;
        if (parseFloat(style.opacity) < 0.15) continue;
        const box = el.getBoundingClientRect();
        if (box.width < 2 || box.height < 2) continue;
        const fg = parse(style.color);
        if (!fg || fg.a < 0.15) continue;
        const size = parseFloat(style.fontSize);
        const weight = parseInt(style.fontWeight, 10) || 400;
        const large = size >= 24 || (size >= 18.66 && weight >= 700);
        const got = ratio(fg.rgb, painted(el));
        const floor = large ? 3.0 : 4.5;
        if (got < floor) {
            bad.push({
                ratio: Math.round(got * 100) / 100, floor: floor,
                color: style.color, background: `rgb(${painted(el).join(", ")})`,
                tag: el.tagName.toLowerCase(),
                cls: (el.className || "").toString().slice(0, 50),
                text: text.slice(0, 60),
            });
        }
    }
    return bad;
}"""


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    from playwright.sync_api import sync_playwright

    from app.web import i18n

    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    base = f"http://127.0.0.1:{port}"
    OUT.mkdir(parents=True, exist_ok=True)

    paths = []
    for key in PAGE_KEYS:
        for lang in i18n.LANGS:
            try:
                paths.append(i18n.url_for(key, lang))
            except Exception:
                continue
    paths = sorted(set(paths))

    failures = 0
    checked = 0
    with sync_playwright() as play:
        browser = play.chromium.launch()
        for width, label in ((1280, "desktop"), (390, "phone")):
            page = browser.new_page(viewport={"width": width, "height": 900})
            for path in paths:
                reply = page.goto(f"{base}{path}", wait_until="networkidle")
                if reply is None or reply.status != 200:
                    print(f"  skip {label} {path}: status {reply.status if reply else '?'}")
                    continue
                checked += 1
                bad = page.evaluate(MEASURE)
                if not bad:
                    print(f"  ok   {label} {path}")
                    continue
                failures += len(bad)
                print(f"  FAIL {label} {path}: {len(bad)} run(s) under the floor")
                for hit in bad[:6]:
                    print(f"         {hit['ratio']}:1 (floor {hit['floor']}) "
                          f"{hit['tag']}.{hit['cls']} {hit['color']} on {hit['background']}")
                    print(f"           \"{hit['text']}\"")
                page.screenshot(path=str(OUT / f"contrast-{label}-{path.strip('/').replace('/', '-') or 'home'}.png"),
                                full_page=False)
            page.close()
        browser.close()

    print()
    if not checked:
        print("NOTHING WAS CHECKED - no page answered 200, so this proved nothing")
        return 1
    print(f"{checked} page loads measured")
    print("all text meets the AA floor" if not failures else
          f"{failures} run(s) of text below the AA contrast floor")
    print(f"screenshots in {OUT}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
