"""Paid report generator: engine data -> Claude (interpret only) -> checked, structured report JSON.

Flow: compute engine data with a pinned `as_of` -> build prompt -> call the model -> check structure,
safety and facts -> regenerate with the checker's feedback if needed -> on the last attempt remove
any paragraph that still fails -> cache on disk. The report carries the engine data alongside the AI
text so the PDF draws charts and tables from the engine, never from AI prose.
"""

import copy
import datetime as dt
import hashlib
import json
import logging
import os
import re
from dataclasses import dataclass

from app import engine

from . import book_report, engine_facts
from app.jobs import slots
from .client import AIBadOutput, ClaudeClient, GenerationBusy, LLMClient
from .compact import Names, compact_chart, lordships, mangal_for_model
from .config import estimate_cost_usd, get_settings
from .language import fix_language
from .products import LANGUAGES, PRODUCTS, Product
from .prompts import DISCLAIMERS, NUMEROLOGY_DISCLAIMERS, SYSTEM_PROMPT, build_user_prompt
from .safety import screen_text
from .schema import report_schema, structure_problems
from .validator import REDACT_KINDS, allow_range, check_text, collect_facts

log = logging.getLogger(__name__)

NO_REGENERATION_KINDS = {"wording"}  # e.g. dosha "cancelled" vs "mitigated": reported in meta.checks.warnings
CACHE_VERSION = 6  # bump when the prompt or report shape changes, so old cached reports are not reused
# Both Kundali tiers are written part by part (app/ai/book_report.py); `product.tier` picks the
# scope. Everything else - facts, checks, safety, the report envelope - is shared.
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

_FALLBACK_TEXT = {
    "en": ("Your {name}", "A personal reading of your chart, based on exact Swiss Ephemeris positions."),
    "hi": ("आपकी {name}", "आपकी कुंडली का व्यक्तिगत विवेचन, स्विस एफेमेरिस की सटीक ग्रह स्थितियों पर आधारित।"),
    "mr": ("तुमचा {name}", "तुमच्या कुंडलीचे वैयक्तिक विवेचन, स्विस एफेमेरिसच्या अचूक ग्रहस्थितींवर आधारित."),
}


@dataclass(frozen=True)
class Birth:
    """One person's resolved birth details (the API resolves `city` to lat/lon/timezone first)."""

    date: dt.date
    time: dt.time
    lat: float
    lon: float
    timezone: str | None = None
    city: str | None = None

    def key(self) -> dict:
        return {"date": self.date.isoformat(), "time": self.time.isoformat(timespec="seconds"),
                "lat": round(self.lat, 4), "lon": round(self.lon, 4), "tz": self.timezone or ""}


# ---- engine data ---------------------------------------------------------------------------------


def today_ist() -> dt.date:
    return dt.datetime.now(IST).date()


def _as_of_moment(as_of: dt.date) -> dt.datetime:
    return dt.datetime.combine(as_of, dt.time(12, 0), tzinfo=IST)


def _chart(birth: Birth, as_of: dt.date) -> dict:
    chart = engine.compute_chart(birth.date, birth.time, birth.lat, birth.lon, birth.timezone,
                                 as_of=_as_of_moment(as_of))
    if birth.city:
        chart["input"]["city"] = birth.city
    return chart


def _slim_chart(chart: dict) -> dict:
    """Raw-JSON mode, pair prompts: drop the 120-year dasha table (not needed for matching; halves the input)."""
    slim = copy.deepcopy(chart)
    slim["dasha"].pop("mahadashas", None)
    return slim


def _raw_for_model(chart: dict) -> dict:
    """Raw-JSON mode: the engine chart as is, except that the Mangal dosha block uses the model-facing wording
    ("softens", not the engine's "ineffective" / "cancel" - the dosha stays present)."""
    shown = copy.deepcopy(chart)
    shown["mangal_dosha"] = mangal_for_model(chart["mangal_dosha"])
    return shown


def _compact_prompt(product: Product, full: dict, as_of: dt.date, language: str | None = None) -> dict:
    """What the model reads when REPORT_COMPACT_DATA=1: the same facts as `full`, about a third of the tokens.

    `language` reaches `Names` and nothing else: it decides whether the glossary spells the grahas and signs
    the Marathi way or the Hindi way the engine stores. See compact.Names."""
    names, today = Names(language), as_of.isoformat()
    if product.kind == "pair":
        matching = copy.deepcopy(full["matching"])
        for who in ("boy", "girl"):
            matching["mangal_dosha"][who] = mangal_for_model(full["matching"]["mangal_dosha"][who])
        prompt = {"as_of": today,
                  "boy_chart": compact_chart(full["boy_chart"], names, today, antardasha_mahadashas=None),
                  "girl_chart": compact_chart(full["girl_chart"], names, today, antardasha_mahadashas=None),
                  "matching": matching}
    else:
        prompt = {"as_of": today, "chart": compact_chart(full["chart"], names, today)}
    # THE YEAR GOES INTO THE COMPACT PROMPT TOO, which is the only prompt that runs in production:
    # REPORT_COMPACT_DATA defaults to ON, and this function returns before build_data's own tail. The
    # first version of the year facts was added after that early return and was therefore dead code -
    # the writer would have been asked for twelve months of dates with no dates in front of it, which
    # is the one thing this product must never do.
    if product.year and full.get("year"):
        prompt["year"] = full["year"]
    prompt["names"] = names.glossary()
    return prompt


def as_of_for(product_slug: str, when: dt.date) -> dt.date:
    """The date a report is ABOUT, given the date it was bought. One place, because two disagreed.

    For everything that reads a life, these are the same date. For a year-scoped product they are not:
    Varsh Darpan 2027 bought on 10 December 2026 is still about 2027, so it is cast as of 1 January of
    its year - see the long note in `_generate_report`.

    THIS EXISTS BECAUSE SPLITTING IT BROKE FULFILMENT. The normalisation first lived inside
    `_generate_report` alone, where it was invisible to app/payments/service.py - which computes and
    STORES `report_id` from the purchase date when the order is created. So the order pointed at one
    id and the generator saved the report under another: the customer would have paid, and their order
    page would have gone looking for a report that does not exist. Both callers now ask this.
    """
    product = PRODUCTS.get(product_slug)
    return dt.date(product.year, 1, 1) if product is not None and product.year else when


def build_data(product: Product, births: list[Birth], as_of: dt.date, language: str | None = None,
               facts: dict | None = None) -> tuple[dict, dict]:
    """(engine data for the PDF / API response, data shown to the model) for the three flat-section
    products. The flagship Kundali book takes a different path entirely - see app/ai/book_report.py.

    The fact validator always works from the first (a superset of the second), so both prompt encodings
    are checked against the same engine facts."""
    if product.kind == "numerology":
        # NO CHART AT ALL. This product is arithmetic over a name and a date, and `facts` was
        # computed by the caller with the same module the free calculator uses - so the report and
        # the page cannot disagree about somebody's mulank. The model gets exactly these numbers and
        # is told elsewhere never to work out another.
        full = {"numerology": facts or {}}
        return full, full
    if product.kind == "pair":
        boy, girl = (_chart(birth, as_of) for birth in births)
        full = {"boy_chart": boy, "girl_chart": girl, "matching": engine.match_charts(boy, girl)}
    else:
        chart = _chart(births[0], as_of)
        full = {"chart": chart, "lordships": lordships(chart)}
        if product.year:
            # THE YEAR'S OWN FACTS, or the writer invents them. A natal chart plus a brief saying
            # "month by month" is an invitation to make up twelve months of transits, and the
            # validator could not catch a date that was never in the data because there would be no
            # data to check it against. These are the same windows the free timeline page is built
            # from. Computed HERE, above the compact-data branch, because that branch returns.
            full["year"] = _year_facts(chart, product.year)
    if get_settings().compact_data:
        return full, _compact_prompt(product, full, as_of, language)
    if product.kind == "pair":
        matching = copy.deepcopy(full["matching"])
        for who in ("boy", "girl"):
            matching["mangal_dosha"][who] = mangal_for_model(full["matching"]["mangal_dosha"][who])
        return full, {"boy_chart": _raw_for_model(_slim_chart(full["boy_chart"])), "girl_chart": _raw_for_model(_slim_chart(full["girl_chart"])),
                      "matching": matching, "boy_lordships": lordships(full["boy_chart"]), "girl_lordships": lordships(full["girl_chart"])}
    return full, {**full, "chart": _raw_for_model(full["chart"])}


def _year_facts(chart: dict, year: int) -> dict:
    """The twelve windows of one calendar year, as the writer reads them.

    `timeline_windows`' `current_year` is a rolling twelve months from `as_of`, and the chart was cast
    as of 1 January of this year - so `current_year` IS this year, in twelve windows with their dates
    already formatted in all three languages. `years` is deliberately not used: it starts at the year
    AFTER the rolling window, so for a 2027 report it begins at 2028.
    """
    from app.engine.timeline import timeline_windows

    windows = timeline_windows(chart, as_of=_as_of_moment(dt.date(year, 1, 1)))
    months = [dict(month) for month in windows["current_year"]]

    # THE DATE THE LABEL SHOWS, which is not the date the window stores.
    #
    # A window runs [start, end) - "3 Mar to 1 Apr" exclusive - and its printed label says "3 - 31 Mar
    # 2027", the INCLUSIVE last day, because that is what a reader means by a window ending. The brief
    # tells the writer to head each subsection with that label. `collect_facts` then indexed `end` and
    # not 31 March, so the model copied the label it was told to copy and the validator called the
    # label's own date invented - thirty of them in one real generation, enough on its own to burn both
    # attempts and fail a paid order. The instruction and the check were contradicting each other.
    #
    # Carried as a field rather than taught to the validator as a format: the inclusive end is a fact
    # about the window, and a writer who wants to say "until 31 March" should be able to read it.
    for month in months:
        try:
            month["end_inclusive"] = (dt.date.fromisoformat(str(month["end"]))
                                      - dt.timedelta(days=1)).isoformat()
        except (KeyError, TypeError, ValueError):
            pass
    # `count` IS THE WINDOW COUNT, carried as its own field rather than left for the model to infer
    # from the length of a list. The brief points at it and `schema.structure_problems` counts the
    # same thing, so the instruction and the check cannot disagree.
    return {"year": year, "count": len(months),
            "start": months[0]["start"] if months else f"{year}-01-01",
            "end": months[-1]["end"] if months else f"{year + 1}-01-01",
            "windows": months}


# ---- tidying -------------------------------------------------------------------------------------

_RE_MARKUP = re.compile(r"</?[a-zA-Z][a-zA-Z0-9]*(?:\s[^<>]*)?>|\*\*|__|^#{1,6}\s+", re.MULTILINE)


def strip_markup(node, language: str | None = None, fixes: dict[str, int] | None = None):
    """The contract is plain text. A live run ended a summary with a stray "</p>", so HTML tags and markdown
    emphasis / heading marks are removed from every AI-written string before checking and saving.

    With a `language`, the misspellings that have exactly one right answer are corrected here as well
    (language.fix_spelling) - one pass over every AI-written string, before any check looks at it, so the flat
    report and the book cannot come to different conclusions about the same word. `fixes` counts what changed.
    """
    if isinstance(node, str):
        text = _RE_MARKUP.sub("", node).strip()
        if language:
            text, changed = fix_language(text, language)
            if fixes is not None:
                for key, count in changed.items():
                    fixes[key] = fixes.get(key, 0) + count
        return text
    if isinstance(node, list):
        return [strip_markup(item, language, fixes) for item in node]
    if isinstance(node, dict):
        return {key: (value if key in ("id", "type") else strip_markup(value, language, fixes))
                for key, value in node.items()}
    return node


class Tidy:
    """`strip_markup` bound to ONE report's language, carrying that report's tally of corrections.

    A callable object rather than a module-level counter because six part calls of one book run concurrently
    and a server runs several orders at once: a shared dict would credit one customer's corrections to
    another's report, which is the kind of number that is worse than no number.
    """

    def __init__(self, language: str | None = None):
        self.language, self.fixes = language, {}

    def __call__(self, node):
        return strip_markup(node, self.language, self.fixes)


# ---- checking and redaction ----------------------------------------------------------------------


def _text_slots(content: dict):
    """Yield (location, container, key_or_index, text) for every AI-written string."""
    yield "title", content, "title", content.get("title", "")
    yield "summary", content, "summary", content.get("summary", "")
    for section in content.get("sections", []):
        where = f"section {section.get('id')}"
        yield f"{where} heading", section, "heading", section.get("heading", "")
        for i, text in enumerate(section.get("paragraphs", [])):
            yield f"{where} paragraph {i + 1}", section["paragraphs"], i, text
        for i, text in enumerate(section.get("bullets", [])):
            yield f"{where} bullet {i + 1}", section["bullets"], i, text
        for n, sub in enumerate(section.get("subsections", []), 1):
            yield f"{where} subsection {n} heading", sub, "heading", sub.get("heading", "")
            for i, text in enumerate(sub.get("paragraphs", [])):
                yield f"{where} subsection {n} paragraph {i + 1}", sub["paragraphs"], i, text
        table = section.get("table")
        if table:
            # a bad header drops the whole table (removing one column would misalign the rows)
            yield f"{where} table header", section, "table", " | ".join(table.get("columns", []))
            for r, row in enumerate(table.get("rows", [])):
                yield f"{where} table row {r + 1}", table["rows"], r, " | ".join(row)
    for n, remedy in enumerate(content.get("remedies", [])):
        text = " ".join(str(remedy.get(k, "")) for k in ("title", "description", "how_to", "frequency"))
        yield f"remedy {n + 1}", content["remedies"], n, text


def find_problems(content: dict, facts) -> list[dict]:
    """Safety hits and fact issues, each with where it was found."""
    problems = []
    for where, container, key, text in _text_slots(content):
        for hit in screen_text(text):
            problems.append({"type": "safety", "kind": hit.category, "where": where, "found": hit.term,
                             "message": f"forbidden topic ({hit.category}): '{hit.term}'",
                             "slot": (container, key)})
        for issue in check_text(text, facts):
            problems.append({"type": "fact", "kind": issue.kind, "where": where, "found": issue.found,
                             "message": issue.message, "slot": (container, key)})
    return problems


def _must_redact(problem: dict) -> bool:
    return problem["type"] == "safety" or problem["kind"] in REDACT_KINDS


def redact(content: dict, problems: list[dict], product: Product, language: str) -> list[dict]:
    """Remove every paragraph / bullet / row / remedy with a blocking problem. Returns what was removed."""
    removed, list_removals = [], {}
    title, summary = _FALLBACK_TEXT[language]
    for problem in problems:
        if not _must_redact(problem):
            continue
        container, key = problem["slot"]
        if isinstance(container, list):
            list_removals.setdefault(id(container), (container, set()))[1].add(key)
        elif key == "title":
            container[key] = title.format(name=product.name)
        elif key == "summary":
            container[key] = summary
        else:  # a heading: blank it; the PDF template falls back to its own section label
            container[key] = ""
        removed.append({k: problem[k] for k in ("type", "kind", "where", "found")})
    for container, indexes in list_removals.values():
        for index in sorted(indexes, reverse=True):
            del container[index]
    for section in content.get("sections", []):
        section["subsections"] = [sub for sub in section.get("subsections", []) if sub.get("paragraphs")]
        if not section.get("table") or not section["table"].get("rows"):
            section["table"] = None
    return removed


def _public(problem: dict) -> dict:
    return {k: problem[k] for k in ("type", "kind", "where", "found", "message")}


# ---- cache ---------------------------------------------------------------------------------------


#: Facts that are DERIVED from the identifying ones and must not reach the digest. The spellings are
#: a pure function of the name and the date, so they add nothing to identity - but including them
#: changed the id, and a generated report whose id does not match the purchased one is refused. That
#: is a paid order stuck, caused by adding a field to a report. Anything derived belongs here.
_DERIVED_FACTS = frozenset({"name_spellings", "lo_shu_grid"})


def facts_digest(facts: dict) -> str:
    """A short, stable id for a numerology report's SUBJECT, from the facts it is written from.

    A numerology report casts no chart, so it has no birth details, so report_id had nothing about
    the person in it: product + language + date. Two different people buying an English numerology
    report on the same day therefore produced THE SAME id - which means the second buyer's order
    matched the first's as "already paid" and the cache served them somebody else's reading. The
    facts are a pure function of the name and the date (app.numerology.core.for_chat), so digesting
    them identifies the report exactly.

    It is a DIGEST and not the name: the id goes in a filename and a URL, and a name does not.
    """
    identifying = {k: v for k, v in (facts or {}).items() if k not in _DERIVED_FACTS}
    return hashlib.sha256(json.dumps(identifying, sort_keys=True, default=str).encode()).hexdigest()[:16]


def report_id(product: str, language: str, births: list[Birth], as_of: dt.date,
              subject: str | None = None) -> str:
    payload = {"v": CACHE_VERSION, "product": product, "language": language, "as_of": as_of.isoformat(),
               "births": [birth.key() for birth in births]}
    # ONLY WHEN THERE IS ONE, so every chart product's id is byte-identical to what it was and no
    # report anybody has already paid for changes its id or loses its cache entry.
    if subject is not None:
        payload["subject"] = subject
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:32]


def _cache_path(rid: str):
    return get_settings().reports_dir / f"{rid}.json"


def load_report(rid: str) -> dict | None:
    """A previously generated report by id, or None. Never calls the AI."""
    if not (rid.isalnum() and len(rid) == 32):
        return None
    path = _cache_path(rid)
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        log.warning("unreadable cached report %s; ignoring", path)
        return None


def _save_report(report: dict) -> None:
    path = _cache_path(report["id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)  # atomic: a crash never leaves a half-written report


# ---- the generator -------------------------------------------------------------------------------


#: AT MOST THIS MANY REPORTS BEING WRITTEN ON THIS MACHINE AT ONCE, across both uvicorn workers.
#:
#: Measured before it was chosen, because the obvious guess was wrong. Twenty-five simultaneous paid
#: orders already complete today with nothing lost and about 1.6 GB of peak memory on a box with far
#: more than that, so RAM is NOT what this limit is protecting. What it protects is the AI rate limit
#: and two vCPUs: each report is six model calls, so twenty-five at once is a hundred and fifty calls
#: in flight, and the retry layers underneath were doing real work to absorb that.
#:
#: The number is deliberately not the measurement's maximum. Three is what the decision of 5 December
#: set, and the cost of it is honest and worth writing down: a burst of twenty-five orders now
#: finishes in about nine batches rather than all at once, so the last customer in that burst waits
#: roughly ten minutes instead of roughly ninety seconds. That is the trade the waiting page exists
#: to make visible - a slower queue that always finishes beats a fast one that starts failing.
_GENERATION_GATE = slots.SlotGate("report generation",
                                  limit=slots.env_int("GENERATION_MAX_CONCURRENT", 3),
                                  lock_path=slots.env_path("GENERATION_LOCK", "var/generation.lock"),
                                  busy=GenerationBusy)


def generation_limit() -> int:
    return _GENERATION_GATE.limit()


def generate_report(*args, wait_for_slot: bool | float = True, **kwargs) -> dict:
    """The full report JSON, holding one of this machine's generation slots while it is written.

    THE GUARD IS HERE AND NOT AT THE CALL SITES, which is the whole reason this wrapper exists. There
    are two callers today - paid fulfilment in a background thread, and the entitlement-gated POST
    /report on a request thread - and a cap applied at each of them is a cap the next caller forgets.

    `wait_for_slot` is the ONE thing they must disagree about:

      True (the default, and what paid fulfilment uses)
          Wait as long as it takes. The order is paid; losing it to a busy minute is the worst
          outcome available. Safe here because fulfilment runs in its own daemon thread, not in the
          request threadpool.

      a number of seconds (what the API route passes)
          A request thread parked in a queue is a thread no other route can use, and enough of them
          starve the whole site rather than just this endpoint - the same reasoning that bounds the
          free chart sheet in app/pdf/browser.py. So that caller waits a little and then gets
          GenerationBusy, which is an honest answer, rather than holding a thread for ten minutes.
    """
    with _GENERATION_GATE.slot(wait_for_slot):
        return _generate_report(*args, **kwargs)


def _reset_generation_slots() -> None:
    """Forget the in-process half of the limit. For tests that change GENERATION_MAX_CONCURRENT."""
    _GENERATION_GATE.reset()


def _generate_report(
    product_slug: str,
    language: str,
    births: list[Birth],
    *,
    as_of: dt.date | None = None,
    client: LLMClient | None = None,
    use_cache: bool = True,
    # THE NUMEROLOGY REPORT'S FACTS, computed by the caller from a name and a date. `births` is
    # empty for that product; every other product ignores this and is unchanged.
    numerology_facts: dict | None = None,
) -> dict:
    """The full report JSON (see docs/API.md). Raises ValueError for bad arguments, AIError for AI trouble."""
    product = PRODUCTS.get(product_slug)
    if product is None:
        raise ValueError(f"unknown product {product_slug!r}; use one of {sorted(PRODUCTS)}")
    if language not in LANGUAGES:
        raise ValueError(f"unknown language {language!r}; use one of {sorted(LANGUAGES)}")
    # HOW MANY PEOPLE THIS PRODUCT IS ABOUT. The numerology report is about none of them in this
    # sense: it casts no chart, so it takes no birth details at all and is handed its numbers
    # instead. Asking it for one would be asking for a birth time it does not use.
    expected = 2 if product.kind == "pair" else (0 if product.kind == "numerology" else 1)
    if len(births) != expected:
        raise ValueError(f"{product_slug} needs {expected} birth detail(s), got {len(births)}")
    if product.kind == "numerology" and not (numerology_facts or {}).get("mulank"):
        raise ValueError(f"{product_slug} needs `numerology_facts` - it is written from them")

    as_of = as_of or today_ist()
    # A YEAR-SCOPED PRODUCT IS AS OF ITS YEAR, NOT THE DAY IT WAS BOUGHT, and this has to happen
    # before `report_id` or the cache key moves with the purchase date.
    #
    # Varsh Darpan 2027 is sold from 10 December 2026. Cast as of the purchase date, the engine's
    # "current year" is a ROLLING twelve months - so a buyer on 10 December would get Dec 2026 to Dec
    # 2027 and a buyer in late January would get Feb 2027 to Feb 2028. Neither is the year on the
    # cover, and two customers would be sold different spans of time under one name. As of 1 January
    # of the product's year, that same rolling window is exactly 2027-01-01 to 2028-01-01 - the
    # calendar year, which is what the buyer thinks they are paying for.
    #
    # It also means the 2027 reading for a given chart is ONE document however often it is bought,
    # which is both consistent and a cache hit instead of a paid call.
    as_of = as_of_for(product_slug, as_of)
    subject = facts_digest(numerology_facts) if product.kind == "numerology" else None
    rid = report_id(product_slug, language, births, as_of, subject)
    if use_cache:
        cached = load_report(rid)
        if cached is not None:
            cached["meta"]["cache_hit"] = True
            return cached

    settings = get_settings()
    client = client or ClaudeClient(settings)  # raises AINotConfigured before any engine work is wasted
    if product.book:
        report = _generate_book(product, language, births, as_of, rid, client, settings)
        _save_report(report)
        return report
    # A PRODUCT THAT NAMES ITS OWN WRITER IS WRITTEN BY IT. Decision (42): Varsh Darpan ships on the
    # dedicated pipeline, and this is the one line that makes a paid order use it. Everything around
    # it - the slot guard, the cache, the year-scoped as_of, the saved report - is shared, so the only
    # thing that differs is who writes the chapters.
    if product.writer == "varsh_darpan":
        report = _generate_varsh_darpan(product, language, births, as_of, rid, client, settings)
        _save_report(report)
        return report
    full_data, prompt_data = build_data(product, births, as_of, language, facts=numerology_facts)
    facts = collect_facts(full_data)
    schema = report_schema(product)

    calls, feedback, content, problems, regenerated_for = [], None, None, [], []
    tidy = Tidy(language)
    for attempt in range(1, settings.max_attempts + 1):
        user = build_user_prompt(product, language, prompt_data, as_of.isoformat(), feedback)
        result = client.generate_json(system=SYSTEM_PROMPT, user=user, schema=schema)
        calls.append(result)
        content = tidy(result.data)
        structure = structure_problems(product, content, prompt_data)
        problems = find_problems(content, facts)
        log.info("report %s attempt %d: %d structure, %d content problems", rid, attempt, len(structure), len(problems))
        if not structure and not any(p["kind"] not in NO_REGENERATION_KINDS for p in problems):
            break  # clean, or only cosmetic findings that are not worth a second paid call (they become warnings)
        feedback = structure + [f"{p['where']}: {p['message']}" for p in problems]
        regenerated_for.append({"attempt": attempt, "structure": structure, "problems": [_public(p) for p in problems]})
    else:
        if structure:
            raise AIBadOutput(f"report structure still wrong after {settings.max_attempts} attempts: {structure}")

    redactions = redact(content, problems, product, language) if problems else []
    warnings = [_public(p) for p in problems if not _must_redact(p)]
    if redactions:
        still_wrong = structure_problems(product, content, prompt_data)
        if still_wrong:
            raise AIBadOutput(f"report unusable after removing unsafe/unverifiable text: {still_wrong}")

    usage = {key: sum(call.usage.get(key, 0) for call in calls)
             for key in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")}
    model = calls[-1].model
    cost_usd = estimate_cost_usd(model, usage)
    if cost_usd is None:
        cost_usd = estimate_cost_usd(settings.model, usage)
    report = {
        "id": rid,
        "product": product.slug,
        "product_name": product.name,
        "language": language,
        "title": content["title"],
        "summary": content["summary"],
        "sections": content["sections"],
        "remedies": content["remedies"],
        # A NUMEROLOGY REPORT GETS ITS OWN. The shared one tells the reader their birth
        # chart was interpreted and that every date came from the Swiss Ephemeris - of a
        # document that casts no chart and uses no ephemeris.
        "disclaimer": (NUMEROLOGY_DISCLAIMERS[language] if product.kind == "numerology"
                       else DISCLAIMERS[language]),
        "data": full_data,
        "meta": {
            "model": model,
            "requested_model": settings.model,
            "effort": settings.effort,
            "as_of": as_of.isoformat(),
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "attempts": len(calls),
            "usage": usage,
            "cost_estimate_usd": cost_usd,
            "cost_estimate_inr": None if cost_usd is None else round(cost_usd * settings.usd_inr, 2),
            "request_ids": [call.request_id for call in calls if call.request_id],
            # rejected_drafts: what the checker found in earlier attempts (the last entry matches `redactions` /
            # `warnings` when the final attempt was still not clean). Watch this for validator false positives.
            # `spelling_fixes` is NOT counted in `clean`: the text that was saved is correct, and a report
            # whose only mark was a mechanical spelling correction is a clean report. It is recorded so the
            # rate can be watched - if it stays high, the prompt is what needs changing, not the output.
            "checks": {"clean": not redactions and not warnings, "redactions": redactions, "warnings": warnings,
                       "rejected_drafts": regenerated_for, "spelling_fixes": tidy.fixes},
            "cache_version": CACHE_VERSION,
            "cache_hit": False,
        },
    }
    _save_report(report)
    return report


# ---- Varsh Darpan -------------------------------------------------------------------------------


def _generate_varsh_darpan(product: Product, language: str, births: list[Birth], as_of: dt.date,
                           rid: str, client: LLMClient, settings) -> dict:
    """The year-ahead report, written chapter by chapter by app/ai/varsh_darpan_report.py.

    THE ENVELOPE IS THE SHARED ONE and that is the point of putting this here rather than in the
    dedicated module: the id, the product slug, the engine data, the disclaimer and `meta` are what
    every other product stores, so the cache, the PDF, fulfilment and the order page need to know
    nothing about which writer produced the chapters.

    `data` is the GENERIC build, unchanged. The dedicated pipeline computes its own facts for the
    writer and the judge, but the PDF prints the chart, the dashas and the year table from this, and a
    report that carried only the writer's facts would render a book with no chart in it.
    """
    from .varsh_darpan_report import generate as write_year

    chart = _chart(births[0], as_of)
    full_data, _ = build_data(product, births, as_of, language)
    # THE PER-UNIT BUDGET, NOT THE WHOLE-REPORT ONE. This pipeline re-asks ONE CHAPTER at a time, so
    # the knob that fits it is the flagship book's per-part budget - which is also this pipeline's own
    # default of 3. Wired to `max_attempts` (2, the budget for a flat section list written in a single
    # call) every chapter got one retry instead of two, and the first real twelve-month Meena run died
    # with three problems left in two chapters after Rs 64 of calls.
    written = write_year(chart=chart, language=language, start_year=product.year, client=client,
                         max_attempts=settings.book_part_attempts)

    results = written["results"]
    usage = {key: sum(result.usage.get(key, 0) for result in results)
             for key in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                         "cache_read_input_tokens")}
    model = results[-1].model
    cost_usd = estimate_cost_usd(model, usage) or estimate_cost_usd(settings.model, usage)
    fallback_title, fallback_summary = _FALLBACK_TEXT[language]
    # THE JUDGE'S OWN VERDICT, kept where every other product keeps its checks so one reviewer habit
    # covers all of them. `refused` is empty by construction - write_year raises instead of returning a
    # report with an unresolved problem - and `repeats` is advisory: near-duplicate sentences across
    # chapters are worth seeing and have never been worth refusing a paid report over.
    checks = written.get("checks") or {}
    return {
        "id": rid,
        "product": product.slug,
        "product_name": product.name,
        "language": language,
        "title": written["title"] or fallback_title.format(name=product.name),
        "summary": written["summary"] or fallback_summary,
        "parts": written["parts"],
        # NO FLAT `sections` VIEW. The deprecated key exists so the pre-book PDF could read products
        # written as a section list; this product is written as parts and read as parts, and an empty
        # list here would claim it has sections and none of them have anything in them.
        "remedies": [],
        "disclaimer": DISCLAIMERS[language],
        "data": full_data,
        "meta": {
            "model": model,
            "requested_model": settings.model,
            "effort": settings.effort,
            "as_of": as_of.isoformat(),
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "attempts": len(results),
            "calls": [{"call": call, "attempts": attempts}
                      for call, attempts in (written.get("attempts") or {}).items()],
            "usage": usage,
            "cost_estimate_usd": cost_usd,
            "cost_estimate_inr": None if cost_usd is None else round(cost_usd * settings.usd_inr, 2),
            "request_ids": [r.request_id for r in results if r.request_id],
            # `clean` IS ABOUT REFUSALS, NOT REPEATS. The pipeline refuses a chapter it will not ship
            # and returns repeats as advice - its own words: near-duplicate sentences "have never
            # been worth refusing a paid report over". Counting them here made the first real book
            # read as unclean on the admin quality page for 416 findings that came from 14 repeated
            # sentences, every one of them legitimately constant: a Shani mantra, which cannot be
            # paraphrased; Rahu's house, which does not move for eighteen months; and "no particular
            # caution dates this month", which is true whenever it is true. Measured on that book:
            # 700 sentences, 681 distinct. They are still listed, under `repeats`, to be read.
            "checks": {"clean": not checks.get("refused"),
                       "redactions": [], "warnings": [],
                       "refused": checks.get("refused") or [],
                       "repeats": checks.get("repeats") or [],
                       "rejected_drafts": [], "spelling_fixes": []},
            "cache_version": CACHE_VERSION,
            "cache_hit": False,
        },
    }


# ---- the flagship book --------------------------------------------------------------------------


def book_facts(full_data: dict):
    """Fact checker for the book: every engine fact, widened to each month and year the supplied windows
    and dasha periods span (validator.allow_range), and told which fact types the engine gave us at all
    (validator.untraceable_issues)."""
    facts = collect_facts(full_data)
    timeline = full_data.get("timeline") or {}
    ranges = [window["range"] for window in timeline.get("windows", [])]
    ranges += [entry["range"] for entry in timeline.get("past", {}).get("entries", [])]
    ranges += [row["range"] for row in timeline.get("year_table", [])]
    ranges += [block["range"] for block in timeline.get("far_blocks", [])]
    ranges += [year["range"] for year in timeline.get("near_years", [])]
    # Deliberately NOT the whole 120-year dasha table: widening over that would accept any month up to
    # 2115 and gut the check. The timeline is what the book is allowed to talk about.
    for engine_range in ranges:
        allow_range(facts, engine_range["start"], engine_range["end"])
    for flag, value in engine_facts.supplied(full_data).items():
        if hasattr(facts, flag):
            setattr(facts, flag, value)
    return facts


def _generate_book(product: Product, language: str, births: list[Birth], as_of: dt.date, rid: str,
                   client: LLMClient, settings) -> dict:
    chart = _chart(births[0], as_of)
    # The checker needs every engine fact, including the windows, before the first call is made.
    probe, _, _ = book_report.build_book_data(chart, language, as_of, product.tier)
    tidy = Tidy(language)
    written = book_report.generate_book(
        chart=chart, language=language, as_of=as_of, client=client,
        facts_for_checker=book_facts(probe), max_attempts=settings.book_part_attempts,
        strip=tidy, tier=product.tier)

    results = written["results"]
    usage = {key: sum(result.usage.get(key, 0) for result in results)
             for key in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")}
    model = results[-1].model
    cost_usd = estimate_cost_usd(model, usage) or estimate_cost_usd(settings.model, usage)
    per_call = [{"call": record["call"], "attempts": record["attempts"],
                 "redactions": len(record["redactions"]), "warnings": len(record["warnings"]),
                 "repairs": len(record.get("repairs") or []),
                 "cut_by_chapter": record.get("cut_by_chapter") or {},
                 "usage": record["usage"],
                 "cost_estimate_inr": None if estimate_cost_usd(model, record["usage"]) is None else
                 round(estimate_cost_usd(model, record["usage"]) * settings.usd_inr, 2)}
                for record in written["checks"]]
    redactions = [item for record in written["checks"] for item in record["redactions"]]
    warnings = [item for record in written["checks"] for item in record["warnings"]]
    rejected = [item for record in written["checks"] for item in record["rejected_drafts"]]
    # Every paragraph a repair call rewrote, with its before, its after and the checker's reasons. Kept
    # in full rather than counted: the only way to know a cheaper book still reads well is to read it.
    repairs = [item for record in written["checks"] for item in record.get("repairs") or []]
    fallback_title, fallback_summary = _FALLBACK_TEXT[language]
    return {
        "id": rid,
        "product": product.slug,
        "product_name": product.name,
        "language": language,
        "tier": product.tier,   # "simple" | "detailed" - platform renders both from `parts`
        "title": written["title"] or fallback_title.format(name=product.name),
        "summary": written["summary"] or fallback_summary,
        "parts": written["parts"],
        # The Part A cards and the Part F gemstone lines: top level, both optional, both degrade to {}
        "highlights": written["highlights"],
        "gemstone": written["gemstone"],
        # DEPRECATED flat view of the same text, so the Phase 4 PDF keeps working while the book
        # template is built. Read `parts`; see docs/API.md.
        "sections": written["sections"],
        "remedies": written["remedies"],
        "disclaimer": DISCLAIMERS[language],
        "data": written["data"],
        "meta": {
            "model": model,
            "requested_model": settings.model,
            "effort": settings.effort,
            "as_of": as_of.isoformat(),
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "attempts": len(results),
            "calls": per_call,
            "usage": usage,
            "cost_estimate_usd": cost_usd,
            "cost_estimate_inr": None if cost_usd is None else round(cost_usd * settings.usd_inr, 2),
            "request_ids": [r.request_id for r in results if r.request_id],
            "checks": {"clean": not redactions and not warnings, "redactions": redactions,
                       "warnings": warnings, "rejected_drafts": rejected, "repairs": repairs,
                       "spelling_fixes": tidy.fixes},
            "cache_version": CACHE_VERSION,
            "cache_hit": False,
        },
    }
