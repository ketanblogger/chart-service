"""The 2027 offer: a seasonal page for a product that already exists, and flagged inserts.

WHAT THESE TESTS GUARD. Not that the page renders - that it promises only what the buyer opens, that
every insert disappears when the flag is off, and that it sells nothing to a reader who should not
buy it yet. A seasonal offer is exactly where a page starts promising a product that does not exist.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments import catalogue
from app.web import i18n, site

client = TestClient(app)
PATHS = {lang: i18n.url_for("offer-2027", lang) for lang in ("en", "hi", "mr")}
YEAR = i18n.YEAR_PAGES[0]


def _text(html: str) -> str:
    body = re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ", html)
    return " ".join(re.sub(r"(?s)<[^>]+>", " ", body).split())


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_the_page_answers_in_each_tree(lang, path):
    page = client.get(path)
    assert page.status_code == 200
    assert len(_text(page.text).split()) >= 550, "too thin to decide a purchase from"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_it_does_not_invent_a_2027_product(lang, path):
    """THE ONE THING THAT WOULD MAKE THIS PAGE DISHONEST. There is no separate 2027 report - the
    year is the longest chapter of a twenty-year report - and the page has to say so in its own
    words rather than leaving the reader to discover it in the PDF."""
    html = client.get(path).text
    from app.web.offer_2027_copy import COPY

    honest = COPY[lang]["honest_body"]
    assert honest[:40] in html, "the page never says what it is not"
    # And the price must be the report's own, not a seasonal one.
    price = catalogue.item("kundali-report").price_inr
    assert str(price) in html
    assert "offer ends" not in _text(html).lower()
    assert "limited time" not in _text(html).lower()


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_the_window_count_is_the_engines(lang, path):
    """"{windows} windows, each one dated" is a claim about the product, so it is computed."""
    from app.web.offer_2027 import year_ahead_windows

    count = year_ahead_windows()
    assert 8 <= count <= 24, f"an implausible window count would be a wrong promise: {count}"
    assert str(count) in _text(client.get(path).text)


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_a_reader_with_no_birth_time_is_sent_away_rather_than_sold_to(lang, path):
    """The ascendant, the houses and every dasha date need the hour. The page says so and points at
    the birth-time WINDOW on the chart form - which is what exists. My first draft promised a
    "chart without a birth time" page; there is no such page, and a link to one would have 404ed."""
    html = client.get(path).text
    from app.web.offer_2027_copy import COPY

    assert COPY[lang]["no_time_heading"] in html
    assert f'href="{i18n.url_for("kundali", lang)}#form"' in html
    # It must not simply say "buy it anyway".
    body = COPY[lang]["no_time_body"]
    assert len(body.split()) >= 25, "the explanation is too short to be an explanation"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_there_is_no_buy_button_on_it(lang, path):
    """Same reason as the report page: the report is written from one specific chart, so there is
    nothing to buy until the reader has cast one."""
    html = client.get(path).text
    assert "data-product" not in html
    assert f'href="{i18n.url_for("kundali", lang)}"' in html


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_it_sends_people_to_the_free_pages_too(lang, path):
    """A seasonal offer that hides the free thing is a worse page. The sign pages rank for the
    biggest terms we have and they stay free."""
    html = client.get(path).text
    assert i18n.url_for("rashifal-year-hub", lang, year=YEAR) in html


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_faq_and_breadcrumb_schema(lang, path):
    html = client.get(path).text
    assert '"@type": "FAQPage"' in html
    assert html.count('"@type": "Question"') >= 8


# ---- the flag ------------------------------------------------------------------------------------


HOSTS = ("rashifal-year", "rashifal-year-hub", "hindu-calendar", "ekadashi-year", "grahan-year")


def _host_paths(lang: str) -> list[str]:
    out = []
    for key in HOSTS:
        params = {"year": YEAR}
        if key == "rashifal-year":
            params["rashi"] = "mesha"
        if lang in i18n.page_langs(key):
            out.append(i18n.url_for(key, lang, **params))
    return out


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_every_host_page_carries_the_offer_with_the_flag_on(lang):
    target = i18n.url_for("offer-2027", lang)
    for path in _host_paths(lang):
        html = client.get(path).text
        body = re.sub(r"(?is)<(nav|footer|header)[^>]*>.*?</\1>", " ", html)
        assert f'href="{target}"' in body, f"{path} does not carry the offer"


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_with_the_flag_off_every_insert_disappears(lang, monkeypatch):
    """PROVED OFF, NOT JUST ON. A flag nobody has tested in its off state is a flag that cannot be
    turned off in February - and the landing page itself must stay reachable, because it is a page
    and pages are linked by hand."""
    monkeypatch.setattr(site, "OFFER_2027", False)
    target = i18n.url_for("offer-2027", lang)
    for path in _host_paths(lang):
        html = client.get(path).text
        body = re.sub(r"(?is)<(nav|footer|header)[^>]*>.*?</\1>", " ", html)
        assert f'href="{target}"' not in body, f"{path} still carries the offer with the flag off"
    # The page itself is untouched by the flag.
    assert client.get(target).status_code == 200


def test_the_result_insert_is_data_and_only_on_the_kundli_tools(monkeypatch):
    """render.js builds the result, so the offer reaches it as attributes on #result. A matching or
    dosha result is a different question and gets nothing - an offer that follows every result is
    furniture."""
    assert "data-offer-2027-href" in client.get("/birth-chart").text
    assert "data-offer-2027-href" in client.get("/kundli").text
    for path in ("/matching", "/mangal-dosha", "/sade-sati"):
        answer = client.get(path)
        if answer.status_code == 200:
            assert "data-offer-2027-href" not in answer.text, f"{path} offers it"

    monkeypatch.setattr(site, "OFFER_2027", False)
    assert "data-offer-2027-href" not in client.get("/birth-chart").text
