"""The 2027 offer page, and the flagged calls to action that point at it.

A SEASONAL ENTRY POINT FOR A PRODUCT THAT ALREADY EXISTS. December and January are the peak for 2027
searches; the Rs 299 detailed report and the Rs 59 concise one already contain the year, and this
page is framed on it. There is no new product, no new price and no new fulfilment path - which is
also why there is nothing new to test at the till.

IT LINKS TO /detailed-kundli-report RATHER THAN REPEATING IT. Two pages both chasing "kundli report"
would compete with each other; this one is aimed at the YEAR and hands over to the evergreen product
page for the chapter list.

THE WINDOW COUNT IS COMPUTED, like the report page's chapter count. "{windows} windows, each one
dated" is a claim about the product, so it is asked of the engine for a synthetic chart rather than
typed - if the timeline's shape changes, the page changes with it.
"""

from __future__ import annotations

import datetime as dt
from functools import lru_cache

from fastapi import Request

from app.web import i18n, site
from app.web.offer_2027_copy import COPY

def banner(lang: str) -> dict:
    """The home page's 2027 strip. {} when the season is off, so the flag removes it with everything else.

    ONE SENTENCE OF THE PAGE'S OWN LEDE, not a rewrite. The lede's first sentence is the whole
    argument - that every other 2027 forecast was written for a twelfth of the country - and a
    banner that said something the page does not would go stale without anybody noticing.
    """
    if not site.OFFER_2027 or lang not in COPY:
        return {}
    words = COPY[lang]
    lede = str(words["lede"]).strip()
    for stop in (". ", "। ", "? "):
        if stop in lede:
            lede = lede.split(stop)[0] + stop.strip()
            break
    return {"heading": words["h1"], "lede": lede, "cta": words["cta"],
            "href": i18n.url_for("offer-2027", lang)}



@lru_cache(maxsize=1)
def year_ahead_windows() -> int:
    """How many dated windows the year-ahead chapter holds, asked of the engine.

    Computed once per process from a synthetic chart: the COUNT is a property of the timeline's
    shape rather than of whose chart it is, and nothing about that chart reaches the reader. A
    failure falls back to the number observed on 1 December 2026 rather than breaking a page.
    """
    try:
        from app.ai.book_report import build_book_data
        from app.engine.chart import compute_chart

        chart = compute_chart(dt.date(2000, 1, 1), dt.time(10, 30), 19.0728, 72.8826, "Asia/Kolkata")
        timeline = build_book_data(chart, "en", dt.date.today(), "detailed")[0]["timeline"]
        found = len((timeline.get("current_year") or {}).get("window_indexes") or ())
        return found or 13
    except Exception:                      # noqa: BLE001 - a landing page is not worth a 500
        return 13


def cta(lang: str) -> dict | None:
    """The one-line call to action for the pages that already rank, or None when the flag is off.

    Returned as data rather than rendered here so every host page places it in its own markup - a
    year page puts it under its chart block, the calendar page in its nav row - and none of them has
    to know about the flag.
    """
    if not site.OFFER_2027:
        return None
    words = COPY[lang]
    return {"href": i18n.url_for("offer-2027", lang), "label": words["h1"],
            "line": words["lede"].split(".")[0] + "."}


def add_routes(router, page_context, respond, _json_ld) -> None:
    for lang in i18n.PAGES["offer-2027"]:
        _add(router, page_context, respond, _json_ld, lang)


def _add(router, page_context, respond, _json_ld, lang: str) -> None:
    path = i18n.url_for("offer-2027", lang)

    def offer_page(request: Request):
        from app.payments import catalogue
        from app.web import seo

        price = catalogue.item("kundali-report").price_inr
        simple = catalogue.item("kundali-report-simple")
        fill = {"price": price, "price_simple": simple.price_inr if simple else price,
                "windows": year_ahead_windows()}
        words = {key: (value.format(**fill) if isinstance(value, str)
                       else tuple(item.format(**fill) for item in value) if key == "what_points"
                       else value)
                 for key, value in COPY[lang].items() if key != "faqs"}
        faqs = tuple((question.format(**fill), answer.format(**fill))
                     for question, answer in COPY[lang]["faqs"])

        context = page_context("offer-2027", lang)
        context.update(
            words=words, faqs=faqs, price=price,
            kundali_href=i18n.url_for("kundali", lang),
            report_href=i18n.url_for("kundli-report", lang),
            year_hub_href=i18n.url_for("rashifal-year-hub", lang, year=i18n.YEAR_PAGES[0]),
            # THERE IS NO SEPARATE WITHOUT-TIME PAGE, and I wrote the copy as though there were.
            # What exists is a birth-time WINDOW on the chart form itself - give a range of hours
            # and the engine reads only what a range can support. So the link goes to the chart
            # page, which is where those fields are, and the copy says "on the chart page" rather
            # than naming a page that does not exist.
            without_time_href=i18n.url_for("kundali", lang) + "#form",
            json_ld=[
                _json_ld(seo.breadcrumbs([(context["ui"]["home"], i18n.url_for("home", lang)),
                                          (words["h1"], path)])),
                _json_ld(seo.faq_page(faqs)),
            ])
        return respond(request, "offer_2027.html", context)

    router.add_api_route(path, offer_page, methods=["GET"], include_in_schema=False)
