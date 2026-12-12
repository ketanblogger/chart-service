"""The page-config system: ONE structure for every public page in every language.

    copy = pages.get("matching", "hi")        # PageCopy, fully formatted (prices, URLs filled in)
    spec = pages.TOOLS["matching"]            # language-independent wiring: form, API route, renderer, product

Where things live:
  * app/web/i18n.py            - URLs (page key x language -> path). Nothing else spells a path.
  * app/web/content/{en,hi,mr}.py - the words. Each exports `PAGES: dict[page_key, PageCopy]` and `UI: dict[str, str]`
    (template strings: nav, form labels, footer ...). Every language is WRITTEN to its own keyword
    (each tree uses its own search vocabulary: EN "birth chart / horoscope", HI "kundali / rashifal",
    MR "patrika / rashi bhavishya") -
    never a mechanical translation of another language. tests/test_pages_i18n.py checks the three stay in step.
  * this module                - the dataclasses, the wiring (TOOLS) and `get()`, which fills the placeholders.

To add a page: a path in i18n.PAGES, a PageCopy in each content module, and (for a calculator) a TOOLS entry plus a
renderer of the same name in static/js/render.js. No new template, no new route.

Placeholders usable in ANY copy string (so copy can never drift from the charge or from the URL registry):
  {price}            this page's own product price in rupees (tool pages; the pack price on the consultation page)
  {price_kundali_simple} {price_kundali} {price_matching} {price_mangal_dosha} {price_sade_sati}
  {price_pack} {price_premium}          - the two Kundali tiers and the two consultation tiers
  {price_question}                      - what ONE question costs now that the packs are withdrawn
  {gst_rate}         the GST rate as a bare number ("18"). Every {price...} above is the price BEFORE it
  {sun_low_date}     the day the Sun reaches its debilitation degree (10 Libra), computed - "27 October"
  {pack_messages} {free_messages} {site_name}
  {url_home} {url_kundali} {url_matching} {url_mangal_dosha} {url_sade_sati} {url_consultation}
  {url_rashifal_hub} {url_rashifal_weekly} {url_kundli_report}   - paths in the SAME language as the copy
  + whatever the caller passes to get() (the rashifal pages pass {rashi}, {sign}, {latin}, {lord} ...).
Prices come from app.payments.catalogue at call time. A string with an <a> must be a markupsafe.Markup.

Copy rules: constructive framing, no fear, never predict death or serious illness.
"""

import importlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field, fields, is_dataclass, replace
from datetime import datetime, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

from markupsafe import Markup, escape

from app.web import i18n, site


@dataclass(frozen=True)
class Product:
    """Copy of the paid upsell under a free result. Product key and price are not copy: see TOOLS / the catalogue.

    `button` is the label of a page that sells ONE thing. A page that offers tiers (PURCHASE_OPTIONS) labels each of
    its buttons in `extra` instead - `buy_<key>` and its one-line promise `gets_<key>` - and leaves `button` empty."""

    heading: str
    text: str
    button: str = ""
    points: tuple[str, ...] = ()


@dataclass(frozen=True)
class Section:
    """A block of long-form SEO content: an H2 and its body. A str is a paragraph, a list is bullets."""

    heading: str
    blocks: tuple[str | list[str], ...]
    anchor: str | None = None  # id="" of the <section>, for deep links (#by-name)


@dataclass(frozen=True)
class PageCopy:
    """Everything a page says, in one language."""

    nav_label: str
    title: str  # <title> without the site name; unique site-wide
    meta_description: str
    h1: str
    intro: str
    sections: tuple[Section, ...] = ()
    faqs: tuple[tuple[str, str], ...] = ()
    # tool pages + consultation
    form_heading: str = ""
    submit_label: str = ""
    result_heading: str = ""
    card_blurb: str = ""  # this page's card on the home page and in "more tools" lists
    # THE SHARE CARD'S HEADLINE, which is not the SEO title. A <title> is written to be matched
    # against a search; a card is read by somebody deciding whether to tap a link a friend sent, and
    # it has one line to say what they GET. Pages without one fall back to the h1.
    og_title: str = ""
    product: Product | None = None
    extra: Mapping[str, str] = field(default_factory=dict)  # page-specific strings (by-name mode, chat UI, hub labels)


@dataclass(frozen=True)
class RashiBody:
    """The part of a rashi hub page that is genuinely about THAT rashi.

    The rest of `RASHIFAL_RASHI` is one PageCopy per language rendered twelve times with {rashi} / {latin} /
    {deva} / {lord} swapped in, which is right for a title and an intro and quite wrong for a thousand words of
    body: twelve pages of the same essay with one noun changed is duplicate content, and a search engine is
    entitled to read it as doorway pages. So the body lives here instead, keyed by rashi, written once per rashi
    per language out of material that really does differ - the sign lord and where it is strong or weak, the
    element and quality, the nakshatras the sign spans, which houses Saturn has to reach for sade sati, what the
    sign tends to do under its own mahadasha.

    `intro` replaces the shared one; `sections` and `faqs` are the page body. Placeholders still work here."""

    intro: str
    sections: tuple[Section, ...]
    faqs: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class ToolSpec:
    """Language-independent wiring of a calculator page."""

    form: str  # "single" (one person) or "pair" (boy + girl)
    endpoint: str  # JSON API route the form posts to
    renderer: str  # key of the result renderer in static/js/render.js
    product: str  # catalogue product key of the paid upsell (data-product, `product:purchase` detail)


TOOLS: dict[str, ToolSpec] = {
    "kundali": ToolSpec("single", "/api/chart", "kundali", "kundali-report"),
    "matching": ToolSpec("pair", "/api/matching", "matching", "matching-report"),
    "mangal-dosha": ToolSpec("single", "/api/mangal-dosha", "mangalDosha", "mangal-dosha-remedy"),
    "sade-sati": ToolSpec("single", "/api/sade-sati", "sadeSati", "sade-sati-guide"),
    # THE BY-NAME DOOR, and the same argument as "kundli" above. Matching by name already worked -
    # naam akshar to nakshatra to the 36-guna engine - but only as ?mode=name on the matching page,
    # with the canonical unchanged, so none of the eight "kundli milan by name" spellings (about
    # 400,000 searches a month between them) could ever find it. One engine, another door.
    "gun-milan-name": ToolSpec("pair", "/api/matching", "matching", "matching-report"),
    # Same form, same endpoint, same renderer and same upsell as "kundali" - deliberately, because it IS the
    # birth chart. Only the copy differs, for a reader who searched "sidereal" rather than "birth chart".
    "sidereal": ToolSpec("single", "/api/chart", "kundali", "kundali-report"),
    # The same again, for the name most people actually type. "kundli" and "kundali" are 100K-1M a month
    # each; "birth chart" is a fraction of that, and "sidereal birth chart" smaller still. One engine,
    # three doors, each answering the question its visitor asked first.
    "kundli": ToolSpec("single", "/api/chart", "kundali", "kundali-report"),
}
assert tuple(TOOLS) == i18n.TOOL_KEYS + i18n.EXTRA_TOOL_KEYS + i18n.EN_ONLY_TOOL_KEYS

CONSULTATION_ENDPOINT = "/api/consultation/start"
CONSULTATION_PRODUCT = "consultation-basic"  # the entry tier, and the price {price} means on the consultation page

# Pages that sell the same thing at two depths, cheapest first. Every other page sells the single product of its
# TOOLS entry and keeps its one button. Ids are the catalogue's; a tier the catalogue retires stops being offered
# here by itself (`catalogue.sellable`), which is how `consultation-pack` disappeared without a line of page code.
#: The small pack is listed FIRST, which is the whole point of it: somebody at the paywall has just run
#: out after two answers, and the cheapest way to carry on should be the first thing they see rather than
#: something to find underneath Rs 349. `catalogue.sellable()` drops it while MINI_PACK is off, so this
#: list is the same list on a server that has not turned it on.
# VARSH DARPAN IS LISTED HERE BEFORE IT IS SELLABLE, on purpose, and `catalogue.sellable()` is what
# makes that safe: a product whose staging flag is off is dropped from `offered` below, so this list is
# the same list on a server that has not turned it on. Listing it only on launch day would mean the
# flag flip, the price, the Literal and fulfilment all being right and the product still unbuyable,
# because the chart result is the ONLY place a single-chart report can be bought - the sales pages
# carry no birth form, by the deliberate design recorded in kundli_report_page.py. That is the failure
# this project has already shipped once. The population guard in tests/test_payments.py now holds it.
PURCHASE_OPTIONS = {"kundali": ("kundali-report-simple", "kundali-report", "varsh-darpan-2027"),
                    "sidereal": ("kundali-report-simple", "kundali-report", "varsh-darpan-2027"),  # same chart, same tiers
                    "consultation": ("consultation-mini", CONSULTATION_PRODUCT, "consultation-premium"),
                    # A NUMEROLOGY CONSULTATION SELLS QUESTIONS AND NOTHING ELSE. It has no birth
                    # time and no place, so it cannot cast the chart the other tiers' bundled report
                    # reads - and offering one was a 500 on a payment path, not just a wrong promise.
                    # The Rs 199 report is linked from the chat, never bundled into these.
                    # The ids are literals because app.payments is imported inside functions here,
                    # not at module level (it imports app.ai.products, which imports back). A test
                    # holds this tuple to catalogue.NUMEROLOGY_PACKS so the two cannot drift.
                    "consultation-numerology": ("numerology-mini", "numerology-pack")}
# Pages that sell nothing of their own and may offer the full reading when site.RESULT_UPSELL is on.
UPSELL_ONLY_PAGES = ("marriage-timing",)

OPTION_KEYS = {"kundali-report-simple": "simple", "kundali-report": "detailed",
               "consultation-mini": "mini",
               CONSULTATION_PRODUCT: "basic", "consultation-premium": "premium",
               "numerology-mini": "numerology_mini", "numerology-pack": "numerology_pack"}

COPY_KEYS = ("home", *i18n.TOOL_KEYS, *i18n.EXTRA_TOOL_KEYS,
             "consultation", "rashifal-hub", "rashifal-weekly", "rashifal-rashi",
             "rashifal-reading", "rashi-in-english", "sade-sati-rashi",
             "rashifal-year-hub", "rashifal-year", "festival")  # every content module must define exactly these

_PRICE_NAMES = {"kundali-report": "price_kundali", "kundali-report-simple": "price_kundali_simple",
                "matching-report": "price_matching", "mangal-dosha-remedy": "price_mangal_dosha",
                "sade-sati-guide": "price_sade_sati", "numerology-report": "price_numerology",
                CONSULTATION_PRODUCT: "price_pack", "consultation-premium": "price_premium",
                "consultation-mini": "price_mini",
                "numerology-mini": "price_numerology_mini",
                "numerology-pack": "price_numerology_pack"}


def content(lang: str):
    """The content module of a language (app/web/content/<lang>.py)."""
    if lang not in i18n.LANGS:
        raise KeyError(f"unknown language {lang!r}")
    return importlib.import_module(f"app.web.content.{lang}")


def ui(lang: str) -> dict[str, object]:
    """Template strings of a language, placeholders filled.

    Almost every value is a string. `states` is the exception - ((code, name), ...) for the place-of-supply
    dropdown - and it rides here because a template can only read what is in its context, and the context is
    built outside this module. The state names are reference data with a form per language, like i18n.py's
    rashi and graha names, so they are not copy and do not belong in the content modules.

    `gst_note` is resolved here rather than in the templates: the content modules carry one sentence per GST
    mode and exactly one of them is true, so the choice is made once, in the same place that fills {gst_rate},
    instead of in two templates that would then have to agree. The variants are dropped so a template cannot
    print the wrong one by reaching for it by name."""
    from app.payments import gst

    from app.payments import states

    values = common_values(lang)
    texts: dict[str, object] = {key: _fill(text, values) for key, text in content(lang).UI.items()}
    texts["states"] = states.for_language(lang)
    mode = "gst_note_inclusive" if gst.get_settings().inclusive else "gst_note_exclusive"
    texts["gst_note"] = texts.pop(mode)
    texts.pop("gst_note_inclusive", None)
    texts.pop("gst_note_exclusive", None)
    return texts


def prices() -> dict[str, int]:
    from app.payments import catalogue

    return catalogue.prices_inr()


def _gst_rate() -> str:
    """The configured GST rate as it is printed: "18". Read at request time, like the prices."""
    from app.payments import gst

    return gst.get_settings().rate_text


def chat_offer() -> dict[str, int]:
    """{"price_inr", "pack_messages", "free_messages"} of the consultation - from the chat settings, like the 402."""
    from app.ai.config import get_chat_settings
    from app.payments import catalogue

    settings = get_chat_settings()
    pack = catalogue.item(CONSULTATION_PRODUCT)
    return {"price_inr": pack.price_inr, "pack_messages": pack.messages, "free_messages": settings.free_messages}


def product_price(page_key: str) -> int | None:
    if page_key in TOOLS:
        return prices()[TOOLS[page_key].product]
    if page_key == "consultation":
        return chat_offer()["price_inr"]
    return None


def purchase_options(page_key: str) -> list[dict]:
    """[{product, price_inr, key, base_inr, gst_inr, total_inr, gst_rate}] - what this page offers, in the order
    it shows them, priced by the catalogue at request time. `key` is None on a page that sells a single product (its
    label is the Product's own `button`).

    `price_inr` is the LISTED price and stays the number the copy quotes. `base_inr` is the TAXABLE VALUE, and
    the two are only the same number under exclusive pricing - under GST_INCLUSIVE=1 the listed price is the
    total and the base is smaller (₹249 listed -> ₹211.02 taxable). They are published separately because the
    panel that shows "price + GST = total" needs the taxable value, and inferring it from the listed price
    printed "₹249 + ₹37.98 = ₹249" the first time the flag was flipped. The tax figures ride alongside it
    because the buy button has to carry them into static/js/pay.js, which shows the customer what the total is
    made of before Checkout opens - the listed prices are GST-exclusive, so the total is not the advertised
    number and the browser may not derive it (a rate typed into JS is a rate that can disagree with the
    charge). They are amounts, not copy: no page string quotes them."""
    from app.payments import catalogue, gst
    from app.payments import offers as offers_table

    products = PURCHASE_OPTIONS.get(page_key)
    if products is None:
        products = (TOOLS[page_key].product,) if page_key in TOOLS else ()

    # THE FULL CHART READING, OFFERED WHERE INTENT IS HIGHEST, behind site.RESULT_UPSELL and off by
    # default. A reader who has just been told their sade sati runs to 2029 is the most willing
    # reader this site gets, and the only thing on offer at that moment costs Rs 59. The Rs 299
    # reading covers the whole chart, Shani included, so it is a larger answer to the question they
    # already asked rather than a different product wheeled in - and it changes the order count for
    # Rs 10,000 a month from 170 to 34. It is appended, so it renders as the upper tier and the
    # existing product keeps its place as the lite one.
    from app.web import site

    # ONLY A SINGLE-PERSON FORM. The Rs 299 reading is one chart, and the matching form collects
    # two people - so offering it there asks "whose chart?" and hands the payment path a request it
    # cannot build a report from. That is not a hypothetical: the comment above this dictionary
    # records a numerology tier that was a 500 on a payment path for the same reason. Derived from
    # the form rather than a list of page names, so the rule cannot drift from the forms.
    spec = TOOLS.get(page_key)
    if (site.RESULT_UPSELL and spec is not None and spec.form == "single"
            and page_key not in PURCHASE_OPTIONS and "kundali-report" not in products):
        products = (*products, "kundali-report")
    # A PAGE WITH ITS OWN MODULE AND NO TOOLS ENTRY. The marriage timing page is server-rendered
    # from a posted form rather than driven by the tool machinery, so it never reached
    # purchase_offers and sold nothing at the result - the moment a reader has just been shown
    # their supportive periods. One birth, so the "whose chart?" problem that excludes matching
    # does not arise here.
    elif site.RESULT_UPSELL and page_key in UPSELL_ONLY_PAGES:
        products = (*products, "kundali-report")
    offered = []
    for product in products:
        entry = catalogue.sellable(product)
        if entry:
            tax = entry.gst
            # Formatted from PAISE, not from a float division in the template: "293.82" is exact this way,
            # where "%g" of 29382/100 is at the mercy of how the float prints.
            # THE OFFER, CARRIED BESIDE THE PRICE RATHER THAN BAKED INTO IT. `price_inr` is what the
            # customer pays today, which from 5 December 2026 may be an offer price; `list_price_inr`
            # is what it costs with no offer, and it is published only when the two DIFFER - a page
            # must not strike through a number that is also the price being charged.
            offer = offers_table.offer_for(product)
            listed = catalogue.list_price_inr(product)
            on_offer = bool(offer and listed and listed > entry.price_inr)
            offered.append({"product": product, "price_inr": entry.price_inr, "key": OPTION_KEYS.get(product),
                            "base_inr": gst.money(tax.base_paise), "gst_inr": gst.money(tax.gst_paise),
                            "total_inr": gst.money(tax.total_paise), "gst_rate": tax.rate_text,
                            "name": catalogue.product_name(product),
                            "list_price_inr": listed if on_offer else None,
                            "offer_name": offer.name if on_offer else None,
                            "offer_ends": offer.ends if on_offer else None,
                            "compare_inr": catalogue.comparison_inr(product)})
    return offered


def purchase_offers(page_key: str, copy: PageCopy, lang: str = "en") -> list[dict]:
    """purchase_options() with the words each button shows: `buy_<key>` / `gets_<key>` from this language's copy for a
    tier, the Product's single `button` for a page that sells one thing. The copy is already price-filled.

    AND THE OFFER LINES, built here because they are the only page text assembled from the database:
    the offer's name and last day are the proprietor's, typed into the admin page, and the words
    around them are this language's copy. `offer_badge` and `offer_was` appear only on a product
    whose list price is really higher than what it is being sold for today, so a page can never
    strike through the number it is charging; `offer_compare` only where catalogue.COMPARISONS has a
    figure we have actually seen.
    """
    from app.rashifal import i18n as words

    # THE UI DICT, NOT copy.extra. These three strings are the same on every page that sells
    # anything, so they live beside gst_note in the content modules rather than being repeated in
    # each page's own copy - one wording to keep true in three languages instead of a dozen.
    from app.payments.catalogue import product_name as catalogue_names

    texts = content(lang).UI
    offers = []
    for option in purchase_options(page_key):
        key = option["key"]
        label = copy.extra[f"buy_{key}"] if key else (copy.product.button if copy.product else "")
        extra = {}
        if option.get("offer_name") and option.get("offer_ends"):
            # The date in the reader's own language and script - "31 January 2027" / "31 जानेवारी
            # 2027" - because the end date is the part of the claim they are being asked to trust.
            extra["offer_badge"] = fill(texts["offer_badge"], offer_name=option["offer_name"],
                                        offer_ends=words.format_date(option["offer_ends"], lang))
            extra["offer_was"] = fill(texts["offer_was"], list_price_inr=option["list_price_inr"])
        if option.get("compare_inr"):
            extra["offer_compare"] = fill(texts["offer_compare"], compare_inr=option["compare_inr"])
        offers.append({**option, "label": label,
                       "name": catalogue_names(option["product"], lang),
                       "blurb": copy.extra.get(f"gets_{key}", "") if key else "", **extra})
    return offers


@lru_cache(maxsize=None)
def _sun_low_jd(year: int) -> float | None:
    """When the Sun crosses 10 degrees of sidereal Libra in `year`, as a Julian day."""
    from app.engine.core import julian_day
    from app.engine.transits import degree_crossings

    window = (datetime(year, 9, 20, tzinfo=timezone.utc), datetime(year, 11, 20, tzinfo=timezone.utc))
    crossings = degree_crossings("Sun", 190.0, julian_day(window[0]), julian_day(window[1]))
    return crossings[0] if crossings else None


def sun_low_date(lang: str) -> str:
    """"27 October" in the reader's language, computed, for the Libra hub's debilitation paragraph.

    Cached per year: the answer changes once a year and the bisect behind it is not free. A failure here
    returns the month alone rather than raising - a sign hub must not 500 because an ephemeris call failed."""
    from app.rashifal import i18n as words

    year = datetime.now(timezone.utc).year
    try:
        jd = _sun_low_jd(year)
        if jd is None:
            raise ValueError("no crossing")
        from app.engine.core import from_julian_day
        when = from_julian_day(jd).astimezone(ZoneInfo("Asia/Kolkata")).date()
        return f"{when.day} {words.month_name(when.month, lang)}"
    except Exception:  # noqa: BLE001 - decoration on a page whose job is the reading
        return words.month_name(10, lang)


def common_values(lang: str, page_key: str | None = None) -> dict:
    offer = chat_offer()
    values = {name: amount for product, amount in prices().items() if (name := _PRICE_NAMES.get(product))}
    values.update(pack_messages=offer["pack_messages"], free_messages=offer["free_messages"], site_name=site.SITE_NAME)
    # The small pack's size, so its button can say how many questions it buys. Always provided, even while
    # the pack is off: a copy string with an unfilled {mini_messages} in it is a page with a brace on it,
    # and the i18n guard fails the whole tree for one.
    values.update(mini_messages=site.MINI_PACK_MESSAGES, price_mini=site.MINI_PACK_PRICE_INR)
    # THE SAME RULE, NOW THAT THE TWO CONSULTATION TIERS ARE WITHDRAWN FROM SALE. `prices()` is what is
    # CHARGED today, and it stops carrying a product the moment it comes off sale - so `price_pack` and
    # `price_premium` vanished from `values` and the English consultation page served a literal
    # "₹{price_pack}" in its paywall heading and three times in its comparison table. Nine braces on a
    # live page, and only in English, because the Hindi and Marathi copy never quoted the tiers.
    #
    # Read from the catalogue ITEM rather than the price list, which is the same reason the note above
    # gives for the small pack: whether something is on sale and what it costs are different questions,
    # and copy that mentions a price must be filled either way. The copy that no longer SHOULD mention
    # it is a separate matter, fixed in the content module - but no page may carry a brace while it does.
    from app.payments import catalogue as _cat

    for _product, _name in (("consultation-basic", "price_pack"), ("consultation-premium", "price_premium")):
        if _name not in values and (_entry := _cat.item(_product)) is not None:
            values[_name] = _entry.price_inr
    # The numerology tiers' sizes, for the same reason and with the same always-provided rule. Their
    # PRICES arrive through _PRICE_NAMES above; only the question counts are needed here. They come
    # from the catalogue rather than from a setting, because these two tiers are a product decision
    # (questions only, Rs 29 for 3 and Rs 119 for 10) and not something a server turns up or down.
    from app.payments import catalogue as _catalogue

    values.update(
        numerology_mini_messages=_catalogue.item(_catalogue.NUMEROLOGY_MINI).messages,
        numerology_pack_messages=_catalogue.item(_catalogue.NUMEROLOGY_PACK).messages)
    # WHAT ONE QUESTION COSTS, which is what the AI astrologer now sells. The packs are withdrawn: the
    # consultation is questions only, paid for from the wallet, and the reports are bought separately.
    # From chat_store, which is where the price is decided and where CHAT_QUESTION_PAISE=0 turns paid
    # questions off altogether - so this is a rupee figure that follows the kill switch rather than a
    # number typed into three copy files.
    from app.ai import chat_store as _chat_store

    _question_paise = _chat_store.question_price_paise()
    values["price_question"] = (_question_paise // 100 if _question_paise % 100 == 0
                                else round(_question_paise / 100, 2))
    # {gst_rate} - the rate, as a bare number, so the copy that tells a reader GST is added can say WHICH rate
    # without the rate being written into three languages of copy. A rate is a setting (app/payments/gst.py),
    # exactly like a price, and copy that spells one is copy that drifts from the charge.
    values["gst_rate"] = _gst_rate()
    # Only for languages that actually have the page: EN_ONLY_TOOL_KEYS exist in one tree, and url_for would
    # raise for the others. An unfilled {url_...} is caught by tests/test_pages_i18n.py rather than shipped.
    for key in ("home", *i18n.TOOL_KEYS, *i18n.EXTRA_TOOL_KEYS, *i18n.EN_ONLY_TOOL_KEYS,
                "consultation", "rashifal-hub", "rashifal-weekly", "kundli-report"):
        if lang in i18n.page_langs(key):
            values["url_" + key.replace("-", "_")] = i18n.url_for(key, lang)
    # {sun_low_date} - the day the Sun reaches its debilitation degree, 10 degrees of Libra. The Libra hub
    # used to say "around the middle of October"; the Sun actually gets there on the 27th, and the date drifts
    # to the 28th by 2027, so it is a calculation rather than a sentence. Same rule as a price: a number that
    # moves is never typed into three languages of copy.
    values["sun_low_date"] = sun_low_date(lang)
    own = product_price(page_key) if page_key else None
    if own is not None:
        values["price"] = own
    return values


_PLACEHOLDER = re.compile(r"\{([a-z][a-z0-9_]*)\}")


def _fill(value, values: dict):
    """Recursively fill {placeholders} in every string of a copy structure. Markup stays Markup (values are escaped).
    An unknown placeholder is left as it is, so a caller can fill per-item values later (hub pages fill {rashi} once
    per rashi); tests/test_pages_i18n.py checks that nothing is left unfilled on a rendered page."""
    if isinstance(value, str):
        if "{" not in value:
            return value
        markup = isinstance(value, Markup)

        def substitute(match):
            if match.group(1) not in values:
                return match.group(0)
            found = values[match.group(1)]
            return str(escape(found)) if markup else str(found)

        text = _PLACEHOLDER.sub(substitute, str(value))
        return Markup(text) if markup else text
    if isinstance(value, tuple):
        return tuple(_fill(item, values) for item in value)
    if isinstance(value, list):
        return [_fill(item, values) for item in value]
    if isinstance(value, Mapping):
        return {key: _fill(item, values) for key, item in value.items()}
    if is_dataclass(value):
        return replace(value, **{f.name: _fill(getattr(value, f.name), values) for f in fields(value)})
    return value


def fill(text: str, **values) -> str:
    """Fill placeholders of one already-fetched string (per-rashi labels on the hub pages)."""
    return _fill(text, values)


def block_strings(block) -> list[str]:
    """Every string inside one copy block, whatever shape the block is.

    A block is a paragraph (a string), a list of bullets (strings), or a TABLE (rows of cells). Several
    places walk `section.blocks` to read all the prose on a page - the absolute-claim ban, the page-depth
    measure, the fact checker - and each had its own flattening, written when there were only two shapes:
    `" ".join(block)` (which raises on rows), `block if isinstance(block, list)` (which silently keeps a
    tuple whole and then fails on join), and one that skipped anything not a string, so a table's text was
    quietly never checked. One shape added, three different wrong answers. This is now the one place that
    knows what a block can be.
    """
    if isinstance(block, str):
        return [block]
    out: list[str] = []
    for item in block:
        out.extend(block_strings(item))
    return out


def fill_block(block, **values):
    """Fill placeholders inside a block, keeping its shape - paragraph, bullets or table rows."""
    if isinstance(block, str):
        return _fill(block, values)
    filled = [fill_block(item, **values) for item in block]
    return tuple(filled) if isinstance(block, tuple) else filled


def rashi_bodies(lang: str) -> dict[str, RashiBody]:
    """{rashi key: RashiBody} of a language - the twelve per-rashi hub bodies."""
    return content(lang).RASHI_BODIES


def raw(page_key: str, lang: str, rashi: str | None = None) -> PageCopy:
    """The copy as written, placeholders intact (tests use this to check no price is hard-coded).

    `rashi` (an i18n.RASHI_KEYS key) folds that rashi's own body into the shared hub copy."""
    module = content(lang)
    # A page the registry gives this tree and not the others keeps its copy in LOCAL_PAGES, because PAGES must
    # equal COPY_KEYS in every module - that equality is what keeps the three trees in step, and a page that
    # exists in one language is not a page whose translation is missing.
    copy = module.PAGES[page_key] if page_key in module.PAGES else getattr(module, "LOCAL_PAGES", {})[page_key]
    if page_key == "rashifal-rashi" and rashi:
        body = rashi_bodies(lang)[i18n.rashi_key(rashi)]
        copy = replace(copy, intro=body.intro, sections=body.sections, faqs=body.faqs)
    return copy


def get(page_key: str, lang: str, **values) -> PageCopy:
    """The copy of a page in a language with every placeholder filled. Extra keyword values win over the common ones.

    A rashi hub is called with the rashi's names (i18n.rashi_names), whose `key` selects that rashi's own body."""
    return _fill(raw(page_key, lang, values.get("key") if page_key == "rashifal-rashi" else None),
                 {**common_values(lang, page_key), **values})


# ---- the sign-in and orders pages ---------------------------------------------------------------------
# NOT in content/{en,hi,mr}.py, deliberately: those modules must keep PAGES == COPY_KEYS in every language,
# and tests/test_pages_i18n.py enforces it. These two pages are not in the URL registry (they are noindex and
# have no hreflang set), so adding them there would break an invariant that exists for a different reason.

AUTH = {
    "en": {
        'new_here_short': 'New here? There is nothing to register: the first code makes your account.',
        'promise': '{free} free questions, then ₹{question} a question from your wallet.',
        'promise_nowallet': '{free} free questions, saved to your account on any device.',
        'or_email': 'or use e-mail',
        'why_toggle': 'Why sign in?',
        'privacy_short': 'Name and e-mail only, never sold.',
        'chat_gate': 'Your free answers are used. Sign in — name and e-mail, no password — to ask more.',
        'ask_first_label': 'Ask your first question',
        'ask_first_placeholder': 'e.g. will this year be good for a job change?',
        'ask_first_send': 'Send',
        'google_or': 'or',
        'google_button': 'Continue with Google',
        'google_failed': 'That did not work. Please use the e-mail code instead.',
        'ask_first_preparing': 'Your answer is being prepared — sign in to see it.',
        'chat_note': 'Free · sign in with an e-mail code · your details are used only to calculate this result.',
        # What a SIGNED-IN reader has left, which is not the same as what a new visitor is offered.
        'left_some': '{n} free questions left on your account.',
        'left_one': '1 free question left on your account.',
        # NO ACCOUNT, SO NOT "on your account". These render for a visitor who has not signed in -
        # which nobody could be, until the free answers stopped needing an address - and telling such
        # a person about their account is both wrong and a reason to think one is required. The
        # no-sign-up half is the differentiator and it is now true again, so it is said out loud.
        'left_some_free': '{n} free questions - no sign-up needed.',
        'left_one_free': '1 free question left - no sign-up needed.',
        'left_none': 'Your free questions are used. Each question is now ₹{question} from your wallet, and your chats stay here.',
        'left_none_nowallet': 'Your free questions are used. Your chats stay here.',
        'left_paid': '{n} questions left on your account.',
        'sign_in_needed': 'Please sign in to start the chat. The calculation is fine — it is the chat that needs an account.',
        'sign_in_short': 'Sign in',
        'account_aria': 'Your account',
        'new_here': 'New here? Enter your e-mail and we create your account — signing in and registering are the same thing.',
        "title": "Sign in", "h1": "Sign in to the AI astrologer",
        "intro": "The AI astrologer answers {free} questions free. Sign in so those {free} are yours, on any "
                 "device - not the browser's.",
        "why": "Why we ask: without a sign-in the free questions reset in every private window, and we would "
               "have to stop offering them.",
        "name": "Your name", "name_hint": "So the reading can address you",
        "email": "E-mail address", "email_hint": "We send a 6-digit code. No password, ever.",
        "send": "Send me a code", "sending": "Sending…",
        "code": "6-digit code", "code_sent": "We sent a code to {email}. It works once and lasts 10 minutes.",
        "verify": "Sign in", "resend": "Send another code", "change": "Use a different address",
        # Said in all three trees, because this is the sentence a reader actually sees before deciding - the
        # policy page itself is English only, as every policy page here is.
        "counting_note": "We count visits and feature use on our own server and never store your IP "
                         "address; the text of your questions is never in those counts.",
        "consent": "By signing in you agree to our {terms} and {privacy}. We store your name and e-mail "
                   "address only to run your account and your orders, and we delete them 3 years after your "
                   "last order. We never sell them, and we never send marketing you did not ask for.",
        "terms_word": "Terms", "privacy_word": "Privacy Policy",
        "free_heading": 'Free, with no sign-in',
        "free_tools": "The birth chart, matching, mangal dosha, sade sati and every horoscope page stay free "
                      "and need no sign-in.",
        "orders_title": "My orders", "orders_h1": "My orders",
        "support_title": "Help",
        "orders_intro": "Everything bought with {email}.",
        "orders_empty": "No paid orders on this address yet. If you bought with a different address, sign in "
                        "with that one - or use the link in your purchase e-mail, which always works.",
        "orders_none_note": "This list shows purchases only. It never shows birth details.",
        # THE WALLET'S CUSTOMER-FACING WORDS. The ledger, the top-up tiers, the split and the admin
        # page all shipped working and NOTHING on the site said the wallet existed - no link, no menu
        # entry, no price. A balance nobody can find is money the customer cannot spend.
        #
        # NO CLAIM ABOUT EXPIRY OR REFUNDS, deliberately. The code implements neither, and the terms
        # page has no wallet section at all, so copy promising either would be the site's only
        # statement of a policy nobody has set. "Stays on this address" is what the ledger does.
        "wallet_menu": "Wallet", "wallet_title": "My wallet", "wallet_h1": "My wallet",
        "wallet_intro": "Money on {email}, and what it has been used for.",
        "wallet_balance_label": "Balance",
        "wallet_add_heading": "Add money",
        "wallet_add_note": "Choose an amount. You pay through Razorpay, and the balance updates once the "
                           "payment is confirmed - not before.",
        "wallet_chip_aria": "Wallet: balance and add money",
        "wallet_close": "Close",
        "wallet_popular": "Popular",
        "wallet_custom_label": "Another amount",
        "wallet_custom_add": "Add",
        "wallet_custom_bad": "Enter an amount between \u20b9{min} and \u20b9{max}.",
        "wallet_see_all": "See the full history",
        "wallet_recent": "Recent activity",
        "wallet_empty": "Nothing here yet. A balance comes off your next order automatically, and whatever "
                        "is left stays on this address.",
        "wallet_pay_label": "Pay from my wallet",
        "wallet_pay_part": "Rs {wallet} from your wallet, Rs {gateway} to pay now",
        "wallet_pay_full": "Your wallet covers this order in full",
        "wallet_kind_topup": "Added", "wallet_kind_debit": "Spent", "wallet_kind_refund": "Refund",
        "wallet_kind_bonus": "Bonus", "wallet_kind_goodwill": "Credit", "wallet_kind_delivery_miss": "Credit",
        # WHAT THE PAGE SAYS WHILE THE WEBHOOK CATCHES UP. The credit comes from Razorpay's signed
        # webhook, not from the browser, so there is a gap between "paid" and "shown" - and the honest
        # line for the end of that gap is that it will appear, NOT that something failed. The money is
        # taken and the webhook is authoritative.
        "wallet_js_starting": "Opening payment\u2026",
        "wallet_js_confirming": "Payment received. Updating your balance\u2026",
        "wallet_js_done": "Added. Your balance is up to date.",
        "wallet_js_slow": "Payment received. Your balance will appear here shortly - reload this page in a minute.",
        "wallet_js_cancelled": "Payment cancelled. Nothing was charged.",
        "wallet_js_failed": "That did not go through. Nothing was charged - please try again.",
        "wallet_terms": "How the wallet works",
        "open": "Open", "invoice": "Invoice", "credit_note": "Credit note", "download": "Download",
        "signed_in_as": "Signed in as", "sign_out": "Sign out",
        "err_invalid": "That does not look like an e-mail address.",
        "err_disposable": "That is a temporary-inbox provider. Please use an address you can get mail at.",
        "err_rate": "Too many requests from here. Try again in a few minutes.",
        "err_code": "That code is wrong or has expired. Ask for a new one.",
        "err_accounts": "Too many new accounts from this network today. Try again tomorrow.",
        "trouble": "Code not arriving? Check spam. Your purchase e-mail also has a link that opens your "
                   "order without signing in.",
    },
    "hi": {
        'new_here_short': 'पहली बार आए हैं? अलग से रजिस्टर नहीं करना - पहला कोड ही आपका खाता बना देता है।',
        'promise': '{free} सवाल मुफ़्त, फिर हर सवाल वॉलेट से ₹{question} का।',
        'promise_nowallet': '{free} सवाल मुफ़्त, आपके खाते में - किसी भी डिवाइस पर।',
        'or_email': 'या ई-मेल से',
        'why_toggle': 'साइन इन क्यों?',
        'privacy_short': 'सिर्फ़ नाम और ई-मेल, कभी बेचे नहीं जाते।',
        'chat_gate': 'आपके मुफ़्त जवाब पूरे हो गए। आगे पूछने के लिए साइन इन करें — नाम और ई-मेल, पासवर्ड नहीं।',
        'ask_first_label': 'अपना पहला सवाल पूछिए',
        'ask_first_placeholder': 'जैसे इस साल नौकरी बदलना ठीक रहेगा?',
        'ask_first_send': 'भेजें',
        'google_or': 'या',
        'google_button': 'Google से जारी रखें',
        'google_failed': 'यह काम नहीं आया। कृपया ई-मेल कोड से साइन इन कीजिए।',
        'ask_first_preparing': 'आपका उत्तर तैयार हो रहा है — देखने के लिए साइन इन कीजिए।',
        'chat_note': 'मुफ़्त · ई-मेल कोड से साइन इन · आपकी जानकारी सिर्फ़ इस गणना के लिए।',
        'left_some': 'आपके खाते में {n} मुफ़्त सवाल बचे हैं।',
        'left_one': 'आपके खाते में 1 मुफ़्त सवाल बचा है।',
        'left_some_free': '{n} मुफ़्त सवाल - साइन अप की ज़रूरत नहीं।',
        'left_one_free': '1 मुफ़्त सवाल बचा है - साइन अप की ज़रूरत नहीं।',
        'left_none': 'आपके मुफ़्त सवाल पूरे हो गए। अब हर सवाल आपके वॉलेट से ₹{question} का है, और आपकी चैट यहीं रहती है।',
        'left_none_nowallet': 'आपके मुफ़्त सवाल पूरे हो गए। आपकी चैट यहीं रहती है।',
        'left_paid': 'आपके खाते में {n} सवाल बचे हैं।',
        'sign_in_needed': 'चैट शुरू करने के लिए साइन इन कीजिए। गणना ठीक है — खाता चैट के लिए चाहिए।',
        'sign_in_short': 'साइन इन',
        'account_aria': 'आपका खाता',
        'new_here': 'पहली बार आए हैं? ई-मेल डालिए, खाता हम बना देंगे — साइन इन और रजिस्टर एक ही हैं।',
        "title": "साइन इन", "h1": "AI ज्योतिषी के लिए साइन इन",
        "intro": "AI ज्योतिषी {free} सवालों के जवाब मुफ़्त देता है। साइन इन कीजिए ताकि वे {free} आपके हों - किसी भी "
                 "डिवाइस पर, ब्राउज़र के नहीं।",
        "why": "क्यों पूछते हैं: साइन इन के बिना हर निजी विंडो में मुफ़्त सवाल फिर से शुरू हो जाते हैं, और फिर हमें "
               "उन्हें देना बंद करना पड़ता।",
        "name": "आपका नाम", "name_hint": "ताकि जवाब आपको नाम से संबोधित कर सके",
        "email": "ई-मेल पता", "email_hint": "हम 6 अंकों का कोड भेजते हैं। पासवर्ड कभी नहीं।",
        "send": "मुझे कोड भेजिए", "sending": "भेज रहे हैं…",
        "code": "6 अंकों का कोड", "code_sent": "{email} पर कोड भेज दिया है। यह एक बार चलता है और 10 मिनट रहता है।",
        "verify": "साइन इन", "resend": "दूसरा कोड भेजिए", "change": "दूसरा पता इस्तेमाल करें",
        "counting_note": "हम अपने ही सर्वर पर विज़िट और सुविधाओं का उपयोग गिनते हैं और आपका IP पता कभी नहीं रखते; "
                         "आपके सवालों का टेक्स्ट इन गिनतियों में कभी नहीं होता।",
        "consent": "साइन इन करके आप हमारी {terms} और {privacy} से सहमत होते हैं। हम आपका नाम और ई-मेल सिर्फ़ आपके "
                   "खाते और ऑर्डर चलाने के लिए रखते हैं, और आपके आख़िरी ऑर्डर के 3 साल बाद मिटा देते हैं। हम इन्हें "
                   "कभी नहीं बेचते, और बिना माँगे मार्केटिंग नहीं भेजते।",
        "terms_word": "शर्तें", "privacy_word": "प्राइवेसी पॉलिसी",
        "free_heading": 'बिना साइन इन, मुफ़्त',
        "free_tools": "कुंडली, मिलान, मंगल दोष, साढ़ेसाती और हर राशिफल पेज मुफ़्त हैं और उनके लिए साइन इन ज़रूरी नहीं।",
        "orders_title": "मेरे ऑर्डर", "orders_h1": "मेरे ऑर्डर",
        "support_title": "मदद",
        "orders_intro": "{email} से ख़रीदी गई सब चीज़ें।",
        "orders_empty": "इस पते पर अभी कोई ऑर्डर नहीं। किसी और पते से ख़रीदा हो तो उसी से साइन इन कीजिए - या अपने "
                        "ख़रीद ई-मेल का लिंक इस्तेमाल कीजिए, वह हमेशा चलता है।",
        "orders_none_note": "यह सूची सिर्फ़ ख़रीद दिखाती है। जन्म विवरण कभी नहीं दिखाती।",
        "wallet_menu": "वॉलेट", "wallet_title": "मेरा वॉलेट", "wallet_h1": "मेरा वॉलेट",
        "wallet_intro": "{email} पर जमा रक़म, और वह कहाँ लगी।",
        "wallet_balance_label": "शेष रक़म",
        "wallet_add_heading": "पैसे जोड़िए",
        "wallet_add_note": "रक़म चुनिए। भुगतान Razorpay से होता है, और पुष्टि होने के बाद ही शेष रक़म बढ़ती है।",
        "wallet_chip_aria": "वॉलेट: शेष रक़म और पैसे जोड़ें",
        "wallet_close": "बंद करें",
        "wallet_popular": "लोकप्रिय",
        "wallet_custom_label": "कोई और रक़म",
        "wallet_custom_add": "जोड़ें",
        "wallet_custom_bad": "\u20b9{min} से \u20b9{max} के बीच की रक़म डालिए.",
        "wallet_see_all": "पूरा हिसाब देखें",
        "wallet_recent": "हाल का हिसाब",
        "wallet_empty": "अभी कुछ नहीं है। जमा रक़म आपके अगले ऑर्डर में अपने आप लग जाती है, और जो बचती है "
                        "वह इसी पते पर रहती है।",
        "wallet_pay_label": "वॉलेट से भुगतान कीजिए",
        "wallet_pay_part": "वॉलेट से {wallet} रुपये, अभी देने हैं {gateway} रुपये",
        "wallet_pay_full": "यह ऑर्डर आपकी शेष रक़म से पूरा हो जाएगा",
        "wallet_kind_topup": "जोड़े गए", "wallet_kind_debit": "ख़र्च", "wallet_kind_refund": "वापसी",
        "wallet_kind_bonus": "बोनस", "wallet_kind_goodwill": "क्रेडिट", "wallet_kind_delivery_miss": "क्रेडिट",
        "wallet_js_starting": "भुगतान खुल रहा है\u2026",
        "wallet_js_confirming": "भुगतान मिल गया। शेष रक़म अपडेट हो रही है\u2026",
        "wallet_js_done": "जुड़ गए। शेष रक़म अपडेट है।",
        "wallet_js_slow": "भुगतान मिल गया। शेष रक़म थोड़ी देर में यहाँ दिखेगी - एक मिनट बाद पेज रीलोड कीजिए।",
        "wallet_js_cancelled": "भुगतान रद्द। कुछ नहीं कटा।",
        "wallet_js_failed": "यह पूरा नहीं हुआ। कुछ नहीं कटा - कृपया फिर कोशिश कीजिए।",
        "wallet_terms": "वॉलेट कैसे काम करता है",
        "open": "खोलें", "invoice": "इनवॉइस", "credit_note": "क्रेडिट नोट", "download": "डाउनलोड",
        "signed_in_as": "साइन इन:", "sign_out": "साइन आउट",
        "err_invalid": "यह ई-मेल पते जैसा नहीं लगता।",
        "err_disposable": "यह अस्थायी इनबॉक्स वाली सेवा है। कृपया वह पता दीजिए जिस पर आप मेल पा सकें।",
        "err_rate": "यहाँ से बहुत बार कोशिश हुई। कुछ मिनट बाद फिर कीजिए।",
        "err_code": "यह कोड ग़लत है या ख़त्म हो चुका। नया कोड माँगिए।",
        "err_accounts": "आज इस नेटवर्क से बहुत नए खाते बन चुके। कल फिर कोशिश कीजिए।",
        "trouble": "कोड नहीं आया? स्पैम देखिए। आपके ख़रीद ई-मेल में भी लिंक है जो बिना साइन इन के ऑर्डर खोल देता है।",
    },
    "mr": {
        'new_here_short': 'पहिल्यांदाच आलात? वेगळी नोंदणी नाही - पहिला कोडच तुमचे खाते तयार करतो.',
        'promise': '{free} प्रश्न मोफत, नंतर प्रत्येक प्रश्न वॉलेटमधून ₹{question} चा.',
        'promise_nowallet': '{free} प्रश्न मोफत, तुमच्या खात्यात - कोणत्याही डिव्हाइसवर.',
        'or_email': 'किंवा ई-मेलने',
        'why_toggle': 'साइन इन का?',
        'privacy_short': 'फक्त नाव आणि ई-मेल, कधीही विकले जात नाहीत.',
        'chat_gate': 'तुमची मोफत उत्तरे संपली. पुढे विचारण्यासाठी साइन इन करा — नाव आणि ई-मेल, पासवर्ड नाही.',
        'ask_first_label': 'तुमचा पहिला प्रश्न विचारा',
        'ask_first_placeholder': 'उदा. या वर्षी नोकरी बदलणे योग्य ठरेल का?',
        'ask_first_send': 'पाठवा',
        'google_or': 'किंवा',
        'google_button': 'Google ने सुरू ठेवा',
        'google_failed': 'हे चालले नाही. कृपया ई-मेल कोडने साइन इन करा.',
        'ask_first_preparing': 'तुमचे उत्तर तयार होत आहे — पाहण्यासाठी साइन इन करा.',
        'chat_note': 'मोफत · ई-मेल कोडने साइन इन · तुमची माहिती फक्त या गणितासाठी.',
        'left_some': 'तुमच्या खात्यात {n} मोफत प्रश्न शिल्लक आहेत.',
        'left_one': 'तुमच्या खात्यात 1 मोफत प्रश्न शिल्लक आहे.',
        'left_some_free': '{n} मोफत प्रश्न - नोंदणीची गरज नाही.',
        'left_one_free': '1 मोफत प्रश्न शिल्लक - नोंदणीची गरज नाही.',
        'left_none': 'तुमचे मोफत प्रश्न संपले. आता प्रत्येक प्रश्न तुमच्या वॉलेटमधून ₹{question} चा आहे, आणि तुमच्या चॅट इथेच राहतात.',
        'left_none_nowallet': 'तुमचे मोफत प्रश्न संपले. तुमच्या चॅट इथेच राहतात.',
        'left_paid': 'तुमच्या खात्यात {n} प्रश्न शिल्लक आहेत.',
        'sign_in_needed': 'चॅट सुरू करण्यासाठी साइन इन करा. गणित बरोबर आहे — खाते चॅटसाठी हवे.',
        'sign_in_short': 'साइन इन',
        'account_aria': 'तुमचे खाते',
        'new_here': 'पहिल्यांदाच आलात? ई-मेल द्या, खाते आम्ही तयार करतो — साइन इन आणि नोंदणी एकच आहे.',
        "title": "साइन इन", "h1": "AI ज्योतिषासाठी साइन इन",
        "intro": "AI ज्योतिषी {free} प्रश्नांची उत्तरे मोफत देतो. साइन इन करा म्हणजे ते {free} तुमचे राहतील - कोणत्याही "
                 "उपकरणावर, ब्राउझरचे नव्हे.",
        "why": "का विचारतो: साइन इनशिवाय प्रत्येक खाजगी विंडोत मोफत प्रश्न पुन्हा सुरू होतात, आणि मग ते देणे "
               "थांबवावे लागले असते.",
        "name": "तुमचे नाव", "name_hint": "म्हणजे उत्तर तुम्हाला नावाने संबोधू शकेल",
        "email": "ई-मेल पत्ता", "email_hint": "आम्ही 6 अंकी कोड पाठवतो. पासवर्ड कधीच नाही.",
        "send": "मला कोड पाठवा", "sending": "पाठवत आहोत…",
        "code": "6 अंकी कोड", "code_sent": "{email} वर कोड पाठवला आहे. तो एकदाच चालतो आणि 10 मिनिटे राहतो.",
        "verify": "साइन इन", "resend": "दुसरा कोड पाठवा", "change": "दुसरा पत्ता वापरा",
        "counting_note": "आम्ही आमच्याच सर्व्हरवर भेटी आणि वापर मोजतो आणि तुमचा IP पत्ता कधीही साठवत नाही; "
                         "तुमच्या प्रश्नांचा मजकूर या मोजणीत कधीच नसतो.",
        "consent": "साइन इन करून तुम्ही आमच्या {terms} आणि {privacy} ला संमती देता. आम्ही तुमचे नाव आणि ई-मेल फक्त "
                   "तुमचे खाते आणि ऑर्डर चालवण्यासाठी ठेवतो, आणि तुमच्या शेवटच्या ऑर्डरनंतर 3 वर्षांनी ते पुसून टाकतो. "
                   "आम्ही ते कधीही विकत नाही, आणि न मागता मार्केटिंग पाठवत नाही.",
        "terms_word": "अटी", "privacy_word": "प्रायव्हसी पॉलिसी",
        "free_heading": 'साइन इनशिवाय, मोफत',
        "free_tools": "कुंडली, जुळवणी, मंगळ दोष, साडेसाती आणि प्रत्येक राशिभविष्य पान मोफत आहे, त्यासाठी साइन इन "
                      "लागत नाही.",
        "orders_title": "माझे ऑर्डर", "orders_h1": "माझे ऑर्डर",
        "support_title": "मदत",
        "orders_intro": "{email} ने घेतलेले सर्व.",
        "orders_empty": "या पत्त्यावर अजून कोणताही ऑर्डर नाही. दुसऱ्या पत्त्याने घेतला असेल तर त्यानेच साइन इन करा - "
                        "किंवा तुमच्या खरेदी ई-मेलमधील दुवा वापरा, तो नेहमी चालतो.",
        "orders_none_note": "ही यादी फक्त खरेदी दाखवते. जन्मतपशील कधीच दाखवत नाही.",
        "wallet_menu": "वॉलेट", "wallet_title": "माझे वॉलेट", "wallet_h1": "माझे वॉलेट",
        "wallet_intro": "{email} वर जमा रक्कम, आणि ती कुठे वापरली गेली.",
        "wallet_balance_label": "शिल्लक",
        "wallet_add_heading": "पैसे भरा",
        "wallet_add_note": "रक्कम निवडा. पेमेंट Razorpay मार्फत होते, आणि खात्री झाल्यावरच शिल्लक वाढते.",
        "wallet_chip_aria": "वॉलेट: शिल्लक आणि पैसे भरा",
        "wallet_close": "बंद करा",
        "wallet_popular": "लोकप्रिय",
        "wallet_custom_label": "दुसरी रक्कम",
        "wallet_custom_add": "भरा",
        "wallet_custom_bad": "\u20b9{min} ते \u20b9{max} दरम्यानची रक्कम टाका.",
        "wallet_see_all": "संपूर्ण हिशेब पाहा",
        "wallet_recent": "अलीकडचा हिशेब",
        "wallet_empty": "अजून काही नाही. जमा रक्कम तुमच्या पुढच्या ऑर्डरला आपोआप वापरली जाते, आणि उरलेली "
                        "रक्कम याच पत्त्यावर राहते.",
        "wallet_pay_label": "वॉलेटमधून पैसे द्या",
        "wallet_pay_part": "वॉलेटमधून {wallet} रुपये, आता द्यायचे {gateway} रुपये",
        "wallet_pay_full": "ही ऑर्डर तुमच्या शिल्लकेतून पूर्ण होईल",
        "wallet_kind_topup": "जमा", "wallet_kind_debit": "खर्च", "wallet_kind_refund": "परतावा",
        "wallet_kind_bonus": "बोनस", "wallet_kind_goodwill": "क्रेडिट", "wallet_kind_delivery_miss": "क्रेडिट",
        "wallet_js_starting": "पेमेंट उघडत आहे\u2026",
        "wallet_js_confirming": "पेमेंट मिळाले. शिल्लक अपडेट होत आहे\u2026",
        "wallet_js_done": "जमा झाले. शिल्लक अपडेट आहे.",
        "wallet_js_slow": "पेमेंट मिळाले. शिल्लक थोड्या वेळात येथे दिसेल - एका मिनिटाने पेज रीलोड करा.",
        "wallet_js_cancelled": "पेमेंट रद्द. काहीही कापले गेले नाही.",
        "wallet_js_failed": "हे पूर्ण झाले नाही. काहीही कापले गेले नाही - पुन्हा प्रयत्न करा.",
        "wallet_terms": "वॉलेट कसे काम करते",
        "open": "उघडा", "invoice": "इनव्हॉइस", "credit_note": "क्रेडिट नोट", "download": "डाउनलोड",
        "signed_in_as": "साइन इन:", "sign_out": "साइन आउट",
        "err_invalid": "हा ई-मेल पत्त्यासारखा वाटत नाही.",
        "err_disposable": "ही तात्पुरत्या इनबॉक्सची सेवा आहे. कृपया तुम्हाला मेल मिळेल असा पत्ता द्या.",
        "err_rate": "इथून खूप वेळा प्रयत्न झाले. काही मिनिटांनी पुन्हा करा.",
        "err_code": "हा कोड चुकीचा आहे किंवा संपला आहे. नवीन कोड मागा.",
        "err_accounts": "आज या नेटवर्कवरून खूप नवी खाती झाली. उद्या पुन्हा करा.",
        "trouble": "कोड आला नाही? स्पॅम बघा. तुमच्या खरेदी ई-मेलमध्येही दुवा आहे जो साइन इनशिवाय ऑर्डर उघडतो.",
    },
}


def auth_copy(lang: str) -> dict:
    """The sign-in / orders copy, with the free-question count and the policy links already filled."""
    copy = dict(AUTH.get(lang, AUTH["en"]))
    free = chat_offer()["free_messages"]
    terms = f'<a href="{i18n.url_for("terms", "en")}">{copy["terms_word"]}</a>'
    privacy = f'<a href="{i18n.url_for("privacy", "en")}">{copy["privacy_word"]}</a>'
    copy["intro"] = copy["intro"].format(free=free)
    # THE LEDGER KINDS AS ONE JSON OBJECT, for the recharge sheet's recent list. The sheet is filled by
    # JavaScript from /api/payments/wallet, which returns a `kind` per entry - and the words for those
    # kinds are translated copy, so they travel to the browser rather than being composed there. Built
    # from the wallet_kind_* keys already present, so a kind added to the ledger cannot be forgotten
    # here: its label comes from the same place it always did.
    copy["wallet_kinds_json"] = json.dumps(
        {key[len("wallet_kind_"):]: value for key, value in copy.items()
         if key.startswith("wallet_kind_")}, ensure_ascii=False)
    # The sign-in page's one-line promise carries the same count. It rendered as a literal "{free}" on
    # the live-shaped page until this line existed - a placeholder is invisible in a template test that
    # only checks the string is present.
    # WHAT A QUESTION COSTS, once the free ones are gone - the page said "a pack adds more" and never
    # a price, which is the one fact somebody deciding whether to buy actually needs.
    #
    # DERIVED, NOT WRITTEN DOWN. The per-question figure is the pack price over the pack size, read
    # from the catalogue at request time, so it cannot drift from what the API charges: change the
    # pack to Rs 99 for 10 and this line says Rs 9.90 by itself. A hand-typed "Rs 9" would have been
    # wrong the moment the pack moved to Rs 119, which is exactly where it is now.
    # WHAT A QUESTION COSTS once the free ones are gone: Rs 9 from the wallet. The backend has
    # charged exactly this since the wallet shipped - chat_store.question_price_paise, and
    # chat_store._quota already returns `question_inr` - and NO PAGE EVER PRINTED IT. Another
    # mechanism that worked while the site stayed silent about it.
    #
    # DERIVED FROM THE ONE SETTING, never written down. An earlier version of this line quoted the
    # Rs 119 pack, which is the wrong number twice over now: the packs are being withdrawn from sale,
    # and a question is not priced from a pack any more.
    #
    # ZERO IS THE KILL SWITCH, and it gets its own sentence rather than a price. question_price_paise
    # returning 0 turns wallet-paid questions off entirely (_wallet_questions returns no questions at
    # all), so "Rs 0 a question" would be the one wording that is wrong in both directions: it reads
    # as free and it means unavailable.
    from app.ai.chat_store import question_price_paise

    paise = question_price_paise()
    if paise > 0:
        rupees = f"{paise // 100}" if paise % 100 == 0 else f"{paise / 100:.2f}"
        copy["left_none"] = copy["left_none"].format(question=rupees)
        copy["promise"] = copy["promise"].format(free=free, question=rupees)
    else:
        copy["left_none"] = copy["left_none_nowallet"]
        copy["promise"] = copy["promise_nowallet"].format(free=free)
    copy["consent"] = Markup(copy["consent"].format(terms=terms, privacy=privacy))
    return copy
