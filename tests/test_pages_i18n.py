"""Every public page x language (SEO map §2): status, language signals, unique title / description / H1 site-wide,
self-referencing canonical, reciprocal hreflang, switcher targets, legacy 301s, and the page-config system itself
(three content modules in step, no hard-coded price, no unfilled placeholder)."""

import json
import re
from html.parser import HTMLParser
from dataclasses import fields, is_dataclass

import pytest
from fastapi.testclient import TestClient

from app.main import _ROOT_FILES, app
from app.payments import catalogue, offers
from app.web import i18n, pages
from tests.test_web import _Page

# Pages the site serves that are deliberately NOT in the URL registry: no hreflang alternates, no sitemap
# entry, noindex. The registry drives all three, and these are either forms rather than destinations (the
# sign-in, the order list) or still behind a feature flag (the muhurta finder, which would otherwise put a
# flag-dependent URL in the sitemap). They are reachable from the chrome, so the link checks have to know
# them; they are listed one by one rather than matched by a pattern, so adding one is a decision.
OFF_REGISTRY_PATHS = {"/login", "/hi/login", "/mr/login", "/orders", "/hi/orders", "/mr/orders",
                      "/muhurta", "/hi/muhurta", "/mr/muhurta"}
AUTH_PATHS = OFF_REGISTRY_PATHS      # the name this file used before the muhurta pages joined the set

client = TestClient(app)
BASE = "http://localhost:8000"


@pytest.fixture(scope="module")
def _crawl_database(tmp_path_factory):
    """AN ISOLATED, SEEDED DATABASE FOR THE CRAWL - and the reason is worth writing down.

    conftest's autouse `_never_touch_the_real_database_or_razorpay` points APP_DB at a throw-away file,
    but it is FUNCTION-scoped and this crawl is MODULE-scoped, and pytest builds module-scoped fixtures
    FIRST. So every one of these 249 pages used to be rendered against whatever database the developer's
    environment points at - the real one - while the assertions below read the throw-away one. Two
    databases, one comparison.

    It stayed invisible because the two agreed. (49) pulled them apart: the real database had the New
    Year offer rows in it and had never heard of the matching sale, so the crawl rendered the matching
    report at its Rs 399 list while `offers.live()` in the test body, reading the seeded throw-away
    database, correctly said Rs 199. The page was right both times; the apparatus was comparing two
    different worlds.
    """
    root = tmp_path_factory.mktemp("crawl")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("APP_DB", str(root / "app.db"))
        patch.setenv("REPORTS_DIR", str(root / "reports"))
        patch.setenv("PDFS_DIR", str(root / "pdfs"))
        patch.setenv("PDF_RENDER_LOCK", str(root / "pdf-render.lock"))
        offers.seed_launch_offer()   # the same prices the shop charges, as conftest does per test

        # AND ONE POST, because isolating the database emptied a population. Reading the real database
        # meant the blog assertions below ran over whatever posts happened to exist on this machine -
        # which is unreproducible - and isolating it without this left them running over NOTHING, which
        # is worse: every one of them would have gone on passing while asserting about an empty set.
        #
        # ONE ENGLISH ORIGINAL, not one per tree. Three copies of the fixture is three posts with the
        # same title, which the site-wide uniqueness check catches at once and rightly; a translated
        # post is a `translation_of` row and carries hreflang obligations of its own. A single original
        # is the smallest honest population, and tests/test_blog.py owns the translated cases.
        from app.blog import publishing, store as blog_store
        from tests import blog_fixture

        post = blog_fixture.post()
        blog_store.save(post, publishing.recheck(post))
        publishing.go_live(post["slug"], actor="the i18n crawl fixture")
        yield root


@pytest.fixture(scope="module")
def crawl(_crawl_database) -> dict[str, tuple]:
    """{path: (page_key, lang, params, response, parsed)} for all 249 registry URLs."""
    result = {}
    for path, key, lang, params in i18n.all_paths():
        response = client.get(path)
        assert response.status_code == 200, path
        result[path] = (key, lang, params, response, _Page(response.text))
    return result


def post_paths(crawl) -> dict[str, str]:
    """{path: language} for the blog posts IN THIS CRAWL.

    READ FROM THE CRAWL, NOT FROM THE DATABASE. A post is content: another test module publishes some
    of its own while the suite runs and clears them afterwards, so a live read taken mid-assertion
    describes a different blog from the one that was crawled. The first version of this did exactly
    that and failed depending on which module ran first.

    A POST IS NOT A PAGE FAMILY. Every other page here exists in all three trees, so the rules below -
    a pinned count, a full hreflang set, a switcher leading to the same page - hold by construction. A
    post exists in ONE tree and gains a sibling only when somebody writes one, so each rule needs its
    own form for posts rather than an exemption from it. All three were passing against an empty blog
    table until the first post landed, which is the most ordinary way for a green suite to mean
    nothing.
    """
    return {path: lang for path, (key, lang, *_rest) in crawl.items() if key == "blog-post"}


def blog_index(lang: str) -> str:
    from app.blog import paths as blog_paths

    return blog_paths.list_path(lang)


def test_every_page_in_every_language_is_served_with_its_language_signals(crawl):
    # The pin is on PAGE FAMILIES. Published posts are counted out, or writing a post would trip a
    # guard about page families having language signals - and the signals themselves are checked for
    # posts too, by everything below this line.
    # 598 since Diwali, the year's calendar and the ekadashi list landed too, plus the mantra
    # pages - whose number is a function of the date, so it is asked for rather than typed.
    from app.mantra import texts as mantra_texts

    # Derived from the DECLARATION in app/rashifal/periods.py, not from the store: publishing a
    # dated month is an edit to DATED_MONTH_LANGS, so this number moves when a month is released and
    # never moves because of what some other suite happened to write first.
    from app.rashifal.periods import DATED_MONTH_LANGS, RASHI_SLUGS

    dated = sum(len(langs) for langs in DATED_MONTH_LANGS.values()) * len(RASHI_SLUGS)
    # The per-rashi year pages are derived: published in every tree now, with the rolling yearly
    # slug redirecting to them - so the baseline, which counted that slug in all three trees,
    # over-counts by however many have been taken over. Both terms move with the declaration.
    years = len(RASHI_SLUGS) * len(i18n.YEAR_PAGES) * len(i18n.YEAR_PAGE_LANGS)
    taken_over = len(RASHI_SLUGS) * (len(i18n.LANGS) - len(i18n.rolling_year_langs()))
    # 577 since 7 Dec 2026: 571, +3 for /support and +3 for the Varsh Darpan sales page, one url
    # per tree each. /support landed on the 7th without this number moving, so all four copies of
    # this baseline were red before anything else was added. Like the other year keys it counts ONE
    # year's worth; releasing a second year moves all of them together. A new page key in all three
    # languages moves this baseline by exactly three.
    #
    # The blog posts are COUNTED, not pinned, for the same reason the mantra texts are: they go live
    # on a schedule, so a flat number turns red on a morning when nobody touched the registry.
    from app.blog import store as blog_store

    expected = (577 - taken_over + years + 2 + 2 * len(mantra_texts.live()) + dated
                + len(blog_store.published_slugs()))
    assert len(crawl) - len(post_paths(crawl)) == expected
    for path, (key, lang, _, response, page) in crawl.items():
        assert response.headers["content-language"] == lang, path
        assert f'<html lang="{lang}">' in response.text, path
        assert page.meta["og:locale"] == i18n.OG_LOCALE[lang], path
        assert page.links["canonical"] == BASE + path == page.meta["og:url"], path  # self-referencing
        assert len(page.h1) == 1 and page.h1[0], path
        assert 50 <= len(page.meta["description"]) <= 230, (path, len(page.meta["description"]))
        assert not re.search(r"\{[a-z_]+\}", response.text.split("<main", 1)[1].split("<script", 1)[0]), path
        for block in page.json_ld:
            if "inLanguage" in block:
                assert block["inLanguage"] == lang, (path, block["@type"])
        crumbs = [block for block in page.json_ld if block["@type"] == "BreadcrumbList"]
        if key not in ("home",):
            assert crumbs and crumbs[0]["itemListElement"][0]["item"] == BASE + i18n.url_for("home", lang if key not in i18n.POLICY_KEYS else "en"), path
            assert crumbs[0]["itemListElement"][-1]["item"] == BASE + path, path


def test_titles_descriptions_and_h1_are_unique_site_wide(crawl):
    for what, value in (("title", lambda p: p.title), ("description", lambda p: p.meta["description"]), ("h1", lambda p: p.h1[0])):
        seen: dict[str, str] = {}
        for path, (*_, page) in crawl.items():
            text = value(page)
            assert text not in seen, f"{what} of {path} duplicates {seen[text]}: {text}"
            seen[text] = path

class _PageLanguageText(HTMLParser):
    """Visible text, minus any subtree that declares a language other than the page's.

    A STACK, WHICH IS THE WHOLE POINT. `<html lang="en">` matches the page and excludes nothing;
    `<div class="mn-verse" lang="hi">` inside it drops out with everything under it; a `lang` back
    on an inner element is honoured too. A regex cannot do any of this, which is why two attempts
    at it took out either the whole document or nothing.
    """

    def __init__(self, page_lang: str) -> None:
        super().__init__(convert_charrefs=True)
        self.page_lang = page_lang
        self.stack: list[bool] = []          # True = this element is foreign to the page
        self.foreign = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "img", "input", "meta", "link", "hr", "source"):
            return
        declared = dict(attrs).get("lang")
        foreign = bool(declared) and declared.split("-")[0] != self.page_lang
        self.stack.append(foreign)
        if foreign:
            self.foreign += 1

    def handle_endtag(self, tag):
        if self.stack:
            if self.stack.pop():
                self.foreign -= 1

    def handle_data(self, data):
        if not self.foreign:
            self.parts.append(data)


def _visible_in_page_language(markup: str, lang: str) -> str:
    parser = _PageLanguageText(lang)
    parser.feed(markup)
    return " ".join(parser.parts)




def test_devanagari_pages_are_written_in_their_language(crawl):
    offenders: list[str] = []
    hindi_only, marathi_only = ("है", "और"), ("आहे", "आणि")
    for path, (key, lang, _, response, page) in crawl.items():
        body = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", response.text, flags=re.S)
        body = re.sub(r"<header.*?</header>", " ", body, flags=re.S)  # the switcher names every language
        # CONTENT DECLARED AS ANOTHER LANGUAGE IS NOT MEASURED. An English mantra page prints the
        # full stotra in Devanagari and explains it in English, which is what the page is FOR - and
        # the verse block says so itself: <div class="mn-verse" lang="hi">.
        #
        # This was a known failure for days because two regex attempts went wrong in opposite
        # directions: matching elements with a `lang` attribute swallowed the whole document through
        # <html lang="en">, and excluding the root then stripped Devanagari from a Hindi page,
        # because these pages carry nested `lang` attributes. The earlier note concluded that
        # element-wise surgery on HTML wants a parser rather than a pattern. It does, and
        # _visible_in_page_language below is twenty lines of one: it keeps a stack, so an element
        # whose declared language differs from the page's drops out WITH its children and nothing
        # else, and the root matching the page language excludes nothing at all.
        text = _visible_in_page_language(body, lang)
        if lang == "en":
            share = len(re.findall(r"[ऀ-ॿ]", text)) / max(len(text), 1)
            if share >= 0.1:
                offenders.append(f"{path}: {share:.0%} Devanagari on an English page")
            continue
        share = len(re.findall(r"[ऀ-ॿ]", text)) / max(len(re.sub(r"\s", "", text)), 1)
        if share <= 0.3:
            offenders.append(f"{path}: only {share:.0%} Devanagari")
            continue
        words = set(re.findall(r"[ऀ-ॿ]+", text))
        mine, other = (hindi_only, marathi_only) if lang == "hi" else (marathi_only, hindi_only)
        if not words & set(mine):
            offenders.append(f"{path}: no word that only {lang} uses")
        if words & set(other):
            offenders.append(f"{path}: uses the other language's words {sorted(words & set(other))[:4]}")
        # title tags carry the transliterated query AND Devanagari (SEO map §1)
        if not (re.search(r"[A-Za-z]{4,}", page.title)
                and re.search(r"[ऀ-ॿ]{3,}", page.title)):
            offenders.append(f"{path}: title is not bilingual - {page.title}")

    # ONE ASSERTION, NAMING EVERY PAGE. Asserting inside the loop meant the first bad
    # page hid the rest: the English stotram page masked a Hindi one for days, and
    # fixing it just revealed the next. The count is the thing worth seeing.
    assert not offenders, (f"{len(offenders)} page(s) are not in their own language:\n  "
                           + "\n  ".join(offenders))


def test_hreflang_is_complete_self_including_and_reciprocal(crawl):
    hreflang = {}
    posts = post_paths(crawl)
    for path, (key, lang, params, response, _) in crawl.items():
        links = dict(re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">', response.text))
        hreflang[BASE + path] = links
        # The predicate is how many languages the page HAS, not whether it is a policy page. POLICY_KEYS was
        # standing in for "single-language", and the two stopped being the same thing the moment a calculator
        # existed in one tree only.
        if path in posts:
            # A post's alternates are its translation group, which may be empty. What must hold either
            # way: every URL it names is a page that EXISTS - the defect this caught was a post
            # offering /hi/blog/<slug> and /mr/blog/<slug> whether or not anybody had written them.
            if not links:
                continue                     # no translations, so nothing to declare - the honest state
            assert links[i18n.HTML_LANG[lang]] == BASE + path, f"{path} does not name itself"
            assert "x-default" in links, path
            for code, href in links.items():
                if code == "x-default":
                    continue
                target = href[len(BASE):]
                assert target in crawl, f"{path} declares {href}, which is not a page"
                assert posts.get(target) == code, f"{path} declares {href} as {code}"
            continue
        # page_langs_FOR, not page_langs: a dated monthly page exists in the trees a reading was
        # written in, the same way a blog post does, so its family is narrower than rashifal-reading's.
        langs = i18n.page_langs_for(key, **params)
        if len(langs) == 1:
            assert links == {}, path  # nothing to point at, so it must not claim alternates
            continue
        assert set(links) == set(langs) | {"x-default"}, path
        assert links[lang] == BASE + path, path  # names itself
        assert links["x-default"] == links.get("en", links[i18n.HTML_LANG[langs[0]]])
        assert links == i18n.alternates(key, **params)
    for url, links in hreflang.items():  # reciprocity: everything I point to points back to me with the same set
        for target in links.values():
            assert hreflang[target] == links, (url, target)


def test_language_switcher_leads_to_the_same_page_in_the_other_languages(crawl):
    posts = post_paths(crawl)
    for path, (key, lang, params, response, _) in crawl.items():
        header = response.text.split("<header", 1)[1].split("</header>", 1)[0]
        found = re.findall(r'<a href="([^"]+)" hreflang="(\w+)" lang="\w+" data-lang="(\w+)"( aria-current="true")?>([^<]+)</a>', header)
        assert [(item[2], item[4]) for item in found] == [("en", "English"), ("hi", "हिन्दी"), ("mr", "मराठी")], path
        for href, _, code, current, _ in found:
            assert bool(current) == (code == lang), path
            if path in posts:
                # Not "the same page in the other language" - that page may not exist. Either it is a
                # translation that does, or it is that tree's blog index. What it may never be is a
                # URL nobody has written, which is what this used to offer.
                assert href in crawl or href == blog_index(code), (path, code, href)
                if href != blog_index(code):
                    assert posts.get(href) == code, (path, code, href)
                continue
            # THE PER-RASHI YEAR PAGE IS THE SAME EXCEPTION AS A BLOG POST, for the same reason. In
            # Hindi and Marathi /<rashi>/2027 is a 301 to the rolling yearly reading, so "the same
            # page in the other language" does not exist there. The switcher offers that reading -
            # the equivalent page - rather than the redirect (which the link checker reads as a
            # non-page) or that tree's home (which would throw away the rashi being read about).
            if key == "rashifal-year" and code not in i18n.YEAR_PAGE_LANGS:
                assert href == i18n.url_for("rashifal-reading", code, rashi=params["rashi"],
                                            period="yearly"), (path, code)
                continue
            # AND THE MIRROR OF IT, now that the redirect runs the other way. On the ROLLING yearly
            # page, "the same page in the other language" is wherever that tree publishes its year
            # reading: the dated page where one exists, the rolling slug where it does not. Offering
            # the rolling slug to a tree that redirects it would link at a non-page, which
            # tests/test_seo.py refuses - so the switcher is right and this expectation was the half
            # that had not caught up.
            if key == "rashifal-reading" and params.get("period") == "yearly":
                assert href == i18n.year_reading_path(code, params["rashi"]), (path, code)
                continue
            expected = i18n.url_for(key, code, **params) if code in i18n.page_langs(key) else i18n.url_for("home", code)
            assert href == expected, (path, code)


def test_navigation_and_footer_stay_inside_the_language_tree(crawl):
    for path, (key, lang, _, response, _) in crawl.items():
        if key in i18n.POLICY_KEYS:
            continue
        html = response.text
        chrome = html.split("<header", 1)[1].split("</header>", 1)[0] + html.split("<footer", 1)[1]
        chrome = re.sub(r'<nav class="lang-switch".*?</nav>', "", chrome, flags=re.S)
        # The account control is dropped for the same reason the language switcher is: it is chrome that
        # deliberately points OUT of the page's own registry. /login and /orders are real pages outside the
        # URL registry (noindex, no hreflang), and the sign-in link carries a ?next= back to this page - so
        # `resolve` cannot read it. That they stay in the reader's language IS checked, by
        # tests/test_account_header.py::test_the_menu_links_stay_in_the_readers_language.
        chrome = re.sub(r'<nav class="site-account".*?</nav>', "", chrome, flags=re.S)
        # ...and the phone's copy of the same two links, which lives inside the nav element rather than in
        # its own <nav> so the menu disclosure can show it.
        chrome = re.sub(r'<ul class="site-nav__accountlist">.*?</ul>', "", chrome, flags=re.S)
        # ...and the muhurta entry, for the same reason: a real page, outside the registry while it is
        # behind its flag, so `resolve` cannot place it in a language tree.
        chrome = re.sub(r'<li class="site-nav__extra">.*?</li>', "", chrome, flags=re.S)
        # A link may leave the language tree only if it says so: the English-only pages (the policies and
        # the AGPL source offer) carry hreflang="en" on hi/mr pages. Anything else must stay in the tree.
        anchors = re.findall(r'<a\s([^>]*?)href="(/[^"]*)"([^>]*)>', chrome)
        links = [href for before, href, after in anchors if 'hreflang="en"' not in before + after]
        assert len(links) >= 12, path
        for href in links:
            found = i18n.resolve(href)
            assert found and found[1] == lang, (path, href)
        for before, href, after in anchors:  # and a marked link must really be an English-only page
            if 'hreflang="en"' in before + after:
                found = i18n.resolve(href)
                assert found and found[1] == "en", (path, href)
                assert lang != "en", (path, href)  # pointless marker on an English page
        for policy in i18n.POLICY_KEYS:  # policy pages are English-only and linked from all three footers
            assert f'href="{i18n.url_for(policy, "en")}"' in html, (path, policy)


def test_every_internal_link_on_every_page_resolves(crawl):
    checked = set()
    for path, (*_, response, _) in crawl.items():
        for href in set(re.findall(r'href="(/[^"#?]*)', response.text)):
            if href.startswith("/static/") or href in _ROOT_FILES or href in checked:
                continue
            checked.add(href)
            # /login and /orders are real pages that are deliberately OUTSIDE the URL registry: the registry
            # drives the sitemap and the hreflang set, and these two are noindex and belong in neither. They
            # are checked by ANSWERING rather than by being registered, which is the property that actually
            # matters for a link.
            if href.rstrip("/").split("?")[0] in AUTH_PATHS:
                assert client.get(href, follow_redirects=False).status_code in (200, 303), f"{path} -> {href}"
                continue
            # A DOWNLOAD IS A FILE, NOT A PAGE - the same reasoning as /static/ above and as the two
            # auth paths: the registry drives the sitemap and the hreflang set, and a PDF belongs in
            # neither. /mantra/<slug>.pdf is a served route registered with include_in_schema=False.
            #
            # Tied to its PAGE rather than fetched: fetching means rendering the PDF through
            # Playwright, once per mantra text, which this suite must not do. A download is good
            # when the page it belongs to is a real page - /mantra/<slug>.pdf is served by the same
            # loop that serves /mantra/<slug>, so if the page resolves the download exists.
            if href.endswith(".pdf"):
                assert i18n.resolve(href[: -len(".pdf")]) is not None, (
                    f"{path} links to {href}, whose page {href[: -len('.pdf')]} is not registered")
                continue
            assert i18n.resolve(href) is not None, f"{path} links to {href}, which is not a registered page"
    assert len(checked) >= 246


@pytest.mark.parametrize("old, new", [
    ("/janam-kundali", "/birth-chart"), ("/kundali-matching", "/horoscope-matching"), ("/consultation", "/ai-astrologer"),
    ("/marathi-kundali", "/mr/kundali"), ("/rashifal", "/horoscope"), ("/rashifal?lang=hi", "/hi/rashifal"),
    ("/rashifal/mesha", "/horoscope/aries"), ("/rashifal/tula?lang=mr", "/mr/rashi-bhavishya/tula"),
    ("/rashifal/dhanu/today", "/horoscope/sagittarius/today"), ("/rashifal/mesha/3-months", "/horoscope/aries/monthly"),
    ("/rashifal/simha/3-months?lang=hi", "/hi/rashifal/singh/masik"),
    # Destination DERIVED, not written out: a legacy yearly url lands wherever that tree publishes
    # its year reading - the dated page where one exists, the rolling slug where it does not. A
    # literal would need editing every January and would pass for the wrong reason in between.
    ("/rashifal/kumbha/yearly?lang=mr", None), ("/hi", "/hi/"), ("/mr", "/mr/"),
])
def test_legacy_urls_redirect_permanently_in_one_hop(old, new):
    if new is None:
        from app.web import i18n as registry

        rashi = old.strip("/").split("/")[1]
        lang = old.partition("lang=")[2] or "en"
        new = registry.year_reading_path(lang, rashi)
    response = client.get(old, follow_redirects=False)
    assert response.status_code == 301 and response.headers["location"] == new
    landed = client.get(new, follow_redirects=False)
    assert landed.status_code == 200  # no chain


def test_unknown_legacy_and_cross_tree_urls_are_404():
    for path in ("/rashifal/libra", "/rashifal/mesha/monthly", "/rashifal/mesha/nope", "/horoscope/tula", "/hi/rashifal/libra",
                 "/mr/rashi-bhavishya/tula/today", "/horoscope/libra/aaj", "/hi/birth-chart", "/mr/horoscope", "/hi/about"):
        assert client.get(path, follow_redirects=False).status_code == 404, path


def test_weekly_hub_is_not_mistaken_for_a_rashi(crawl):
    for lang in i18n.LANGS:
        weekly, daily = i18n.url_for("rashifal-weekly", lang), i18n.url_for("rashifal-hub", lang)
        assert crawl[weekly][0] == "rashifal-weekly" and 'id="hub-cards"' in crawl[weekly][3].text
        assert crawl[weekly][4].title != crawl[daily][4].title
        # Twelve rashi cards, whichever design is serving: `card rashi-card` is the previous
        # template's class and `v2-hubcard` the current one. The claim is the twelve.
        body = crawl[weekly][3].text
        assert body.count('class="card rashi-card"') + body.count('class="v2-hubcard"') == 12


def test_error_pages_follow_the_language_tree():
    english, hindi = client.get("/no-such-page"), client.get("/hi/no-such-page")
    assert english.status_code == hindi.status_code == 404
    assert f'href="{i18n.url_for("kundali", "hi")}"' in hindi.text and '<html lang="hi">' in hindi.text
    assert f'href="{i18n.url_for("kundali", "en")}"' in english.text and "noindex" in english.text


# ---- the page-config system ----------------------------------------------------------------------------------------


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (tuple, list)):
        for item in value:
            yield from _strings(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif is_dataclass(value):
        for f in fields(value):
            yield from _strings(getattr(value, f.name))


def test_content_modules_are_in_step():
    reference = pages.content("en")
    for lang in i18n.LANGS:
        module = pages.content(lang)
        assert set(module.UI) == set(reference.UI), lang
        assert tuple(module.PAGES) == pages.COPY_KEYS, lang
        for key in pages.COPY_KEYS:
            copy, ref = module.PAGES[key], reference.PAGES[key]
            assert set(copy.extra) == set(ref.extra), (lang, key, set(copy.extra) ^ set(ref.extra))
            assert bool(copy.product) == bool(ref.product), (lang, key)
        for key in i18n.TOOL_KEYS:
            copy = module.PAGES[key]
            assert copy.product and copy.product.points and 4 <= len(copy.sections) and 4 <= len(copy.faqs) <= 8, (lang, key)
            assert copy.form_heading and copy.submit_label and copy.result_heading and copy.card_blurb, (lang, key)
        assert 4 <= len(module.PAGES["consultation"].faqs) <= 8


def test_local_pages_hold_exactly_the_pages_their_own_tree_has():
    """A calculator that exists in one language keeps its copy in that module's LOCAL_PAGES, because every
    module's PAGES must equal COPY_KEYS - that equality is what keeps the three trees in step, and a page
    existing in one language is a different thing from a page whose translation is missing.

    This pins the two halves together. A registry entry with no copy is a 500 on a live URL; copy with no
    registry entry is text nobody can reach, which nothing else here would notice.
    """
    for lang in i18n.LANGS:
        module = pages.content(lang)
        local = getattr(module, "LOCAL_PAGES", {})
        expected = {key for key in i18n.EN_ONLY_TOOL_KEYS if lang in i18n.page_langs(key)}
        assert set(local) == expected, (lang, set(local) ^ expected)
        for key, copy in local.items():
            # the same bar the shared tool pages are held to
            assert copy.product and copy.product.points, (lang, key)
            assert 4 <= len(copy.sections) and 4 <= len(copy.faqs) <= 8, (lang, key)
            assert copy.form_heading and copy.submit_label and copy.result_heading and copy.card_blurb, (lang, key)
            # it renders tool.html, so it needs every `extra` string that template reads for the page whose
            # renderer it borrows - a missing download_busy is an empty error message on a real failure path
            shared = pages.TOOLS[key].renderer
            reference = module.PAGES.get(shared)
            if reference is not None:
                missing = set(reference.extra) - set(copy.extra)
                assert not missing, (lang, key, missing)


def test_copy_never_hardcodes_a_price_a_quota_or_a_path():
    for lang in i18n.LANGS:
        module = pages.content(lang)
        for text in [*_strings(module.UI), *[s for copy in module.PAGES.values() for s in _strings(copy)]]:
            assert not re.search(r"₹\s*\d", text), (lang, text[:80])  # prices are {price...} placeholders
            # रु IS ALSO THE TAIL OF गुरु. This pattern flagged "गुरु 25 जनवरी" - Jupiter followed
            # by a date - as a hardcoded rupee amount, which would block any correct Hindi or
            # Marathi transit copy. A rupee prefix is only a rupee prefix when it does not continue
            # a Devanagari word, so the lookbehind is the whole fix. Rs and ₹ need no such guard.
            assert not re.search(r"(?<![\u0900-\u097F])(Rs\.?|रु\.?|रुपये)\s*\d", text), (lang, text[:80])
            assert not re.search(r'href="/', text), (lang, text[:80])  # links are {url_...} placeholders
            for placeholder in re.findall(r"\{([^{}]*)\}", text):
                assert re.fullmatch(r"[a-z][a-z0-9_]*", placeholder), (lang, placeholder)


def test_prices_on_pages_are_the_catalogue_prices(crawl, monkeypatch):
    prices = catalogue.prices_inr()
    # THE PIN IS ON THE LIST PRICES, WHICH IS A DELIBERATE CHANGE OF TARGET. It used to pin what each
    # product charges, and from 5 December 2026 that number has a date in it: offers.py sells Kundli
    # Darshan at Rs 99 until 31 January 2027 and at its Rs 299 list price on 1 February. A pin on the
    # charge would therefore have gone red on the morning of 1 February, with nothing wrong, and
    # stayed red - the same shape as the rashifal pin that would have failed on release morning.
    #
    # So: the list prices are pinned (they change only when somebody edits the catalogue, which is
    # what a pin is for), and what each product CHARGES is derived from the offer that is live - still
    # exact, still breaks on an accidental edit, but true on any date. GST-inclusive since 2026-09-28.
    listed = {"kundali-report-simple": 299, "kundali-report": 599, "matching-report": 399,
              "mangal-dosha-remedy": 59, "sade-sati-guide": 59,
              "numerology-report": 199, "biodata-premium": 99,
              # The two consultation tiers are NOT here: `prices` is what is charged today and they are
              # withdrawn from sale, so this dict - which pairs each charged product with its LIST price -
              # has nothing to pair them with. catalogue.list_price_inr still answers for them, which is
              # what honouring an order placed earlier needs.
              # Questions only, for a consultation that has no chart to report on.
              "numerology-mini": 29, "numerology-pack": 119}
    assert {product: catalogue.list_price_inr(product) for product in prices} == listed
    live_offers = offers.live()
    assert prices == {product: min(live_offers[product].price_inr, price) if product in live_offers else price
                      for product, price in listed.items()}
    for lang in i18n.LANGS:
        for key, spec in pages.TOOLS.items():
            if lang not in i18n.page_langs(key):  # a calculator this tree does not have
                continue
            page = crawl[i18n.url_for(key, lang)][4]
            options = pages.purchase_options(key)  # one entry per tier the page sells, cheapest first
            assert [(p["data-product"], p["data-price-inr"]) for p in page.products] == \
                [(option["product"], str(prices[option["product"]])) for option in options]
            html = crawl[i18n.url_for(key, lang)][3].text
            for option in options:
                assert f"₹{prices[option['product']]}" in html
            assert set(re.findall(r"₹\s?(\d+)", html)) <= {str(value) for value in prices.values()}, (lang, key)
        chat = crawl[i18n.url_for("consultation", lang)]
        # THE CHAT PAGE OFFERS NO PACK BUTTON IN ANY LANGUAGE now that both tiers are withdrawn from
        # sale: a question is paid for out of the wallet at Rs 9. This used to require the two tiers with
        # their catalogue prices, which would now be holding the page to an offer the till refuses.
        offered = [(p["data-product"], p["data-price-inr"]) for p in chat[4].products]
        assert offered == [], offered
        assert "consultation-pack" not in chat[3].text  # retired: honoured for old buyers, never offered
        paywall = chat[3].text.split('id="paywall-heading">', 1)[1].split("</h3>", 1)[0]
        # THE HEADING PROMISES NEITHER A PRICE NOR A REPORT. It used to read "10 more questions + your
        # Kundali PDF, from Rs 119", which the withdrawal makes false twice: nothing sells ten questions
        # at that price, and nothing bundles a report with a question bought from the wallet. The price
        # of one question is stated below it, from the one setting, by auth_copy.
        assert "PDF" not in paywall and "₹" not in paywall, paywall
        assert ("wallet" in paywall.lower() or "वॉलेट" in paywall), paywall


def test_a_price_change_reaches_every_language_without_touching_copy(monkeypatch, pack_on_sale):
    """Every tier's price, on every page, in every language, comes from the catalogue at request time."""
    # what the pages show today, read before the change so this test never needs a price written into it
    was = catalogue.prices_inr()
    changed = {catalogue.SIMPLE_REPORT: 37, catalogue.DETAILED_REPORT: 61,
               catalogue.BASIC_PACK: 123, catalogue.PREMIUM_PACK: 234}
    for product in (catalogue.SIMPLE_REPORT, catalogue.DETAILED_REPORT):
        monkeypatch.setitem(catalogue._REPORT_PRICES_INR, product, changed[product])
    # the consultation tiers are priced in the catalogue too, not in the chat settings: there are two of them
    monkeypatch.setitem(catalogue._PACKS, catalogue.BASIC_PACK, (changed[catalogue.BASIC_PACK], catalogue.SIMPLE_REPORT, True))
    monkeypatch.setitem(catalogue._PACKS, catalogue.PREMIUM_PACK, (changed[catalogue.PREMIUM_PACK], catalogue.DETAILED_REPORT, True))
    for lang in i18n.LANGS:
        # `pack_on_sale` is why the consultation tiers can still be listed here: they are withdrawn from
        # sale, so the price list they would be changed in no longer carries them. The claim being made -
        # a price change reaches every language without anybody editing copy - is about the MECHANISM,
        # and it is still worth proving for a pack, because a pack put back on sale must behave this way.
        pages_by_key = {"kundali": (catalogue.SIMPLE_REPORT, catalogue.DETAILED_REPORT),
                        "consultation": (catalogue.BASIC_PACK, catalogue.PREMIUM_PACK)}
        for key, products in pages_by_key.items():
            html = client.get(i18n.url_for(key, lang)).text
            for product in products:  # both tiers of that page move, and neither old price survives
                assert f"₹{changed[product]}" in html and f'data-price-inr="{changed[product]}"' in html
                assert not re.search(rf"₹\s?{was[product]}\b", html), (lang, key, product)
                assert f'data-price-inr="{was[product]}"' not in html
        chat = client.get(i18n.url_for("consultation", lang)).text
        assert f"₹{changed[catalogue.DETAILED_REPORT]}" in chat  # the tier copy names what the book costs on its own


def test_by_name_mode_has_its_own_section_faq_and_deep_link(crawl):
    for lang in i18n.LANGS:
        key, _, _, response, page = crawl[i18n.url_for("matching", lang)]
        html = response.text
        assert 'id="by-name"' in html and 'data-mode="name"' in html and 'data-mode="birth"' in html
        assert 'id="about-by-name"' in html  # its own H2 section in the long-form copy
        assert "name-note" in page.ids and "boy-name-hint" in page.ids and "girl-name-error" in page.ids
        copy = pages.get("matching", lang)
        section = next(s for s in copy.sections if s.anchor == "by-name")
        assert section.heading and len(" ".join(b for b in section.blocks if isinstance(b, str))) > 300
        assert sum(1 for q, _ in copy.faqs if re.search(r"name|नाम|नाव", q, re.I)) >= 2, lang
        placeholders = re.findall(r'data-name-placeholder="([^"]+)"', html)  # different example names for boy and girl
        assert len(placeholders) == 2 and placeholders[0] != placeholders[1], lang
        # deep link: same page, same canonical
        deep = _Page(client.get(i18n.url_for("matching", lang) + "?mode=name").text)
        assert deep.links["canonical"] == page.links["canonical"]
    # THE BY-NAME KEYWORDS MOVED TO THEIR OWN PAGE. The matching page's title now targets "kundli
    # matching" and "kundali matching"; /gun-milan-by-name targets the eight "by name" spellings,
    # which is where somebody typing one of them should land. The MODE still exists on the matching
    # page, deep-linked and canonical-stable, which is what everything above this line checks.
    assert "by name" in crawl["/gun-milan-by-name"][4].title.lower()
    assert "matching" in crawl["/horoscope-matching"][4].title.lower()
    # The Hindi by-name page carries that promise now; the matching page's title went to the terms
    # its own searches use. Both are asserted, so neither can quietly lose it.
    assert "गुण मिलान" in crawl["/hi/naam-se-gun-milan"][4].title
    assert "कुंडली मिलान" in crawl["/hi/kundali-matching"][4].title
    # The Marathi title leads with "पत्रिका मिलन" now, which is what the keyword data says Marathi
    # readers type; "Kundali Matching मराठी" is still in it.
    assert "पत्रिका मिलन" in crawl["/mr/patrika-matching"][4].title
    assert "Kundali Matching" in crawl["/mr/patrika-matching"][4].title and "पत्रिका" in crawl["/mr/patrika-matching"][4].title


def test_seo_map_vocabulary_per_language(crawl):
    expectations = {
        "/birth-chart": r"birth chart", "/hi/kundli": r"kund(a)?li", "/mr/kundali": r"kundali.*marathi|marathi.*kundali",
        # RETARGETED on the keyword data: "kundli matching" and "kundali matching" are 500,000
        # searches a month each; "horoscope matching" was not on the list at all. The Hindi page
        # leads with the Devanagari phrase its readers type.
        "/horoscope-matching": r"kund(a)?li matching", "/hi/kundali-matching": r"कुंडली मिलान",
        "/mr/patrika-matching": r"पत्रिका मिलन",
        "/gun-milan-by-name": r"gun milan by name", "/hi/naam-se-gun-milan": r"नाम से गुण मिलान",
        "/ai-astrologer": r"ai astrolog", "/hi/ai-jyotish": r"jyotish|prediction", "/mr/ai-jyotish": r"jyotish",
        "/horoscope": r"horoscope today", "/hi/rashifal": r"aaj ka rashifal", "/mr/rashi-bhavishya": r"rashi bhavishya",
        "/horoscope/weekly": r"weekly horoscope", "/hi/rashifal/saptahik": r"saptahik rashifal",
        "/horoscope/libra/today": r"libra horoscope today", "/hi/rashifal/tula/aaj": r"tula rashi today",
        # "Aajche Tula" rather than "Tula Rashi Bhavishya": the Marathi title carries a hook as well
        # (tests/test_rashifal_titles.py) and both do not fit in 60 characters for वृश्चिक.
        "/mr/rashi-bhavishya/tula/aaj": r"aajche tula",
    }
    for path, pattern in expectations.items():
        page = crawl[path][4]
        assert re.search(pattern, page.title, re.I), (path, page.title)
    assert "तुला राशिफल आज" in crawl["/hi/rashifal/tula/aaj"][4].h1[0]
    assert "तूळ राशी" in crawl["/mr/rashi-bhavishya/tula/aaj"][4].h1[0]
    visible = lambda path: re.sub(r"<[^>]+>", " ", crawl[path][3].text.split("<main", 1)[1].split("</main>")[0])  # noqa: E731
    # THE SPELLING WAS SETTLED, and this assertion was the holding position until it was.
    #
    # It used to forbid राशीभविष्य (long ī) anywhere in the visible body, because the site wrote
    # राशिभविष्य (short i) in 140 places and somebody had pinned that choice. app/rashifal/i18n.py
    # said in a comment that this was "a holding position, not an answer: the site-wide question is
    # for a Marathi speaker to settle" - and it has now been settled the other way, by the person
    # whose site it is. Keyword Planner agrees: the long form is what people type.
    #
    # What still holds, and is what this check was really protecting, is that the MARATHI tree does
    # not use the HINDI word. That part is unchanged.
    for path in ("/mr/rashi-bhavishya", "/mr/rashi-bhavishya/tula/aaj", "/mr/rashi-bhavishya/tula"):
        assert "राशिफल" not in visible(path), path  # राशिफल is Hindi; Marathi says राशीभविष्य
    for path in ("/horoscope", "/horoscope/weekly", "/horoscope/libra", "/horoscope/libra/today"):
        assert "rashifal" not in visible(path).lower(), path  # EN says horoscope


def test_json_ld_is_valid_and_faq_mirrors_the_page(crawl):
    for lang in i18n.LANGS:
        for key in (*i18n.TOOL_KEYS, "consultation"):
            _, _, _, response, page = crawl[i18n.url_for(key, lang)]
            copy = pages.get(key, lang)
            faq = next(block for block in page.json_ld if block["@type"] == "FAQPage")
            assert [q["name"] for q in faq["mainEntity"]] == [question for question, _ in copy.faqs]
            app_block = next(block for block in page.json_ld if block["@type"] == "WebApplication")
            assert app_block["url"] == BASE + i18n.url_for(key, lang) and app_block["inLanguage"] == lang
            json.dumps(page.json_ld)


def test_every_page_meta_description_fits_what_a_search_result_shows(crawl):
    """SITE-WIDE, AND MEASURED ON THE RENDERED PAGE rather than on the copy.

    Google truncates a description at roughly 155-160 characters. Past that the text is written for
    nobody - it is not penalised, it is simply not shown.

    The rendered page is the only honest place to measure this, and finding that out cost an hour.
    There are TWO sources of metas: app/web/content/*.py for most pages, and app/rashifal/i18n.py
    for the rashifal hubs and the weekly pages, which build their own. Shortening the copy for
    /horoscope changed a string that page does not use, and the rendered description stayed at 215
    characters while a check on `copy.meta_description` said 148. Several metas also carry {rashi}
    and {year} placeholders, so the source string is shorter than what a reader sees.

    When this was written, 26 of 47 page-and-language metas were over the limit, the home page at
    222. The limit is deliberately the same number for every tree: Devanagari is not narrower in a
    search result, so a Hindi description that runs long is cut in exactly the same way.
    """
    # UNESCAPED, BECAUSE THAT IS WHAT IS COUNTED. In the attribute an apostrophe is &#39; - five
    # characters standing for one - so the escaped form of /horoscope measures 160 where the text
    # a reader sees is 156. The filter cuts at 160 of the real thing, so measuring the escaped form
    # would have failed a page that is inside the limit, and this one passed with no margin at all.
    import html as _html

    long = []
    for path, (key, lang, _params, _response, page) in crawl.items():
        description = _html.unescape((page.meta.get("description") or "")).strip()
        assert description, (path, "no meta description at all")
        if len(description) > 160:
            long.append((len(description), key, lang, path))
    # The report names the page and the length, never the text: the point is to fix the page.
    assert not long, (f"{len(long)} page(s) over 160 characters: "
                      + ", ".join(f"{path} ({n})" for n, _key, _lang, path in sorted(long,
                                                                                     reverse=True)[:12]))


def test_a_purpose_written_meta_description_is_inside_the_limit_at_source():
    """The companion to the test above, and the one with teeth for new copy.

    The rendered check now passes BY CONSTRUCTION, because base.html cuts every description to 160
    at a word boundary. That is right for the pages that derive a meta from their own prose - a
    nakshatra's meaning, a mantra's opening - where the prose is content and shortening it to suit a
    tag would thin the page. It is wrong as the only check, because it would let somebody write a
    400-character description for a new page and never notice that 240 of it is never shown.

    So the strings that ARE written to be meta descriptions - the ones in app/web/content - have to
    fit without being cut. 26 of them did not when this was written, the home page at 222.

    Placeholders are filled with the longest real value before measuring: {rashi} is Sagittarius in
    English and {festival} can be most of a line, and a template that fits with the placeholder
    still in it is not the thing a reader sees.
    """
    LONGEST = {"rashi": "Sagittarius", "latin": "Vrishchik", "deva": "वृश्चिक", "sign": "Sagittarius",
               "year": "2027", "festival": "Ganesh Chaturthi", "date": "27 September 2027",
               "n": "Sagittarius", "l": "vrishchik", "price": "349", "site_name": "RashiKundli",
               "free_messages": "2"}

    long = []
    for lang in i18n.LANGS:
        for key, copy in pages.content(lang).PAGES.items():
            text = copy.meta_description or ""
            for name, value in LONGEST.items():
                text = text.replace("{" + name + "}", value)
            # A placeholder nobody listed above would make this measurement a guess, so say so.
            assert "{" not in text, (lang, key, "unlisted placeholder in the meta description")
            if len(text) > 160:
                long.append((len(text), key, lang))
    assert not long, (f"{len(long)} meta description(s) over 160 characters at source: "
                      + ", ".join(f"{key} [{lang}] ({n})" for n, key, lang in sorted(long, reverse=True)))


def test_no_page_double_escapes_its_meta_description(crawl):
    """A guard for a bug that was invisible except through an unrelated assertion.

    base.html captures the meta_description block with {% set %} so the length filter can be applied
    to it, and what {% set %} captures is already-escaped markup. A filter that returns a plain
    string then gets escaped a second time, and the attribute ends up holding &amp;#39; where it
    should hold &#39; - which a reader sees as "Mars&#39; house from lagna" in the search result.

    Nothing noticed except test_tool_page_seo_and_structure[mangal-dosha-en], and only because that
    test compares the parsed attribute against the copy string, and only on the one English page
    with an apostrophe in its description. Every meta with an apostrophe or an ampersand was
    affected. So this checks the signature directly, on every page.
    """
    doubled = []
    for path, (key, lang, _params, response, _page) in crawl.items():
        for marker in ("&amp;#", "&amp;amp;", "&amp;quot;", "&amp;#39;"):
            if marker in response.text.split("</head>")[0]:
                doubled.append((path, key, lang, marker))
                break
    assert not doubled, f"{len(doubled)} page(s) with a double-escaped head: {doubled[:6]}"


def test_a_page_that_shows_questions_also_says_so_in_schema(crawl):
    """Six pages emitted an FAQPage block and three did not, with the same kind of FAQ on them.

    The year hub had nine questions rendering and no schema; the daily and weekly hubs had four
    each; the 36 per-sign sade sati pages had four. Meanwhile the four calculators, the consultation
    page and the marriage page all emitted one. That is an inconsistency rather than a decision, and
    the kind that spreads: the next page with an FAQ gets written by copying whichever neighbour the
    author happened to open.

    WHAT THIS IS WORTH, stated honestly so nobody expects more: Google restricted FAQ rich results
    to health and government sites in 2023, so this does not buy stars in the result. It tells a
    search engine what the page answers, which is the reason to have it, and it costs one line.
    """
    missing = []
    for path, (key, lang, _params, response, _page) in crawl.items():
        try:
            faqs = pages.get(key, lang, **(_params or {})).faqs
        except Exception:                                  # noqa: BLE001 - copy that needs more params
            continue
        if not faqs:
            continue
        # I TALKED MYSELF OUT OF THIS FAILURE ONCE, AND IT WAS A REAL BUG. The note that stood here
        # said the per-sign year pages built their visible FAQ from `reading["faq"]` and schemad that
        # same list, so asking the copy was accusing them of omitting schema for questions they had
        # never rendered - and it added a guard that skipped any page not visibly showing one of the
        # copy's questions. That was wrong in the one way that matters: those pages render
        # `copy.faqs`, the questions WERE on them, and the schema was being scavenged out of a
        # different context's blocks. The guard did not fix the premise, it shrank the population
        # until the defect fell outside it. The suite failed again on the same 36 pages and said so.
        #
        # So this asks the copy, with no escape hatch. If a page's copy carries questions, the page
        # shows them and owes a schema block for them; a page that genuinely should not render its
        # copy's FAQ is a decision somebody has to make here, in the open, rather than something a
        # `continue` quietly absorbs.
        if '"FAQPage"' not in response.text:
            missing.append((key, lang, path, len(faqs)))
    assert not missing, (f"{len(missing)} page(s) show questions with no FAQPage schema: "
                         + ", ".join(f"{path} ({n})" for _k, _l, path, n in missing[:10]))


# ---------------------------------------------------------------------------
# THE PAGE IS AIMED AT THE WORDS PEOPLE TYPE. Real Keyword Planner volumes for India, read on
# 1 December 2026: "ai astrologer" 135,000 a month, "ai astrology" 135,000, "astrology ai" 74,000,
# "ai astrologer free" 49,500, "ai jyotish" 8,100 - all at low competition. The page sat at
# /ai-astrologer with 1,946 good words and a title that said "Free AI Astrology Chat", containing the
# phrase "AI astrologer" nowhere at all.
# ---------------------------------------------------------------------------

AI_PAGE_TERMS = {
    "/ai-astrologer": ("ai astrologer", "ai astrology", "astrology ai"),
    # Both scripts carry it: this tree is searched in Latin letters and read in Devanagari, and the
    # Latin half is the bigger half - 135,000 against 8,100 for the transliterated form.
    "/hi/ai-jyotish": ("ai astrologer", "ai jyotish", "AI ज्योतिषी"),
    "/mr/ai-jyotish": ("ai astrologer", "ai jyotish", "AI ज्योतिषी"),
}


@pytest.mark.parametrize("path", sorted(AI_PAGE_TERMS))
def test_the_ai_astrologer_page_carries_the_terms_it_is_found_by(path):
    page = client.get(path)
    assert page.status_code == 200
    html = page.text
    title = re.search(r"<title>(.*?)</title>", html, re.S).group(1)
    h1 = re.sub(r"<[^>]+>", "", re.search(r"(?is)<h1[^>]*>(.*?)</h1>", html).group(1))

    # KEYWORD FIRST in the title, not trailing after a slogan.
    assert re.match(r"^\s*(AI|फ्री AI|मोफत AI)", title), f"{path} title does not lead with the term: {title}"
    for term in AI_PAGE_TERMS[path]:
        where = html if not term.isascii() else html.lower()
        needle = term if not term.isascii() else term.lower()
        assert needle in where, f"{path} never says {term!r}"
    # The big one has to be in the heading, not only in the body.
    assert "ai astrologer" in (title + h1).lower() or "AI ज्योतिषी" in (title + h1), \
        f"{path} keeps the term out of its own title and H1"


@pytest.mark.parametrize("path", sorted(AI_PAGE_TERMS))
def test_the_ai_astrologer_page_is_as_full_in_every_language(path):
    """Marathi was 1,409 words with 6 questions while English had 1,946 and 8 - the thinnest tree
    being the one with the least competition for the term."""
    html = client.get(path).text
    body = re.sub(r"(?is)<(script|style|nav|footer|header)[^>]*>.*?</\1>", " ", html)
    words = len(re.sub(r"(?s)<[^>]+>", " ", body).split())
    assert words >= 1500, f"{path} has only {words} words"
    assert html.count('"@type": "Question"') >= 8, f"{path} has fewer than 8 FAQ entries"


# ---------------------------------------------------------------------------
# THE KUNDLI PAGES CARRY THE DATE-OF-BIRTH PHRASE. Measured for India, December 2026: "kundli by date
# of birth free" 8,100 a month, "make free kundali online" 5,400, "janam kundali by name and date of
# birth" 4,400, "janam kundali from date of birth" 2,900. The titles led with "Free Kundli (Kundali)
# Online" and "Free Birth Chart", which miss the first and the third entirely.
# ---------------------------------------------------------------------------

DOB_TITLES = {
    "/kundli": "date of birth",
    "/birth-chart": "date of birth",
    "/hi/kundli": "जन्म तिथि से",
    "/mr/kundali": "जन्मतारखेवरून",
}


@pytest.mark.parametrize("path,phrase", sorted(DOB_TITLES.items()))
def test_the_kundli_pages_lead_with_the_date_of_birth_phrase(path, phrase):
    html = client.get(path).text
    title = re.search(r"<title>(.*?)</title>", html, re.S).group(1)
    # Case-insensitive for the Latin phrases: the titles capitalise "Date of Birth" and a search
    # query does not care, so neither should this.
    assert phrase.lower() in title.lower(), f"{path} title misses {phrase!r}: {title}"


def test_the_birth_chart_page_does_not_promise_a_chart_from_a_name_and_a_date():
    """IT TARGETS "janam kundali by name and date of birth" - 4,400 a month - AND MUST NOT IMPLY IT.

    The ascendant, the houses and every dasha date depend on the clock time. A page that ranks for
    that phrase and then quietly casts a noon chart would be selling houses it invented, which is the
    bug we already fixed once on the marriage page. So the page has to say so and point at the tool
    that works without a time.
    """
    text = re.sub(r"(?s)<[^>]+>", " ", client.get("/birth-chart").text)
    flat = " ".join(text.split()).lower()
    assert "a name and a date alone cannot give you a full janam kundali" in flat, \
        "the page targets the phrase without correcting it"
    assert "without a birth time" in flat, "no route offered to somebody who has no birth time"
