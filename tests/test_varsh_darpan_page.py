"""The Varsh Darpan 2027 sales page: /2027-horoscope-report and its two Devanagari slugs.

WHAT THESE HOLD, beyond "it returns 200":

  * the page cannot promise a price the till will not charge, and cannot strike through a discount
    that is not there - the failure the holding page's tripwire existed to prevent;
  * it cannot sell a product that cannot be bought, and cannot go silent on the day it can;
  * the three languages say the same things, because a key present in one tree and missing in another
    renders an empty section rather than an error;
  * and no copy in any tree tells the reader their own rashi is a graha's own, which is the error this
    project shipped 56 times before anything checked for it.
"""
import html as H
import json
import pathlib
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments import catalogue
from app.web import i18n, varsh_darpan
from app.web import varsh_darpan_copy
from app.web.varsh_darpan_copy import CHAPTER_KEYS, COPY

client = TestClient(app)
PATHS = i18n.PAGES["varsh-darpan"]
LANGS = ("en", "hi", "mr")


@pytest.mark.parametrize("lang", LANGS)
def test_each_language_has_its_own_page(lang):
    answer = client.get(PATHS[lang])
    assert answer.status_code == 200
    assert i18n.HTML_LANG[lang] in answer.text[:400]


def test_every_url_this_page_ever_answered_on_is_a_301_to_the_right_tree():
    """They are printed in a bio link and on cards, so none may ever 404 - and none may be a second copy
    of the page either, which would have the two competing for the same term.

    FOUR URLS, not one. The rename in (55)-(58) named only the bio-link URL, but this page was serving
    /2027-horoscope-report and two hyphenated Devanagari slugs up to the moment it moved, and those are
    the ones with any history behind them. The bio-link URL still lands in Hindi, which is where the
    people holding that link read."""
    for old_path, lang in varsh_darpan.LEGACY_PATHS.items():
        hop = client.get(old_path, follow_redirects=False)
        assert hop.status_code == 301, (old_path, hop.status_code)
        assert hop.headers["location"] == PATHS[lang], (old_path, hop.headers["location"])
        assert client.get(hop.headers["location"], follow_redirects=False).status_code == 200, \
            (old_path, "lands on another redirect rather than on the page")


def test_the_hub_is_a_temporary_redirect_because_it_is_about_to_become_a_page():
    """(58) keeps /varshphal for a real hub page after launch. A 301 here would be cached by every
    browser that followed it and would keep readers off that hub long after it existed."""
    for hub, lang in varsh_darpan.HUB_PATHS.items():
        hop = client.get(hub, follow_redirects=False)
        assert hop.status_code == 302, (hub, hop.status_code)
        assert hop.headers["location"] == PATHS[lang], (hub, hop.headers["location"])


@pytest.mark.parametrize("lang", LANGS)
def test_the_page_shows_what_the_till_would_charge(lang):
    page = client.get(PATHS[lang]).text
    assert str(catalogue.price_inr(varsh_darpan.PRODUCT_SLUG)) in page


@pytest.mark.parametrize("lang", LANGS)
def test_no_strikethrough_without_a_discount_behind_it(lang):
    """Before the launch offer opens the list price and today's price are the same number, and the
    holding page rendered that as "Rs 799 instead of Rs 799" - a discount of nothing."""
    fill = varsh_darpan._fill(lang)
    page = client.get(PATHS[lang]).text
    if fill["list_price"] > fill["price"]:
        assert "vd__was" in page and str(fill["list_price"]) in page
    else:
        assert "vd__was" not in page


@pytest.mark.parametrize("lang", LANGS)
def test_it_does_not_imply_the_book_can_be_bought_before_it_can(lang):
    """THE STAGING FLAG REACHES THE COPY. The page is in the footer from today so that it is crawled
    before the ads start, which means readers will see it while the product is still shut. A page that
    reads as buyable and then has no way to buy is the complaint, not the sale."""
    page = client.get(PATHS[lang]).text
    if catalogue.sellable(varsh_darpan.PRODUCT_SLUG) is None:
        assert COPY[lang]["buy_soon"][:24] in page, "nothing says it is not on sale yet"
    else:
        assert COPY[lang]["buy_soon"][:24] not in page, "it is on sale and still says it is coming"


@pytest.mark.parametrize("lang", LANGS)
def test_the_call_to_action_goes_somewhere_that_works(lang):
    """There is no buy button by design - a single-chart report is bought at the chart RESULT - so the
    one thing the page asks the reader to do had better not 404."""
    page = client.get(PATHS[lang]).text
    hrefs = re.findall(r'<a class="btn btn--primary" href="([^"]+)"', page)
    assert hrefs, "the sales page asks the reader to do nothing at all"
    for href in hrefs:
        assert client.get(href.split("#")[0]).status_code == 200, href


def test_the_three_trees_say_the_same_things():
    """A key in one tree and missing in another renders an empty section, not an error."""
    assert set(COPY["en"]) == set(COPY["hi"]) == set(COPY["mr"])
    for key in COPY["en"]:
        kinds = {type(COPY[lang][key]).__name__ for lang in LANGS}
        assert len(kinds) == 1, f"{key} is a different shape in different languages: {kinds}"
    for lang in LANGS:
        assert len(COPY[lang]["faqs"]) == len(COPY["en"]["faqs"])
        assert set(COPY[lang]["chapters"]) == set(CHAPTER_KEYS)


@pytest.mark.parametrize("lang", LANGS)
def test_two_thousand_words_in_every_language(lang):
    """The decision asked for 2,000+ words in each tree. Marathi is the one to watch: it compounds
    words, so the SAME content counts fewer of them - it came in at 1,635 against English's 2,043 with
    nothing missing, and was filled out rather than padded."""
    def count(node):
        if isinstance(node, str):
            return len(node.split())
        if isinstance(node, dict):
            return sum(count(v) for v in node.values())
        if isinstance(node, (list, tuple)):
            return sum(count(v) for v in node)
        return 0

    found = count(COPY[lang])
    assert found >= 2000, f"{lang} has {found} words"


@pytest.mark.parametrize("lang", ("hi", "mr"))
def test_no_copy_calls_the_reader_s_rashi_a_graha_s_own(lang):
    """THE ERROR THIS PROJECT SHIPPED 56 TIMES. The pattern is imported rather than rewritten here -
    a fresh one would have its own holes, and this one already knows every spelling the rest of the
    codebase knows."""
    from app.rashifal.generate import _RE_OWN_RASHI

    blob = json.dumps(COPY[lang], ensure_ascii=False)
    assert not _RE_OWN_RASHI.findall(blob)


def test_the_chapters_are_the_product_s_own_sections():
    """The page lists what the book contains. If a chapter is renamed in the product and not here, the
    page describes a book that is not the one being sold."""
    from app.ai.products import PRODUCTS

    assert list(CHAPTER_KEYS) == [key for key, _ in PRODUCTS[varsh_darpan.PRODUCT_SLUG].sections]


def test_the_window_count_is_a_range_and_is_asked_of_the_engine():
    """Not a number: the windows are cut by what the sky does, so a chart has ten to twelve of them.
    A single figure on the page would be wrong for most readers."""
    low, high = varsh_darpan.window_range()
    assert 8 <= low <= high <= 14, (low, high)
    for lang in LANGS:
        assert str(low) in varsh_darpan._windows_text(lang)


def test_the_page_carries_its_faq_schema():
    page = client.get(PATHS["en"]).text
    assert "FAQPage" in page, "the FAQ block is not marked up for search"


@pytest.mark.parametrize("lang", LANGS)
def test_the_pre_launch_line_appears_exactly_once(lang):
    """COUNTED, NOT CHECKED FOR. The first version of this asserted the line was `in page`, and the
    page carried it TWICE - a failed script had written the template edit before dying on a later
    assertion, and the retry wrote it again. A presence check cannot see a duplicate, and nor can a
    Python dict literal: the same retry put `buy_soon` in each language's COPY twice, where the last
    one silently wins and nothing anywhere complains."""
    page = client.get(PATHS[lang]).text
    expected = 1 if catalogue.sellable(varsh_darpan.PRODUCT_SLUG) is None else 0
    assert page.count('class="vd__soon"') == expected


def test_no_copy_key_is_defined_twice():
    """The dict literal would keep the last and say nothing, so this reads the SOURCE."""
    import re

    source = pathlib.Path(varsh_darpan_copy.__file__).read_text(encoding="utf-8")
    keys = re.findall(r"^\s{8}['\"]([a-z_]+)['\"]:", source, re.M)
    duplicated = {k for k in keys if keys.count(k) > len(LANGS)}
    assert not duplicated, f"defined more than once per language: {sorted(duplicated)}"


@pytest.mark.parametrize("lang", LANGS)
def test_the_page_shows_the_book_and_the_file_is_really_there(lang):
    """A cover that 404s is worse than no cover on the page that has to sell the thing."""
    page = client.get(PATHS[lang]).text
    urls = varsh_darpan.cover_urls(lang)
    assert urls["webp"] in page and urls["png"] in page
    for url in urls.values():
        on_disk = pathlib.Path(varsh_darpan.__file__).parents[1] / "static" / url.split("/static/", 1)[1]
        assert on_disk.exists(), f"{url} is on the page and not on disk"
        assert on_disk.stat().st_size > 5000, f"{url} is suspiciously small"


@pytest.mark.parametrize("lang", ("hi", "mr"))
def test_the_cover_carries_the_name_in_the_reader_s_own_script(lang):
    """IT DID NOT. The Devanagari covers rendered "Varsh Darpan 2027" in Latin, because this product
    was the only one with no entry in SHOP_NAMES_BY_LANG - so `product_name` fell back to the Latin
    form, on the cover, in the product band, at the till and in the order email. Every other product
    had its pair. Found by looking at the rendered image, which is the only way it could be found."""
    name = catalogue.product_name(varsh_darpan.PRODUCT_SLUG, lang)
    assert any("ऀ" <= ch <= "ॿ" for ch in name), f"{lang} product name is {name!r}"
    # AND THE RECORD KEEPS THE LATIN FORM, deliberately: an invoice that renders differently
    # depending on who opens it is not a record.
    # (57) renamed the invoice line too, so the record now reads "Varshphal 2027". What this still
    # asserts is the property that mattered: the record keeps ONE Latin form for everybody, and
    # does not render differently depending on who opens it.
    assert catalogue.product_name(varsh_darpan.PRODUCT_SLUG) == "Varshphal 2027"


@pytest.mark.parametrize("lang", LANGS)
def test_three_sample_pages_are_shown_and_all_three_exist(lang):
    """The decision asked for three sample pages. Counted, and every file opened: a sample page that
    404s on the one page that has to sell the book is worse than showing none."""
    # UNESCAPED, as a browser would read it. The English caption contains an apostrophe, which the
    # template correctly writes as &#39; - comparing against the raw source finds nothing and reports
    # a missing caption on a page that shows it. The same trap `_hrefs` documents in test_links_page.
    page = H.unescape(client.get(PATHS[lang]).text)
    samples = varsh_darpan.sample_pages(lang)
    assert len(samples) == 3
    root = pathlib.Path(varsh_darpan.__file__).parents[1] / "static"
    for shown in samples:
        assert shown["caption"] in page
        for url in (shown["webp"], shown["png"]):
            assert url in page
            on_disk = root / url.split("/static/", 1)[1]
            assert on_disk.exists(), f"{url} is on the page and not on disk"
            assert on_disk.stat().st_size > 10_000, f"{url} is too small to be a page render"


def test_the_sample_pages_are_renders_of_a_real_book_not_mockups():
    """They are cut from the PDF the customer receives, by the same two-pass Chromium pipeline. The
    guard here is on SIZE and SHAPE: an A5 page at 2x is 840x1190, and anything else means somebody
    replaced a real render with a drawing or a screenshot."""
    from PIL import Image

    root = pathlib.Path(varsh_darpan.__file__).parents[1] / "static"
    for shown in varsh_darpan.sample_pages("en"):
        with Image.open(root / shown["png"].split("/static/", 1)[1]) as image:
            assert image.size == (840, 1190), f"{shown['png']} is {image.size}, not an A5 page at 2x"


def test_the_sample_pages_carry_no_one_s_chart():
    """The running head on every rendered page reads "Sample Chart", because it was rendered with
    that name rather than a person's. Asserted on the SOURCE that builds them, since the text is
    inside a PNG here - the renderer's own test suite checks what lands on the page."""
    source = pathlib.Path(varsh_darpan.__file__).read_text(encoding="utf-8")
    assert "Sample Chart" in source, "nothing records what name these were rendered under"


@pytest.mark.parametrize("lang", LANGS)
def test_the_page_count_is_the_one_that_language_s_book_actually_has(lang):
    """IT WAS 20 IN ALL THREE, AND 20 WAS ENGLISH'S. The English book was the only one that existed
    when the page was written, so the Hindi and Marathi pages promised a buyer two pages more than
    the book has - 18, measured by rendering each one. Devanagari sets more text in the same space,
    the same reason Marathi counts fewer words for identical content.

    Asserted through the FILL rather than by searching the page for the number: "20" is a substring
    of "2027", which is on every one of these pages many times over, so a page-text check passes
    whatever the number is."""
    fill = varsh_darpan._fill(lang)
    assert fill["pages"] == varsh_darpan.PAGE_COUNTS[lang]
    assert 12 <= fill["pages"] <= 40, f"{lang} claims {fill['pages']} pages"


def test_the_three_books_are_not_assumed_to_be_the_same_length():
    """The guard against the fix being undone by somebody tidying three numbers into one."""
    assert varsh_darpan.PAGE_COUNTS["hi"] != varsh_darpan.PAGE_COUNTS["en"], (
        "the Devanagari page count is back to English's")


def test_each_language_shows_its_own_book_and_not_english_s():
    """They were English in every tree for a few hours, with a caption admitting it. The thing a
    Hindi buyer is least sure of is whether the Devanagari is any good, which is the one question an
    English sample page cannot answer."""
    by_lang = {lang: {s["png"] for s in varsh_darpan.sample_pages(lang)} for lang in LANGS}
    assert by_lang["hi"] != by_lang["en"], "the Hindi page is showing the English book"
    assert by_lang["mr"] != by_lang["en"], "the Marathi page is showing the English book"
    assert by_lang["hi"] != by_lang["mr"], "Hindi and Marathi are showing the same images"
    root = pathlib.Path(varsh_darpan.__file__).parents[1] / "static"
    for urls in by_lang.values():
        for url in urls:
            assert (root / url.split("/static/", 1)[1]).exists(), url


@pytest.mark.parametrize("lang", ("hi", "mr"))
def test_no_english_month_in_the_devanagari_copy(lang):
    """THE SAMPLE EXCERPT READ "3 - 31 Mar 2027" ABOVE A PARAGRAPH SAYING "3 मार्च 2027".

    One block, two languages, on the page that takes the paid traffic - and it is the sample, which
    is the piece a buyer judges the book by. The heading was the English string in all three
    dictionaries because that is what the English one needed and nobody read the other two back.

    A month is the easiest thing to leave in English: it looks like a date rather than like a word,
    so it survives a proof-read. This refuses the whole class, in the copy rather than in the
    rendered page, because the copy is where it will be reintroduced.
    """
    from app.web import varsh_darpan_copy

    months = ("Jan", "Feb", "Mar", "Apr", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
              "January", "February", "March", "April", "May", "June", "July", "August",
              "September", "October", "November", "December")
    copy = varsh_darpan_copy.COPY[lang] if hasattr(varsh_darpan_copy, "COPY") else None
    assert copy, "the copy module no longer exposes COPY - this guard has stopped guarding"

    offenders = []
    for key, value in copy.items():
        if not isinstance(value, str):
            continue
        for month in months:
            # word boundary: "March" must not match inside a longer Latin word, and Devanagari
            # text around it is not a word character here either way.
            if re.search(rf"\b{month}\b", value):
                offenders.append(f"{key}: {value[:60]!r} contains {month!r}")
    assert not offenders, "English months in the " + lang + " copy:\n" + "\n".join(offenders)
