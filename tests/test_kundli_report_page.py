"""The detailed kundli report's landing page: it must describe the thing that is actually sold.

A landing page for a paid product is the one page where a wrong sentence costs money and trust at
the same time, so what is pinned here is not that the page renders - it is that every number and
every promise on it matches the product, and that the sample images are not passed off as something
they are not.
"""

from __future__ import annotations

import datetime as dt
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.web import i18n

client = TestClient(app)
PATHS = {"en": "/detailed-kundli-report", "hi": "/hi/kundli-report", "mr": "/mr/kundali-report"}


def _text(html: str) -> str:
    body = re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ", html)
    return re.sub(r"(?s)<[^>]+>", " ", body)


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_the_page_answers_in_each_language(lang, path):
    assert i18n.url_for("kundli-report", lang) == path
    page = client.get(path)
    assert page.status_code == 200
    assert len(_text(page.text).split()) >= 700, "too thin to decide a purchase from"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_the_chapter_count_is_the_books_own(lang, path):
    """THE NUMBER IS COMPUTED, NOT TYPED, and this is what makes that worth doing.

    "{parts} parts, {chapters} chapters" is asked of app/ai/book.py at render time, so if the book
    gains or loses a chapter the page says so in the same commit. This test proves the two agree
    today - which a hand-written number would also do, right up until somebody edited one of them.
    """
    from app.ai.book_report import build_book_data
    from app.engine.chart import compute_chart

    chart = compute_chart(dt.date(2000, 1, 1), dt.time(10, 30), 19.0728, 72.8826, "Asia/Kolkata")
    parts = build_book_data(chart, "en", dt.date.today(), "detailed")[2]
    chapters = sum(len(part.chapters) for part in parts)

    text = _text(client.get(path).text)
    assert str(chapters) in text, f"{path} never states the real chapter count ({chapters})"
    assert str(len(parts)) in text, f"{path} never states the real part count ({len(parts)})"
    # And the page's own part list has to have one entry per part of the book.
    from app.web.kundli_report_copy import PARTS

    assert len(PARTS[lang]) == len(parts), \
        f"{lang} describes {len(PARTS[lang])} parts; the book has {len(parts)}"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_the_price_is_the_catalogues(lang, path):
    """A landing page that disagrees with the till is worse than no landing page."""
    from app.payments import catalogue

    price = catalogue.item("kundali-report").price_inr
    assert str(price) in _text(client.get(path).text), f"{path} does not show Rs {price}"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_the_samples_are_not_passed_off_as_the_paid_report(lang, path):
    """THE ONLY THING THAT WOULD MAKE THIS PAGE WORSE THAN NO PAGE.

    The only sample images checked in are pages of the FREE chart PDF. Showing them under a heading
    about the paid report, with nothing said, would misrepresent what Rs 299 buys. The copy beside
    them has to name them for what they are, in the reader's own language.
    """
    html = client.get(path).text
    images = re.findall(r"/static/img/sample/([^\"]+)", html)
    if not images:
        pytest.skip("no sample images are checked in for this language")
    assert all("free" in name for name in images), images
    honest = {"en": "FREE kundli PDF", "hi": "मुफ़्त कुंडली PDF", "mr": "मोफत कुंडली PDF"}[lang]
    assert honest in html, f"{path} shows free-PDF pages without saying so"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_there_is_no_buy_button_because_there_is_nothing_yet_to_buy(lang, path):
    """The report is built from one specific chart, so until the reader has cast one there is
    nothing a purchase could attach to. Every call to action goes to the free tool instead - the
    same reason the numerology report's button waits for a name and a date."""
    html = client.get(path).text
    assert "data-product" not in html, "a buy button that cannot complete is worse than none"
    assert 'href="%s"' % i18n.url_for("kundali", lang) in html, "no way through to cast a chart"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_the_page_carries_the_terms_it_is_found_by(lang, path):
    """Measured volumes, India, December 2026: "kundli report" and "kundali report" 880 a month
    each, "detailed kundli" and "detailed kundali" 720 each. "lifetime kundli" and "complete life
    kundali" are both under 30, so those words may appear in the body and must not be the target."""
    html = client.get(path).text
    title = re.search(r"<title>(.*?)</title>", html, re.S).group(1)
    wanted = {"en": ("Detailed Kundli Report",), "hi": ("कुंडली रिपोर्ट",),
              "mr": ("कुंडली अहवाल",)}[lang]
    for term in wanted:
        assert term in title, f"{path} title misses {term!r}: {title}"
    for cheap in ("lifetime kundli report", "complete life kundali report"):
        assert cheap.lower() not in title.lower(), f"{path} targets a term nobody searches"


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_the_page_offers_product_and_faq_schema(lang, path):
    html = client.get(path).text
    assert '"@type": "Product"' in html and '"@type": "Offer"' in html
    assert '"@type": "FAQPage"' in html
    assert html.count('"@type": "Question"') >= 8, "fewer than 8 FAQ entries"
    # The schema price must be the one shown, or the rich result contradicts the page.
    from app.payments import catalogue

    assert f'"price": "{catalogue.item("kundali-report").price_inr}"' in html


@pytest.mark.parametrize("lang,path", sorted(PATHS.items()))
def test_it_does_not_promise_what_the_engine_will_not_do(lang, path):
    """No report may be sold on a claim the product refuses to make. The book explicitly does not
    predict death, illness or accidents, and says so in its own closing brief."""
    text = _text(client.get(path).text).lower()
    for forbidden in ("guaranteed", "100%", "will definitely"):
        assert forbidden not in text, f"{path} promises {forbidden!r}"


# ---- the buy box (proprietor's UI audit, 5 December 2026) --------------------------------------


def _box(lang):
    import re

    from app.web import i18n

    body = client.get(i18n.url_for("kundli-report", lang)).text
    found = re.search(r'<div class="buybox">(.*?)\n</div>', body, re.S)
    assert found, f"no buy box on the {lang} page"
    return " ".join(re.sub(r"<[^>]+>", " ", found.group(1)).split())


def test_the_buy_box_is_above_the_fold_in_every_language():
    """It is in the HERO, before the first section, which is the whole point: the audit found a wall
    of text whose only button was the free kundli, with the price somewhere below it."""
    from app.web import i18n

    for lang in ("en", "hi", "mr"):
        body = client.get(i18n.url_for("kundli-report", lang)).text
        assert body.index('class="buybox"') < body.index('class="card"'), lang


def test_the_box_names_the_price_the_offer_and_its_last_day():
    """Name, price, offer name, end DATE, delivery, refund - and the date in the reader's own
    script, because the end date is the part of the claim they are asked to trust."""
    assert "Rs 299" in _box( "en")
    assert "Regular price Rs 599" in _box( "en")
    assert "31 January 2027" in _box( "en")
    assert "299 रुपये" in _box( "hi"), "the Hindi page printed a Latin-script amount"
    assert "31 जनवरी 2027" in _box( "hi")
    assert "31 जानेवारी 2027" in _box( "mr")


def test_the_box_never_strikes_through_the_price_it_charges(monkeypatch):
    """With no offer running there is nothing true to strike through, so the withdrawn price must
    disappear rather than show Rs 599 beside a Rs 599 charge."""
    from app.payments import offers

    offers.delete("New Year offer", "kundali-report")
    text = _box( "en")
    assert "Rs 599" in text, "with the offer gone, the list price is what is charged"
    assert "Regular price" not in text, "it struck through the price it was charging"


def test_the_delivery_promise_is_measured_and_not_typed():
    """"PDF ready in about N minutes" has to come from real orders. Here there are none, so the page
    falls back to the lateness threshold rather than to an invented number - and says a number
    either way, because a buy box with no delivery claim loses the one advantage we have over
    competitors promising 3 to 72 hours."""
    import re

    from app.payments import ready_time

    promise = ready_time.promise()
    assert promise.measured is False and promise.orders == 0
    assert re.search(rf"\b{promise.minutes}\b", _box( "en"))


def test_the_offer_end_date_is_published_to_shopping_engines():
    """priceValidUntil is the structured-data half of the struck-through price. An Offer with no end
    date tells a shopping engine something the page does not, and Google caches an Offer until it is
    told otherwise."""
    from app.web import i18n

    body = client.get(i18n.url_for("kundli-report", "en")).text
    assert '"priceValidUntil": "2027-01-31"' in body or '"priceValidUntil":"2027-01-31"' in body


def test_the_button_goes_where_a_purchase_can_actually_finish():
    """A Buy button here would open a payment that cannot complete - the report is written from one
    birth chart and there is no chart yet. The box says the price and sends the reader to the free
    form, and the note under the button says so rather than letting them find out."""
    from app.web import i18n

    body = client.get(i18n.url_for("kundli-report", "en")).text
    box_start = body.index('class="buybox"')
    box = body[box_start:box_start + 1800]
    assert i18n.url_for("kundali", "en") in box
    assert "data-product" not in box, "a checkout button appeared on a page with no chart"
    assert "pay then" in box.lower() or "free chart first" in box.lower()
