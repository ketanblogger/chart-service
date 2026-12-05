"""The period switcher and the 2027 card: the only visible way from a reading to another period.

WHAT THESE TESTS GUARD, and why they are not about appearance. On 2 December 2026 /horoscope - the
busiest indexed page on the site - carried a visible link to the weekly reading and to nothing else.
The monthly and yearly readings existed, were generated, were in the sitemap and were mentioned in
the page's own FAQ, and a reader had no way to click to one. The only 2027 entry was a line in the
footer, in the month when "2027 rashifal" is searched.

So these check reachability and nothing else: that the strip is on every page it should be, in all
three trees, that every chip resolves 200, and that the year chip points at the page that declares
itself canonical rather than the one that redirects to it. A strip whose job is discoverability is
the worst possible place for a link that does not work.
"""

from __future__ import annotations

import re

import pytest

from app.rashifal.periods import RASHI_SLUGS
from app.web import i18n, site
from tests.test_web import client

LANGS = ("en", "hi", "mr")
YEAR = i18n.YEAR_PAGES[0]
CHIP = re.compile(r'<(a|span) class="chip"(?: aria-current="page")? ?(?:href="([^"]+)")?>([^<]+)</\1>')


def _chips(html: str) -> list[tuple[str, str, str]]:
    return [(m.group(1), m.group(2) or "", m.group(3).strip()) for m in CHIP.finditer(html)]


def _strip(html: str) -> str:
    assert 'class="chip-list period-strip"' in html, "no period strip on the page"
    return html.split('class="chip-list period-strip"', 1)[1].split("</ul>", 1)[0]


# ---- the strip is there, in every tree ----------------------------------------------------------


@pytest.mark.parametrize("lang", LANGS)
def test_the_hub_and_the_weekly_hub_carry_the_strip(lang):
    for key in ("rashifal-hub", "rashifal-weekly"):
        html = client.get(i18n.url_for(key, lang)).text
        chips = _chips(_strip(html))
        assert len(chips) == 3, f"{key}/{lang}: {chips}"
        # Exactly one of them is the page we are on, and it is not a link.
        here = [c for c in chips if c[0] == "span"]
        assert len(here) == 1 and not here[0][1], f"{key}/{lang}: current chip is a link"


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("period", ["today", "weekly", "monthly"])
def test_every_sign_reading_carries_the_four_chips(lang, period):
    """All twelve signs, not a sample: the strip is built per rashi, and "it works for mesha" is the
    kind of evidence that hides a sign whose slug differs in one tree."""
    for rashi in RASHI_SLUGS:
        path = i18n.url_for("rashifal-reading", lang, rashi=rashi, period=period)
        chips = _chips(_strip(client.get(path).text))
        assert len(chips) == 4, f"{path}: {chips}"
        assert sum(1 for c in chips if c[0] == "span") == 1, f"{path}: current chip not marked once"


# ---- every chip resolves ------------------------------------------------------------------------


@pytest.mark.parametrize("lang", LANGS)
def test_every_chip_link_answers_200(lang):
    """THE WHOLE POINT. Collected from the rendered pages rather than rebuilt from the helper, so a
    URL the template mangles is caught here and not merely a helper that returns the right string."""
    seen: dict[str, int] = {}
    paths = [i18n.url_for("rashifal-hub", lang), i18n.url_for("rashifal-weekly", lang)]
    paths += [i18n.url_for("rashifal-reading", lang, rashi=r, period="today") for r in RASHI_SLUGS]
    for path in paths:
        for kind, href, _label in _chips(_strip(client.get(path).text)):
            if kind == "a" and href not in seen:
                seen[href] = client.get(href).status_code
    assert seen, "no chip links found at all"
    assert all(code == 200 for code in seen.values()), {u: c for u, c in seen.items() if c != 200}


@pytest.mark.parametrize("lang", LANGS)
def test_the_year_chip_points_at_the_dated_page_not_the_rolling_slug(lang):
    """/horoscope/aries/yearly declares /horoscope/aries/2027 as its canonical, so a chip aimed at
    the rolling slug would spend the click and the link on a URL that calls itself a duplicate.
    Checked against the canonical the page actually prints, not against a remembered rule."""
    for rashi in ("mesha", "dhanu"):
        path = i18n.url_for("rashifal-reading", lang, rashi=rashi, period="today")
        year_chips = [c for c in _chips(_strip(client.get(path).text)) if c[2] == str(YEAR)]
        assert len(year_chips) == 1, f"{path}: no {YEAR} chip"
        target = year_chips[0][1]
        rolling = i18n.url_for("rashifal-reading", lang, rashi=rashi, period="yearly")
        assert target != rolling, f"{path}: the year chip points at the rolling slug"
        canon = re.search(r'<link rel="canonical" href="([^"]+)"', client.get(rolling).text)
        assert canon and canon.group(1).endswith(target), (target, canon and canon.group(1))


# ---- the 2027 card ------------------------------------------------------------------------------


@pytest.mark.parametrize("lang", LANGS)
def test_the_year_card_is_on_the_hub_and_on_every_sign_daily_page(lang):
    hub = client.get(i18n.url_for("rashifal-hub", lang)).text
    assert 'id="year-ahead"' in hub
    assert i18n.url_for("rashifal-year-hub", lang, year=YEAR) in hub
    for rashi in RASHI_SLUGS:
        path = i18n.url_for("rashifal-reading", lang, rashi=rashi, period="today")
        html = client.get(path).text
        assert 'id="year-ahead"' in html, f"{path}: no {YEAR} card"
        assert i18n.year_reading_path(lang, rashi, year=YEAR) in html, path


@pytest.mark.parametrize("lang", LANGS)
def test_the_card_is_not_repeated_where_the_strip_already_shows_the_year(lang):
    """On the weekly, monthly and yearly readings the year chip is already a few pixels away. A card
    repeating a link that is in view is how a page starts looking like an advert for itself."""
    for period in ("weekly", "monthly", "yearly"):
        path = i18n.url_for("rashifal-reading", lang, rashi="mesha", period=period)
        assert 'id="year-ahead"' not in client.get(path).text, path


@pytest.mark.parametrize("lang", LANGS)
def test_the_card_reads_in_its_own_tree_and_prints_no_placeholder(lang):
    """The heading is the tree's own `year_link` string filled with the year. An unfilled {year}
    would be visible to the reader, which is the failure mode of every templated label."""
    html = client.get(i18n.url_for("rashifal-reading", lang, rashi="mesha", period="today")).text
    card = html.split('id="year-ahead"', 1)[1].split("</section>", 1)[0]
    assert str(YEAR) in card
    assert "{" not in card and "}" not in card, card


@pytest.mark.parametrize("lang", LANGS)
def test_the_offer_disappears_with_the_flag_but_the_card_does_not(lang, monkeypatch):
    """The offer is flagged; the free year reading is published either way. Hiding the way to it
    along with the paid line would restore exactly the gap this card was added to close."""
    path = i18n.url_for("rashifal-reading", lang, rashi="mesha", period="today")
    offer = i18n.url_for("offer-2027", lang)

    def card(html: str) -> str:
        assert 'id="year-ahead"' in html, "the card went with the flag"
        return html.split('id="year-ahead"', 1)[1].split("</section>", 1)[0]

    assert f'href="{offer}"' in card(client.get(path).text)

    monkeypatch.setattr(site, "OFFER_2027", False)
    html = client.get(path).text
    # SCOPED TO THE CARD DELIBERATELY. The site footer links the 2027 landing page whatever the flag
    # says, and that is the existing decision rather than a leak: tests/test_offer_2027.py strips the
    # footer for the same reason, because a page has to stay reachable by hand. What the flag governs
    # is the INSERT, so the insert is what is asserted gone.
    assert f'href="{offer}"' not in card(html), "the flag does not turn the card's offer off"
    assert i18n.year_reading_path(lang, "mesha", year=YEAR) in card(html)


# ---- the two decisions worth pinning ------------------------------------------------------------


@pytest.mark.parametrize("lang", LANGS)
def test_the_hub_strip_omits_monthly_because_no_such_page_exists(lang):
    """NOT AN OVERSIGHT. Monthly and yearly readings are per-rashi; no tree has an all-signs monthly
    page, so the hub's strip carries today, the weekly hub and the dated year hub. The day an
    all-signs monthly hub is built, this test is the reminder to add its chip."""
    labels = [c[2] for c in _chips(_strip(client.get(i18n.url_for("rashifal-hub", lang)).text))]
    from app.web import pages

    monthly = pages.get("rashifal-hub", lang).extra["period_monthly"]
    assert monthly not in labels
    assert "rashifal-monthly" not in i18n.PAGES, "an all-signs monthly page exists now; add the chip"


@pytest.mark.parametrize("lang", LANGS)
def test_both_designs_carry_the_strip(lang):
    """`?design=v1` is one query string away on the live site. A switcher only the new design has is
    a switcher half the readers of a rollback would not see."""
    for query in ("", "?design=v1"):
        html = client.get(i18n.url_for("rashifal-hub", lang) + query).text
        assert 'class="chip-list period-strip"' in html, f"{lang}{query}"
        assert 'id="year-ahead"' in html, f"{lang}{query}"
