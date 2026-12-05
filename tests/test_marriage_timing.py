"""The "shaadi kab hogi" tool: supportive periods, and never a date.

THE MOST IMPORTANT TEST IN THIS FILE IS THE ONE THAT CHECKS WHAT THE PAGE DOES NOT SAY. "meri shadi kab
hogi" is asked 50,000 times a month by people who want a date, and a chart has none to give. The page is
built so that the honest sentence is the first thing above the form rather than a footnote under the
result - somebody should read that there is no date before they type their birth details in.
"""
from __future__ import annotations

import datetime as dt
import re

import pytest
from fastapi.testclient import TestClient

from app.engine.chart import compute_chart
from app.engine.timing import TOPICS, indications, supportive_lords, transit_openings, windows
from app.main import app
from app.web import i18n
from app.web.marriage_timing import COPY, view

client = TestClient(app)
PAGES = [("en", "/when-will-i-get-married"), ("hi", "/hi/shadi-kab-hogi"), ("mr", "/mr/lagna-kadhi-hoil")]
TODAY = dt.date(2026, 10, 22)


def chart_at(hour: int = 7, minute: int = 30):
    """An invented person, as every test on this site uses."""
    return compute_chart(dt.date(1990, 5, 14), dt.time(hour, minute), 18.52, 73.86, "Asia/Kolkata")


@pytest.mark.parametrize("lang, path", PAGES)
def test_the_page_never_promises_that_it_will_happen(lang, path):
    """No future-tense claim about the reader's life, in any of the three languages."""
    import html as _html

    # SPLIT PAST THE OPENING TAG, AND UNESCAPE. Splitting on "<main" leaves ` class="..." >` behind,
    # which has no leading angle bracket, so the tag stripper keeps it and the checker then objects
    # to Latin words like "main" and "middot" that no reader ever sees. A test that reports markup
    # as a copy problem trains you to ignore it.
    document = client.get(path).text
    inner = document.split("<main", 1)[1]
    inner = inner.split(">", 1)[1].split("</main>", 1)[0]
    body = _html.unescape(re.sub(r"<[^>]+>", " ", inner))
    # THE PHRASES THAT ARE PROMISES WHATEVER SURROUNDS THEM. A future-tense claim about the reader
    # cannot be rescued by a negation nearby, so these stay a flat list.
    forbidden = {
        "en": ["you will marry", "will get married in", "certain to", "definitely"],
        "hi": ["निश्चित रूप से", "पक्का होगा"],
        "mr": ["नक्कीच होईल", "खात्रीने होईल"],
    }[lang]
    for phrase in forbidden:
        assert phrase.lower() not in body.lower(), f"{path} promises: {phrase!r}"

    # THE WORD "GUARANTEE" IS NOT ON THAT LIST ANY MORE, and that is the proprietor's decision.
    # Forbidding it outright stopped this page saying "this is not a guarantee", which is the
    # opposite of a promise and the thing the page most needs to say. app/blog/safety.py knows the
    # difference in all three languages - it checks for a negation on either side of the word,
    # because Hindi and Marathi negate after the noun - so the judgement lives there, once, instead
    # of being a word list per test.
    from app.blog import safety

    assert not safety.blocking_terms(body, lang=lang), f"{path}: {safety.blocking_terms(body, lang=lang)}"


@pytest.mark.parametrize("lang, path", PAGES)
def test_the_honest_line_sits_above_the_form(lang, path):
    """Not in a footnote. Somebody who came for a date should read that there isn't one BEFORE they type
    their birth details in."""
    html = client.get(path).text
    main = html.split("<main", 1)[1]
    honest = main.index(COPY[lang]["honest"])
    form = main.index("marriage-form")
    assert honest < form, f"{path}: the caveat comes after the form"


@pytest.mark.parametrize("lang, path", PAGES)
def test_the_page_offers_the_astrologer_with_the_topic(lang, path):
    html = client.get(path).text
    assert f'href="{i18n.url_for("consultation", lang)}?topic=marriage"' in html


def test_the_windows_are_periods_and_carry_their_reason():
    """A window with no reason is an assertion; with one it is a reading somebody can check."""
    found = windows(chart_at(), today=TODAY)
    assert found, "this chart has supportive periods in the next three years"
    for w in found:
        assert w.start < w.end
        assert w.reasons, "a window with no reason is just an assertion"
        assert w.strength in ("strong", "supportive")
        assert (w.end - w.start).days >= 1


def test_no_window_runs_past_the_horizon_or_starts_in_the_past():
    for w in windows(chart_at(), years=3, today=TODAY):
        assert w.start >= TODAY
        assert w.end <= TODAY + dt.timedelta(days=int(365.25 * 3)) + dt.timedelta(days=1)


def test_strong_means_both_levels_agree():
    """"Strong" is not a feeling: it means the mahadasha AND the antardasha lord are both on the
    supportive list. Anything looser would be a number dressed as tradition."""
    for w in windows(chart_at(), today=TODAY):
        assert (w.strength == "strong") == (len(w.reasons) == 2), w


def test_the_supportive_lords_are_the_classical_ones():
    chart = chart_at()
    lords = supportive_lords(chart)
    facts = indications(chart)
    assert facts["lord"] in lords, "the seventh lord must be on the list"
    for karaka in TOPICS["marriage"].karakas:
        assert karaka in lords, f"{karaka} is a karaka for marriage"


def test_a_jupiter_transit_over_the_house_is_found_when_there_is_one():
    """The guard must be able to FIRE, or "no openings" would be the answer for every chart.

    A Simha lagna has Jupiter arriving on 31 October 2026 - the same ingress verified against the
    ephemeris for the Marathi examples - so this chart must produce an opening.
    """
    simha = chart_at(hour=13)
    assert simha["lagna"]["sign"]["name"] == "Simha"
    openings = transit_openings(simha, today=TODAY)
    assert openings, "Jupiter enters Simha on 31 Oct 2026; this chart must see it"
    assert any(o["sign"] == "Simha" for o in openings)


def test_a_chart_jupiter_does_not_reach_gets_an_empty_list_not_a_guess():
    mithuna = chart_at(hour=9)
    assert transit_openings(mithuna, today=TODAY) == []


def test_one_opening_per_sign_even_when_jupiter_retrogrades_back_into_it():
    """Jupiter can enter a sign, retrograde out and return, which produced three "openings" for one
    arrival and read as three separate chances."""
    rendered = view(chart_at(hour=13), "en", today=TODAY)
    signs = [o["text"] for o in rendered["openings"]]
    assert len(signs) == len(set(signs))
    assert len(rendered["openings"]) == 1, rendered["openings"]


def test_the_copy_is_complete_in_every_language():
    keys = {lang: set(words) for lang, words in COPY.items()}
    assert keys["en"] == keys["hi"] == keys["mr"]
    for lang, words in COPY.items():
        assert all(str(v).strip() for v in words.values()), lang


def test_the_engine_takes_the_question_as_data():
    """"naukri kab lagegi" must be a TOPICS entry and its copy, not a second engine - which is only true
    if nothing in the engine hardcodes the seventh house."""
    import inspect

    from app.engine import timing

    source = inspect.getsource(timing)
    body = "\n".join(line for line in source.splitlines() if not line.strip().startswith("#"))
    functions = body.split("TOPICS = {", 1)[1].split("}", 1)[1]
    assert "== 7" not in functions and "house = 7" not in functions, (
        "the seventh house is hardcoded in the engine rather than coming from the topic")


SUBMISSION = {"name": "Asha", "date": "1990-05-14", "time": "07:30", "city": "Pune"}


@pytest.mark.parametrize("lang, path", PAGES)
def test_the_result_comes_back_in_the_pages_own_language(lang, path):
    """The engine speaks in keys - "Mars", "mahadasha of Mars" - and a Hindi page must not. This caught
    a result that read "भावेश Mars — भाव में 10" and "क्योंकि mahadasha of Mars"."""
    html = client.post(path, data=SUBMISSION).text
    assert 'id="result"' in html, f"{path}: no result for a valid submission"
    result = re.sub(r"<[^>]+>", " ", html.split('id="result"', 1)[1])
    if lang in ("hi", "mr"):
        for english in ("mahadasha of", "antardasha of", "Mars", "Venus", "Jupiter"):
            assert english not in result, f"{path}: result still says {english!r}"
        assert "मंगल" in result or "शुक्र" in result or "गुरु" in result


@pytest.mark.parametrize("lang, path", PAGES)
def test_birth_details_are_posted_and_never_put_in_the_url(lang, path):
    """A birth date, a time and a city in a query string reach the server log, the browser history and
    the Referer header of the next link the reader clicks. The panchang picker is a GET form because a
    city and a date are not a person; together with a birth time they are."""
    html = client.get(path).text
    form = html.split('id="marriage-form"', 1)[1].split("</form>", 1)[0]
    opening = html.split('id="marriage-form"', 1)[0][-200:] + html.split('id="marriage-form"', 1)[1][:200]
    assert 'method="post"' in opening, f"{path}: the birth-details form is not a POST"
    assert "data-endpoint" not in form


@pytest.mark.parametrize("lang, path", PAGES)
def test_unusable_details_show_no_result_rather_than_an_error(lang, path):
    for bad in ({**SUBMISSION, "date": "not-a-date"}, {**SUBMISSION, "city": "Nowhere-at-all"}):
        response = client.post(path, data=bad)
        assert response.status_code == 200, (path, bad)
        assert 'id="result"' not in response.text


@pytest.mark.parametrize("lang, path", PAGES)
def test_a_missing_birth_time_still_answers(lang, path):
    """"समय नहीं पता" is the commonest case on this site, so the page must still answer - but NOT
    with the chart reading.

    THIS TEST USED TO ASSERT THE OPPOSITE, on the reasoning that "a dasha needs the Moon, which
    moves slowly enough that noon is a usable stand-in". That reasoning is wrong, and the engine can
    say so: for 14 July 1990 in Mumbai, a birth at 00:01 puts the first mahadasha's end in March
    2006, noon puts it in July 1996 - nearly ten years apart - and 23:59 makes it a different lord
    altogether. A dasha date from an assumed noon is not approximate, it is arbitrary.

    So a blank time now gets the weaker answer: the Moon sign, and Jupiter's transits read from it.
    No result block, because there is no chart."""
    from app.web.marriage_timing import COPY

    response = client.post(path, data={**SUBMISSION, "time": ""})
    assert response.status_code == 200
    assert 'id="result"' not in response.text
    assert COPY[lang]["wt_heading"] in response.text


# ---- what a chart can say without a birth time -------------------------------------------------------

def test_every_graha_is_checked_for_an_ingress_on_the_birth_day():
    """NOT JUST THE SUN AND MOON. A birth on any graha's ingress day has that graha in doubt too.

    Jupiter enters Simha on 31 October 2026 at 12:02 IST - the same ingress verified against the
    ephemeris for the Marathi style examples - so a birth on that date is Karka or Simha for Jupiter
    depending on the hour, and the honest answer names both.
    """
    from app.engine.without_time import _OTHERS, what_is_known

    assert set(_OTHERS) == {"Sun", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"}
    known = what_is_known(dt.date(2026, 10, 31))
    jupiter = [e for e in known["unsettled"] if e["graha"] == "Jupiter"]
    assert jupiter, "Jupiter changes sign on this date and must be reported as undecided"
    assert [s["name"] for s in jupiter[0]["signs"]] == ["Karka", "Simha"]
    assert jupiter[0]["depends_on_time"] is True


def test_a_sankranti_birth_has_even_the_sun_in_doubt():
    from app.engine.without_time import what_is_known

    known = what_is_known(dt.date(2026, 10, 17))
    sun = [e for e in known["unsettled"] if e["graha"] == "Sun"]
    assert sun and [s["name"] for s in sun[0]["signs"]] == ["Kanya", "Tula"]


def test_the_things_a_missing_time_destroys_are_named_not_approximated():
    """An hour's doubt moves every dasha date by months, and "probably about right" is exactly what
    somebody plans around."""
    from app.engine.without_time import what_is_known

    known = what_is_known(dt.date(1990, 5, 14))
    assert set(known["needs_birth_time"]) >= {"lagna", "houses", "dasha", "mangal_dosha"}
    for entry in known["settled"] + known["unsettled"]:
        assert entry["graha"] != "lagna"


def test_the_moon_is_undecided_often_enough_to_matter():
    """About two days in five. If this ever reports zero the check has stopped working."""
    from app.engine.without_time import moon_sign_is_safe

    days = [dt.date(2026, 10, 1) + dt.timedelta(days=n) for n in range(30)]
    ambiguous = sum(1 for day in days if not moon_sign_is_safe(day))
    assert 8 <= ambiguous <= 18, f"{ambiguous} of 30 - the Moon crosses a sign about every 2.3 days"


def test_the_meta_fits_a_search_result_and_is_not_the_intro():
    """The intro was doing both jobs: 206 characters, cut off in a result, and shortening it to fit
    would have thinned the first thing a reader sees. They are separate strings now."""
    from app.web.marriage_timing import COPY

    for lang, words in COPY.items():
        assert len(words["meta"]) <= 160, (lang, len(words["meta"]))
        assert words["meta"] != words["intro"], lang


def test_it_answers_between_eight_and_ten_questions_in_every_language():
    """Eight to ten is what the proprietor asked for once the page was being grown for depth. The
    two added last were the two he named as missing: whether the chart decides between a love
    marriage and an arranged one, and whether the remedies work."""
    from app.web.marriage_timing import COPY

    for lang, words in COPY.items():
        assert 8 <= len(words["faqs"]) <= 10, (lang, len(words["faqs"]))
        for question, answer in words["faqs"]:
            assert question.strip() and answer.strip(), lang


def test_the_page_sends_people_to_the_two_tools_the_answers_name():
    """The last two answers talk about mangal dosha and about comparing two charts. Naming a tool
    in prose and not linking it is the gap the year hub had."""
    from app.web import i18n

    for lang in i18n.LANGS:
        html = client.get(i18n.url_for("marriage-timing", lang)).text
        assert i18n.url_for("mangal-dosha", lang) in html, lang
        assert i18n.url_for("matching", lang) in html, lang


def test_the_full_reading_is_offered_only_at_a_result_and_only_behind_the_flag(monkeypatch):
    """Three states, because the one that matters is the middle one: a reader who has not filled the
    form in is being sold to before being helped."""
    from app.web import i18n, site

    url = i18n.url_for("marriage-timing", "en")
    form = {"date": "1990-07-14", "time": "10:30", "city": "Mumbai"}

    monkeypatch.setattr(site, "RESULT_UPSELL", False)
    assert "offer-heading" not in client.post(url, data=form).text

    monkeypatch.setattr(site, "RESULT_UPSELL", True)
    assert "offer-heading" not in client.get(url).text          # the empty page
    answered = client.post(url, data=form).text
    assert "offer-heading" in answered                          # the result

    # The price is the catalogue's, and the destination is the page whose purchase path is tested -
    # this page posts its details to the server, so a buy button here would open a checkout with
    # nothing to build a report from.
    from app.payments import catalogue

    assert str(catalogue.prices_inr()["kundali-report"]) in answered
    assert i18n.url_for("kundali", "en") in answered


# ---------------------------------------------------------------------------
# NO BIRTH TIME. A blank time used to become noon, so the page served a full seventh-house reading -
# house, lord, dasha windows - from a lagna nobody had computed. These hold the replacement.
# ---------------------------------------------------------------------------

NO_TIME = {"date": "1990-07-14", "city": "Mumbai"}


def test_a_blank_birth_time_never_produces_a_seventh_house_reading():
    """The bug this replaced, stated as a rule. The seventh house needs a lagna and the lagna needs
    the hour; a noon assumption is a confident answer about a house nobody computed."""
    from app.web import i18n

    for lang in i18n.LANGS:
        words = __import__("app.web.marriage_timing", fromlist=["COPY"]).COPY[lang]
        html = client.post(i18n.url_for("marriage-timing", lang), data=NO_TIME).text
        assert words["wt_heading"] in html, (lang, "the weaker answer is not shown")
        # THE ABSENCE OF THE CHART READING, not the absence of words. The first version of this
        # searched for the page's own word for "seventh house" and failed on the sentence that says
        # there ISN'T one - the same keyword-inside-a-denial mistake that once had me call 18 sade
        # sati pages wrong. The result block is the thing that must not be there.
        assert 'id="result"' not in html, (lang, "a chart reading without a birth time")


def test_without_a_time_it_reads_jupiter_from_the_moon_sign():
    from app.engine.timing import openings_from_moon
    from app.engine.without_time import moon_sign_is_safe, what_is_known
    from app.web import i18n

    assert moon_sign_is_safe(dt.date(1990, 7, 14))
    moon = next(e for e in what_is_known(dt.date(1990, 7, 14))["settled"] if e["graha"] == "Moon")
    expected = openings_from_moon(moon["sign"]["index"])
    assert expected, "the fixture date should have at least one opening"

    html = client.post(i18n.url_for("marriage-timing", "en"), data=NO_TIME).text
    # The Moon sign is named, and the opening is described as being from the Moon rather than from
    # a house - "the seventh from your Moon sign", never "the seventh house".
    assert moon["sign"]["name"] in html
    assert "the seventh from your Moon sign" in html or "your Moon sign" in html

    # ONE PER SIGN. Jupiter enters, retrogrades out and comes back; three lines for one arrival
    # reads as three separate chances.
    assert html.count("Jupiter enters") == len({o["sign"] for o in expected})


def test_when_the_moon_changed_sign_that_day_it_refuses_to_pick_one():
    """A date where even the Moon sign depends on the hour. Two readings are possible and choosing
    one would be a coin toss, so the page asks for a time instead of guessing."""
    from app.engine.without_time import moon_sign_is_safe
    from app.web import i18n
    from app.web.marriage_timing import COPY

    unsafe = next(day for day in (dt.date(1990, 1, 1) + dt.timedelta(days=n) for n in range(60))
                  if not moon_sign_is_safe(day))
    html = client.post(i18n.url_for("marriage-timing", "en"),
                       data={"date": str(unsafe), "city": "Mumbai"}).text
    assert COPY["en"]["wt_unsafe"][:40] in html
    assert COPY["en"]["wt_moon"].split("{")[0][:30] not in html      # no Moon sign is named


def test_the_transit_line_is_in_the_page_s_own_language():
    """It read "गुरु 26 Jun 2027 को Simha में आते हैं, your lagna पर से होकर" on the live Hindi page:
    an English date, a Latin sign name and a raw English phrase from the engine, in one sentence."""
    import re

    from app.web import i18n

    for lang in ("hi", "mr"):
        html = client.post(i18n.url_for("marriage-timing", lang),
                           data={"date": "1990-07-14", "time": "10:30", "city": "Mumbai"}).text
        lines = [line for line in re.findall(r"<li>([^<]{20,300})</li>", html)
                 if "गुरु" in line or "गुरू" in line]
        assert lines, (lang, "no transit line found")
        for line in lines:
            assert not re.search(r"\b(Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\b", line), (lang, line)
            assert "lagna" not in line and "the house itself" not in line, (lang, line)
            # And no doubled postposition, which is what putting one in both the phrase and the
            # sentence produced: "आपके लग्न से पर से होकर".
            assert "से पर से" not in line and "वरून वरून" not in line, (lang, line)


def test_the_page_is_deep_enough_to_compete():
    """1,500 words per language, which is the floor the proprietor set for this query. It was at
    713, 758 and 643 before the FAQ was written."""
    import re

    from app.web import i18n

    for lang in i18n.LANGS:
        html = client.get(i18n.url_for("marriage-timing", lang)).text
        words = len(re.sub(r"<[^>]+>", " ", html).split())
        assert words >= 1500, (lang, words)


def test_the_keyword_people_type_is_in_the_title_the_h1_and_a_question():
    """"Marriage prediction by date of birth" is how it is typed when it is not phrased as a
    question. One URL carries both, rather than a second page competing with this one for one
    intent - which is the decision the proprietor took."""
    from app.web import i18n
    from app.web.marriage_timing import COPY

    PHRASES = {"en": ("marriage prediction", "date of birth"),
               "hi": ("जन्म तिथि", "विवाह"),
               "mr": ("जन्मतारखेवरून", "विवाह")}
    for lang, phrases in PHRASES.items():
        words = COPY[lang]
        haystack = " ".join([words["title"], words["h1"], words["meta"],
                             *[q for q, _a in words["faqs"]]]).lower()
        for phrase in phrases:
            assert phrase.lower() in haystack, (lang, phrase)
        assert len(words["title"]) <= 60, (lang, len(words["title"]))
    # And there is no second URL for it.
    assert "marriage-prediction" not in i18n.PAGES


def test_the_form_actually_allows_a_blank_time():
    """THE MODE HAS TO BE REACHABLE. The without-time reading was built, tested through a direct
    POST, and unreachable from a browser: the time input carried `required`, so no visitor could
    ever submit without one. A feature only a hand-written request can reach is not shipped.

    It took three edits to land because the input is not in person_fields() at all - it is in a
    _time_field() macro that person_fields calls, so the new parameter had to be threaded through
    two call sites. The first two attempts left the file looking correct and the page unchanged,
    which is why this asserts the rendered attribute and not the template source.
    """
    import re

    from app.web import i18n

    for lang in i18n.LANGS:
        html = client.get(i18n.url_for("marriage-timing", lang)).text
        field = re.search(r'<input type="time"[^>]*name="time"[^>]*>', html)
        assert field, (lang, "no time field on the page")
        assert "required" not in field.group(0), (lang, "a blank time cannot be submitted")
        # And the reader is told what leaving it blank does, rather than guessing.
        from app.web.marriage_timing import COPY

        assert COPY[lang]["time_optional_hint"][:30] in html, lang


def test_every_other_page_still_demands_a_birth_time():
    """The mirror. Every other calculator needs the hour, because the lagna is what it decides, and
    the macro is shared - so making it optional in one place must not make it optional everywhere."""
    import re

    from app.web import i18n

    checked = 0
    for key in ("kundali", "matching", "mangal-dosha", "sade-sati"):
        for lang in i18n.page_langs(key):
            html = client.get(i18n.url_for(key, lang)).text
            for field in re.findall(r'<input type="time"[^>]*name="time"[^>]*>', html):
                assert "required" in field, (key, lang, "lost its required birth time")
                checked += 1
    assert checked >= 12, checked
