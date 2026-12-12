"""The offers band: what is for sale, at what price, with its cover - for the home page.

THE PROPRIETOR'S AUDIT, 5 December 2026: "home: hero is technical (Swiss Ephemeris lines) with no
paid product, price or offer visible". Somebody landing on this site could read the whole first
screen without learning that anything is sold. This builds the band that fixes it: one card per
product, each with its book cover, what is inside it in one line, the price, the list price when an
offer is running, and the offer's name and last day.

ORDER: the decision puts Varsh Darpan 2027 first while it is peak season, then Jeevan Darpan, then
Kundli Darshan, then the AI astrologer. VARSH DARPAN IS NOT BUILT YET - it is the next piece of work
- and a card for something nobody can buy is a promise, not a shop. So the order is declared here in
full and the band renders the products that are actually sellable; when Varsh Darpan exists it takes
its place at the front with no further change.

THE BUTTON GOES WHERE A PURCHASE CAN FINISH. A report is written from one birth chart, so a "Buy
now" on the home page would open a payment with no chart behind it. Each card links to that
product's own page, where the buy box, the samples and the form are - the same reasoning as the
report page's own button, and the card says what the next step is rather than implying a checkout.
"""

from __future__ import annotations

from app.payments import catalogue
from app.web import book_cover, i18n

#: The order the band shows, including what is not built yet. A product with no catalogue entry, no
#: price or no page is skipped - see the module docstring.
BAND_ORDER = (
    "varsh-darpan-2027",            # Rs 299 against a Rs 799 list; not built yet (decisions 2 and 6)
    catalogue.DETAILED_REPORT,      # Jeevan Darpan
    catalogue.SIMPLE_REPORT,        # Kundli Darshan
)

#: Which page each product's card points at, per the URL registry.
PAGE_KEY = {catalogue.DETAILED_REPORT: "kundli-report", catalogue.SIMPLE_REPORT: "kundali",
            # Added the day the sales page existed. Until then this product had no page to point at
            # and the band skipped its card - which was correct, and would have gone on being correct
            # and silent after the page shipped.
            catalogue.VARSH_DARPAN: "varsh-darpan"}


def cards(lang: str) -> list[dict]:
    """One dict per sellable product in BAND_ORDER, ready for the template."""
    from app.payments import offers as offers_table
    from app.rashifal import i18n as words
    from app.web.pages import content, fill

    from app.web.kundli_report_page import _shape

    texts = content(lang).UI
    live = offers_table.live()
    # THE CHAPTER COUNT IS ASKED OF THE BOOK, never typed into copy - the same rule the report page
    # follows. If the book gains a chapter, the home page says so in the same commit.
    parts, chapters = _shape()
    out = []
    for product in BAND_ORDER:
        entry = catalogue.sellable(product)
        page_key = PAGE_KEY.get(product)
        if entry is None or page_key is None:
            continue  # priced but not generable yet, or has no page: not a card
        listed = catalogue.list_price_inr(product)
        offer = live.get(product)
        on_offer = bool(offer and listed and listed > entry.price_inr)
        card = {
            "product": product,
            "name": catalogue.product_name(product, lang),
            "blurb": fill(texts.get(f"band_{product}", ""), chapters=chapters, parts=parts),
            "price_text": fill(texts["price_amount"], amount=entry.price_inr),
            "href": i18n.url_for(page_key, lang),
            "cover_webp": book_cover.image_url(product, lang, "webp"),
            "cover_png": book_cover.image_url(product, lang, "png"),
            # The cover already carries the name in the reader's script, so the alt text says what
            # the image IS rather than repeating the heading next to it to a screen reader.
            "cover_alt": fill(texts["band_cover_alt"], name=catalogue.product_name(product, lang)),
            "offer_line": None, "was_text": None,
        }
        if on_offer:
            card["offer_line"] = fill(texts["offer_badge"], offer_name=offer.name,
                                      offer_ends=words.format_date(offer.ends, lang))
            card["was_text"] = fill(texts["offer_was"], list_price_inr=listed)
        out.append(card)
    return out


def nav_items(lang: str) -> list[dict]:
    """[{name, price_text, href}] for the header's Reports menu.

    THE SAME SOURCE AS THE BAND, deliberately. The audit asked for "a Reports menu listing the 5
    products with prices", and a menu with its own copy of the price list is a second place for a
    price to be wrong in - which is the whole failure this week's work is about. It is cards()
    without the parts a menu has no room for.
    """
    return [{"name": card["name"], "price_text": card["price_text"], "href": card["href"],
             "on_offer": bool(card["offer_line"])} for card in cards(lang)]
