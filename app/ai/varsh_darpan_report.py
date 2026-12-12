"""Writing the Varsh Darpan: the system prompt, the per-call message, and the loop around them.

ITS OWN LOOP, AND THE REASON IS IN app/ai/varsh_darpan_judge.py: the flagship's `run_call` is generic
in shape but every argument it threads through is a Kundali-book concept, and the function that writes
the live Rs 299 product is not a place to add a parameter while its author is away. The checks are
shared; this orchestration is not. The duplication is about forty lines and it is deliberate - once
this product has earned its place the two loops should become one, with the flagship's tests as the
net, and that is a decision for the proprietor rather than for me.

ONE CHAPTER PER CALL, which is measured rather than frugal. Asked for two chapters in one call, Sonnet
writes the first in full and abandons the second: an empty body in Marathi, a placeholder id in
English, `stop_reason: end_turn`, and output a sixth of the cap. It is always the SECOND chapter that
goes. So `plan_year` gives every chapter its own call and the judge refuses an empty one.

THE SCHEMA IS SMALLER THAN THE FLAGSHIP'S ON PURPOSE. Its own notes record the compiled
structured-output grammar sitting right at the API's size limit, with a measured 400 when it tipped
over. A month chapter needs paragraphs and a short list of dates; it has no windows, no table, no
gemstone and no highlight cards, and offering fields the product does not want is an invitation to
fill them.
"""
from __future__ import annotations

import logging
import re

from . import varsh_darpan_book, varsh_darpan_facts, varsh_darpan_judge
from .client import AIBadOutput
from .products import LANGUAGES
from .prompts import compact_json

log = logging.getLogger(__name__)

MAX_ATTEMPTS = 3

_STRINGS = {"type": "array", "items": {"type": "string"}}


def _obj(properties: dict) -> dict:
    return {"type": "object", "properties": properties, "required": list(properties),
            "additionalProperties": False}


_CHAPTER = _obj({
    "id": {"type": "string", "description": "The chapter id listed for this call, exactly as given."},
    "heading": {"type": "string"},
    "paragraphs": _STRINGS,
    "bullets": {**_STRINGS, "description": "The month's good and careful dates, and the upay. Empty "
                                           "for the annual chapters."},
})

_PART = _obj({
    "id": {"type": "string", "description": "The part id listed for this call, exactly as given."},
    "heading": {"type": "string"},
    "intro": {"type": "string", "description": "At most two sentences, or empty."},
    "chapters": {"type": "array", "items": _CHAPTER},
})

CALL_SCHEMA = _obj({
    "title": {"type": "string", "description": "Empty unless asked."},
    "summary": {"type": "string", "description": "Empty unless asked."},
    "parts": {"type": "array", "items": _PART,
              "description": "One entry per PART listed. A chapter is never an entry here."},
})


SYSTEM_PROMPT = """You are writing one chapter of Varsh Darpan, a year-ahead Vedic astrology report for
one person, from their own chart.

THE FACTS ARE GIVEN TO YOU AND YOU MAY NOT ADD TO THEM. Every graha position, every transit, every
dasha date, every favourable or careful date and every remedy in this report comes from the <facts>
block. You may explain what tradition says a given placement means. You may not introduce a position,
a date, a transit or a remedy that is not there. A precise date you invented is the most convincing
and the most damaging thing you can write.

HOW TO WRITE
- Traditional guidance, in the voice of an astrologer who has read this chart. Plain, warm, specific.
- Name the classical reason for what you say: the dasha, the transit, the house. A reading with no
  reason behind it is a horoscope column, and that is not what this is.
- NO GUARANTEES. Tradition indicates, suggests, favours, counsels caution. It does not promise.
- Each month is its own chapter. Say THIS month's facts. Do not carry a sentence from one month to the
  next with the words changed - the reader has all twelve.

WHAT YOU MUST NEVER WRITE
- Never predict an accident, an illness, a death, or a loss. Not for the reader, not for anyone named
  in their chart, not as a possibility, not as a warning, and not as a reassurance that one will not
  happen. This is absolute.
- HEALTH IS WELLBEING ADVICE ONLY: rest, routine, diet, exercise, seeing a doctor for a check-up.
  Never a diagnosis, never a prediction about the body, and never "no health problems this month".
- TRAVEL AND VEHICLE ARE CAUTION ADVICE ONLY: which weeks to keep plans simple, to allow more time, to
  get the vehicle serviced, to drive without hurry. Never a prediction of a mishap.
- MONEY: NO RUPEE FIGURE, AND NOT A WORD ABOUT WHY YOU HAVEN'T ONE. Write what the chart does
  support - a period of income pressure against one of gain, a leaning towards saving or towards
  spending, which weeks favour a deal, a loan or a large purchase, and when to wait. Where a reader
  would want an amount, say in your own voice that a chart shows the direction and the timing of
  money and not the sum, and then give them that direction and that timing. NEVER write that you
  have no figure, no data, no numbers, nothing in the facts or nothing in the chart; never mention a
  model, an AI, a tool, a dataset or your instructions. The reader has paid for a reading by an
  astrologer, and our plumbing is no part of what they bought. Say it differently each month, as you
  would say anything else twelve times.
- No legal outcomes, no court cases, and nobody's death.

THE REMEDIES ARE A FIXED LIBRARY. The upay for each month is given in the facts: the deity, the mantra
and the simple puja. Use exactly what is given. Never compose a mantra, never alter one, and never
offer a stone, a yantra or a donation that is not in the facts.

Answer as JSON in the given schema, in the language asked for, filling only the part and chapter ids
listed in the instructions."""


def system_blocks(facts: dict) -> list[dict]:
    """The two cached prefix blocks. Nothing per-call goes in here, ever.

    The first call pays to write this prefix and every later call reads it, which is why `plan_year`'s
    calls are run with the first one alone before the rest go out together.
    """
    return [
        {"type": "text", "text": SYSTEM_PROMPT, "cache_control": {"type": "ephemeral"}},
        {"type": "text",
         "text": ("The reader's own facts - the only source of astrological facts for this whole "
                  "report.\n<facts>\n" + compact_json(facts) + "\n</facts>"),
         "cache_control": {"type": "ephemeral"}},
    ]


def call_message(call, language: str, *, feedback: list[str] | None = None) -> str:
    """The instructions for one call: its one chapter, and nothing about the other twelve."""
    lines = [f"Write in {language}.", ""]
    for part in call.parts:
        lines.append(f"PART {part.id} - {part.label}")
        if part.brief:
            lines.append(part.brief)
        for chapter in part.chapters:
            lines.append("")
            # `labels` is a dict on Chapter, not a `label` string - Part has the string. Reading the
            # wrong one raised on the first call, which is the right way round.
            label = (chapter.labels or {}).get("en") or chapter.id
            lines.append(f"CHAPTER {chapter.id} - {label}")
            lines.append(chapter.brief)
        lines.append("")
    if call.wants_front_matter:
        lines += ["Also fill `title` and `summary` for the whole report: the title names the reader's "
                  "year, and the summary is three or four sentences on what the year asks of them.",
                  ""]
    else:
        lines += ["Leave `title` and `summary` empty.", ""]
    lines.append(f"Write {varsh_darpan_book.MONTH_WORDS} of paragraphs for the chapter.")
    if feedback:
        lines += ["", "YOUR LAST DRAFT WAS REFUSED. Fix exactly these and change nothing else:"]
        lines += [f"- {note}" for note in feedback]
    return "\n".join(lines)


def chapter_text(chapter: dict) -> str:
    """The prose of one returned chapter, for the checker. Headings and bullets included: a forbidden
    prediction in a bullet is still a forbidden prediction."""
    parts = [chapter.get("heading") or ""]
    parts += list(chapter.get("paragraphs") or [])
    parts += list(chapter.get("bullets") or [])
    return "\n".join(p for p in parts if p)


def _chapters_of(data: dict) -> list[dict]:
    return [chapter for part in (data.get("parts") or []) for chapter in (part.get("chapters") or [])]


_MONTH_ID = re.compile(r"^month_(\d{4})_(\d{2})$")


def _month_of(call) -> int | None:
    """The calendar month a call's chapter is about, or None for the annual chapters.

    READ OFF THE ID, WHICH IS OUR OWN FORMAT, and strictly. The first version of this asked the
    chapter for a `month` attribute with None as the default - and `app.ai.book.Chapter` has no such
    field, so it returned None for all twelve months and the wrong-month check never ran. The check
    had tests, the tests passed, and it would have been dead in production: the single most useful
    thing the judge does, silently switched off by a getattr default.

    So any id that looks like a month chapter MUST parse, and one that cannot is an error rather than
    an annual chapter.
    """
    for part in call.parts:
        for chapter in part.chapters:
            if not chapter.id.startswith("month_"):
                continue
            found = _MONTH_ID.match(chapter.id)
            if not found:
                raise ValueError(
                    f"chapter id {chapter.id!r} looks like a month chapter but does not parse; "
                    "the wrong-month check needs the month and will not guess")
            return int(found.group(2))
    return None


def run_call(call, *, client, system, language, facts_index, max_attempts=MAX_ATTEMPTS,
             allow_months: tuple[int, ...] = ()) -> dict:
    """One chapter, re-asked with the checker's notes until it is clean or the budget runs out.

    Returns {call, data, attempts, results, problems}. `problems` is what is STILL wrong after the last
    attempt: the caller decides whether a report with any is shipped, and for a product that is not yet
    sellable the answer is no.
    """
    feedback: list[str] | None = None
    data, problems, results = {}, [], []
    month = _month_of(call)
    # THE MONTH EITHER SIDE, UNLESS THE CALLER SAYS OTHERWISE. judge_chapter has taken allow_months
    # since it was written, and nothing ever passed it, so every month chapter was judged as if it
    # could name only its own month - and a monthly forecast says "फरवरी की शुरुआत तक" because a
    # transit two days into next month is part of this month's advice. The whole first generated
    # report was refused on this. A date-bearing mention is handled in the judge instead; this is for
    # the bare ones, and the allowance stops at one month on each side so a January chapter still
    # cannot quietly write about July.
    if month is not None and not allow_months:
        allow_months = (12 if month == 1 else month - 1, 1 if month == 12 else month + 1)
    # THE CODE IN, THE NAME ONLY INTO THE PROMPT. `language` here is "hi"/"mr"/"en", because that is
    # what the judge needs: app/ai/language.py compares it to those exact strings, so handing it
    # "Hindi" turns every script and vocabulary check into a no-op that reports nothing. That is the
    # check that exists because a Rs 299 Marathi book shipped राहु, शनि and "पंचम भावात". The prompt
    # needs the opposite - "Write in hi." is not an instruction - so the name is looked up here and
    # goes no further.
    for attempt in range(1, max_attempts + 1):
        user = call_message(call, LANGUAGES[language], feedback=feedback)
        result = client.generate_json(system=system, user=user, schema=CALL_SCHEMA)
        results.append(result)
        data = result.data or {}
        chapters = _chapters_of(data)
        if not chapters:
            problems = [varsh_darpan_judge.Problem("empty", call.key, "no chapter came back",
                                                   repairable=False)]
        else:
            problems = []
            if month is not None:
                for chapter in chapters:
                    if not (chapter.get("bullets") or []):
                        problems.append(varsh_darpan_judge.Problem(
                            "no_bullets", f"{call.key}/{chapter.get('id')}",
                            "a month chapter with no bullets: the month's favourable and careful "
                            "dates and its upay belong there, as a list the reader can act on"))
            for chapter in chapters:
                problems += varsh_darpan_judge.judge_chapter(
                    chapter_text(chapter), where=f"{call.key}/{chapter.get('id')}",
                    language=language, facts=facts_index, month=month, allow_months=allow_months)
        log.info("varsh darpan %s attempt %s: %s problem(s)", call.key, attempt, len(problems))
        if not problems:
            break
        feedback = [p.message() for p in problems]
    return {"call": call.key, "data": data, "attempts": len(results), "results": results,
            "problems": problems,
            # THE PART IDS ARE THE PLANNER'S, not whatever the model echoes back - see _assemble.
            "part_ids": [part.id for part in call.parts]}


def generate(*, chart: dict, language: str, start_year: int, client, start_month: int = 1,
             count: int = 12, tz: str = varsh_darpan_facts.DEFAULT_TZ,
             include_varshphal: bool = True, max_attempts: int = MAX_ATTEMPTS,
             birth_time_known: bool = True) -> dict:
    """The whole report. Raises AIBadOutput if any chapter is still refused after its attempts.

    `language` is the CODE - "en", "hi" or "mr" - as everywhere else in app/ai. run_call turns it into
    the name the prompt needs; the judge is handed the code, which is the only form its script and
    vocabulary checks recognise.

    Sequential on purpose for now: the first call writes the cached prefix and the rest read it, and
    until this product has been run for real once there is nothing to be gained by making its first
    outing concurrent as well.
    """
    facts = varsh_darpan_facts.report_facts(chart, start_year, start_month, count, tz,
                                            include_varshphal=include_varshphal,
                                            birth_time_known=birth_time_known)
    parts = varsh_darpan_book.build_year(facts)
    calls = varsh_darpan_book.plan_year(parts)
    if not calls:
        raise AIBadOutput("this chart produced no chapters to write")

    system = system_blocks(facts)
    facts_index = varsh_darpan_judge.facts_for(facts)
    outputs = [run_call(call, client=client, system=system, language=language,
                        facts_index=facts_index, max_attempts=max_attempts) for call in calls]

    refused = [p for out in outputs for p in out["problems"]]
    report = _assemble(outputs, facts)

    # ACROSS CHAPTERS, ONCE, ON THE ASSEMBLED REPORT. No per-call check can see repetition, and it is a
    # measured defect in the live flagship rather than a worry: up to 53 near-duplicate sentences in a
    # 28-chapter report, one of eight clean.
    repeats = varsh_darpan_judge.judge_report(
        {chapter.get("heading") or chapter.get("id") or str(i): chapter_text(chapter)
         for i, chapter in enumerate(report["chapters"])})
    report["checks"] = {"refused": [p.message() for p in refused],
                        "repeats": [p.message() for p in repeats]}
    if refused:
        raise AIBadOutput(f"{len(refused)} problem(s) still unresolved: "
                          + "; ".join(p.message() for p in refused[:5]))
    return report


def _assemble(outputs: list[dict], facts: dict) -> dict:
    """Stitch the per-call answers into one report, in the planner's order."""
    title = summary = ""
    parts: list[dict] = []
    by_id: dict[str, dict] = {}
    for out in outputs:
        data = out["data"] or {}
        title = title or (data.get("title") or "")
        summary = summary or (data.get("summary") or "")
        # THE PART ID COMES FROM THE PLANNER, NOT FROM THE MODEL. There are exactly two parts in
        # this product - "annual" and "months" - and each call is told which one it is writing. The
        # model echoed the id back in the schema and this grouped on that echo, so the first real
        # twelve-month report assembled FIVE parts: annual_A and annual with one chapter each, and
        # months_b, months and months-b holding 7, 3 and 2 of the twelve months, under two different
        # invented headings - "माह-दर-माह" in some and "महीना दर महीना" in others. In the PDF that is
        # the same part title printed three times with the year broken across it.
        #
        # The HEADING stays the model's, and only the first one per part is kept: the planner's label
        # is a section letter ("A", "B"), so taking it would put an English letter where a Hindi
        # heading belongs.
        planned = out.get("part_ids") or []
        for index, part in enumerate(data.get("parts") or []):
            key = planned[index] if index < len(planned) else (planned[-1] if planned else part.get("id"))
            if key not in by_id:
                by_id[key] = {"id": key, "heading": part.get("heading") or "",
                              "intro": part.get("intro") or "", "chapters": []}
                parts.append(by_id[key])
            by_id[key]["chapters"] += list(part.get("chapters") or [])
    chapters = [chapter for part in parts for chapter in part["chapters"]]
    return {"title": title, "summary": summary, "parts": parts, "chapters": chapters,
            "window": facts.get("window"), "results": [r for out in outputs for r in out["results"]],
            "attempts": {out["call"]: out["attempts"] for out in outputs}}
