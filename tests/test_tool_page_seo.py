"""The four tool pages the growth plan is built on: sade sati, matching, mangal dosha, birth chart.

WHY THESE FOUR AND NOT EVERY PAGE. They are the pages with buying intent - somebody who has just
been told they have sade sati until 2029 is the most willing reader the site gets - so they are the
ones whose search appearance has to be right. The rest of the site has no length rule at all: when
this was written, 35 of 47 page-and-language metas were over 160 characters and the home page was at
222. That is a decision for the proprietor, not something to fix quietly inside a test about four
pages; the count is recorded here so the question is not lost.
"""

from __future__ import annotations

from app.web import i18n, pages

# Google truncates a title at roughly 60 characters and a description at roughly 155-160. Past that
# the text is written for nobody - it is not penalised, it is simply not shown.
TITLE_LIMIT = 60
META_LIMIT = 160

TOOLS = ("sade-sati", "matching", "mangal-dosha", "kundali")


def test_every_tool_page_title_and_meta_fit_what_a_search_result_shows():
    checked = 0
    for key in TOOLS:
        for lang in i18n.LANGS:
            if lang not in i18n.page_langs(key):
                continue
            copy = pages.get(key, lang)
            assert len(copy.title) <= TITLE_LIMIT, (key, lang, len(copy.title), copy.title)
            assert len(copy.meta_description) <= META_LIMIT, (key, lang,
                                                              len(copy.meta_description))
            checked += 1
    assert checked == 12, checked


def test_every_tool_page_answers_between_six_and_ten_questions():
    """Six is the floor the proprietor set. Mangal dosha had five, and the two it was missing were
    the two most asked: whether the dosha cancels when both partners are manglik, and what the
    remedies are."""
    for key in TOOLS:
        for lang in i18n.LANGS:
            if lang not in i18n.page_langs(key):
                continue
            count = len(pages.get(key, lang).faqs)
            assert 6 <= count <= 10, (key, lang, count)


def test_a_tool_page_title_leads_with_the_thing_it_is_for():
    """A title that opens with the brand spends its first and most valuable characters on a word
    nobody searched for. Each of these has to name its own subject in the first half."""
    SUBJECT = {
        "sade-sati": ("sade sati", "साढ़ेसाती", "साडेसाती"),
        "matching": ("matching", "मिलान", "मेलापक", "patrika", "kundli", "कुंडली", "पत्रिका"),
        "mangal-dosha": ("mangal", "manglik", "मंगल", "मांगलिक", "मंगळ"),
        "kundali": ("kundali", "kundli", "birth chart", "कुंडली", "जन्मकुंडली", "जन्म कुंडली"),
    }
    for key in TOOLS:
        for lang in i18n.LANGS:
            if lang not in i18n.page_langs(key):
                continue
            title = pages.get(key, lang).title
            head = title[: max(len(title) // 2, 20)].lower()
            assert any(word.lower() in head for word in SUBJECT[key]), (key, lang, title)
