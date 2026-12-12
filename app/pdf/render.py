"""Report JSON (docs/API.md, "Paid AI reports") -> print-ready HTML for the book. No browser needed here.

The pieces: app/pdf/book.py builds the parts and chapters, app/pdf/blocks.py builds what is inside them,
app/pdf/cover.py draws the cover ornaments, templates/report.html + print.css lay the pages out.

Two sources, never mixed:
- charts, graha / dasha / koota / dosha tables come from `report["data"]` (engine output);
- prose comes from the AI - plain text, escaped by Jinja autoescape, never trusted as HTML.

Page size: A5 portrait by default (`PDF_PAGE_SIZE=a4` for A4). A5 is the booklet format this product is
print-and-bind for: it is what a print shop folds 2-up out of A4, and it is the one that stays readable on
a phone, which is how most buyers will actually read a Rs 249 book.

Table of contents: `render_report_html(..., toc_pages=None)` lays the TOC out with fixed-width placeholders;
`heading_ids()` then gives the ids of every heading in the finished HTML, in document order, which
app/pdf/browser.py zips against the outline of the first-pass PDF and hands back as `toc_pages` for the
second pass. Filling in real digits cannot reflow the book, so the numbers stay true.
"""

import os
import re
from functools import lru_cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from app.ai.prompts import DISCLAIMERS

from . import cover as cover_art
from .blocks import accuracy_block, birth_rows, key_facts, trust_block
from .book import Anchors, build_parts, build_toc
from .labels import LANGS, Labels, strip_english_gloss
from .qr import svg as _qr_svg

PDF_DIR = Path(__file__).resolve().parent
FONTS_DIR = PDF_DIR / "fonts"
TEMPLATE_VERSION = 4  # bump when the look changes; it is part of the PDF cache file name

# name -> (@page size, top, side, bottom margin). Generous margins: this is a book, not a form.
# print.css carries the printable height of one page (--page-box = paper height - top - bottom); keep both in step.
PAGE_SIZES = {
    "a5": ("A5 portrait", "14mm", "13mm", "16mm"),
    "a4": ("A4 portrait", "20mm", "18mm", "22mm"),
}
PAPER_WIDTH_MM = {"a5": 148, "a4": 210}
_BODY_SIZE = re.compile(r'<body class="size-([a-z0-9]+)"')
DEFAULT_PAGE_SIZE = "a5"

# Symbols an author might type that the bundled Noto fonts do not contain. Left alone, Chromium would take
# them from whatever system font has them (or print tofu on a bare server), so swap them for covered ones.
_SYMBOLS = str.maketrans({
    "\u2192": "\u2013", "\u2190": "\u2013", "\u2194": "\u2013", "\u21d2": "\u2013", "\u2794": "\u2013", "\u279c": "\u2013",
    "\u2713": "", "\u2714": "", "\u25cf": "\u2022", "\u25aa": "\u2022", "\u25a0": "\u2022", "\u25c6": "\u2022",
    "\u2605": "*", "\u2606": "*", "\u2726": "*", "\u2248": "~", "\u2264": "<=", "\u2265": ">=",
    "\ufe0f": "",
})

_HEADING_ID = re.compile(r"<h[1-6]\b[^>]*\bid=\"([^\"]+)\"", re.I)
_HEADING_ANY = re.compile(r"<h[1-6]\b", re.I)


def _finalizer(lang: str):
    """The `finalize` hook for one language. It runs on every value a template prints, before autoescaping.

    Two cleanups live here rather than at each of the twenty points where AI text enters a book: a symbol
    the bundled fonts have no glyph for, and - in a Hindi or Marathi book only - the bracketed English
    gloss a writer sometimes leaves after a sign, graha or nakshatra name (labels.strip_english_gloss).
    A heading and its contents-page entry are printed from the same value, so both are cleaned identically
    and the two cannot drift apart."""
    def finalize(value):
        if not isinstance(value, str) or isinstance(value, Markup):
            return value
        return strip_english_gloss(value.translate(_SYMBOLS), lang)

    return finalize


@lru_cache(maxsize=len(LANGS))
def _env_for(lang: str) -> Environment:
    return Environment(loader=FileSystemLoader(PDF_DIR / "templates"), autoescape=select_autoescape(["html"]),
                       trim_blocks=True, lstrip_blocks=True, finalize=_finalizer(lang))


def env(lang: str = "en") -> Environment:
    """The Jinja environment both documents are rendered through - autoescaping, and `_finalizer(lang)` on
    every value printed. app/pdf/basic.py renders the free chart sheet through this same function, so a
    symbol we have no glyph for cannot slip into one document by being rendered through another.
    One environment per language, and the language is normalised before the cache is reached so that an
    unexpected one cannot evict the three real ones."""
    return _env_for(lang if lang in LANGS else "en")

MAX_NAME_LENGTH = 60      # what a customer may put on the cover
MAX_HEADER_LENGTH = 32    # what fits beside "Kundali Report" in the running head of every page


# Name particles that are lower case ON PURPOSE. Without these "van der Berg" comes back "Van Der Berg".
_NAME_PARTICLES = frozenset({"van", "von", "der", "den", "de", "del", "della", "di", "da", "dos", "du",
                             "la", "le", "bin", "ibn", "al", "e", "y", "of", "the"})


def _capitalise(word: str) -> str:
    """First letter, plus the letter after an apostrophe or a hyphen: O'Brien, Jean-Paul, Al-Hassan."""
    letters = list(word)
    capitalise_next = True
    for index, ch in enumerate(letters):
        if capitalise_next and ch.isalpha():
            letters[index] = ch.upper()
            capitalise_next = False
        elif ch in "'\u2019-":
            capitalise_next = True
    return "".join(letters)


def display_case(text: str) -> str:
    """Capitalise the words a customer typed in all lower case, and touch nothing else.

    Customers type their own name into a form and many type it lower case; it was then printed that way
    on the cover of a Rs 249 book. `str.title()` cannot be used: it destroys the names that were typed
    correctly, turning McDonald into Mcdonald and O'Brien into O'Brien only by luck. So a word is
    capitalised ONLY if it has no upper-case letter of its own - a word that carries any capital is
    already deliberate and is left exactly as it came.

    Devanagari has no case, so this is a no-op for Hindi and Marathi names by construction.
    """
    words = text.split(" ")
    out = []
    for position, word in enumerate(words):
        # Must START with a letter. Hunting for the first letter anywhere in the word made
        # "<b>x</b>..." come back "<B>x</b>..." - harmless, because the escaping is untouched, but it
        # means the function was reaching into things that are not names. A hostile-name test caught it.
        if not word or not word[0].isalpha() or any(ch.isupper() for ch in word):
            out.append(word)
        elif position and word.lower() in _NAME_PARTICLES:
            out.append(word)          # never the first word: "De Souza" as a surname still capitalises
        else:
            out.append(_capitalise(word))
    return " ".join(out)


def clean_name(name: str | None) -> str:
    """A customer's name for the cover: printable text only, one line, bounded length, display case."""
    if not name:
        return ""
    text = " ".join("".join(ch for ch in str(name) if ch.isprintable()).split())
    return display_case(text[:MAX_NAME_LENGTH].strip())


def running_head(name: str, title: str) -> str:
    """The left half of the running head. The name comes from a query parameter, so it is already stripped
    of anything unprintable by `clean_name`; here it is also kept SHORT, because the running head shares one
    line with "Kundali Report" on the right and a 60-character name (or a 60-character Devanagari one, which
    is wider) would run into it. `css_string` escapes whatever is left."""
    text = (name or title or "").strip()
    return text if len(text) <= MAX_HEADER_LENGTH else text[:MAX_HEADER_LENGTH - 1].rstrip() + "\u2026"


def css_string(text: str) -> str:
    """A CSS string literal (used for the @page margin boxes). Escapes everything that could end the
    string or the <style>."""
    out = []
    for ch in text:
        if ch in '"\\<>&\'' or ord(ch) < 0x20:
            out.append(f"\\{ord(ch):x} ")
        else:
            out.append(ch)
    return '"' + "".join(out) + '"'


def page_size_name(page_size: str | None = None) -> str:
    name = (page_size or os.getenv("PDF_PAGE_SIZE") or DEFAULT_PAGE_SIZE).strip().lower()
    return name if name in PAGE_SIZES else DEFAULT_PAGE_SIZE


def heading_ids(html: str) -> list[str]:
    """The id of every heading in a rendered document, in document order - the list Chromium's PDF outline
    is zipped against. A heading without an id would silently shift that zip, so it is an error here."""
    ids = _HEADING_ID.findall(html)
    total = len(_HEADING_ANY.findall(html))
    if total != len(ids):
        raise ValueError(f"{total - len(ids)} of {total} headings have no id: the book template must give every one")
    return ids


def content_width_px(html: str) -> int:
    """How wide one printed page's content box is, in CSS pixels, for the size class this document carries.

    The browser lays the book out in a viewport of exactly this width (app/pdf/browser.py), which is what
    Chromium itself does when it prints - so anything that sticks out can be found and reported instead of
    silently shrinking the whole document."""
    match = _BODY_SIZE.search(html)
    size = match.group(1) if match and match.group(1) in PAGE_SIZES else DEFAULT_PAGE_SIZE
    side = float(PAGE_SIZES[size][2].removesuffix("mm"))
    return round((PAPER_WIDTH_MM[size] - 2 * side) / 25.4 * 96)


def page_css(L: Labels, page_size: str, running: str, *, title: str | None = None) -> Markup:
    """The @page rules: size, margins and the margin boxes (running head, page number, footer).

    Chromium supports @page margin boxes and named pages, so the cover carries no furniture, the contents
    page carries its own head, and every other page gets the running head and the page number.

    `title` is the right half of the running head, and defaults to the book's. The free chart sheet
    (app/pdf/basic.py) passes its own, so a reader never has a page that says "Kundali Report" on a
    document that is not one."""
    size, top, side, bottom = PAGE_SIZES[page_size]
    fonts = '"Report Devanagari", "Report Sans"'
    head = f"font-family: {fonts}; font-size: 7.5pt; color: #6a6f7d; letter-spacing: .02em;"
    return Markup(f"""
@page {{
  size: {size};
  margin: {top} {side} {bottom};
  @top-left {{ content: {css_string(running)}; {head} vertical-align: bottom; padding-bottom: 3mm; }}
  @top-right {{ content: {css_string(title or L["running_title"])}; {head} vertical-align: bottom; padding-bottom: 3mm; }}
  @bottom-left {{ content: {css_string(L["site_name"])}; {head} vertical-align: top; padding-top: 3.5mm; }}
  @bottom-right {{ content: {css_string(L["page"] + " ")} counter(page) {css_string(" " + L["of"] + " ")} counter(pages);
                   {head} vertical-align: top; padding-top: 3.5mm; white-space: nowrap; }}
}}
@page cover {{
  @top-left {{ content: ""; }} @top-right {{ content: ""; }}
  @bottom-left {{ content: ""; }} @bottom-right {{ content: ""; }}
}}
@page contents {{
  @top-left {{ content: {css_string(L["contents"])}; {head} vertical-align: bottom; padding-bottom: 3mm; }}
}}
""")


def _same_words(left: str, right: str) -> bool:
    """Two labels that differ only in spacing or case name the same thing.

    Devanagari compounds are written both ways - "अंक ज्योतिष" and "अंकज्योतिष" are one word with
    one space of disagreement - so a comparison that only strips case would still print both.
    """
    squash = lambda text: "".join((text or "").split()).casefold()  # noqa: E731
    return bool(squash(left)) and squash(left) == squash(right)


def _cover_title(L: Labels, report: dict) -> str:
    """The title under the product name, or "" when it would only repeat it."""
    product_name = L.product(report.get("product", ""), report.get("product_name", ""))
    written = (report.get("title") or "").strip()
    if not written or _same_words(written, product_name):
        return ""
    return written


def _cover(L: Labels, report: dict, people: list[dict], names: dict) -> dict:
    """The front cover: brand, title, who it is for, the three facts that identify the chart, ornaments."""
    data = report.get("data") or {}
    chart = data.get("chart") or {}
    facts = key_facts(L, chart)["items"] if chart else []
    meta = report.get("meta") or {}
    return {
        # The muhurta report is not a birth-chart book and interprets nothing, so it says neither on its
        # cover. One `if`, because every other product's cover is right as it is.
        "site": L["site_name"],
        "tagline": L[_COVER_TAGLINES.get(report.get("product"), "cover_tagline")],
        "note": L[_COVER_NOTES.get(report.get("product"), "cover_note")],
        # ONE NAME ON THE COVER, not two. The product name and the model's own title printed one
        # under the other, and on the first real numerology report they were two SPELLINGS of the
        # same words - "अंक ज्योतिष अहवाल" over "अंकज्योतिष अहवाल" - which reads as a mistake
        # because it is one. If the written title is only the product's name again, it is dropped.
        "title": _cover_title(L, report),
        "product_name": L.product(report.get("product", ""), report.get("product_name", "")),
        "prepared_for": L["prepared_for"], "name": names.get("self") or names.get("boy") or "",
        "people": people, "facts": [(label, value) for label, value, _ in facts],
        "report_date": f"{L['report_date']}: {L.date(meta.get('as_of'))}",
        "rosette": Markup(cover_art.rosette(200)), "divider": Markup(cover_art.divider()),
        "corner": Markup(cover_art.corner()),
    }


def _ask_page(L, lang: str, product: str | None = None) -> dict:
    """The closing invitation: where a reader takes the questions the book did not answer.

    THE URL IS ABSOLUTE AND THE QR CARRIES THE SAME ONE. People print these books and hand them to
    family, so a path like /hi/ai-jyotish is useless on paper; and a QR pointing somewhere other than
    the printed line is the kind of difference nobody notices until it is a support ticket. Both come
    from this one string.

    TODAY IT IS THE ASTROLOGER'S OWN PAGE, not a per-order link. The signed per-order token that
    opens the chat with this chart already loaded is the next piece of work; printing the page from
    day one means the book does not change when that lands - only what this URL is.
    """
    from app.web import i18n, site

    url = f"{site.base_url()}{i18n.url_for('consultation', lang)}"
    # A NUMEROLOGY REPORT IS NOT A CHART, and this page must not invite questions "about your kundli"
    # on arithmetic over a name and a date. Keyed on the product exactly as trust_block is - the
    # same guard that caught six earlier pieces of chart boilerplate caught this one too.
    numerology = product == "numerology-report"
    heading = L["ask_heading_numerology"] if numerology else L["ask_heading"]
    return {"heading": heading, "line": L["ask_line"], "scan": L["ask_scan"],
            "url": url, "qr": _qr_svg(url)}


def build_view(report: dict, *, names: dict | None = None, chart_script: str | None = None,
               page_size: str | None = None, toc_pages: dict[str, int] | None = None) -> dict:
    """Everything the template needs. names: {"self" | "boy" | "girl": str}. chart_script: "en" | "deva".
    toc_pages: heading anchor -> printed page number (second pass), or None (first pass)."""
    lang = report.get("language") if report.get("language") in LANGS else "en"
    L = Labels(lang)
    product, data = report.get("product", ""), report.get("data") or {}
    names = {key: clean_name(value) for key, value in (names or {}).items()}
    script = chart_script if chart_script in ("en", "deva") else ("en" if lang == "en" else "deva")
    size = page_size_name(page_size)

    people: list[dict] = []
    calc_meta = None
    if "matching" in data:
        for who in ("boy", "girl"):
            chart = data[f"{who}_chart"]
            calc_meta = calc_meta or chart.get("meta")
            nak = chart["janma_nakshatra"]
            people.append({"title": f"{L[who]}{': ' + names[who] if names.get(who) else ''}",
                           "rows": birth_rows(L, chart.get("input") or {}) + [
                (L["lagna"], L.sign(chart["lagna"]["sign"])), (L["rashi"], L.sign(chart["moon_rashi"])),
                (L["nakshatra"], f"{L.nakshatra(nak)}, {L['pada']} {nak.get('pada', '')}")]})
    elif "chart" in data:
        calc_meta = data["chart"].get("meta")
        people.append({"title": "", "rows": birth_rows(L, data["chart"].get("input") or {})})

    # The front-matter page, between the cover and the contents: what this report is, in one
    # paragraph, and how it was made. The trust rules want the trust box on
    # "the cover or first page", and the cover is full - so it opens the first page the reader reads
    # through, ahead of the contents rather than buried behind forty chapters of them. The engine's
    # accuracy caveats sit with it: they are facts about the whole report, not about one chapter.
    single = data.get("chart") if isinstance(data.get("chart"), dict) else None
    front = {"trust": trust_block(L, ai=True, product=report.get("product")),
             "caveats": accuracy_block(L, single) if single else None}

    anchors = Anchors()
    cover = _cover(L, report, people, names)
    cover["anchor"] = anchors.next()  # the cover title is the first heading in the document
    contents_anchor = anchors.next()
    parts = build_parts(report, L, script, names, anchors)
    ask = _ask_page(L, lang, report.get("product"))
    ask["anchor"] = anchors.next()
    closing = {"anchor": anchors.next(), "heading": L["disclaimer"]}

    ayanamsa = ((calc_meta or {}).get("ayanamsa") or {}).get("degrees")
    running = running_head(cover["name"], cover["title"])
    return {
        "lang": lang, "L": L.t, "page_size": size,
        "product_name": cover["product_name"], "title": cover["title"],
        "summary": (report.get("summary") or "").strip(),
        "cover": cover, "contents_anchor": contents_anchor, "closing": closing, "front": front,
        "ask": ask,
        "toc": build_toc(L, parts, toc_pages, closing=closing, ask=ask), "parts": parts,
        # The muhurta report prints in ONE pass - the two-pass render is the paid book's path and must not
        # be given a bound - so it has no true page numbers to put in a contents page, and at nine pages it
        # does not need one.
        "show_contents": report.get("product") != "muhurta-report",
        "report_id": report.get("id", ""),
        "disclaimer": (report.get("disclaimer") or "").strip() or DISCLAIMERS[lang],  # never print a report without it
        # THE LAST PAGE NAMED THE AYANAMSA AND THE HOUSE SYSTEM on a numerology report. It uses
        # neither: no chart is cast, so there is no zodiac, no ayanamsa and no Rahu/Ketu convention
        # to state. Saying otherwise is not boilerplate, it is a false account of the method.
        "calc_note": (L["numerology_calc_note"] if report.get("product") == "numerology-report"
                      else L["calc_note"].format(
                          ayanamsa=f"{ayanamsa:.4f}°" if isinstance(ayanamsa, (int, float)) else "")),
        # The right-hand running head names the PRODUCT, so a muhurta report must not carry "Kundali
        # Report" across every page of a date table.
        # THE SAME RULE, AND NUMEROLOGY WAS THE CASE IT MISSED: a numerology report carried
        # "Kundali Report" across every page of a document that casts no kundali. Found in a sample
        # page being prepared as a sales image, which is the worst place to find it and the best.
        "page_css": page_css(L, size, running,
                             title=_running_title(L, report.get("product"))),
        "divider": Markup(cover_art.divider()),
    }


#: Products whose cover must not call the document a birth-chart book. One mapping rather than a
#: chain of conditionals, because this is the third thing to be keyed on the product and the first
#: two were each fixed on their own while numerology stayed wrong in all of them.
_COVER_TAGLINES = {"muhurta-report": "muhurta_cover_tagline",
                   "numerology-report": "numerology_cover_tagline",
                   "varsh-darpan-2027": "varsh_cover_tagline"}
#: ...and the line under it. Same table shape, because this is the fifth thing keyed on the product
#: and the first four were each fixed on their own.
_COVER_NOTES = {"muhurta-report": "muhurta_cover_note",
                "numerology-report": "numerology_cover_note"}


def _running_title(L, product: str | None) -> str | None:
    """The right-hand running head when the product is not a kundali. None keeps the default."""
    if product == "muhurta-report":
        return L["muhurta_running_title"]
    if product == "numerology-report":
        return L["numerology_running_title"]
    if product == "varsh-darpan-2027":
        return L["varsh_running_title"]
    return None


def render_report_html(report: dict, *, names: dict | None = None, chart_script: str | None = None,
                       page_size: str | None = None, toc_pages: dict[str, int] | None = None) -> str:
    """The complete HTML document. Fonts are referenced as `fonts/<file>.ttf`, relative to the document URL
    (app/pdf/browser.py serves them from FONTS_DIR)."""
    view = build_view(report, names=names, chart_script=chart_script, page_size=page_size, toc_pages=toc_pages)
    css = Markup((PDF_DIR / "templates" / "print.css").read_text(encoding="utf-8"))
    return env(view["lang"]).get_template("report.html").render(css=css, **view)
