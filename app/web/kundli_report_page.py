"""The detailed kundli report's own landing page, in three languages.

SEPARATE FROM /kundli-pdf ON PURPOSE. That page is about the FREE chart PDF and is found by "kundli
pdf"; this one is for somebody deciding whether to pay Rs 299, and is found by "kundli report",
"kundali report" and "detailed kundli" - 880, 880 and 720 searches a month in India. Putting both
jobs on one page would have served neither query well.

THE COUNTS ARE COMPUTED, NOT TYPED. `_shape()` asks app/ai/book.py for the real part and chapter
list, so "{parts} parts, {chapters} chapters" on the page cannot drift from the book the buyer
receives. It is computed once per process and cached: the shape is the same for every chart at a
given tier, and the only thing it varies by - the timeline's span labels - does not change the
count. If the book ever gains a chapter, this page says so in the same commit, which is the whole
reason it is wired this way rather than written down.

THERE IS NO BUY BUTTON HERE, and that is not an omission. The report is built from a specific birth
chart, so there is nothing to buy until a chart exists: the page sends the reader to the free kundli
tool, where the upsell appears beside their own result. A buy button that cannot complete is worse
than no button - the same reason the numerology report's button waits for a name and a date.
"""

from __future__ import annotations

import datetime as dt
from functools import lru_cache

from fastapi import Request

from app.web import i18n
from app.web.kundli_report_copy import COPY, PARTS

#: The printed length, which is a fact about the typeset artefact rather than one the code can
#: compute from the chapter list. Stated as a range because it varies with how much timeline a given
#: birth date produces.
PAGE_RANGE = "35-45"


@lru_cache(maxsize=1)
def _shape() -> tuple[int, int]:
    """(parts, chapters) of the detailed book, asked of the builders themselves.

    A synthetic chart is used - the shape does not depend on whose chart it is, and this must never
    touch a real person's details. If the engine cannot be reached for any reason the page still
    renders: it falls back to the shape recorded here, because a landing page is not worth a 500.
    """
    try:
        from app.ai.book_report import build_book_data
        from app.engine.chart import compute_chart

        # Mumbai, an arbitrary date. Nothing about this reaches the reader except two integers.
        chart = compute_chart(dt.date(2000, 1, 1), dt.time(10, 30), 19.0728, 72.8826, "Asia/Kolkata")
        parts = build_book_data(chart, "en", dt.date.today(), "detailed")[2]
        return len(parts), sum(len(part.chapters) for part in parts)
    except Exception:                      # noqa: BLE001 - see the docstring
        return 8, 28


def add_routes(router, page_context, respond, _json_ld) -> None:
    for lang in i18n.PAGES["kundli-report"]:
        _add(router, page_context, respond, _json_ld, lang)


def _add(router, page_context, respond, _json_ld, lang: str) -> None:
    def report_page(request: Request):
        from app.web import kundli_pdf_page, seo
        from app.web.pages import prices

        from app.payments import catalogue, offers as offers_table, wait_quote

        price = prices()["kundali-report"]
        # THE OFFER AND THE DELIVERY PROMISE, both read at request time rather than written down.
        # The offer is the proprietor's, switched from the admin page; `ready` is the ninetieth
        # percentile of real paid orders, so the "in about N minutes" on the page is a measurement
        # and not a hope.
        offer = offers_table.offer_for("kundali-report")
        listed = catalogue.list_price_inr("kundali-report")
        # THE SAME FUNCTION THE ORDER PAGE ASKS. This used to read `ready_time.promise()` directly,
        # which is the measurement but not the whole answer: it knows nothing about how many reports
        # are being written right now, so the buy box could promise six minutes while the order page
        # - for the very next click - said longer. One function, so the shop has one opinion.
        ready = wait_quote.wait_for("kundali-report")
        parts, chapters = _shape()
        fill = {"price": price, "parts": parts, "chapters": chapters, "pages": PAGE_RANGE,
                "ready_minutes": ready.minutes,
                # THE USUAL TIME, beside the current one. `minutes` already accounts for the reports
                # being written right now; `per_report_minutes` is the measured time for one on its
                # own, so the pair is "usually about Y, right now about X" with both halves from the
                # SAME quote. Always provided, even when nothing is busy: an unfilled {usual_minutes}
                # is a brace on a live page, and the i18n guard fails the whole tree for one.
                "usual_minutes": ready.per_report_minutes}
        from app.rashifal import i18n as words_i18n
        from app.web.pages import content, fill as fill_one

        texts = content(lang).UI
        price_text = fill_one(texts["price_amount"], amount=price)
        offer_line = offer_was = None
        if offer and listed and listed > price:
            offer_line = fill_one(texts["offer_badge"], offer_name=offer.name,
                                  offer_ends=words_i18n.format_date(offer.ends, lang))
            offer_was = fill_one(texts["offer_was"], list_price_inr=listed)
        words = {key: (value.format(**fill) if isinstance(value, str) else value)
                 for key, value in COPY[lang].items() if key != "faqs"}
        # ONE LINE, TWO WORDINGS, CHOSEN HERE. The template reads `words.buy_ready` and does not know
        # there is a second string - the same shape the order page uses for its own busy wording, where
        # the reasoning is written out: while nothing else is being written the plain line stands,
        # because mentioning a queue of nobody is noise dressed as transparency.
        if ready.busy and "buy_ready_busy" in words:
            words["buy_ready"] = words["buy_ready_busy"]
        faqs = tuple((question.format(**fill), answer.format(**fill))
                     for question, answer in COPY[lang]["faqs"])

        path = i18n.url_for("kundli-report", lang)
        context = page_context("kundli-report", lang)
        context.update(
            words=words, faqs=faqs, price=price, parts_list=PARTS[lang],
            # Published only when the list price is really higher than today's charge, so the box
            # can never strike through the number the till will take.
            product_name=catalogue.product_name("kundali-report", lang),
            list_price=listed if offer and listed and listed > price else None,
            # Built here, in the same shape and from the same UI strings as every other page that
            # shows an offer (app/web/pages.purchase_offers), so the wording cannot drift between
            # the landing page and the result page - and so the template holds no string surgery.
            offer_line=offer_line, offer_was=offer_was, price_text=price_text,
            ready_minutes=ready.minutes,
            part_count=parts, chapter_count=chapters, page_range=PAGE_RANGE,
            # The samples are the FREE PDF's pages, and the copy beside them says so. Reused rather
            # than copied: one place decides which sample files exist and what size they are.
            samples=kundli_pdf_page.sample_pages(lang),
            kundli_href=i18n.url_for("kundali", lang),
            pdf_href=i18n.url_for("kundli-pdf", lang),
            consultation_href=i18n.url_for("consultation", lang),
            json_ld=[
                _json_ld(seo.breadcrumbs([(context["ui"]["home"], i18n.url_for("home", lang)),
                                          (words["h1"], path)])),
                _json_ld(seo.faq_page(faqs)),
                # Product/Offer, because this page is about one thing somebody can buy. The price is
                # the catalogue's, so it cannot disagree with the till.
                _json_ld({
                    "@context": "https://schema.org", "@type": "Product",
                    "name": words["h1"], "description": words["meta"],
                    "brand": {"@type": "Brand", "name": "RashiKundli"},
                    # priceValidUntil IS THE STRUCTURED-DATA HALF OF THE STRUCK-THROUGH PRICE. A
                    # feed that says Rs 299 with no end date, while the page says the offer ends on
                    # 31 January, is telling a shopping engine something the page does not - and
                    # Google caches an Offer until it is told otherwise. Only emitted while an offer
                    # is really running.
                    "offers": {"@type": "Offer", "price": str(price), "priceCurrency": "INR",
                               "availability": "https://schema.org/InStock",
                               "url": f"https://rashikundli.com{path}",
                               **({"priceValidUntil": offer.ends.isoformat()} if offer else {})},
                }),
            ])
        return respond(request, "kundli_report.html", context)

    router.add_api_route(i18n.url_for("kundli-report", lang), report_page, methods=["GET"],
                         include_in_schema=False)
