"""The book-cover mockups: one HTML document per product per language, rendered to an image.

WHY OUR OWN TEXT LAYER AND NOT AN AI IMAGE. The proprietor's decision of 5 December is explicit, and
it is a correct technical call: image models garble Devanagari. They break conjuncts, drop matras and
invent letterforms, and a cover that misspells जीवन दर्पण is worse than no cover - it is the product's
name, on the thing that sells it. So the TITLE IS TEXT, set in the repository's own
NotoSansDevanagari (already bundled for the PDF, OFL, credited in docs/CREDITS.md), laid out by a
browser engine that does real shaping. He may supply background art later; it goes BEHIND this layer
and the title stays ours.

WHY HTML AND NOT SVG. Both render; HTML gets correct complex-script shaping from the same engine the
site is tested in, and the 3D look is a few CSS transforms rather than hand-computed paths. The
output is a flat image either way, so nothing about the page depends on this choice.

WHAT THIS MODULE DOES NOT DO: it does not render. It returns HTML, so the generator script can shoot
it with Playwright (already a dependency) and the tests can assert on the markup - the title, the
script, the language attribute - without a browser.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from app.payments import catalogue

ROOT = Path(__file__).resolve().parents[2]
FONT_DIR = ROOT / "app" / "pdf" / "fonts"

#: The covers the shop needs, in the order the homepage band shows them. A cover for something
#: nobody can buy is a promise, so a product joins this tuple when it can be fulfilled - Varsh
#: Darpan on 8 December 2026, the day its book generated end to end in all three languages.
COVER_PRODUCTS = (catalogue.VARSH_DARPAN, catalogue.DETAILED_REPORT, catalogue.SIMPLE_REPORT)

#: Width x height in CSS pixels, at 1x. A book, not a square: 3:4 is close enough to a printed
#: hardback that the mockup reads as one, and it is the ratio the homepage cards reserve space for.
WIDTH, HEIGHT = 420, 560

#: Brand tokens, copied deliberately rather than read from the stylesheet: this image is rendered
#: once by a script, and a cover that silently changed colour because a CSS variable moved would be
#: a cover that no longer matches the printed PDF it depicts. tests/test_book_covers.py pins them to
#: the stylesheet, so a real palette change fails loudly here instead of drifting.
PRIMARY = "#241B54"     # Deep Indigo
ACCENT = "#E0A526"      # Celestial Gold
SAFFRON = "#D2691E"

#: What goes under the title, per product and language. Short: it is a cover, not a blurb.
SUBTITLES = {
    catalogue.DETAILED_REPORT: {
        "en": "Full birth-chart reading",
        "hi": "संपूर्ण कुंडली विश्लेषण",
        "mr": "संपूर्ण कुंडली विश्लेषण",
    },
    catalogue.VARSH_DARPAN: {
        # NOT "kundali" in any tree. The cover and the running head both called this a birth-chart
        # book until a real render was read, which is the error that made the product look like a
        # relabelled copy of another one. It is a year: say year.
        "en": "Your year ahead, month by month",
        "hi": "आपका साल, महीने दर महीने",
        "mr": "तुमचे वर्ष, महिन्या-महिन्याने",
    },
    catalogue.SIMPLE_REPORT: {
        "en": "Your chart, read briefly",
        "hi": "आपकी कुंडली, संक्षेप में",
        "mr": "तुमची कुंडली, थोडक्यात",
    },
}

#: The line at the foot of the cover. Named because it is the one claim on the artwork, and it is
#: the same claim the pages make.
FOOT = {"en": "Swiss Ephemeris - Lahiri ayanamsa",
        "hi": "स्विस एफेमेरिस - लाहिरी अयनांश",
        "mr": "स्विस एफेमेरिस - लाहिरी अयनांश"}


@lru_cache(maxsize=8)
def _embedded(name: str) -> str:
    """One font file as a base64 data: URI."""
    import base64

    data = base64.b64encode((FONT_DIR / name).read_bytes()).decode("ascii")
    return f"data:font/ttf;base64,{data}"


def _font_face() -> str:
    """@font-face rules with the fonts EMBEDDED, which is not an optimisation but the only thing
    that works.

    The first version pointed at the files by file:// URI and every Devanagari glyph came out as a
    tofu box. A page created with set_content has an opaque origin, fonts are fetched under CORS
    rules, and an opaque origin cannot read file://. Latin still looked fine - it fell back to a
    system sans - so the render SUCCEEDED, wrote six files, reported no error, and produced covers
    whose titles were rows of empty rectangles. There is no system Devanagari font on this machine
    for the text to fall back to (`fc-list` finds none), which is what made it visible at all.

    Data URIs have no origin to be refused. ~1.7 MB of base64 in a document that is rendered once by
    a build script and never served is the right price for a title that is certainly shaped.
    """
    return f"""
    @font-face {{ font-family: 'Cover'; src: url('{_embedded("NotoSans-Regular.ttf")}') format('truetype'); font-weight: 400; }}
    @font-face {{ font-family: 'Cover'; src: url('{_embedded("NotoSans-Bold.ttf")}') format('truetype'); font-weight: 700; }}
    @font-face {{ font-family: 'CoverDev'; src: url('{_embedded("NotoSansDevanagari-Regular.ttf")}') format('truetype'); font-weight: 400; }}
    @font-face {{ font-family: 'CoverDev'; src: url('{_embedded("NotoSansDevanagari-Bold.ttf")}') format('truetype'); font-weight: 700; }}
    """


def title_for(product: str, lang: str) -> str:
    """The product's shop name in the reader's script - the whole reason the title is a text layer."""
    return catalogue.product_name(product, lang)


def cover_html(product: str, lang: str) -> str:
    """One complete document, sized exactly WIDTH x HEIGHT, ready to be shot."""
    title = title_for(product, lang)
    subtitle = SUBTITLES[product][lang]
    foot = FOOT[lang]
    return f"""<!DOCTYPE html>
<html lang="{lang}"><head><meta charset="utf-8">
<title>{title}</title>
<style>
  {_font_face()}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{ width: {WIDTH}px; height: {HEIGHT}px; background: transparent; }}
  /* The 3D book: a cover, a spine shaded darker, and one soft shadow. No perspective transform -
     a rotated cover makes Devanagari matras blur at this size, and the point of the whole approach
     is that the title is crisp. The spine does the "this is a book" work instead. */
  .book {{ position: relative; width: {WIDTH}px; height: {HEIGHT}px;
           font-family: 'CoverDev', 'Cover', sans-serif; }}
  .cover {{ position: absolute; inset: 0 0 0 22px; border-radius: 4px 10px 10px 4px;
            background: linear-gradient(145deg, {PRIMARY} 0%, #332663 55%, {PRIMARY} 100%);
            box-shadow: 14px 18px 36px rgba(0,0,0,.38), inset 0 0 0 1px rgba(224,165,38,.30);
            padding: 54px 40px 34px 34px; color: #fff; display: flex; flex-direction: column; }}
  .spine {{ position: absolute; left: 0; top: 0; bottom: 0; width: 26px; border-radius: 4px 0 0 4px;
            background: linear-gradient(90deg, #140F30 0%, #1C1543 62%, rgba(255,255,255,.10) 100%); }}
  .rule {{ width: 58px; height: 3px; background: {ACCENT}; margin: 0 0 22px; }}
  .title {{ font-weight: 700; font-size: 46px; line-height: 1.16; letter-spacing: .005em;
            /* Devanagari needs the headline room that Latin does not: matras sit above the line and
               a tight line-height clips them. 1.16 was measured against जीवन दर्पण, not guessed. */ }}
  .sub {{ margin-top: 14px; font-size: 20px; line-height: 1.35; color: rgba(255,255,255,.80); font-weight: 400; }}
  .mandala {{ position: absolute; right: -30px; bottom: 96px; width: 220px; height: 220px;
              border: 2px solid rgba(224,165,38,.28); border-radius: 50%; }}
  .mandala::after {{ content: ''; position: absolute; inset: 26px; border: 1px solid rgba(224,165,38,.20);
                     border-radius: 50%; }}
  .foot {{ margin-top: auto; font-size: 15px; color: {ACCENT}; font-weight: 400; }}
  .brand {{ margin-top: 8px; font-size: 14px; color: rgba(255,255,255,.62);
            font-family: 'Cover', sans-serif; letter-spacing: .06em; text-transform: uppercase; }}
</style></head>
<body>
  <div class="book">
    <div class="cover">
      <div class="rule"></div>
      <div class="title">{title}</div>
      <div class="sub">{subtitle}</div>
      <div class="mandala"></div>
      <div class="foot">{foot}</div>
      <div class="brand">RashiKundli</div>
    </div>
    <div class="spine"></div>
  </div>
</body></html>
"""


def image_path(product: str, lang: str, suffix: str = "webp") -> Path:
    """Where the rendered cover lives. Served from /static, so the name is part of the URL."""
    return ROOT / "app" / "static" / "img" / "covers" / f"{product}-{lang}.{suffix}"


def image_url(product: str, lang: str, suffix: str = "webp") -> str:
    return f"/static/img/covers/{product}-{lang}.{suffix}"
