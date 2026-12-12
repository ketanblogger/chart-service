"""A rehearsal of 10 December: what the site does the moment VARSH_DARPAN is switched on.

WHY A REHEARSAL AND NOT MORE UNIT TESTS. Every piece of this product is tested with the flag off,
because that is how the site runs today - and a flag is exactly the kind of thing whose other side
nobody has ever seen until the morning it is flipped, in front of paying customers, by somebody who
then has to debug it live. These tests turn it on and walk the parts of the shop a buyer touches.

The fulfilment path past payment has its own file, tests/test_paid_varsh_darpan_fulfilment.py. This
one is about everything BEFORE the money: does the product appear, at the right price, under the
right name, in the reader's own script, everywhere it should - and does the pre-launch wording stop
claiming the book is not on sale yet.
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments import catalogue
from app.web import product_strip, varsh_darpan
from app.web.varsh_darpan_copy import COPY

SLUG = catalogue.VARSH_DARPAN
LANGS = ("en", "hi", "mr")


@pytest.fixture
def launched(monkeypatch):
    """The one thing he does on launch morning, and nothing else."""
    from app.web import site

    monkeypatch.setattr(site, "VARSH_DARPAN", True, raising=False)
    varsh_darpan.window_range.cache_clear()
    return TestClient(app)


@pytest.fixture
def staged(monkeypatch):
    from app.web import site

    monkeypatch.setattr(site, "VARSH_DARPAN", False, raising=False)
    varsh_darpan.window_range.cache_clear()
    return TestClient(app)


def test_the_flag_is_the_only_thing_that_changes(staged, launched):
    assert catalogue.sellable(SLUG) is not None, "flipping the flag did not make it sellable"


def test_it_is_not_sellable_until_the_flag_is_on(staged):
    assert catalogue.sellable(SLUG) is None
    assert catalogue.item(SLUG).sold is False


@pytest.mark.parametrize("lang", LANGS)
def test_the_card_appears_in_the_home_band(launched, lang):
    """It is first in BAND_ORDER, and before launch the band skipped it because nothing unsellable
    gets a card. The card is how most readers will ever hear of the product."""
    cards = {card["product"]: card for card in product_strip.cards(lang)}
    assert SLUG in cards, f"the band has no Varsh Darpan card in {lang}"
    assert cards[SLUG]["href"] == varsh_darpan.i18n.PAGES["varsh-darpan"][lang]


@pytest.mark.parametrize("lang", LANGS)
def test_the_card_names_the_book_in_the_reader_s_own_script(launched, lang):
    """The Devanagari name was missing from the catalogue entirely, so this read "Varsh Darpan 2027"
    in Latin on a Hindi page - on the cover, in this card, and at the till."""
    card = next(c for c in product_strip.cards(lang) if c["product"] == SLUG)
    if lang == "en":
        # (55)-(57) renamed what the buyer sees. Taken from the catalogue rather than typed, so the
        # test keeps asserting that the card and the till agree instead of asserting a spelling.
        assert card["name"] == catalogue.product_name(SLUG, "en")
    else:
        assert any("ऀ" <= ch <= "ॿ" for ch in card["name"]), card["name"]


@pytest.mark.parametrize("lang", LANGS)
def test_the_sales_page_stops_saying_it_is_not_on_sale_yet(launched, lang):
    """The pre-launch line is driven by `catalogue.sellable`, so it has to disappear by itself. A
    page still saying "on sale from 10 December" on the 10th of December is the kind of thing nobody
    notices for a week."""
    page = launched.get(varsh_darpan.i18n.PAGES["varsh-darpan"][lang]).text
    assert COPY[lang]["buy_soon"][:24] not in page
    assert 'class="vd__soon"' not in page


@pytest.mark.parametrize("lang", LANGS)
def test_the_year_pages_start_offering_the_year_book(launched, lang):
    """36 per-sign pages and the three hubs. The banner returns None while the flag is shut, so this
    is the moment it starts pointing anywhere at all."""
    banner = varsh_darpan.cta(lang)
    assert banner is not None, "the year pages still show the old call to action"
    assert banner["href"] == varsh_darpan.i18n.PAGES["varsh-darpan"][lang]
    assert banner["price"] == catalogue.price_inr(SLUG)


@pytest.mark.parametrize("lang", LANGS)
def test_the_banner_actually_reaches_a_year_page(launched, lang):
    """THE TEST ABOVE ASSERTS THE HELPER, NOT THE WIRING, and the two are different failures.

    `cta()` returning a banner proves the product is open and the dict is right. It proves nothing
    about whether any page calls it: rashifal.py's `_year_cta` feeds `context["offer_2027"]` at two
    call sites and the template renders it, and if either were removed this file would still be
    green while all 36 pages quietly kept the old call to action. That is the shape of defect this
    project has already shipped - a check disabled by an argument nobody passed, still passing its
    own tests - so the banner is asserted where a reader would see it.
    """
    import re

    from app.web import i18n

    url = i18n.url_for("rashifal-year", lang, rashi=i18n.RASHI_KEYS[0], year=2027)
    page = launched.get(url)
    assert page.status_code == 200, (url, page.status_code)

    banner = varsh_darpan.cta(lang)
    assert banner is not None

    # INSIDE THE BANNER'S OWN ELEMENT, not anywhere in the page. Searching the whole page passes
    # whatever the template does, because the site-wide footer link names this product on EVERY
    # page - so the first version of this test went green with both call sites deliberately
    # unwired. A substring in a document is not a claim about the one element that matters.
    blocks = re.findall(r'<p class="reading__ask">.*?</p>', page.text, re.S)
    assert len(blocks) == 1, (url, len(blocks))
    block = blocks[0]
    assert f'href="{banner["href"]}"' in block, (url, block[:200])
    assert banner["label"] in block, (url, block[:200])


def test_the_price_the_reader_is_charged_is_the_offer_price(launched):
    """₹299 against a ₹799 list from 10 December. If the offer table and the till disagree, the page
    advertises one number and the card is debited another."""
    import datetime as dt

    from app.payments import offers

    opening = dt.date.fromisoformat(offers.VARSH_DARPAN_OFFER[1])
    offer = offers.offer_for(SLUG, opening)
    assert offer is not None and offer.price_inr == 299
    assert catalogue._REPORT_PRICES_INR[SLUG] == 799


@pytest.mark.parametrize("lang", LANGS)
def test_the_chart_result_till_offers_it(launched, lang):
    """A sales page cannot complete a sale - the buy happens at the chart RESULT - so if it is
    missing from PURCHASE_OPTIONS there is no way to buy the book at all."""
    from app.web import pages

    for key in ("kundali", "sidereal"):
        assert SLUG in pages.PURCHASE_OPTIONS[key], f"{key} does not offer Varsh Darpan"


def test_the_book_still_generates_for_the_product_the_till_now_sells(launched):
    """The staging flag and the generator must agree about the product's slug - a shop that can take
    money for something the writer has never heard of is the worst of the two failures."""
    from app.ai.products import PRODUCTS

    assert SLUG in PRODUCTS
    assert PRODUCTS[SLUG].year == 2027
    assert PRODUCTS[SLUG].windows_section == "through_the_year"


@pytest.mark.parametrize("lang", LANGS)
def test_the_markup_tells_a_shopping_engine_it_is_buyable(launched, lang):
    """AVAILABILITY FOLLOWS THE FLAG. Telling Google InStock about something the buy path refuses is
    a mismatch it penalises, and it would have been true for every crawl before the 10th."""
    import html as H
    import json
    import re

    page = launched.get(varsh_darpan.i18n.PAGES["varsh-darpan"][lang]).text
    blocks = [json.loads(H.unescape(b)) for b in
              re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)]
    kinds = [b.get("@type") for b in blocks]
    assert {"BreadcrumbList", "FAQPage", "Product"} <= set(kinds), kinds

    offer = next(b for b in blocks if b.get("@type") == "Product")["offers"]
    assert offer["availability"].endswith("/InStock")
    assert offer["price"] == str(catalogue.price_inr(SLUG))
    assert offer["priceCurrency"] == "INR"
    # AN END DATE EXACTLY WHEN THERE IS AN OFFER TO END, and not otherwise. My first version of
    # this asserted priceValidUntil unconditionally and failed on 7 December - correctly, because
    # the launch offer does not open until the 10th, so there is no offer for a date to be the end
    # of. The flag and the offer calendar are two different things and this fixture only moves one.
    # An Offer with no end date is cached until something says otherwise, which is why the date must
    # be there once the offer IS running: the page says it ends on 31 January.
    import datetime as dt

    from app.payments import offers

    running = offers.offer_for(SLUG, dt.date.today())
    if running:
        assert offer.get("priceValidUntil") == running.ends.isoformat()
    else:
        assert "priceValidUntil" not in offer, "an end date for an offer that is not running"


@pytest.mark.parametrize("lang", LANGS)
def test_before_launch_the_markup_says_preorder(staged, lang):
    import html as H
    import json
    import re

    page = staged.get(varsh_darpan.i18n.PAGES["varsh-darpan"][lang]).text
    product = next(json.loads(H.unescape(b)) for b in
                   re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
                   if '"Product"' in b)
    assert product["offers"]["availability"].endswith("/PreOrder")


def test_the_offer_price_and_its_end_date_arrive_together_on_opening_day(launched):
    """BOTH BRANCHES, BECAUSE ONLY ONE OF THEM CAN BE TRUE TODAY. The conditional above is correct
    on 7 December precisely because no offer is running, which means the interesting half - the half
    that matters from the 10th - would never be exercised and could rot unnoticed until launch.

    Checked by asking the offer table for the opening day rather than by waiting for it."""
    import datetime as dt
    import json
    from unittest import mock

    from app.payments import offers

    opening = dt.date.fromisoformat(offers.VARSH_DARPAN_OFFER[1])
    real = offers.offer_for

    # BOTH HALVES ARE NOW ASKED FOR BY DATE, and that is the repair. This half used to read TODAY and
    # call it the no-offer world, which was true while the offer was still in the future and stopped
    # being true on 10 December: the markup correctly started saying 299 and this line failed on a
    # morning when nothing had been edited. Reading "today" for one branch of a two-branch test means
    # which branch you are testing is decided by the calendar.
    #
    # The day before the offer opens is the no-offer world for good. The offer's own dates are
    # untouched - both halves are taken FROM them, so moving the launch moves this test with it.
    day_before = opening - dt.timedelta(days=1)
    with mock.patch.object(offers, "offer_for", lambda slug, when=None: real(slug, day_before)):
        before = json.loads(str(varsh_darpan._structured_data("en", (), varsh_darpan._fill("en"))[-1]))
    assert before["offers"]["price"] == "799"
    assert "priceValidUntil" not in before["offers"]

    with mock.patch.object(offers, "offer_for", lambda slug, when=None: real(slug, opening)):
        after = json.loads(str(varsh_darpan._structured_data("en", (), varsh_darpan._fill("en"))[-1]))
    assert after["offers"]["price"] == "299", "the markup does not pick up the launch offer"
    assert after["offers"]["priceValidUntil"] == "2027-01-31"


# --------------------------------------------------------------------------------------------
# The bio-link shop strip, added the morning this file was written and not covered by anything
# above it: /links is where most people meet this site, so what it says on launch morning matters
# as much as the home band.
# --------------------------------------------------------------------------------------------


def test_the_bio_link_strip_stops_saying_it_is_coming_soon(launched):
    """The card carries a "जल्द आ रहा है" badge while the product is priced but not sellable. The
    flag is what takes it off, and nobody would notice it had stayed on - the page looks fine either
    way, and it reads as "not yet" to every visitor who arrived from the bio link."""
    from app.web import links_page

    cards = {c["product"]: c for c in links_page.product_cards("")}
    assert SLUG in cards, "the Varsh Darpan card vanished from /links on launch morning"
    assert cards[SLUG]["coming_soon"] is False
    assert links_page.COPY["coming_soon"] not in launched.get("/links").text


def test_the_bio_link_strip_shows_the_offer_against_the_list_price(launched, monkeypatch):
    """₹299 struck through ₹799 - the two numbers the decision named, neither typed into the page.

    IT REHEARSES THE DATE, it does not skip. My first version checked whether the launch offer was
    running and skipped when it was not, which is every day until the 10th - so the one assertion
    that matters on launch morning would have run for the first time ON launch morning. The offer
    window is real data with a real start date, so the way to test the morning is to be the morning.
    """
    import datetime as dt

    from app.payments import catalogue
    from app.payments import offers as offers_table
    from app.web import links_page

    opening_day = dt.date.fromisoformat(offers_table.VARSH_DARPAN_OFFER[1])
    monkeypatch.setattr(offers_table, "_today_ist", lambda: opening_day)

    live = offers_table.live().get(SLUG)
    assert live, f"no Varsh Darpan offer is running on {opening_day}, its own opening day"

    card = {c["product"]: c for c in links_page.product_cards("")}[SLUG]
    assert card["price_inr"] == catalogue.price_inr(SLUG) == live.price_inr
    assert card["was_inr"] == catalogue.list_price_inr(SLUG)
    assert card["was_inr"] > card["price_inr"], "nothing is struck through"


def test_the_bio_link_card_still_carries_the_source_onward_on_launch_day(launched):
    """Per-order attribution is the whole reason the strip reads ?src=. A launch day whose orders
    cannot be told apart by platform is a launch day whose ad spend cannot be judged."""
    from app.web import links_page

    card = {c["product"]: c for c in links_page.product_cards("instagram")}[SLUG]
    assert "utm_source=instagram" in card["href"]
    assert f"utm_content=product-{SLUG}" in card["href"]
