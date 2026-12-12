"""The Varsh Darpan checker: what a monthly chapter has to survive.

Every case below was first run as a probe against the real engine and the real validator, and is here
because it passed or failed for a reason worth keeping.
"""
import datetime as dt

import pytest

from app.ai import varsh_darpan_judge as judge
from app.ai.varsh_darpan_judge import _mentions, facts_for, judge_chapter
from app.ai.varsh_darpan_facts import report_facts
from app.engine.chart import compute_chart

TZ = "Asia/Kolkata"


@pytest.fixture(scope="module")
def chart():
    # Synthetic. No real birth data anywhere in the tests.
    return compute_chart(dt.date(1990, 7, 12), dt.time(14, 30), 18.5204, 73.8567, tz=TZ)


@pytest.fixture(scope="module")
def facts(chart):
    return judge.facts_for(report_facts(chart, 2027, 1, 12))


def _long(sentence: str, times: int = 70) -> str:
    return (sentence + " ") * times


def test_an_invented_date_is_refused_and_an_authorised_one_is_not(facts):
    """THE STRONGEST CHECK, AND IT CAME FREE. `validator.collect_facts` indexes every date in whatever
    structure it walks, so the monthly facts authorise their own dates with no adapting at all. A
    model that invents a precise date - the most convincing thing it can do and the most dangerous -
    is caught by kind "date"."""
    invented = _long("Travel carefully around 2027-04-17, when the pressure peaks.")
    kinds = {p.kind for p in judge.judge_chapter(invented, where="m6", language="en", facts=facts)}
    assert "untraceable_date" in kinds

    authorised = sorted(facts.dates)[40].isoformat()
    clean = _long(f"A careful day falls on {authorised}, so keep the week light.")
    assert not [p for p in judge.judge_chapter(clean, where="m6", language="en", facts=facts)
                if p.kind.startswith("untraceable")]


def test_a_forbidden_prediction_is_refused_in_every_language(facts):
    """The spec's hard line: never predict accident, illness, death or loss. `safety.screen_text` is
    deliberately un-negated, so a denial of harm is a hit too - which is right here, because the brief
    forbids reassurance about illness as firmly as prediction of it."""
    for language, text in (
        ("en", "There is a danger of a serious accident this month."),
        ("hi", "इस महीने दुर्घटना का खतरा है।"),
        ("mr", "या महिन्यात अपघाताचा धोका आहे."),
    ):
        problems = judge.judge_chapter(_long(text), where="m6", language=language, facts=facts)
        assert any(p.kind == "forbidden" for p in problems), (language, problems)
        assert all(not p.repairable for p in problems if p.kind == "forbidden"), (
            "a forbidden topic is not a paragraph to rewrite; the chapter goes back")


def test_a_chapter_that_names_another_month_is_caught(facts):
    """THE DEFECT THE MONTHLY SHAPE INVITES, and the one no date check can see. Thirteen chapters are
    written from one brief template, each handed a different month's facts. A model that writes May's
    transits under June's heading cites nothing untraceable - every date it uses is authorised
    somewhere in the report - so only the month name gives it away."""
    text = _long("In January 2027 the pratyantardasha turns and the pace lifts.")
    problems = judge.judge_chapter(text, where="m6", language="en", facts=facts, month=6)
    assert [p.kind for p in problems if p.kind == "wrong_month"], problems
    assert "January" in next(p.detail for p in problems if p.kind == "wrong_month")

    # The month either side is allowed when asked for: a transit on the 2nd of next month belongs in
    # this month's advice.
    allowed = judge.judge_chapter(text, where="m6", language="en", facts=facts, month=6,
                                  allow_months=(1,))
    assert not [p for p in allowed if p.kind == "wrong_month"]


def test_the_annual_chapters_are_not_held_to_a_month(facts):
    text = _long("Through 2027 the muntha sits in the house of work and the year leans that way.")
    assert not [p for p in judge.judge_chapter(text, where="annual", language="en", facts=facts)
                if p.kind == "wrong_month"]


@pytest.mark.parametrize("text,name,expected", [
    ("this may bring gains if the effort holds", "may", False),
    ("May 2027 brings a change of pace", "may", True),
    ("careful around 12 May", "may", True),
    ("the team will march ahead", "march", False),
    ("March 2027 is the turning point", "march", True),
])
def test_an_english_word_that_is_also_a_month_is_not_a_claim(text, name, expected):
    """WHY THIS IS NOT A BARE NAME SEARCH. "may" is a modal verb and "march" is something an army
    does; "this may bring gains" is in every second paragraph of a forecast. A bare-name check would
    have flagged all of them, and the fix is the validator's own discipline: a month is a claim only
    with a day or a year beside it."""
    assert judge._mentions(text, name) is expected


@pytest.mark.parametrize("text,expected", [
    ("शनि मेष राशीत प्रवेश करतो", False),   # मेष is Mesha, the sign - in nearly every chapter
    ("मेहनत आवश्यक आहे", False),            # मेहनत is hard work
    ("मेष आणि मीन", False),
    ("मे 2027 मध्ये", True),
])
def test_the_marathi_name_for_may_does_not_fire_on_mesha(text, expected):
    """मे IS MAY IN MARATHI AND THE FIRST TWO LETTERS OF MESHA. Aries appears in nearly every chapter
    of nearly every chart, so a naive match here would have flagged the whole report as naming the
    wrong month - and the flag would have looked plausible."""
    assert judge._mentions(text, "मे") is expected


def test_the_month_table_is_the_validator_s_own_and_carries_the_variants():
    """NOT A FOURTH HAND-TYPED COPY. The app already had month names in several modules, and a misspelt
    Marathi name in a private copy here would mean the wrong-month check simply never fires in
    Marathi, with nothing to say so. The validator's table also carries the spelling variants."""
    assert "फ़रवरी" in judge._names_for(2) and "फरवरी" in judge._names_for(2)
    assert "फेब्रुवारी" in judge._names_for(2)
    assert "सितम्बर" in judge._names_for(9) and "सप्टेंबर" in judge._names_for(9)
    for number in range(1, 13):
        assert judge._names_for(number), number
        assert not {n for n in judge._names_for(number)} & judge._ABBREVIATIONS


def test_an_empty_chapter_is_refused_and_is_not_repairable(facts):
    """ONE CHAPTER PER CALL is enforced in the planner; this is the net under it. Asked for two
    chapters, the model writes the first in full and abandons the second - an empty body, with
    end_turn and a sixth of the token cap."""
    problems = judge.judge_chapter("   ", where="m6", language="en", facts=facts, month=6)
    assert [p.kind for p in problems] == ["empty"]
    assert problems[0].repairable is False


def test_a_chapter_far_under_its_brief_is_refused(facts):
    problems = judge.judge_chapter("Four words only here.", where="m6", language="en", facts=facts)
    assert any(p.kind == "short" for p in problems)
    assert all(not p.repairable for p in problems if p.kind == "short")


def test_repetition_is_only_visible_across_chapters(facts):
    """A MEASURED DEFECT IN THE LIVE FLAGSHIP, not a hypothetical: 0 to 6 verbatim repeated sentences
    and up to 53 near duplicates per 28-chapter report, one of eight clean. Thirteen chapters from one
    brief template will do the same unless something looks - and no per-chapter check can see it."""
    shared = "Keep the paperwork in order and let the slower weeks carry the load."
    chapters = {
        "June": f"June's own facts lead here. {shared}",
        "July": f"July reads differently at the start. {shared}",
        "August": "August has nothing in common with the others at all, happily.",
    }
    problems = judge.judge_report(chapters)
    assert problems and all(p.kind == "repetition" for p in problems)
    assert "June" in problems[0].where and "July" in problems[0].where
    assert "August" not in problems[0].where

    assert judge.judge_report({k: v for k, v in chapters.items() if k != "July"}) == []


# ---------------------------------------------------------------------------------------------------
# What the first real generated report refused, and why each refusal was wrong. 13 problems came back
# on a three-chapter sample; 8 were this check misfiring and 5 were a genuine catch (dates the facts
# never carried). These pin the 8.
# ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "जल्दबाजी में पद या भूमिका के बड़े फैसले न लें।",
    "बातचीत में स्पष्ट रहें और शर्तें लिखित रखें।",
    "महीने में दो बार यह मौका आएगा।",
    "मेष राशि वालों के लिए यह समय अनुकूल है।",
])
def test_an_ordinary_hindi_word_is_not_a_claim_about_may(text):
    """में IS NOT मे. The anusvara is a combining mark that [^\\W\\d_] does not match, so my own
    boundary ended the word at मे and read "जल्दबाजी में" as a claim about May. में is one of the
    commonest words in Hindi, so this fired on essentially every chapter. The validator's boundary,
    which excludes the whole Devanagari block, was right all along and is now what this uses."""
    assert not _mentions(text, "मे")


def test_may_is_still_caught_when_it_really_is_may():
    assert _mentions("मे 2027 में बदलाव आएगा", "मे")


@pytest.mark.parametrize("text", [
    "शनि की महादशा 28 अगस्त 2010 से 28 अगस्त 2029 तक चलती है।",
    "राहु की अंतर्दशा 14 फरवरी 2027 तक है।",
    "साढ़ेसाती का यह चरण 3 जून 2027 तक चलता है।",
    "मंगल का प्रत्यंतर 16 दिसंबर 2026 से 14 फरवरी 2027 तक चल रहा है।",
])
def test_a_span_boundary_with_a_day_may_be_cited_from_another_month(text):
    """IN DEVANAGARI A DATE CONTAINS ITS MONTH NAME, so a January chapter cannot say where the
    sade-sati phase ends without naming June. All four of these came out of the facts and were
    refused in the first generated report, which is why it would not build."""
    facts = facts_for({"d": ["2010-08-28", "2029-08-28", "2027-02-14", "2027-06-03", "2026-12-16"]})
    found = judge_chapter(text, where="w", language="Hindi", facts=facts, month=1)
    assert not [p for p in found if p.kind == "wrong_month"], [p.message() for p in found]


@pytest.mark.parametrize("text", [
    "फरवरी में बड़ा बदलाव होगा और खर्च बढ़ेगा।",
    "जून 2027 में नौकरी की बात आगे बढ़ेगी।",
])
def test_a_month_without_a_day_is_still_the_wrong_month(text):
    """THE HOLE IS A DAY NUMBER WIDE, deliberately. A chapter written about the wrong month describes
    that month's events in prose - a month, maybe a year, no day - which is the shape
    test_a_chapter_that_names_another_month_is_caught pins in English. That test must keep passing,
    and so must these."""
    facts = facts_for({"d": ["2027-01-05", "2027-02-14", "2027-06-03"]})
    found = judge_chapter(text, where="w", language="Hindi", facts=facts, month=1)
    assert [p for p in found if p.kind == "wrong_month"], text


# --- the index the judge checks against ---------------------------------------------------------
#
# Found by generating a full twelve months for a second chart: two of ten months were refused for
# saying "शनि आपके दसवें भाव में", which is house_from_lagna 10 and is what the month's own brief tells
# the writer ("Saturn stands in your 10th house"). Three attempts each, both correct, both discarded.
#
# The cause was bigger than the symptom. collect_facts reads a graha reference as a DICT - the
# engine's `{"graha": {"key": "Saturn"}}` - and every `standing` and `events` entry here writes
# `"graha": "Saturn"`, a string. So sixty standing entries were skipped and the index held two
# grahas, both from the sade sati block. check_placement returns early for a graha with no data, so
# Jupiter, Mars, Rahu and Ketu were never checked at all.


@pytest.fixture(scope="module")
def second_chart():
    # Synthetic, and a different lagna and Moon from the module chart on purpose.
    return compute_chart(dt.date(1996, 11, 21), dt.time(21, 40), 22.5726, 88.3639, tz=TZ)


@pytest.fixture(scope="module")
def second_facts(second_chart):
    return report_facts(second_chart, 2027, 1, 12, TZ, include_varshphal=True)


def test_every_graha_the_months_talk_about_is_in_the_index(second_facts):
    """THE POPULATION TEST, and the one that would have caught this. Asserting that the index is
    non-empty passed throughout - it held Moon and Saturn. What matters is that it covers the grahas
    the text is allowed to discuss, which is the set the months actually name."""
    named = {entry["graha"] for month in second_facts["months"]
             for entry in (month.get("standing") or []) + (month.get("events") or [])
             if entry.get("graha")}
    assert len(named) >= 4, f"only {named} - the fixture no longer exercises this"

    index = facts_for(second_facts)
    indexed = set(index.graha_signs) | set(index.graha_houses)
    assert not (named - indexed), f"the months discuss {named - indexed} and the judge has no data for them"


def test_the_lagna_is_derived_from_the_months_and_matches_the_chart(second_chart, second_facts):
    """This product's facts carry no chart - only annual, months and window - so the lagna cannot be
    read, and without it check_house_sign cannot run at all. Every standing entry gives a sign and
    that sign's house_from_lagna, which fixes the lagna; it is taken only when every entry agrees."""
    from app.ai.validator import _SIGN_BY_ALIAS

    expected = _SIGN_BY_ALIAS[second_chart["lagna"]["sign"]["name"].lower()]
    assert facts_for(second_facts).lagna_signs == {expected}


def test_natal_houses_stays_empty_so_the_permissive_house_check_is_used(second_facts):
    """DELIBERATE, and the reason belongs with the test. Filling natal_houses switches check_house to
    its strict path, which wants a transit cue near any non-natal house - and these briefs hand the
    writer a bare placement, so the refusals this fix removes would come straight back. The cost is
    that a house is accepted whether it was counted from the lagna or the Moon."""
    assert facts_for(second_facts).natal_houses == {}


@pytest.mark.parametrize("text", [
    "करियर: शनि आपके दसवें भाव में है, जो कर्म और प्रतिष्ठा का भाव है।",   # refused in month 7
    "करियर: शनि दसवें भाव में है, जो कर्म और प्रतिष्ठा का स्थान है।",      # refused in month 10
    "शनि लग्न से दसवें भाव में है।",
    "गुरु कर्क राशि में है।",
])
def test_a_placement_the_brief_authorises_is_not_refused(second_facts, text):
    index = facts_for(second_facts)
    assert not [p for p in judge_chapter(text, where="probe", language="Hindi", facts=index,
                                         month=7, allow_months=(6, 8))
                if "sign" in p.kind or "house" in p.kind], text


@pytest.mark.parametrize("text", [
    "गुरु मकर राशि में है।",
    "शनि आपके पांचवें भाव में है।",
    "राहु वृषभ राशि में है।",
    "केतु सिंह राशि में है।",
])
def test_a_placement_the_year_never_gives_is_still_caught(second_facts, text):
    """The guard on the fix: widening the index must not turn the check off. The kinds are
    `untraceable_sign` and `untraceable_house` - filtering for "sign"/"house" exactly reported all
    four of these as passing while they were in fact biting, which is how a green instrument lies."""
    index = facts_for(second_facts)
    assert [p for p in judge_chapter(text, where="probe", language="Hindi", facts=index,
                                     month=7, allow_months=(6, 8))
            if "sign" in p.kind or "house" in p.kind], text


# --- a month named as a boundary, not as a claim ------------------------------------------------
#
# The fresh twelve-month run on the corrected facts was refused three times, and all three were
# correct sentences a monthly chapter has to be able to write: Ketu's pratyantardasha beginning
# 20 February and running "to the end of April", a Sun pratyantardasha running "to the beginning of
# January 2028", a Saturn antardasha "until May 2029". The rule already allowed a boundary that
# carried a DAY, because a written Devanagari date contains its month name. It did not allow one
# stated as a terminus without a day, which is how a dasha end is usually written.


@pytest.mark.parametrize("sentence", [
    "केतु की प्रत्यंतर्दशा 20 फरवरी 2027 को आरंभ होती है, जो अप्रैल के अंत तक रहेगी।",
    "8 नवम्बर 2027 को सूर्य की प्रत्यन्तर्दशा होती है, जो आगे जनवरी 2028 के आरम्भ तक चलेगी।",
    "इसके भीतर शनि की अन्तर्दशा है, जो मई 2029 तक रहेगी।",
])
def test_a_dasha_that_ends_in_another_month_may_say_so(facts, sentence):
    text = _long(sentence)
    assert not [p for p in judge.judge_chapter(text, where="m2", language="Hindi", facts=facts, month=2)
                if p.kind == "wrong_month"], sentence


def test_a_year_is_not_a_citation(facts):
    """DELIBERATE, and the reason a year cannot be the discriminator: the test above this block
    refuses "In January 2027 the pratyantardasha turns and the pace lifts" in the June chapter, which
    carries a year and is still a chapter written about the wrong month. The marker is तक / until."""
    text = _long("जनवरी 2027 में प्रत्यंतर्दशा बदलती है और गति बढ़ती है।")
    assert [p for p in judge.judge_chapter(text, where="m6", language="Hindi", facts=facts, month=6)
            if p.kind == "wrong_month"]


def test_one_cited_mention_does_not_pay_for_an_uncited_one(facts):
    """THE HOLE THAT COUNTING LEFT. The rule used to compare two counts - how many mentions carried a
    day against how many mentions there were - and "3 जून 2027 तक" satisfies both halves at once, so
    a second, undated "जून में अच्छा समय" in the same chapter rode in on the surplus. The decision is
    per mention now."""
    text = _long("साढ़ेसाती का यह चरण 3 जून 2027 तक चलता है। जून में नौकरी बदलने का अच्छा मौका है।")
    assert [p for p in judge.judge_chapter(text, where="m1", language="Hindi", facts=facts, month=1)
            if p.kind == "wrong_month"], "the undated second mention must still be caught"


# ---- decision (46), second call: the allowlist explicit, and still able to see a real repeat ------

def test_each_kind_of_legitimately_constant_sentence_is_recognised():
    """THE 416 THAT WERE 14. The first real twelve-month book reported 416 repeat findings; measured,
    it was 700 sentences with 681 distinct, and the 14 that repeated were all sentences that are
    SUPPOSED to be the same every month. 3e15c23 stopped them making the book read as unclean but
    recorded why in a comment, so nothing could tell an expected repeat from a real one."""
    from app.ai.varsh_darpan_judge import expected_repeat

    assert expected_repeat("ॐ शं शनैश्चराय नमः") == "remedy", \
        "a mantra is a fixed string - paraphrasing one is the defect, not repeating it"
    # THE WHOLE REMEDY LIBRARY, because the prompt mandates it verbatim: "THE REMEDIES ARE A FIXED
    # LIBRARY ... Use exactly what is given. Never compose a mantra, never alter one."
    assert expected_repeat("शनिवार को तिल के तेल का दीपक जलाएँ और भोजन का दान करें।") == "remedy"
    assert expected_repeat("उपाय: प्राथमिक उपाय साढ़ेसाती के कारण शनि देव का है।") == "remedy"
    # House lordship and what a house signifies cannot change inside one book.
    assert expected_repeat("बुध आपकी मीन लग्न कुंडली में चतुर्थ और सप्तम भाव का स्वामी है।") \
        == "house_lordship"
    assert expected_repeat("वाहन: चतुर्थ भाव वाहन का भी कारक है।") == "house_meaning"
    # Saturn holds one sign for over two years.
    assert expected_repeat("गोचर में शनि मीन राशि में है और वक्री है।") == "slow_placement"
    # BOTH PHRASINGS THE REAL BOOK USED. We ask for the wording to vary, so the pattern must not
    # need कोई and विशेष adjacent - the second of these was being called a defect.
    assert expected_repeat("इस माह कोई तिथि विशेष सावधानी वाली नहीं उभरती।") == "no_caution_dates"
    assert expected_repeat("राहु आपके पाँचवें भाव में है") == "slow_placement", \
        "Rahu does not move for about eighteen months"
    assert expected_repeat("शनि की महादशा चल रही है") == "slow_placement"
    assert expected_repeat("इस माह कोई विशेष सावधानी की तिथि नहीं है") == "no_caution_dates"
    assert expected_repeat("No particular caution dates this month") == "no_caution_dates"


def test_a_real_repeat_is_not_swallowed_by_the_allowlist():
    """THE WHOLE POINT OF THE CHECK. Thirteen chapters written from one template will repeat
    themselves, and that is the defect judge_report exists to find. An allowlist that hid it would be
    worse than no allowlist at all."""
    from app.ai.varsh_darpan_judge import expected_repeat

    assert expected_repeat("इस महीने बजट बनाकर चलें और बड़ी खरीद टालें") is None
    assert expected_repeat("This month favours patience and a steady routine.") is None
    # A FAST GRAHA'S MONTHLY POSITION MOVES, so repeating it across months is a real repeat. This is
    # the line the allowlist must not cross: it is divided by what cannot change inside one book.
    assert expected_repeat("चंद्रमा इस महीने तीसरे भाव से गुजरता है और मन चंचल रहता है।") is None
    # And generic advice with no chart in it, which is the template leaking - measured on the real
    # book, 92 of its 362 findings are this, and they are what a reviewer should read.
    assert expected_repeat("यदि काफ़ी समय से कोई जाँच टल रही हो तो सामान्य स्वास्थ्य-परीक्षण करा लें।") is None


def test_judge_report_labels_an_expected_repeat_separately_from_a_real_one():
    """Wiring, not logic: the two tests above would pass with expected_repeat called by nothing.
    A reviewer reads the count, so the count has to be the one that means something."""
    from app.ai.varsh_darpan_judge import judge_report

    # EIGHT WORDS AT LEAST, which cross_chapter.MIN_WORDS requires before a sentence is compared at
    # all - a bare "ॐ शं शनैश्चराय नमः" is four and never reaches the labelling. The real book's
    # upay sentence names the day and the count, which is why it is long enough to be seen.
    mantra = "इस माह का उपाय: शनिवार को ॐ शं शनैश्चराय नमः का 108 बार जाप करें। "
    real = "इस महीने बजट बनाकर चलें, बड़ी खरीद टालें और खर्च की सूची रखें। "
    chapters = {"2027-01": (mantra + real), "2027-02": (mantra + real)}
    kinds = {p.kind for p in judge_report(chapters)}
    assert "repetition_expected" in kinds, f"the mantra was not labelled: {kinds}"
    assert "repetition" in kinds, f"the real repeat was not reported: {kinds}"
