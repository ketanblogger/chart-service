"""The home page's offers band: what is for sale, visible on the first screen.

The audit that produced it: "home: hero is technical (Swiss Ephemeris lines) with no paid product,
price or offer visible". So these tests are about a reader seeing a price and a real offer, in their
own language, in whichever design is being served - and about NOT advertising something that cannot
be bought.
"""

import re

import pytest
from starlette.testclient import TestClient

from app.main import app
from app.web import book_cover, i18n, product_strip


@pytest.fixture
def client():
    with TestClient(app) as made:
        yield made


def _band(client, lang, suffix=""):
    body = client.get(i18n.url_for("home", lang) + suffix).text
    found = re.search(r'<section class="wrap band".*?</section>', body, re.S)
    assert found, f"no offers band on the {lang} home page{suffix}"
    return found.group(0)


@pytest.mark.parametrize("lang", ("en", "hi", "mr"))
def test_the_band_is_on_the_home_page_in_every_language(client, lang):
    band = _band(client, lang)
    assert "Darpan" in band or "दर्पण" in band


@pytest.mark.parametrize("suffix", ("", "?design=v1"))
def test_both_designs_serve_it(client, suffix):
    """DESIGN_V2 is on, so home_v2.html is the live page and home.html is the ?design=v1 rollback -
    which is the one I first put the band in, and it did not appear on the site at all. They share a
    partial now, so neither can be the one that gets forgotten."""
    assert "Jeevan Darpan" in _band(client, "en", suffix)


def test_a_card_shows_the_price_the_list_price_and_the_offers_last_day(client):
    band = _band(client, "en")
    assert "Rs 299" in band and "Regular price Rs 599" in band
    assert "New Year offer" in band and "31 January 2027" in band


def test_the_devanagari_pages_price_in_their_own_words(client):
    assert "299 रुपये" in _band(client, "hi")
    assert "31 जानेवारी 2027" in _band(client, "mr")


def test_nothing_is_advertised_that_cannot_be_bought(client):
    """Varsh Darpan 2027 is first in BAND_ORDER and is not built yet. A card for it would be a
    promise rather than a shop, so the band renders what is sellable and keeps its place."""
    assert "varsh-darpan-2027" in product_strip.BAND_ORDER
    assert "varsh-darpan-2027" not in _band(client, "en")
    assert all(card["product"] != "varsh-darpan-2027" for card in product_strip.cards("en"))


def test_the_order_is_the_decided_one():
    """Varsh Darpan first while it is peak season, then Jeevan Darpan, then Kundli Darshan."""
    products = [card["product"] for card in product_strip.cards("en")]
    assert products == ["kundali-report", "kundali-report-simple"]
    assert product_strip.BAND_ORDER[0] == "varsh-darpan-2027"


def test_every_card_points_at_a_page_that_exists(client):
    for lang in ("en", "hi", "mr"):
        for card in product_strip.cards(lang):
            assert client.get(card["href"]).status_code == 200, card["href"]


def test_every_cover_the_band_asks_for_is_a_file_that_exists(client):
    """A broken cover is worse than no cover on the first screen somebody sees."""
    for lang in ("en", "hi", "mr"):
        for card in product_strip.cards(lang):
            for url in (card["cover_webp"], card["cover_png"]):
                path = book_cover.ROOT / url.lstrip("/").replace("static/", "app/static/", 1)
                assert path.exists(), url
            assert client.get(card["cover_webp"]).status_code == 200


def test_the_cover_is_not_a_second_tab_stop(client):
    """The cover and the heading link to the same page. Two adjacent links to one destination are
    two stops for a keyboard user and are read twice by a screen reader, so the decorative one is
    out of the tab order and hidden from the accessibility tree - and the IMAGE still has alt text
    for anyone browsing by images."""
    band = _band(client, "en")
    cover = re.search(r'<a class="band__cover"[^>]*>', band).group(0)
    assert 'tabindex="-1"' in cover and 'aria-hidden="true"' in cover
    assert re.search(r'<img[^>]+alt="[^"]+"', band), "the cover image has no alt text"


def test_the_band_says_the_prices_include_gst(client):
    assert "GST" in _band(client, "en")


# ---- the Reports menu in the header (audit item 1: "the nav has NO Reports item") ---------------


def _menu(client, lang):
    body = client.get(i18n.url_for("home", lang)).text
    found = re.search(r'<li class="site-nav__reports">.*?</details>', body, re.S)
    assert found, f"no Reports menu in the {lang} header"
    return found.group(0)


@pytest.mark.parametrize("lang,label", (("en", "Reports"), ("hi", "रिपोर्टें"), ("mr", "अहवाल")))
def test_the_header_has_a_reports_menu_in_every_language(client, lang, label):
    assert label in _menu(client, lang)


def test_the_menu_lists_each_report_with_its_price(client):
    menu = _menu(client, "en")
    assert "Jeevan Darpan" in menu and "Rs 299" in menu
    assert "Kundli Darshan" in menu and "Rs 99" in menu


def test_the_menu_prices_cannot_disagree_with_the_till(client):
    """The menu, the band and the checkout all come from catalogue.price_inr. This asserts the
    sentence rather than the wiring: whatever the till would charge is what the header shows."""
    from app.payments import catalogue

    menu = _menu(client, "en")
    for product in ("kundali-report", "kundali-report-simple"):
        assert f"Rs {catalogue.price_inr(product)}" in menu


def test_the_menu_is_on_every_page_not_just_the_home_page(client):
    """It is built in the shared page context. A header item wired into eight routes is one wired
    into seven of them."""
    for key in ("kundali", "kundli-report", "consultation"):
        body = client.get(i18n.url_for(key, "en")).text
        assert 'class="site-nav__reports"' in body, key


def test_the_menu_works_without_javascript(client):
    """A <details> disclosure, not a scripted dropdown: it opens before any script has loaded, which
    is also why the header paints its own menu state from CSS."""
    menu = _menu(client, "en")
    assert "<details>" in menu and "<summary>" in menu
    assert "onclick" not in menu.lower()


def test_the_reports_are_in_the_footer_as_plain_links(client):
    body = client.get(i18n.url_for("home", "en")).text
    footer = body[body.index('class="site-footer"'):]
    assert "Jeevan Darpan" in footer and "Kundli Darshan" in footer
