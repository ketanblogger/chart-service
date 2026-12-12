"""The reader's rashi must never be described as the graha's own.

"गुरु अपनी राशि में" says Jupiter is in JUPITER's sign. In 2027 Jupiter is only ever in Simha, Karka or
Kanya and rules none of them, so the sentence is simply false - and it is not what the writer meant,
which was "in YOUR sign". Marathi स्वतःच्या binds to the subject and says the same false thing.

The prompt has forbidden this at length since the reviewers raised it, calling the Marathi form the
single most common error in this product. Nothing checked it, and 56 of them shipped across the 2027
year and January pages in both languages. This is the check that was missing, plus the population test
that would have caught the content.
"""
import json
import pathlib
import re

import pytest

from app.rashifal.generate import _RE_OWN_RASHI, style_problems

CONTENT = pathlib.Path(__file__).resolve().parents[1] / "content" / "rashifal"


@pytest.mark.parametrize("text", [
    "गुरु अपनी ही राशि में, शनि दसवें भाव में",
    "शनि का अपनी ही राशि में होना",
    "गुरु का अपनी राशि में आना पढ़ने वालों के लिए अच्छा है",
    "अपनी राशि में गुरु का आना शुभ है",
    "मंगळ स्वतःच्या राशीत वक्री असताना",
    "राहू स्वतःच्या राशीत, गुरू सातव्या स्थानात",
    "स्वतःच्या राशीतील वक्री मंगळाचा अर्थ",
    "शनी स्वराशीत आहे",
])
def test_the_false_claim_is_caught(text):
    assert _RE_OWN_RASHI.search(text), text


@pytest.mark.parametrize("text", [
    # Hindi: addressed to the reader, with no graha. Correct, and common on these pages.
    "अपनी राशि चुनिए और पूरे साल का हाल पढ़िए",
    "अपनी सेहत का ध्यान रखें",
    "गुरु आपकी ही राशि में हैं",
    "गुरु का आपकी राशि में आना",
    # Marathi: every legitimate स्वतःच्या in this content takes a noun that is not a rashi.
    "जे काम स्वतःच्या हाताने करायचे आहे",
    "स्वतःच्या नावाशी संबंधित कोणता कागद",
    "खर्च जेव्हा स्वतःच्या मर्जीने कोणाच्या कामी येतो",
    "दुसऱ्या स्थानात येतो, जे स्वतःच्या कमाईचे स्थान",
    "मंगळ तुमच्याच राशीत वक्री आहे",
    # WHERE HINDI CANNOT WIN, and the one place this check is deliberately weaker than the Marathi
    # side. "अपनी राशि के ग्रहण" is structurally the same as "अपनी राशि चुनिए" - अपनी beside a noun
    # that is not a graha - so no pattern can block the first and allow the second, and the second is
    # correct Hindi that these pages use. The content was reworded to आपकी anyway because it reads
    # better, but it is not the false claim and this check does not pretend to catch it. The Marathi
    # counterpart IS caught, because स्वतःच्या beside a rashi word is always wrong there.
    "अपनी राशि के ग्रहण को परंपरा ख़ास मानती है",
])
def test_the_correct_forms_are_left_alone(text):
    """WHY HINDI AND MARATHI ARE TREATED DIFFERENTLY. "अपनी राशि चुनिए" is correct Hindi addressed to
    the reader, so Hindi needs a graha beside the phrase before it is an error. Marathi does not: in
    this content स्वतःच्या always takes a non-rashi noun when it is right."""
    assert not _RE_OWN_RASHI.search(text), text


def test_the_pattern_knows_every_spelling_the_rest_of_the_module_knows():
    """NOT A FRESH HAND-TYPED LIST. It is built from _GRAHA_BY_NAME, so the variants that module
    already carries - गुरू beside गुरु, शनी beside शनि, राहू beside राहु - are covered. A private
    list here would have missed गुरू, and the Simha headline uses exactly that spelling."""
    for spelling in ("गुरु", "गुरू", "शनि", "शनी", "राहु", "राहू", "केतु", "केतू"):
        assert _RE_OWN_RASHI.search(f"{spelling} अपनी राशि में"), spelling


def test_the_check_is_blocking_through_style_problems():
    """`style_problems` is blocking, which is the point: the scheduler regenerates these pages, so
    correcting the content alone would have lasted until the next run."""
    page = {"headline": "गुरु अपनी ही राशि में: कर्क के लिए 2027",
            "overview": "इस साल गुरु का अपनी राशि में आना सबसे बड़ी बात है।"}
    found = style_problems(page, "hi")
    assert any("graha's own" in p for p in found), found


def test_no_shipped_reading_describes_the_reader_s_rashi_as_a_graha_s_own():
    """THE POPULATION TEST, and the one that would have caught this. Every reading that ships is held
    against the check, in every language, rather than a sample - the error was in 9 of 36 files and in
    both languages of the same reading, so a spot check would have found some of it and reported the
    rest as clean."""
    checked, offenders = 0, []
    for path in sorted(CONTENT.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for lang, body in (data.get("content") or {}).items():
            checked += 1
            for found in _RE_OWN_RASHI.finditer(json.dumps(body, ensure_ascii=False)):
                offenders.append(f"{path.name} [{lang}]: {found.group(0)}")
    assert checked >= 36, f"only {checked} readings were checked; the glob found too little"
    assert not offenders, offenders


def test_the_marathi_and_hindi_of_one_reading_are_both_checked():
    """A reading carries its languages side by side, and this error appeared in the Marathi of pages
    whose Hindi was correct - makara's headline was one. Checking one language would have passed the
    file and shipped the other."""
    both = 0
    for path in sorted(CONTENT.glob("*2027*.json")):
        langs = set((json.loads(path.read_text(encoding="utf-8")).get("content") or {}))
        if {"hi", "mr"} <= langs:
            both += 1
    assert both >= 12, f"only {both} files carry both hi and mr"
