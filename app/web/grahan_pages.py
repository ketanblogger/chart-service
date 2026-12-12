"""The eclipse year pages: /grahan-{year} and its Hindi and Marathi twins.

NO ECLIPSE PAGE EXISTED, which is why this is new rather than an edit. Checked before building:
every registered path, and the panchang, calendar and pillar pages, mention no grahan at all - while
app/engine/eclipses.py has computed the dates, their visibility from India, their per-city times and
the sign and nakshatra they fall in all along.

WHAT THE PAGE IS FOR. Two questions that most pages ranking for "grahan 2027" answer badly or not at
all: can I see it from where I am, and is it a grahan? The engine keeps those separate -
`visible_in_india` and `observed_as_grahan` - because they genuinely are: a penumbral lunar eclipse
is visible and is not kept as a grahan. In 2027 three of five are visible and exactly one is a
grahan.

EVERY NUMBER COMES FROM THE ENGINE AT RENDER TIME. No date, time, magnitude, count, sign or
nakshatra is written down in this package. The copy holds the words around them, and the FAQ counts
reach it as {count}, {solar}, {lunar}, {visible} and {grahan} - because a sentence built from one
year's figures is false on the next year's page, and nothing would catch it.

AND NO NATIONAL MAGNITUDE. For 2 August 2027 the engine gives Mumbai 0.43 and Delhi 0.17 - two and a
half times apart for the same eclipse. A single "partial from India at 0.30" would be wrong for both
cities, so the page prints the city table and never a country-wide figure. I made exactly that
mistake in a written report first.
"""

from __future__ import annotations

from fastapi import Request

from app.web import i18n
from app.web.grahan_copy import COPY


def _rows(year: int, lang: str) -> list[dict]:
    """One row per eclipse, in date order, with everything the table shows."""
    from app.engine import eclipses

    words = COPY[lang]
    rows = []
    for item in eclipses.eclipses(year):
        kind = words["kinds"].get(item["kind"], item["kind"])
        what = words["solar"] if item["what"] == "solar" else words["lunar"]
        sign = item.get("sign") or {}
        nakshatra = item.get("nakshatra") or {}
        rows.append({
            "date": item["date"],
            "what": f"{kind} {what}".strip(),
            "kind": item["kind"],
            "is_solar": item["what"] == "solar",
            "visible": bool(item["visible_in_india"]),
            "grahan": bool(item["observed_as_grahan"]),
            # Empty for an eclipse that is not visible here: there is no local time for an event
            # that does not happen above this horizon, and "-" is the honest cell.
            "time_ist": item.get("india_time_ist") or "",
            "sign": sign.get("devanagari") if lang != "en" else sign.get("name"),
            "nakshatra": nakshatra.get("devanagari") if lang != "en" else nakshatra.get("name"),
            "cities": [
                {"city": city.get("city"), "starts": city.get("starts"),
                 "maximum": city.get("maximum"), "ends": city.get("ends"),
                 # Shown as a percentage because "0.428" means nothing to a reader, and rounded
                 # because the engine's third decimal is not something anybody can observe.
                 "covered": round(float(city.get("magnitude") or 0) * 100)}
                for city in (item.get("cities") or ())
            ] if item["visible_in_india"] else [],
        })
    return rows


def _counts(rows: list[dict]) -> dict[str, int]:
    """The numbers the prose needs, derived - never written down. 2027 has five eclipses, three
    visible and one grahan; 2028 has five, two and two. A sentence built on either is false on the
    other."""
    return {
        "count": len(rows),
        "solar": sum(1 for row in rows if row["is_solar"]),
        "lunar": sum(1 for row in rows if not row["is_solar"]),
        "visible": sum(1 for row in rows if row["visible"]),
        "grahan": sum(1 for row in rows if row["grahan"]),
    }


def add_routes(router, page_context, respond, _json_ld) -> None:
    for lang in i18n.PAGES["grahan-year"]:
        for year in i18n.YEAR_PAGES:
            _add(router, page_context, respond, _json_ld, lang, year)


def _add(router, page_context, respond, _json_ld, lang: str, year: int) -> None:
    path = i18n.url_for("grahan-year", lang, year=year)

    def grahan_page(request: Request):
        from app.web import seo

        rows = _rows(year, lang)
        fill = {"year": year, **_counts(rows)}
        words = {key: (value.format(**fill) if isinstance(value, str) else value)
                 for key, value in COPY[lang].items() if key != "faqs"}
        faqs = tuple((question.format(**fill), answer.format(**fill))
                     for question, answer in COPY[lang]["faqs"])

        context = page_context("grahan-year", lang, year=year)
        context.update(
            words=words, faqs=faqs, rows=rows, year=year, counts=_counts(rows),
            visible_rows=[row for row in rows if row["visible"]],
            grahan_rows=[row for row in rows if row["grahan"]],
            kundali_href=i18n.url_for("kundali", lang),
            # An eclipse page already asks "where does this fall in MY chart", which is the offer's
            # own question. Behind OFFER_2027.
            offer_2027=__import__("app.web.routes", fromlist=["offer_2027_cta"]).offer_2027_cta(lang),
            panchang_href=i18n.url_for("panchang", lang),
            calendar_href=i18n.url_for("hindu-calendar", lang, year=year),
            json_ld=[
                _json_ld(seo.breadcrumbs([(context["ui"]["home"], i18n.url_for("home", lang)),
                                          (words["h1"], path)])),
                _json_ld(seo.faq_page(faqs)),
            ])
        return respond(request, "grahan_year.html", context)

    router.add_api_route(path, grahan_page, methods=["GET"], include_in_schema=False)
