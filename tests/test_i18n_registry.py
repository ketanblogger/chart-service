"""The URL registry (app/web/i18n.py): SEO map paths, round-trips, hreflang sets, legacy redirects."""

import pytest

from app.web import i18n


def test_the_marathi_sign_names_come_from_the_one_table_that_owns_them():
    """A THIRD copy of the Marathi sign spellings lived here and drifted. On 2026-09-30 it still said धनु at
    position nine while `app/rashifal/i18n.py`, `app/pdf/labels.py` and the hand-written Marathi page copy all
    said धनू - so the Dhanu page's TITLE read "धनु राशिभविष्य" above a body that wrote धनू forty-two times.

    `_DEVA_NAMES` is derived from `rashifal.i18n.rashi_name` now, so this asserts the property rather than the
    spelling: every Marathi name is what that function returns, and Hindi is untouched by the derivation (the
    two tuples were identical before it, which is why the change was safe to make in one line)."""
    from app.rashifal.i18n import rashi_name

    for lang in ("hi", "mr"):
        assert i18n._DEVA_NAMES[lang] == tuple(rashi_name(index, lang) for index in range(1, 13)), lang
    assert i18n._DEVA_NAMES["mr"][8] == "धनू" and i18n._DEVA_NAMES["hi"][8] == "धनु"
    assert i18n._DEVA_NAMES["mr"][6] == "तूळ" and i18n._DEVA_NAMES["hi"][6] == "तुला"
    # the two that differ are the ONLY two: a third would mean the rashifal table moved and nobody noticed
    differ = [h for h, m in zip(i18n._DEVA_NAMES["hi"], i18n._DEVA_NAMES["mr"]) if h != m]
    assert differ == ["तुला", "धनु"]


def test_paths_are_exactly_the_seo_map():
    expected = {
        ("home", "en"): "/", ("home", "hi"): "/hi/", ("home", "mr"): "/mr/",
        ("kundali", "en"): "/birth-chart", ("kundali", "hi"): "/hi/kundli", ("kundali", "mr"): "/mr/kundali",
        ("matching", "en"): "/horoscope-matching", ("matching", "hi"): "/hi/kundali-matching",
        ("matching", "mr"): "/mr/patrika-matching",
        ("mangal-dosha", "en"): "/mangal-dosha", ("mangal-dosha", "hi"): "/hi/mangal-dosha",
        ("mangal-dosha", "mr"): "/mr/mangal-dosha",
        ("sade-sati", "en"): "/sade-sati", ("sade-sati", "hi"): "/hi/sade-sati", ("sade-sati", "mr"): "/mr/sade-sati",
        ("consultation", "en"): "/ai-astrologer", ("consultation", "hi"): "/hi/ai-jyotish",
        ("consultation", "mr"): "/mr/ai-jyotish",
        ("rashifal-hub", "en"): "/horoscope", ("rashifal-hub", "hi"): "/hi/rashifal",
        ("rashifal-hub", "mr"): "/mr/rashi-bhavishya",
        ("rashifal-weekly", "en"): "/horoscope/weekly", ("rashifal-weekly", "hi"): "/hi/rashifal/saptahik",
        ("rashifal-weekly", "mr"): "/mr/rashi-bhavishya/saptahik",
    }
    for (key, lang), path in expected.items():
        assert i18n.url_for(key, lang) == path


def test_rashifal_paths_per_language():
    assert i18n.url_for("rashifal-reading", "en", rashi="tula", period="today") == "/horoscope/libra/today"
    assert i18n.url_for("rashifal-reading", "hi", rashi="tula", period="today") == "/hi/rashifal/tula/aaj"
    assert i18n.url_for("rashifal-reading", "mr", rashi="simha", period="monthly") == "/mr/rashi-bhavishya/singh/masik"
    assert i18n.url_for("rashifal-reading", "hi", rashi="mesha", period="6-months") == "/hi/rashifal/mesh/6-mahine"
    assert i18n.url_for("rashifal-reading", "mr", rashi="meena", period="yearly") == "/mr/rashi-bhavishya/meen/varshik"
    assert i18n.url_for("rashifal-reading", "en", rashi="karka", period="weekly") == "/horoscope/cancer/weekly"
    assert i18n.url_for("rashifal-rashi", "hi", rashi="vrishchika") == "/hi/rashifal/vrishchik"
    assert i18n.url_for("rashifal-rashi", "en", rashi="dhanu") == "/horoscope/sagittarius"
    # the SEO map's spellings, in zodiac order
    assert i18n.RASHI_SLUGS["hi"] == ("mesh", "vrishabh", "mithun", "kark", "singh", "kanya", "tula", "vrishchik",
                                      "dhanu", "makar", "kumbh", "meen")
    assert i18n.RASHI_SLUGS["mr"] == i18n.RASHI_SLUGS["hi"]
    assert i18n.RASHI_SLUGS["en"][0] == "aries" and i18n.RASHI_SLUGS["en"][-1] == "pisces"
    assert i18n.PERIOD_KEYS == ("today", "weekly", "monthly", "6-months", "yearly")  # "monthly" replaced "3-months"


def test_rashi_keys_are_the_engine_slugs():
    from app.engine.constants import sign_info

    assert list(i18n.RASHI_KEYS) == [sign_info(i)["slug"] for i in range(12)]
    assert [sign_info(i)["key"].lower() for i in range(12)] == list(i18n.RASHI_SLUGS["en"])


def test_rashi_key_accepts_any_spelling():
    for value in ("tula", "libra", 7):
        assert i18n.rashi_key(value) == "tula"
    assert i18n.rashi_key("mesh") == i18n.rashi_key("mesha") == i18n.rashi_key("aries") == "mesha"
    assert i18n.rashi_index("pisces") == 12
    with pytest.raises(KeyError):
        i18n.rashi_key("weekly")
    with pytest.raises(KeyError):
        i18n.rashi_key(13)


def test_url_for_rejects_bad_input():
    with pytest.raises(KeyError):
        i18n.url_for("nope")
    with pytest.raises(KeyError):
        i18n.url_for("about", "hi")  # policy pages are English-only
    with pytest.raises(KeyError):
        i18n.url_for("rashifal-reading", "en", rashi="tula")  # period missing
    with pytest.raises(KeyError):
        i18n.url_for("rashifal-reading", "en", rashi="tula", period="3-months")  # retired period
    with pytest.raises(KeyError):
        i18n.url_for("home", "en", rashi="tula")


def test_every_path_round_trips_and_is_unique():
    rows = list(i18n.all_paths())
    paths = [row[0] for row in rows]
    # (6 + 2 + 12 + 60) x 3 languages, + 6 English-only policy pages, + 1 English-only CALCULATOR.
    # That last term is deliberately its own: it is a page in i18n.EN_ONLY_TOOL_KEYS, which is a different
    # thing from a policy page and from a page whose translation is missing. If /sidereal-birth-chart ever
    # gains hi and mr twins it leaves this term and joins the x 3 group, moving the total by three rather
    # than by one - so check which of those two worlds you are in before adjusting the number.
    # 285 since the rashi-in-english family landed: 249 + 12 rashis x 3 trees.
    # THE MANTRA PAGES ARE COUNTED, NOT PINNED, because their number is a function of the date:
    # two texts go live each morning of the release window, so a flat number here would have turned
    # this test red on 9 November 2026 by itself and stayed red for ten days. The pin still catches
    # a page nobody meant to add - it is 598 plus exactly what the release gate says is live.
    from app.mantra import texts as mantra_texts

    # Plus the dated monthly pages that have been DECLARED - one URL per rashi per tree the month was
    # written in. Publishing a month is an edit to DATED_MONTH_LANGS, so this moves with a release
    # and never with whatever a sibling suite happened to store first.
    from app.rashifal.periods import DATED_MONTH_LANGS, RASHI_SLUGS

    dated = sum(len(langs) for langs in DATED_MONTH_LANGS.values()) * len(RASHI_SLUGS)
    # THE PER-RASHI YEAR PAGES ARE DERIVED, not inside the baseline, because they are no longer one
    # family across all three trees. /hi/rashifal/<rashi>/2027 and the Marathi twin 301 to the
    # rolling yearly reading - which carries the same transit table plus the written text - so they
    # are published in i18n.YEAR_PAGE_LANGS only. Adding 2028, or writing an English 2027 reading
    # and publishing that tree's pages, moves this term instead of needing a new number here.
    years = len(RASHI_SLUGS) * len(i18n.YEAR_PAGES) * len(i18n.YEAR_PAGE_LANGS)
    # AND THE ROLLING YEARLY SLUG IS NO LONGER A PAGE IN EVERY TREE. Where the dated year is
    # published, /varshik 302s to it and is not a published url - so the 562 baseline, which counted
    # twelve rashis x three trees for that slug, over-counts by whatever has been taken over.
    # Derived rather than pinned: declaring "en" when its twelve readings land moves this by itself,
    # and so does the turn of the year, which is the whole reason the dated key exists.
    rolling_taken_over = len(RASHI_SLUGS) * (len(i18n.LANGS) - len(i18n.rolling_year_langs()))
    # 577 since 7 Dec 2026: 571, +3 for /support (one url per tree, landed on the 7th and this
    # number was not moved with it, so this test had been red before anybody added anything else)
    # and +3 for the Varsh Darpan sales page. Like the other year keys in this baseline it counts
    # ONE year's worth; releasing a second year moves all of them together, which is why they are
    # not derived separately.
    #
    # THE BLOG POSTS ARE COUNTED, NOT PINNED, for exactly the reason the mantra texts are. They go
    # live on a schedule, so a flat number here turns red on a morning when nobody touched the
    # registry - which is what two of them had just done. Deriving it keeps what this test is for:
    # a page nobody meant to add still moves the total, a release does not.
    from app.blog import store as blog_store

    expected = (577 - rolling_taken_over + years + 2 + 2 * len(mantra_texts.live()) + dated
                + len(blog_store.published_slugs()))
    assert len(paths) == len(set(paths)) == expected

    # AND THE WHOLE URL SPACE ROUND-TRIPS, not only what is live today.
    #
    # This test used to check resolve() over all_paths() alone, which for the mantra pages is the
    # RELEASED set - empty until 9 November 2026. So the 40 text URLs were never round-tripped by
    # anything, and resolve() returned None for every one of them: _REVERSE is built once at import
    # from the released set, so on a release morning the page answered 200 while the registry
    # denied knowing its URL, and would have until somebody restarted the server. A test that
    # iterates a date-dependent population tests nothing on the days that population is empty.
    everything = list(i18n.all_paths(everything=True))
    every_path = [row[0] for row in everything]
    # THE DATED MONTHLY URLS ARE ALL HERE, released or not: every january-2027 and its eleven
    # siblings, for twelve rashis in three trees. That is what `everything` is for - which URLs
    # BELONG to a page key is static, and the reverse index has to resolve one the moment it is
    # written rather than after a restart. Derived from the constants so adding 2028 moves it.
    from app.rashifal.periods import ALL_DATED_MONTHS, RASHI_SLUGS

    dated = len(ALL_DATED_MONTHS) * len(RASHI_SLUGS) * len(i18n.LANGS)
    assert dated == 432
    # `years` again, not 598's three trees: a redirecting year URL is not an unreleased page the way
    # an undeclared month is - it will never be a page in that tree - so it is absent from the whole
    # URL space too, not just from the published one.
    # 577 for the same two reasons as the published baseline above: /support and the Varsh Darpan
    # sales page, three urls per tree each. The blog is NOT added here - the whole URL space is what
    # the registry can spell, and a blog post's url comes from the store rather than the registry.
    assert len(every_path) == len(set(every_path)) == 577 + years + 2 + 2 * len(mantra_texts.PHASE_1) + dated
    for path, key, lang, params in everything:
        assert i18n.resolve(path) == (key, lang, params), path
        assert i18n.url_for(key, lang, **params) == path
        assert i18n.lang_of_path(path) == lang
    for path, key, lang, params in rows:
        assert i18n.resolve(path) == (key, lang, params)
        assert i18n.url_for(key, lang, **params) == path
        assert i18n.lang_of_path(path) == lang
    # 180 rolling readings (12 rashis x 5 periods x 3 trees) PLUS the dated monthly pages declared
    # so far - one per rashi per tree the month was written in. Both terms are derived, so releasing
    # a month moves the second and nothing else.
    from app.rashifal.periods import DATED_MONTH_LANGS, PERIOD_SLUGS as ROLLING, RASHI_SLUGS

    # Four rolling periods in every tree, plus the yearly slug only where it is still a page rather
    # than a redirect to the dated year.
    rolling = ((len(ROLLING) - 1) * len(RASHI_SLUGS) * len(i18n.LANGS)
               + len(RASHI_SLUGS) * len(i18n.rolling_year_langs()))
    dated = sum(len(langs) for langs in DATED_MONTH_LANGS.values()) * len(RASHI_SLUGS)
    assert rolling == 144 + 12 * len(i18n.rolling_year_langs())
    assert sum(1 for row in rows if row[1] == "rashifal-reading") == rolling + dated


def test_weekly_hub_never_collides_with_a_rashi_slug():
    assert i18n.resolve("/horoscope/weekly") == ("rashifal-weekly", "en", {})
    assert i18n.resolve("/hi/rashifal/saptahik") == ("rashifal-weekly", "hi", {})
    assert i18n.resolve("/mr/rashi-bhavishya/saptahik") == ("rashifal-weekly", "mr", {})
    reserved = {slug for slugs in i18n.PERIOD_SLUGS.values() for slug in slugs.values()}
    for slugs in i18n.RASHI_SLUGS.values():
        assert not reserved & set(slugs)


def test_resolve_misses():
    for path in ("/nope", "/hi/horoscope", "/horoscope/tula", "/hi/rashifal/libra", "/mr/rashi-bhavishya/tula/today",
                 "/horoscope/libra/aaj", "/horoscope/libra/3-months", "/hi/about", "/birth-chart/"):
        assert i18n.resolve(path) is None, path
    assert i18n.resolve("/hi") == ("home", "hi", {})
    assert i18n.lang_of_path("/hindi-page") == "en" and i18n.lang_of_path("/mr/whatever") == "mr"


def test_alternates_are_absolute_and_identical_across_languages(monkeypatch):
    monkeypatch.setenv("BASE_URL", "https://rashikundli.com/")
    links = i18n.alternates("matching")
    assert links == {"en": "https://rashikundli.com/horoscope-matching", "hi": "https://rashikundli.com/hi/kundali-matching",
                     "mr": "https://rashikundli.com/mr/patrika-matching",
                     "x-default": "https://rashikundli.com/horoscope-matching"}
    reading = i18n.alternates("rashifal-reading", rashi="kumbha", period="weekly")
    assert reading["hi"] == "https://rashikundli.com/hi/rashifal/kumbh/saptahik"
    assert reading["x-default"] == reading["en"] == "https://rashikundli.com/horoscope/aquarius/weekly"
    assert i18n.alternates("home")["mr"] == "https://rashikundli.com/mr/"
    assert i18n.alternates("privacy") == {}  # single-language page: no hreflang
    for ref in i18n.all_pages():
        links = ref.alternates()
        if len(ref.langs) > 1:
            # THE PAGE'S OWN LANGUAGES, not all three. This asserted {en, hi, mr, x-default} for
            # every multi-language page, which was true while every such page was in all three
            # trees; the mantra pages are Hindi and English only, and the property that actually
            # matters is that hreflang names exactly the trees the page exists in - claiming a
            # Marathi twin that does not exist is the error this is guarding against.
            assert set(links) == {*ref.langs, "x-default"}
            assert [links[lang] for lang in ref.langs] == [ref.url(lang) for lang in ref.langs]


@pytest.mark.parametrize("old, query, new", [
    ("/janam-kundali", "", "/birth-chart"),
    ("/kundali-matching", "", "/horoscope-matching"),
    ("/consultation", "", "/ai-astrologer"),
    ("/marathi-kundali", "", "/mr/kundali"),
    ("/hi/kundali", "", "/hi/kundli"),   # the Hindi chart page's slug before the rename; Marathi keeps "kundali"
    ("/hi/kundali/", "", "/hi/kundli"),
    ("/rashifal", "", "/horoscope"),
    ("/rashifal", "lang=mr", "/mr/rashi-bhavishya"),
    ("/rashifal/", "lang=hi", "/hi/rashifal"),
    ("/rashifal/mesha", "", "/horoscope/aries"),
    ("/rashifal/kanya", "", "/horoscope/virgo"),
    ("/rashifal/vrishchika", "?lang=hi", "/hi/rashifal/vrishchik"),
    ("/rashifal/tula/today", "", "/horoscope/libra/today"),
    ("/rashifal/mesha/3-months", "", "/horoscope/aries/monthly"),
    ("/rashifal/mesha/3-months", "lang=hi", "/hi/rashifal/mesh/masik"),
    # Destination DERIVED, not written out: the legacy yearly url lands wherever that tree publishes
    # its year reading, which is the dated page where one exists and the rolling slug where it does
    # not. A literal here would have to be edited every January, and would pass for the wrong reason
    # in between.
    ("/rashifal/simha/yearly", "lang=mr", None),
    ("/rashifal/dhanu/weekly", "lang=xx", "/horoscope/sagittarius/weekly"),
])
def test_legacy_redirects_are_single_hop(old, query, new):
    if new is None:   # a yearly url: wherever that tree publishes its year reading
        lang = query.removeprefix("lang=") if query.startswith("lang=") else "en"
        rashi = old.strip("/").split("/")[1]
        new = i18n.year_reading_path(lang, rashi)
    assert i18n.legacy_redirect(old, query) == new
    assert i18n.resolve(new) is not None  # lands on a real page: no chain
    assert i18n.legacy_redirect(new) is None


def test_legacy_redirect_ignores_everything_else():
    for path in ("/", "/birth-chart", "/rashifal/libra", "/rashifal/mesh", "/rashifal/mesha/monthly",
                 "/rashifal/mesha/today/extra", "/horoscope", "/hi/kundli", "/mr/kundali"):
        assert i18n.legacy_redirect(path) is None, path


def test_demand_order_and_switcher():
    for lang in i18n.LANGS:
        assert sorted(i18n.rashis_by_demand(lang)) == sorted(i18n.RASHI_KEYS)
    assert i18n.rashis_by_demand("hi")[:3] == ("tula", "kumbha", "kanya")
    assert i18n.rashis_by_demand("en")[0] == "karka" and i18n.rashis_by_demand("mr")[0] == "simha"
    links = i18n.switcher("rashifal-reading", "hi", rashi="tula", period="today")
    assert [(item["lang"], item["path"], item["current"]) for item in links] == [
        ("en", "/horoscope/libra/today", False), ("hi", "/hi/rashifal/tula/aaj", True),
        ("mr", "/mr/rashi-bhavishya/tula/aaj", False)]
    assert [item["path"] for item in i18n.switcher("privacy", "en")] == ["/privacy", "/hi/", "/mr/"]
    assert [item["path"] for item in i18n.switcher(None, "en")] == ["/", "/hi/", "/mr/"]


def test_no_page_key_is_defined_twice():
    """A DICT LITERAL ACCEPTS A REPEATED KEY IN SILENCE and keeps the last one.

    Adding the per-rashi Sade Sati pages under the key "sade-sati" - already the free calculator's - did
    not raise, did not warn, and replaced the calculator's own URL with a template containing {rashi}.
    What surfaced was a KeyError from an unrelated loop in routes.py, three steps away from the cause. The
    source is the only place this can be seen, so it is read as text: every key the PAGES literal spells,
    counted.
    """
    import ast
    import pathlib

    source = pathlib.Path(i18n.__file__).read_text()
    tree = ast.parse(source)
    # PAGES carries a type annotation, so it is an AnnAssign and not an Assign. Matching only Assign
    # found nothing and the `next()` raised StopIteration - a test that failed loudly, but for its own
    # reason rather than the code's, and one that would have "passed" just as easily had I written a
    # default into the next() call.
    pages_dict = next(
        node.value for node in ast.walk(tree)
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None
        and any(getattr(t, "id", None) == "PAGES"
                for t in (node.targets if isinstance(node, ast.Assign) else [node.target])))
    keys = [k.value for k in pages_dict.keys if isinstance(k, ast.Constant)]
    duplicates = sorted({k for k in keys if keys.count(k) > 1})
    assert not duplicates, f"PAGES defines these keys more than once, and the later one silently wins: {duplicates}"
