"""/ai-astrologer: what it is, questions to copy, what the two tiers cost, and what it will not do.

WHAT WAS ALREADY THERE: four sections and eight FAQs, 751 words, with the prices as placeholders filled
from the catalogue rather than typed in - so the page could not drift from what is charged.

WHAT WAS MISSING. The page listed TOPICS - "career and work", "timing" - and a first-time visitor still
had to invent a sentence; "what should I ask an astrologer" is itself a query. And the two tiers were two
sentences that each restated what they share, where what a reader wants is the one row that differs. The
title was 73 characters and the meta 187, so both were cut off in the result for the page's own query.
"""
from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.payments import catalogue
from app.web import i18n, pages

client = TestClient(app)
PATH = i18n.url_for("consultation", "en")


def test_the_title_and_meta_fit_in_a_search_result():
    copy = pages.get("consultation", "en")
    assert len(copy.title) <= 60, f"{len(copy.title)}: {copy.title}"
    assert len(copy.meta_description) <= 160, len(copy.meta_description)


def test_the_title_still_carries_the_phrase_the_page_exists_to_win():
    """Shortening a title is only a gain if the query survives it. The 10E matching title lost
    "horoscope matching" the first time it was cut, which is the mistake this guards against here."""
    assert re.search(r"ai astrolog", pages.get("consultation", "en").title, re.I)


def test_there_are_questions_a_visitor_can_copy():
    """Not topics. A visitor who does not know what to ask gets sentences, and a sentence naming a part of
    life and a stretch of time gets a far better answer than "what does my future hold"."""
    html = client.get(PATH).text
    questions = [q for q in re.findall(r"<li>([^<]*)</li>", html) if q.strip().endswith("?")]
    assert len(questions) >= 8, f"only {len(questions)} example questions: {questions}"
    assert any("career" in q.lower() for q in questions)
    assert any("marriage" in q.lower() or "partner" in q.lower() for q in questions)
    assert any("dasha" in q.lower() for q in questions)


def test_the_example_questions_are_about_a_chart_and_not_about_fortune_telling():
    """The page's own section says what it will not do. The examples must not invite the thing it
    refuses, or the two halves of the page contradict each other."""
    html = client.get(PATH).text
    questions = [q.lower() for q in re.findall(r"<li>([^<]*\?)</li>", html)]
    # `not any(... for ... in [])` is True, so without this line the safety check went green the moment
    # the questions stopped rendering - which is exactly when it would matter.
    assert len(questions) >= 8, f"nothing to check: {len(questions)} questions found"
    for banned in ("when will i die", "will i die", "cancer", "accident", "lottery"):
        assert not any(banned in q for q in questions), banned


def test_the_pricing_section_sells_single_questions_and_points_at_the_reports():
    """REPLACES a test that required a two-column table comparing the two packs. The packs are
    withdrawn - the consultation is questions only, paid from the wallet - so the table it insisted on
    was a comparison of two things nobody can buy, and the test would have held it in place."""
    from app.ai.chat_store import question_price_paise

    rupees = question_price_paise() // 100
    section = next(s for s in pages.get("consultation", "en").sections
                   if "Pricing" in (s.heading or ""))
    words = " ".join(b if isinstance(b, str) else " ".join(b) for b in section.blocks)
    assert f"\u20b9{rupees}" in section.heading + words, section.heading
    # the two-column comparison is gone: every block is prose now
    assert all(isinstance(block, str) for block in section.blocks), section.blocks
    # and a reader learns the reports are separate, with both prices
    assert "separately" in words
    for product in ("kundali-report-simple", "kundali-report"):
        assert f"\u20b9{catalogue.item(product).price_inr}" in words, product


def test_every_price_on_the_page_is_one_the_checkout_will_charge():
    """The one thing on this page that must never be typed in. A page that advertises a price the
    checkout does not charge is the worst defect available to it - and it happened: the two withdrawn
    tiers went on being advertised at \u20b9119 and \u20b9349 after the sale stopped.

    ASSERTED AS A SUBSET, not an equality, and against what the till CHARGES rather than against a
    list of numbers. Equality would fail every time the page legitimately stops mentioning a product,
    and a hard-coded list would have to be edited by whoever changes a price - which is the very habit
    this test exists to prevent. \u20b9119 is still a real price here, for a numerology tier, so a test
    that simply banned the old numbers would be wrong about this page while right in spirit."""
    from app.ai.chat_store import question_price_paise

    html = client.get(PATH).text
    shown = {int(n) for n in re.findall(r"\u20b9\s?(\d+)", html)}
    allowed = set(catalogue.prices_inr().values()) | {question_price_paise() // 100}
    assert shown <= allowed, f"prices advertised that nothing charges: {sorted(shown - allowed)}"
    assert shown, "the page quotes no price at all, which cannot be right either"


def test_no_price_is_hard_coded_in_the_copy_source():
    """The placeholders are what keep the page honest when a price moves."""
    raw = pages.raw("consultation", "en")
    source = " ".join(text for section in raw.sections for block in section.blocks
                      for text in pages.block_strings(block))
    for price in ("119", "349", "49"):
        assert f"₹{price}" not in source, f"₹{price} typed into the copy"


def test_what_it_will_not_do_is_still_on_the_page():
    """Added sections must not push the refusal off the page: it is the reason the rest can be trusted."""
    html = client.get(PATH).text
    assert "never predicts death" in html
    assert "qualified professional" in html


@pytest.mark.parametrize("phrase", ["Swiss Ephemeris", "Lahiri"])
def test_it_says_what_computes_the_chart(phrase):
    assert phrase in client.get(PATH).text, phrase


def test_the_body_is_deep_enough_to_rank_for_its_own_query():
    """751 words before, against competitors with pages of it. The count is the floor, not the goal."""
    copy = pages.get("consultation", "en")
    words = sum(len(text.split()) for section in copy.sections for block in section.blocks
                for text in pages.block_strings(block))
    words += sum(len((q + " " + a).split()) for q, a in copy.faqs)
    assert words >= 900, words


@pytest.mark.parametrize("lang", ["en", "hi", "mr"])
def test_no_language_still_sells_the_withdrawn_packs(lang):
    """THE POPULATION, not the English page. The pricing section and two FAQs were rewritten in three
    languages when the packs were withdrawn, and the failure mode of that job is finishing two of
    them: a Marathi reader would have gone on being offered a tier the checkout refuses, and nothing
    in English would have looked wrong.

    Checked against the catalogue's own withdrawn ids rather than against 119 and 349, because those
    numbers move and because 119 is still a real price here for a numerology tier."""
    from app.ai.chat_store import question_price_paise

    config = pages.get("consultation", lang)
    # `extra` IS DELIBERATELY NOT IN THIS POPULATION, and I had it in at first. Its `buy_basic` and
    # `buy_premium` labels do quote the withdrawn prices - but pages.py:342 looks them up as
    # `buy_{key}` ONLY for a product that is on sale, so they are never rendered while the packs are
    # withdrawn, and deleting them would be a KeyError the day a pack comes back. A label that is
    # correct whenever it is used is not a false advertisement; the page's rendered HTML is the real
    # claim, and test_every_price_on_the_page_is_one_the_checkout_will_charge is what checks it.
    words = " ".join(
        [config.h1 or "", config.intro or "", config.meta_description or ""]
        + [b if isinstance(b, str) else " ".join(b) for s in config.sections for b in s.blocks]
        + [s.heading or "" for s in config.sections]
        + [q + " " + a for q, a in config.faqs])

    for product in ("consultation-basic", "consultation-premium"):
        if catalogue.sellable(product) is None:          # withdrawn: its price may not be advertised
            price = catalogue.item(product).price_inr
            assert f"₹{price}" not in words, f"{lang} still advertises the withdrawn {product}"
    paise = question_price_paise()
    if paise:
        assert f"₹{paise // 100}" in words, f"{lang} never says what a question costs"
    # and no copy string arrives with an unfilled placeholder in it
    assert "{" not in words, f"{lang} has an unfilled placeholder: {words[words.find('{'):][:60]}"
