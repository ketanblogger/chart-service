#!/usr/bin/env python
"""Render the book covers to WebP (and a PNG fallback), once, into app/static/img/covers.

RUN WHEN THE DESIGN OR A NAME CHANGES, not per request: these are six flat images for a landing
page, and rendering them in a browser engine on request would put Playwright in the serving path of
the homepage. They are committed, because they are our own artwork (app/web/book_cover.py) and the
repository is the thing that gets deployed.

    .venv/bin/python scripts/build_book_covers.py            # all products, all languages
    .venv/bin/python scripts/build_book_covers.py --check    # verify what is committed is current

--check IS THE POINT OF THE SHA FILE. A cover is generated from the product's shop name, so renaming
a product silently leaves last week's title on the homepage. The check recomputes each cover's HTML,
compares its hash with covers.sha256 and fails if they differ, so tests/test_book_covers.py can fail
the suite instead of the proprietor finding an old name on his own shop.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.web import book_cover  # noqa: E402
from app.web.i18n import LANGS  # noqa: E402

SHA_FILE = book_cover.ROOT / "app" / "static" / "img" / "covers" / "covers.sha256"


def _targets() -> list[tuple[str, str]]:
    return [(product, lang) for product in book_cover.COVER_PRODUCTS for lang in LANGS]


def _digest(product: str, lang: str) -> str:
    return hashlib.sha256(book_cover.cover_html(product, lang).encode("utf-8")).hexdigest()


def expected_shas() -> dict[str, str]:
    return {f"{product}-{lang}": _digest(product, lang) for product, lang in _targets()}


def recorded_shas() -> dict[str, str]:
    if not SHA_FILE.exists():
        return {}
    out = {}
    for line in SHA_FILE.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            sha, _, name = line.partition("  ")
            out[name.strip()] = sha.strip()
    return out


def check() -> int:
    expected, recorded = expected_shas(), recorded_shas()
    problems = []
    for name, sha in expected.items():
        if recorded.get(name) != sha:
            problems.append(f"{name}: the design or the name changed since the image was rendered")
        for suffix in ("webp", "png"):
            product, _, lang = name.rpartition("-")
            if not book_cover.image_path(product, lang, suffix).exists():
                problems.append(f"{name}.{suffix}: missing")
    for name in recorded:
        if name not in expected:
            problems.append(f"{name}: an image is recorded for something no longer in COVER_PRODUCTS")
    if problems:
        print("book covers are out of date:")
        for problem in problems:
            print(f"  - {problem}")
        print("run: .venv/bin/python scripts/build_book_covers.py")
        return 1
    print(f"{len(expected)} covers are current")
    return 0


def build() -> int:
    from playwright.sync_api import sync_playwright

    out_dir = book_cover.image_path("x", "en").parent
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    with sync_playwright() as play:
        browser = play.chromium.launch()
        # 2x, then no resize: a cover shown at 210px wide on a card has to stay sharp on a phone,
        # and downscaling in the browser beats downscaling here.
        page = browser.new_page(viewport={"width": book_cover.WIDTH, "height": book_cover.HEIGHT},
                                device_scale_factor=2)
        for product, lang in _targets():
            html = book_cover.cover_html(product, lang)
            page.set_content(html, wait_until="load")
            # The fonts are loaded from file:// and the shot must not race them - an unshaped
            # Devanagari title is exactly the failure this whole approach exists to avoid.
            # AWAIT the font promise, and then prove the glyphs are real. `document.fonts.ready`
            # evaluated without awaiting returns a pending promise and shoots anyway; and even
            # awaited, a font that failed to load leaves the text in a fallback that renders
            # Devanagari as boxes - which is how six covers of empty rectangles were written with no
            # error at all. document.fonts.check() is the assertion that the right family is usable.
            page.evaluate("async () => { await document.fonts.ready; }")
            ok = page.evaluate("() => document.fonts.check('700 46px CoverDev')")
            if not ok:
                raise SystemExit(f"{product}-{lang}: the Devanagari font did not load - "
                                 "the title would have rendered as boxes")
            png = book_cover.image_path(product, lang, "png")
            page.screenshot(path=str(png), omit_background=True)
            from PIL import Image

            with Image.open(png) as image:
                image.save(book_cover.image_path(product, lang, "webp"), "WEBP", quality=88, method=6)
            written.append(f"{product}-{lang}")
            print(f"  {product}-{lang}: {png.stat().st_size // 1024} KB png")
        browser.close()
    lines = ["# sha256 of the HTML each committed cover was rendered from. scripts/build_book_covers.py",
             "# --check compares these, so a renamed product cannot leave an old title on the homepage."]
    lines += [f"{sha}  {name}" for name, sha in sorted(expected_shas().items())]
    SHA_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(written)} covers written to {out_dir}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the committed images are current")
    args = parser.parse_args()
    return check() if args.check else build()


if __name__ == "__main__":
    raise SystemExit(main())
