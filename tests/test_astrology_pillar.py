"""The pillar page's claims about itself: the word floor, the figures, and the three honest answers.

A 5,000-word page is not something to count by hand once and trust afterwards, and the parts of it
that matter most are the parts that would be easiest to soften later without noticing - so the
honesty rules are asserted here as text, not left to a reviewer's memory.
"""

import html
import re

from fastapi.testclient import TestClient

from app.main import app
from app.web import astrology_pillar_copy as copy
from app.web import pillar_diagrams as figures

#: Read from the module, not typed here: a language is published when its copy is complete, and
#: this test file must cover whatever that set currently is rather than a set I remembered.
LANGS = copy.languages()
PATHS = {"en": "/astrology", "hi": "/hi/jyotish", "mr": "/mr/jyotish"}


#: The page itself, rendered once. THE POPULATION THIS TEST IS ABOUT IS THE PAGE, not this module:
#: /astrology already existed with nineteen sections when the 5 December decision asked for 5,000
#: words, and counting only the words I added would answer a question nobody asked. My first version
#: did exactly that, and it would have passed at 3,900 words while the decision was about the page.
_CLIENT = TestClient(app)


def _page(path: str = "/astrology") -> str:
    response = _CLIENT.get(path)
    assert response.status_code == 200, f"{path} -> {response.status_code}"
    return response.text


def _visible_words(markup: str) -> int:
    """Words a reader actually sees: scripts, styles and SVG innards removed, entities unescaped."""
    stripped = re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>", " ", markup, flags=re.S)
    return len(html.unescape(re.sub(r"<[^>]+>", " ", stripped)).split())


def test_the_page_is_at_least_the_five_thousand_words_the_decision_asks_for():
    """A FLOOR, not a target, and measured on the rendered page in the reader's own view - counting
    the copy modules would miss both the guide's own nineteen sections and any padding a template
    repeats."""
    words = _visible_words(_page())
    assert words >= 5000, f"/astrology renders only {words} words"


def test_the_figures_reach_the_page_and_each_one_is_captioned_there():
    """Thirteen declared figures, thirteen on the page. A figure that renders in a unit test and
    never reaches the template is the shape of this week's book-cover failure."""
    markup = _page()
    for image in copy.IMAGES_EN:
        assert f'id="fig-{image["id"]}"' in markup, f"{image['id']} is not on the page"
        assert html.escape(image["caption"], quote=False) in markup or image["caption"] in markup, (
            f"{image['id']} has no caption on the page")


def test_the_faq_schema_says_exactly_what_the_body_says():
    """Fourteen questions, one list. A page whose schema is softer than its visible text is lying to
    one of its two audiences, and search engines quote the schema."""
    markup = _page()
    in_schema = markup.count('"@type": "Question"')
    # COUNTED INSIDE THE FAQ LIST ONLY. A bare count of <dt> gave 62: every system's four-field
    # fact list is a <dl> too, so the first version of this test was measuring the wrong thing
    # rather than finding a wrong page.
    faq_list = re.search(r'<dl class="faq">(.*?)</dl>', markup, re.S)
    assert faq_list, "the FAQ list is not on the page at all"
    shown = faq_list.group(1).count("<dt>")
    assert in_schema == shown == 14, f"{in_schema} in schema, {shown} shown"
    for question, _ in copy.FAQ_EN:
        assert html.escape(question, quote=False) in markup or question in markup, question


def test_the_comparison_table_has_a_row_for_every_system_and_short_cells():
    """Built from the same fields the sections print. Short cells because eleven rows of full
    sentences is a table nobody reads on a phone - the row links to the section for the rest."""
    markup = _page()
    assert markup.count('<th scope="row"><a href="#system-') == len(copy.SYSTEMS_EN)
    for key, system in copy.SYSTEMS_EN.items():
        assert f'id="system-{key}"' in markup, key
        for field in ("zodiac_short", "used_short"):
            assert system.get(field), f"{key} has no {field}"
            assert len(system[field].split()) <= 6, f"{key}'s {field} is a sentence, not a cell"


def test_the_number_the_page_states_is_the_number_of_systems_on_it():
    """A hand-typed count is a well-formed wrong answer waiting to happen: my draft said eleven and
    there are ten. The prose fills its count from the same list the sections are built from."""
    intro = copy.extra_parts("en")["systems"]["paragraphs"][0]
    assert "{systems}" not in intro and "{related}" not in intro, "placeholder reached the page"
    expected = len(copy.SYSTEMS_EN) - len(copy.RELATED_PRACTICES)
    assert copy._NUMBER_WORDS[expected] in intro, f"the prose does not say {expected}"
    assert _visible_words(_page()) > 0


def test_a_devanagari_page_is_not_given_english_sections():
    """UNTIL THE TRANSLATION LANDS, the Hindi and Marathi pages get the guide exactly as it is. A
    page that switches language halfway tells its reader what we think they are worth."""
    # ALL THREE ARE PUBLISHED NOW, so the question is no longer "does the unwritten language get
    # English" but "does each language get only its own". An unpublished language would still be
    # covered: it would have none of the extra sections at all, which the section test asserts.
    for lang in LANGS:
        if lang == "en":
            continue
        markup = _page(PATHS[lang])
        for english_only in ("Krishnamurti Paddhati", "Is astrology scientific?",
                             "Sidereal - tied to the fixed stars"):
            assert english_only not in markup, f"{lang} carries English copy: {english_only!r}"
    # And each Devanagari page carries its OWN names, not the other language's.
    hindi, marathi = _page(PATHS["hi"]), _page(PATHS["mr"])
    assert copy.SYSTEMS_HI["vedic"]["name"] in hindi
    assert copy.SYSTEMS_MR["kp"]["name"] in marathi


def test_every_system_says_its_zodiac_its_tools_and_what_it_is_used_for():
    """The four things the decision asks of every system. They are fields, so this test is the
    guarantee that no system was described in prose and left missing one."""
    for key, system in copy.SYSTEMS_EN.items():
        assert system.get("name"), f"{key} has no name"
        for field in ("zodiac", "reads", "tools", "used_for"):
            assert system.get(field), f"{key} has no {field}"
            # A FLOOR ON THE FOUR DESCRIPTIVE FIELDS ONLY. The name is a name - "Chinese astrology"
            # is two words and correct, and my first version of this failed on it.
            assert len(system[field].split()) >= 4, f"{key}'s {field} is a stub"
        assert system["body"], f"{key} has no body text"


def test_there_are_between_ten_and_twenty_figures_and_each_has_a_caption_and_alt_text():
    assert 10 <= len(copy.IMAGES_EN) <= 20
    for image in copy.IMAGES_EN:
        assert image["caption"] and image["alt"], image["id"]
        assert image["alt"] != image["caption"], (
            f"{image['id']}: alt text that repeats the caption tells a screen-reader user nothing")


def test_every_figure_on_the_page_can_actually_be_drawn():
    """A declared image with no renderer is a broken image on a live page - and the covers taught
    this the hard way, by reporting success while rendering empty boxes."""
    for image in copy.IMAGES_EN:
        assert image["id"] in figures.DIAGRAMS, f"{image['id']} has no renderer"
    for figure_id in figures.DIAGRAMS:
        assert figure_id in {i["id"] for i in copy.IMAGES_EN}, f"{figure_id} is drawn by nothing"


def test_every_label_a_figure_needs_exists_in_every_language_we_publish():
    """The i18n hole this closes: a diagram whose labels are missing draws an empty space silently.
    The renderer declares the keys it needs, so the copy is checked against the code."""
    for lang in LANGS:
        labels = {"en": copy.FIG_LABELS_EN, "hi": copy.FIG_LABELS_HI,
                  "mr": copy.FIG_LABELS_MR}[lang]
        for figure_id, (_, needed) in figures.DIAGRAMS.items():
            if not needed:
                continue
            have = labels.get(figure_id, {})
            for key in needed:
                assert have.get(key), f"{lang}: {figure_id} has no label for {key!r}"


def test_the_figures_render_and_are_well_formed_svg():
    from xml.etree import ElementTree

    for figure_id, (_, needed) in figures.DIAGRAMS.items():
        labels = copy.FIG_LABELS_EN.get(figure_id, {})
        svg = figures.render(figure_id, "en", "A figure", "What it shows", labels)
        root = ElementTree.fromstring(svg)
        assert root.tag.endswith("svg"), figure_id
        assert root.get("role") == "img", f"{figure_id} is not announced as an image"
        text = ElementTree.tostring(root, encoding="unicode")
        assert "<title" in text.replace("ns0:", "") and "desc" in text, (
            f"{figure_id} has no accessible name - an unlabelled inline SVG is worse than an <img>")


def test_the_dasha_bar_uses_the_engines_own_period_lengths():
    """The figure draws nine bars in proportion, and the proportions are a fact about Vimshottari,
    not a drawing decision. If the engine's table and this one ever disagree, the page is teaching
    something the site's own charts contradict."""
    from app.engine.constants import DASHA_SEQUENCE

    # NAMED DIRECTLY, with no getattr fallback. My first version of this looked for two attribute
    # names that do not exist and fell through to asserting only that the figure's own numbers add
    # to 120 - a test that passes whatever the engine says, which is the kind of green that means
    # nothing. DASHA_SEQUENCE is the engine's table; if it is ever renamed this test fails loudly,
    # which is correct.
    assert list(figures._VIMSHOTTARI) == list(DASHA_SEQUENCE), (
        "the figure's periods are not the engine's")
    assert sum(years for _, years in figures._VIMSHOTTARI) == 120


def test_the_page_says_the_calculations_are_astronomy_and_the_predictions_are_not_established():
    """THE ANSWER THE WHOLE PAGE IS JUDGED BY. It has to be in the body, in plain words, and it has
    to stay there - softening it later would be a one-word edit nobody would catch."""
    answers = " ".join(a for q, a in copy.FAQ_EN if "scientific" in q.lower() or "real" in q.lower())
    assert "Swiss Ephemeris" in answers
    assert re.search(r"not (been )?(scientifically )?(established|demonstrated)", answers), answers
    assert "not astrology" not in answers.lower()


def test_no_system_is_called_the_most_accurate_anywhere_on_the_page():
    """Not even ours, and this is the claim every competing page makes. There is no measurement
    that would support it, so the page refuses the question instead of answering it in our favour."""
    everything = " ".join([
        " ".join(" ".join(v) for v in copy.COPY_EN.values() if isinstance(v, list)),
        " ".join(" ".join(s["body"]) + s["used_for"] for s in copy.SYSTEMS_EN.values()),
        " ".join(q + " " + a for q, a in copy.FAQ_EN),
    ]).lower()
    for claim in ("most accurate system", "the most accurate", "best astrology",
                  "more accurate than", "proven science", "scientifically proven astrology"):
        if claim == "the most accurate":
            # Allowed ONLY in the refusal: "we will not name one" sits beside the question itself.
            assert "we will not name one" in everything, "the phrase appears without the refusal"
            continue
        assert claim not in everything, f"the page claims: {claim!r}"


def test_the_page_answers_the_twins_objection_rather_than_ducking_it():
    """The strongest argument against the predictive claims. A page that omits it is not honest
    merely because every sentence in it is true."""
    questions = " ".join(q.lower() for q, _ in copy.FAQ_EN)
    assert "twins" in questions
    answer = next(a for q, a in copy.FAQ_EN if "twins" in q.lower())
    assert "dishonest" in answer or "strongest argument" in answer


def test_the_page_never_promises_a_prediction_of_harm():
    """The wording rule from the 5 December decision, applied to the pillar page too: illness,
    death, accident and loss are named only to say we do not predict them."""
    body = " ".join(" ".join(v) for v in copy.COPY_EN.values() if isinstance(v, list))
    body += " ".join(a for _, a in copy.FAQ_EN)
    for word in ("accident", "illness", "death"):
        for sentence in re.split(r"(?<=[.!?]) ", body):
            if word in sentence.lower():
                assert re.search(r"\b(no|not|never|cannot|nothing)\b", sentence.lower()), sentence


def test_every_published_language_gets_every_new_section():
    """THE HOLE THIS CLOSES, found by looking at a rendered page rather than by any test: the new
    sections were inserted after the guide's "transits" anchor, which the ENGLISH guide has and the
    Hindi one does not - so the whole systems block, the comparison and the table never appeared on
    /hi/jyotish. The page still rendered, still gained its FAQ, and still got longer, which is why a
    word count would not have caught it."""
    for lang in LANGS:
        markup = _page(PATHS[lang])
        for anchor in copy.EXTRA_ANCHORS:
            assert f'id="{anchor}"' in markup, f"{lang}: the {anchor} section is missing"
        blocks = markup.count('class="system"')
        assert blocks == len(copy.SYSTEMS_EN), f"{lang}: {blocks} system blocks, expected all of them"


def test_every_figure_reaches_every_published_language():
    """A figure whose section does not exist in that language's guide was being dropped silently -
    three of them on the Hindi page."""
    for lang in LANGS:
        markup = _page(PATHS[lang])
        for image in copy.IMAGES_EN:
            assert f'id="fig-{image["id"]}"' in markup, f"{lang}: {image['id']} is missing"


def test_each_devanagari_page_is_in_its_own_language_all_the_way_down():
    """Marathi is Marathi, not Hindi in the same script: the verb forms and several terms differ,
    and a reader can tell within a sentence. This checks the tells rather than my intention."""
    marathi = " ".join(" ".join(s["body"]) for s in copy.SYSTEMS_MR.values())
    marathi += " ".join(a for _, a in copy.FAQ_MR)
    for hindi_form in ("हैं।", " है।", " हुआ ", " रहा ", "होता है", " किया जाता है"):
        assert hindi_form not in marathi, f"Hindi verb form in the Marathi copy: {hindi_form!r}"
    for marathi_form in ("आहे", "आहेत"):
        assert marathi_form in marathi, "this does not read as Marathi at all"


def test_a_hindi_page_is_hindi_all_the_way_down():
    """Captions and alt text are copy too. Without their own translations the figures would draw
    Devanagari labels inside and then be captioned in English, which is the half-translated page the
    language gate exists to prevent - and no word count would show it."""
    markup = _page(PATHS["hi"])
    for figure_id, (caption, alt) in copy.FIG_TEXT["hi"].items():
        assert html.escape(caption, quote=False) in markup or caption in markup, figure_id
    for image in copy.IMAGES_EN:
        assert image["caption"] not in markup, f"{image['id']}: the English caption is on the Hindi page"
    # And the systems themselves, not just their headings.
    for key, system in copy.SYSTEMS_HI.items():
        assert system["name"] in markup, key
        assert system["zodiac"][:40] in markup, f"{key}: its fields did not reach the page"


def test_the_hindi_systems_answer_the_same_four_points_as_the_english():
    """A language that gets three of the four fields is a language being short-changed."""
    assert list(copy.SYSTEMS_HI) == list(copy.SYSTEMS_EN), "the two tables list different systems"
    for key, system in copy.SYSTEMS_HI.items():
        for field in ("zodiac", "reads", "tools", "used_for", "zodiac_short", "used_short", "body"):
            assert system.get(field), f"{key} has no {field} in Hindi"


def test_the_hindi_honesty_answers_say_what_the_english_ones_say():
    """The one translation that must not drift. "Not scientifically established" must not soften
    into "science has not understood it yet" - that is a different claim, and a dishonest one: it
    says the finding is pending when it is absent."""
    answers = {q: a for q, a in copy.FAQ_HI}
    scientific = next(a for q, a in copy.FAQ_HI if "वैज्ञानिक" in q)
    assert "स्विस एफ़ेमेरिस" in scientific, "the Hindi answer does not name the ephemeris"
    assert "सिद्ध नहीं" in scientific, "the Hindi answer does not say the claims are unproven"
    for bad in ("विज्ञान अभी समझ नहीं", "अभी शोध जारी", "विज्ञान भी मानता है"):
        assert all(bad not in a for a in answers.values()), f"the Hindi FAQ softens into {bad!r}"
    accurate = next(a for q, a in copy.FAQ_HI if "सटीक" in q)
    assert "नाम नहीं लेंगे" in accurate, "the Hindi answer does not refuse to rank the systems"
