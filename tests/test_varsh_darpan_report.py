"""Writing the Varsh Darpan, with a fake client. No API calls and no spend.

The fake answers in the real schema shape, so what is tested is the loop, the message, the stitching
and - most of all - that the checker is actually WIRED IN, which is where the real bug was.
"""
import datetime as dt
import random

import pytest

from app.ai import varsh_darpan_book, varsh_darpan_facts
from app.ai import products
from app.ai import varsh_darpan_report as report
from app.ai.client import AIBadOutput
from app.engine.chart import compute_chart

TZ = "Asia/Kolkata"


class Result:
    def __init__(self, data):
        self.data = data
        self.model = "fake"
        self.stop_reason = "end_turn"
        self.usage = {"input_tokens": 2000, "output_tokens": 1500,
                      "cache_creation_input_tokens": 0, "cache_read_input_tokens": 1200}
        self.request_id = "req_fake"


#: Set by the fixture: dates the engine authorised for this chart, so the fake's prose can cite one.
AUTHORISED: list[str] = []

_COUNTER = [0]

#: THE FAKE'S PROSE IS NONSENSE ON PURPOSE, and it still has to pass three real checks, which is why
#: it looks like this rather than like a paragraph.
#:
#:   `filler_issues` refuses a paragraph naming no graha, house, period, nakshatra or date from the
#:   chart, so a lorem-ipsum fake fails for the right reason and tests nothing. Hence the opening.
#:
#:   `check_text` refuses a date the engine never produced, so the date cited is one the facts
#:   authorise - read out of the real facts by the fixture, not written in here.
#:
#:   `repeated_across` refuses a sentence said twice in different chapters. Two earlier attempts failed
#:   this: prose that incremented a number scored 92% the same words, correctly, and four rotating
#:   phrase pools cycle with a period of 210 against the 476 sentences a report needs. Sampling twelve
#:   words from this vocabulary gives fourteen genuinely different chapters - measured at zero repeats,
#:   not assumed.
#:
#: A fake that cannot write fourteen different chapters cannot test a report whose whole point is that
#: the twelve months differ.
_VOCAB = (
    "patience paperwork elders quiet busy saving purchase agreement rest conversation timing "
    "promises roads settling consolidate haste support steadiness finishing starting effort matter "
    "month week habit routine budget travel family work study practice craft service duty income "
    "expense record letter meeting journey visit guest teacher student partner colleague neighbour "
    "garden kitchen vehicle repair account ledger receipt notice reply draft plan list "
    "review season weather morning evening night dawn pace rhythm balance measure caution courage "
    "restraint generosity thrift candour silence speech listening reading writing counting mending"
).split()

_RNG = [random.Random(7)]


def _body(extra: str = "", sentences: int = 34) -> list[str]:
    """One paragraph the judge accepts. See the note on _VOCAB for why it reads as it does."""
    date = AUTHORISED[0] if AUTHORISED else "2027-06-15"
    out = []
    for _ in range(sentences):
        _COUNTER[0] += 1
        words = " ".join(_RNG[0].sample(_VOCAB, 12))
        when = f" near {date}," if _COUNTER[0] % 4 == 0 else ""
        out.append(f"The running antardasha{when} and {words}.")
    return [" ".join(out) + extra]


class Fake:
    """Answers every call with a clean chapter for whatever chapter it was asked for."""

    def __init__(self, mutate=None):
        self.calls = []
        self.mutate = mutate

    def generate_json(self, *, system, user, schema):
        self.calls.append(user)
        chapter_line = next(l for l in user.splitlines() if l.startswith("CHAPTER "))
        chapter_id = chapter_line.split()[1]
        part_line = next(l for l in user.splitlines() if l.startswith("PART "))
        part_id = part_line.split()[1]
        wants_front = "Also fill `title`" in user
        # BULLETS, BECAUSE A MONTH CHAPTER WITHOUT THEM IS NOW REFUSED. This fake answered every
        # call with "bullets": [] and every test passed, so the suite was asserting against a shape
        # the product should never accept - and the real model wrote two of twelve months that way.
        chapter = {"id": chapter_id, "heading": chapter_id, "paragraphs": _body(),
                   "bullets": ["शुभ तिथियां: 5, 7 और 11.", "प्रमुख उपाय: शनिवार, शनि।"]}
        if self.mutate:
            chapter = self.mutate(chapter, len(self.calls)) or chapter
        return Result({
            "title": "Your Year Ahead" if wants_front else "",
            "summary": "A steady year that rewards patience." if wants_front else "",
            "parts": [{"id": part_id, "heading": part_id, "intro": "", "chapters": [chapter]}],
        })


@pytest.fixture(scope="module")
def chart():
    return compute_chart(dt.date(1990, 7, 12), dt.time(14, 30), 18.5204, 73.8567, tz=TZ)


@pytest.fixture(autouse=True)
def _authorised_date(chart):
    """One date the engine really produced, for the fake to cite."""
    from app.ai import varsh_darpan_judge

    facts = varsh_darpan_judge.facts_for(varsh_darpan_facts.report_facts(chart, 2027, 1, 12))
    AUTHORISED[:] = [sorted(facts.dates)[60].isoformat()]
    _COUNTER[0] = 0
    _RNG[0] = random.Random(7)
    yield


def test_every_month_chapter_knows_which_month_it_is_about(chart):
    """THE BUG THIS GUARDS WAS LIVE AND SILENT. `_month_of` first asked the chapter for a `month`
    attribute with None as the default, and app.ai.book.Chapter has no such field - so it returned
    None for all twelve months, `judge_chapter` was called with month=None every time, and the
    wrong-month check never ran. The judge's own tests all passed; the check was simply switched off.

    A getattr default turned the most useful check in the product into a no-op. Nothing would have
    reported it, so this asserts the months are really there."""
    facts = varsh_darpan_facts.report_facts(chart, 2027, 1, 12)
    calls = varsh_darpan_book.plan_year(varsh_darpan_book.build_year(facts))
    months = [report._month_of(call) for call in calls]
    assert sorted(m for m in months if m is not None) == list(range(1, 13))
    assert months.count(None) == 2, "the two annual chapters are not about one month"


def test_an_id_that_looks_like_a_month_but_does_not_parse_is_an_error():
    """Rather than quietly reading as an annual chapter, which is how the first bug hid."""
    from app.ai.book import Call, Chapter, Part

    broken = Call(key="x", parts=(Part("months", "Month by month", "",
                                       (Chapter(id="month_2027_6", brief="b"),)),))
    with pytest.raises(ValueError, match="does not parse"):
        report._month_of(broken)


def test_a_clean_report_is_written_in_one_pass_per_chapter(chart):
    client = Fake()
    out = report.generate(chart=chart, language="en", start_year=2027, client=client)
    assert len(client.calls) == 14, "one call per chapter, and exactly that"
    assert out["title"] and out["summary"]
    assert len(out["chapters"]) == 14
    assert out["checks"] == {"refused": [], "repeats": []}
    assert set(out["attempts"].values()) == {1}


def test_the_front_matter_is_asked_for_exactly_once(chart):
    client = Fake()
    report.generate(chart=chart, language="en", start_year=2027, client=client)
    asked = [c for c in client.calls if "Also fill `title`" in c]
    assert len(asked) == 1
    told_not_to = [c for c in client.calls if "Leave `title` and `summary` empty." in c]
    assert len(told_not_to) == 13


def test_a_chapter_naming_the_wrong_month_is_sent_back_with_that_note(chart):
    """The checker is wired in, and the note the model gets names the real problem."""
    def wrong_month(chapter, n):
        if chapter["id"] == "month_2027_06":
            chapter["paragraphs"] = _body(extra="In January 2027 the pace lifts again.")
        return chapter

    client = Fake(mutate=wrong_month)
    with pytest.raises(AIBadOutput, match="unresolved"):
        report.generate(chart=chart, language="en", start_year=2027, client=client,
                        max_attempts=2)
    june = [c for c in client.calls if "month_2027_06" in c]
    assert len(june) == 2, "it should have been re-asked once"
    assert "names January in the chapter for June" in june[1]
    assert "YOUR LAST DRAFT WAS REFUSED" in june[1]


def test_an_empty_chapter_is_refused(chart):
    def gut(chapter, n):
        if chapter["id"] == "month_2027_03":
            chapter["paragraphs"] = []
            chapter["heading"] = ""
            # AND the bullets, or the chapter is not empty - it is a chapter with ten words in it,
            # which is a different complaint ("under the floor of 450") and not what this test is for.
            chapter["bullets"] = []
        return chapter

    client = Fake(mutate=gut)
    with pytest.raises(AIBadOutput) as caught:
        report.generate(chart=chart, language="en", start_year=2027, client=client,
                        max_attempts=1)
    assert "empty" in str(caught.value) or "no text" in str(caught.value)


def test_a_forbidden_prediction_is_refused_however_clean_the_rest_is(chart):
    def harm(chapter, n):
        if chapter["id"] == "month_2027_09":
            chapter["paragraphs"] = _body(extra="There is a danger of an accident while travelling.")
        return chapter

    client = Fake(mutate=harm)
    with pytest.raises(AIBadOutput, match="catastrophe|accident"):
        report.generate(chart=chart, language="en", start_year=2027, client=client,
                        max_attempts=1)


def test_the_facts_go_in_the_cached_prefix_and_the_month_brief_does_not(chart):
    """The prefix is written once and read thirteen times; anything per-call in it is paid for
    fourteen times over."""
    facts = varsh_darpan_facts.report_facts(chart, 2027, 1, 12)
    blocks = report.system_blocks(facts)
    assert len(blocks) == 2
    assert all(b["cache_control"] == {"type": "ephemeral"} for b in blocks)
    assert "never predict" in blocks[0]["text"].lower() or "Never predict" in blocks[0]["text"]
    assert "<facts>" in blocks[1]["text"]
    calls = varsh_darpan_book.plan_year(varsh_darpan_book.build_year(facts))
    june = next(c for c in calls if report._month_of(c) == 6)
    assert "June" not in blocks[0]["text"], "a month name in the shared prefix is a leak"
    assert "June" in report.call_message(june, "English")


def test_repetition_across_chapters_is_reported_without_failing_the_report(chart):
    """A warning, not a refusal, and deliberately: the same check on the live flagship finds repeats in
    seven of eight reports, so making it fatal on day one would block every report this product
    writes. It is recorded so the first week's output can be read."""
    shared = " Keep the paperwork in order and let the slower weeks carry the load for you now."

    def repeat(chapter, n):
        if chapter["id"] in ("month_2027_04", "month_2027_05"):
            chapter["paragraphs"] = _body(extra=shared)
        return chapter

    out = report.generate(chart=chart, language="en", start_year=2027, client=Fake(mutate=repeat))
    assert out["checks"]["refused"] == []
    assert out["checks"]["repeats"], "the repeated sentence should have been noticed"


def test_the_pdf_view_prints_this_product_and_not_the_kundali_book(chart):
    """THE LANDMINE IS DEFUSED, and this is the pin it replaces.

    `build_parts` fills in the engine's data for any of the Kundali book's eight parts (PART_IDS) that
    the model did not write - right for a kundali, where a skipped part still has a chart to show.
    Varsh Darpan writes "annual" and "months", so it matched none of the eight and inherited every
    flagship part the engine had data for: a gemstone-and-dosha part this report does not sell and an
    empty "Your life timeline". Fourteen chapters rendered as eighteen, raising nothing and logging
    nothing - a complete-looking report for the wrong product.

    The previous version of this test asserted that broken behaviour on purpose, and said that whoever
    made the view product-aware should delete the pin and assert the real thing. This is that.
    """
    from app.pdf.render import build_view

    out = report.generate(chart=chart, language="en", start_year=2027, client=Fake())
    # THE SLUG A CUSTOMER'S ORDER ACTUALLY CARRIES. This said "varsh-darpan", which is not a product
    # - app/ai/report.py stores `product.slug`, and that is "varsh-darpan-2027". So the check that
    # defused the landmine was being asked about a product nobody can buy, and passed, while every
    # real report still inherited the flagship's eight parts.
    stored = {"id": "probe-vd", "product": products.VARSH_DARPAN.slug, "language": "en",
              "data": {"chart": chart}, **out}
    view = build_view(stored)

    headings = [part.get("heading") for part in view.get("parts") or []]
    assert "annual" in headings and "months" in headings, headings

    foreign = [h for h in headings if h not in ("annual", "months")]
    assert not foreign, f"the Kundali book's parts are still being injected: {foreign}"

    joined = " ".join((h or "").lower() for h in headings)
    for word in ("gemstone", "dosha", "timeline", "ratna"):
        assert word not in joined, f"a {word} part has no business in a year-ahead report: {headings}"

    total = sum(len(part.get("chapters") or []) for part in view["parts"])
    assert total == len(out["chapters"]), (
        f"{total} chapters in the view against {len(out['chapters'])} written")


def test_every_other_product_still_inherits_the_engine_parts(chart):
    """THE GATE MUST NOT HAVE COST THE FLAGSHIP ANYTHING. A kundali, a muhurta report and a numerology
    report all still get the eight parts they did before - which is the whole reason the change was
    safe to make rather than a renderer rewrite.

    The gate is now `own_parts` on the product rather than a name in a set here, because the set held
    "varsh-darpan" and no order carries that: the slug is "varsh-darpan-2027". "varsh-darpan" is in
    the list below for that reason - it is not a product, so it gets the flagship's parts like any
    other name this does not recognise."""
    from app.pdf.book import _engine_part_ids
    from app.pdf.labels import PART_IDS

    for product in ("", "kundali-report", "muhurta-report", "numerology-report",
                    "mangal-dosha-remedy", "sade-sati-guide", "varsh-darpan"):
        assert _engine_part_ids({"product": product}) == tuple(PART_IDS), product
    assert _engine_part_ids({"product": products.VARSH_DARPAN.slug}) == ()


def test_a_month_chapter_with_no_bullets_is_sent_back(chart):
    """WHAT THE PROPRIETOR ASKED ME TO CHECK FOR, and it was really happening. The first full
    twelve-month generation wrote September and October with `bullets` empty - the month's favourable
    and careful dates and its upay ended up buried in the paragraphs instead of in the list the reader
    acts on, and October lost its secondary mantra altogether. Ten of twelve months were fine, so this
    is the kind of fault a spot check finds nothing wrong with.

    Nothing caught it: the judge reads the flattened text, where prose and bullets look the same.
    """
    def strip_bullets(chapter, call_number):
        chapter["bullets"] = []
        return chapter

    with pytest.raises(AIBadOutput) as raised:
        report.generate(chart=chart, language="hi", start_year=2027, client=Fake(mutate=strip_bullets),
                        start_month=9, count=1, include_varshphal=False)
    assert "no bullets" in str(raised.value), str(raised.value)


def test_the_annual_chapters_are_not_required_to_have_bullets(chart):
    """The rule is about MONTH chapters. An annual chapter is prose and a bullet list would be wrong
    there, so the check keys off the month rather than applying everywhere.

    Driven through run_call on one annual call rather than through generate(): narrowing the window to
    a single month leaves the annual chapter citing dates from the rest of its varshphal year, which
    is a different and correct complaint and would have made this test fail for the wrong reason.
    """
    from app.ai import varsh_darpan_book, varsh_darpan_facts, varsh_darpan_judge

    facts = varsh_darpan_facts.report_facts(chart, 2027, 1, 12, TZ, include_varshphal=True)
    calls = varsh_darpan_book.plan_year(varsh_darpan_book.build_year(facts))
    annual = next(c for c in calls if not c.key.startswith("VD-month_"))

    def strip_bullets(chapter, call_number):
        chapter["bullets"] = []
        return chapter

    out = report.run_call(annual, client=Fake(mutate=strip_bullets), system=["x"], language="hi",
                          facts_index=varsh_darpan_judge.facts_for(facts), max_attempts=1)
    assert not [p for p in out["problems"] if p.kind == "no_bullets"], out["problems"]


def test_the_part_ids_are_the_planners_however_the_model_spells_them():
    """WHAT THE FIRST REAL TWELVE-MONTH REPORT ASSEMBLED INTO. This product has exactly two parts,
    "annual" and "months", and each call is told which one it is writing. The schema lets the model
    echo the id back, and _assemble grouped on that echo - so the real run produced FIVE parts:
    annual_A and annual with a chapter each, and months_b, months and months-b holding 7, 3 and 2 of
    the twelve months, under two different invented headings ("माह-दर-माह" and "महीना दर महीना").

    In the PDF that is the same part title printed three times with the year broken across it, and
    nothing raised: every chapter was present and correct, in the wrong containers.
    """
    def out(call, part_id, heading, chapter_id, planned):
        return {"call": call, "attempts": 1, "results": [], "problems": [], "part_ids": [planned],
                "data": {"title": "", "summary": "",
                         "parts": [{"id": part_id, "heading": heading, "intro": "",
                                    "chapters": [{"id": chapter_id, "heading": chapter_id,
                                                  "paragraphs": ["x"], "bullets": ["y"]}]}]}}

    outputs = [
        out("VD-annual-1", "annual_A", "आपके वर्ष की अपनी कुंडली", "annual_1", "annual"),
        out("VD-annual-2", "annual", "आपके वर्ष की अपनी कुंडली", "annual_2", "annual"),
        out("VD-month_2027_01", "months_b", "माह-दर-माह", "month_2027_01", "months"),
        out("VD-month_2027_02", "months", "महीना दर महीना", "month_2027_02", "months"),
        out("VD-month_2027_03", "months-b", "महीना दर महीना", "month_2027_03", "months"),
    ]
    report_out = report._assemble(outputs, {"window": {}})

    assert [part["id"] for part in report_out["parts"]] == ["annual", "months"]
    assert [len(part["chapters"]) for part in report_out["parts"]] == [2, 3]
    assert len(report_out["chapters"]) == 5, "no chapter may be lost in the regrouping"
    # The heading stays the MODEL's, and only the first per part: the planner's label is a section
    # letter ("A", "B"), so using it would put an English letter where a Hindi heading belongs.
    months = next(p for p in report_out["parts"] if p["id"] == "months")
    assert months["heading"] == "माह-दर-माह"


def test_the_slug_the_pdf_is_told_is_the_slug_an_order_carries():
    """The two halves of the landmine fix, pinned to each other.

    The fix lives in app/pdf/book.py and asks `own_parts` of the product it is handed. That is only
    worth anything if the name a real report carries is a name PRODUCTS can look up - and the first
    attempt failed exactly there: the PDF layer matched "varsh-darpan" and app/ai/report.py stored
    "varsh-darpan-2027", so nothing matched and nothing said so.

    So this asserts the join, not either side: the slug generation writes into a report is a key of
    PRODUCTS, and the product it finds there is the one that declares it writes its own parts.
    """
    from app.ai.products import PRODUCTS
    from app.pdf.book import PART_IDS, _engine_part_ids

    slug = products.VARSH_DARPAN.slug
    assert slug in PRODUCTS, f"{slug!r} is what a report stores and PRODUCTS cannot look it up"
    assert PRODUCTS[slug].own_parts, f"{slug} must declare that it writes its own parts"
    assert _engine_part_ids({"product": slug}) == ()

    # AND THE DIRECTION THAT IS SAFE WHEN NOTHING IS RECOGNISED. A product this does not know still
    # gets the flagship's parts, which is every other product's behaviour, unchanged.
    assert _engine_part_ids({"product": "kundali-report"}) == tuple(PART_IDS)
    assert _engine_part_ids({"product": "varsh-darpan"}) == tuple(PART_IDS)


def test_a_hindi_chapter_is_really_checked_for_marathi_words():
    """THE CODE REACHES THE JUDGE, pinned by a word only the judge can object to.

    `language` is used two ways inside run_call: the prompt needs a NAME ("Write in Hindi.") and
    app/ai/language.py needs a CODE - it compares against "hi", "mr" and "en" literally. The pipeline
    took one value and handed it to both, so wiring it to the real generator was a choice between a
    prompt reading "Write in hi." and a judge whose every script and vocabulary check silently did
    nothing. The second is the dangerous one: no error, no warning, a clean-looking Hindi book.

    Those checks are not decoration. They exist because a Rs 299 MARATHI book shipped राहु, शनि and
    "पंचम भावात" while the free rashifal had been rejecting all three for months.

    So: a Hindi chapter carrying आहे - Marathi for "is", in _MARATHI_ONLY - must be refused. If the
    judge is ever handed "Hindi" again this passes nothing and fails here.
    """
    from app.ai import varsh_darpan_judge

    facts = varsh_darpan_judge.facts_for(
        varsh_darpan_facts.report_facts(
            compute_chart(dt.date(1990, 7, 12), dt.time(14, 30), 18.5204, 73.8567, tz=TZ), 2027, 1, 12))

    marathi_in_hindi = "यह वर्ष आपके लिए शुभ आहे और आगे बढ़ने का समय है।"
    found = varsh_darpan_judge.judge_chapter(marathi_in_hindi, where="probe", language="hi", facts=facts)
    assert any(p.kind == "language" for p in found), \
        f"a Marathi word in a Hindi chapter raised nothing: {[p.message() for p in found]}"

    # AND THE NAME IS NOT A LANGUAGE AS FAR AS THESE CHECKS ARE CONCERNED, which is the whole point:
    # handing the judge "Hindi" is indistinguishable from handing it a clean chapter.
    passed_a_name = varsh_darpan_judge.judge_chapter(
        marathi_in_hindi, where="probe", language="Hindi", facts=facts)
    assert not any(p.kind == "language" for p in passed_a_name), \
        "language.py started recognising names; this test's premise needs rewriting"


def test_a_paid_order_for_this_product_is_written_by_this_pipeline(monkeypatch, tmp_path):
    """THE WIRE ITSELF, which is the thing no test on either branch covered.

    Both halves were green for a week and never met: this module and its judge were tested directly,
    and app/ai/report.py's generic path was tested as the thing that writes the product. Nothing
    asserted which one a PAID ORDER would use - and the answer was the generic one, because nothing in
    app/ imported this module at all.

    So this goes in through the front door, `generate_report`, the way fulfilment does, and proves the
    chapters came from here: the dedicated pipeline writes one chapter per call, so the fake's call
    count is the chapter count, and the generic path would have made one call for the whole report.
    """
    from app.ai import report as generic

    monkeypatch.setenv("REPORTS_DIR", str(tmp_path / "reports"))
    fake = Fake()
    out = generic.generate_report(
        "varsh-darpan-2027", "en",
        [generic.Birth(dt.date(1990, 7, 12), dt.time(14, 30), 18.5204, 73.8567, TZ)],
        client=fake, use_cache=False)

    assert len(fake.calls) > 1, \
        f"one call for the whole report is the generic path, not this one: {len(fake.calls)} call(s)"
    assert out["product"] == products.VARSH_DARPAN.slug
    assert out["parts"], "no parts came back"
    assert [p["id"] for p in out["parts"]] == ["annual", "months"], [p["id"] for p in out["parts"]]

    # THE PROMPT GETS THE LANGUAGE'S NAME AND NOT ITS CODE. report.py passes "en"; "Write in en." is
    # what the pipeline sent before its contract met report.py's. The other half - that the JUDGE is
    # handed the code, where a name silently disables every script check - is pinned by
    # test_a_hindi_chapter_is_really_checked_for_marathi_words, which is where the real risk was.
    assert all("Write in English." in call for call in fake.calls), fake.calls[0].splitlines()[0]

    # AND THE ENVELOPE IS THE SHARED ONE, so the cache, the PDF and fulfilment need no special case.
    for key in ("id", "product", "product_name", "language", "title", "summary", "parts",
                "disclaimer", "data", "meta"):
        assert key in out, f"a report without {key!r} is not what every other product stores"
    assert out["data"].get("chart"), "the PDF prints the chart from `data`; it is empty"


def test_the_pdf_of_a_wired_order_has_no_flagship_parts(monkeypatch, tmp_path):
    """The landmine, checked through the front door rather than on a hand-built report."""
    from app.ai import report as generic
    from app.pdf.render import build_view

    monkeypatch.setenv("REPORTS_DIR", str(tmp_path / "reports"))
    out = generic.generate_report(
        "varsh-darpan-2027", "en",
        [generic.Birth(dt.date(1990, 7, 12), dt.time(14, 30), 18.5204, 73.8567, TZ)],
        client=Fake(), use_cache=False)

    headings = [part.get("heading") for part in build_view(out).get("parts") or []]
    joined = " ".join((h or "").lower() for h in headings)
    for word in ("gemstone", "dosha", "timeline", "ratna", "रत्न"):
        assert word not in joined, f"a {word} part has no business in a year-ahead report: {headings}"


# ---- decision (46): our plumbing must never reach a paying reader -------------------------------

LEAK_SENTENCE = ("धन: शनि आपके चंद्र से दूसरे भाव में है, और दूसरा भाव कोष का भाव है। "
                 "मेरे पास कोई आँकड़ा नहीं है, इसलिए राशि पर कुछ नहीं कहूँगा।")


def test_the_i_have_no_data_sentence_is_refused():
    """A REAL SENTENCE FROM A REAL PAID BOOK. The Rs 61.52 Meena run came back with this in the money
    paragraph of nine of its twelve months, and it shipped as far as a rendered PDF before anybody
    read it. "मेरे पास कोई आँकड़ा नहीं है" is "I have no data": the reader paid Rs 299 for an
    astrologer's reading and got a sentence about our inputs."""
    from app.ai.validator import leak_issues

    found = leak_issues(LEAK_SENTENCE)
    assert found, "the sentence that shipped is still accepted"
    assert any("आँकड़ा" in f.found or "मेरे पास" in f.found for f in found), [f.found for f in found]


def test_the_prompt_no_longer_asks_for_the_sentence_that_caused_it():
    """THE MODEL WAS OBEYING US. The rule used to read "Do not mention money you do not have a figure
    for", and the most literal way to obey that is to tell the reader you have no figure. A validator
    on its own would just have burned three attempts a month against our own instruction, so the test
    for the fix has to assert the instruction changed too."""
    from app.ai import varsh_darpan_report

    prompt = varsh_darpan_report.RULES if hasattr(varsh_darpan_report, "RULES") else ""
    if not prompt:
        import pathlib
        prompt = pathlib.Path(varsh_darpan_report.__file__).read_text(encoding="utf-8")
    assert "money you do not have a figure for" not in prompt, \
        "the instruction that produced the leak is still in the prompt"
    assert "direction and the timing" in prompt, \
        "the prompt does not say what to write about money instead"


def test_a_subject_of_study_is_not_a_leak():
    """OUR OWN HANDWRITTEN REFERENCE SAYS IT. "आठवें भाव का बुध गहरी पढ़ाई - शोध, आँकड़े, कोई कठिन
    विषय - के लिए अनुकूल": Mercury in the eighth favours deep study, research, STATISTICS, any
    difficult subject. The first version of this rule refused that, and a flat word ban on करा had
    already cost a Rs 64 book the same afternoon. A data word is a leak when it is tied to an absence
    or offered as the source of the claim - not when it is the subject being studied."""
    from app.ai.validator import leak_issues

    assert not leak_issues("आठवें भाव का बुध गहरी पढ़ाई - शोध, आँकड़े, कोई कठिन विषय - "
                           "के लिए अनुकूल माना जाता है।")
    assert not leak_issues("आठव्या स्थानातील बुध खोल अभ्यासासाठी - संशोधन, आकडेवारी, "
                           "कोणताही कठीण विषय - अनुकूल मानला जातो.")
    # And the Devanagari boundary: मला must not match inside मामला.
    assert not leak_issues("यह मामला फिर खुल सकता है; उसे टालिए नहीं।")


def test_what_we_now_ask_for_is_not_itself_refused():
    """The prompt tells the writer to say a chart shows the direction and timing of money and not the
    sum. If the validator refused THAT, every money paragraph would burn all three attempts."""
    from app.ai.validator import leak_issues

    assert not leak_issues("कुंडली धन की दिशा और समय दिखाती है, कोई रकम नहीं। "
                           "इस माह बजट बनाकर चलें और बड़ी खरीद टालें।")
    assert not leak_issues("A chart shows the direction and the timing of money, never the sum.")


def test_the_leak_rule_is_actually_wired_into_both_book_judges():
    """A CHECK SWITCHED OFF PASSES EVERY TEST OF ITS LOGIC. The three tests above exercise
    leak_issues directly, which proves nothing about whether any book ever calls it. (46) asks for
    the rule on ALL book sections, and there are two judges: this one and the flagship's."""
    from app.ai import book_report, varsh_darpan_judge
    from app.ai.varsh_darpan_judge import judge_chapter

    facts = varsh_darpan_judge.facts_for({})
    padded = LEAK_SENTENCE + " शनि दूसरे भाव में है। " * 120
    problems = judge_chapter(padded, where="2027-03", language="hi", facts=facts, month=3)
    assert any(p.kind == "leak" for p in problems), \
        f"the Varsh Darpan judge does not run it: {[p.kind for p in problems]}"

    import inspect
    assert "leak_issues" in inspect.getsource(book_report), \
        "the flagship book's validator pass does not run it"
