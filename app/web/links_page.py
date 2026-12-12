"""/links - the one URL that goes in an Instagram bio, a YouTube description or a DM.

OUTSIDE THE URL REGISTRY AND noindex, the same treatment app/web/muhurta_routes.py gives a young
page, and for a different reason: this is not a page to be found, it is a page to be pasted. It has no
content of its own that a search engine should rank, and five outbound buttons is exactly the shape
Google calls a doorway. The product pages behind it are the ones that should rank.

ONE HINDI PAGE, not three. A bio has room for one link, and the audience these channels speak to reads
Hindi. The buttons point at each destination's Hindi page where it has one.

THE BUTTONS COME FROM config/links.json so their URLs change without touching code. Each entry gives
either `page` - a key in i18n.PAGES, which is the better form because the button then follows that page
if its URL changes, and because a typo fails the tests instead of a customer - or `href`, a literal
path for anything outside the registry. LINKS_CONFIG points at a copy outside the repository for a
change without a deploy.

WHERE THE SALE CAME FROM. The page takes ?src=ig, ?src=yt, ?src=dm or any short tag, and app/analytics
already turns that into a source on the dashboard (`_SHORT_SOURCES`), in the same row as a referred
visit from the same platform. The tag is then CARRIED ONTO EVERY BUTTON as utm_source, so the arrival
at the product page and the order that follows carry it too. Without that second step the dashboard
would know which platform reached /links and nothing about which platform paid.
"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from urllib.parse import urlencode

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app import analytics
from app.payments import catalogue
from app.web import i18n, product_strip
from app.web.routes import page_context, respond

log = logging.getLogger(__name__)
router = APIRouter()

PATH = "/links"
LANG = "hi"

#: The campaign every click from this page carries, so the dashboard can separate a bio-link sale from
#: an organic one arriving at the same page.
CAMPAIGN = "links"

DEFAULT_CONFIG = Path(__file__).resolve().parents[2] / "config" / "links.json"

#: How many buttons the page will render. Not a style rule: a bio link is read on a phone, and the
#: whole point is that every destination is reachable without scrolling.
MAX_BUTTONS = 6


def config_path() -> Path:
    return Path(os.getenv("LINKS_CONFIG") or DEFAULT_CONFIG)


def load_buttons(path: Path | None = None) -> list[dict]:
    """The buttons as configured, with every href resolved. Raises if the file cannot be trusted.

    LOUD RATHER THAN EMPTY. A page that silently drops a button whose page key was mistyped is a page
    that quietly stops selling one product, and nothing on the dashboard says so - the button is simply
    never clicked. So a bad entry raises here, where the tests and the first page load both see it.
    """
    source = path or config_path()
    raw = json.loads(source.read_text(encoding="utf-8"))
    entries = raw.get("buttons")
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{source}: no buttons configured")
    if len(entries) > MAX_BUTTONS:
        raise ValueError(f"{source}: {len(entries)} buttons, more than {MAX_BUTTONS} fits on a phone")

    seen: set[str] = set()
    buttons = []
    for index, entry in enumerate(entries):
        where = f"{source}: button {index + 1}"
        key, href = entry.get("page"), entry.get("href")
        if bool(key) == bool(href):
            raise ValueError(f"{where}: give exactly one of `page` or `href`, not both and not neither")
        if not entry.get("id"):
            raise ValueError(f"{where}: needs an `id`, which is what the click is recorded as")
        if entry["id"] in seen:
            raise ValueError(f"{where}: duplicate id {entry['id']!r}")
        seen.add(entry["id"])
        if not entry.get("label"):
            raise ValueError(f"{where}: needs a `label`")
        if key:
            if key not in i18n.PAGES:
                raise ValueError(f"{where}: {key!r} is not a page in i18n.PAGES")
            resolved = i18n.url_for(key, LANG, **(entry.get("params") or {}))
        else:
            if not str(href).startswith("/"):
                raise ValueError(f"{where}: href {href!r} must be a path on this site, starting with /")
            resolved = str(href)
        buttons.append({"id": entry["id"], "label": entry["label"],
                        "note": _fill_soon(_fill_note(entry.get("note", ""), entry.get("product"), where),
                                          entry.get("product"), where),
                        "emoji": entry.get("emoji", ""), "href": resolved})
    return buttons


def _fill_note(note: str, product: str | None, where: str) -> str:
    """Put the catalogue's price into a button note that asks for one with `{price}`.

    WHY A PLACEHOLDER AND NOT A NUMBER. This config carried the literal "\u20b9299" for the Jeevan
    Darpan button, and once the shop strip below it started reading the catalogue, the same page had
    two prices for one product from two sources - and the typed one is the one that goes stale
    silently, because nothing fails when a price changes. A button that names its `product` and
    writes `{price}` in its note gets the live number instead, and a note that asks for a price with
    no product to read it from is a configuration error rather than a blank.
    """
    if "{price}" not in note:
        return note
    if not product:
        raise ValueError(f"{where}: the note asks for {{price}} but the button names no `product`")
    if catalogue.item(product) is None:
        raise ValueError(f"{where}: {product!r} is not something the catalogue can price")
    return note.replace("{price}", f"\u20b9{catalogue.price_inr(product)}")


def _fill_soon(note: str, product: str | None, where: str) -> str:
    """Resolve `{soon}` - " \u00b7 \u091c\u0932\u094d\u0926 \u0906 \u0930\u0939\u093e \u0939\u0948" while the product cannot be bought, and nothing once it can.

    THE PHRASE WAS TYPED INTO THE CONFIG. The Varsh Darpan button read "... \u00b7 \u091c\u0932\u094d\u0926 \u0906 \u0930\u0939\u093e \u0939\u0948", and on
    launch morning it would have gone on saying so directly above a card that had correctly dropped
    its own badge - the page looks fine either way, and it reads as "not yet" to every visitor the
    ads are paying for. The same failure as the typed price: a fact about the shop, written where
    nothing can keep it true. The separator belongs to the placeholder so that removing the phrase
    does not leave a dangling middot.
    """
    if "{soon}" not in note:
        return note
    if not product:
        raise ValueError(f"{where}: the note asks for {{soon}} but the button names no `product`")
    if catalogue.item(product) is None:
        raise ValueError(f"{where}: {product!r} is not a product the catalogue knows")
    waiting = catalogue.sellable(product) is None
    return note.replace("{soon}", f" \u00b7 {COPY['coming_soon']}" if waiting else "")


def source_of(request: Request) -> str:
    """The short tag this visit arrived with, cleaned, or "" when there is none.

    Read through `analytics.classify_source` rather than off the query string, so that the tag on the
    button is the same string the dashboard will group by. Reading it twice, two ways, is how the two
    numbers come to disagree.
    """
    source, _campaign = analytics.classify_source(None, request.url.query)
    return "" if source in ("direct", "internal", "other") else source


def with_source(href: str, source: str, button_id: str) -> str:
    """One button's href, carrying where the visit came from.

    `utm_source` and `utm_campaign` because that is what app/analytics already reads and what the
    dashboard already groups by; `utm_content` carries which button, so "the bio link works" can be
    told from "the bio link's third button works".
    """
    if not source:
        return href
    joiner = "&" if "?" in href else "?"
    return href + joiner + urlencode({"utm_source": source, "utm_campaign": CAMPAIGN,
                                      "utm_content": button_id})


#: THE SHOP STRIP under the buttons, in the proprietor's order.
#:
#: NEITHER NAME NOR PRICE IS WRITTEN HERE. Both are read from the catalogue at render time, so a
#: repricing or a rename moves this page in the same breath as the product page - which is the whole
#: reason the home band (app/web/product_strip.py) is built the same way. A number typed here would
#: be a second place for a price to be wrong in, and a price that disagrees with the page the button
#: opens is worse than no price at all.
MATCHING = "matching-report"
JEEVANPATH = "jeevanpath-lifetime"

PRODUCT_ORDER = (catalogue.VARSH_DARPAN, catalogue.DETAILED_REPORT, catalogue.SIMPLE_REPORT,
                 MATCHING, JEEVANPATH)

#: Which page each card opens. The three books take the home band's own map, so a URL move is made
#: once and both pages follow it; the two this strip adds are declared here.
PAGE_KEY = {**product_strip.PAGE_KEY, MATCHING: "matching", JEEVANPATH: "jeevanpath"}

#: One line per card: what you get, not what it is. The catalogue has no such line - the home band
#: takes its blurb from the rashifal UI strings, which are written for a page that has room for a
#: cover and a paragraph, and this page has neither.
NOTES = {
    catalogue.VARSH_DARPAN: "\u0906\u0928\u0947 \u0935\u093e\u0932\u0947 \u0938\u093e\u0932 \u0915\u093e \u092e\u0939\u0940\u0928\u093e-\u0926\u0930-\u092e\u0939\u0940\u0928\u093e \u0932\u0947\u0916\u093e-\u091c\u094b\u0916\u093e",
    catalogue.DETAILED_REPORT: "\u092a\u0942\u0930\u0940 \u0915\u0941\u0902\u0921\u0932\u0940 \u0915\u0940 \u0935\u093f\u0938\u094d\u0924\u0943\u0924 \u0930\u093f\u092a\u094b\u0930\u094d\u091f",
    catalogue.SIMPLE_REPORT: "\u0906\u092a\u0915\u0940 \u0915\u0941\u0902\u0921\u0932\u0940 \u0915\u093e \u0938\u0902\u0915\u094d\u0937\u093f\u092a\u094d\u0924 \u092a\u0930\u093f\u091a\u092f",
    MATCHING: "\u0926\u094b \u0915\u0941\u0902\u0921\u0932\u093f\u092f\u094b\u0902 \u0915\u093e \u0917\u0941\u0923 \u092e\u093f\u0932\u093e\u0928",
    JEEVANPATH: "\u090f\u0915 \u092c\u093e\u0930 \u0915\u0940 \u092a\u0942\u0930\u0940 \u091c\u0940\u0935\u0928 \u0930\u093f\u092a\u094b\u0930\u094d\u091f",
}

#: Names the catalogue has no Devanagari form for. `product_name` falls back to the Latin name, and a
#: Latin product name on a Hindi page is the thing SHOP_NAMES_BY_LANG exists to prevent - but adding
#: one there renames the product on its covers and invoices too, which is a wider change than a strip
#: on one page should make. So the override lives here and only this page uses it.
NAME_OVERRIDE = {MATCHING: "\u0935\u093f\u0935\u093e\u0939 \u092e\u093f\u0932\u093e\u0928"}

EMOJI = {catalogue.VARSH_DARPAN: "\U0001f4d6", catalogue.DETAILED_REPORT: "\U0001f4d5",
         catalogue.SIMPLE_REPORT: "\U0001f4c4", MATCHING: "\U0001f49e", JEEVANPATH: "\U0001f31f"}


def product_cards(source: str, lang: str = LANG) -> list[dict]:
    """The shop strip, in order, with every number read from the catalogue.

    A card is shown for a product that is PRICED but not yet sellable - Varsh Darpan today - with a
    "coming soon" badge and its button still pointing at the page, because that page is where
    somebody who arrived from a bio link is meant to read about it. A product the catalogue cannot
    price at all gets no card: that is how Jeevanpath stays hidden until it exists, flag or no flag.
    """
    from app.payments import offers as offers_table
    from app.web import site

    live = offers_table.live()
    cards = []
    for product in PRODUCT_ORDER:
        if product == JEEVANPATH and not site.LINKS_JEEVANPATH:
            continue
        page_key = PAGE_KEY.get(product)
        if not page_key or page_key not in i18n.PAGES:
            continue
        entry = catalogue.item(product)
        if entry is None:
            continue
        listed = catalogue.list_price_inr(product)
        # THE SAME TEST THE HOME BAND USES: a struck-through price only where an offer is actually
        # running and actually below list. Without the second half a product whose "offer" equals its
        # list price would show the same number twice, one of them crossed out.
        on_offer = bool(live.get(product) and listed and listed > entry.price_inr)
        cards.append({
            "product": product,
            "name": NAME_OVERRIDE.get(product) or catalogue.product_name(product, lang),
            "note": NOTES.get(product, ""),
            "emoji": EMOJI.get(product, ""),
            "price_inr": entry.price_inr,
            "was_inr": listed if on_offer else None,
            # Priced, has a page, cannot be bought yet.
            "coming_soon": catalogue.sellable(product) is None,
            "href": with_source(i18n.url_for(page_key, lang), source, f"product-{product}"),
        })
    return cards


def _gst_note() -> str:
    """What the product pages say about GST, in this page's language."""
    from app.web import pages

    return str(pages.ui(LANG).get("gst_note", ""))


def _page():
    def links_page(request: Request) -> HTMLResponse:
        source = source_of(request)
        buttons = [dict(button, href=with_source(button["href"], source, button["id"]))
                   for button in load_buttons()]
        context = page_context(None, LANG, path=PATH)
        context.update(
            buttons=buttons,
            products=product_cards(source),
            # THE SAME SENTENCE THE PRODUCT PAGES PRINT, resolved by app.web.pages.ui from the live
            # GST setting rather than written out here. If the shop ever moves off inclusive pricing
            # this line changes with it, instead of this page going on claiming the old arrangement.
            gst_note=_gst_note(),
            copy=COPY,
            source=source,
            robots="noindex, nofollow",
            title=COPY["title"],
            description=COPY["description"],
        )
        return respond(request, "links.html", context)

    return links_page


COPY = {
    "title": "RashiKundli — सब कुछ एक जगह",
    "description": "कुंडली, राशिफल और ज्योतिषी से बात — सब एक पेज पर।",
    "h1": "RashiKundli",
    "lede": "जो चाहिए, उस पर टैप कीजिए।",
    "shop_heading": "हमारी रिपोर्ट्स",
    "coming_soon": "जल्द आ रहा है",
    # The sign, not the word: the price block is read at a glance beside a number.
    "rupee": "₹",
    # NO GUARANTEE WORDING ANYWHERE ON THIS PAGE, which is the proprietor's standing rule and also the
    # only honest line to take: a reading is traditional guidance, and a bio link is the last place to
    # promise an outcome.
    "foot": "पारंपरिक ज्योतिष के आधार पर मार्गदर्शन। कोई दावा या वादा नहीं।",
    "free_note": "मुफ़्त कुंडली और राशिफल के लिए किसी भुगतान की ज़रूरत नहीं।",
}


router.add_api_route(PATH, _page(), methods=["GET"], include_in_schema=False)
