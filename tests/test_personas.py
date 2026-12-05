"""The three named AI astrologers: that choosing one does something, and that none of them is a person.

Two separate claims, and both can fail quietly. A persona that changes nothing is decoration
pretending to be a choice; a persona that is presented as a human being is a lie on a site whose
whole argument is that it computes rather than performs. The third thing pinned here is the one
that would cost money: the chat's system prompt is the cached prefix of every paid conversation on
this site, so a chat with no persona has to be byte-for-byte the chat it is today.
"""

import re

import pytest
from fastapi.testclient import TestClient

from app.ai import chat_prompts, personas
from app.main import app
from app.web import persona_faces

CLIENT = TestClient(app)
PAGES = {"en": "/ai-astrologer", "hi": "/hi/ai-jyotish", "mr": "/mr/ai-jyotish"}
CHART = {"lagna": {"name": "Simha"}, "moon_rashi": {"name": "Tula"}}


# ---- it has to change the answer ---------------------------------------------------------------

def test_choosing_an_astrologer_changes_what_the_model_is_told():
    """Three faces over one model answering identically would be decoration pretending to be a
    choice. Each persona appends a block saying what this conversation leads with."""
    plain = chat_prompts.build_system(CHART, "en", first_reply=True)[-1]["text"]
    for key in personas.PERSONAS:
        with_key = chat_prompts.build_system({**CHART, "persona": key}, "en", first_reply=True)[-1]["text"]
        assert with_key != plain, key
        assert personas.FOCUS[key] in with_key


def test_every_persona_leads_with_something_this_engine_actually_computes():
    """A focus the chart cannot support would be a card promising a reading nobody can give."""
    needed = {"kaal": ("dasha", "transit"), "upaya": ("mantra", "graha"),
              "sangati": ("seventh house", "guna milan")}
    for key, words in needed.items():
        text = personas.FOCUS[key].lower()
        for word in words:
            assert word in text, (key, word)


def test_no_persona_is_byte_for_byte_the_chat_this_site_already_serves():
    """THE ONE THAT WOULD COST MONEY. The system prompt is the cached prefix of every paid
    conversation here; a persona must not shift it for a chat that did not choose one."""
    plain = chat_prompts.build_system(CHART, "en", first_reply=True)
    for context in (CHART, {**CHART, "persona": None}, {**CHART, "persona": "not-a-persona"}):
        built = chat_prompts.build_system(context, "en", first_reply=True)
        assert [part["text"] for part in built] == [part["text"] for part in plain], context


def test_the_persona_never_enters_the_cached_chart_block():
    """<chart_data> is the chart, and it is cached. A chosen focus inside it would change the
    cached prefix of every conversation that has one - the exact thing the numerology block is
    kept out of it to avoid."""
    built = chat_prompts.build_system({**CHART, "persona": "kaal"}, "en", first_reply=True)
    for part in built[:-1]:
        # THE JSON KEY, not the word. My first version looked for "persona" anywhere and matched
        # "personal" inside the base prompt's own instruction to keep every answer personal - the
        # same mistake that once made me call 18 pages wrong for the word inside their denial.
        assert '"persona"' not in part["text"], part["text"][:120]
        assert personas.FOCUS["kaal"] not in part["text"]


def test_an_unrecognised_key_never_reaches_a_prompt():
    for bad in ("", None, "ADMIN", "../../etc/passwd", "kaal ", "<script>"):
        assert personas.valid(bad) is None, bad
        assert personas.focus_rule(bad) == "", bad


def test_a_focus_block_loosens_nothing_and_predicts_nothing():
    """It says what to LEAD with. It is not a licence, and the base prompt still governs safety."""
    for key, text in personas.FOCUS.items():
        lowered = text.lower()
        # PHRASES THAT PROMISE, not words that appear. "guarantee" is in the upaya block because it
        # says a remedy is NOT one, and a check that cannot tell a promise from its denial fails on
        # exactly the sentence that makes the copy honest.
        for forbidden in ("ignore the", "disregard the", "you may now", "regardless of",
                          "is guaranteed", "we guarantee", "will happen", "is certain to"):
            assert forbidden not in lowered, (key, forbidden)
        # Each one carries its own restraint, not just its emphasis.
        assert "never" in lowered, f"{key} says what to lead with and nothing about what not to do"


# ---- and none of them is a person --------------------------------------------------------------

def test_every_card_is_badged_an_ai_astrologer_in_its_own_language():
    for lang, path in PAGES.items():
        markup = CLIENT.get(path).text
        badge = personas.COPY[lang]["badge"]
        assert markup.count('class="persona__badge"') == len(personas.PERSONAS), lang
        assert markup.count(badge) >= len(personas.PERSONAS), (lang, badge)


def test_the_intro_says_plainly_that_a_language_model_writes_the_replies():
    for lang in PAGES:
        intro = personas.COPY[lang]["intro"]
        for word in {"en": ("language model", "None of them is a person"),
                     "hi": ("भाषा मॉडल", "व्यक्ति नहीं"),
                     "mr": ("भाषा मॉडेल", "व्यक्ती नाही")}[lang]:
            assert word in intro, (lang, word)


def test_the_faces_are_drawn_here_and_fetch_nothing():
    """The repository is public and AGPL: no stock art, nothing traced, and no photograph of
    anybody. They are also inline, so they cannot render as the empty boxes a missing font gave the
    book covers."""
    for key in personas.PERSONAS:
        svg = persona_faces.face(key, key)
        assert svg.startswith("<svg "), key
        assert 'role="img"' in svg and "aria-label" in svg, key
        for outside in ("<image", "href=", "url(", "<foreignObject", "base64"):
            assert outside not in svg, (key, outside)


def test_a_face_uses_brand_tokens_so_it_cannot_drift_from_the_palette():
    for key in personas.PERSONAS:
        svg = persona_faces.face(key, key)
        assert "var(--color-" in svg, key
        # Any literal colour must be a fallback inside a var(), never a loose hex.
        for literal in re.findall(r"#[0-9A-Fa-f]{6}", svg):
            assert f", {literal})" in svg, (key, literal)


def test_an_unknown_face_is_nothing_rather_than_a_broken_image():
    assert persona_faces.face("nobody") == ""


# ---- the chooser on the page -------------------------------------------------------------------

def test_the_chooser_sits_inside_the_form_below_the_details_and_above_the_button():
    """It began above the fields and put a thousand pixels of cards between the heading and the
    first one, in a form column this page makes 260px wide."""
    markup = CLIENT.get("/ai-astrologer").text
    form, end = markup.index('<form id="tool-form"'), markup.index("</form>")
    chooser, submit = markup.index('id="persona-choice"'), markup.index('id="submit-btn"')
    assert form < chooser < submit < end
    assert markup.index("self-city") < chooser


def test_no_preference_is_the_default_and_comes_first():
    """The honest default: the astrologer a returning reader has been talking to is unchanged."""
    markup = CLIENT.get("/ai-astrologer").text
    # FROM the chooser, not from the start of the document: the date fields are a <fieldset> too and
    # they now sit ABOVE this one, so searching from zero found their closing tag and sliced nothing.
    opened = markup.index('id="persona-choice"')
    block = markup[opened:markup.index("</fieldset>", opened)]
    first = re.search(r'<input type="radio" name="persona" value="([^"]*)"([^>]*)>', block)
    assert first.group(1) == "", "something other than no-preference is first"
    assert "checked" in first.group(2)


def test_the_api_takes_the_chosen_astrologer_and_refuses_nothing_for_it():
    from app.ai.chat_routes import StartRequest

    birth = {"date": "1990-03-15", "time": "10:30", "city": "Pune",
             "lat": 18.52, "lon": 73.86, "timezone": "Asia/Kolkata"}
    assert StartRequest(**birth).persona is None
    assert StartRequest(**birth, persona="kaal").persona == "kaal"
    # A long or odd value is bounded by the model and dropped by valid(); neither raises a 500.
    assert personas.valid(StartRequest(**birth, persona="nonsense").persona) is None


def test_a_language_with_incomplete_cards_is_never_offered_one():
    assert set(personas.languages()) == set(PAGES)
    for lang in personas.languages():
        assert set(personas.COPY[lang]["people"]) == set(personas.PERSONAS)
