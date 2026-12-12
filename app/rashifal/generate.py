"""The refresh job: transit brief -> Claude -> checks -> store. One AI call per (rashi, period) page,
returning every configured language at once.

Rules:
- The AI sees only the engine brief; its output is checked for structure, safety (app/ai/safety.py) and
  facts (app/ai/validator.py) in every language. A failed page is regenerated once with the checker's
  feedback. After the last attempt, a language that still has a blocking problem is NOT published; if no
  language is clean the page fails and the stored content for that URL stays exactly as it was.
- Idempotent: a page whose stored content already covers the current window (same window start, all
  configured languages) is skipped unless `force`. A page that is current but lacks a language (it failed its
  checks last time) gets a job for the missing languages only, merged into the stored page - the clean
  languages stay published and are not paid for again. A page is "complete" only with every configured language.
- One failing page never stops the others. `RefreshSummary.ok` is False if any page failed.
- Work runs in rounds (all first attempts, then all retries) so the same code drives plain calls
  (a small thread pool) and the Message Batches API (one batch per round, 50% cheaper). Batching is used for
  rounds of BATCH_MIN_JOBS or more; a single page (`--rashi dhanu --period today`) is called directly.
"""

import dataclasses
import datetime as dt
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from app.ai.client import AIError, AINotConfigured, ClaudeClient, LLMResult
from app.ai.config import estimate_cost_usd, get_settings
from app.ai.safety import screen_text
from app.ai.language import language_problems, names_a_house, normalise_digits
from app.ai.validator import REDACT_KINDS, Facts, check_text, collect_facts

from . import store
from .brief import brief_hash, build_brief
from .config import RashifalSettings, client_settings, get_rashifal_settings
from .periods import IST, PERIOD_SLUGS, RASHI_SLUGS, Window, base_period, is_dated_day, is_dated_week, is_feed_only, to_ist, window_for
from .prompts import SECTION_IDS, SYSTEM_PROMPT, build_user_prompt, rashifal_schema, sections_for

log = logging.getLogger(__name__)

LEASE_NAME = "rashifal-refresh"
LEASE_TTL_SECONDS = 30 * 60  # renewed after every page / batch poll
MAX_KEY_DATES = 8
BATCH_MIN_JOBS = 4
MAX_SUMMARY_WORDS = 70
# Floor on the WRITTEN reading only - `_word_count` counts the overview and the section paragraphs, never
# the engine blocks, which are most of what a long page renders. The floor used to be about 40% of what
# the prompt asked for (180 against "420-520"), so a reading could come back less than half the intended
# length and pass. These sit just under each period's requested range: high enough that a thin draft is
# caught, low enough that a draft inside the range is never rejected for a word or two.
# MONTHLY'S FLOOR MOVED WITH ITS SHAPE. It was 160 while monthly carried three sections, and it
# stayed 160 when monthly grew to sixteen - which would have accepted a sixteen-section page of ten
# words a section. The live pages run to about 1,400 words, so nothing on the site is thin; the hole
# was waiting for the next generation, when the month turns.
#
# A floor is a rubble detector, not a target: 16 sections x ~26 words. The two three-section long
# periods keep their own numbers, which were set against three long sections rather than a count.
# tests/test_rashifal_generate.py asserts the structural periods' floors stay consistent with their
# section counts, so this cannot drift apart again.
_MIN_WORDS = {"today": 60, "weekly": 120, "monthly": 580, "6-months": 580, "yearly": 700}


def min_words(period: str, language: str) -> int:
    """The floor for ONE language. English-referenced, scaled by prompts.LANGUAGE_WORD_SCALE.

    A single floor across all three languages is not a single standard. Measured on 60 stored pages
    holding all three languages written from the same brief, Marathi runs 0.51 of English's word count
    and Hindi 0.78 for the same facts - Marathi compounds what Hindi writes separately. A 580-word floor
    therefore passed English, squeezed Hindi and failed Marathi TWICE on the 6-month test run of
    2026-09-27, which kept the previous content and would have repeated across all 12 rashis on 1
    October. The floors below are the same standard expressed in each language.
    """
    from .prompts import LANGUAGE_WORD_SCALE

    # base_period: a dated month ("2027-01") is held to a monthly page's floor. The floor is about
    # how long a reading of that SHAPE should be, and january-2027 is a monthly reading.
    return round(_MIN_WORDS[base_period(period)] * LANGUAGE_WORD_SCALE.get(language, 1.0))
# today / weekly / monthly are left where they were: the same gap exists there (monthly asks for
# 340-420 and floors at 160) but those pages regenerate daily, weekly and monthly, so raising their
# floor buys depth on the cheap pages at the price of retries on the frequent ones. Decide separately.
_USAGE_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")

# The script and vocabulary checks moved to app/ai/language.py on 2026-09-29 so the PAID BOOK could use
# them too: they had run on the free rashifal and on nothing else, which is how a Rs 299 Marathi book came
# to ship राहु, शनि and "पंचम भावात" - words this page would have rejected outright.


class RefreshBusy(Exception):
    """Another process holds the refresh lease."""


@dataclass
class PageOutcome:
    rashi: str
    period: str
    status: str  # generated | partial | skipped | failed
    detail: str = ""
    languages: tuple[str, ...] = ()
    attempts: int = 0
    cost_usd: float | None = None


@dataclass
class RefreshSummary:
    outcomes: list[PageOutcome] = field(default_factory=list)
    rejections: list[dict] = field(default_factory=list)  # {rashi, period, attempt, language, message}: every failed check
    usage: dict = field(default_factory=dict)  # token totals over every call of the run, rejected drafts included
    calls: int = 0
    batches: int = 0
    run_id: str = ""

    def count(self, status: str) -> int:
        return sum(1 for outcome in self.outcomes if outcome.status == status)

    @property
    def ok(self) -> bool:
        return self.count("failed") == 0

    @property
    def cost_usd(self) -> float:
        return round(sum(outcome.cost_usd or 0 for outcome in self.outcomes), 4)


@dataclass
class _Job:
    rashi: str
    period: str
    window: Window
    brief: dict
    facts: Facts
    languages: tuple[str, ...] = ()
    merge: bool = False  # add to the stored page (same brief) instead of replacing it
    subset: bool = False  # a deliberate one-language run: top up whatever is stored, whichever run wrote it
    model: str = ""
    batched: bool = False
    feedback: list[str] | None = None
    calls: list[LLMResult] = field(default_factory=list)
    attempts: int = 0
    last_error: str = ""

    @property
    def custom_id(self) -> str:
        return f"{self.rashi}__{self.period}__{'-'.join(self.languages)}"


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


# ---- checks --------------------------------------------------------------------------------------


def _text_slots(page: dict):
    """(location, text) for every AI-written string of one language version."""
    yield "headline", page.get("headline", "")
    yield "summary", page.get("summary", "")
    yield "overview", page.get("overview", "")
    for section_id in (page.get("sections") or {}):
        for n, text in enumerate((page.get("sections") or {}).get(section_id) or [], 1):
            yield f"{section_id} paragraph {n}", text
    for n, item in enumerate(page.get("key_dates") or [], 1):
        yield f"key_dates note {n}", item.get("note", "")
    yield "tip", page.get("tip", "")


def _word_count(page: dict) -> int:
    body = [page.get("overview", "")] + [p for s in (page.get("sections") or {})
                                         for p in (page.get("sections") or {}).get(s) or []]
    return sum(len(text.split()) for text in body)


#: What a reader must never see, and what the two external reviews of the Marathi and Hindi drafts
#: actually objected to. Each of these is MECHANICAL - a judgement a regular expression can make - and
#: the ones that need taste (contradictions, generic remedies) are in the prompt instead, because a
#: checker that guesses at taste rejects good writing and costs a rewrite for nothing.
_RE_INTERNAL_ID = re.compile(r"(?<![A-Za-z0-9])e\d{1,2}(?![A-Za-z0-9])")
_RE_SENTENCE_SPLIT = re.compile(r"[.।!?]\s+")
#: EVERY SPELLING MAPPED TO THE GRAHA IT NAMES, because the point is how many grahas a sentence talks
#: about, not how many words it spends naming them. English drafts write "Sun (Surya)" and
#: "Mercury (Budha)" - the house style, and correct - so counting distinct STRINGS turned three grahas
#: into six and made this rule fire on 28 perfectly good drafts.
_GRAHA_BY_NAME = {}
for _graha, _names in {
    "Sun": ("सूर्य", "Surya", "Sun"),
    "Moon": ("चंद्र", "Chandra", "Moon"),
    "Mars": ("मंगल", "मंगळ", "Mangal", "Mars"),
    "Mercury": ("बुध", "Budha", "Mercury"),
    "Jupiter": ("गुरु", "गुरू", "Guru", "Jupiter"),
    "Venus": ("शुक्र", "Shukra", "Venus"),
    "Saturn": ("शनि", "शनी", "Shani", "Saturn"),
    "Rahu": ("राहु", "राहू", "Rahu"),
    "Ketu": ("केतु", "केतू", "Ketu"),
}.items():
    for _name in _names:
        _GRAHA_BY_NAME[_name] = _graha
_GRAHA_WORDS = re.compile(
    "|".join(sorted((n for n in _GRAHA_BY_NAME if not n.isascii()), key=len, reverse=True))
    + r"|\b(?:" + "|".join(sorted((n for n in _GRAHA_BY_NAME if n.isascii()), key=len, reverse=True))
    + r")\b")


def grahas_in(text: str) -> set:
    """Which grahas a piece of text talks about, however they are spelled."""
    return {_GRAHA_BY_NAME[name] for name in _GRAHA_WORDS.findall(text or "")
            if name in _GRAHA_BY_NAME}
#: More than this many grahas in ONE sentence is a list, not a reading. Four is generous: a sentence
#: tying two placements together is normal, and five names is the "X राशीतील Y स्थानातील" chain the
#: reviewers complained of.
#: Built from _GRAHA_BY_NAME above, so a spelling the rest of this module knows - गुरू beside गुरु,
#: शनी beside शनि - is a spelling this check knows too.
_DEVA_GRAHAS = "|".join(sorted((n for n in _GRAHA_BY_NAME if not n.isascii()), key=len, reverse=True))
#: Hindi needs a graha beside the phrase: "अपनी राशि चुनिए" is correct Hindi addressed to the reader,
#: and only "<graha> अपनी राशि" makes the false claim. Marathi does not: every legitimate स्वतःच्या in
#: this content takes a noun that is not a rashi - स्वतःच्या हाताने, नावाशी, मर्जीने, कमाईचे, स्वामी -
#: so स्वतःच्या beside a rashi word is always the error.
_RE_OWN_RASHI = re.compile(
    rf"(?:{_DEVA_GRAHAS})\s*(?:की|का|के|ने|चा|ची|चे)?\s*अपनी(?:\s*ही)?\s*(?:राशि|राशी)"
    rf"|अपनी(?:\s*ही)?\s*(?:राशि|राशी)\w*(?:[^।.!?]{{0,30}}?(?:{_DEVA_GRAHAS}))"
    rf"|स्वतःच्या\s*(?:राशि|राशी)\w*"
    rf"|स्वराश(?:ि|ी)\w*")

MAX_GRAHAS_PER_SENTENCE = 4
#: The same year printed after date after date. The allowance is PER DISTINCT YEAR and depends on how
#: many calendar years the reading's window covers, because "once" is the wrong standard for a window
#: that crosses New Year.
#:
#: A 6-months page running November 2026 to April 2027 has dates in two calendar years, and the reader
#: needs telling once that the year has turned - so two mentions of 2027 (its first date, and a key-date
#: note that repeats it) is correct writing, while thirteen is a database. A window inside one calendar
#: year needs the year at most once: the page's own title carries it.
#:
#: Measured: on 1 November 2026 every 6-months page came back with 2027 thirteen to seventeen times and
#: 2026 six to sixteen, because the prompt told it to write dates "as day, month name and four-digit
#: year" in one place and to "give a year once" in another. The model obeyed the first. The prompt rule
#: is mechanical now (prompts.py, GIVE THE YEAR ONCE PER CALENDAR YEAR); this is the floor under it.
#:
#: THE NUMBERS COME FROM THE DRAFT CORPUS, NOT FROM JUDGEMENT. I first set these to 2 and 3, which
#: reads well and is wrong: against the 168 accepted drafts in var/model-trial-2 the year rule then
#: fired on 11% of them where the old flat 5 fired on 3%, and the total over-firing rate went from
#: under 15% to 17% - through the ceiling that tests/test_model_switch_and_style.py exists to hold,
#: because every rejection buys a rewrite and a rule that fires on good writing is a bill.
#:
#: The single-year allowance therefore stays where it was. Note what that means: the OLD rule already
#: caught the 1 November pages, since thirteen is more than five. The checker was never the thing
#: that was wrong - the prompt was, and nine clean samples across three rashis and three languages
#: are what fixed it. What the old rule got wrong was its MESSAGE, which told the writer to "give it
#: once" on a window covering two calendar years, where twice is correct.
YEAR_MENTIONS_INSIDE_ONE_CALENDAR_YEAR = 5
YEAR_MENTIONS_WHEN_THE_WINDOW_CROSSES_NEW_YEAR = 6


def calendar_years(brief: dict) -> int:
    """How many calendar years the reading's window touches, from the brief's own window."""
    import datetime as _dt

    period = brief.get("period") or {}
    try:
        start = _dt.date.fromisoformat(str(period.get("start"))[:10])
        # THE WINDOW'S END IS EXCLUSIVE - a monthly page reads 2026-11-01 .. 2026-12-01 and a yearly
        # one 2026-01-01 .. 2027-01-01. Taking the year off `end` as given makes the 2026 yearly page
        # look as if it ran into 2027, which would have allowed it an extra mention of a year no date
        # in it falls in. The last day the reader sees is the day before.
        last = _dt.date.fromisoformat(str(period.get("end"))[:10]) - _dt.timedelta(days=1)
    except (TypeError, ValueError):
        return 1
    return max(1, last.year - start.year + 1)


def max_same_year(spans: int) -> int:
    return (YEAR_MENTIONS_INSIDE_ONE_CALENDAR_YEAR if spans <= 1
            else YEAR_MENTIONS_WHEN_THE_WINDOW_CROSSES_NEW_YEAR)
#: How much of the headline may reappear in the first sentence of the body. Above this the opening line
#: is telling the reader what they have just read.
HEADLINE_OVERLAP = 0.7


def _words(text: str) -> list[str]:
    return [w for w in re.split(r"[^\w\u0900-\u097F]+", text or "") if len(w) > 2]


def reader_strings(page: dict) -> list[str]:
    """Each reader-visible string on its own. `key_dates[].event_id` points at an event in the brief so
    the SERVER can resolve its date; the page never prints it, so a check that read it would be checking
    something nobody sees."""
    out: list[str] = []

    def walk(node, key=None):
        if key == "event_id":
            return
        if isinstance(node, str):
            out.append(node)
        elif isinstance(node, dict):
            for name, value in node.items():
                walk(value, name)
        elif isinstance(node, list):
            for value in node:
                walk(value, key)

    walk(page)
    return out


def reader_text(page: dict) -> str:
    """All of it, joined - for the checks that are about the whole reading rather than one sentence."""
    return " ".join(reader_strings(page))


def reader_sentences(page: dict) -> list[str]:
    """Sentences, SPLIT WITHIN EACH FIELD and never across two.

    The first version split the joined text, so the end of the overview and the start of the next
    paragraph became one "sentence" - and the graha-per-sentence rule then counted six or seven names in
    what was really three sentences from three fields. It fired on 27% of drafts the checker had already
    accepted, which would have roughly doubled the refusal rate and the bill. A field boundary is at
    least as strong a break as a full stop.
    """
    out: list[str] = []
    for value in reader_strings(page):
        out += [part for part in _RE_SENTENCE_SPLIT.split(value) if part.strip()]
    return out


def style_problems(page: dict, language: str, spans: int = 1) -> list[str]:
    """The mechanical half of what the reviewers asked for. Blocking, like every other check here.

    `spans` is how many calendar years the reading's window covers - see max_same_year(). It defaults
    to 1 so a caller that has no brief still gets every other check.
    """
    problems = []
    text = reader_text(page)

    if (stray := _RE_INTERNAL_ID.search(text)):
        problems.append(f"internal id '{stray.group(0)}' is in text a reader sees; "
                        "the event id belongs in event_id and nowhere else")

    # THE READER'S RASHI DESCRIBED AS THE GRAHA'S OWN. The prompt has forbidden this at length since
    # the reviewers raised it - it calls the Marathi form "the single most common error in this
    # product" - and NOTHING CHECKED IT, so 54 of them shipped across the 2027 year and January pages:
    # 26 in Hindi, 28 in Marathi. "गुरु अपनी राशि में" says Jupiter is in JUPITER's sign, and in 2027
    # Jupiter is only ever in Simha, Karka or Kanya, none of which it rules. The same sentence in
    # Marathi binds स्वतःच्या to the subject and says the same false thing.
    #
    # Blocking, like every check here, and unconditional on purpose. Where a graha really is in a sign
    # it rules the prompt's own instruction is to NAME the sign - "शुक्र तुला राशीत" - so this phrase is
    # never the right way to write a true statement either. It is the scheduler that makes this matter:
    # it regenerates these pages, so a correction to the content alone would last until tomorrow.
    for found in _RE_OWN_RASHI.finditer(text):
        problems.append(
            f"'{found.group(0)}' describes the reader's rashi as the graha's own, which says the graha "
            "is in a sign it rules - almost always false, and not what the sentence means. Write "
            "आपकी / तुमच्याच, or name the rashi")

    headline = (page.get("headline") or "").strip()
    body = (page.get("overview") or "").strip()
    if headline and body:
        first = _RE_SENTENCE_SPLIT.split(body)[0]
        head_words, first_words = set(_words(headline)), set(_words(first))
        if head_words and first_words:
            shared = len(head_words & first_words) / len(head_words)
            if shared > HEADLINE_OVERLAP:
                problems.append(f"the first sentence of the overview repeats {shared:.0%} of the "
                                "headline; open with something the headline did not say")

    # THE FAQ IS EXEMPT FROM THIS ONE COUNT. The rule exists to stop prose repeating the year in
    # every paragraph, which reads as stuffing. An FAQ question is a search query restated - "मेष
    # राशि के लिए 2027 कैसा रहेगा?" is what a reader types - and an answer that opens by naming the
    # year it is about is clearer, not worse. Every OTHER check still reads the FAQ.
    without_faq = {key: value for key, value in page.items() if key != "faq"}
    years = re.findall(r"(?<!\d)(20\d\d)(?!\d)", reader_text(without_faq))
    allowed = max_same_year(spans)
    for year in sorted(set(years)):
        if years.count(year) > allowed:
            problems.append(
                f"the year {year} appears {years.count(year)} times; this window covers "
                f"{spans} calendar year(s), so write the year on the FIRST date that falls in each "
                f"of them and on no other date (at most {allowed} mentions of {year})")
            break

    for sentence in reader_sentences(page):
        names = grahas_in(sentence)
        if len(names) > MAX_GRAHAS_PER_SENTENCE:
            problems.append(f"one sentence names {len(names)} grahas; say why each one matters rather "
                            "than listing the chart")
            break

    # A remedy must belong to this reading. "Chant the Hanuman Chalisa" under a reading that never
    # mentions Mangal is filler that would fit any page.
    tip = (page.get("tip") or "").strip()
    if tip:
        in_tip = grahas_in(tip)
        elsewhere = grahas_in(text.replace(tip, " "))
        if in_tip and not (in_tip & elsewhere):
            problems.append(f"the tip names {sorted(in_tip)} but the reading does not; a remedy must "
                            "follow from a graha this reading actually discusses")
    return problems


def structure_problems(page: dict, language: str, brief: dict) -> list[str]:
    """What the JSON schema cannot enforce, for one language version."""
    problems = []
    if not isinstance(page, dict):
        return ["missing"]
    if len((page.get("summary") or "").split()) > MAX_SUMMARY_WORDS:
        problems.append(f"summary is longer than {MAX_SUMMARY_WORDS} words")
    for key in ("headline", "summary", "overview", "tip"):
        if not (page.get(key) or "").strip():
            problems.append(f"{key} is empty")
    for section_id in sections_for(base_period((brief.get("period") or {}).get("slug", ""))):
        paragraphs = (page.get("sections") or {}).get(section_id) or []
        # A SECTION IS A LIST OF PARAGRAPHS, and a bare string has to be rejected rather than
        # iterated. Nothing enforced this, and `for p in paragraphs` over a string walks its
        # CHARACTERS - so a section written as "मंगळ वक्री..." instead of ["मंगळ वक्री..."] passed
        # every check here, scored its length in characters rather than words, had its similarity
        # measured over 8-character runs, and rendered as four and a half thousand single-letter
        # paragraphs. The page was stored and would have gone live as rubble. "0 problems" was the
        # only thing anyone saw.
        if isinstance(paragraphs, str):
            problems.append(f"section {section_id} is a string, not a list of paragraphs")
            continue
        if not isinstance(paragraphs, list) or any(not isinstance(p, (str, type(None))) for p in paragraphs):
            problems.append(f"section {section_id} is not a list of paragraphs: {type(paragraphs).__name__}")
            continue
        if not any((p or "").strip() for p in paragraphs):
            problems.append(f"section {section_id} has no text")

    # THE FAQ IS A LIST OF [QUESTION, ANSWER] PAIRS, and this check exists because twelve English
    # year readings were written with {"q": ..., "a": ...} dicts instead. Every content check passed
    # them - the text was right, the dates were right, the similarity was clean - and every one of
    # those pages answered 500, because the renderer does pair[0] and a dict raises KeyError. A dict
    # with two keys even satisfied the `len(pair) == 2` guard that was supposed to skip bad entries.
    #
    # AFTER the section loop, not inside it. The first version of this block was inserted in the
    # middle of that loop and swallowed its remaining body: the "section has no text" check ended up
    # inside the FAQ loop, reading a leaked `paragraphs` from the last iteration, and stopped firing
    # altogether. So adding one check silently disabled another, and only
    # test_structure_and_language_checks noticed - it asserts that an EMPTY section is reported, which
    # is the one thing the broken version could no longer do.
    faq = page.get("faq")
    if faq is not None and not isinstance(faq, (list, tuple)):
        problems.append(f"faq is not a list: {type(faq).__name__}")
    else:
        for index, entry in enumerate(faq or ()):
            if isinstance(entry, dict):
                problems.append(f"faq[{index}] is a dict; it must be a [question, answer] pair")
            elif not (isinstance(entry, (list, tuple)) and len(entry) == 2
                      and all(isinstance(part, str) and part.strip() for part in entry)):
                problems.append(f"faq[{index}] is not a [question, answer] pair of non-empty strings")
    minimum = min_words(brief["period"]["slug"], language)
    written = _word_count(page)
    if written < minimum:
        # HAND THE MODEL ITS OWN COUNT. This said "too short: under 296 words" - the floor, but not
        # what the draft weighed, so the retry was a fresh sample from the same distribution and
        # landed short again as often as not. A blind retry is not a correction; a measurement is.
        # The instruction is deliberately for depth rather than length: `filler` is itself a blocking
        # check, so "write more words" would trade this rejection for that one at the same price.
        problems.append(
            f"too short: {written} words written, {minimum - written} short of the {minimum}-word "
            f"minimum for this page in this language. Add that much again as SUBSTANCE - another "
            f"concrete observation from the brief in the thinnest sections - not by restating what "
            f"is already there and not by padding sentences")
    known = {event["id"] for event in brief["events"]}
    unknown = [item.get("event_id") for item in page.get("key_dates") or [] if item.get("event_id") not in known]
    if unknown:
        problems.append(f"key_dates uses event ids that are not in the brief: {unknown}")

    text = " ".join(text for _, text in _text_slots(page))
    problems += language_problems(text, language)
    problems += style_problems(page, language, calendar_years(brief))
    body = " ".join([page.get("overview") or ""]
                    + [p or "" for s in sections_for(base_period((brief.get("period") or {}).get("slug", "")))
                       for p in (page.get("sections") or {}).get(s) or []])
    if not names_a_house(body, language):
        problems.append("the reading names no house: build it on the placements and houses in the brief")
    return problems


def content_problems(page: dict, facts: Facts) -> tuple[list[str], list[str]]:
    """(blocking, warnings) for one language version: safety hits and fact mismatches."""
    blocking, warnings = [], []
    for where, text in _text_slots(page):
        # allow_gemstone=True: NAMING a stone is allowed in the daily tip, because the proprietor
        # asked for ratna to be available as an upay (4 December 2026). It lifts exactly one category
        # and nothing else. Still blocking, in all three languages: gem_fear - "without this stone",
        # "if you do not wear", घातल्याशिवाय - which is the "guaranteed result from a ratna" claim
        # that was the reason to screen stones in the first place; and hard_sell - a price, a weight,
        # a shop, a supplier, "must be energised", paid pujas, yantras, "consult an astrologer".
        # So the reading may say which stone tradition associates with the sign; it may not frighten
        # anybody into buying one.
        for hit in screen_text(text, allow_gemstone=True):
            blocking.append(f"{where}: forbidden topic ({hit.category}): '{hit.term}'")
        for issue in check_text(text, facts):
            (blocking if issue.kind in REDACT_KINDS else warnings).append(f"{where}: {issue.message}")
    return blocking, warnings


def check_output(data: dict, languages: tuple[str, ...], brief: dict, facts: Facts) -> dict[str, dict]:
    """Per language: {"blocking": [...], "warnings": [...]}; blocking empty = publishable."""
    report = {}
    for code in languages:
        page = data.get(code) if isinstance(data, dict) else None
        structure = structure_problems(page, code, brief)
        blocking, warnings = content_problems(page, facts) if isinstance(page, dict) else ([], [])
        report[code] = {"blocking": structure + blocking, "warnings": warnings}
    return report


_LATIN_GLOSS = re.compile(r"\s*\((?:[A-Za-z][A-Za-z .,'/-]*)\)")  # "शनि (Shani)", "मकर (Capricorn / Makara)"


def _tidy(text: str, language: str) -> str:
    """Deterministic clean-up BEFORE the checks, for slips that are cheaper to fix than to regenerate."""
    text = (text or "").strip()
    if language in ("hi", "mr"):
        text = _LATIN_GLOSS.sub("", text)  # bracketed romanised names the prompt forbids; the Devanagari name stays
        text = normalise_digits(text)  # ०-९ -> 0-9 (B8): the prompt asks for Latin digits and does not always get them
    if language == "mr":  # Marathi ends sentences with a full stop; models trained on Hindi slip in the danda
        text = re.sub(r"\s*।", ".", text)
    return text


def tidy_output(data: dict, languages: tuple[str, ...]) -> dict:
    """`data` with every AI string of every language tidied; tolerant of missing / malformed parts (checked next)."""
    result = dict(data) if isinstance(data, dict) else {}
    for code in languages:
        page = result.get(code)
        if not isinstance(page, dict):
            continue
        page = dict(page)
        for key in ("headline", "summary", "overview", "tip"):
            if isinstance(page.get(key), str):
                page[key] = _tidy(page[key], code)
        if isinstance(page.get("sections"), dict):
            page["sections"] = {s: [_tidy(p, code) for p in paragraphs if isinstance(p, str)] if isinstance(paragraphs, list) else paragraphs
                                for s, paragraphs in page["sections"].items()}
        if isinstance(page.get("key_dates"), list):
            page["key_dates"] = [{**item, "note": _tidy(item.get("note"), code)} for item in page["key_dates"] if isinstance(item, dict)]
        result[code] = page
    return result


def _clean_page(page: dict, brief: dict, language: str = "en") -> dict:
    """The stored shape. key_dates keep only known, distinct events, in the brief's (time) order."""
    order = {event["id"]: n for n, event in enumerate(brief["events"])}
    seen, key_dates = set(), []
    for item in page.get("key_dates") or []:
        event_id, note = item.get("event_id"), (item.get("note") or "").strip()
        if event_id in order and event_id not in seen and note:
            seen.add(event_id)
            key_dates.append({"event_id": event_id, "note": note})
    key_dates.sort(key=lambda item: order[item["event_id"]])
    return {
        "headline": page["headline"].strip(),
        "summary": page["summary"].strip(),
        "overview": page["overview"].strip(),
        "sections": {s: [p.strip() for p in page["sections"][s] if (p or "").strip()]
                     for s in sections_for(base_period((brief.get("period") or {}).get("slug", "")))},
        "key_dates": key_dates[:MAX_KEY_DATES],
        "tip": page["tip"].strip(),
    }


# ---- planning ------------------------------------------------------------------------------------


def is_current(stored: dict | None, window: Window, languages: tuple[str, ...]) -> bool:
    """True when the stored page already covers this window in every configured language."""
    return bool(stored) and stored["period_start"] == window.key and set(languages) <= set(stored["languages"])


def plan(periods: list[str], rashis: list[str], moment: dt.datetime, languages: tuple[str, ...],
         force: bool, split: bool = False,
         only: tuple[str, ...] | None = None) -> tuple[list[_Job], list[PageOutcome]]:
    """`languages` is what a complete page needs; `only` narrows what this run actually writes.

    The two are separate on purpose. Regenerating just the Marathi of every page must not re-pay for English
    and Hindi, and must not make the pages look incomplete either - a job whose languages are a subset saves
    with merge=True (see _publish), so the versions it does not write are left exactly as they are."""
    jobs, skipped = [], []
    stored = store.list_pages()
    for period in periods:
        window = window_for(period, moment)
        for rashi in rashis:
            row = stored.get((rashi, period))
            if not force and is_current(row, window, languages):
                skipped.append(PageOutcome(rashi, period, "skipped", f"already covers {window.key}"))
                continue
            brief = build_brief(rashi, period, moment)
            wanted, merge = languages, False
            if not force and row and row["period_start"] == window.key and row["brief_hash"] == brief_hash(brief):
                wanted, merge = tuple(code for code in languages if code not in row["languages"]), True  # fill the gaps only
            if only is not None:
                wanted = tuple(code for code in wanted if code in only)
                if not wanted:
                    skipped.append(PageOutcome(rashi, period, "skipped", f"nothing to write for {','.join(only)}"))
                    continue
                # Writing ONE language into a page whose other languages came from a different brief would leave
                # the versions disagreeing about the facts. Refuse rather than merge or clobber: the operator
                # wanted one language rewritten, and neither a mixed page nor a page stripped to one language is
                # what they asked for. A full run is the way to move a page onto a new brief.
                if row and row["brief_hash"] != brief_hash(brief):
                    skipped.append(PageOutcome(rashi, period, "skipped",
                                               "stored page was written from a different brief; regenerate every "
                                               "language instead of one"))
                    continue
            facts = collect_facts(brief)
            for group in ([(code,) for code in wanted] if split else [wanted]):
                jobs.append(_Job(rashi, period, window, brief, facts, languages=group, merge=merge,
                                 subset=only is not None))
    return jobs, skipped


class _Clients:
    """One ClaudeClient per model in use (a per-language model override means two). An injected client serves all."""

    def __init__(self, settings: RashifalSettings, injected=None):
        self.settings, self.injected, self._by_model = settings, injected, {}
        if injected is None:
            self.get(settings.model)  # raises AINotConfigured before any AI work

    def get(self, model: str):
        if self.injected is not None:
            return self.injected
        if model not in self._by_model:
            self._by_model[model] = ClaudeClient(client_settings(dataclasses.replace(self.settings, model=model)))
        return self._by_model[model]


# ---- running -------------------------------------------------------------------------------------


def _call_one(client, job: _Job):
    try:
        return client.generate_json(system=SYSTEM_PROMPT, user=build_user_prompt(job.brief, job.languages, job.feedback),
                                    schema=rashifal_schema(job.languages, job.period))
    except AIError as exc:
        return exc


def _run_batch(client, jobs: list[_Job], settings: RashifalSettings, on_progress) -> dict:
    requests = [{"custom_id": job.custom_id, "system": SYSTEM_PROMPT, "schema": rashifal_schema(job.languages, job.period),
                 "user": build_user_prompt(job.brief, job.languages, job.feedback)} for job in jobs]
    try:
        return client.generate_json_batch(requests, timeout_seconds=settings.batch_timeout_minutes * 60, on_poll=on_progress)
    except AIError as exc:
        return {job.custom_id: exc for job in jobs}


def _run_round(clients: "_Clients", jobs: list[_Job], settings: RashifalSettings, workers: int, on_progress, summary=None):
    """Yield (job, LLMResult | AIError) for one attempt of every job. One batch per model when batching."""
    by_model: dict[str, list[_Job]] = {}
    for job in jobs:
        job.model = settings.model_for(job.languages)
        by_model.setdefault(job.model, []).append(job)
    batchable = settings.batch and len(jobs) >= BATCH_MIN_JOBS
    if batchable and all(hasattr(clients.get(model), "generate_json_batch") for model in by_model):
        for job in jobs:
            job.batched = True
        if summary is not None:
            summary.batches += len(by_model)
        with ThreadPoolExecutor(max_workers=len(by_model)) as pool:  # the models' batches run side by side
            futures = {model: pool.submit(_run_batch, clients.get(model), group, settings, on_progress)
                       for model, group in by_model.items()}
            results = {model: future.result() for model, future in futures.items()}
        for job in jobs:
            yield job, results[job.model][job.custom_id]
        return
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = [(job, pool.submit(_call_one, clients.get(job.model), job)) for job in jobs]
        for job, future in futures:
            yield job, future.result()


def _usage(job: _Job) -> dict:
    return {key: sum(call.usage.get(key, 0) for call in job.calls) for key in _USAGE_KEYS}


def _cost(job: _Job, settings: RashifalSettings) -> float | None:
    if not job.calls:
        return None
    usage = _usage(job)
    cost = estimate_cost_usd(job.calls[-1].model, usage)  # the API may answer with a dated id that is not in the table
    if cost is None:
        cost = estimate_cost_usd(job.model or settings.model, usage)
    if cost is not None and job.batched:
        cost = round(cost / 2, 6)  # Batches API: 50% of standard prices (retries of 1-3 pages go direct; close enough)
    return cost


def _publish(job: _Job, data: dict, report: dict, good: tuple[str, ...], settings: RashifalSettings, run_id: str,
             force: bool) -> PageOutcome:
    content = {code: _clean_page(data[code], job.brief, code) for code in good}
    dropped = [code for code in job.languages if code not in good]

    # A LANGUAGE MUST NEVER LOSE ITS READING, decided by the proprietor on 4 December 2026 after a
    # run where English failed its checks twice and vanished from the row.
    #
    # The mechanism: `merge` applies only when the stored brief_hash matches, so a forced
    # regeneration onto a NEW brief replaces the row with whatever passed. Two languages pass, the
    # third is simply absent, and its page quietly drops from a full reading to the engine's transit
    # facts - no error, no blank, just less. Nothing told anybody, because from the row's point of
    # view it had been rewritten successfully.
    #
    # THE KNOWN COST OF THIS FIX, stated so nobody rediscovers it as a bug: the carried text was
    # written for the PREVIOUS brief, so for one period that page's languages can describe slightly
    # different skies. That is the trade the proprietor chose, in his words - "transit-facts-only is
    # not acceptable for a page that had a reading" - and it is recorded in meta rather than hidden,
    # so the admin page and the failure e-mail can both say which languages are older than the rest.
    carried: dict[str, str] = {}
    if dropped:
        old_row = store.get_page(job.rashi, job.period) or {}
        old_content = (old_row.get("content") or {})
        for code in dropped:
            previous = old_content.get(code)
            if previous:
                content[code] = previous
                carried[code] = (old_row.get("brief_hash") or "")[:12] or "unknown"

    cost = _cost(job, settings)
    meta = {
        "requested_model": job.model or settings.model,
        "effort": settings.effort,
        "batch": job.batched,
        "run_id": run_id,
        "languages_written": list(good),
        "attempts": job.attempts,
        "usage": _usage(job),
        "cost_estimate_usd": cost,
        "cost_estimate_inr": None if cost is None else round(cost * get_settings().usd_inr, 2),
        "request_ids": [call.request_id for call in job.calls if call.request_id],
        "warnings": {code: report[code]["warnings"] for code in good if report[code]["warnings"]},
        "dropped_languages": {code: report[code]["blocking"] for code in dropped},
        # WHICH LANGUAGES ARE OLDER THAN THE REST, and the brief they were written for. Empty on an
        # ordinary page, which is why its absence is not evidence of anything.
        "carried_languages": carried,
        "words": {code: _word_count(content[code]) for code in good},
    }
    split = len(job.languages) < len(settings.languages) and not job.merge
    stored_languages = store.save_page(
        job.rashi, job.period, merge=job.merge or split,
        merge_run_id=run_id if (split and not job.subset) else None,
        period_start=job.window.start_date.isoformat(), period_end=job.window.end_date.isoformat(),
        generated_at=_utcnow().isoformat(timespec="seconds"), model=job.calls[-1].model,
        brief_hash=brief_hash(job.brief), content=content, brief=job.brief, meta=meta,
    )
    complete = set(settings.languages) <= set(stored_languages)
    # a single-language job that published its language did its work; page completeness is rashifal_check's business
    status = "generated" if complete or (len(job.languages) < len(settings.languages) and not dropped) else "partial"
    detail = f"dropped {dropped}: {report[dropped[0]]['blocking'][0]}" if dropped else ""
    if carried:
        # CARRYING IS NOT SUCCESS. Keeping the old text puts every language back in the row, so
        # `complete` is true again and the status would read "generated" - the page would look
        # rewritten when one language was not. A carry is always partial, and says what it kept.
        status = "partial"
        detail = (f"kept previous {','.join(sorted(carried))} after {len(dropped)} failed check(s); "
                  + detail)
    return PageOutcome(job.rashi, job.period, status, detail, good, job.attempts, cost)


def refresh(periods: list[str] | None = None, rashis: list[str] | None = None, *, force: bool = False,
            moment: dt.datetime | None = None, client=None, settings: RashifalSettings | None = None,
            workers: int = 3, use_lease: bool = True,
            only_languages: tuple[str, ...] | None = None) -> RefreshSummary:
    """Regenerate the pages that need it. Raises AINotConfigured (nothing generated) or RefreshBusy."""
    periods = list(periods or PERIOD_SLUGS)
    rashis = list(rashis or RASHI_SLUGS)
    # A DATED DAY IS GENERABLE, THE OTHER DATED PERIODS ARE NOT. A dated month or year is written by
    # hand and refresh() must never touch one - that is why this validated against PERIOD_SLUGS. A
    # dated DAY is different: it is this generator's own output, made a day early for the video feed
    # and copied onto the rolling "today" row at midnight, so the number of model calls a day does
    # not change. Everything downstream already handles it, because window_for returns that day's
    # window and the brief is built from the window rather than from the slug.
    for period in periods:
        if period not in PERIOD_SLUGS and not is_dated_day(period) and not is_dated_week(period):
            raise ValueError(f"unknown period {period!r}; use one of {PERIOD_SLUGS}, a date like "
                             f"2026-12-02, or a week like week-2026-12-07")
    for rashi in rashis:
        if rashi not in RASHI_SLUGS:
            raise ValueError(f"unknown rashi {rashi!r}; use one of {RASHI_SLUGS}")
    settings = settings or get_rashifal_settings()
    moment = to_ist(moment)

    holder = store.new_holder()
    if use_lease and not store.acquire_lease(LEASE_NAME, holder, LEASE_TTL_SECONDS):
        raise RefreshBusy(f"another refresh is running: {store.lease_info(LEASE_NAME)}")
    try:
        if only_languages and not settings.split_languages:
            raise ValueError("only_languages needs RASHIFAL_SPLIT_LANGUAGES=1: one call writes every language")
        jobs, skipped = plan(periods, rashis, moment, settings.languages, force, settings.split_languages,
                             only=only_languages)
        run_id = holder.rsplit(":", 1)[-1] + "-" + _utcnow().strftime("%Y%m%dT%H%M%S")
        summary = RefreshSummary(list(skipped), run_id=run_id, usage=dict.fromkeys(_USAGE_KEYS, 0))
        if not jobs:
            return summary
        clients = _Clients(settings, client)  # raises AINotConfigured before any AI work
        # WHAT EACH PAGE SAID BEFORE THIS RUN TOUCHED IT, read once and kept, so a language that
        # fails can be put back exactly as it was. See _restore_lost_languages.
        before = {(job.rashi, job.period): ((store.get_page(job.rashi, job.period) or {}).get("content") or {})
                  for job in jobs}

        def heartbeat():
            if use_lease:
                store.acquire_lease(LEASE_NAME, holder, LEASE_TTL_SECONDS)

        pending = jobs
        for attempt in range(1, settings.max_attempts + 1):
            last = attempt == settings.max_attempts
            retry = []
            for job, result in _run_round(clients, pending, settings, workers, heartbeat, summary):
                heartbeat()
                job.attempts = attempt
                if isinstance(result, AINotConfigured):
                    raise result  # bad key / unknown model: every other call would fail the same way
                if isinstance(result, AIError):
                    job.last_error = str(result)
                    log.warning("rashifal %s/%s attempt %d: %s", job.rashi, job.period, attempt, result)
                    if last:
                        summary.outcomes.append(PageOutcome(job.rashi, job.period, "failed",
                                                            f"{job.last_error}", (), attempt, _cost(job, settings)))
                    else:
                        retry.append(job)
                    continue
                job.calls.append(result)
                summary.calls += 1
                for key in _USAGE_KEYS:
                    summary.usage[key] += result.usage.get(key, 0)
                result.data = tidy_output(result.data, job.languages)
                report = check_output(result.data, job.languages, job.brief, job.facts)
                good = tuple(code for code in job.languages if not report[code]["blocking"])
                problems = [f"[{code}] {message}" for code in job.languages for message in report[code]["blocking"]]
                summary.rejections += [{"rashi": job.rashi, "period": job.period, "attempt": attempt, "language": code,
                                        "message": message} for code in job.languages for message in report[code]["blocking"]]
                if problems:
                    log.warning("rashifal %s/%s attempt %d rejected: %s", job.rashi, job.period, attempt, problems[:5])
                if not problems or (last and good):
                    outcome = _publish(job, result.data, report, good, settings, run_id, force)
                    log.info("rashifal %s/%s %s (%s, attempt %d)", job.rashi, job.period, outcome.status, ",".join(good), attempt)
                    summary.outcomes.append(outcome)
                elif last:
                    summary.outcomes.append(PageOutcome(job.rashi, job.period, "failed",
                                                        f"{problems[0]}", (), attempt, _cost(job, settings)))
                else:
                    job.feedback = problems
                    retry.append(job)
            pending = retry
            if not pending:
                break
        _restore_lost_languages(jobs, summary, settings, before)
        # ORDERED BY WHAT WAS ASKED FOR, and never fatal. This was built from PERIOD_SLUGS, so a
        # dated day - "2026-12-02", generated a day early for the video feed - had no entry and the
        # sort raised KeyError AFTER every model call had been made and paid for. A cosmetic sort
        # must not be able to throw away completed work, so the key falls back instead of raising.
        order = {(r, p): n for n, (p, r) in enumerate((p, r) for p in periods for r in RASHI_SLUGS)}
        summary.outcomes.sort(key=lambda outcome: order.get((outcome.rashi, outcome.period), len(order)))
        _tell_the_search_engines(summary)
        return summary
    finally:
        if use_lease:
            store.release_lease(LEASE_NAME, holder)


def _restore_lost_languages(jobs: list[_Job], summary: RefreshSummary, settings: RashifalSettings,
                            before: dict) -> None:
    """Put back any language this run lost. A language must NEVER lose its reading.

    WHY _publish's CARRY IS NOT ENOUGH, which a measurement on 4 December 2026 proved rather than
    argued. That carry works inside ONE job that wrote several languages. But split_languages
    defaults to TRUE, so each language is its own job - and a job that fails every attempt publishes
    nothing at all, never reaching _publish. Meanwhile a SIBLING job saves, and because the brief has
    moved on its save replaces the row rather than merging into it, which drops the language that
    failed. Hindi lost its monthly reading exactly this way while the outcome line claimed "previous
    content kept": the message was written for the un-split case and was simply false in the split one.

    So the truth is checked at the end, against the row, not asserted in the middle. Any configured
    language that the page HAD before this run and does not have now is written back, the page's
    outcome stops claiming to be a clean rewrite, and the carry is recorded where the e-mail reads it.

    The kept text was written for an earlier brief - the known cost of the proprietor's decision, the
    same one recorded in _publish - so it is named rather than quietly left to look current.
    """
    wanted = set(settings.languages)
    for rashi, period in sorted({(job.rashi, job.period) for job in jobs}):
        had = before.get((rashi, period)) or {}
        if not had:
            continue                      # a first generation has nothing to lose
        row = store.get_page(rashi, period) or {}
        now = row.get("content") or {}
        if not now:
            continue                      # nothing saved at all: the row still holds what it held
        lost = [code for code in wanted if code in had and code not in now]
        if not lost:
            # NOTHING WAS LOST - so here the old reassurance is TRUE, and it is said only after
            # being checked. "previous content kept" used to be printed by the failure path
            # regardless; the un-split case where the whole page fails and nothing is saved is
            # exactly the case it was written for and where it holds. A failed page whose row still
            # carries every language it had gets the sentence back, earned.
            if wanted <= set(now):
                for n, outcome in enumerate(summary.outcomes):
                    if (outcome.rashi, outcome.period) == (rashi, period) and outcome.status == "failed":
                        summary.outcomes[n] = PageOutcome(
                            rashi, period, outcome.status, f"{outcome.detail} - previous content kept",
                            outcome.languages, outcome.attempts, outcome.cost_usd)
            continue
        meta = dict(row.get("meta") or {})
        meta["carried_languages"] = {**(meta.get("carried_languages") or {}),
                                     **{code: "kept after every attempt failed" for code in lost}}
        try:
            store.save_page(
                rashi, period, merge=True,
                period_start=row["period_start"], period_end=row["period_end"],
                generated_at=row["generated_at"], model=row["model"],
                brief_hash=row["brief_hash"], content={code: had[code] for code in lost},
                brief=row.get("brief") or {}, meta=meta)
        except Exception:  # noqa: BLE001 - a restore that fails must not lose the languages that worked
            log.exception("restoring %s for %s/%s failed", lost, rashi, period)
            continue
        log.warning("rashifal %s/%s kept its previous %s after every attempt failed",
                    rashi, period, ",".join(lost))
        for n, outcome in enumerate(summary.outcomes):
            if outcome.rashi == rashi and outcome.period == period and outcome.status == "failed":
                summary.outcomes[n] = PageOutcome(
                    rashi, period, "partial",
                    f"kept previous {','.join(sorted(lost))}; {outcome.detail}",
                    outcome.languages, outcome.attempts, outcome.cost_usd)


def _tell_the_search_engines(summary) -> None:
    """IndexNow for the periods this run actually rewrote - the pages whose URLs did not change but whose
    content did, which is the case the protocol exists for.

    BEST EFFORT, AND NEVER THE RUN'S PROBLEM. A refresh must not fail because Bing is slow or unreachable,
    so anything that goes wrong here is logged and swallowed. Only periods with a published page are
    submitted: asking an engine to re-crawl a page we did not change wastes its quota and ours.
    """
    try:
        from app.web import indexnow

        if not indexnow.KEY:
            return
        # A FEED-ONLY PERIOD HAS NO URL, so there is nothing to ask anybody to re-crawl: no route,
        # no page, no sitemap entry. Submitting one raised KeyError inside this try, which swallowed
        # it and logged a warning for a page that does not exist - and it happened TWICE, once for
        # the dated day and again for the dated week, because the first fix named a shape instead of
        # asking the question. is_feed_only is that question.
        periods = sorted({outcome.period for outcome in summary.outcomes
                          if outcome.status in ("generated", "partial")
                          and not is_feed_only(outcome.period)})
        for period in periods:
            indexnow.submit_rashifal_window(period)
    except Exception:  # noqa: BLE001
        log.warning("indexnow submission after the refresh did not go through", exc_info=True)


#: What filled a rolling row, recorded in its meta so a divergence is findable rather than guessed at.
FILLED_COPIED = "copied"
FILLED_REGENERATED = "regenerated"


def promote_dated_week(monday: dt.date | None = None, *, rashis: list[str] | None = None,
                       settings: RashifalSettings | None = None, client=None,
                       use_lease: bool = True) -> dict:
    """Monday 00:05: fill the rolling "weekly" row from the dated week generated on Sunday.

    THE SAME MECHANISM AS THE DAILY ONE, through the same code, because the interesting parts - the
    fallback when the dated row is missing, recording whether it was copied or regenerated, and the
    alert that follows a regeneration - must not exist twice and drift apart.

    `monday` defaults to the Monday of the week containing today, which is what the rolling weekly
    window covers; on any other weekday this is a no-op in practice, because the rolling row already
    covers that week and the dated row for it has been consumed.
    """
    monday = monday or _this_monday()
    return _promote(dated_key=f"week-{monday.isoformat()}", rolling="weekly",
                    inside=monday, rashis=rashis, settings=settings, client=client,
                    use_lease=use_lease)


def _this_monday(day: dt.date | None = None) -> dt.date:
    day = day or to_ist(None).date()
    return day - dt.timedelta(days=day.weekday())


def promote_dated_day(day: dt.date | None = None, *, rashis: list[str] | None = None,
                      settings: RashifalSettings | None = None, client=None,
                      use_lease: bool = True) -> dict:
    """Fill the rolling "today" row for `day` FROM the dated row for that date. Copy, not rewrite.

    WHY A COPY AND NOT A REGENERATION. A reel for D is made on the afternoon of D-1 from the dated
    row. If the site then generated its own text at midnight, the video and the page would say
    different things about the same day to the same person - and the site would have paid a second
    time to disagree with itself. Copying also keeps model calls per day unchanged: the same
    thirty-six, made earlier.

    THE FALLBACK IS A REGENERATION, and it is recorded. If the dated row is missing or short of a
    language, this generates the rolling row the ordinary way rather than leaving the site with
    yesterday's reading - a blank or stale page is worse than a page that disagrees with a video.
    But the disagreement must not be silent, so `meta["filled_from"]` says which happened, and
    app/admin/alerts.py raises it when it was a regeneration.

    first_published_at IS LEFT ALONE, with no special handling needed: save_page already keeps the
    existing row's value and only uses `generated_at` for a row that did not exist. A copied page is
    not newly published, and the sitemap should not claim it is.

    Returns {"copied": [...], "regenerated": [...], "failed": [...], "day": "..."} - rashi names.
    """
    day = day or to_ist(None).date()
    return _promote(dated_key=day.isoformat(), rolling="today", inside=day, rashis=rashis,
                    settings=settings, client=client, use_lease=use_lease)


def _promote(*, dated_key: str, rolling: str, inside: dt.date, rashis: list[str] | None,
             settings: RashifalSettings | None, client, use_lease: bool) -> dict:
    """Copy `dated_key` onto the rolling `rolling` row, regenerating only what has no usable row.

    `inside` is a date inside the rolling window, so window_for returns the window the live row must
    carry - today's day for "today", the week containing it for "weekly".
    """
    settings = settings or get_rashifal_settings()
    rashis = list(rashis or RASHI_SLUGS)
    key = dated_key
    wanted = set(settings.languages)
    window = window_for(rolling, _midnight_ist(inside))

    out: dict = {"day": key, "copied": [], "regenerated": [], "failed": []}
    short: list[str] = []
    for rashi in rashis:
        dated = store.get_page(rashi, key)
        if not dated or not wanted.issubset(set(dated.get("languages") or ())):
            short.append(rashi)
            continue
        try:
            store.save_page(
                rashi, rolling,
                period_start=window.start_date.isoformat(), period_end=window.end_date.isoformat(),
                generated_at=dated["generated_at"], model=dated["model"],
                brief_hash=dated["brief_hash"], content=dated["content"], brief=dated["brief"],
                meta={**(dated.get("meta") or {}), "filled_from": FILLED_COPIED,
                      "filled_from_period": key})
            out["copied"].append(rashi)
        except Exception:                      # noqa: BLE001 - one rashi must not stop the rest
            log.exception("promoting %s/%s failed", rashi, key)
            short.append(rashi)

    if short:
        # The ordinary path, for whatever had no usable dated row.
        try:
            summary = refresh(periods=[rolling], rashis=short, client=client, settings=settings,
                              use_lease=use_lease)
        except Exception:                      # noqa: BLE001
            log.exception("regenerating %s for %s failed", short, key)
            out["failed"].extend(short)
        else:
            for rashi in short:
                if store.get_page(rashi, rolling):
                    store.note_meta(rashi, rolling, filled_from=FILLED_REGENERATED,
                                    filled_from_period=key)
                    out["regenerated"].append(rashi)
                else:
                    out["failed"].append(rashi)
            if not summary.ok:
                log.warning("promotion regenerated %s with failures for %s", short, key)
    log.info("promote %s: %d copied, %d regenerated, %d failed", key,
             len(out["copied"]), len(out["regenerated"]), len(out["failed"]))
    return out


def _midnight_ist(day: dt.date) -> dt.datetime:
    """A moment inside `day` in IST, so window_for("today") returns that day's window."""
    return dt.datetime.combine(day, dt.time(0, 30), tzinfo=IST)
