"""The full chart reading offered at a tool result, behind site.RESULT_UPSELL.

Three of the four highest-intent results sell one thing each - Rs 59, Rs 119, Rs 59 - and the Rs 299
reading is reachable only from the birth chart page. At Rs 299 an average order, Rs 10,000 a month
is 34 orders; at Rs 59 it is 170. The flag exists so that ratio can be tested on the live site and
taken back off without a deploy.

It ships OFF. These tests hold both states, because a flag nobody has exercised in the off position
is a flag that breaks the site when it is turned off again.
"""

from __future__ import annotations

import pytest

from app.web import i18n, pages, site

FULL_REPORT = "kundali-report"


@pytest.fixture
def upsell_on(monkeypatch):
    monkeypatch.setattr(site, "RESULT_UPSELL", True)


@pytest.fixture
def upsell_off(monkeypatch):
    monkeypatch.setattr(site, "RESULT_UPSELL", False)


def test_it_ships_off(upsell_off):
    """The default in site.py, read without the fixture, is what a fresh deployment gets."""
    for key in ("sade-sati", "mangal-dosha"):
        products = [option["product"] for option in pages.purchase_options(key)]
        assert FULL_REPORT not in products, (key, products)
        assert len(products) == 1, (key, products)


def test_with_the_flag_on_a_single_person_tool_offers_the_full_reading_as_the_upper_tier(upsell_on):
    for key in ("sade-sati", "mangal-dosha"):
        products = [option["product"] for option in pages.purchase_options(key)]
        assert products[-1] == FULL_REPORT, (key, products)
        # The page's own product stays first, so it renders as the lite tier and the reading as the
        # one being recommended.
        assert products[0] == pages.TOOLS[key].product, (key, products)


def test_the_matching_result_never_offers_it_because_that_form_is_two_people(upsell_on):
    """The Rs 299 reading is ONE chart and the matching form collects two, so the offer would ask
    "whose chart?" and hand the payment path a request it cannot build a report from. The same
    mistake was already made once with a numerology tier, and it was a 500 on a payment path."""
    assert pages.TOOLS["matching"].form == "pair"
    products = [option["product"] for option in pages.purchase_options("matching")]
    assert products == ["matching-report"], products


def test_the_pages_that_already_sell_both_tiers_are_untouched(upsell_on):
    """THE SELLABLE SUBSET, NOT THE WHOLE LIST. PURCHASE_OPTIONS deliberately carries a product
    whose staging flag is off - pages.py says why in as many words: the chart result is the only
    place a single-chart report can be bought, so listing it on launch day would mean the flag, the
    price and fulfilment all being right and the product still unbuyable. purchase_options drops it
    through catalogue.sellable, so comparing the rendered list to the configured one asserted that
    nothing is ever staged.

    What this test is for survives: these two pages still offer the two tiers they always did, in
    the order they always did, and a staged product does not appear until it is really on sale."""
    from app.payments import catalogue

    for key in ("kundali", "sidereal"):
        products = [option["product"] for option in pages.purchase_options(key)]
        configured = list(pages.PURCHASE_OPTIONS[key])
        sellable = [p for p in configured if catalogue.sellable(p) is not None]
        assert products == sellable, (key, products, sellable)
        assert products[:2] == ["kundali-report-simple", "kundali-report"], (key, products)
        for staged in [p for p in configured if p not in sellable]:
            assert staged not in products, (key, staged)


def test_both_tiers_have_their_words_in_every_language(upsell_on):
    """A tier whose copy is missing renders a blank button, and purchase_offers raises KeyError on
    buy_<key> rather than falling back - so this has to hold in all three trees."""
    for key in ("sade-sati", "mangal-dosha"):
        for lang in i18n.LANGS:
            copy = pages.get(key, lang)
            offers = pages.purchase_offers(key, copy)
            assert len(offers) == 2, (key, lang, len(offers))
            for offer in offers:
                assert offer["label"].strip(), (key, lang, offer["product"])
            # The upper tier explains what the extra money buys; the lite tier's button speaks for
            # itself, which is how the birth chart page already does it.
            assert offers[-1]["blurb"].strip(), (key, lang)


def test_the_price_in_the_copy_is_the_catalogue_price(upsell_on):
    """The copy carries {price_kundali}, not a typed number, so this cannot drift from the
    catalogue - and a test that checked the placeholder instead of the filled text would not have
    noticed if the fill stopped working."""
    from app.payments import catalogue

    expected = str(catalogue.prices_inr()[FULL_REPORT])
    for key in ("sade-sati", "mangal-dosha"):
        for lang in i18n.LANGS:
            label = pages.purchase_offers(key, pages.get(key, lang))[-1]["label"]
            assert expected in label, (key, lang, label)
            assert "{" not in label, (key, lang, label)


def test_it_ships_on_now():
    """The default in site.py, read without a fixture, is what a fresh deployment gets. It shipped
    off, was exercised in both states, and the proprietor turned it on after the first real funnel
    numbers: 7,092 visitors in thirty days against four paid orders."""
    import importlib

    import app.web.site as fresh

    importlib.reload(fresh)
    assert fresh.RESULT_UPSELL is True


def test_both_offers_on_a_chart_result_are_counted():
    """A kundali result carries TWO offers and only one was instrumented.

    render.js places an inline offer between the positions table and the dasha section, on purpose,
    because the #cta aside sits at the foot of a result that can run to 8,000 pixels. The funnel
    watched the foot one alone, so "316 of 1,277 saw the offer" was measuring how many readers
    reached the bottom of the page - not whether anybody saw an offer. Both are counted now, and
    separately, so the next measurement can tell them apart.
    """
    import pathlib

    from app import api

    for step in ("offer_seen", "offer_click", "offer_seen_inline", "offer_click_inline"):
        assert step in api.FUNNEL_STEPS, step

    js = (pathlib.Path(__file__).resolve().parents[1]
          / "app" / "static" / "js" / "kundli-funnel.js").read_text(encoding="utf-8")
    # The page has to actually send them, and it has to watch the element render.js emits.
    for step in ("offer_seen_inline", "offer_click_inline"):
        assert f'send("{step}")' in js, step
    assert "v2-offer-inline" in js, "the inline offer's own class is what identifies it"

    render = (pathlib.Path(__file__).resolve().parents[1]
              / "app" / "static" / "js" / "render.js").read_text(encoding="utf-8")
    assert "v2-offer-inline" in render, "the class the funnel watches must be the class emitted"
