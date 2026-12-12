"""The trust positioning rules, enforced on the rendered pages.

The one rule the brief calls out by name: **a page may never mention AI without naming Swiss Ephemeris nearby - in the
same section, not just once somewhere on the site.** "AI astrology" on its own invites "so it's just guessing"; the
answer is not to hide the AI but to keep saying which half does what - Swiss Ephemeris calculates (deterministic
astronomy), AI only explains. A copy edit six months from now will not remember that, so the test does.

"Section" here is the innermost `<section>`, `<aside>`, `<details>`, `<article>`, `<header>` or `<footer>` a piece of
text sits in, plus each `li.tool-card`. `<nav>` is deliberately NOT a boundary: a link list is part of the header or
footer it lives in, and the header carries the engine's name in its own trust line.
"""

import re
from html.parser import HTMLParser

import pytest

from app.web import i18n
from tests.test_web import client


@pytest.fixture(autouse=True)
def _previous_design(monkeypatch):
    """THIS MODULE GUARDS THE PREVIOUS DESIGN, and that is a deliberate scope rather than a leftover.

    On 3 October the full-width design became what every visitor gets (`site.DESIGN_V2`). The previous
    design is still shipped, still reachable at `?design=v1`, and is the rollback - so everything asserted
    here still has to hold, and these assertions are the only thing that holds it.

    What they can no longer be is a description of the page a visitor sees: the v2 tool form is deliberately
    NOT staged, so `#tool-form [data-step]` is empty there by design, and the markup these tests select on
    does not exist. The page the site serves is covered by tests/test_design_v2.py and
    tests/test_design_v2_phase2.py, and by the rendered guards in scripts/design_shots.py.

    The contrast, layout-width and page-depth checks that used to be pinned alongside this one are now
    re-pointed at the design people actually get. This module stays pinned because its subject IS the
    previous design: it is the rollback, and nothing else asserts that it still works.
    """
    from app.web import site

    monkeypatch.setattr(site, "DESIGN_V2", False)

# How each tree writes the two halves. AI is written "AI" in all three (that is how it is searched and read in
# India); the Devanagari spellings are listed so that switching to them later cannot silently disable the rule.
AI = re.compile(r"(?<![A-Za-z])AI(?![A-Za-z])|एआई|एआय|कृत्रिम बुद्धिमत्ता")
ENGINE = re.compile(r"Swiss Ephemeris|स्विस एफेमेरिस")

# THE NUMEROLOGY PAGES CANNOT SAY "SWISS EPHEMERIS" AND BE TRUTHFUL. The rule exists so a reader is
# never left thinking a model produced the facts - on every astrology page the thing that produced
# them is the ephemeris, and on a numerology page it is arithmetic over a name and a date, which the
# ephemeris has nothing to do with. Printing it there to satisfy a regex would be a false claim made
# to pass a test about honesty.
#
# So the rule is satisfied by naming WHAT COMPUTED THE FACTS, and on those pages that sentence is
# "the numbers come from the calculator above, not from the AI - it explains them and does not
# change them". Same promise, different true answer.
CALCULATOR = re.compile(r"from the calculator|कैलकुलेटर से आते हैं|कॅल्क्युलेटरमधून येतात")
SOURCE_NAMED = re.compile("|".join((ENGINE.pattern, CALCULATOR.pattern)))

# "RashiKundli AI" is the registered business name (app/web/site.py) that the policy pages have to print in full.
# It is not a claim about how the product works, so it is not an "AI mention" - every other use of the word is.
BUSINESS_NAME = "RashiKundli AI"

# Nothing is held out of this sweep any more: the four policies.py sections that described the AI provider without
# naming the engine have landed, so the rule is enforced on every page the site serves. Keep this empty - a page that
# cannot pass the rule is a page to fix, not a page to park here.
PLATFORM_OWNED: set[str] = set()

SECTION_TAGS = {"header", "footer", "section", "aside", "details", "article"}
VOID_TAGS = {"br", "img", "input", "meta", "link", "hr", "source", "area", "base", "col", "embed", "param",
             "track", "wbr"}


class Sections(HTMLParser):
    """Visible text of a page, bucketed by the innermost section-like element it sits in."""

    def __init__(self, html: str):
        super().__init__(convert_charrefs=True)
        self.stack: list[tuple[str, str]] = []
        self.text: dict[str, list[str]] = {}
        self.order: list[str] = []
        self._skip = 0
        self.feed(html)

    def _current(self) -> str:
        return self.stack[-1][1] if self.stack else "page"

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
            return
        if tag in VOID_TAGS:
            return
        attributes = dict(attrs)
        classes = attributes.get("class") or ""
        # A TABLE OF CONTENTS IS NOT A SECTION. It repeats the page's own headings, so a page with a section
        # called "Two systems, and only one of them is AI" was reported as naming AI with no Swiss Ephemeris
        # beside it - in a list of links, which makes no claim about anything. The rule is about prose.
        if "v2-contents" in classes:
            self._skip += 1
            self.stack.append((tag, self._current()))
            return
        if tag in SECTION_TAGS or (tag == "li" and "tool-card" in classes):
            key = f"<{tag} id={attributes.get('id') or '-'} class={classes or '-'}> #{len(self.order)}"
            self.order.append(key)
            self.text.setdefault(key, [])
            self.stack.append((tag, key))
        else:
            self.stack.append((tag, self._current()))

    def handle_endtag(self, tag):
        if tag in ("script", "style", "details"):
            self._skip = max(0, self._skip - 1)
            return
        if tag in VOID_TAGS:
            return
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                return

    def handle_data(self, data):
        if not self._skip:
            self.text.setdefault(self._current(), []).append(data)

    def sections(self) -> list[tuple[str, str]]:
        return [(key, " ".join(self.text.get(key, [])).replace(BUSINESS_NAME, "RashiKundli"))
                for key in self.order]


#: "blog-post" is CONTENT, not a page family: there are as many of them as somebody has written, and
#: the count below would move every time one was published. The posts are still checked - by their own
#: suite, against fixtures it creates - and the blog INDEX pages stay in here, because those are a
#: family the web layer owns.
DYNAMIC = {"blog-post"}
PATHS = [(path, key, lang) for path, key, lang, _ in i18n.all_paths()
         if key not in PLATFORM_OWNED and key not in DYNAMIC]


@pytest.fixture(scope="module")
def pages_html() -> dict[str, str]:
    html = {}
    for path, _, _ in PATHS:
        response = client.get(path)
        assert response.status_code == 200, path
        html[path] = response.text.split("</head>", 1)[-1]  # the <head> is metadata, not what a reader reads
    return html


def test_the_test_covers_every_page_the_web_layer_owns():
    """PLATFORM_OWNED may only ever hold policy pages - it must not become a place to park a failing tool page."""
    assert PLATFORM_OWNED <= set(i18n.POLICY_KEYS)
    # 369 since the panchang (x3) and shadi-kab-hogi (x3) families landed. The number is pinned rather
    # than derived so that a page family appearing without anyone thinking about trust copy trips this.
    # Published blog posts are excluded above: they are content, and pinning a number that moves when
    # an author writes something would make this guard fire at whoever published, not at whoever added
    # a page family without trust copy.
    from app.mantra import texts as mantra_texts

    # Two terms this omitted, which happened to cancel while only two trees were declared and no
    # longer do: the DATED MONTHS, which are published urls, and the rolling yearly slug that the
    # dated 2027 page has taken over in every tree. Both derived from the declarations, so the next
    # release moves them instead of breaking this.
    from app.rashifal.periods import DATED_MONTH_LANGS, RASHI_SLUGS

    _dated = sum(len(langs) for langs in DATED_MONTH_LANGS.values()) * len(RASHI_SLUGS)
    _taken_over = len(RASHI_SLUGS) * (len(i18n.LANGS) - len(i18n.rolling_year_langs()))
    _years = 12 * len(i18n.YEAR_PAGES) * len(i18n.YEAR_PAGE_LANGS)
    # 577 since 7 Dec 2026: 571, +3 for /support (one url per tree, which landed on the 7th
    # without this number moving, so all three copies of this baseline were already red) and +3 for
    # the Varsh Darpan sales page. Like the other year keys it counts ONE year's worth; releasing a
    # second year moves all of them together, which is why they are not derived separately.
    #
    # The blog posts are COUNTED, not pinned, for the same reason the mantra texts are: they go live
    # on a schedule, so a flat number turns red on a morning when nobody touched the registry.
    from app.blog import store as blog_store

    expected = (577 - _taken_over + _years + 2 + 2 * len(mantra_texts.live()) + _dated
                + len(blog_store.published_slugs()))
    assert len(PATHS) == expected - sum(len(i18n.page_langs(key)) for key in PLATFORM_OWNED)


def test_no_section_mentions_ai_without_naming_swiss_ephemeris(pages_html):
    """The rule itself, on all 249 pages the site serves."""
    offenders = []
    for path, _, _ in PATHS:
        for key, text in Sections(pages_html[path]).sections():
            if AI.search(text) and not SOURCE_NAMED.search(text):
                excerpt = re.sub(r"\s+", " ", text).strip()[:180]
                offenders.append(f"{path} {key}" + "\n      " + excerpt)
    assert not offenders, (
        "these sections name AI with no Swiss Ephemeris beside it:\n    "
        + "\n    ".join(offenders))


def test_the_rule_is_actually_being_exercised(pages_html):
    """A rule nothing triggers is a rule that has quietly stopped applying. Several sections must really name
    AI - if none does any more, the copy has drifted the other way and this file is asleep."""
    with_ai = [(path, key) for path, _, _ in PATHS
               for key, text in Sections(pages_html[path]).sections() if AI.search(text)]
    assert len(with_ai) > 100, f"only {len(with_ai)} sections mention AI at all - is the parser still working?"


@pytest.mark.parametrize("lang", i18n.LANGS)
def test_every_page_carries_the_engine_in_its_chrome_and_its_footer(lang, pages_html):
    """A trust requirement: a short line in the header and in every footer, in the tree's own language."""
    for path, _, page_lang in PATHS:
        if page_lang != lang:
            continue
        html = pages_html[path]
        header = html.split("</header>", 1)[0]
        footer = html.rsplit("<footer", 1)[-1]
        assert ENGINE.search(header), f"{path}: the header names no calculation engine"
        assert ENGINE.search(footer), f"{path}: the footer names no calculation engine"


@pytest.mark.parametrize("lang", i18n.LANGS)
def test_every_tool_page_has_a_trust_line_beside_its_form(lang):
    """A trust requirement: the "is this just a guess?" question is asked at the form, so it is answered there."""
    for key in (*i18n.TOOL_KEYS, "consultation"):
        html = client.get(i18n.url_for(key, lang)).text
        card = html.split('class="card tool__form"', 1)[1].split("</section>", 1)[0]
        line = card.split('class="trust-line"', 1)
        assert len(line) == 2, f"{key}/{lang}: no trust line beside the form"
        assert ENGINE.search(line[1].split("</p>", 1)[0]), f"{key}/{lang}: the trust line does not name the engine"


@pytest.mark.parametrize("lang", i18n.LANGS)
def test_the_consultation_says_what_the_chat_reads_before_the_first_message(lang):
    html = client.get(i18n.url_for("consultation", lang)).text
    trust = html.split('class="chat__trust"', 1)[1].split("</p>", 1)[0]
    assert ENGINE.search(trust) and AI.search(trust), f"consultation/{lang}: {trust!r}"
    # ... and it comes before the log, which is where the first message appears.
    assert html.index('class="chat__trust"') < html.index('id="chat-log"')


@pytest.mark.parametrize("lang", i18n.LANGS)
def test_the_home_hero_leads_with_accuracy(lang):
    """A trust requirement: the hero leads with accuracy, not with the AI - so the engine is named in the hero,
    and it is named before the first time the word AI appears there."""
    html = client.get(i18n.url_for("home", lang)).text
    hero = html.split('class="hero"', 1)[1].split("</section>", 1)[0]
    assert ENGINE.search(hero), f"home/{lang}: the hero never names the engine"
    mentions_ai = AI.search(hero)
    if mentions_ai:
        assert ENGINE.search(hero).start() < mentions_ai.start(), f"home/{lang}: the hero leads with AI"


def test_no_page_makes_a_standalone_ai_claim(pages_html):
    """A trust requirement: never "100% AI" or "fully AI-powered" as a claim, in any tree."""
    banned = re.compile(r"100% AI|fully AI-powered|पूरी तरह AI|संपूर्णपणे AI|पूर्णपणे AI", re.I)
    for path, _, _ in PATHS:
        assert not banned.search(pages_html[path]), path


# ---- the YouTube API Services disclosure --------------------------------------------------------
#
# WHY THESE ARE TESTS AND NOT A PARAGRAPH SOMEBODY REMEMBERS. The YouTube API Services terms oblige
# the site that uploads through the API to disclose it, to link to the YouTube terms and to Google's
# privacy policy, and to say how access is revoked. The upload client is not in this repository - it
# runs in the video pipeline - so nothing here would break if the disclosure were deleted. These
# tests are the only thing standing between a routine edit of the policy copy and a compliance
# failure nobody notices until an API client is suspended.

YOUTUBE_REQUIRED_URLS = (
    "https://www.youtube.com/t/terms",
    "https://policies.google.com/privacy",
    "https://security.google.com/settings/security/permissions",
)


@pytest.mark.parametrize("query", ["", "?design=v1"])
def test_the_privacy_page_carries_the_youtube_disclosure(query):
    """IN BOTH DESIGNS. The rollback design is one query string away on the live site, so a reader can
    be served it at any time - a disclosure that only the new template carries is not a disclosure."""
    html = client.get("/privacy" + query).text
    assert "YouTube API Services" in html
    assert "uses YouTube API Services to upload our own videos" in html
    for url in YOUTUBE_REQUIRED_URLS:
        assert f'href="{url}"' in html, f"{url} is not a link on /privacy{query}"


def test_the_required_urls_are_real_links_and_not_text():
    """"Provide a link" is not met by a URL a reader has to select and paste. This is what the
    `links` filter is for, and it is also the thing most likely to be undone by a template tidy-up."""
    html = client.get("/privacy").text
    for url in YOUTUBE_REQUIRED_URLS:
        assert f'<a href="{url}"' in html, url
    assert "&lt;a href" not in html, "the filter's markup was escaped into visible tags"


def test_the_links_filter_escapes_and_leaves_plain_text_alone():
    """The filter took over the escaping that `{{ block }}` used to do, so it has to be proved to do
    it - a policy page is the last place to open a hole - and proved to be a no-op without a URL."""
    from app.web.routes import _links

    assert str(_links("Plain text, no link.")) == "Plain text, no link."
    assert str(_links('a <b> & "q"')) == "a &lt;b&gt; &amp; &quot;q&quot;"
    # Punctuation after a URL belongs to the sentence, not to the href.
    linked = str(_links("see (https://www.youtube.com/t/terms)."))
    assert 'href="https://www.youtube.com/t/terms"' in linked
    assert linked.endswith(").")


def test_the_privacy_page_dates_itself_after_the_youtube_clause():
    """A "last updated" line older than the newest clause tells the reader the opposite of the truth.
    The clause landed on 2 December 2026, so the page carries its own date rather than the set's."""
    from app.web.policies import PRIVACY

    assert PRIVACY.updated == "2 December 2026"
    assert "Last updated: 2 December 2026" in client.get("/privacy").text


def test_the_no_embed_claim_stays_true():
    """THE CLAIM IS CHECKABLE, SO CHECK IT. The page tells the reader that no YouTube player, script
    or cookie is loaded while they are on this site. The day a template embeds a player or an iframe
    API that stops being true, and the policy becomes a false statement rather than an out-of-date
    one. This test fails on the embed, which is the moment to rewrite the paragraph."""
    from pathlib import Path

    html = client.get("/privacy").text
    assert "We do not embed YouTube players in these pages" in html

    embed = re.compile(r"youtube(-nocookie)?\.com/(embed|iframe_api)|youtu\.be/embed|ytimg\.com", re.I)
    offenders = [p.name for p in Path("app/web/templates").rglob("*.html") if embed.search(p.read_text(encoding="utf-8"))]
    offenders += [p.name for p in Path("app/static").rglob("*.js") if embed.search(p.read_text(encoding="utf-8"))]
    assert not offenders, f"a YouTube embed appeared while /privacy says there is none: {offenders}"
