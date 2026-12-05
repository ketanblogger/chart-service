"""The guide below the rashifal hub: that it is there, in the right language, on the right URL.

The decision of 5 December asks for it BELOW the hub on the hub's own URL. These tests are about
the things that would quietly not happen: a partial added to the rollback template instead of the
live one, a language left in English, a link with no text, and a second copy of 1,600 words on the
weekly hub competing with the daily one.
"""

import html
import re

from fastapi.testclient import TestClient

from app.main import app
from app.web import horoscope_guide_copy as guide

CLIENT = TestClient(app)
PATHS = {"en": "/horoscope", "hi": "/hi/rashifal", "mr": "/mr/rashi-bhavishya"}


def _page(path: str) -> str:
    response = CLIENT.get(path)
    assert response.status_code == 200, f"{path} -> {response.status_code}"
    return response.text


def _visible(markup: str) -> str:
    stripped = re.sub(r"<script.*?</script>|<style.*?</style>", " ", markup, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", stripped))


def test_the_guide_is_on_the_hub_itself_in_every_language():
    """ON THE HUB'S OWN URL, which is the question the proprietor asked. Two pages chasing
    "horoscope" would compete with each other; one URL accumulates the authority."""
    for lang, path in PATHS.items():
        markup = _page(path)
        assert 'id="guide-heading"' in markup, f"{path} has no guide"
        for anchor, heading, _ in guide.GUIDES[lang]["sections"]:
            assert f'id="guide-{anchor}"' in markup, f"{path}: section {anchor} missing"
            assert heading in markup, f"{path}: heading for {anchor} missing"


def test_the_guide_appears_on_the_design_the_site_actually_serves():
    """THE OFFERS BAND TAUGHT THIS. It went into home.html - the ?design=v1 rollback - so it was
    invisible on the live site while every test passed. The guide is one partial included by both
    templates, and this asserts it in both."""
    for query in ("", "?design=v1", "?design=v2"):
        markup = CLIENT.get("/horoscope" + query).text
        assert 'id="guide-heading"' in markup, f"/horoscope{query} has no guide"


def test_no_link_on_the_hub_has_empty_text():
    """The bug this caught in the writing: the cross-link read its label from a table that does not
    have it, and Jinja renders an undefined as empty - so the page carried an anchor with no text,
    which is worse than no link for a screen reader and worth nothing to a crawler."""
    for path in PATHS.values():
        markup = _page(path)
        empty = re.findall(r"<a [^>]*>\s*</a>", markup)
        assert not empty, f"{path}: {len(empty)} link(s) with no text"


def test_the_guide_cross_links_to_the_astrology_pillar_in_its_own_language():
    expected = {"en": "/astrology", "hi": "/hi/jyotish", "mr": "/mr/jyotish"}
    for lang, path in PATHS.items():
        markup = _page(path)
        link = re.search(r'<p class="guide-below__more"><a href="([^"]+)">(.*?)</a>', markup, re.S)
        assert link, f"{path} has no cross-link"
        assert link.group(1) == expected[lang], f"{path} links to {link.group(1)}"
        assert link.group(2).strip() == guide.GUIDES[lang]["more_link"]


def test_every_language_gets_its_own_words():
    for lang, path in PATHS.items():
        text = _visible(_page(path))
        for _, heading, paragraphs in guide.GUIDES[lang]["sections"]:
            assert paragraphs[0][:40] in text, f"{path}: {heading} did not reach the page"
        if lang != "en":
            assert "Understanding the rashifal" not in text, f"{path} carries English copy"


def test_the_faq_on_the_page_is_the_faq_in_the_schema():
    """One list for both, so a crawler is never told something the reader is not."""
    for path in PATHS.values():
        markup = _page(path)
        in_schema = markup.count('"@type": "Question"')
        shown = len(re.findall(r"<summary>|<dt>|v2-faq__q", markup))
        assert in_schema >= len(guide.EN["faqs"]), f"{path}: only {in_schema} questions in schema"
        assert shown >= in_schema - 1, f"{path}: {in_schema} in schema but {shown} shown"
        for question, _ in guide.GUIDES["en" if path == "/horoscope" else
                                        ("hi" if path.startswith("/hi") else "mr")]["faqs"]:
            assert html.escape(question, quote=False) in markup or question in markup, question


def test_the_weekly_hub_does_not_repeat_the_guide():
    """1,600 words on two URLs about the same subject is us competing with ourselves. The weekly
    hub keeps its own questions and nothing else."""
    markup = CLIENT.get("/horoscope/weekly").text
    assert 'id="guide-heading"' not in markup, "the weekly hub repeats the guide"


def test_the_moon_sign_answer_is_on_the_page_because_it_is_the_most_useful_thing_on_it():
    """An Indian reader whose app shows a different sign assumes somebody made a mistake. Every
    language has to say plainly that rashi means the MOON's sign here."""
    for lang, path in PATHS.items():
        text = _visible(_page(path))
        words = {"en": ("Moon sign", "Sun sign"), "hi": ("चंद्र राशि", "सूर्य राशि"),
                 "mr": ("चंद्ररास", "सूर्यरास")}[lang]
        for word in words:
            assert word in text, f"{path} never mentions {word}"


def test_the_guide_never_promises_a_prediction_of_harm():
    """The wording rule, applied here too: illness, accident, death and loss appear only in the
    sentence that says we do not predict them."""
    for lang, path in PATHS.items():
        body = " ".join(" ".join(ps) for _, _, ps in guide.GUIDES[lang]["sections"])
        body += " ".join(a for _, a in guide.GUIDES[lang]["faqs"])
        for word in {"en": ("illness", "accident", "death"),
                     "hi": ("बीमारी", "दुर्घटना", "मृत्यु"),
                     "mr": ("आजार", "अपघात", "मृत्यू")}[lang]:
            for sentence in re.split(r"(?<=[.!?।]) ", body):
                if word not in sentence:
                    continue
                # CASE-FOLDED, and "nothing" is on the list. The first version of this check missed
                # "Nothing in any rashifal here predicts illness, accident, death or loss" - the
                # sentence that IS the denial - because it looked for a lowercase "no ".
                lowered = sentence.lower()
                negated = any(n in lowered for n in
                              ("not ", "no ", "nothing", "never", "cannot",
                               "नहीं", "नव्हे", "नाही", "कोई", "कोणत", "काहीही"))
                assert negated, f"{lang}: {sentence[:140]}"
