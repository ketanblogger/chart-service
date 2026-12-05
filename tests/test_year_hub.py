"""/horoscope/2027 - the whole year for all twelve rashis.

"rashifal 2027" asks about the YEAR; the per-rashi pages answer "my sign in 2027". This page is the
one the big term is actually asking for, and it carries what is the same sky for everybody: where the
slow grahas stand, and the year's eclipses.

Invented people only; `tests/` is published.
"""

import pytest
from fastapi.testclient import TestClient

from app.engine import eclipses as ec
from app.main import app
from app.rashifal.year_facts import slow_graha_stays
from app.web import i18n

client = TestClient(app)
YEAR = 2027


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_hub_exists_in_every_tree(lang):
    response = client.get(i18n.url_for("rashifal-year-hub", lang, year=YEAR))
    assert response.status_code == 200


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_it_links_all_twelve_rashi_pages_for_that_year(lang):
    """Twelve cards, into whichever URL actually holds that rashi's year in this tree.

    In Hindi and Marathi the per-rashi year URL 301s to the rolling yearly reading, so the cards
    link there directly: twelve cards into twelve redirects is a hop the reader and the crawler both
    pay for nothing. The hub must still reach all twelve, which is what this is for.
    """
    html = client.get(i18n.url_for("rashifal-year-hub", lang, year=YEAR)).text
    for rashi in i18n.RASHI_KEYS:
        href = (i18n.url_for("rashifal-year", lang, rashi=rashi, year=YEAR)
                if lang in i18n.YEAR_PAGE_LANGS
                else i18n.url_for("rashifal-reading", lang, rashi=rashi, period="yearly"))
        assert f'href="{href}"' in html, (lang, rashi, href)


def test_the_year_route_does_not_shadow_the_rashi_or_period_routes():
    """"/horoscope/2027" must not be read as a rashi slug, and "/horoscope/aries/today" must not be
    read as a year. Starlette matches in registration order, so the typed year route goes first."""
    for path in ("/horoscope/2027", "/horoscope/aries", "/horoscope/aries/2027",
                 "/horoscope/aries/today"):
        assert client.get(path).status_code == 200, path


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_transits_are_shown_without_a_house(lang):
    """The house is the only part that depends on whose chart it is. Showing one here - counted from
    Mesha, because Mesha is first - is the kind of quiet wrongness nobody notices for months."""
    stays = slow_graha_stays(YEAR)
    assert stays
    assert all("house" not in stay for stay in stays)


def test_the_transits_match_what_the_engine_found():
    """Shani enters Mesha in June 2027 and retrogrades back into Meena in October - the example the
    year_facts module's own docstring uses."""
    stays = slow_graha_stays(YEAR)
    shani = [s for s in stays if "Shani" in str(s["graha"])]
    signs = [s["sign"]["name"] for s in shani]
    assert signs == ["Meena", "Mesha", "Meena"], signs


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_every_eclipse_of_the_year_is_listed(lang):
    """A list that quietly omits the three penumbral ones is one a reader cannot check anywhere."""
    html = client.get(i18n.url_for("rashifal-year-hub", lang, year=YEAR)).text
    for one in ec.eclipses(YEAR):
        assert one["date"] in html, (lang, one["date"])


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_kind_is_fully_translated_not_half(lang):
    """"उपछाया lunar" - the adjective translated and the noun not - is worse than either language."""
    for one in ec.eclipses(YEAR):
        name = ec.full_name(one, lang)
        if lang == "en":
            assert "eclipse" in name
        else:
            assert "ग्रहण" in name, name
            assert "(" in name and "eclipse" in name, "the Roman phrase people type comes after it"


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_grahan_shows_city_times_in_the_page_s_own_script(lang):
    """A Hindi page that says "Delhi" in Latin letters reads as machine-made, and the site's own
    language check refuses Latin words in a Devanagari page - which is how this was caught."""
    html = client.get(i18n.url_for("rashifal-year-hub", lang, year=YEAR)).text
    august = next(e for e in ec.eclipses(YEAR) if e["date"] == "2027-08-02")
    for city in august["cities"]:
        assert ec.city_name(city["city"], lang) in html, (lang, city["city"])
        assert city["maximum"] in html
    if lang != "en":
        assert "Mumbai" not in html and "Delhi" not in html


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_penumbral_note_is_on_the_page(lang):
    html = client.get(i18n.url_for("rashifal-year-hub", lang, year=YEAR)).text
    assert ec.PENUMBRAL_NOTE[lang][:40] in html


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_page_sells_nothing_and_points_at_the_free_chart(lang):
    html = client.get(i18n.url_for("rashifal-year-hub", lang, year=YEAR)).text
    body = html.split("<main", 1)[-1].split("</main>", 1)[0]
    assert i18n.url_for("kundali", lang) in body
    assert "₹" not in body


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_the_prose_would_pass_the_site_s_own_checker(lang):
    """The same rules the blog is held to: no guarantee, no harm predicted at anybody.

    THE PROSE, NOT THE WHOLE PAGE. The twelve card labels carry the Hinglish rashi names on purpose -
    "kanya rashi 2027" is 50,000 searches a month and that is the entire reason those pages are
    titled the way they are - and the language check refuses Latin words in a Devanagari page. That
    rule is right for written prose and wrong for a deliberate keyword term, so this reads the intro
    and the answers rather than the whole document."""
    from app.blog import safety
    from app.web import pages as web_pages

    copy = web_pages.content(lang).PAGES["rashifal-year-hub"]
    prose = " ".join([web_pages.fill(copy.intro, year=str(YEAR)),
                      *[web_pages.fill(answer, year=str(YEAR)) for _q, answer in copy.faqs]])
    assert not safety.blocking_terms(prose, lang=lang), prose[:200]


@pytest.mark.parametrize("lang", ["hi", "mr"])
def test_the_transit_table_names_the_grahas_in_devanagari(lang):
    """"Guru" is not a keyword term, unlike the rashi card labels - it is just an untranslated word."""
    html = client.get(i18n.url_for("rashifal-year-hub", lang, year=YEAR)).text
    body = html.split("<main", 1)[-1].split("</main>", 1)[0]
    assert "गुरु" in body or "गुरू" in body
    assert "शनि" in body or "शनी" in body


def test_the_hub_faq_names_exactly_the_signs_the_engine_classifies():
    """The FAQ answers name signs, which is why people search for them - and why the copy would
    outlive the transit in silence. 2028 has a different Shani, and this copy is reached through a
    {year} placeholder, so nothing else would notice. The test reads the sign names out of the
    answers and requires them to be the engine's sets exactly, in each language's own names."""
    from app.rashifal.saturn_state import saturn_state
    from app.web import i18n, pages

    for lang in i18n.LANGS:
        keys = i18n.rashis_by_demand(lang)
        # Each language names the signs its own way: Mesh and Singh in English, मेष and सिंह in
        # Hindi, धनू rather than धनु in Marathi. Match on the name the page itself uses.
        field = "latin" if lang == "en" else "rashi"
        names = {key: i18n.rashi_names(key, lang)[field] for key in keys}

        want_sade = {k for k in keys if saturn_state(k, "2027")["sade_sati"]}
        want_dhaiya = {k for k in keys if saturn_state(k, "2027")["dhaiya"]}
        assert want_sade and want_dhaiya, (lang, want_sade, want_dhaiya)

        faqs = pages.get("rashifal-year-hub", lang, year="2027").faqs
        assert 8 <= len(faqs) <= 10, (lang, len(faqs))

        # A sign is "named" by an answer when the page's own word for it appears. Inflected forms
        # (मेषेत, Vrishabh in Vrishabha) still contain the base name, which is why this is a
        # substring test and not an equality one.
        named = [{k for k, name in names.items() if name in answer} for _, answer in faqs]
        assert want_sade in named, (lang, "no answer names exactly the sade sati signs", want_sade,
                                    [sorted(n) for n in named])
        assert want_dhaiya in named, (lang, "no answer names exactly the dhaiya signs", want_dhaiya,
                                      [sorted(n) for n in named])


def test_the_hub_body_never_states_a_sign_count_the_engine_contradicts():
    """The Hindi and Marathi bodies said two signs had sade sati, two had a dhaiya and the remaining
    eight had nothing. The engine says four, four and four, and the sentence sat directly above a
    generated table that said so. Nothing caught it: the Saturn declaration check covers the 36
    readings, the word counts were met, and the language checker only reads for language.

    So any number word in a sentence that talks about how many signs are affected has to agree with
    the engine. The check is deliberately narrow - a sentence about four months or eight months is
    not a claim about signs, and this must not fire on those."""
    import re

    from app.rashifal.saturn_state import saturn_state
    from app.web import i18n, pages

    WORDS = {
        "en": {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
               "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12},
        "hi": {"एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8,
               "नौ": 9, "दस": 10, "ग्यारह": 11, "बारह": 12},
        "mr": {"एक": 1, "एकी": 1, "दोन": 2, "दोघ": 2, "तीन": 3, "चार": 4, "पाच": 5, "सहा": 6,
               "सात": 7, "आठ": 8, "नऊ": 9, "दहा": 10, "अकरा": 11, "बारा": 12},
    }
    # The word for "sign" in each tree, which is what makes a sentence a claim about signs rather
    # than about months. Marathi inflects it, so the stem is enough.
    SIGN = {"en": ("sign",), "hi": ("राशि", "राशियों"), "mr": ("राशी", "राशीं", "राश")}

    year = "2027"
    for lang in i18n.LANGS:
        keys = i18n.rashis_by_demand(lang)
        counts = {
            sum(1 for k in keys if saturn_state(k, year)["sade_sati"]),
            sum(1 for k in keys if saturn_state(k, year)["dhaiya"]),
            sum(1 for k in keys if not saturn_state(k, year)["sade_sati"]
                and not saturn_state(k, year)["dhaiya"]),
            # "one sign" is a unit ("Shani takes about two and a half years to cross one sign")
            # and "all twelve signs" is the whole zodiac. Neither is a claim about a population,
            # so both are always fair to say. 2 and 8 - the numbers that were wrong - are not.
            1,
            12,
        }
        assert counts, lang

        body = []

        def _flat(value):
            if isinstance(value, str):
                body.append(value)
            elif isinstance(value, dict):
                for inner in value.values():
                    _flat(inner)
            elif isinstance(value, (list, tuple)):
                for inner in value:
                    _flat(inner)

        _flat(pages.get("rashifal-year-hub", lang, year=year).extra.get("body") or "")
        assert body, lang

        # THE NUMBER HAS TO MODIFY THE SIGN WORD. "worth two minutes", "the two are different"
        # and "the gap between the two" are all in the English body and none of them counts
        # signs, so a sentence that merely contains both words proves nothing. One intervening
        # word is allowed ("four more signs"), which is as far as the claim shape goes.
        for sentence in re.split(r"[.।]\s*", " ".join(body)):
            for word, number in WORDS[lang].items():
                for sign_word in SIGN[lang]:
                    if re.search(rf"{re.escape(word)}\S*\s+(\S+\s+)?{re.escape(sign_word)}",
                                 sentence):
                        assert number in counts, (lang, number, word, sentence[:160])
