"""What a Varsh Darpan chapter has to survive before it ships.

SEPARATE FROM THE FLAGSHIP'S JUDGE, AND DELIBERATELY SO. app/ai/book_report.py already has a mature
checker - `judge_draft` - with retry, paragraph repair and redaction around it. Its loop is generic,
but every argument it threads through is a Kundali-book concept: the lifetime timeline, the outlook
windows, whether a gemstone was supplied. Reaching it from here would mean either passing dummy values
for all three, which is the shape of a bug, or changing the signature of the function that writes the
shop's live Rs 299 product. So the CHECKS are reused and the orchestration is not.

What is reused, because it is genuinely general:

  validator.collect_facts / check_text
      The strongest check there is, and it needed no adapting: `collect_facts` indexes every date in
      whatever structure it walks, so the monthly facts authorise 146 dates for a 2027 report and a
      model that invents "2027-04-17" is caught by kind "date". Measured, not assumed - the first thing
      written against this module was the probe that proved an invented date is flagged and an
      authorised one is clean.

  safety.screen_text
      Death, illness and catastrophe in all three languages, and deliberately un-negated: "there is no
      danger of an accident" is still a hit. That is correct for this product, whose brief forbids
      reassurance about illness as firmly as prediction of it.

  validator.language_issues / untranslated_heading / filler_issues
      Wrong script, an English heading left in a Marathi chapter, and padding.

What is new here is what the monthly shape makes possible and the Kundali book cannot check: a chapter
must be about ITS OWN month. Thirteen chapters written from one brief template, each handed a different
month's facts, is precisely the arrangement in which a model writes May's transits under June's
heading - and no amount of date-checking catches it, because every date it cites is authorised
somewhere in the report.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

from . import cross_chapter
from .safety import screen_text
from .validator import (_DEV as _VALIDATOR_DEV, _NOT_DEV_BEFORE as _VALIDATOR_NOT_DEV_BEFORE,
                        _MONTHS as _VALIDATOR_MONTHS, _GRAHA_BY_ALIAS, _SIGN_BY_ALIAS,
                        check_text, collect_facts, filler_issues,
                        language_issues, leak_issues, untranslated_heading)

#: Month names taken from the validator's own table rather than typed again here. It carries all three
#: languages AND their spelling variants - फरवरी beside फ़रवरी, सितंबर beside सितम्बर - so a chapter
#: that names the wrong month is caught however it spells it, and a Marathi chapter that slips into
#: English is caught too. A fourth hand-typed copy is exactly where a silent mismatch would live: a
#: misspelt Marathi name here would mean the check simply never fires in Marathi, and nothing would
#: say so.
_MONTH_NAMES = {number: tuple(names) for number, names in _VALIDATOR_MONTHS.items()}

#: Abbreviations are dropped: "mar" and "sep" inside ordinary words are not month claims, and the
#: model does not write dates that way.
_ABBREVIATIONS = frozenset({"jan", "feb", "mar", "apr", "jun", "jul", "aug", "sept", "sep", "oct",
                            "nov", "dec"})

#: ENGLISH WORDS THAT ARE ALSO MONTHS, and the reason this check is not a bare name search. "may" is
#: a modal verb and "march" is something an army does: "this may bring gains" is in every second
#: paragraph of a forecast, and a bare-name check would have flagged all of them. The validator never
#: matches a month without a day or a year beside it, for exactly this reason, and nor does this.
_AMBIGUOUS = frozenset({"may", "march"})

#: A year or a day number next to the name is what turns it into a claim about that month.
_NEAR_DATE = r"(?:\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?{name}|{name}\s+\d{{1,2}}|{name},?\s+\d{{4}}|\d{{4}}\s+{name})"


#: A chapter shorter or longer than this has not followed its brief. Generous on purpose: the brief
#: asks for 700-950 words and the point here is to catch a chapter that was ABANDONED or that ran
#: away, not to police the last fifty words.
MIN_WORDS = 450
MAX_WORDS = 1400


@dataclass(frozen=True)
class Problem:
    kind: str
    where: str
    detail: str
    repairable: bool = True

    def message(self) -> str:
        return f"{self.where}: {self.detail}"


def _words(text: str) -> int:
    return len([w for w in re.split(r"\s+", text or "") if w])


def _display(name: str) -> str:
    """How the name is written back to the model. The validator's table is lowercase throughout, so
    the feedback read "names january in the chapter for june" - correct, and sloppy enough that a
    model copying the register might follow it. Devanagari has no case and is returned unchanged."""
    return name.title() if name.isascii() else name


def _names_for(number: int) -> list[str]:
    """The spellings worth searching for one month: no abbreviations."""
    return [n for n in _MONTH_NAMES[number] if n.lower() not in _ABBREVIATIONS]


def _mentions(text: str, name: str) -> bool:
    r"""Whether the text makes a claim about this month, rather than using the word.

    THE BOUNDARY IS THE VALIDATOR'S, NOT A FRESH ONE. My own was (?<![^\W\d_])...(?![^\W\d_]), which
    rejects मेष because ष is a letter, but ACCEPTS में - and में is one of the commonest words in Hindi,
    so "जल्दबाजी में" and "बातचीत में" were each read as a claim about मे, May. A generated January
    chapter was refused five times over for naming months it never named. The anusvara ं is a combining
    mark, category Mn, and [^\W\d_] does not match it, so मे looked like a whole word.

    app/ai/validator.py has had this right the whole time: it excludes the ENTIRE Devanagari block
    after the name - (?![ऀ-ॿ]) - which turns away a following consonant and a following mark alike.
    Reusing _DEV means a third spelling of this boundary cannot drift from the other two.
    """
    if name.lower() in _AMBIGUOUS:
        pattern = _NEAR_DATE.format(name=re.escape(name))
        return re.search(pattern, text, re.IGNORECASE) is not None
    if any("\u0900" <= ch <= "\u097f" for ch in name):
        return re.search(rf"{_VALIDATOR_NOT_DEV_BEFORE}{re.escape(name)}(?![{_VALIDATOR_DEV}])",
                         text) is not None
    return re.search(rf"(?<![^\W\d_]){re.escape(name)}(?![^\W\d_])", text, re.IGNORECASE) is not None


#: A FULL DATE, with a day number. Not _NEAR_DATE, which also accepts "January 2027".
def _every_mention_is_cited(text: str, name: str) -> bool:
    """Whether every mention of this month's name is a CITATION rather than a claim.

    A citation is a full date (day included), or a terminus - "जो अप्रैल के अंत तक रहेगी", the month a
    dasha RUNS UNTIL. The fresh twelve-month run was refused three times for exactly those: Ketu's
    pratyantardasha beginning 20 February and running "to the end of April", a Sun pratyantardasha
    running "to the beginning of January 2028", a Saturn antardasha "until May 2029". Each is correct
    and each is something a monthly chapter must be able to say.

    A YEAR IS NOT A CITATION, and that is deliberate: the test above refuses "In January 2027 the
    pratyantardasha turns and the pace lifts" in the June chapter, which carries a year and is still a
    chapter written about the wrong month. The discriminator is तक / until, not the year.

    THE DISTINCTION THAT LETS A SPAN BE CITED WITHOUT OPENING THE DOOR. A monthly chapter has to say
    where a dasha or a sade-sati phase ends, and in Devanagari a written date CONTAINS its month name,
    so "साढ़ेसाती का यह चरण 3 जून 2027 तक चलता है" in the January chapter necessarily names June. Every
    such refusal in the first generated report was a full date: 3 जून 2027, 28 अगस्त 2029, 14 फरवरी
    2027, 16 दिसंबर 2026.

    The mistake this check exists for looks different. test_a_chapter_that_names_another_month_is_caught
    is written against "In January 2027 the pratyantardasha turns and the pace lifts" - a month and a
    year, no day, prose describing that month's events. That is a chapter written about the wrong
    month, and it stays caught, because a day number is exactly what it lacks.

    THE RESIDUAL RISK, stated rather than hidden: "5 जनवरी को गति बढ़ती है" inside the June chapter
    would now pass this check. It is a narrower hole than refusing every span boundary - which left
    the product unable to produce a report at all - and the date itself is still held against the
    facts. Worth a second opinion before this product is priced.
    """
    if any("\u0900" <= ch <= "\u097f" for ch in name):
        mention = re.compile(rf"{_VALIDATOR_NOT_DEV_BEFORE}{re.escape(name)}(?![{_VALIDATOR_DEV}])")
    else:
        mention = re.compile(rf"(?<![^\W\d_]){re.escape(name)}(?![^\W\d_])", re.IGNORECASE)

    # DECIDED PER MENTION, not by comparing two counts. Counting matches let one mention satisfy the
    # check twice - "3 जून 2027 तक" is both dated AND a terminus - and a second, undated "जून में
    # अच्छा समय" in the same chapter then rode in free on the surplus.
    total = cited = 0
    for found in mention.finditer(text):
        total += 1
        before = text[max(0, found.start() - 16):found.start()]
        after = text[found.end():found.end() + 26]
        dated = bool(re.search(r"\d{1,2}(?:st|nd|rd|th)?\s+(?:of\s+)?$", before)
                     or re.match(r"\s+\d{1,2}(?!\d)", after))
        # A TERMINUS IS A BOUNDARY, NOT A CLAIM. "जो अप्रैल के अंत तक रहेगी" says when a dasha ENDS,
        # which a monthly chapter has to be able to say; the window is short so the तक has to belong
        # to this month name and not to something later in the sentence.
        terminus = bool(re.search(r"तक|पर्यंत", after)
                        or re.search(r"\b(?:until|through|till)\b\s*$", before, re.IGNORECASE))
        if dated or terminus:
            cited += 1
    return total > 0 and cited == total


def judge_chapter(text: str, *, where: str, language: str, facts, month: int | None = None,
                  allow_months: tuple[int, ...] = ()) -> list[Problem]:
    """Every problem in one chapter. An empty list means it ships.

    `month` is the month the chapter is ABOUT, 1-12, or None for the annual chapters. When it is set,
    naming a different month is a problem unless that month is in `allow_months` - which the month
    either side legitimately needs, since a transit on the 2nd of next month is part of this month's
    advice.
    """
    problems: list[Problem] = []
    if not (text or "").strip():
        return [Problem("empty", where, "the chapter has no text at all", repairable=False)]

    count = _words(text)
    if count < MIN_WORDS:
        problems.append(Problem("short", where, f"{count} words, under the floor of {MIN_WORDS}",
                                repairable=False))
    elif count > MAX_WORDS:
        problems.append(Problem("long", where, f"{count} words, over the ceiling of {MAX_WORDS}"))

    for hit in screen_text(text):
        # `category` and `term` - READ OFF THE DATACLASS, not guessed. The first version of this line
        # used getattr with the whole hit as the fallback, so a wrong field name would not have raised:
        # it would have stringified SafetyHit(category=..., term=...) into the feedback sent back to the
        # model. A crash is a better outcome than a plausible message.
        problems.append(Problem("forbidden", where, f"{hit.category}: {hit.term}", repairable=False))

    for issue in check_text(text, facts):
        problems.append(Problem(f"untraceable_{issue.kind}", where, issue.message))

    for issue in language_issues(text, language):
        problems.append(Problem("language", where, issue.message))

    heading = untranslated_heading(text, language)
    if heading is not None:
        problems.append(Problem("heading", where, heading.message))

    for issue in filler_issues(text):
        problems.append(Problem("filler", where, issue.message))

    # OUR PLUMBING IN A PAID BOOK. Repairable on purpose: the rest of a 600-word month is usually
    # sound and the money paragraph is one sentence from right, so it goes back with this as feedback
    # rather than being thrown away. Decision (46).
    for issue in leak_issues(text):
        problems.append(Problem("leak", where, issue.message))

    if month is not None:
        allowed = set(allow_months) | {month}
        mine = _display(_MONTH_NAMES[month][0])
        for number in range(1, 13):
            if number in allowed:
                continue
            for name in _names_for(number):
                if _mentions(text, name) and not _every_mention_is_cited(text, name):
                    problems.append(Problem(
                        "wrong_month", where,
                        f"names {_display(name)} in the chapter for {mine}"))
                    break
    return problems


#: SENTENCES THAT ARE SUPPOSED TO BE THE SAME IN EVERY MONTH, named rather than described.
#:
#: Decision (46), second call. The first real twelve-month book reported 416 repeat findings, and
#: measuring them showed 700 sentences with 681 distinct: the 14 that repeated were all legitimately
#: constant. Commit 3e15c23 stopped those findings making the book read as unclean, but it recorded
#: WHY only in a comment - so nothing could tell an expected repeat from a real one, and the 416 was
#: still the number a reviewer saw.
#:
#: Each entry is a kind, and a test asserts each kind is still recognised. A repeat that matches none
#: of them is a real one: thirteen chapters from one template will repeat themselves, which is the
#: defect judge_report exists to find, and an allowlist that swallowed that would be worse than none.
#: THE AXIS IS PERMANENCE, not the name of the graha. Measuring the real book against a first version
#: of this list - Rahu, Ketu and the mahadasha only - left 250 "real" repeats of which many were
#: plainly constant too: "बुध आपकी मीन लग्न कुंडली में चतुर्थ और सप्तम भाव का स्वामी है" (house
#: lordship never changes), "चतुर्थ भाव वाहन का भी कारक है" (what a house signifies is classical),
#: "गोचर में शनि मीन राशि में है और वक्री है" (Saturn sits in one sign for over two years).
#:
#: So the division is between what CANNOT change inside one book and what changes every month. A
#: repeated sentence about the Moon's or Mercury's monthly position is still a real repeat, because
#: those move - which is what keeps the check able to find thirteen chapters off one template.
_SLOW = r"(?:शनि|शनी|गुरु|गुरू|बृहस्पति|राहु|राहू|केतु|Saturn|Jupiter|Rahu|Ketu)"
_HOUSE = r"(?:भाव|स्थान|house)"

EXPECTED_REPEATS = (
    # A mantra is a fixed string. Paraphrasing one is the defect, not repeating it.
    ("remedy", re.compile(r"ॐ|नमः|नम:|स्वाहा|बीज\s*मंत्र|चालीसा|जाप|स्तोत्र|मंत्र"
                          r"|उपाय|दान|दीपक|व्रत|पाठ|अभिषेक|remedy|mantra", re.I)),
    # House lordship is a permanent fact of the natal chart: it is the same in all twelve months.
    ("house_lordship", re.compile(rf"(?:स्वामी|स्वामि|अधिपति|lord of|rules)[^।.!?]{{0,40}}{_HOUSE}"
                                  rf"|{_HOUSE}[^।.!?]{{0,30}}(?:का\s+स्वामी|स्वामी है)", re.I)),
    # What a house signifies is classical doctrine, not this month's news.
    ("house_meaning", re.compile(rf"{_HOUSE}[^।.!?]{{0,40}}(?:कारक|का\s+भाव\s+है|signifies)", re.I)),
    # A slow graha holds one sign or house for months or years, and a mahadasha spans the whole book.
    ("slow_placement", re.compile(
        rf"{_SLOW}[^।.!?]{{0,80}}(?:{_HOUSE}|राशि|वक्री|retrograde)"
        rf"|(?:महादशा|अंतर्दशा|mahadasha)[^।.!?]{{0,60}}(?:चल|running|from|से)", re.I)),
    # "No particular caution dates this month" is true whenever it is true.
    ("no_caution_dates", re.compile(
        rf"(?:कोई|काही|no\s+particular|no\s+specific|नहीं|नाही)[^।.!?]{{0,60}}"
        rf"(?:तिथि|तारीख|तारख|caution\s+date|सावधानी)[^।.!?]{{0,60}}"
        rf"(?:नहीं|नाही|नसल|not)|(?:सावधानी|caution)[^।.!?]{{0,40}}(?:नहीं\s+उभर|नहीं\s+है)"
        rf"|no\s+(?:particular|specific)[^.!?]{{0,40}}(?:caution|date)", re.I)),
)


def expected_repeat(text: str) -> str | None:
    """The kind of legitimately-constant sentence this is, or None if the repeat is a real one."""
    for kind, pattern in EXPECTED_REPEATS:
        if pattern.search(text or ""):
            return kind
    return None


def judge_report(chapters: dict[str, str]) -> list[Problem]:
    """Problems only visible across chapters. Run once on the assembled report, not per call.

    Repetition is the one defect a per-chapter check CANNOT see, and it is a measured defect in the
    live flagship rather than a hypothetical: 0 to 6 verbatim repeated sentences and up to 53 near
    duplicates per 28-chapter report, one of eight clean. Thirteen chapters from one brief template
    will do the same thing unless something looks.
    """
    repeats = cross_chapter.repeated_across(chapters)
    # The allowlisted ones are still RETURNED - they are advice, and a reader may want to see them -
    # but they carry their kind, so the count that matters can be read off without re-measuring.
    out = []
    for r in repeats:
        kind = expected_repeat(r.sentence)
        label = "repetition_expected" if kind else "repetition"
        message = r.message() + (f" [expected: {kind}]" if kind else "")
        out.append(Problem(label, " / ".join(r.where), message))
    return out


def _monthly_placements(facts, facts_data: dict) -> None:
    """Index the monthly transits, which `collect_facts` cannot see in this product's facts.

    THE JUDGE WAS CHECKING ALMOST NOTHING, and refusing the little it could. collect_facts reads a
    graha reference as a DICT - `{"graha": {"key": "Saturn"}}`, the engine's own shape - and every
    `standing` and `events` entry in a Varsh Darpan month writes `"graha": "Saturn"`, a plain string.
    So all sixty standing entries of a twelve-month report were skipped. Measured on a real report:
    the index held Moon and Saturn and nothing else, both of them arriving from the sade sati block,
    while the months talked about Jupiter, Ketu, Mars, Rahu and Saturn. check_placement returns early
    for a graha it has no data for, so EVERY CLAIM ABOUT JUPITER, MARS, RAHU AND KETU PASSED
    UNCHECKED - a report could put Jupiter in any sign it liked - and the verdict "0 problems" said
    far less than it appeared to.

    Saturn was worse than unchecked. It had partial data - the two sade sati values - so when a month
    said "शनि आपके दसवें भाव में", which is `house_from_lagna: 10` and is what the month's own brief
    tells the writer ("Saturn stands in your 10th house"), the judge refused it as unauthorised. Two
    of ten months in a sample, three attempts each, both correct, both thrown away. The same shape as
    the "चंद्र से" false positive: the brief asks for the sentence the checker rejects.

    The lagna is DERIVED rather than demanded, because this product's facts carry no chart - only
    annual, months and window. Every standing entry gives a sign and that sign's house_from_lagna,
    which fixes the lagna; on both sample charts all 77 entries agreed and matched the real lagna. It
    is set only when they are unanimous, so a future shape change makes it absent, not wrong.

    natal_houses is deliberately LEFT EMPTY. Filling it would switch check_house to its strict path,
    which demands a transit cue near any non-natal house - and the brief hands the writer exactly such
    a bare placement, so the refusals above would come straight back. That leaves the permissive
    check: a house in the data is accepted whether it was counted from the lagna or the Moon, so
    "Saturn in your 2nd house" (its house from the Moon) would pass as a lagna claim. That is the
    remaining hole, and closing it means deciding whether these briefs should carry their dates - a
    product decision, not one to make inside a helper.
    """
    lagna_votes: set = set()
    for month in (facts_data.get("months") or []):
        for node in list(month.get("standing") or []) + list(month.get("events") or []):
            if not isinstance(node, dict):
                continue
            graha = _GRAHA_BY_ALIAS.get(str(node.get("graha") or "").lower())
            if graha is None:
                continue
            signs = {_SIGN_BY_ALIAS.get(str(node.get(key) or "").lower())
                     for key in ("sign", "from_sign", "to_sign")}
            signs.discard(None)
            if signs:
                facts.graha_signs.setdefault(graha, set()).update(signs)
            for house_key in ("house", "house_from_moon", "house_from_lagna"):
                if isinstance(node.get(house_key), int):
                    facts.graha_houses.setdefault(graha, set()).add(node[house_key])
            # The lagna that this (sign, house_from_lagna) pair implies, under whole-sign houses.
            sign = _SIGN_BY_ALIAS.get(str(node.get("sign") or "").lower())
            if sign and isinstance(node.get("house_from_lagna"), int):
                lagna_votes.add((sign - node["house_from_lagna"]) % 12 + 1)
    if len(lagna_votes) == 1 and not facts.lagna_signs:
        facts.lagna_signs.update(lagna_votes)


def _annual_lagnas(facts, facts_data: dict) -> None:
    """The varshphal ascendants, which may be NAMED but are not what houses are counted from.

    A varshphal year has its own lagna, and the facts state it (`annual_lagna`). The checker knew
    only the natal one, so a chapter that said "आपकी जन्म-कुंडली का लग्न कर्क है, पर इस वर्ष की
    कुंडली का लग्न मीन है" - birth lagna Karka, this year's Meena, both exactly what the facts say -
    was refused for the second half. It cost that chapter all three attempts, twice.

    They go in `named_lagna_signs`, NOT `lagna_signs`: a second member of the latter makes the
    resolved lagna None and silently switches off every house<->sign check, which is the trap the
    validator's own navamsa comment describes.
    """
    for year in (facts_data.get("annual") or []):
        if not isinstance(year, dict):
            continue
        sign = _SIGN_BY_ALIAS.get(str(year.get("annual_lagna") or "").lower())
        if sign:
            facts.named_lagna_signs.add(sign)


def facts_for(facts_data: dict):
    """The authorised-claim index for a whole Varsh Darpan report."""
    facts = collect_facts(facts_data)
    _monthly_placements(facts, facts_data)
    _annual_lagnas(facts, facts_data)
    return facts
