"""Server-rendered public pages in three language trees (English `/`, Hindi `/hi/`, Marathi `/mr/`).

One system: URLs come from app/web/i18n.py, words from app/web/pages.py (+ content/<lang>.py), and every page is
rendered through `page_context()`, which supplies the language, the self-referencing canonical, the reciprocal
hreflang set, the navigation, the footer and the language switcher. Templates never spell a path: they call
`href("kundali")` (the page in the CURRENT language).

The pages never call the engine or any AI themselves: the browser posts the form to the JSON API (app/api.py) and
static/js/render.js draws the result. The rashifal pages live in app/web/rashifal.py.
"""

import logging
from urllib.parse import quote
import hashlib
import json
import urllib.parse
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from markupsafe import Markup

from app.payments import razorpay
from app import analytics
from app.web import ad_tags, accounts, i18n, pages, product_strip, seo, share_cards, sharing, site, wedding_season
from app.web.example_chart import example_chart
from app.web.policies import POLICY_PAGES, PolicyPage

WEB_DIR = Path(__file__).resolve().parent
STATIC_DIR = WEB_DIR.parent / "static"

TEMPLATES = WEB_DIR / "templates"
templates = Jinja2Templates(directory=TEMPLATES)


def _date_in(value, lang: str = "en") -> str:
    """A date in the reader's own language and calendar words, from the formatter the rashifal pages use.

    The engine speaks ISO, which is right for an engine and wrong on a page: "2027-06-03" asks a Marathi
    reader to parse a format before reading a date. One formatter, so a date cannot be spelled two ways
    on two pages.
    """
    from app.rashifal.i18n import format_date

    if value is None:
        return ""
    return format_date(value if isinstance(value, str) else value.isoformat(), lang)


def _named_in(entity, lang: str = "en") -> str:
    """A graha's or sign's name in the reader's script.

    The engine returns all three spellings - "Jupiter", "Guru", "गुरु" - and the template was printing the
    middle one everywhere, so a Hindi page said "Guru Simha" in Latin letters in the middle of Devanagari.
    English keeps the Sanskrit name, because that is what the English copy on this site already says
    ("Shani", "Guru") and what English-language Vedic astrology uses.
    """
    if not entity:
        return ""
    return entity.get("devanagari") or entity.get("name", "") if lang in ("hi", "mr") \
        else entity.get("name", "")


def _clock(value) -> str:
    """A datetime as the clock a reader reads: 24-hour, to the minute, with no seconds and no timezone.

    The engine works to the second - the Vrishabha lagna starts at 17:54:44 in Delhi - and the second is
    real but it is not what anybody acts on, and printing it invites a precision the sunset convention
    does not support.
    """
    return value.strftime("%H:%M") if value is not None else ""


def _meta(text: str) -> str:
    """A description cut to what a search result shows, at a word boundary.

    WHY THIS IS A FILTER AND NOT 150 REWRITTEN STRINGS. Most pages have a purpose-written meta
    description and those are now inside the limit. The rest DERIVE one from the page's own prose -
    a nakshatra's meaning, a mantra's opening - and that prose is content: shortening 27 nakshatra
    descriptions to 160 characters to suit a meta tag would thin 27 pages to fix a tag. So the tag
    gets a cut version and the page keeps its text.

    Google truncates at roughly 155-160 characters anyway; the difference is that this cuts between
    words and leaves a sentence that reads, instead of stopping mid-syllable. No ellipsis: a
    description ending in "..." reads as a page that ran out, and the cut is invisible in a result
    that was going to be cut regardless.
    """
    # UNESCAPED FIRST, AND THAT IS NOT A DETAIL. The block is captured with {% set %}, so what
    # arrives here is already-escaped markup: Mars&#39; house. Returning a plain string from a
    # filter makes Jinja escape it a second time, and the attribute ends up holding &amp;#39; -
    # which a reader sees as "Mars&#39; house" in the search result. Unescaping here means the cut
    # counts real characters too, so the filter and the test that checks it agree about length.
    import html as _html

    text = " ".join(_html.unescape(str(text or "")).split())
    if len(text) <= 160:
        return text
    cut = text[:160]
    # Back up to the last sentence end if one is close, otherwise to the last space.
    for stop in (". ", "। ", "? ", "! "):
        at = cut.rfind(stop)
        if at >= 110:
            return cut[:at + 1].strip()
    at = cut.rfind(" ")
    return cut[:at].rstrip(" ,;:-") if at > 0 else cut


def _links(text: str) -> "Markup":
    """Turn the bare URLs in a policy paragraph into real links, and escape everything else.

    THE POLICY PAGES CARRY REQUIRED URLS NOW, which they never did before - the YouTube API Services
    terms oblige the privacy page to link to the YouTube terms, to Google's privacy policy and to the
    permissions page where access is revoked. A legal obligation to "provide a link" is poorly met by
    text a reader has to select and paste, so the policy templates run their blocks through here.

    ESCAPE FIRST, THEN LINK. The blocks reach the template unescaped, so this filter owns the escaping
    that `{{ block }}` was doing for it: html.escape, then anchors built on the escaped text, then
    Markup so Jinja does not escape the anchors back into visible tags. Written in that order
    deliberately - linking first and escaping after would escape the markup just built, and escaping
    nothing at all would hand every policy paragraph a hole.

    It is a no-op on text without a URL, which is every other policy block in the file today.
    """
    import html as _html
    import re as _re

    escaped = _html.escape(str(text or ""))

    def _anchor(match: "_re.Match[str]") -> str:
        url = match.group(0)
        # A URL inside brackets or at the end of a sentence collects punctuation that is not part of
        # it: "(https://www.youtube.com/t/terms)." must link the URL and leave the ")." as text.
        trailing = ""
        while url and url[-1] in ").,;:!?'":
            trailing = url[-1] + trailing
            url = url[:-1]
        if not url:
            return match.group(0)
        return f'<a href="{url}" rel="nofollow noopener" target="_blank">{url}</a>{trailing}'

    return Markup(_re.sub(r"https?://[^\s<>\"]+", _anchor, escaped))


templates.env.filters["meta"] = _meta
templates.env.filters["date_in"] = _date_in
templates.env.filters["clock"] = _clock
templates.env.filters["named_in"] = _named_in
templates.env.filters["links"] = _links
router = APIRouter(include_in_schema=False)

FOOTER_LABELS = {
    # Hindi and English only, like the pages themselves; the Marathi footer skips it because
    # i18n.page_langs() decides, not this table.
    "mantra-hub": {"en": "Mantras, chalisas and aartis", "hi": "मंत्र, चालीसा और आरती"},
    "astrology": {"en": "Vedic astrology guide", "hi": "ज्योतिष - पूरी जानकारी",
                  "mr": "ज्योतिष - संपूर्ण माहिती"},
    "panchang": {"en": "Today's panchang", "hi": "आज का पंचांग", "mr": "आजचे पंचांग"},
    "support": {"en": "Support", "hi": "मदद", "mr": "मदत"},
    # THE SEASONAL ONE. The product band only shows what can be BOUGHT, so it will not link this page
    # until the staging flag opens on 10 December - and a page Google has never crawled is a poor place
    # to send paid traffic from the 11th. The band takes over on launch morning; this line can come out
    # when the offer closes at the end of January.
    "varsh-darpan": {"en": "Varshphal 2027", "hi": "वर्षफल 2027", "mr": "वर्षफळ 2027"},
    "nakshatra-hub": {"en": "The 27 nakshatras", "hi": "सत्ताईस नक्षत्र", "mr": "सत्तावीस नक्षत्रे"},
    "numerology": {"en": "Numerology calculator", "hi": "अंक ज्योतिष", "mr": "अंकज्योतिष"},
    "numerology-report": {"en": "Numerology report", "hi": "अंक ज्योतिष रिपोर्ट",
                          "mr": "अंकज्योतिष अहवाल"},
    "kundli-report": {"en": "Detailed kundli report", "hi": "विस्तृत कुंडली रिपोर्ट",
                      "mr": "सविस्तर कुंडली अहवाल"},
    "grahan-year": {"en": "Eclipse dates", "hi": "ग्रहण की तारीखें", "mr": "ग्रहणाच्या तारखा"},
    "offer-2027": {"en": "Your 2027 from your kundli", "hi": "आपका 2027 आपकी कुंडली से",
                   "mr": "तुमचे 2027 तुमच्या कुंडलीवरून"},
    "lo-shu": {"en": "Lo Shu grid", "hi": "लो शू ग्रिड", "mr": "लो शू ग्रिड"},
    "number-check": {"en": "Mobile number numerology", "hi": "मोबाइल नंबर अंक ज्योतिष",
                     "mr": "मोबाइल नंबर अंकज्योतिष"},
    "hindu-calendar": {"en": "Hindu calendar {year}", "hi": "हिंदू कैलेंडर {year}",
                       "mr": "हिंदू दिनदर्शिका {year}"},
    "biodata": {"en": "Marriage biodata maker", "hi": "विवाह बायोडाटा मेकर",
                "mr": "लग्न बायोडाटा मेकर"},
    "biodata-word": {"en": "Biodata format in Word", "hi": "Word में बायोडाटा फ़ॉर्मेट",
                     "mr": "Word मध्ये बायोडाटा फॉरमॅट"},
    "kundli-pdf": {"en": "Kundli PDF", "hi": "कुंडली PDF", "mr": "कुंडली PDF"},
    "rashi-by-name": {"en": "Rashi by name", "hi": "नाम से राशि", "mr": "नावावरून रास"},
    "compare": {"en": "Free kundli sites compared", "hi": "कुंडली वेबसाइटों की तुलना",
                "mr": "कुंडली वेबसाइटची तुलना"},
    # English only, like the blog itself - page_langs() keeps it out of the other two trees.
    "blog": {"en": "Blog", "hi": "Blog", "mr": "Blog"},
}


def _footer_label(key: str, lang: str) -> str:
    label = FOOTER_LABELS[key][lang]
    return label.format(year=i18n.YEAR_PAGES[-1]) if "{year}" in label else label


# NUMEROLOGY IS IN THE HEADER. It was reachable only from the footer and from inside its own pages,
# and /numerology answered 404 - so the second-most-searched section on the site had no way in from
# the chrome. It sits after the four chart calculators and before the horoscope hub.
NAV_KEYS = (*i18n.TOOL_KEYS, "numerology", "rashifal-hub", "consultation")  # header + footer, in this order

#: Nav entries whose label lives in the ui strings rather than in a page copy object.
_UI_LABELLED = {"rashifal-hub": "nav_rashifal", "numerology": "nav_numerology"}
#: ...and those with no `pages` copy object at all, so their blurb comes from ui too. Numerology has
#: its own copy module (app/numerology/copy.py) and no entry in `pages`, which is why raw() raises
#: for it where it returns an object for every other nav key.
_UI_BLURBS = {"numerology": "nav_numerology_blurb"}


def _nav_label(key: str, ui: dict, copy) -> str:
    if key in _UI_LABELLED:
        return ui[_UI_LABELLED[key]]
    return copy.nav_label
#: FOOTER ONLY, not the header: these belong to the whole site rather than to one sign or one tool, and
#: the header has four slots. Without an inbound link they are reachable from the sitemap alone, which is
#: precisely how 42 pages ended up "Discovered - currently not indexed" in the batch before this one.
#: Footer entries whose URL carries a year. The label carries it too, so both move together.
_FOOTER_YEAR_KEYS = frozenset({"hindu-calendar", "grahan-year"})

FOOTER_EXTRA_KEYS = ("astrology", "panchang", "nakshatra-hub", "numerology", "numerology-report",
                     "lo-shu", "number-check", "hindu-calendar", "biodata", "biodata-word",
                     "kundli-pdf", "kundli-report", "grahan-year", "offer-2027",
                     "rashi-by-name", "compare", "blog",
                     # The mantra hub, which is the only inbound link the texts need from the
                     # chrome: the hub lists every released one, and the reachability walk follows
                     # it from there. WITHOUT this entry the pages are reachable from the sitemap
                     # alone, which is exactly how 42 pages became "Discovered - not indexed".
                     "mantra-hub",
                     # SUPPORT, and in the footer rather than the header on purpose: nobody is looking
                     # for it until something has gone wrong, and then they look at the bottom of the
                     # page. It must be in the chrome of EVERY page, because the customer whose report
                     # failed is not on the page they bought it from - they are wherever they landed
                     # when they came back to find out why.
                     "support", "varsh-darpan")


def _static_version() -> str:
    """Short hash of the static files, appended to their URLs so browsers refetch after a deploy."""
    digest = hashlib.sha256()
    for path in sorted(STATIC_DIR.rglob("*")):
        if path.is_file():
            digest.update(path.read_bytes())
    return digest.hexdigest()[:10]


STATIC_VERSION = _static_version()


def _json_ld(data: dict) -> Markup:
    """JSON for a <script type="application/ld+json"> block ("</" escaped so it cannot close the tag)."""
    return Markup(json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/"))


def _style_choices(lang: str) -> str:
    import json

    from app.ai import chat_style

    return json.dumps(chat_style.choices(lang), ensure_ascii=False)


def _free_answers_left(email: str, request=None) -> dict | None:
    """{"free_left", "paid_left"} for this reader, signed in or not, or None if it cannot be read.

    Read here rather than in the browser so the first paint is right: the composer learns the quota from
    its first API call, which is after the page has already made its promise.

    NOT SIGNED IN IS NOW A REAL ANSWER, not a blank. The free allowance is spent against the cookie
    again, so a visitor with no account still has a true number - two before they ask anything, none
    once they have had both - and the page needs it to decide whether a sign-in stands between them
    and a reply. While it does not, the page must not mention signing in at all.
    """
    try:
        from app.ai import chat_store
        from app.web import accounts

        if email:
            with_id = accounts.account_id(email)
        else:
            from app.ai import chat_identity as identity

            with_id = identity.user_id_from_request(request) if request is not None else None
            if not with_id:
                # A browser with no cookie yet has spent nothing, which is the whole allowance.
                from app.ai.config import get_chat_settings

                return {"free_left": get_chat_settings().free_messages, "paid_left": 0}
        row = chat_store.quota_for_user(with_id)
        return row
    except Exception:  # noqa: BLE001 - a promise that cannot be checked falls back to the generic offer
        return None


def _wallet_tiers() -> tuple[int, ...]:
    from app.payments import wallet

    return wallet.QUICK_TOPUP_INR


def _razorpay_configured() -> bool:
    from app.payments import razorpay

    return razorpay.configured()


def _wallet_path(lang: str) -> str:
    return "/wallet" if lang == "en" else f"/{lang}/wallet"


def _wallet_balance_inr(email: str | None) -> int | None:
    """The balance for the header, or None when there is nobody to have one.

    NEVER RAISES INTO A PAGE RENDER. This runs on every page a signed-in visitor loads, including the
    horoscope pages, so a wallet table that is missing or locked must cost the visitor a menu line -
    not the page. The header is the wrong place to discover a database problem.
    """
    if not email:
        return None
    try:
        from app.payments import wallet

        return wallet.balance_paise(email) // 100
    except Exception:  # noqa: BLE001 - deliberately broad; see the docstring
        logging.getLogger(__name__).warning(
            "could not read the wallet balance for the header", exc_info=True)
        return None


def _wallet_module():
    """app.payments.wallet, imported late. The header runs on every page; this module is imported at
    start-up anyway, so this is about import order rather than cost."""
    from app.payments import wallet

    return wallet


def account_menu(request, lang: str, path: str) -> dict | None:
    """What the header shows about the account, on EVERY page.

    None when `CHAT_LOGIN` is off: with the sign-in turned off there is no account to reach, and a link to a
    page that would only turn the visitor away is worse than no link.

    `here` is the path the visitor is on, so signing in returns them to it rather than to somewhere they
    never asked for. `short` is the part of the address before the @ - enough to tell two accounts apart on
    a shared machine, without printing the whole address into the chrome of every page.
    """
    if not site.CHAT_LOGIN:
        return None
    email = accounts.session_email(request)
    return {
        "email": email,
        "short": email.split("@")[0][:18] if email else "",
        "login_path": "/login" if lang == "en" else f"/{lang}/login",
        "orders_path": "/orders" if lang == "en" else f"/{lang}/orders",
        # HELP, IN THE ACCOUNT MENU, which decision 36 asks for: a paying customer should not have
        # to find a policy page to reach a person. Through the registry rather than the pattern the
        # line above uses, because these three paths are not a prefix apart - they are /support,
        # /hi/madad and /mr/madat, and guessing them would 404 two readers in three.
        "support_path": i18n.url_for("support", lang),
        # THE ENTRY THAT MAKES THE WALLET EXIST for a customer. Everything behind it shipped working -
        # ledger, four top-up tiers, the gateway split, the admin screen - and nothing on the site
        # said so: no link, no menu item, no price. The balance is shown rather than just linked,
        # because "Wallet" alone does not tell anyone they have money sitting there.
        #
        # ONE SUM PER SIGNED-IN PAGE RENDER, and only for a signed-in visitor: `email` is None for
        # the anonymous traffic that is nearly all of it, so the query below does not run then.
        "wallet_path": _wallet_path(lang),
        "wallet_inr": _wallet_balance_inr(email),
        # WHAT THE HEADER CHIP'S SHEET OFFERS, from the module that decides it. The four amounts, the
        # floor and the ceiling are wallet.py's, not the template's: a recharge sheet that offered an
        # amount the API refuses would be a dead button, and one that hardcoded the range would go
        # stale the day either end moves. `popular` is a presentation decision and lives here rather
        # than in wallet.py, which has no business knowing which tier we want to nudge towards.
        "wallet_quick_inr": list(_wallet_module().QUICK_TOPUP_INR),
        "wallet_min_inr": _wallet_module().MIN_TOPUP_PAISE // 100,
        "wallet_max_inr": _wallet_module().MAX_TOPUP_PAISE // 100,
        "wallet_popular_inr": 199,
        # NO GATEWAY, NO RECHARGE AFFORDANCE. /api/payments/wallet/topup answers 503 when Razorpay is
        # not configured, so an amount offered then is a button that fails - the same reason the wallet
        # page gates its own tiers on this. The balance still shows: a customer holding one needs to be
        # able to read it whether or not they can add to it today.
        "topup_available": _razorpay_configured(),
        "here": path,
        # Only for an allowlisted address, and only as a link: the page itself answers 404 to everybody
        # else, so this is a convenience rather than the protection.
        "admin_path": "/admin" if accounts.is_admin(email) else None,
    }


@router.get("/cards/{name}")
def share_card(name: str) -> Response:
    """Today's dated share card. See app/web/share_cards.py for why these are not static files."""
    from fastapi.responses import FileResponse

    found = share_cards.serve(name)
    if not found:
        raise HTTPException(status_code=404, detail="no such card")
    target, cache = found
    return FileResponse(target, media_type="image/png", headers={"Cache-Control": cache})


def _guides_for(page_key: str, lang: str) -> list[dict]:
    """Three posts worth reading beside this tool, or [] when the blog has nothing in this tree."""
    from app.blog import pages as blog_pages
    from app.blog import paths as blog_paths

    tool = _GUIDE_TOOLS.get(page_key)
    if tool is None:
        return []
    try:
        return blog_pages.guides_for_tool(tool, lang)
    except Exception:            # the blog is a section of the site, never a reason a tool 500s
        logging.getLogger(__name__).warning(
            "related guides unavailable for %s/%s", page_key, lang, exc_info=True)
        return []


#: WHICH TOOL PAGES CARRY THE BLOCK, and which blog `tool` value each one matches. Not every page:
#: the policy pages and the readings have nothing to say about a guide, and a block that appears
#: everywhere stops being a recommendation.
_GUIDE_TOOLS = {
    "kundali": "kundali", "kundli": "kundali", "matching": "matching",
    "gun-milan-name": "matching", "rashifal-hub": "rashifal-hub", "panchang": "panchang",
    "mangal-dosha": "mangal-dosha", "sade-sati": "sade-sati", "rashifal-year": "rashifal-hub",
}


def page_context(page_key: str | None, lang: str, path: str | None = None, **params) -> dict:
    """Everything base.html needs. `page_key` None = a page outside the registry (order page, error pages)."""
    ui = pages.ui(lang)
    common = pages.common_values(lang)
    if path is None:
        path = i18n.url_for(page_key, lang, **params)
    registered = page_key in i18n.PAGES
    # The birth years the date field offers. Computed here so every page that renders a birth form
    # gets the same range, and so it can never offer a year the validator would refuse.
    import datetime as _dt

    this_year = _dt.datetime.now(_dt.timezone(_dt.timedelta(hours=5, minutes=30))).year
    year_options = list(range(this_year, this_year - 120, -1))
    # The share card for this page, absolute. See app/web/share_cards.py for which card and why PNG.
    card = share_cards.card_path(page_key, lang, params)

    def href(key: str, **kwargs) -> str:
        """Path of a page in the language of the page being rendered."""
        return i18n.url_for(key, lang, **kwargs)

    from app.web import muhurta_routes      # imported here: that module imports page_context from this one

    nav = []
    for key in NAV_KEYS:
        # NUMEROLOGY HAS NO `pages` COPY OBJECT AT ALL - it owns app/numerology/copy.py - so raw()
        # raises for it, and both its label and its blurb come from the ui strings. rashifal-hub is
        # a different case and the two must not be conflated: it HAS a copy object and only its
        # label is special, so skipping raw() for it broke every page with a NoneType error.
        copy = None if key in _UI_BLURBS else pages.raw(key, lang)
        nav.append({"key": key, "label": _nav_label(key, ui, copy),
                    "path": href(key),
                    "blurb": (ui[_UI_BLURBS[key]] if key in _UI_BLURBS
                              else pages.fill(copy.card_blurb, **common)),
                    "current": key == page_key or (key == "rashifal-hub" and str(page_key).startswith("rashifal"))})
    extra_links = []
    for key in FOOTER_EXTRA_KEYS:
        if lang not in i18n.page_langs(key):
            # Some of these exist in one tree only - the English-only kundli page, the Hindi-only
            # dosha guides - so the registry decides, not this list. (The path is deliberately not
            # spelled here: tests/test_no_hardcoded_paths.py scans this file for literals.)
            continue
        # A FOOTER KEY THAT TAKES PARAMETERS NEEDS THEM. Everything else in this list is a fixed
        # page; the Hindu calendar is per year, so it is built for the year the registry publishes
        # rather than guessed - and adding 2028 to i18n.YEAR_PAGES moves this footer link with it.
        # `year_param`, NOT `params`: this loop runs inside page_context, whose own **params holds
        # the page's parameters, and rebinding that name emptied them for every page below - the
        # festival pages raised, and anything that merely READ params would have gone quietly wrong.
        year_param = {"year": i18n.YEAR_PAGES[-1]} if key in _FOOTER_YEAR_KEYS else {}
        extra_links.append({"path": href(key, **year_param), "label": _footer_label(key, lang)})
    return {
        "extra_links": extra_links,
        "marriage_timing_path": (href("marriage-timing")
                                 if lang in i18n.page_langs("marriage-timing") else None),
        "site_name": site.SITE_NAME, "site_tagline": ui["tagline"], "disclaimer": ui["disclaimer"],
        "base_url": site.base_url(), "canonical": site.base_url() + path, "static_version": STATIC_VERSION,
        "payments_enabled": razorpay.configured(),  # pay.js takes over the buy buttons only when keys are set
        "page_key": page_key, "lang": lang, "html_lang": i18n.HTML_LANG[lang], "og_locale": i18n.OG_LOCALE[lang],
        "og_image": i18n.absolute(card), "og_image_alt": ui["card_alt"],
        "year_options": year_options,
        "ui": ui, "href": href, "nav": nav, "home_path": href("home"),
        # THE REPORTS MENU, on every page rather than in each route: a header item wired into eight
        # routes is one wired into seven of them - the same argument the design swap makes above. It
        # is the same builder as the home page band, so the menu's prices cannot disagree with the
        # band's or with the till's.
        "report_menu": product_strip.nav_items(lang),
        # The five styles a chat may answer in, named for this page's language. JSON because the browser
        # reads it off a data attribute; one table, on the server, shared with the replies themselves.
        "style_choices": _style_choices(lang),
        # A FEATURE NOBODY CAN FIND IS A FEATURE NOBODY USES - the same gap the sign-in had until this week,
        # when it existed only inside the AI astrologer. The muhurta finder lives outside the URL registry
        # (app/web/muhurta_routes.py says why), so it cannot be a NAV_KEY; this is its entry point, and it
        # is None whenever `site.MUHURTA` is off, which is also what the template keys on.
        "muhurta_link": ({"path": muhurta_routes.path_for(lang),
                          "label": muhurta_routes.COPY[lang]["heading"]} if site.MUHURTA else None),
        "weekly_label": pages.raw("rashifal-weekly", lang).nav_label,
        # The two the sign-in page links to by name. English-only, like every policy page.
        "terms_path": i18n.url_for("terms", "en"),
        "privacy_path": i18n.url_for("privacy", "en"),
        "policy_links": [{"label": policy.nav_label, "path": i18n.url_for(slug, "en")}
                         for slug, policy in POLICY_PAGES.items()],
        # AGPL §13 source offer in the footer. /about is English-only, like the other policy pages.
        "source_path": i18n.url_for("about", "en"),
        "switcher": i18n.switcher(page_key if registered else None, lang, **(params if registered else {})),
        "alternates": [{"hreflang": code, "href": url}
                       for code, url in (i18n.alternates(page_key, **params) if registered else {}).items()],
    }


def _context(path: str) -> dict:
    """Base context for a bare path (app/hardening.py renders the 404 / 500 pages with it): the language is taken from
    the tree the path is in, so /hi/nope gets a Hindi header and footer."""
    found = i18n.resolve(path)
    if found:
        return page_context(found[0], found[1], **found[2])
    return page_context(None, i18n.lang_of_path(path), path=path)


def respond(request: Request, template: str, context: dict, headers: dict | None = None):
    # The account menu is built HERE rather than in ten routes, for the same reason the design swap is: a
    # header that has to be wired into every route is a header that will be missing from one of them. It
    # needs the request (for the session cookie) and the page's own path (so signing in comes back here),
    # and `respond` is the one place that has both.
    context.setdefault("auth", pages.auth_copy(context.get("lang", "en")))
    context.setdefault("account_menu", account_menu(request, context.get("lang", "en"),
                                                    request.url.path or "/"))
    # THE ADVERTISING TAGS AND THE CONSENT STRIP, here for the reason the account menu is here: a
    # thing wired into every route is a thing that will be missing from one of them, and the one it
    # is missing from would be a page that loads a tracker without having asked. On a site with no
    # Pixel or Ads identifier configured - which is this one until the proprietor supplies them -
    # every value below is empty or False and nothing is rendered.
    context.setdefault("ads", ad_tags.context(request))
    if context["ads"].get("ads_ask_consent"):
        _lang = context.get("lang", "en")
        # The policy exists in English only, and `url_for` raises rather than guessing - so the link
        # is taken from the registry as it actually is. A KeyError here would have been a 500 on
        # every Hindi and Marathi page the moment advertising was switched on.
        _privacy = i18n.PAGES["privacy"].get(_lang) or i18n.PAGES["privacy"]["en"]
        context.setdefault("consent", ad_tags.consent_copy(_lang, _privacy))

    template, context = _preview(request, template, context)
    response = templates.TemplateResponse(request, template, context)
    response.headers["Content-Language"] = context["html_lang"]

    # A PAGE WITH SOMEBODY'S ADDRESS IN IT IS NOT A PAGE A SHARED CACHE MAY KEEP.
    #
    # The account menu renders the signed-in address in full - visibly shortened to the part before the
    # @, but the whole thing is in the `title` attribute so it can be read on hover. Every page carried
    # that, with NO Cache-Control at all and a Vary of "Accept-Encoding" - which does not mention Cookie,
    # so a CDN or a corporate proxy had no reason to tell two readers apart. One person's address could
    # be stored and served to the next person through the same cache.
    #
    # Marked here rather than in each route, for the reason the menu itself is built here: a header that
    # has to be wired into ten routes will be missing from one. Pages for a signed-out visitor are
    # untouched and stay as cacheable as they ever were.
    if (context.get("account_menu") or {}).get("email"):
        response.headers["Cache-Control"] = "private, no-store"
        existing = response.headers.get("Vary")
        response.headers["Vary"] = f"{existing}, Cookie" if existing else "Cookie"

    # AND A PAGE WHOSE CONTENT DEPENDS ON THE CONSENT COOKIE MUST VARY ON IT TOO. The strip is shown
    # to a reader who has not answered and not to one who has, and the identifiers are in the markup
    # only after a yes - so without this a cache could serve a consenting reader's page, tags and
    # all, to somebody who said no. It only engages once advertising is configured, so today's pages
    # are as cacheable as they have always been.
    if context.get("ads", {}).get("ads_configured"):
        existing = response.headers.get("Vary")
        if "Cookie" not in (existing or ""):
            response.headers["Vary"] = f"{existing}, Cookie" if existing else "Cookie"
    response.headers.update(headers or {})
    return response


def _preview(request: Request, template: str, context: dict) -> tuple[str, dict]:
    """Choose between `<name>.html` and `<name>_v2.html`. `site.DESIGN_V2` decides; the query string overrides.

    HERE, in the one funnel every page already goes through, rather than in each route: a design that has to
    be wired into eight routes is a design that will be wired into seven of them. A page with no `_v2`
    template simply keeps its own, so the switch is safe whatever stage the rework is at.

      DESIGN_V2=on (the default)   every page that has a v2 template serves it
      DESIGN_V2=off               every page serves the previous template
      ?design=v2 / ?design=v1     overrides either way, for one request

    `?design=v1` is what makes the rollback checkable: the previous page can be opened on the live site at
    any time without changing a setting. Neither query string needs a canonical of its own - `canonical` is
    built from the PATH in `page_context`, so both spellings already point at the clean URL.

    The extra context is merged only for a page that actually got a v2 template, so an ordinary render pays
    nothing for the switch existing - `design_v2_context` computes the sky panel and reads the catalogue.
    """
    choice = request.query_params.get("design")
    if choice == "v1" or not (site.DESIGN_V2 or choice == "v2"):
        return template, context
    candidate = template.replace(".html", "_v2.html")
    if not (TEMPLATES / candidate).is_file():
        return template, context
    # `v2_is_default` drives the robots meta: while the design is a preview behind a query string it must not
    # be indexed, and once it IS the site it must not carry a noindex. One flag, read in five templates.
    return candidate, {**context, **design_v2_context(context), "v2_is_default": site.DESIGN_V2}


def _page_json_ld(copy: pages.PageCopy, page_key: str, lang: str, ui: dict) -> list[Markup]:
    """WebApplication + BreadcrumbList + FAQPage for a tool page (the FAQ block mirrors the visible FAQ)."""
    path = i18n.url_for(page_key, lang)
    blocks = [_json_ld(seo.web_application(copy.h1, path, copy.meta_description, i18n.HTML_LANG[lang])),
              _json_ld(seo.breadcrumbs([(ui["home"], i18n.url_for("home", lang)), (copy.nav_label, path)]))]
    if copy.faqs:
        blocks.append(_json_ld({**seo.faq_page(copy.faqs), "inLanguage": i18n.HTML_LANG[lang]}))
    return blocks


def offer_2027_cta(lang: str) -> dict | None:
    """The 2027 call to action, or None when OFFER_2027 is off. One import point for every host page."""
    from app.web.offer_2027 import cta

    return cta(lang)


def _more_tools(context: dict, exclude: str) -> list[dict]:
    return [item for item in context["nav"] if item["key"] != exclude]


# ---- home ------------------------------------------------------------------------------------------------


def _rashis_in_zodiac_order(lang: str) -> list[dict]:
    """The twelve as the zodiac runs them, for the prototype's grid and rail picker (see the note below)."""
    labels = pages.get("rashifal-hub", lang).extra
    out = []
    for key in i18n.RASHI_KEYS:
        names = i18n.rashi_names(key, lang)
        out.append({**names, "label": pages.fill(labels["rashi_label"], **names),
                    "sub": pages.fill(labels["rashi_sub"], **names),
                    "path": i18n.url_for("rashifal-reading", lang, rashi=key, period="today")})
    return out


def design_v2_context(context: dict) -> dict:
    """Everything a v2 template needs that the live one does not. Prototype-only; see design_v2.py.

    Built from the PAGE CONTEXT rather than from (lang, copy), because every page has the context and not
    every page has a `copy` of the shape the home page has. The sky panel is engine-only and cached
    (app/web/sky.py): no AI call is made rendering any of these pages, and a None from it drops the panel
    rather than the page.
    """
    from app.payments import catalogue

    from . import design_v2, sky

    lang = context.get("lang") or context.get("html_lang") or "en"
    book = catalogue.item("kundali-report")
    return {
        "v2": design_v2.labels(lang),
        # ZODIAC ORDER, Mesha to Meena, and only here. `rashis` stays in demand order for the live page,
        # where the sequence is crawl priority - the first links on the most linked-to page of the site.
        # A PICKER is a different object: it is scanned by position, a reader knows where their own sign
        # falls in the twelve, and every sign is linked either way, so the ordering that helps a crawler
        # costs a human the one thing the grid is for. Settled in design review, 2026-09-30.
        "rashis_zodiac": _rashis_in_zodiac_order(lang),
        "need_tools": design_v2.NEED_TOOLS,
        "sign_glyph": lambda key: design_v2.SIGN_GLYPHS.get(key, ""),
        "tool_glyph": design_v2.glyph,
        "sky": sky.snapshot(lang),
        # The form's submit label belongs to the kundali tool, because it is the kundali tool's form.
        "kundali_copy": pages.get("kundali", lang),
        # From the catalogue, never typed here - the same rule the pricing page follows.
        "book_price": book.price_inr,
    }


def _add_home_route(lang: str) -> None:
    def home(request: Request):
        from app.web import product_strip

        context = page_context("home", lang)
        copy = pages.get("home", lang)
        labels = pages.get("rashifal-hub", lang).extra
        rashis = []
        for key in i18n.rashis_by_demand(lang):  # SEO map §4: highest-demand rashis first
            names = i18n.rashi_names(key, lang)
            rashis.append({**names, "label": pages.fill(labels["rashi_label"], **names),
                           "sub": pages.fill(labels["rashi_sub"], **names),
                           "path": i18n.url_for("rashifal-reading", lang, rashi=key, period="today")})
        blocks = [_json_ld({**seo.website(), "url": site.base_url() + i18n.url_for("home", lang),
                            "inLanguage": i18n.HTML_LANG[lang]}),
                  _json_ld(seo.organization())]
        if copy.faqs:  # the visible FAQ block, mirrored for search engines exactly as the tool pages do it
            blocks.append(_json_ld({**seo.faq_page(copy.faqs), "inLanguage": i18n.HTML_LANG[lang]}))
        from app.web import offer_2027 as _offer_2027, panchang as _panchang

        context.update(copy=copy, rashis=rashis, json_ld=blocks,
                       # The offers band: what is for sale, with its cover and today's price.
                       product_cards=product_strip.cards(lang),
                       # Today's five limbs. "aaj ka panchang" is one of the largest Hindi astrology
                       # searches there is and the home page had no visible route to the page that
                       # answers it. It is also the only thing here that changes every morning.
                       panchang_strip=_panchang.strip(lang),
                       # The season's own strip, behind OFFER_2027 like every other 2027 insert.
                       banner_2027=_offer_2027.banner(lang))
        # The `?design=v2` prototype is picked up by `respond` itself (see `_preview`), so this route - and
        # every other one - needs to know nothing about it.
        return respond(request, "home.html", context)

    router.add_api_route(i18n.url_for("home", lang), home, methods=["GET"], response_class=HTMLResponse,
                         name=f"home-{lang}")


# ---- the four calculators ------------------------------------------------------------------------------------


#: The tools whose result is a chart, and so the only ones an example chart belongs on.
CHART_TOOLS = frozenset({"kundali", "kundli"})

#: The two doors into the matching engine: by birth details, and by name.
MATCHING_TOOLS = frozenset({"matching", "gun-milan-name"})


def _dosha_guide_for(page_key: str, lang: str) -> dict | None:
    """{href, label} of the long-form guide behind a tool page, or None.

    Driven by the guide's own `tool` field rather than a second list here, so a guide that changes
    which tool it belongs to moves this link with it and cannot leave a stale one behind.
    """
    from app.web import dosha_guides

    for dosha, guide in dosha_guides.GUIDES.items():
        if guide.tool != page_key or lang not in i18n.page_langs("dosha-guide"):
            continue
        copy = dosha_guides.COPY.get(lang, {}).get(dosha)
        if not copy:
            continue
        return {"href": i18n.url_for("dosha-guide", lang, dosha=dosha), "label": copy["h1"]}
    return None


def _biodata_prefill(request) -> dict | None:
    """Partner one, from the opt-in QR on a printed biodata (`?biodata=<token>`).

    FOUR ANSWERS, NOT TWO. A code that was switched off, or that has passed its year, says so - the
    person scanning is holding a piece of paper and "nothing happened" would leave them tapping it
    again. Anything this server did not issue is simply ignored: no error page for a mistyped URL.
    """
    token = (request.query_params.get("biodata") or "").strip()
    if not token:
        return None
    from app.biodata import qr

    answer = qr.read(token)
    if answer["status"] != "ok":
        return {"status": answer["status"], "birth": None}
    birth = answer["birth"]
    # SHAPED FOR THE FIELDS, not passed through. The row keeps an ISO date and a full time because
    # that is how a date and a time are stored; the form is three selects and an <input type=time>,
    # which want a day, a month index, a year and HH:MM. Handing the stored shape straight to the
    # template filled in the name and the city and silently left the date and time blank.
    import datetime as _dt

    try:
        born = _dt.date.fromisoformat(birth["date"])
    except (TypeError, ValueError):
        return {"status": "unknown", "birth": None}
    return {"status": "ok", "birth": {
        "day": born.day, "month": born.month, "year": born.year,
        "time": (birth["time"] or "")[:5],
        "place": birth["place"] or "",
        "person": birth["person"] or "",
    }}


def _add_tool_route(page_key: str, lang: str) -> None:
    spec = pages.TOOLS[page_key]

    def tool_page(request: Request):
        context = page_context(page_key, lang)
        copy = pages.get(page_key, lang)
        context.update(copy=copy, spec=spec, options=pages.purchase_offers(page_key, copy, lang),
                       more_tools=_more_tools(context, page_key),
                       # The TOOL's own page, with no result in it - see app/web/sharing.py.
                       share=sharing.share(i18n.url_for(page_key, lang), "kundli", lang),
                       # THE BIRTH-TIME WINDOW, on single-birth tools only. A matching form takes two
                       # births, and a window on each would multiply into possibilities nobody can
                       # read. The engine is app/engine/time_window.py.
                       window_allowed=spec.form != "pair",
                       # THE LABELLED EXAMPLE CHART, on the two tools whose output is a chart. Drawn
                       # by the same function that will draw the reader's own, so the thing teaching
                       # them to read it cannot drift from the thing they get. Inline rather than an
                       # image file: an SVG behind <img> cannot reach the site's webfont and renders
                       # Devanagari as boxes on a device with no face of its own.
                       example_chart=(example_chart(lang) if page_key in CHART_TOOLS else None),
                       # THE 36-GUNA TABLE, on the two matching doors. "36 gun milan table" is its
                       # own search, and the table is also what a result page lifts.
                       # The two dosha guides, by path, for the result to link when one appears.
                       **({"dosha_guides": {
                           "nadi": i18n.url_for("match-dosha", lang, dosha="nadi"),
                           "bhakoot": i18n.url_for("match-dosha", lang, dosha="bhakoot")},
                           # BY INDEX, because the koota's NAME differs per tree. Row 6 is bhakoot
                           # and row 7 is nadi in every language's table, and a test pins that.
                           "koot_guides": {
                               6: i18n.url_for("match-dosha", lang, dosha="bhakoot"),
                               7: i18n.url_for("match-dosha", lang, dosha="nadi")}}
                          if page_key in MATCHING_TOOLS else {}),
                       # THE SIBLING TOOL, linked from each door to the other. Without this the three
                       # by-name pages were reachable only from the sitemap - which the orphan guard
                       # caught - and an orphan page is the one thing a page built for a search term
                       # must not be.
                       **({"related_tool": (
                           {"href": i18n.url_for("matching", lang),
                            "label": pages.content(lang).BY_DETAILS_LINK}
                           if page_key == "gun-milan-name" else
                           {"href": i18n.url_for("gun-milan-name", lang),
                            "label": pages.content(lang).BY_NAME_LINK})}
                          if page_key in MATCHING_TOOLS else {}),
                       # RELATED GUIDES: the reverse of the term links. Every post names the tool it
                       # is about, so this is that field read backwards - and it is the only link
                       # from a tool page into the blog, which otherwise only ever links outward.
                       related_guides=_guides_for(page_key, lang),
                       # THE DOSHA GUIDE FOR THIS TOOL, where one exists in this tree. The guides
                       # link to the tool ("check it free") and to each other; nothing on the site
                       # linked INTO the group, so all three Hindi /dosh/ pages were reachable from
                       # the sitemap and nowhere else. This is the one link in, and the guides'
                       # own cross-links carry a reader to the other two from there.
                       dosha_guide_link=_dosha_guide_for(page_key, lang),
                       **({"koot_table": pages.content(lang).KOOT_TABLE,
                           "koot_heading": pages.content(lang).KOOT_HEADING,
                           "koot_note": pages.content(lang).KOOT_NOTE}
                          if page_key in MATCHING_TOOLS else {}),
                       # Only on the matching page, and only when the Sun is about to enter Dhanu or is
                       # in it. None the rest of the year, and the template renders nothing: a seasonal
                       # block that is always there is not seasonal, it is furniture.
                       wedding_season=(wedding_season.block(lang) if page_key == "matching" else None),
                       # THE 2027 OFFER, on the KUNDLI tools only. render.js builds the result, so
                       # this reaches it as attributes on #result rather than as markup. Offered
                       # where a chart has just been cast - a matching or dosha result is a
                       # different question and gets nothing. Behind OFFER_2027.
                       offer_2027=(offer_2027_cta(lang)
                                   if page_key in ("kundali", "kundli", "sidereal") else None),
                       # A BIODATA'S QR LANDS HERE. The code on a printed marriage biodata resolves
                       # to this page with the first person already filled in, which is the whole
                       # reason somebody ticked the box - and the token is read, never the details,
                       # because the link a camera scanned must not carry them.
                       biodata_prefill=(_biodata_prefill(request)
                                        if page_key in MATCHING_TOOLS else None),
                       json_ld=_page_json_ld(copy, page_key, lang, context["ui"]))
        return respond(request, "tool.html", context)

    router.add_api_route(i18n.url_for(page_key, lang), tool_page, methods=["GET"], response_class=HTMLResponse,
                         name=f"{page_key}-{lang}")


# ---- panchang --------------------------------------------------------------------------------------------------
# Registered from its own module, which owns the copy, the view model and the city memory. The router and
# the shared context builder are passed in rather than imported there, because that module must not
# import this one back: app.web.rashifal already does and the pair is a circular import waiting to happen.
def _add_panchang_routes() -> None:
    from app.web import panchang as panchang_pages

    panchang_pages.add_routes(router, page_context, respond, _json_ld)


# ---- AI consultation -------------------------------------------------------------------------------------------


def _add_consultation_route(lang: str) -> None:
    def consultation_page(request: Request):
        """AI consultation chat (Phase 5). The page talks to /api/consultation/* via static/js/chat.js; the chat
        session is started in the page's language (app.js sends `language`)."""
        context = page_context("consultation", lang)
        copy = pages.get("consultation", lang)
        offer = pages.chat_offer()
        # WHICH SECTION OF A READING SENT THEM. The ask links under each rashifal section arrive with
        # ?topic=career and the like, and the funnel already counts the arrival itself at "AI astrologer
        # opened" - this adds which topic did the sending.
        #
        # IT IS RECORDED AS AN EVENT, NOT A VISIT, DELIBERATELY. site_visits stores "path only, never the
        # query string", which is a privacy rule of that table and not an oversight, so the topic is not
        # smuggled in there. An event is the other half of the module's own division of labour - what the
        # software did - and `detail` is documented as structural and never prose. The value is checked
        # against a fixed set of six before it is stored, so an arbitrary string in a crafted URL cannot
        # put anything of its own choosing into the table.
        # Imported here, not at module scope: app.web.rashifal imports from this module, so a top-level
        # import of it is a circular one and the app does not start.
        from app.web.rashifal import ASK_TOPICS

        topic = (request.query_params.get("topic") or "").strip().lower()
        if topic in ASK_TOPICS:
            analytics.record_event("rashifal", "ask-click", detail=topic, lang=lang)
        # The page has to KNOW whether a sign-in stands between the reader and the chat, because the form
        # must say so before it is filled rather than after it is submitted. Both flags are read per request,
        # so `CHAT_LOGIN=off` takes the notice away with the gate.
        from app.web import accounts

        email = accounts.session_email(request) if site.CHAT_LOGIN else None
        signed_in = bool(email) if site.CHAT_LOGIN else True
        # WHAT THIS READER ACTUALLY HAS, not what a first-time visitor is offered. The page promised "your
        # first 2 questions are free" to somebody who had spent both of theirs, next to a paywall card
        # saying they were used - which reads as a fresh allowance that then refuses to work. None for a
        # visitor who is not signed in: they genuinely do get the offer.
        # Signed out is read too, now that two answers are genuinely free without an account.
        chat_left = _free_answers_left(email, request)
        # A SIGN-IN IS ONLY MENTIONED WHEN ONE IS ACTUALLY IN THE WAY. The page used to show the
        # sign-in prompt, and an "ask first, sign in second" box, to every signed-out visitor - which
        # is what met the 484 people a month arriving from chatgpt.com before they had seen a word.
        free_now = (chat_left or {}).get("free_left", 0) + (chat_left or {}).get("paid_left", 0)
        chat_gate_now = bool(site.CHAT_LOGIN and not signed_in and not free_now)
        # ARRIVED FROM A NUMEROLOGY PAGE. ?numerology=1 carries the name, the date and the question
        # the reader tapped, so this page can start a consultation from a name and a date of birth
        # and never ask for a birth time or a city - which is what every numerology CTA used to do,
        # losing the reader's numbers and their question on the way.
        #
        # The date is VALIDATED HERE rather than trusted into the form: a hand-edited ?date=
        # should leave the fields empty for the reader to fill, not prefill something impossible.
        numerology_start = None
        if (request.query_params.get("numerology") or "").strip() in ("1", "true", "yes"):
            import datetime as _dt

            raw = (request.query_params.get("date") or "").strip()
            try:
                born = _dt.date.fromisoformat(raw) if raw else None
            except ValueError:
                born = None
            numerology_start = {
                "name": " ".join((request.query_params.get("name") or "").split())[:60],
                "date": born.isoformat() if born else "",
                "day": born.day if born else "",
                "month": born.month if born else "",
                "year": born.year if born else "",
                "question": " ".join((request.query_params.get("q") or "").split())[:400],
            }
        # THE PAYWALL CARD MATCHES THE CONSULTATION THIS PAGE IS ABOUT. A numerology consultation is
        # started from a name and a date, so it cannot cast a chart and is sold questions only, at
        # Rs 29 for 3 and Rs 119 for 10. Offering it the chart tiers advertised a bundled Kundali
        # report it cannot produce - and the purchase raised KeyError('time') at the till.
        offers_key = "consultation-numerology" if numerology_start else "consultation"
        context.update(copy=copy, endpoint=pages.CONSULTATION_ENDPOINT, chat_left=chat_left,
                       numerology_start=numerology_start,
                       numerology_endpoint="/api/consultation/start-numerology",
                       options=pages.purchase_offers(offers_key, copy, lang),
                       chat_pack_messages=offer["pack_messages"],
                       chat_free_messages=offer["free_messages"], more_tools=_more_tools(context, "consultation"),
                       auth=pages.auth_copy(lang), chat_login_required=chat_gate_now, signed_in=signed_in,
                       login_path="/login" if lang == "en" else f"/{lang}/login",
                       chat_path=i18n.url_for("consultation", lang),
                       # THE PAYWALL'S REPLACEMENT FOR THE WITHDRAWN PACKS. Read from the code that
                       # validates them, so a button the API would refuse cannot be rendered.
                       quick_amounts=list(_wallet_tiers()), wallet_path=_wallet_path(lang),
                       topup_available=_razorpay_configured(),
                       json_ld=_page_json_ld(copy, "consultation", lang, context["ui"]))
        # THE THREE AI ASTROLOGERS. `persona_face` is passed as a callable rather than rendered
        # into strings here so the template asks for exactly the three it draws.
        from app.ai import personas as _personas
        from app.web import persona_faces as _faces

        context.update(personas=_personas.cards(lang),
                       persona_copy=_personas.COPY.get(lang, {}),
                       persona_face=_faces.face)
        return respond(request, "consultation.html", context)

    router.add_api_route(i18n.url_for("consultation", lang), consultation_page, methods=["GET"],
                         response_class=HTMLResponse, name=f"consultation-{lang}")


for _lang in i18n.LANGS:
    _add_home_route(_lang)
    for _key in i18n.TOOL_KEYS:
        _add_tool_route(_key, _lang)
    _add_consultation_route(_lang)


def _add_marriage_timing_routes() -> None:
    from app.web import marriage_timing

    marriage_timing.add_routes(router, page_context, respond, _json_ld)


_add_panchang_routes()
def _add_astrology_guide_routes() -> None:
    from app.web import astrology_guide

    astrology_guide.add_routes(router, page_context, respond, _json_ld)


_add_marriage_timing_routes()

# Calculators that exist in some trees only. Driven by page_langs rather than LANGS, so adding a language to
# one of these in the registry is all it takes to serve it.
for _key in i18n.EXTRA_TOOL_KEYS + i18n.EN_ONLY_TOOL_KEYS:
    for _lang in i18n.page_langs(_key):
        _add_tool_route(_key, _lang)


def language_home_without_slash(request: Request):
    return RedirectResponse(request.url.path + "/", status_code=301)


for _prefix in i18n.LANG_PREFIX.values():  # a language home typed without its trailing slash
    if _prefix:
        router.add_api_route(_prefix, language_home_without_slash, methods=["GET", "HEAD"], name=f"slash:{_prefix}")


# ---- legacy URLs of the pre-SEO-map site: permanent, single-hop redirects ------------------------------------------


def legacy(request: Request):
    target = i18n.legacy_redirect(request.url.path, request.url.query)
    if target is None:
        raise HTTPException(status_code=404, detail="not found")
    return RedirectResponse(target, status_code=301, headers={"Cache-Control": "public, max-age=86400"})


for _pattern in i18n.LEGACY_ROUTE_PATTERNS:
    router.add_api_route(_pattern, legacy, methods=["GET", "HEAD"], name=f"legacy:{_pattern}")


# ---- order page: platform's flow, rendered in the ORDER's language -------------------------------------------------


@router.get("/api/account/email")
def account_email(request: Request, response: Response) -> dict:
    """The signed-in address, for prefilling checkout. Never cached, never in a page.

    WHY AN ENDPOINT AND NOT A DATA ATTRIBUTE. The account chrome deliberately prints only the part
    before the @ (see `_account`), and tool pages carry no Cache-Control of their own - so an address
    rendered into one could be held by a shared cache and handed to the next person through it. This is
    marked private and no-store and answers only the cookie that asked.

    `null` for a signed-out visitor, which is not an error: checkout works without an account and the
    panel simply asks for the address as it always did.
    """
    response.headers["Cache-Control"] = "private, no-store"
    return {"email": accounts.session_email(request) if site.CHAT_LOGIN else None}


def _support_path(lang: str, order_id) -> str:
    """The support form's URL, naming the order when the order has an id to name."""
    base = i18n.url_for("support", lang)
    return f"{base}?order={quote(str(order_id))}" if order_id else base


@router.get("/order/{token}", response_class=HTMLResponse, name="order")
def order_page(token: str, request: Request):
    """Permanent "your purchase" page (Phase 6). Only paid orders have one; the token is the credential.

    Every word of it comes from app/payments/order_page.py (platform), in the language stored on the order - the report
    language the buyer chose, or the language of the consultation. Its first-paint status texts are tested to equal what
    pay.js shows after its refresh, including the consultation bundle (questions + the included Kundali PDF). Header,
    footer, <html lang> and Content-Language follow the same language; the page is outside the registry (no hreflang,
    never indexed)."""
    from app.payments import order_page as order_text
    from app.payments import service, store

    order = store.by_token(token) if 20 <= len(token) <= 80 else None
    if order is None or order["status"] != "paid":
        raise HTTPException(status_code=404, detail="order not found")
    view = service.status(order, reveal_token=True)  # also restarts a due / interrupted report job
    page = order_text.context(order, view)
    context = page_context(None, page["lang"], path=f"/order/{token}")
    context.update(view=view, token=token, order=page, info=page["info"], paid_on=page["paid_on"],
                   language_name=page["language_name"], consultation_path=i18n.url_for("consultation", page["lang"]),
                   # "Problem with this order?" - the order carried in the query string so the
                   # support form opens already naming it. The customer who prompted decision 36
                   # had a failed order and no way to tell us WHICH one without typing an id out
                   # of a payment e-mail.
                   # NAMED ONLY IF THERE IS A NAME. `order["id"]` raised a KeyError on every order
                   # that does not carry one, and this is the page a customer opens from the e-mail
                   # AFTER paying - the one page where a 500 costs the most trust. The same rule the
                   # purchase value below follows: a support link that cannot name the order is
                   # worth having; a crash instead of the page is not.
                   support_path=_support_path(page["lang"], order.get("id")))

    # THE PURCHASE EVENT'S VALUE, AND THE ONLY PAGE THAT SETS IT. This route has already refused
    # anything whose status is not "paid", so reaching this line means money actually changed hands.
    # The amount comes from the ORDER, in rupees, because that is what was charged - a number worked
    # out in the browser is a number a reader can edit, and a conversion value that disagrees with
    # the receipt makes every report built on it wrong.
    #
    # It is a page nobody lands on twice by accident: not a thank-you redirect reachable with the
    # back button, but a tokenised order page. A RELOAD USED TO COUNT TWICE, which this comment
    # called a known and accepted limit of client-side tracking. Decision (44) does not accept it,
    # and it is right not to: both partners dedupe if they are given a stable id for the event, so
    # `purchase_id` carries the ORDER id to Meta as eventID and to Google as transaction_id. The
    # same order reported twice is then one conversion, however many times the page is opened.
    # NOT EVERY PAID ORDER CARRIES `amount_paise` - the question packs and the bundle do not, and
    # assuming it did raised a KeyError on fifteen order-page tests. A missing amount means NO
    # purchase event, which is the right way round: a conversion that is never reported costs a row
    # in a dashboard, and one reported with a made-up value corrupts every decision taken on it.
    _paise = order.get("amount_paise")
    if _paise:
        context["purchase_value"] = f"{int(_paise) / 100:.2f}"
        context["purchase_currency"] = (order.get("currency") or "INR").upper()
        # THE ORDER ID AND NOTHING ELSE. It is the one identifier both partners need to dedupe, and
        # it is not personal: no name, no birth details, no e-mail, no phone goes into any event.
        context["purchase_id"] = str(order.get("id") or "")
    return respond(request, "order.html", context, {"Cache-Control": "private, no-store",
                                                    "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer"})


# ---- correcting a paid order's birth details ---------------------------------------------------------------------
#
# A customer paid Rs 99 for a report whose birth date was the day they paid, it failed six times, and
# nothing on the site could take a corrected date - the only repair path was an admin script limited to
# numerology orders. Their choices were a refund or an e-mail. This is the third one: the report they
# actually wanted, from the link already in their inbox, with nothing more to pay.


def _order_fix_context(token: str, request: Request, *, error: str = "", done: bool = False):
    """Shared by the GET and the POST, so both render from one set of rules."""
    from app.payments import order_fix, store

    order = store.by_token(token) if 20 <= len(token) <= 80 else None
    if order is None:
        raise HTTPException(status_code=404, detail="order not found")
    lang = order["language"] if order["language"] in ("en", "hi", "mr") else "en"
    words = order_fix.words(lang)
    # `done` SKIPS THIS CHECK, and it has to. The correction has just put the order back to
    # 'pending', so why_not would answer NOT_FAILED - "your report is still being made" - and the
    # template shows a blocked reason in preference to anything else, so the customer who had just
    # fixed their date would never see the thank-you.
    reason = None if done else order_fix.why_not(order)
    blocked = words[reason].format(support_email=site.SUPPORT_EMAIL) if reason else ""
    context = page_context(None, lang, path=f"/order/{token}/fix")
    # `copy` EXISTS ONLY TO BE EMPTY. person_fields reads exactly three things from it - name_hint and
    # the two name_placeholders - each already guarded, but it dereferences copy.extra before the
    # guard can help, so the name must resolve to something. This page is deliberately outside the
    # page registry (noindex, no hreflang, like /order/{token} itself), so it has no registry copy to
    # pass: pages.get("kundli", lang) works in English and raises KeyError in hi and mr, because the
    # registry is keyed by each language's own slug. An empty mapping is the honest answer - Jinja
    # resolves copy.extra by item lookup and the placeholders fall back to undefined, which is what
    # the guards are for.
    # NOT f"/order/{token}": app/payments/routes.public_paths is where that path is built, and
    # tests/test_no_hardcoded_paths.py exists to stop a second place deciding what it looks like.
    from app.payments.routes import public_paths

    context.update(words=words, token=token, blocked=blocked, error=error, done=done,
                   order_path=public_paths(token)["order"], copy={"extra": {}})
    return order, context


def _order_fix_response(request: Request, context: dict):
    return respond(request, "order_fix.html", context, {"Cache-Control": "private, no-store",
                                                        "X-Robots-Tag": "noindex, nofollow",
                                                        "Referrer-Policy": "no-referrer"})


@router.get("/order/{token}/fix", response_class=HTMLResponse, name="order_fix")
def order_fix_page(token: str, request: Request):
    _order, context = _order_fix_context(token, request)
    return _order_fix_response(request, context)


@router.post("/order/{token}/fix", response_class=HTMLResponse)
async def order_fix_submit(token: str, request: Request):
    """Replace the birth details and put the order back in the queue. Never takes money.

    PARSES THE BODY ITSELF, with urllib. FastAPI's Form(...) needs python-multipart, which this
    project does not have, and a new runtime dependency for one page - to be installed on a live
    server during a hotfix - is not a trade worth making. I first wrote this as `await request.form()`
    believing Starlette needed that package only for multipart bodies; it asserts on it for urlencoded
    ones too. Three short fields do not need a library.

    THE SAME TWO GATES THE SALE HAS, in the same order. `BirthDetails` resolves the city and refuses a
    place it does not know, so this cannot write a latitude the API would never have accepted; then
    `birth_date_refusal` refuses a date that cannot be a date of birth - which is the whole reason this
    page exists, and would be an absurd thing for it to accept.
    """
    from pydantic import ValidationError

    from app.ai.report import today_ist
    from app.api import BirthDetails
    from app.payments import order_fix, service
    from app.payments.routes import birth_date_refusal

    order, context = _order_fix_context(token, request)
    if context["blocked"]:
        return _order_fix_response(request, context)

    # A cap before reading, because request.body() reads whatever was sent. Three fields and a name
    # are a few hundred bytes; 8 KB is generous and is not a budget anybody needs to tune.
    if int(request.headers.get("content-length") or 0) > 8192:
        raise HTTPException(status_code=413, detail="too large")
    body = (await request.body()).decode("utf-8", "replace")
    posted = {k: v for k, v in urllib.parse.parse_qsl(body, keep_blank_values=True)}
    words = context["words"]
    try:
        birth = BirthDetails(date=str(posted.get("date") or ""), time=str(posted.get("time") or ""),
                             city=str(posted.get("city") or "").strip())
    except ValidationError:
        # Not echoed back: a pydantic message is English, mentions field paths, and would be the one
        # piece of this page a Marathi customer could not read.
        context["error"] = words["intro"]
        return _order_fix_response(request, context)

    refusal = birth_date_refusal(birth.date, today=today_ist(), language=order["language"])
    if refusal:
        context["error"] = refusal
        return _order_fix_response(request, context)

    from app.payments import store

    order_fix.apply_correction(order, birth)
    # Re-read, because apply_correction has just changed the row this order dict came from: handing
    # the stale copy to fulfil would be asking it to deliver the details that failed.
    service.fulfil(store.get_order(order["id"]))
    _order, done_context = _order_fix_context(token, request, done=True)
    return _order_fix_response(request, done_context)


# ---- policy / trust pages (English only; linked from all three footers) --------------------------------------------


def _price_rows() -> list[str]:
    """The pricing page's product list, built from the catalogue at render time: one bullet per product.

    Razorpay refused international payments on 2026-09-29 for having no "Pricing of services" page. The
    prices were on the product pages all along; what did not exist was one page a reviewer could open. This
    builds it from `catalogue.all_items()`, so a new product appears here the day it is priced and a price
    change reaches this page without anyone remembering to edit it.
    """
    from app.payments import catalogue, gst

    return [f"{entry.name} - Rs {entry.price_inr} (includes Rs {gst.money(entry.gst.gst_paise)} GST)"
            for entry in catalogue.all_items() if entry.product not in _NOT_YET_ON_SALE]


#: PRICED AND READY, BUT WITH NO DOOR YET. This page is built from the catalogue so a new product
#: appears the day it is priced - which is right, and which also means a product priced before a
#: reader can buy it would be advertised with no way to act on it.
#:
#: The numerology report is in that state: the product, the order path and the writer all work, and
#: there is no landing page with a buy button on it yet. It is NOT marked `sold=False` in the
#: catalogue, because that means "honoured for existing orders, not offered any more" - a different
#: thing, and it would also stop the order API working at all.
#:
#: TAKE A PRODUCT OUT OF THIS SET THE DAY ITS PAGE SHIPS. A product that stays here quietly is a
#: product nobody can find. The numerology report came out the day its page did; the set is empty
#: and stays here for the next product that is priced before it has a door.
_NOT_YET_ON_SALE: frozenset[str] = frozenset()


def _add_policy_route(page: PolicyPage) -> None:
    def policy_page(request: Request):
        fields = {"site_name": site.SITE_NAME, "legal_entity": site.LEGAL_ENTITY, "legal_address": site.LEGAL_ADDRESS,
                  "support_email": site.SUPPORT_EMAIL, "support_phone": site.SUPPORT_PHONE,
                  "jurisdiction": site.JURISDICTION, "policies_updated": page.updated or site.POLICIES_UPDATED,
                  "source_url": site.SOURCE_URL, "gstin": site.GSTIN,
                  # computed at render time so "no phone" reads as a sentence rather than an empty bullet
                  "gstin_line": site.gstin_line(), "support_phone_line": site.support_phone_line(),
                  "contact_details": site.contact_details()}

        def fill(block):
            # READ FROM THE CATALOGUE, never written into the copy. app/payments/catalogue.py is the only
            # place a price exists, and tests/test_pages_i18n.py fails any page showing a rupee figure that
            # disagrees with it - so a pricing page with the numbers typed in would be wrong the first time a
            # price moved, which is exactly what it must never be. It is the one field that is a LIST of
            # products rather than a sentence, so it renders as a bullet list: seven products joined into one
            # paragraph is not something a reviewer, or a customer, reads.
            if block == "{price_table}":
                return _price_rows()
            if isinstance(block, str):
                return block.format(**fields)
            # a table block is rows of cells, and a cell is filled like any other string
            if block and not isinstance(block[0], str):
                return tuple(tuple(cell.format(**fields) for cell in row) for row in block)
            # a bullet that fills to nothing (an optional detail this business does not have) is dropped
            return [filled for item in block if (filled := item.format(**fields).strip())]

        context = page_context(page.slug, "en")
        # the description is filled like every other block: a policy page that named the brand in its
        # <meta> used to print the placeholder itself, because the template read it straight off the page
        context.update(page=page, meta_description=page.meta_description.format(**fields),
                       h1=page.h1.format(**fields), intro=page.intro.format(**fields),
                       sections=[{"heading": section.heading, "blocks": [fill(block) for block in section.blocks]}
                                 for section in page.sections],
                       json_ld=[_json_ld(seo.breadcrumbs([("Home", "/"), (page.nav_label, page.path)]))])
        return respond(request, "policy.html", context)

    router.add_api_route(i18n.url_for(page.slug, "en"), policy_page, methods=["GET"], response_class=HTMLResponse,
                         name=page.slug)


for _policy in POLICY_PAGES.values():
    _add_policy_route(_policy)
_add_astrology_guide_routes()


def _add_nakshatra_routes() -> None:
    from app.web import nakshatra_pages

    nakshatra_pages.add_routes(router, page_context, respond, _json_ld)


_add_nakshatra_routes()


def _add_gochar_routes() -> None:
    from app.web import gochar_pages

    gochar_pages.add_routes(router, page_context, respond, _json_ld)


_add_gochar_routes()


def _add_numerology_routes() -> None:
    from app.numerology import pages as numerology_pages

    numerology_pages.add_routes(router, page_context, respond, _json_ld)

    from app.biodata import pages as biodata_pages

    biodata_pages.add_routes(router, page_context, respond, _json_ld)

    from app.web import muhurat_year

    muhurat_year.add_routes(router, page_context, respond, _json_ld)

    from app.web import calendar_pages

    calendar_pages.add_routes(router, page_context, respond, _json_ld)

    from app.web import mantra_pages

    # EVERY MANTRA ROUTE IS REGISTERED NOW, including the ones whose release date is weeks away:
    # they answer 404 until the date and start answering on it, with no deploy and no restart.
    mantra_pages.add_routes(router, page_context, respond, _json_ld)


_add_numerology_routes()


def _add_dosha_guide_routes() -> None:
    from app.web import dosha_guides

    dosha_guides.add_routes(router, page_context, respond, _json_ld)


_add_dosha_guide_routes()


def _add_love_and_name_routes() -> None:
    from app.web import love_and_name

    love_and_name.add_routes(router, page_context, respond, _json_ld)


_add_love_and_name_routes()


def _add_kundli_pdf_routes() -> None:
    from app.web import kundli_pdf_page

    kundli_pdf_page.add_routes(router, page_context, respond, _json_ld)

    from app.web import kundli_report_page

    kundli_report_page.add_routes(router, page_context, respond, _json_ld)

    from app.web import offer_2027

    offer_2027.add_routes(router, page_context, respond, _json_ld)

    from app.web import grahan_pages

    grahan_pages.add_routes(router, page_context, respond, _json_ld)

    from app.web.video_feed import router as video_feed_router

    router.include_router(video_feed_router)


_add_kundli_pdf_routes()


def _add_compare_routes() -> None:
    from app.web import compare_page

    compare_page.add_routes(router, page_context, respond, _json_ld)


_add_compare_routes()
