"""/links and the Varsh Darpan holding page.

The page's whole job is to be pasted into a bio and work, so most of these tests follow a button
through to the page it lands on rather than checking that the HTML mentions a URL. A link in an
Instagram bio that 404s is not a bug anybody reports - it is a reader who leaves.
"""
import html as H
import json
import re

import pytest
from fastapi.testclient import TestClient

from app import analytics
from app.payments import catalogue
from app.main import app
from app.web import i18n, links_page, varsh_darpan

VARSH = "/2027-horoscope-report"
VARSH_HI = i18n.PAGES["varsh-darpan"]["hi"]   # read, not typed: (58) moved it once already

client = TestClient(app)

BUTTON = re.compile(r'<a class="btn" href="([^"]+)"')


def _request(path: str):
    """The smallest thing `source_of` reads: a request with a URL."""
    from starlette.datastructures import URL

    class Stub:
        url = URL(f"http://testserver{path}")

    return Stub()


def _hrefs(page: str) -> list[str]:
    """The button URLs as a BROWSER would request them: HTML-escaped in the source, unescaped here.

    This matters and I nearly got it wrong. `&` must be written `&amp;` in an attribute, so the raw
    source carries "utm_source=instagram&amp;utm_campaign=links" - and parsed as-is that gives a
    campaign of "" and a stray "amp;utm_campaign" parameter. A browser unescapes it; a test reading
    the source must too, or it checks something no visitor ever sends.
    """
    return [H.unescape(h) for h in BUTTON.findall(page)]


def test_the_page_is_there_and_has_the_five_buttons_in_the_configured_order():
    page = client.get("/links")
    assert page.status_code == 200
    ids = [b["id"] for b in links_page.load_buttons()]
    assert ids == ["chat", "report", "varsh-darpan", "rashifal-today", "rashifal-2027"]
    assert len(_hrefs(page.text)) == 5


def test_every_button_lands_on_a_page_that_works():
    """THE ONE TEST THAT MATTERS. A bio link whose third button 404s costs a reader, silently."""
    for href in _hrefs(client.get("/links?src=ig").text):
        landed = client.get(href)
        assert landed.status_code == 200, f"{href} -> {landed.status_code}"


def test_the_varsh_darpan_button_does_not_404_while_the_product_is_unbuilt():
    """The brief's own words: "404 nahi aana chahiye". The product does not exist, so the button goes
    to a holding page that says so - which is a different thing from a dead link."""
    wanted = i18n.PAGES["varsh-darpan"]["hi"]
    hrefs = _hrefs(client.get("/links").text)
    assert wanted in hrefs, f"no button on /links points at {wanted}: {hrefs}"
    assert client.get(wanted).status_code == 200
    # and the bio-link URL keeps working, as a redirect rather than a second copy of the page
    assert client.get("/varsh-darpan-2027", follow_redirects=True).status_code == 200


@pytest.mark.parametrize("tag,expected", [("ig", "instagram"), ("yt", "youtube"), ("dm", "dm"),
                                          ("fb", "facebook"), ("diwali-reel", "diwali-reel")])
def test_the_source_tag_is_carried_onto_every_button(tag, expected):
    """WITHOUT THIS SECOND STEP the dashboard would know which platform reached /links and nothing
    about which platform paid. Each button carries the tag onwards, so the arrival at the product page
    - and anything that follows from it - is attributed too."""
    page = client.get(f"/links?src={tag}").text
    hrefs = _hrefs(page)
    assert hrefs
    for href in hrefs:
        source, campaign = analytics.classify_source(None, href.split("?", 1)[1])
        assert source == expected, href
        assert campaign == "links", href
    # which button, not only which platform
    assert len({h.split("utm_content=")[1] for h in hrefs}) == len(hrefs)


def test_an_untagged_visit_gets_clean_urls():
    """No tag, no parameters: an organic arrival should not be labelled as a campaign it never came
    from, and the links stay short enough to read."""
    for href in _hrefs(client.get("/links").text):
        assert "utm_" not in href, href
    assert links_page.source_of(_request("/links")) == ""


def test_the_tag_the_page_reads_is_the_one_analytics_will_group_by():
    """Read through `classify_source` rather than off the query string. Reading it twice, two ways, is
    how two numbers come to disagree - and the page would then tag a button "ig" while the dashboard
    filed the visit under "instagram"."""
    page = client.get("/links?src=INSTA%20").text
    assert "utm_source=instagram" in H.unescape(page)


def test_links_is_its_own_entry_kind_so_a_bio_sale_is_not_filed_as_other():
    """`entry` is stored on the order. Before this, an order that began at an Instagram link was
    recorded as "other" - the bucket app/analytics.py itself says cannot be acted on."""
    assert analytics.entry_kind("/links") == "links"
    assert "links" in analytics.ENTRY_VALUES


def test_the_page_is_small_and_needs_nothing_to_render():
    """Opened from an in-app browser on mobile data, often as the first thing anybody sees of this
    site. No JavaScript, no webfont, no stylesheet to fetch: Devanagari comes from the system font."""
    page = client.get("/links").text
    assert "<script" not in page.lower()
    assert "fonts.googleapis" not in page and ".woff" not in page
    assert '<link rel="stylesheet"' not in page
    assert len(page.encode()) < 12_000, len(page.encode())


def test_neither_page_promises_anything():
    """The standing rule, and the only honest line for a bio link or a sales page."""
    for path in ("/links", VARSH):
        page = client.get(path).text
        for word in ("गारंटी", "guarantee", "पक्का", "ज़रूर होगा", "वादा करते"):
            assert word not in page, (path, word)


def test_the_links_page_stays_out_of_the_index_and_the_sales_page_does_not():
    """Five outbound buttons and no content of its own is the shape Google calls a doorway, so /links
    stays noindex. The holding page was noindex for a different reason - thin content on a URL the real
    page would need - and that reason expired the moment there was a product behind it. A sales page
    that cannot be found is a sales page nobody reads."""
    assert "noindex" in client.get("/links").text
    assert "noindex" not in client.get(VARSH).text, "the sales page is hidden from search"


def test_the_bio_link_url_still_works_and_lands_on_the_real_page():
    """/varsh-darpan-2027 is printed in a bio link and on cards; it must never 404. It is a 301 now
    rather than a page, because the keyword slug is the one that should rank."""
    hop = client.get("/varsh-darpan-2027", follow_redirects=False)
    assert hop.status_code == 301, hop.status_code
    assert hop.headers["location"] == VARSH_HI
    assert client.get("/varsh-darpan-2027").status_code == 200


def test_the_sales_page_says_what_it_is_and_what_it_will_cost():
    page = client.get(VARSH_HI).text
    assert catalogue.product_name(varsh_darpan.PRODUCT_SLUG, "hi") in page
    today, listed = varsh_darpan._fill("hi")["price"], varsh_darpan._fill("hi")["list_price"]
    assert str(today) in page
    # THE STRIKETHROUGH ONLY WHEN THERE IS SOMETHING TO STRIKE. Before the launch offer opens on
    # 10 December the two numbers are the same, which rendered as "Rs 799 instead of Rs 799" - a
    # discount of nothing. So this asserts the pair move together rather than that the struck-through
    # price is always there.
    #
    # ON THE CLASS, NOT ON "<s". My first version of this asserted `"<s" not in page`, which matches
    # <section>, <span>, <strong> and <script> - it failed on a page with no strikethrough at all.
    if listed > today:
        assert str(listed) in page and "vd__was" in page
    else:
        assert "vd__was" not in page, "a strikethrough with no discount behind it"


def test_the_sales_page_sends_the_reader_somewhere_they_can_act():
    """There is no buy button on it by design - a single-chart report is bought at the chart RESULT -
    so the call to action has to lead to a page that actually works."""
    page = client.get(VARSH).text
    # `_hrefs` reads the LINKS page's button markup and finds nothing here, which is what my first
    # version of this test did before reporting "no call to action at all" on a page with two.
    offered = re.findall(r'<a class="btn btn--primary" href="([^"]+)"', page)
    assert offered, "the sales page has no call to action at all"
    for href in offered:
        assert client.get(H.unescape(href).split("#")[0]).status_code == 200, href


def test_the_sales_page_price_is_the_catalogue_s_and_never_a_constant():
    """A DELIBERATE TRIPWIRE, inherited from the holding page and still the point.

    `app/payments/catalogue.py` is the one source of truth for anything buyable. The holding page had
    two hardcoded constants because the catalogue knew nothing about this product, and this test said
    what to do on the day it learned: delete them and read the real number, or the page shows one price
    while the till charges another. That day came on 8 December 2026. What is left to hold is that it
    STAYS that way, now on the module that replaced it.
    """
    import datetime as dt

    from app.payments import catalogue, offers

    for gone in ("OFFER_INR", "LIST_INR"):
        assert not hasattr(varsh_darpan, gone), (
            f"{gone} is back in app/web/varsh_darpan.py; the page must read the catalogue")
    fill = varsh_darpan._fill("en")
    assert fill["price"] == catalogue.price_inr(varsh_darpan.PRODUCT_SLUG)
    assert fill["list_price"] == catalogue._REPORT_PRICES_INR[varsh_darpan.PRODUCT_SLUG]
    assert fill["price"] <= fill["list_price"], "the page would show a 'discount' above list price"

    # ON ITS OPENING DAY, which is the number the page will show from 10 December - checked against the
    # offer table rather than against a constant, because the constants are gone.
    offered = offers.offer_for(varsh_darpan.PRODUCT_SLUG,
                               dt.date.fromisoformat(offers.VARSH_DARPAN_OFFER[1]))
    assert offered is not None, "the launch offer is not in the table"
    assert offered.price_inr < fill["list_price"], (
        f"the launch offer is {offered.price_inr} against a list price of {fill['list_price']}")



# ---- the config is the one place the URLs live -------------------------------------------------


def _write(tmp_path, data):
    path = tmp_path / "links.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


def test_the_buttons_can_be_repointed_from_the_config_without_touching_code(tmp_path, monkeypatch):
    monkeypatch.setenv("LINKS_CONFIG", str(_write(tmp_path, {"buttons": [
        {"id": "only", "href": "/hi/rashifal", "label": "बदला हुआ"}]})))
    page = client.get("/links").text
    assert "बदला हुआ" in page
    assert _hrefs(page) == ["/hi/rashifal"]


def test_a_page_key_follows_that_page_if_its_url_ever_changes(tmp_path, monkeypatch):
    """Why `page` is the better form than `href`: it is resolved through i18n, so the button cannot
    rot when a URL is rewritten, and a typo fails here rather than in a bio."""
    monkeypatch.setenv("LINKS_CONFIG", str(_write(tmp_path, {"buttons": [
        {"id": "chat", "page": "consultation", "label": "x"}]})))
    from app.web import i18n

    assert _hrefs(client.get("/links").text) == [i18n.url_for("consultation", "hi")]


@pytest.mark.parametrize("entry,complaint", [
    ({"id": "a", "label": "x"}, "exactly one of"),
    ({"id": "a", "page": "consultation", "href": "/x", "label": "x"}, "exactly one of"),
    ({"id": "a", "page": "nosuchpage", "label": "x"}, "not a page"),
    ({"page": "consultation", "label": "x"}, "needs an `id`"),
    ({"id": "a", "page": "consultation"}, "needs a `label`"),
    ({"id": "a", "href": "https://elsewhere.example/x", "label": "x"}, "must be a path on this site"),
])
def test_a_bad_entry_is_refused_loudly(tmp_path, entry, complaint):
    """LOUD RATHER THAN EMPTY. A page that silently drops a button whose key was mistyped is a page
    that quietly stops selling one product, and nothing on the dashboard says so: the button is simply
    never clicked."""
    with pytest.raises(ValueError, match=complaint):
        links_page.load_buttons(_write(tmp_path, {"buttons": [entry]}))


def test_duplicate_ids_are_refused_because_the_id_is_what_the_click_is_recorded_as(tmp_path):
    path = _write(tmp_path, {"buttons": [
        {"id": "same", "href": "/a", "label": "x"}, {"id": "same", "href": "/b", "label": "y"}]})
    with pytest.raises(ValueError, match="duplicate id"):
        links_page.load_buttons(path)


def test_more_buttons_than_fit_on_a_phone_are_refused(tmp_path):
    many = [{"id": f"b{n}", "href": "/a", "label": "x"} for n in range(links_page.MAX_BUTTONS + 1)]
    path = _write(tmp_path, {"buttons": many})
    with pytest.raises(ValueError, match="more than"):
        links_page.load_buttons(path)


def test_an_empty_config_is_refused(tmp_path):
    with pytest.raises(ValueError, match="no buttons"):
        links_page.load_buttons(_write(tmp_path, {"buttons": []}))


def test_the_shipped_config_is_valid():
    """It ships with the repo, so a broken one is a broken page on deploy, not a test fixture."""
    buttons = links_page.load_buttons(links_page.DEFAULT_CONFIG)
    assert len(buttons) == 5
    assert all(b["href"].startswith("/") and b["label"] for b in buttons)


# --------------------------------------------------------------------------------------------
# The shop strip under the buttons.
# --------------------------------------------------------------------------------------------

CARD = re.compile(r'<a class="card" href="([^"]+)"')


def _cards(page: str) -> list[str]:
    return [H.unescape(h) for h in CARD.findall(page)]


def test_the_shop_strip_is_there_in_the_proprietors_order():
    page = client.get("/links").text
    assert links_page.COPY["shop_heading"] in page
    shown = [c["product"] for c in links_page.product_cards("")]
    # Jeevanpath has no catalogue entry, so it is absent whatever the flag says - see its own test.
    assert shown == ["varsh-darpan-2027", "kundali-report", "kundali-report-simple",
                     "matching-report"]


def test_the_links_come_before_the_shop_so_a_phone_sees_them_first():
    """Document order, not a CSS rule - the instruction was links first, then products, and a
    layout that depends on a stylesheet to hold that arrangement up is one stylesheet away from
    showing a bio-link visitor the shop before the thing they came for."""
    page = client.get("/links").text
    assert page.index("</nav>") < page.index('class="shop"')


def test_the_page_follows_the_catalogue_when_a_price_changes(monkeypatch):
    """THE WHOLE POINT OF THE INSTRUCTION, tested as the property it actually is.

    My first version of this grepped the module and the template for the digits of each price. It
    passed with `299` hard-coded straight into the template, because the literal it produced was
    `}299<` and the pattern expected `>299<` - an assertion that could not fail, guarding the one
    rule this task was given. What matters is not the absence of a digit somewhere in a file; it is
    that the number on the page MOVES when the catalogue moves. So move it and look.
    """
    from app.payments import catalogue

    real = catalogue.price_inr

    def dearer(product: str) -> int:
        return 4321 if product == catalogue.SIMPLE_REPORT else real(product)

    monkeypatch.setattr(catalogue, "price_inr", dearer)
    page = client.get("/links").text
    assert "4321" in page, "the page did not follow the catalogue - a price is written into it"

    monkeypatch.undo()
    assert "4321" not in client.get("/links").text


def test_the_struck_price_follows_the_catalogue_too(monkeypatch):
    """The list price is a second number with the same rule, and it is the one a reader compares
    against - a stale "was" price is a false discount claim."""
    from app.payments import catalogue

    real = catalogue.list_price_inr

    def listed(product: str):
        return 8765 if product == catalogue.SIMPLE_REPORT else real(product)

    monkeypatch.setattr(catalogue, "list_price_inr", listed)
    assert "8765" in client.get("/links").text


@pytest.mark.parametrize("tag,expected", [("ig", "instagram"), ("yt", "youtube"), ("dm", "dm")])
def test_the_source_tag_is_carried_into_every_product_link(tag, expected):
    """Per-order attribution: without this the dashboard knows the bio link was opened and nothing
    about which platform paid."""
    hrefs = _cards(client.get(f"/links?src={tag}").text)
    assert hrefs, "no product cards on the page"
    for href in hrefs:
        assert f"utm_source={expected}" in href
        assert f"utm_campaign={links_page.CAMPAIGN}" in href
        # which card, so "the strip works" can be told from "Jeevan Darpan works"
        assert "utm_content=product-" in href


def test_an_untagged_visit_gets_clean_product_urls():
    for href in _cards(client.get("/links").text):
        assert "utm_" not in href


def test_a_product_that_cannot_be_bought_yet_says_so_and_still_links_to_its_page():
    """Varsh Darpan today: priced, flag off. The instruction is a badge rather than a hidden card -
    somebody who arrived from a bio link should still be able to go and read about it."""
    cards = {c["product"]: c for c in links_page.product_cards("")}
    varsh = cards["varsh-darpan-2027"]
    assert varsh["coming_soon"] is True
    assert varsh["href"].startswith(i18n.PAGES["varsh-darpan"]["hi"])
    assert links_page.COPY["coming_soon"] in client.get("/links").text


def test_the_struck_price_only_appears_where_an_offer_is_really_running():
    """A product whose offer equals its list price would otherwise show the same number twice, one
    of them crossed out."""
    for card in links_page.product_cards(""):
        if card["was_inr"] is not None:
            assert card["was_inr"] > card["price_inr"], card["product"]


def test_jeevanpath_is_hidden_and_the_flag_alone_cannot_reveal_it(monkeypatch):
    """Hidden twice over: the flag is off, AND a product the catalogue cannot price gets no card.
    Turning the flag on before the product exists must therefore change nothing - otherwise one
    setting promises a report nobody can buy."""
    from app.web import site

    assert site.LINKS_JEEVANPATH is False
    monkeypatch.setattr(site, "LINKS_JEEVANPATH", True)
    shown = [c["product"] for c in links_page.product_cards("")]
    assert links_page.JEEVANPATH not in shown


def test_no_month_and_no_offer_end_date_anywhere_on_the_page():
    """By instruction. The home band prints the offer's name and last day; this page must not."""
    page = H.unescape(re.sub(r"<[^>]+>", " ", client.get("/links").text))
    months = ("January", "जनवरी", "दिसंबर", "December", "फ़रवरी", "February")
    for month in months:
        assert month not in page, f"{month!r} is on the page"


def test_the_gst_line_is_the_one_the_product_pages_print():
    """Not a sentence of this page's own: if the shop ever leaves inclusive pricing, a line written
    here would go on claiming the old arrangement beside a price that had changed meaning."""
    from app.web import pages

    assert links_page._gst_note() == pages.ui("hi")["gst_note"]
    assert links_page._gst_note() in H.unescape(client.get("/links").text)


def test_every_product_card_lands_on_a_page_that_works():
    for href in _cards(client.get("/links?src=ig").text):
        assert client.get(href, follow_redirects=True).status_code == 200, href


def test_the_button_note_takes_its_price_from_the_catalogue_too(monkeypatch):
    """The config carried a typed ₹299 for the Jeevan Darpan button. Once the shop strip below it
    read the catalogue, one page had two prices for one product from two sources - and the typed one
    goes stale in silence, because nothing fails when a price changes."""
    from app.payments import catalogue

    page = client.get("/links").text
    assert f"₹{catalogue.price_inr(catalogue.DETAILED_REPORT)}" in page

    real = catalogue.price_inr
    monkeypatch.setattr(catalogue, "price_inr",
                        lambda p: 5555 if p == catalogue.DETAILED_REPORT else real(p))
    notes = [b["note"] for b in links_page.load_buttons() if b["id"] == "report"]
    assert "₹5555" in notes[0], "the button note did not follow the catalogue"


def test_no_rupee_amount_is_typed_into_the_link_config():
    """Guards the whole file, not just the button I fixed: the next note to carry a price must ask
    for it with {price} rather than spell it out."""
    import pathlib
    import re

    raw = pathlib.Path("config/links.json").read_text(encoding="utf-8")
    assert not re.search(r"₹\s*\d", raw), "a price is typed into config/links.json"


def test_a_note_asking_for_a_price_it_cannot_read_is_a_loud_error(tmp_path):
    """Loud rather than blank, the same rule the rest of the loader follows: a note that renders
    "PDF में · " with the price missing is a button nobody reports and everybody mistrusts."""
    import json as J

    bad = {"buttons": [{"id": "x", "href": "/", "label": "x", "note": "{price}"}]}
    path = tmp_path / "links.json"
    path.write_text(J.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError, match="names no `product`"):
        links_page.load_buttons(path)

    bad["buttons"][0]["product"] = "not-a-product"
    path.write_text(J.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError, match="catalogue can price"):
        links_page.load_buttons(path)


def test_every_pressed_state_has_a_dark_mode_answer():
    """A press colour is written once for the light scheme and forgotten for the other one.

    The shop cards shipped with `a.card:active { background:#f7efe2 }` and nothing for dark mode, so
    a thumb on a product card flashed cream on a dark phone. Nothing fails in that state and no
    screenshot at rest shows it - the colour only exists while a finger is down. The buttons above
    had their dark counterpart from the start, which is what made the omission invisible: the file
    looked like it handled this.
    """
    import pathlib
    import re

    page = pathlib.Path("app/web/templates/links.html").read_text(encoding="utf-8")
    dark = page[page.index("prefers-color-scheme"):]
    light = page[:page.index("prefers-color-scheme")]

    pressed = {s.strip() for s in re.findall(r"([a-z.\-]+:active)\s*\{", light)}
    assert pressed, "no pressed states found at all - has the markup changed?"
    covered = {s.strip() for s in re.findall(r"([a-z.\-]+:active)", dark)}
    missing = pressed - covered
    assert not missing, f"pressed states with no dark-mode colour: {sorted(missing)}"
