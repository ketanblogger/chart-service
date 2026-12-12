"""Repetition across chapters - the way a twelve-chapter report most easily goes wrong."""

import pytest

from app.ai.cross_chapter import MIN_WORDS, repeated_across, sentences

GENUINELY_DIFFERENT = {
    "January": "Saturn stands in your second house this month, which asks for patience with money matters.",
    "March": "Jupiter enters your fifth house on the fourteenth, a good month for study and learning.",
    "July": "Mars is retrograde this month, so service the vehicle before any long drive you have planned.",
    "December": "Your sade sati ends on the third of June after seven years, which is the news of this year.",
}


def test_a_sentence_repeated_verbatim_in_two_chapters_is_caught():
    chapters = {
        "January": "Saturn sits in your second house just now. Keep your travel plans simple and allow extra time.",
        "March": "Jupiter enters your fifth house on the fourteenth. Keep your travel plans simple and allow extra time.",
    }
    found = repeated_across(chapters)
    assert len(found) == 1
    assert set(found[0].where) == {"January", "March"}
    assert found[0].shared == 1.0
    assert "repeated verbatim" in found[0].message()


def test_the_same_sentence_rewritten_is_caught_too():
    """CONTAINMENT, NOT JACCARD, and this is the case that decided it. These two sentences share
    eight words; Jaccard scores 0.53 because the rewrite PADDED rather than replaced, which is under
    any sane threshold, and containment scores 0.89, which is the truth. A rewrite that adds words is
    the normal way a model repeats itself."""
    chapters = {
        "January": "Keep your travel plans simple and allow extra time.",
        "October": "Keep the travel plans simple this month and allow some extra time for the journey.",
    }
    found = repeated_across(chapters)
    assert len(found) == 1, [f.sentence for f in found]
    assert 0.8 <= found[0].shared < 1.0
    assert "the same words" in found[0].message()


def test_a_verbatim_repeat_does_not_hide_a_third_rewritten_copy():
    """The first version marked a sentence "reported" once it was caught verbatim and then skipped it
    in the near-duplicate pass, so a rewritten third occurrence went unseen - which is the occurrence
    a reader is most likely to notice, being the third."""
    chapters = {
        "January": "Keep your travel plans simple and allow extra time.",
        "March": "Keep your travel plans simple and allow extra time.",
        "October": "Keep the travel plans simple this month and allow some extra time for the journey.",
    }
    found = repeated_across(chapters)
    assert len(found) >= 2, [f.where for f in found]
    assert any(f.shared == 1.0 for f in found)
    assert any(0.8 <= f.shared < 1.0 for f in found)


def test_genuinely_different_chapters_are_left_alone():
    """A checker that fired on these would be useless: every month of a yearly report is about the
    same person's chart, so the sentences are bound to look alike in register and vocabulary."""
    assert repeated_across(GENUINELY_DIFFERENT) == []


def test_a_bare_string_is_refused_rather_than_read_one_character_at_a_time():
    """THE FAILURE THIS GUARD EXISTS FOR. Handed a string, a function that iterates its argument
    treats every CHARACTER as a chapter, finds no sentence in any of them, and reports no repetition
    at all. That is a clean pass over nothing - strictly worse than a crash, because nobody
    investigates a green."""
    with pytest.raises(TypeError, match="one character per chapter"):
        repeated_across("January: Saturn sits in your second house. Keep your travel plans simple.")
    with pytest.raises(TypeError, match="mapping of chapter name"):
        repeated_across(["chapter one", "chapter two"])
    with pytest.raises(TypeError, match="expected a chapter's text"):
        sentences(["not", "a", "string"])


def test_short_sentences_are_not_worth_comparing():
    """"He is fortunate." in two chapters is not the problem this looks for."""
    chapters = {"January": "He is fortunate. " * 1 + "Money improves.",
                "March": "He is fortunate. " * 1 + "Money improves."}
    assert repeated_across(chapters) == []
    assert sentences("He is fortunate. Money improves.") == []
    long_enough = " ".join(["word"] * MIN_WORDS) + "."
    assert len(sentences(long_enough)) == 1


def test_repetition_inside_one_chapter_counts_as_well():
    """A month that says the same thing twice in its own four pages is the same defect."""
    chapters = {"January": ("Saturn asks for patience with money this month, so plan your spending. "
                            "Saturn asks for patience with money this month, so plan your spending.")}
    found = repeated_across(chapters)
    assert len(found) == 1 and found[0].where == ("January",)


def test_devanagari_chapters_are_compared_by_word_too():
    """Hindi and Marathi sentences end on a danda, and their words are Devanagari. A splitter that
    only knew full stops would find one enormous sentence per chapter and compare nothing."""
    hindi = "इस महीने शनि आपके दूसरे भाव में है, इसलिए धन के मामलों में धैर्य रखें।"
    chapters = {"जनवरी": hindi, "मार्च": hindi}
    assert len(sentences(hindi)) == 1, sentences(hindi)
    found = repeated_across(chapters)
    assert len(found) == 1 and found[0].shared == 1.0
    assert set(found[0].where) == {"जनवरी", "मार्च"}


def test_an_engine_table_is_not_a_repeated_sentence():
    """MEASURED AGAINST THE REAL REPORTS. The two longest "repeats" in the worst flagship report were
    163 words each, with one terminal mark and 202 digits: the same engine-generated table printed in
    two chapters. The engine wrote it, not the model; printing it twice is a layout decision, not
    padding; and it inflated that report's verbatim count from 6 to 8."""
    from app.ai.cross_chapter import MAX_WORDS

    table = " ".join(f"{d:02d}-03-2027 {d * 7}" for d in range(1, 41))
    assert len(table.split()) > MAX_WORDS
    assert sentences(table) == [], "a number-dense block with no sentence breaks was read as a sentence"
    assert repeated_across({"p1c1": table, "p2c3": table}) == []

    # and a long-ish real sentence is still compared
    real = ("Saturn stands in your second house for most of this month, which asks for patience with "
            "money matters and for keeping your spending to what you have already planned.")
    assert len(sentences(real)) == 1
    assert len(repeated_across({"January": real, "March": real})) == 1
