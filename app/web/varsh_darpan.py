"""The Varsh Darpan 2027 sales page, in the three trees - and the 301 from the bio-link URL.

WHY THE KEYWORD SLUGS ARE THE PAGE AND THE BRAND URL IS THE REDIRECT. "varshphal" is what a Hindi or
Marathi reader types for an annual reading; "Varsh Darpan" is what this shop calls its edition of one,
and nobody searches for a name they have not met. /varsh-darpan-2027 was the holding page - noindex and
outside the URL registry, deliberately, so that a page with no product on it could not rank for the
term the real page would need - which means there is no ranking to lose by turning it into a 301. The
bio link keeps working and the keyword URL is the one that earns.

THERE IS NO BUY BUTTON ON THIS PAGE, and that is not an oversight. A single-chart report is bought at
the chart RESULT, where the buyer has already seen their own lagna and dasha dates; the sales pages on
this site carry no birth form at all. app/web/kundli_report_page.py records the reasoning: a buy button
that cannot complete is worse than a link to the free tool. So the call to action sends the reader to
the free kundli, and `pages.PURCHASE_OPTIONS` puts Varsh Darpan beside the other two tiers when its
staging flag opens.

EVERY NUMBER ON THE PAGE IS ASKED FOR, NOT TYPED:

  price / list price   `catalogue` - what the till will actually charge today
  windows              measured across several synthetic charts, as a RANGE, because the count depends
                       on the chart (ten to twelve) and a single number would be wrong for most readers
  pages                PAGE_COUNTS below, measured per language from a real Chromium render
  ready                `wait_quote`, the same function the order page answers with
  chapters             app.ai.products, so a chapter renamed in the product cannot leave a stale list
"""
from __future__ import annotations

import datetime as dt
import functools

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from app.payments import catalogue, wait_quote
from app.web import i18n
from app.web.varsh_darpan_copy import CHAPTER_KEYS, COPY

router = APIRouter()

PAGE_KEY = "varsh-darpan"
PRODUCT_SLUG = catalogue.VARSH_DARPAN

#: EVERY URL THIS PAGE HAS EVER ANSWERED ON, and where each one goes now. Decisions (55) to (58) renamed
#: the product to "Varshphal 2027" and moved it from a hyphenated slug to a nested one, so that
#: /varshphal can become a permanent hub and /varshphal/2028 can sit beside /varshphal/2027 later.
#:
#: THE DECISION NAMED ONE OLD URL AND THERE WERE FOUR. /varsh-darpan-2027 is the bio-link URL it
#: remembered; the other three are the slugs this page was actually serving an hour ago -
#: /2027-horoscope-report in English and the two hyphenated Devanagari ones. Dropping those three would
#: have thrown away the only URLs with any history, which is the opposite of the point of renaming.
#:
#: The bio-link URL keeps its Hindi destination. That was a deliberate choice when it was written - the
#: people who have that link are Hindi and Marathi readers - and a rename is no reason to start sending
#: them to the English page.
# THE PATHS THEMSELVES LIVE IN THE REGISTRY, not here. tests/test_no_hardcoded_paths.py
# allows i18n.py and nothing else to spell a URL, and it caught these the moment they were
# written - rightly: a redirect map is URL configuration, which is exactly what that module is
# for. The reasoning for each one is kept with them there.
LEGACY_PATHS = i18n.VARSH_DARPAN_LEGACY_PATHS
HUB_PATHS = i18n.VARSH_DARPAN_HUB_PATHS

#: MEASURED PER LANGUAGE, NOT ESTIMATED AND NOT SHARED. `scripts/pdf_sample.py` on a real generated
#: book for the reference chart, 8 December 2026 - no fallback fonts in any of them, contents page
#: numbers all correct in all of them:
#:
#:     en  21 pages      hi  19 pages      mr  19 pages
#:
#: IT WAS ONE NUMBER AND THE NUMBER WAS ENGLISH'S. The English book was the only one that existed
#: when this was written, so 20 went on all three pages - and the Hindi and Marathi pages then
#: promised a buyer two pages more than the book has. Devanagari sets more text in the same space,
#: which is the same reason the Marathi copy counts fewer words for the same content.
#:
#: The count moves a little with the number of windows, which is why the copy says "expect" rather
#: than stating it flat. If the book's shape changes these are wrong, which is what the test is for.
#: Re-measured the same day when the closing "ask about your kundli" page was added: every book
#: gained exactly one sheet, 20/18/18 -> 21/19/19, measured again rather than adjusted by arithmetic.
PAGE_COUNTS = {"en": 21, "hi": 19, "mr": 19}


def page_count(lang: str) -> int:
    return PAGE_COUNTS.get(lang, PAGE_COUNTS["en"])

#: The fallback window range, used only if the engine cannot be asked. Measured across all six
#: reference charts for 2027: ten, eleven or twelve.
WINDOW_RANGE = (10, 12)


@functools.lru_cache(maxsize=1)
def window_range() -> tuple[int, int]:
    """(fewest, most) windows a 2027 chart is cut into, asked of the engine.

    A RANGE AND NOT A NUMBER. The windows are cut by what the sky does - a graha changing sign, a
    retrograde turning direct - so the count depends on the chart. `offer_2027.year_ahead_windows`
    treats its own count as a property of the timeline's shape; for THIS product that is not true, and
    measuring it across several charts is how I found out rather than by reading the code.

    Synthetic births, spread across the year and the country, so nothing about a real person reaches
    the reader. A failure falls back to the measured range rather than breaking a landing page.
    """
    try:
        from app.ai.products import PRODUCTS
        from app.ai.report import Birth, build_data

        counts = []
        for day, hour, lat, lon in ((dt.date(1985, 3, 14), 6, 19.0728, 72.8826),
                                    (dt.date(1972, 9, 2), 14, 28.6139, 77.2090),
                                    (dt.date(1998, 12, 25), 21, 13.0827, 80.2707)):
            birth = Birth(day, dt.time(hour, 30), lat, lon, "Asia/Kolkata", "")
            _, shown = build_data(PRODUCTS[PRODUCT_SLUG], [birth], dt.date(2027, 1, 1), "en")
            found = len(((shown.get("year") or {}).get("windows")) or [])
            if found:
                counts.append(found)
        return (min(counts), max(counts)) if counts else WINDOW_RANGE
    except Exception:                      # noqa: BLE001 - a landing page is not worth a 500
        return WINDOW_RANGE


def _windows_text(lang: str) -> str:
    low, high = window_range()
    if low == high:
        return str(low)
    return {"en": f"{low} to {high}", "hi": f"{low} से {high}", "mr": f"{low} ते {high}"}[lang]


def _fill(lang: str) -> dict:
    """The numbers the copy interpolates. Read per request: an offer starts at midnight."""
    return {"price": catalogue.price_inr(PRODUCT_SLUG),
            "list_price": catalogue._REPORT_PRICES_INR[PRODUCT_SLUG],
            "pages": page_count(lang),
            "windows": _windows_text(lang),
            "ready": wait_quote.wait_for(PRODUCT_SLUG).minutes}


def _words(lang: str) -> dict:
    """Every string with its numbers filled in, except the ones the template walks itself."""
    fill, source = _fill(lang), COPY[lang]
    walked = {"chapters", "faqs", "made_points", "honest_points", "who_for", "who_not_for"}
    return {key: value.format(**fill) for key, value in source.items()
            if key not in walked and isinstance(value, str)}


def context_for(request: Request, lang: str) -> dict:
    from app.web.routes import _json_ld, page_context

    from app.web import seo

    fill, source = _fill(lang), COPY[lang]
    words = _words(lang)
    faqs = tuple((q.format(**fill), a.format(**fill)) for q, a in source["faqs"])
    sellable = catalogue.sellable(PRODUCT_SLUG) is not None

    context = page_context(PAGE_KEY, lang)
    context.update(
        words=words, faqs=faqs, fill=fill,
        # The catalogue's own name, so the page and the receipt agree.
        product_name=catalogue.product_name(PRODUCT_SLUG, lang),
        cover=cover_urls(lang),
        samples=sample_pages(lang),
        price=fill["price"],
        # DECISION (44): ViewContent on this page, with the price it is actually showing. The slug
        # is the catalogue's, so the advertising report and the receipt name the same product.
        ad_view_product=PRODUCT_SLUG,
        ad_view_value=f"{fill['price']}",
        # Struck through only when the list price is really higher than today's charge, so the box can
        # never read "Rs 799 instead of Rs 799" - which is what it did before the catalogue knew a price.
        list_price=fill["list_price"] if fill["list_price"] > fill["price"] else None,
        # ON SALE OR NOT, decided by the catalogue rather than by a date in this file. Before the flag
        # opens the page still sells the idea and sends the reader to the free chart; it simply does not
        # promise that the book can be bought this minute.
        sellable=sellable,
        chapters=[(key, *source["chapters"][key]) for key in CHAPTER_KEYS],
        made_points=tuple(point.format(**fill) for point in source["made_points"]),
        honest_points=source["honest_points"],
        who_for=source["who_for"], who_not_for=source["who_not_for"],
        kundli_href=i18n.url_for("kundali", lang),
        report_href=i18n.url_for("kundli-report", lang),
        support_href=i18n.url_for("support", lang),
        json_ld=_structured_data(lang, faqs, fill),
    )
    return context



def _structured_data(lang: str, faqs, fill) -> list:
    """Breadcrumbs, the FAQs, and Product/Offer - the same three /detailed-kundli-report carries.

    THIS PAGE HAD ONLY THE FAQs, which is the one of the three that cannot bring a shopper. The
    product page for the other book has carried Product/Offer since it launched; this one is about to
    take paid traffic from 11 December and would have arrived with no price, no currency and no
    availability in its markup at all.

    AVAILABILITY FOLLOWS THE STAGING FLAG, and that is not pedantry. Telling a shopping engine
    InStock about something its own buy path refuses is the kind of mismatch Google penalises, and it
    would have been true for every crawl between now and the 10th. PreOrder is what this actually is.

    The price is the catalogue's, so the markup cannot disagree with the till - and priceValidUntil
    is emitted only while an offer is really running, because an Offer with no end date is cached
    until something says otherwise, and the page says the offer ends on 31 January.
    """
    import datetime as dt

    from app.payments import offers as offers_table
    from app.web import seo
    from app.web.routes import _json_ld, page_context

    path = i18n.PAGES[PAGE_KEY][lang]
    words = _words(lang)
    home = page_context(PAGE_KEY, lang).get("ui", {}).get("home", "Home")
    offer = offers_table.offer_for(PRODUCT_SLUG, dt.date.today())
    # THE PRODUCT'S NAME, NOT THE PAGE'S HEADING. The H1 carries a descriptor now - Hindi and
    # Marathi spell this product identically, so the bare name could not be both pages' heading and
    # the two trees had the same H1. A breadcrumb and a Product record want the name, not the
    # heading, so they read it from the catalogue, which is the one place it is written down.
    name = catalogue.product_name(PRODUCT_SLUG, lang)
    blocks = [_json_ld(seo.breadcrumbs([(home, i18n.url_for("home", lang)), (name, path)]))]
    if faqs:
        blocks.append(_json_ld(seo.faq_page(faqs)))
    blocks.append(_json_ld({
        "@context": "https://schema.org", "@type": "Product",
        "name": name, "description": words["meta"],
        "brand": {"@type": "Brand", "name": "RashiKundli"},
        "image": f"https://rashikundli.com{cover_urls(lang)['png']}",
        "offers": {
            "@type": "Offer", "price": str(fill["price"]), "priceCurrency": "INR",
            "availability": ("https://schema.org/InStock"
                             if catalogue.sellable(PRODUCT_SLUG) is not None
                             else "https://schema.org/PreOrder"),
            "url": f"https://rashikundli.com{path}",
            **({"priceValidUntil": offer.ends.isoformat()} if offer else {}),
        },
    }))
    return blocks


def cover_urls(lang: str) -> dict[str, str]:
    """The book's own cover, in the reader's script.

    OURS, NOT AN IMAGE MODEL'S, and not stock art: app/web/book_cover.py sets the title as TEXT in
    the repository's bundled NotoSansDevanagari (OFL, credited in docs/CREDITS.md) and lets a browser
    engine shape it. An image model garbles Devanagari - broken conjuncts, dropped matras - and a
    cover that misspells वर्ष दर्पण is worse than no cover, because that is the product's name on the
    thing that sells it. The repository is public and AGPL, so an owned asset is also the only kind
    that can ship in it.
    """
    from app.web import book_cover

    return {"webp": book_cover.image_url(PRODUCT_SLUG, lang, "webp"),
            "png": book_cover.image_url(PRODUCT_SLUG, lang, "png")}


#: The three pages shown on the sales page, in the order they are shown. Rendered from a REAL book
#: by the real two-pass Chromium pipeline - not a mockup, and not a page drawn to look like one.
#:
#: THE CHART BEHIND THEM IS A SAMPLE AND THE PAGES SAY SO. The running head on every one reads
#: "Sample Chart", because it was rendered with that name rather than a person's: a buyer looking at
#: the sample should not be reading somebody's chart, and nothing identifying is on the page to begin
#: with. They are ENGLISH pages in all three trees for now - the caption says which, rather than the
#: page implying the Hindi book looks like this. (Superseded: see the note below.) Hindi and Marathi samples when those renders are read
#: the same way these were, page by page, which is how the cover's wrong title was found.
#:
#: ALL THREE ARE THEIR OWN LANGUAGE NOW, read page by page the way the English ones were - which is
#: how the page count turned out to be 18 and not 20 in both Devanagari books.
SAMPLE_PAGES = ("contents", "through-the-year", "dates-to-keep")


def sample_pages(lang: str) -> list[dict]:
    """One dict per sample page: both image formats and the caption for it.

    EACH LANGUAGE SHOWS ITS OWN BOOK. They were English for a few hours, with a caption saying so,
    because only the English book had been rendered and read. Showing a Hindi buyer an English page
    is a worse answer than it sounds: the thing they are least sure of is whether the Devanagari is
    any good, and that is exactly what the English sample cannot tell them.

    The page NUMBERS differ by language because the books do - English runs to 20 pages and both
    Devanagari books to 18, so the same chapter sits in a different place.
    """
    captions = COPY[lang]["sample_captions"]
    prefix = PRODUCT_SLUG if lang == "en" else f"{PRODUCT_SLUG}-{lang}"
    return [{"webp": f"/static/img/samples/{prefix}-{name}.webp",
             "png": f"/static/img/samples/{prefix}-{name}.png",
             "caption": captions[name]}
            for name in SAMPLE_PAGES]


def cta(lang: str) -> dict | None:
    """The one-line banner for the 36 per-sign year pages, or None while the product is shut.

    THE SAME SHAPE `offer_2027.cta` returns, deliberately, so a host page places it in its own markup
    and does not have to know which product it is showing. A year page is the most relevant audience
    this site has for a year book - somebody reading what 2027 holds for their rashi - which is why
    the decision asked for these banners rather than for more footer links.

    None WHILE THE FLAG IS SHUT, which is the one thing it must get right. A banner on 36 pages for a
    product that cannot be bought is 36 pages' worth of readers sent to a page that cannot take their
    money. The footer link carries the page until then, which is enough for it to be crawled.
    """
    if catalogue.sellable(PRODUCT_SLUG) is None:
        return None
    words = COPY[lang]
    return {"href": i18n.PAGES[PAGE_KEY][lang],
            "label": catalogue.product_name(PRODUCT_SLUG, lang),
            "line": words["tagline"], "price": catalogue.price_inr(PRODUCT_SLUG)}


def _add(lang: str) -> None:
    path = i18n.PAGES[PAGE_KEY][lang]

    @router.get(path, response_class=HTMLResponse, include_in_schema=False)
    def page(request: Request, _lang: str = lang):
        from app.web.routes import respond

        return respond(request, "varsh_darpan.html", context_for(request, _lang))


for _language in ("en", "hi", "mr"):
    _add(_language)


def _add_legacy(old_path: str, lang: str) -> None:
    @router.get(old_path, include_in_schema=False)
    def legacy(request: Request, _lang: str = lang):
        return RedirectResponse(i18n.PAGES[PAGE_KEY][_lang], status_code=301)


for _old, _lang in LEGACY_PATHS.items():
    _add_legacy(_old, _lang)


def _add_hub(hub_path: str, lang: str) -> None:
    @router.get(hub_path, include_in_schema=False)
    def hub(request: Request, _lang: str = lang):
        return RedirectResponse(i18n.PAGES[PAGE_KEY][_lang], status_code=302)


for _hub, _lang in HUB_PATHS.items():
    _add_hub(_hub, _lang)
