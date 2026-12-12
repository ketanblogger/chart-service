"""Does chapter seven say what chapter three already said?

`validator.filler_issues` works on ONE paragraph: it catches prose that names nothing from the chart
and stock phrases. It cannot see repetition, because repetition is not a property of a paragraph - a
sentence can be specific, well grounded, perfectly good, and still be the fourth time the reader has
met it. For a product with twelve monthly chapters that is the likeliest way it goes wrong, and the
reader notices it before they notice anything else.

COMPARISON IS BY SENTENCE AND BY WORD, NEVER BY CHARACTER. Character-level similarity between two
paragraphs of the same language is high whatever they say - both are mostly the same letters in
roughly the same proportions - so it reports a comfortable number for text that repeats itself and
the same comfortable number for text that does not. Words are the unit where "the same thing twice"
means anything.

AND THE INPUT IS CHECKED, for the same reason. Handed a string where it expects a mapping of chapters,
a function like this does not fail: it iterates the string, treats every CHARACTER as a chapter, and
reports no duplication at all - a clean pass over nothing, which is worse than a crash. So the shape
is asserted before any work is done.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

#: A sentence has to have some substance before repeating it means anything. "He is fortunate." twice
#: is not what this is looking for; a 12-word observation twice is.
MIN_WORDS = 8

#: And above this, it is not a sentence. Measured against the real flagship reports, the two longest
#: "repeats" in the worst of them were 163 words each with ONE terminal mark and 202 digits: the same
#: engine-generated table printed in two chapters. A table is not prose, the engine wrote it rather
#: than the model, and printing one twice is a layout decision rather than padding - so comparing it
#: says nothing either way. Reporting those two as repetition overstated that report by a quarter.
MAX_WORDS = 60

#: How much of the SHORTER sentence must appear in the longer one to count as the same thing said
#: twice. Containment, not Jaccard: a rewrite usually pads rather than replaces, and Jaccard punishes
#: the padding instead of noticing the repetition. "Keep your travel plans simple and allow extra
#: time" against "Keep the travel plans simple this month and allow some extra time for the journey"
#: scores 0.53 on Jaccard - under any sane threshold - and 0.89 on containment, which is the truth.
NEAR_DUPLICATE = 0.8

_RE_SENTENCE = re.compile(r"[^.!?।॥]+[.!?।॥]+|\S[^.!?।॥]*$")
_RE_WORD = re.compile(r"[\wऀ-ॿ]+")


@dataclass(frozen=True)
class Repeat:
    """One thing said in more than one chapter."""

    where: tuple[str, ...]
    sentence: str
    shared: float          # 1.0 for the same sentence, otherwise the share of words in common

    def message(self) -> str:
        places = ", ".join(self.where)
        how = "repeated verbatim" if self.shared >= 0.999 else f"{round(self.shared * 100)}% the same words"
        return (f"{places}: {how} - \"{self.sentence[:90]}\". Each month has its own facts; "
                "say this month's or leave the sentence out")


def sentences(text: str) -> list[str]:
    """Split into sentences, keeping only those with enough words to be worth comparing."""
    if not isinstance(text, str):
        raise TypeError(f"expected a chapter's text, got {type(text).__name__}")
    out = []
    for raw in _RE_SENTENCE.findall(text):
        cleaned = " ".join(raw.split())
        if MIN_WORDS <= len(_RE_WORD.findall(cleaned)) <= MAX_WORDS:
            out.append(cleaned)
    return out


def _words(sentence: str) -> frozenset[str]:
    return frozenset(w.lower() for w in _RE_WORD.findall(sentence))


def repeated_across(chapters) -> list[Repeat]:
    """Sentences that appear, verbatim or nearly, in more than one chapter.

    `chapters` is {chapter name: its text}. The mapping is checked rather than trusted: a bare string
    here would iterate as characters and report a confident nothing.
    """
    if isinstance(chapters, str) or not hasattr(chapters, "items"):
        raise TypeError(
            f"repeated_across needs a mapping of chapter name to text, got {type(chapters).__name__}. "
            "A string would be read one character per chapter and report no repetition at all.")
    chapters = dict(chapters)
    if not chapters:
        return []

    indexed: list[tuple[str, str, frozenset[str]]] = []
    for name, text in chapters.items():
        for sentence in sentences(text):
            indexed.append((name, sentence, _words(sentence)))

    seen: dict[str, list[str]] = {}
    for name, sentence, _ in indexed:
        seen.setdefault(sentence.lower(), []).append(name)

    found: list[Repeat] = []
    reported: set[str] = set()
    near_reported: set[tuple[str, str]] = set()
    for key, names in seen.items():
        distinct = tuple(dict.fromkeys(names))
        if len(distinct) > 1 or len(names) > 1:
            text = next(s for _, s, _ in indexed if s.lower() == key)
            found.append(Repeat(distinct, text, 1.0))
            reported.add(key)

    # Near duplicates: the same sentence rewritten. Compared on WORDS - see the module docstring.
    # A sentence already reported verbatim is still compared here: its rewritten cousin in a third
    # chapter is a third occurrence, and skipping it hid exactly that case the first time round.
    for i, (name_a, sent_a, words_a) in enumerate(indexed):
        for name_b, sent_b, words_b in indexed[i + 1:]:
            if name_a == name_b or sent_a.lower() == sent_b.lower():
                continue
            pair = tuple(sorted((sent_a.lower(), sent_b.lower())))
            if pair in near_reported:
                continue
            smaller = min(len(words_a), len(words_b))
            if not smaller:
                continue
            shared = len(words_a & words_b) / smaller
            if shared >= NEAR_DUPLICATE:
                found.append(Repeat((name_a, name_b), sent_a, shared))
                near_reported.add(pair)
    return found


__all__ = ["MAX_WORDS", "MIN_WORDS", "NEAR_DUPLICATE", "Repeat", "repeated_across", "sentences"]
