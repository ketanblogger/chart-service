"""Phase 7: the refresh job - prompt, checks, store, idempotency, failure handling, lease, batch, scheduler, CLI.
No network: the AI client is tests/rashifal_fake.py (or a stub SDK for the batch wrapper)."""

import datetime as dt
import threading
import time

import pytest

from app.ai.client import AINotConfigured, AIUnavailable, ClaudeClient
from app.ai.prompts import INTERPRET_ONLY, compact_json
from app.rashifal import config, generate, scheduler, store
from app.rashifal.brief import build_brief
from app.rashifal.generate import LEASE_NAME, RefreshBusy, check_output, refresh
from app.rashifal.periods import IST, PERIOD_SLUGS, RASHI_SLUGS
from app.rashifal.prompts import SECTION_IDS, SYSTEM_PROMPT, build_user_prompt, rashifal_schema
from app.rashifal import i18n as words
from app.ai.validator import collect_facts
from tests.rashifal_fake import FakeBatchClient, FakeRashifalClient, brief_from_prompt, write_page

NOW = dt.datetime(2026, 9, 21, 10, 0, tzinfo=IST)  # Monday
ALL = [(rashi, period) for rashi in RASHI_SLUGS for period in PERIOD_SLUGS]


@pytest.fixture(autouse=True)
def _one_call_per_page(monkeypatch):
    """Most tests here count calls per PAGE; production defaults to one call per language (tested separately)."""
    monkeypatch.setenv("RASHIFAL_SPLIT_LANGUAGES", "0")


def counts(summary):
    return {status: summary.count(status) for status in ("generated", "partial", "skipped", "failed")}


# ---- prompt --------------------------------------------------------------------------------------


def test_prompt_has_the_verbatim_rule_and_the_brief_json():
    verbatim = "Use ONLY the provided chart/transit data; do not calculate positions, dates or degrees yourself."
    assert INTERPRET_ONLY == verbatim and verbatim in SYSTEM_PROMPT
    for phrase in ("NOT a birth-chart", "Never predict or hint at death", "Do not write a disclaimer", "Marathi is not Hindi"):
        assert phrase in SYSTEM_PROMPT

    client = FakeRashifalClient()
    refresh(["weekly"], ["dhanu"], moment=NOW, client=client)
    (call,) = client.calls
    refresh(["yearly"], ["mesha"], moment=NOW + dt.timedelta(days=40), client=client)
    assert client.calls[1]["system"] == call["system"]  # frozen prefix for every page and run (prompt caching)
    assert call["system"] == SYSTEM_PROMPT
    brief = build_brief("dhanu", "weekly", NOW)
    assert "<data>\n" + compact_json(brief) + "\n</data>" in call["user"]
    assert brief_from_prompt(call["user"]) == brief
    assert "Dhanu rashi" in call["user"] and "2026-09-21 to 2026-09-27" in call["user"]
    assert "English (`en`), Hindi (`hi`), Marathi (`mr`)" in call["user"]
    assert call["schema"] == rashifal_schema(("en", "hi", "mr"))
    assert list(call["schema"]["properties"]) == ["en", "hi", "mr"] and call["schema"]["additionalProperties"] is False
    assert "rejected" in build_user_prompt(brief, ("en",), ["[en] overview: bad"]) and "[en] overview: bad" in \
        build_user_prompt(brief, ("en",), ["[en] overview: bad"])


def test_languages_setting(monkeypatch):
    assert config.languages() == ("en", "hi", "mr")
    monkeypatch.setenv("RASHIFAL_LANGUAGES", "mr, xx")
    assert config.languages() == ("en", "mr")  # en always, unknown ignored
    monkeypatch.setenv("RASHIFAL_MODEL", "claude-sonnet-5")
    settings = config.get_rashifal_settings()
    assert config.client_settings(settings).model == "claude-sonnet-5" and config.client_settings(settings).effort == "medium"
    client = FakeRashifalClient()
    refresh(["today"], ["mesha"], moment=NOW, client=client)
    assert list(client.calls[0]["schema"]["properties"]) == ["en", "mr"]
    assert store.get_page("mesha", "today")["languages"] == ["en", "mr"]


# ---- the done-when behaviour ---------------------------------------------------------------------


def test_refresh_populates_all_60_then_skips_then_force_changes_content_not_urls(monkeypatch):
    clock = iter(dt.datetime(2026, 9, 21, 5, 0, tzinfo=dt.timezone.utc) + dt.timedelta(seconds=n) for n in range(10_000))
    monkeypatch.setattr(generate, "_utcnow", lambda: next(clock))
    client = FakeRashifalClient()

    first = refresh(moment=NOW, client=client)
    assert counts(first) == {"generated": 60, "partial": 0, "skipped": 0, "failed": 0} and first.ok
    assert len(client.calls) == 60  # exactly one AI call per page, all languages in it
    assert sorted(store.list_pages()) == sorted(ALL)
    before = {key: store.get_page(*key) for key in ALL}
    assert all(page["languages"] == ["en", "hi", "mr"] and page["model"] == "fake-model" for page in before.values())
    assert before[("mesha", "weekly")]["period_start"] == "2026-09-21" and before[("mesha", "weekly")]["period_end"] == "2026-09-27"
    assert before[("mesha", "yearly")]["period_end"] == "2026-12-31"   # the calendar year, not twelve rolling months
    assert first.cost_usd > 0 and before[("mesha", "today")]["meta"]["usage"]["output_tokens"] == 1500

    again = refresh(moment=NOW + dt.timedelta(hours=3), client=client)  # same windows: idempotent
    assert counts(again) == {"generated": 0, "partial": 0, "skipped": 60, "failed": 0} and len(client.calls) == 60

    forced = refresh(moment=NOW + dt.timedelta(hours=3), client=client, force=True)
    assert counts(forced)["generated"] == 60 and len(client.calls) == 120
    after = {key: store.get_page(*key) for key in ALL}
    assert sorted(after) == sorted(before)  # same 60 keys = same 60 URLs
    for key in ALL:
        assert after[key]["content"] != before[key]["content"]
        assert after[key]["generated_at"] > before[key]["generated_at"]
        assert after[key]["first_published_at"] == before[key]["first_published_at"]
        assert after[key]["has_previous"] and after[key]["brief_hash"] == before[key]["brief_hash"]


def test_each_period_regenerates_only_when_its_window_rolls_over():
    client = FakeRashifalClient()
    refresh(moment=NOW, client=client)
    tuesday = refresh(moment=dt.datetime(2026, 9, 22, 0, 5, tzinfo=IST), client=client)
    assert [(o.period, o.status) for o in tuesday.outcomes if o.status == "generated"] == [("today", "generated")] * 12
    next_monday = refresh(moment=dt.datetime(2026, 9, 28, 0, 5, tzinfo=IST), client=client)
    assert {o.period for o in next_monday.outcomes if o.status == "generated"} == {"today", "weekly"}
    first_of_month = refresh(moment=dt.datetime(2026, 10, 1, 0, 5, tzinfo=IST), client=client)
    # yearly is NOT here any more: it is a calendar year now, so the 1st of a month rolls nothing for it.
    assert {o.period for o in first_of_month.outcomes if o.status == "generated"} == {"today", "monthly", "6-months"}
    assert store.get_page("kanya", "yearly")["period_start"] == "2026-01-01"

    # ... it rolls on 5 November, once, and to NEXT year - the early publish that catches "rashifal
    # 2027" while the searches for it are happening. The day before changes nothing.
    #
    # The day moved from the 20th so the rolling page turns over when the dated 2027 pages go live;
    # with the old date the site contradicted itself for a fortnight.
    eve = refresh(moment=dt.datetime(2026, 11, 4, 0, 5, tzinfo=IST), client=client)
    assert "yearly" not in {o.period for o in eve.outcomes if o.status == "generated"}
    turnover = refresh(moment=dt.datetime(2026, 11, 5, 0, 5, tzinfo=IST), client=client)
    assert "yearly" in {o.period for o in turnover.outcomes if o.status == "generated"}
    assert store.get_page("kanya", "yearly")["period_start"] == "2027-01-01"
    assert store.get_page("kanya", "yearly")["period_end"] == "2027-12-31"
    # and then not again for a year: the 1st of January is not a turnover any more
    new_year = refresh(moment=dt.datetime(2027, 1, 1, 0, 5, tzinfo=IST), client=client)
    assert "yearly" not in {o.period for o in new_year.outcomes if o.status == "generated"}


def test_the_word_floor_is_the_same_standard_in_each_language_not_the_same_number():
    """One floor for three languages is not one standard.

    Measured on 60 stored pages holding all three languages written from the SAME brief - same facts,
    same sections - Marathi runs 0.51 of English's word count and Hindi 0.78. Marathi is agglutinative
    where Hindi is not: "सिंह राशीत" is one word for Hindi's three, "सिंह राशि में". So a flat 580-word
    6-month floor passed English, squeezed Hindi at 617, and FAILED MARATHI TWICE on the live test run
    of 2026-09-27, keeping the previous content - which would have repeated across all 12 rashis and
    both long periods on 1 October.

    Characters do not rescue it either: by the same measurement the character ratios are 0.66 and 0.56,
    as far apart as the word ratios. So the number scales and the standard stays put.
    """
    from app.rashifal.generate import _MIN_WORDS, min_words
    from app.rashifal.prompts import LANGUAGE_WORD_SCALE, TARGET_WORDS, target_words

    for period in _MIN_WORDS:
        assert min_words(period, "en") == _MIN_WORDS[period]
        assert min_words(period, "mr") < min_words(period, "hi") < min_words(period, "en"), period
        # THE INVARIANT: within a period the floor sits at the same fraction of the target in every
        # language. That is what "the same standard" means here - not the same number, and not a
        # judgement per language either. The fraction itself differs BETWEEN periods on purpose: the
        # long pages are held close to their target (~0.83) and today / weekly / monthly are left
        # loose, which was a deliberate decision not to buy depth on the cheap pages at the price of
        # retries on the frequent ones.
        # THIS USED TO ASSERT EQUAL RATIOS ACROSS LANGUAGES, and that invariant is what broke on
        # 4 December 2026. An equal floor-to-target ratio gives every language the same RELATIVE room
        # and therefore unequal ABSOLUTE room: monthly Marathi was asked for 357-434 words against a
        # 296 floor, 61 words of slack, where English had 120. A draft fifty words light is inside
        # English's range and under Marathi's floor - so Marathi was the language that failed, in
        # every period, and it had failed the same way on 27 September.
        #
        # What is asserted now is the thing that actually matters: no language is left with so little
        # room above its floor that an ordinary draft breaches it. The ask is lifted for Marathi only
        # (prompts.PROMPT_WORD_SCALE) while the floor stays on the measured 0.51
        # (prompts.LANGUAGE_WORD_SCALE), so the floor still means the same weight of reading in each
        # language and the prompt stops setting Marathi up to fail.
        slack = {code: target_words(period, code)[0] - min_words(period, code) for code in ("en", "hi", "mr")}
        assert min(slack.values()) >= 0.4 * max(slack.values()), (period, slack)
        assert all(value > 0 for value in slack.values()), (period, slack)
    # MONTHLY CHANGED CLASS WHEN IT CHANGED SHAPE. It was in the loose group with today and weekly,
    # on the reasoning that depth should not be bought on the cheap frequent pages at the price of
    # retries. A sixteen-section page regenerated once a MONTH is neither cheap nor frequent, so it
    # is now held close like the other long pages. The loose group is the two three-section ones.
    for period in ("6-months", "yearly", "monthly"):
        assert min_words(period, "en") / target_words(period, "en")[0] > 0.8, period
    for period in ("today", "weekly"):
        assert min_words(period, "en") / target_words(period, "en")[0] < 0.6, period

    # the case that failed live: Marathi produced 296-366 words against a floor of 580
    assert min_words("6-months", "mr") == 296 and min_words("6-months", "hi") == 452
    assert min_words("yearly", "mr") == 357

    # THE PADDING GUARD, which the old comment was right about: asking a language to write toward
    # another language's count is an instruction to produce filler, and `filler` is a blocking check,
    # so an ask set too high swaps a "too short" rejection for a "filler" one at the same price. The
    # ask may therefore sit ABOVE what the language naturally writes - that is the whole repair - but
    # not by more than a fifth of it, and never at or above English's count.
    from app.rashifal.prompts import PROMPT_WORD_SCALE

    assert target_words("yearly", "en") == TARGET_WORDS["yearly"]
    assert target_words("yearly", "mr")[1] < target_words("yearly", "hi")[1] < TARGET_WORDS["yearly"][1]
    assert LANGUAGE_WORD_SCALE["en"] == 1.0 and PROMPT_WORD_SCALE["en"] == 1.0
    for code in ("hi", "mr"):
        natural, asked = LANGUAGE_WORD_SCALE[code], PROMPT_WORD_SCALE[code]
        assert asked >= natural, f"{code}: asking for less than the language naturally writes"
        assert asked <= natural * 1.2, (
            f"{code}: the prompt asks for {asked / natural:.0%} of what the language writes "
            "unprompted; past about 120% that is an instruction to pad, and filler is blocking")


def test_an_own_sign_claim_in_rashifal_is_judged_against_the_window_not_a_birth_chart():
    """Rashifal has no birth chart, so the own-sign check had nothing to check against and rejected
    every such claim - including true ones. "शुक्र स्वतःच्या राशीत परतल्यावर" failed a live Marathi
    6-month page for kanya, and Shukra really does transit Tula, its own sign, inside that window.

    In rashifal the brief IS the scope: it lists the signs the graha actually visits, so the claim is
    falsifiable for a fast graha too - which is what the book's slow-graha-only rule exists to
    guarantee where the scope is years. A false claim still fails, which is the second half below.
    """
    import datetime as dt

    from app.ai.validator import check_text
    from app.rashifal.brief import build_brief
    from app.rashifal.generate import collect_facts
    from app.rashifal.periods import IST

    facts = collect_facts(build_brief("kanya", "6-months", dt.datetime(2026, 9, 27, 9, 0, tzinfo=IST)))
    assert not facts.natal_signs, "rashifal has no birth chart; that is the whole premise here"

    # Shukra transits Kanya and Tula in this window, and Tula is Shukra's
    assert check_text("शुक्र स्वतःच्या राशीत आहे.", facts) == []
    assert check_text("Shukra returns to its own sign.", facts) == []
    # Mangal (Mithuna, Simha) and Guru (Karka, Simha) never reach theirs
    for text in ("मंगळ स्वतःच्या राशीत आहे.", "गुरू स्वतःच्या राशीत आहे.", "Mangal is in its own sign."):
        assert [i.kind for i in check_text(text, facts)] == ["dignity"], text


def test_readings_differ_across_rashis_and_key_dates_come_from_the_brief():
    refresh(["weekly"], moment=NOW, client=FakeRashifalClient())
    pages = [store.get_page(rashi, "weekly") for rashi in RASHI_SLUGS]
    assert len({page["content"]["en"]["overview"] for page in pages}) == 12
    page = pages[0]
    event_ids = [event["id"] for event in page["brief"]["events"]]
    assert [item["event_id"] for item in page["content"]["en"]["key_dates"]] == event_ids[:3]
    assert set(page["content"]["en"]["key_dates"][0]) == {"event_id", "note"}  # no AI-written date anywhere


# ---- checks and failure handling -----------------------------------------------------------------


def _unsafe_everywhere(data, brief, call):
    for page in data.values():
        page["sections"]["health_wellbeing"].append("There is a risk of a heart attack this week.")
    return data


def test_unsafe_output_is_regenerated_once_then_the_previous_content_is_kept():
    good = FakeRashifalClient()
    refresh(["today"], ["mesha", "simha"], moment=NOW, client=good)
    before = store.get_page("mesha", "today")

    bad = FakeRashifalClient(mutate=_unsafe_everywhere)
    summary = refresh(["today"], ["mesha", "simha"], moment=NOW, client=bad, force=True)
    assert counts(summary)["failed"] == 2 and not summary.ok
    assert len(bad.calls) == 4  # one regeneration each, no more
    assert "forbidden topic (illness)" in bad.calls[2]["user"] and "rejected" in bad.calls[2]["user"]  # feedback sent
    assert "previous content kept" in summary.outcomes[0].detail
    assert store.get_page("mesha", "today") == before  # untouched: content, generated_at, everything


def test_unsafe_output_with_nothing_stored_publishes_nothing():
    summary = refresh(["today"], ["mesha"], moment=NOW, client=FakeRashifalClient(mutate=_unsafe_everywhere))
    assert counts(summary)["failed"] == 1 and store.get_page("mesha", "today") is None


def test_a_wrong_fact_is_sent_back_and_the_fixed_draft_is_published():
    def wrong_house_first_time(data, brief, call):
        if call == 1:
            saturn = next(p for p in brief["positions_at_start"] if p["graha"]["key"] == "Saturn")
            data["en"]["overview"] += f" Shani in your {saturn['house'] % 12 + 1}th house asks for patience."
        return data

    client = FakeRashifalClient(mutate=wrong_house_first_time)
    summary = refresh(["today"], ["kanya"], moment=NOW, client=client)
    assert counts(summary)["generated"] == 1 and summary.outcomes[0].attempts == 2 and len(client.calls) == 2
    assert "does not place Saturn in house" in client.calls[1]["user"]
    page = store.get_page("kanya", "today")
    assert page["meta"]["attempts"] == 2 and page["meta"]["usage"]["output_tokens"] == 3000  # both calls are paid for


def test_a_language_that_stays_unsafe_is_dropped_and_the_clean_ones_are_published():
    def hindi_unsafe(data, brief, call):
        data["hi"]["tip"] = "दुर्घटना से बचने के लिए नीलम पहनें।"
        return data

    summary = refresh(["today"], ["tula"], moment=NOW, client=FakeRashifalClient(mutate=hindi_unsafe))
    assert counts(summary) == {"generated": 0, "partial": 1, "skipped": 0, "failed": 0}
    page = store.get_page("tula", "today")
    assert page["languages"] == ["en", "mr"] and "hi" not in page["content"]
    assert "hi" in page["meta"]["dropped_languages"]
    # a partial page is not complete, so the next scheduled run fills in ONLY the missing language
    retry = FakeRashifalClient()
    assert counts(refresh(["today"], ["tula"], moment=NOW, client=retry))["generated"] == 1
    assert list(retry.calls[0]["schema"]["properties"]) == ["hi"] and "Languages: Hindi (`hi`)." in retry.calls[0]["user"]
    filled = store.get_page("tula", "today")
    assert filled["languages"] == ["en", "hi", "mr"]
    assert filled["content"]["en"] == page["content"]["en"] and filled["content"]["mr"] == page["content"]["mr"]  # untouched
    assert filled["first_published_at"] == page["first_published_at"] and not filled["has_previous"]
    assert filled["meta"]["languages_written"] == ["hi"] and filled["meta"]["merged_from"][0]["languages_written"] == ["en", "mr"]
    assert counts(refresh(["today"], ["tula"], moment=NOW, client=retry))["skipped"] == 1 and len(retry.calls) == 1


def test_structure_and_language_checks():
    brief = build_brief("mesha", "weekly", NOW)
    facts = collect_facts(brief)
    data = {code: write_page(brief, code, 1) for code in ("en", "hi", "mr")}
    assert all(not report["blocking"] for report in check_output(data, ("en", "hi", "mr"), brief, facts).values())

    broken = {code: write_page(brief, code, 1) for code in ("en", "hi", "mr")}
    broken["en"]["key_dates"] = [{"event_id": "e99", "note": "x"}]
    broken["en"]["overview"] += " Expect a change on 3 October 2026."
    broken["mr"] = write_page(brief, "hi", 1)  # Hindi passed off as Marathi
    broken["hi"]["sections"]["love_family"] = []
    report = check_output(broken, ("en", "hi", "mr"), brief, facts)
    assert any("e99" in message for message in report["en"]["blocking"])
    assert any("3 October 2026" in message for message in report["en"]["blocking"])
    assert any("contains Hindi" in message for message in report["mr"]["blocking"])
    assert any("love_family has no text" in message for message in report["hi"]["blocking"])
    assert check_output({"en": data["en"]}, ("en", "mr"), brief, facts)["mr"]["blocking"] == ["missing"]
    short = write_page(brief, "en", 1)
    short["overview"], short["sections"] = "Short.", {k: ["Short."] for k in short["sections"]}
    assert any("too short" in m for m in check_output({"en": short}, ("en",), brief, facts)["en"]["blocking"])


def test_one_failing_rashi_does_not_stop_the_rest():
    class Flaky(FakeRashifalClient):
        def generate_json(self, *, system, user, schema):
            if "Karka rashi" in user:
                self.calls.append({"user": user})
                raise AIUnavailable("Claude API error 568: overloaded")
            return super().generate_json(system=system, user=user, schema=schema)

    summary = refresh(["today"], moment=NOW, client=Flaky())
    assert counts(summary) == {"generated": 11, "partial": 0, "skipped": 0, "failed": 1} and not summary.ok
    failed = next(o for o in summary.outcomes if o.status == "failed")
    assert failed.rashi == "karka" and failed.attempts == 2 and "overloaded" in failed.detail
    assert store.get_page("karka", "today") is None and store.get_page("simha", "today") is not None


def test_no_api_key_generates_nothing_and_says_so(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    with pytest.raises(AINotConfigured):
        refresh(["today"], moment=NOW)
    assert store.list_pages() == {} and store.lease_info(LEASE_NAME) is None  # lease released

    import sys

    from scripts import rashifal_refresh

    monkeypatch.setattr(sys, "argv", ["rashifal_refresh.py", "--period", "all", "--force"])
    assert rashifal_refresh.main() == 2
    out = capsys.readouterr().out
    assert "NOTHING WAS GENERATED" in out and "ANTHROPIC_API_KEY" in out
    assert store.list_pages() == {}


def test_cli_reports_failures_with_a_non_zero_exit(monkeypatch, capsys):
    import sys

    from scripts import rashifal_refresh

    monkeypatch.setattr(generate, "ClaudeClient", lambda settings: FakeRashifalClient(mutate=_unsafe_everywhere))
    monkeypatch.setattr(sys, "argv", ["rashifal_refresh.py", "--period", "today", "--rashi", "mesha"])
    assert rashifal_refresh.main() == 1
    assert "1 FAILED" in capsys.readouterr().out
    monkeypatch.setattr(generate, "ClaudeClient", lambda settings: FakeRashifalClient())
    assert rashifal_refresh.main() == 0
    assert "1 generated" in capsys.readouterr().out
    assert rashifal_refresh.main() == 0 and "1 skipped" in capsys.readouterr().out
    monkeypatch.setattr(sys, "argv", ["rashifal_refresh.py", "--estimate"])
    assert rashifal_refresh.main() == 0
    out = capsys.readouterr().out
    assert "calls per day: 14.9" in out and "monthly" in out and "3-months" not in out and "claude-haiku-5-5" in out


# ---- store ---------------------------------------------------------------------------------------


def test_store_keeps_the_previous_version_and_can_roll_back():
    client = FakeRashifalClient()
    refresh(["today"], ["mesha"], moment=NOW, client=client)
    first = store.get_page("mesha", "today")
    assert not first["has_previous"] and store.rollback("mesha", "today") is False
    refresh(["today"], ["mesha"], moment=NOW, client=client, force=True)
    assert store.get_page("mesha", "today")["content"] != first["content"]
    assert store.rollback("mesha", "today") is True
    restored = store.get_page("mesha", "today")
    assert restored["content"] == first["content"] and restored["generated_at"] == first["generated_at"]
    with pytest.raises(ValueError):
        store.save_page("mesha", "daily", period_start="", period_end="", generated_at="", model="", brief_hash="",
                        content={"en": {"x": 1}}, brief={}, meta={})
    with pytest.raises(ValueError):
        store.save_page("mesha", "today", period_start="", period_end="", generated_at="", model="", brief_hash="",
                        content={}, brief={}, meta={})


# ---- lease / scheduler ---------------------------------------------------------------------------


def test_lease_allows_one_holder_until_it_expires():
    assert store.acquire_lease("x", "a", 60, now=1000) is True
    assert store.acquire_lease("x", "b", 60, now=1030) is False
    assert store.acquire_lease("x", "a", 60, now=1030) is True  # renewal by the owner
    assert store.acquire_lease("x", "b", 60, now=1089) is False
    assert store.acquire_lease("x", "b", 60, now=1091) is True  # expired: a crashed holder cannot block forever
    store.release_lease("x", "a")  # not the owner any more: no effect
    assert store.lease_info("x")["holder"] == "b"
    store.release_lease("x", "b")
    assert store.lease_info("x") is None


def test_refresh_refuses_to_run_twice_at_once():
    assert store.acquire_lease(LEASE_NAME, "another-worker", 600)
    client = FakeRashifalClient()
    with pytest.raises(RefreshBusy):
        refresh(["today"], ["mesha"], moment=NOW, client=client)
    assert client.calls == []
    store.release_lease(LEASE_NAME, "another-worker")
    assert counts(refresh(["today"], ["mesha"], moment=NOW, client=client))["generated"] == 1
    assert store.lease_info(LEASE_NAME) is None


def test_two_workers_starting_together_run_one_refresh():
    class Slow(FakeRashifalClient):
        def generate_json(self, **kwargs):
            time.sleep(0.05)
            return super().generate_json(**kwargs)

    client, results = Slow(), []

    def worker():
        try:
            results.append(refresh(["today"], moment=NOW, client=client))
        except RefreshBusy:
            results.append("busy")

    threads = [threading.Thread(target=worker) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results.count("busy") == 2 and len(client.calls) == 12  # 12 pages generated once, not 36 calls


def test_in_process_scheduler_is_opt_in_and_runs_in_ist(monkeypatch):
    assert scheduler.start_if_enabled() is None
    monkeypatch.setenv("RASHIFAL_SCHEDULER", "1")
    started = scheduler.start_if_enabled()
    try:
        assert scheduler.start_if_enabled() is started  # idempotent
        jobs = {job.id: job for job in started.get_jobs()}
        # TWO MORE JOBS SINCE 1 DEC 2026: tomorrow's reading is generated at 10:00 with a 13:00
        # retry, so a reel for it can be scheduled by hand the afternoon before, and the midnight
        # job then COPIES it rather than generating again. Same number of model calls a day, made
        # earlier - see generate.promote_dated_day.
        assert set(jobs) == {"rashifal-midnight", "rashifal-retry", "rashifal-startup",
                             "rashifal-day-ahead", "rashifal-day-ahead-retry"}
        after = dt.datetime(2026, 9, 21, 12, 0, tzinfo=IST)
        fire = jobs["rashifal-midnight"].trigger.get_next_fire_time(None, after)
        assert fire.astimezone(IST) == dt.datetime(2026, 9, 22, 0, 5, tzinfo=IST)
        # And the day-ahead jobs fire in IST at the hours they are meant to, not in UTC.
        ahead = jobs["rashifal-day-ahead"].trigger.get_next_fire_time(None, after)
        assert ahead.astimezone(IST) == dt.datetime(2026, 9, 22, 10, 0, tzinfo=IST)
        retry = jobs["rashifal-day-ahead-retry"].trigger.get_next_fire_time(None, after)
        assert retry.astimezone(IST) == dt.datetime(2026, 9, 21, 13, 0, tzinfo=IST)
    finally:
        scheduler.stop()
    calls = []
    monkeypatch.setattr(scheduler, "refresh", lambda: calls.append(1) or (_ for _ in ()).throw(RefreshBusy("held")))
    scheduler.run_once()  # a busy lease or an AI error never raises out of the scheduler thread
    monkeypatch.setattr(scheduler, "refresh", lambda: (_ for _ in ()).throw(AINotConfigured("no key")))
    scheduler.run_once()
    assert calls == [1]


# ---- batch mode ----------------------------------------------------------------------------------


def test_batch_is_the_default_for_big_rounds_and_small_runs_go_direct(monkeypatch):
    assert config.get_rashifal_settings().batch is True and config.get_rashifal_settings().model == "claude-haiku-5-5"
    small = FakeBatchClient()
    refresh(["today"], ["dhanu", "mesha", "simha"], moment=NOW, client=small)  # under BATCH_MIN_JOBS: direct calls
    assert small.batches == [] and len(small.calls) == 3 and store.get_page("dhanu", "today")["meta"]["batch"] is False
    monkeypatch.setenv("RASHIFAL_BATCH", "0")
    never = FakeBatchClient()
    refresh(["weekly"], moment=NOW, client=never)
    assert never.batches == [] and len(never.calls) == 12


def test_batch_mode_sends_one_batch_per_round(monkeypatch):

    def first_draft_of_mesha_is_unsafe(data, brief, call):
        if brief["rashi"]["name"] == "Mesha" and "fixed" not in seen:
            seen.add("fixed")
            data["en"]["tip"] = "Consult an astrologer about the lawsuit."
        return data

    seen: set = set()
    client = FakeBatchClient(mutate=first_draft_of_mesha_is_unsafe)
    summary = refresh(["today"], moment=NOW, client=client)
    assert counts(summary)["generated"] == 12
    assert [len(batch) for batch in client.batches] == [12]  # the 1-page retry round is called directly
    assert client.batches[0][0] == "mesha__today__en-hi-mr" and len(client.calls) == 13
    assert summary.batches == 1 and summary.calls == 13 and summary.usage["output_tokens"] == 13 * 1500
    assert {(r["rashi"], r["language"], r["attempt"]) for r in summary.rejections} == {("mesha", "en", 1)}  # 2 hits, 1 draft
    page = store.get_page("mesha", "today")
    assert page["meta"]["batch"] is True and page["meta"]["attempts"] == 2
    single = store.get_page("simha", "today")["meta"]["cost_estimate_usd"]
    monkeypatch.setenv("RASHIFAL_BATCH", "0")
    refresh(["today"], ["simha"], moment=NOW, client=FakeRashifalClient(), force=True)
    assert store.get_page("simha", "today")["meta"]["cost_estimate_usd"] == pytest.approx(single * 2)  # batch = 50%


class _StubBatches:
    def __init__(self, results):
        self.created, self._results, self._polls = None, results, 0

    def create(self, requests):
        self.created = requests
        return type("Batch", (), {"id": "msgbatch_1", "processing_status": "in_progress"})()

    def retrieve(self, batch_id):
        self._polls += 1
        return type("Batch", (), {"id": batch_id, "processing_status": "ended" if self._polls >= 2 else "in_progress"})()

    def results(self, batch_id):
        return iter(self._results)


def _entry(custom_id, kind, **fields):
    return type("Entry", (), {"custom_id": custom_id, "result": type("Result", (), {"type": kind, **fields})()})()


def _message(text='{"ok": true}', stop_reason="end_turn"):
    block = type("Block", (), {"type": "text", "text": text})()
    usage = type("Usage", (), {"input_tokens": 10, "output_tokens": 5, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0})()
    return type("Message", (), {"content": [block], "stop_reason": stop_reason, "model": "claude-opus-5", "usage": usage,
                                "_request_id": "req_b"})()


def test_split_languages_mode_builds_each_page_from_three_jobs(monkeypatch):
    monkeypatch.setenv("RASHIFAL_SPLIT_LANGUAGES", "1")
    client = FakeBatchClient()
    summary = refresh(["today"], ["mesha", "simha"], moment=NOW, client=client)
    # ONE BATCH PER MODEL, and every language now writes with the same one, so the six jobs arrive as a
    # single batch. This asserted TWO - Marathi's own model gave it its own batch - and that was a
    # consequence of the per-language default, not of split mode: the subject of this test is that each
    # page becomes three jobs, which is still exactly what it checks. Fewer batches is also one fewer
    # round trip per run. Order within the batch is the planner's: page, then language.
    assert client.batches == [["mesha__today__en", "mesha__today__hi", "mesha__today__mr",
                               "simha__today__en", "simha__today__hi", "simha__today__mr"]]
    assert all(list(schema["properties"]) in (["en"], ["hi"], ["mr"]) for schema in client.batch_schemas)
    assert counts(summary)["generated"] == 6 and store.get_page("mesha", "today")["languages"] == ["en", "hi", "mr"]
    first = store.get_page("mesha", "today")
    forced = refresh(["today"], ["mesha"], moment=NOW, client=client, force=True)  # a forced run replaces, never tops up
    again = store.get_page("mesha", "today")
    assert counts(forced)["generated"] == 3 and again["languages"] == ["en", "hi", "mr"] and again["has_previous"]
    assert all(again["content"][code] != first["content"][code] for code in ("en", "hi", "mr"))


def test_per_language_model_override(monkeypatch):
    monkeypatch.setenv("RASHIFAL_SPLIT_LANGUAGES", "1")
    monkeypatch.setenv("RASHIFAL_MODEL_MR", "claude-sonnet-5")
    settings = config.get_rashifal_settings()
    assert settings.split_languages and settings.model_for(("mr",)) == "claude-sonnet-5"
    assert settings.model_for(("hi",)) == "claude-haiku-5-5" == settings.model_for(("en", "hi", "mr"))
    made = {}

    class PerModel(FakeBatchClient):
        def __init__(self, client_settings):
            super().__init__(model=client_settings.model)
            made[client_settings.model] = self

    monkeypatch.setattr(generate, "ClaudeClient", PerModel)
    summary = refresh(["today"], ["mesha", "simha"], moment=NOW)
    assert set(made) == {"claude-haiku-5-5", "claude-sonnet-5"} and summary.batches == 2
    assert made["claude-sonnet-5"].batches == [["mesha__today__mr", "simha__today__mr"]]
    assert sorted(made["claude-haiku-5-5"].batches[0]) == ["mesha__today__en", "mesha__today__hi", "simha__today__en", "simha__today__hi"]
    assert store.get_page("mesha", "today")["languages"] == ["en", "hi", "mr"]
    monkeypatch.delenv("RASHIFAL_SPLIT_LANGUAGES")
    assert config.get_rashifal_settings().split_languages is True  # the production default


def test_every_language_gets_a_hub_summary():
    refresh(["today", "weekly"], moment=NOW, client=FakeRashifalClient())
    rows = store.hub_rows("today")
    assert set(rows) == set(RASHI_SLUGS) and set(store.hub_rows("weekly")) == set(RASHI_SLUGS) and store.hub_rows("yearly") == {}
    row = rows["tula"]
    assert row["period_start"] == "2026-09-21" and row["languages"] == ["en", "hi", "mr"]
    assert all(row["summaries"][code] and row["headlines"][code] for code in ("en", "hi", "mr"))
    assert len({rows[r]["summaries"]["hi"] for r in RASHI_SLUGS}) == 12

    def no_summary(data, brief, call):
        data["mr"]["summary"] = " "
        return data

    summary = refresh(["today"], ["tula"], moment=NOW, client=FakeRashifalClient(mutate=no_summary), force=True)
    assert summary.outcomes[0].status == "partial" and "summary is empty" in summary.outcomes[0].detail


def test_old_quarterly_rows_are_dropped_from_the_store():
    from app import db

    refresh(["monthly"], ["mesha"], moment=NOW, client=FakeRashifalClient())
    with db.transaction() as conn:
        conn.execute("UPDATE rashifal_pages SET period = '3-months'")
    db._ready.clear()  # a new process applies the schema script again
    assert store.list_pages() == {}


def test_claude_client_batch_wrapper(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    monkeypatch.setenv("RASHIFAL_MODEL", "claude-opus-5")
    client = ClaudeClient(config.client_settings(config.get_rashifal_settings()))
    error = type("Err", (), {"error": type("Inner", (), {"type": "invalid_request_error", "message": "bad schema"})()})()
    batches = _StubBatches([_entry("c", "expired"), _entry("b", "errored", error=error), _entry("a", "succeeded", message=_message()),
                            _entry("d", "succeeded", message=_message(stop_reason="refusal"))])
    client._client = type("SDK", (), {"messages": type("Messages", (), {"batches": batches})()})()
    polls = []
    items = [{"custom_id": cid, "system": "s", "user": f"u-{cid}", "schema": {"type": "object"}} for cid in "abcde"]
    results = client.generate_json_batch(items, poll_seconds=0, on_poll=lambda: polls.append(1))

    assert results["a"].data == {"ok": True} and results["a"].usage["output_tokens"] == 5
    assert type(results["b"]).__name__ == "AIBadOutput" and "bad schema" in str(results["b"])
    assert isinstance(results["c"], AIUnavailable) and type(results["d"]).__name__ == "AIBadOutput"
    assert isinstance(results["e"], AIUnavailable)  # missing from the results: never silently dropped
    assert len(polls) == 2
    first = batches.created[0]
    assert first["custom_id"] == "a" and first["params"]["model"] == "claude-opus-5"
    assert first["params"]["output_config"] == {"format": {"type": "json_schema", "schema": {"type": "object"}}, "effort": "medium"}
    # The cap is read from the settings, not pinned: it was raised from 16,000 to 32,000 after
    # adaptive thinking began counting against it. What this asserts is that the wrapper passes the
    # CONFIGURED cap through, which is the thing that could break.
    assert first["params"]["thinking"] == {"type": "adaptive"}
    assert first["params"]["max_tokens"] == config.get_rashifal_settings().max_tokens
    assert "fallbacks" not in first["params"] and "betas" not in first["params"]  # rejected by the Batches API
    assert first["params"]["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert client.generate_json_batch([]) == {}

    # THE DEFAULT NOW HAS THINKING AND EFFORT, and that is the whole point of the switch: Haiku 5.5 is
    # the first Haiku with either, so a request built for it must carry both. This test asserted the
    # opposite - that the default model gets neither - which is exactly the silent capability loss a
    # family-prefix check would have caused. Haiku 4.5 is still asserted below, because it still has
    # neither and the client must still know that.
    monkeypatch.delenv("RASHIFAL_MODEL")
    haiku55 = ClaudeClient(config.client_settings(config.get_rashifal_settings()))
    request = haiku55._request("s", "u", {"type": "object"})
    assert request["model"] == "claude-haiku-5-5"
    assert request["thinking"] == {"type": "adaptive"}
    assert request["output_config"]["effort"] == "medium"

    monkeypatch.setenv("RASHIFAL_MODEL", "claude-haiku-4-5")
    haiku45 = ClaudeClient(config.client_settings(config.get_rashifal_settings()))
    old_request = haiku45._request("s", "u", {"type": "object"})
    assert old_request["model"] == "claude-haiku-4-5" and "thinking" not in old_request
    assert old_request["output_config"] == {"format": {"type": "json_schema", "schema": {"type": "object"}}}


# ---- what the web layer and Phase 8 consume: URL slugs, titles, sitemap --------------------------------------


def test_url_vocabulary_per_language_tree():
    from app.rashifal.periods import URL_PERIOD_SLUGS, URL_RASHI_SLUGS, url_path

    assert url_path("en", "tula", "today") == "/horoscope/libra/today"
    assert url_path("hi", "tula", "today") == "/hi/rashifal/tula/aaj"
    assert url_path("mr", "simha", "monthly") == "/mr/rashi-bhavishya/singh/masik"
    assert url_path("hi", "kumbha", "6-months") == "/hi/rashifal/kumbh/6-mahine" and url_path("en", "meena", "yearly") == "/horoscope/pisces/yearly"
    assert (url_path("en"), url_path("hi"), url_path("mr")) == ("/horoscope", "/hi/rashifal", "/mr/rashi-bhavishya")
    assert url_path("hi", period="weekly") == "/hi/rashifal/saptahik" and url_path("en", period="weekly") == "/horoscope/weekly"
    assert list(URL_RASHI_SLUGS["hi"].values()) == ["mesh", "vrishabh", "mithun", "kark", "singh", "kanya", "tula", "vrishchik",
                                                    "dhanu", "makar", "kumbh", "meen"]  # the rashi slugs the URLs use
    assert list(URL_PERIOD_SLUGS["mr"].values()) == ["aaj", "saptahik", "masik", "6-mahine", "varshik"]
    urls = {url_path(code, rashi, period) for code in ("en", "hi", "mr") for rashi in RASHI_SLUGS for period in PERIOD_SLUGS}
    assert len(urls) == 180 and not any(ch.isdigit() for url in urls for ch in url.replace("6-m", ""))  # never date-stamped


def test_titles_and_h1s_are_code_in_each_languages_vocabulary():
    from app.rashifal import i18n

    # BOTH SCRIPTS, DEVANAGARI FIRST. The keyword map's example put the transliteration first; that is
    # what changed, and why: those pages ranked on page one and took 0.4-0.8% of their clicks, because
    # the Latin half filled the thirty characters a reader scanning a results page actually reads. The
    # phrase is still here and still matched - it simply no longer goes first.
    assert i18n.page_h1("tula", "today", "hi") == "तुला राशिफल आज (Tula Rashi Today)"
    assert i18n.page_title("tula", "today", "en") == "Libra Horoscope Today: Career, Money, Love"
    # The H1 leads with the rashi and the spelling is राशीभविष्य, the long ī the proprietor settled
    # on; see tests/test_pages_i18n.py for why the old assertion was the holding position.
    assert i18n.page_h1("tula", "today", "mr") == "तूळ राशी: आजचे राशीभविष्य (Tula Rashi Bhavishya)"
    keys = [(code, rashi, period) for code in ("en", "hi", "mr") for rashi in RASHI_SLUGS for period in PERIOD_SLUGS]
    for make in (i18n.page_title, i18n.page_h1, i18n.page_meta):
        assert len({make(rashi, period, code) for code, rashi, period in keys}) == 180
    for code, rashi, period in keys:
        title, h1, meta = (make(rashi, period, code) for make in (i18n.page_title, i18n.page_h1, i18n.page_meta))
        # THE SPACE IS FOLDED. Marathi writes the word both as राशीभविष्य and as "राशी भविष्य", and
        # the proprietor's own titles use each where it reads better. They are one word, so a check
        # that treated them as two would be counting typography rather than vocabulary.
        flat_title, flat_h1 = title.lower().replace(" ", ""), h1.lower().replace(" ", "")
        keyword = i18n.KEYWORD[code].replace(" ", "")
        assert keyword in flat_title and keyword in flat_h1 and 70 <= len(meta) <= 220
        assert not any(ch.isdigit() for ch in title.replace("6", "").replace("12", ""))  # permanent: no dates
        if code == "mr":
            assert "राशिफल" not in title + h1 + meta  # राशिफल is Hindi; Marathi says राशीभविष्य
        if code == "en":
            assert "rashifal" not in (title + h1).lower()
    assert i18n.rashi_names("simha") == {**i18n.rashi_names("simha"), "en": "Leo", "hi": "सिंह", "sanskrit": "Simha", "latin": "Singh"}
    assert i18n.rashi_names("tula")["mr"] == "तूळ"
    for code in ("en", "hi", "mr"):
        for period in ("today", "weekly"):
            assert i18n.hub_title(period, code) and i18n.hub_h1(period, code) and 70 <= len(i18n.hub_meta(period, code)) <= 220
    assert "Aaj Ka Rashifal" in i18n.hub_title("today", "hi") and "आजचे राशीभविष्य" in i18n.hub_h1("today", "mr")


def test_sitemap_helper_lists_180_pages_and_6_hubs(monkeypatch):
    from app.rashifal.sitemap import rashifal_hub_entries, rashifal_sitemap_entries

    monkeypatch.setenv("BASE_URL", "https://example.test/")
    monkeypatch.setattr(generate, "_utcnow", lambda: dt.datetime(2026, 9, 20, 18, 37, tzinfo=dt.timezone.utc))
    refresh(["today"], ["mesha"], moment=NOW, client=FakeRashifalClient())
    entries = rashifal_sitemap_entries(moment=NOW)
    assert len(entries) == 180 == len({entry["loc"] for entry in entries})
    first = entries[0]
    assert first["loc"] == "https://example.test/horoscope/aries/today" and first["lastmod"] == "2026-09-20T18:37:00+00:00"
    assert first["alternates"] == {"en": "https://example.test/horoscope/aries/today", "hi": "https://example.test/hi/rashifal/mesh/aaj",
                                   "mr": "https://example.test/mr/rashi-bhavishya/mesh/aaj",
                                   "x-default": "https://example.test/horoscope/aries/today"}
    assert entries[1]["lastmod"] == "2026-09-20T18:30:00+00:00" and entries[1]["changefreq"] == "weekly"  # nothing stored: window start
    assert entries[2]["lastmod"] == "2026-08-31T18:30:00+00:00"  # monthly window began 1 September IST
    assert [entry["language"] for entry in entries[::60]] == ["en", "hi", "mr"]
    hubs = rashifal_hub_entries(moment=NOW)
    assert [hub["loc"].removeprefix("https://example.test") for hub in hubs] == [
        "/horoscope", "/horoscope/weekly", "/hi/rashifal", "/hi/rashifal/saptahik", "/mr/rashi-bhavishya", "/mr/rashi-bhavishya/saptahik"]
    assert hubs[0]["lastmod"] == "2026-09-20T18:37:00+00:00" and hubs[1]["lastmod"] == "2026-09-20T18:30:00+00:00"


def test_every_section_key_carries_its_devanagari_label_in_the_schema():
    """B7. `career_money`, `love_family` and `health_wellbeing` are the only English words a model writing
    Marathi has in front of it at the moment it starts a section, and a review of the live pages found that
    English coming back out inside the prose.

    The keys are NOT renamed to neutral codes, which was the other option on the table. They are the stored
    page's keys, the template's anchor ids and the i18n heading keys in three languages, so renaming them is
    a migration of 60 stored pages to remove a word that
    `test_bracketed_latin_names_and_dandas_are_tidied_before_the_checks...` already proves is rejected when
    it appears. Naming each section in Devanagari costs nothing and removes the temptation at its source -
    and the label is the page's own heading, not a second invention that can drift from it."""
    sections = rashifal_schema(("mr",))["properties"]["mr"]["properties"]["sections"]["properties"]
    assert set(sections) == set(SECTION_IDS)
    for section_id, spec in sections.items():
        description = spec["description"]
        assert words.UI["mr"][section_id] in description, (section_id, description)
        assert words.UI["hi"][section_id] in description, (section_id, description)


def test_bracketed_latin_names_and_dandas_are_tidied_before_the_checks_instead_of_costing_a_regeneration():
    def glossy(data, brief, call):
        data["hi"]["overview"] = data["hi"]["overview"].replace("शनि ", "शनि (Shani) ", 1)
        data["mr"]["tip"] = "रोज संध्याकाळी दिवा लावा। शांत बसा।"
        return data

    client = FakeRashifalClient(mutate=glossy)
    summary = refresh(["today"], ["mesha"], moment=NOW, client=client)
    assert counts(summary)["generated"] == 1 and len(client.calls) == 1 and summary.rejections == []
    page = store.get_page("mesha", "today")
    assert "Shani" not in page["content"]["hi"]["overview"] and "शनि मीन" in page["content"]["hi"]["overview"]
    assert page["content"]["mr"]["tip"] == "रोज संध्याकाळी दिवा लावा. शांत बसा."

    def english_words(data, brief, call):
        data["hi"]["overview"] += " यह love और family का समय है।"
        return data

    assert refresh(["today"], ["simha"], moment=NOW, client=FakeRashifalClient(mutate=english_words)).outcomes[0].status == "partial"


# ---- Marathi quality -----------------------------------------------------------------------------
#
# Three defences, and they are not interchangeable. The BRIEF stops us handing the model the Hindi spelling
# and then blaming it; the GATE refuses the recurring Hindi substitutions; the MODEL is the only thing that
# helps with an invented word nobody has seen yet. The live readings failed on all three at once.


def test_the_brief_gives_marathi_its_own_spellings_for_the_grahas_and_signs():
    """The engine keeps ONE Devanagari spelling per graha and it is the Hindi one. The prompt tells the model
    to take names from the brief, so until the brief carried `devanagari_mr` the model was being instructed to
    write मंगल and गुरु in Marathi - which is exactly what the published pages did."""
    hindi_to_marathi = {"मंगल": "मंगळ", "शनि": "शनी", "गुरु": "गुरू", "राहु": "राहू", "केतु": "केतू", "तुला": "तूळ"}
    seen = {}

    def walk(node):
        if isinstance(node, list):
            return [walk(item) for item in node]
        if not isinstance(node, dict):
            return None
        for key in hindi_to_marathi:
            if node.get("devanagari") == key:
                seen[key] = node.get("devanagari_mr")
        return [walk(value) for value in node.values()]

    for rashi in ("tula", "mesha", "meena"):
        for period in ("today", "yearly"):
            walk(build_brief(rashi, period, NOW))
    assert seen, "no brief named any of the grahas or signs whose Marathi spelling differs"
    for hindi, marathi in hindi_to_marathi.items():
        if hindi in seen:
            assert seen[hindi] == marathi, f"the brief offers {seen[hindi]!r} for {hindi}, Marathi writes {marathi}"


def test_the_brief_and_the_rendered_page_agree_on_every_marathi_name():
    """Two places name a graha in Marathi - the brief the model writes from, and i18n, which the pages and the
    PDF render through. They are one mapping in i18n; this is what stops a second copy drifting from it."""
    from app.rashifal import i18n
    brief = build_brief("tula", "today", NOW)
    assert brief["rashi"]["devanagari_mr"] == i18n.rashi_name(brief["rashi"]["index"], "mr")
    for position in brief["positions_at_start"]:
        graha, sign = position["graha"], position["sign"]
        expected = i18n.graha_name(graha, "mr")
        assert graha.get("devanagari_mr", graha["devanagari"]) == expected, graha
        assert sign.get("devanagari_mr", sign["devanagari"]) == i18n.rashi_name(sign["index"], "mr"), sign


@pytest.mark.parametrize("wrong, names", [
    ("सदे साती", "साडेसाती"),          # the user-visible misspelling of Saturn's seven-and-a-half years
    ("गुरु", "गुरू"),                   # the Hindi spelling the brief used to hand over
    ("धीरे", "हळूहळू"),                 # Hindi adverb
    ("शिक्षा", "शिक्षण"),               # same word, different meaning: punishment, not education
    ("लांबमेय", "दीर्घकालीन"),          # not a word in any language
])
def test_hindi_and_invented_words_block_a_marathi_page_and_the_message_names_the_fix(wrong, names):
    """Blocking, not a warning: these went out to readers while the prompt was already asking for Marathi.
    The message carries the replacement because it is fed back to the model as retry feedback."""
    brief = build_brief("mesha", "weekly", NOW)
    facts = collect_facts(brief)
    page = write_page(brief, "mr", 1)
    page["overview"] += f" या काळात {wrong} लक्षात ठेवा."
    blocking = check_output({"mr": page}, ("mr",), brief, facts)["mr"]["blocking"]
    assert any(wrong in message for message in blocking), f"{wrong} was accepted: {blocking}"
    assert any(names in message for message in blocking), f"no replacement offered for {wrong}: {blocking}"


def test_good_marathi_passes_the_word_gate():
    """The control. A gate that rejects everything would satisfy the test above and be worthless, and the cost
    of a false positive here is real: two rejected attempts drop the language and the page loses its Marathi."""
    brief = build_brief("tula", "weekly", NOW)
    facts = collect_facts(brief)
    page = write_page(brief, "mr", 1)
    page["overview"] += (" तूळ राशीसाठी हा काळ संयमाचा आहे. गुरू आणि शनी यांच्या स्थितीमुळे कामात हळूहळू प्रगती होईल."
                         " शिक्षण, प्रवास आणि वैयक्तिक नात्यांकडे लक्ष द्या. मंगल कार्य पुढे ढकलण्याची गरज नाही.")
    assert not check_output({"mr": page}, ("mr",), brief, facts)["mr"]["blocking"]


def test_marathi_is_written_by_the_same_model_as_the_other_languages(monkeypatch):
    """THIS TEST USED TO ASSERT THE OPPOSITE, and the decision was reversed on measurement rather than
    on preference. Marathi ran on Sonnet 5 because its quality on the weaker model was not good enough.
    Then twelve Marathi pages were written by both and judged blind: Haiku 5.5 passed this checker 12/12
    against Sonnet's 9/12, both judges preferred it overall (9/12 and 7/12), it scored higher on language
    and markedly higher on length, faithfulness was identical at 4.54, and it costs a fifth as much.

    The quality lever still lives in the repository and an env var still wins, which is what the second
    half checks: nothing about the mechanism changed, only which model it points at."""
    for code in ("EN", "HI", "MR"):
        monkeypatch.delenv(f"RASHIFAL_MODEL_{code}", raising=False)
    settings = config.get_rashifal_settings()
    assert settings.model_for(("mr",)) == "claude-haiku-5-5"
    assert settings.model_for(("mr",)) == settings.model_for(("en",)) == settings.model
    monkeypatch.setenv("RASHIFAL_MODEL_MR", "claude-opus-5")
    assert config.get_rashifal_settings().model_for(("mr",)) == "claude-opus-5", "the env var must still win"


def test_regenerating_one_language_leaves_the_others_exactly_as_they_were(monkeypatch):
    """"Regenerate the Marathi" must not re-pay for English and Hindi, and must not blank them either. A job
    that writes a subset saves with merge=True, so the versions it did not write are left as they are.

    One client throughout: the fake numbers its runs by call count, so a fresh instance would rewrite the same
    text and the test would pass without proving anything changed."""
    monkeypatch.setenv("RASHIFAL_SPLIT_LANGUAGES", "1")
    client = FakeRashifalClient()
    refresh(["today"], ["mesha"], moment=NOW, client=client)
    before = store.get_page("mesha", "today")
    assert sorted(before["languages"]) == ["en", "hi", "mr"]
    calls_for_all_three = len(client.calls)

    summary = refresh(["today"], ["mesha"], moment=NOW, client=client, force=True, only_languages=("mr",))

    after = store.get_page("mesha", "today")
    assert summary.count("failed") == 0, summary.outcomes
    assert len(client.calls) == calls_for_all_three + 1, "a one-language run must make exactly one call"
    assert sorted(after["languages"]) == ["en", "hi", "mr"], "a language was lost"
    assert after["content"]["mr"] != before["content"]["mr"], "the Marathi was not rewritten"
    assert after["content"]["en"] == before["content"]["en"], "English was rewritten or blanked"
    assert after["content"]["hi"] == before["content"]["hi"], "Hindi was rewritten or blanked"


def test_one_language_runs_need_split_mode(monkeypatch):
    """Without split mode a single call writes every language, so there is no way to regenerate one of them -
    and silently regenerating all three would be a bill, not a bug report."""
    monkeypatch.setenv("RASHIFAL_SPLIT_LANGUAGES", "0")
    with pytest.raises(ValueError, match="SPLIT_LANGUAGES"):
        refresh(["today"], ["mesha"], moment=NOW, client=FakeRashifalClient(), only_languages=("mr",))


# ---- the output cap has to hold thinking as well as the page ------------------------------------

#: What one 6-months / yearly page actually spent, measured on claude-haiku-5-5 with a 40,000
#: ceiling on 2026-11-01 (rashi mesha, one language per call, as production splits them). These are
#: OUTPUT tokens and they include adaptive thinking, which counts against max_tokens.
MEASURED_OUTPUT_TOKENS = {("6-months", "en"): 14370, ("6-months", "hi"): 18495,
                          ("yearly", "en"): 17504}


def test_the_output_cap_clears_the_longest_page_with_headroom():
    """THE 1 NOVEMBER FAILURE, AS A TEST.

    max_tokens was set to 16,000 on 2026-09-21, when this ran on Haiku 4.5 - a model with no
    thinking, where the cap bounded the written page and nothing else. Rashifal moved to Haiku 5.5
    on 2026-10-20, adaptive thinking became live for the first time, thinking counts against the
    same cap, and nobody re-sized it.

    Nothing broke for eleven days because the long pages only regenerate on the 1st of a month. On
    1 November both scheduled runs failed: the client raises rather than publish truncated JSON, the
    pages kept their October content, and the live site went stale. Of the three measurements below,
    two are ABOVE the old cap.

    The assertion is headroom, not equality: the spend varies run to run - English came back at
    14,370 once and over 16,000 on the run that failed - so a cap that merely clears the highest
    number seen would fail again on a windier day.
    """
    from app.rashifal.config import get_rashifal_settings

    cap = get_rashifal_settings().max_tokens
    worst = max(MEASURED_OUTPUT_TOKENS.values())
    assert cap >= worst * 1.5, (
        f"max_tokens={cap} leaves no room over the measured worst case of {worst}; "
        f"thinking counts against this cap and the spend varies between runs")
    assert cap <= 128000, f"max_tokens={cap} exceeds what the model allows"


def test_a_response_stopped_on_max_tokens_raises_rather_than_publishing():
    """Truncated JSON must never reach a page. This is what turned the cap into failed pages rather
    than half-written ones, and it is the behaviour worth keeping."""
    import pytest

    from app.ai.client import AIBadOutput, ClaudeClient

    class _Stopped:
        stop_reason = "max_tokens"
        content = []
        model = "claude-haiku-5-5"
        usage = None
        _request_id = None

    client = ClaudeClient.__new__(ClaudeClient)
    with pytest.raises(AIBadOutput, match="max_tokens"):
        client._check_stop(_Stopped(), 16000)


def test_a_page_that_failed_is_not_treated_as_current_and_so_retries():
    """The failed pages need no operator action: the stored row still carries the PREVIOUS window's
    period_start, so is_current() is False and the next scheduled run picks them up."""
    from app.rashifal.generate import is_current
    from app.rashifal.periods import window_for
    import datetime as dt

    november = window_for("6-months", dt.datetime(2026, 11, 1, 6, 0, tzinfo=dt.timezone.utc))
    # `languages` is a LIST here, as store._page() returns it - a string would make set() a set of
    # characters and is_current() would answer False for every page on every run.
    october_row = {"period_start": window_for(
        "6-months", dt.datetime(2026, 10, 1, 6, 0, tzinfo=dt.timezone.utc)).key,
        "languages": ["en", "hi", "mr"]}
    assert not is_current(october_row, november, ("en", "hi", "mr"))
    # And a page that did get written is left alone.
    assert is_current({"period_start": november.key, "languages": ["en", "hi", "mr"]},
                      november, ("en", "hi", "mr"))
    # A page written in only some languages is not current either, so the gaps get filled.
    assert not is_current({"period_start": november.key, "languages": ["mr"]},
                          november, ("en", "hi", "mr"))


# ---- the year, once per calendar year the window touches -----------------------------------------

def _window_brief(period: str, moment):
    from app.rashifal.periods import window_for

    w = window_for(period, moment)
    return {"period": {"slug": period, "start": str(w.start.date()), "end": str(w.end.date())}}


def _page_with_years(*dates: str) -> dict:
    """A minimal page whose overview names these dates, for the year check only."""
    return {"headline": "a line", "overview": " ".join(f"On {d} something happens." for d in dates),
            "summary": "s", "tip": "t", "sections": {}, "key_dates": []}


@pytest.mark.parametrize("period, when, expected", [
    ("monthly", dt.datetime(2026, 11, 1, 6, tzinfo=dt.timezone.utc), 1),
    ("6-months", dt.datetime(2026, 11, 1, 6, tzinfo=dt.timezone.utc), 2),   # Nov 2026 - Apr 2027
    ("6-months", dt.datetime(2026, 6, 1, 6, tzinfo=dt.timezone.utc), 1),    # Jun - Nov 2026
    ("yearly", dt.datetime(2026, 11, 1, 6, tzinfo=dt.timezone.utc), 1),     # the 2026 page
    ("yearly", dt.datetime(2027, 1, 2, 6, tzinfo=dt.timezone.utc), 1),      # the 2027 page
    ("weekly", dt.datetime(2026, 12, 30, 6, tzinfo=dt.timezone.utc), 2),    # the New Year week
    ("today", dt.datetime(2026, 12, 31, 6, tzinfo=dt.timezone.utc), 1),
])
def test_how_many_calendar_years_a_window_touches(period, when, expected):
    """THE WINDOW'S END IS EXCLUSIVE and getting that wrong is invisible.

    A yearly 2026 page reads 2026-01-01 .. 2027-01-01; taking the year off `end` as given makes it
    look as if it ran into 2027 and allows it a mention of a year no date in it falls in. The last
    day the reader sees is the day before `end`.
    """
    from app.rashifal.generate import calendar_years

    assert calendar_years(_window_brief(period, when)) == expected


def test_the_allowance_grows_when_the_window_crosses_new_year():
    from app.rashifal.generate import max_same_year

    assert max_same_year(1) < max_same_year(2)
    assert max_same_year(1) >= 1, "a reading must be allowed to name its year at least once"


def test_a_six_months_page_may_name_each_year_once_across_a_year_boundary():
    """The correct shape for November 2026 to April 2027: the year on the first date of 2026 and on
    the first date of 2027, and on no other date."""
    from app.rashifal.generate import calendar_years, style_problems

    brief = _window_brief("6-months", dt.datetime(2026, 11, 1, 6, tzinfo=dt.timezone.utc))
    spans = calendar_years(brief)
    good = _page_with_years("15 November 2026", "2 December", "9 January 2027", "3 February",
                            "20 April")
    assert not [p for p in style_problems(good, "en", spans) if "the year" in p]


def test_the_year_after_every_date_is_still_rejected():
    """WHAT ACTUALLY HAPPENED ON 1 NOVEMBER 2026: 2027 thirteen to seventeen times per page.

    The first version of this test used six dates and called it the bad case, which passed - and
    rightly, because four mentions of a year on a window covering two of them is reasonable writing.
    A test whose "bad" example is milder than the real failure proves nothing. Thirteen is the
    number the live pages produced.
    """
    from app.rashifal.generate import calendar_years, style_problems

    brief = _window_brief("6-months", dt.datetime(2026, 11, 1, 6, tzinfo=dt.timezone.utc))
    bad = _page_with_years("15 November 2026", "2 December 2026",
                           *[f"{d} {m} 2027" for d, m in
                             ((9, "January"), (14, "January"), (3, "February"), (19, "February"),
                              (6, "March"), (11, "March"), (28, "March"), (2, "April"),
                              (9, "April"), (16, "April"), (20, "April"), (27, "April"),
                              (30, "April"))])
    problems = [p for p in style_problems(bad, "en", calendar_years(brief)) if "the year" in p]
    assert problems, "a year printed after every date must be refused"
    assert "calendar year" in problems[0], problems[0]
    assert "2027" in problems[0], problems[0]


def test_a_single_year_window_is_held_to_the_tighter_allowance():
    """A single-year window gets LESS room than one that crosses, which is the whole point of making
    the allowance depend on the span. The numbers come from the draft corpus, not from taste: see
    YEAR_MENTIONS_INSIDE_ONE_CALENDAR_YEAR for what happened when I picked them by judgement."""
    from app.rashifal.generate import calendar_years, max_same_year, style_problems

    brief = _window_brief("monthly", dt.datetime(2026, 11, 1, 6, tzinfo=dt.timezone.utc))
    spans = calendar_years(brief)
    assert spans == 1
    assert max_same_year(1) < max_same_year(2)

    allowed = max_same_year(spans)
    over = _page_with_years(*[f"{d} November 2026" for d in range(1, allowed + 6)])
    assert [p for p in style_problems(over, "en", spans) if "the year" in p]
    at_limit = _page_with_years(*[f"{d} November 2026" for d in range(1, allowed + 1)])
    assert not [p for p in style_problems(at_limit, "en", spans) if "the year" in p]


def test_a_yearly_page_in_january_is_held_to_one_calendar_year():
    """The proprietor's point: yearly would hit this in January. The 2027 page has dates in 2027
    only, so the year belongs on its first date and nowhere else."""
    from app.rashifal.generate import calendar_years, style_problems

    brief = _window_brief("yearly", dt.datetime(2027, 1, 2, 6, tzinfo=dt.timezone.utc))
    assert calendar_years(brief) == 1
    bad = _page_with_years(*[f"{d} {m} 2027" for d, m in
                             ((4, "January"), (22, "January"), (11, "March"), (30, "March"),
                              (2, "June"), (27, "July"), (9, "September"), (14, "October"),
                              (18, "November"), (29, "December"))])
    assert [p for p in style_problems(bad, "en", calendar_years(brief)) if "the year" in p]


def test_the_prompt_no_longer_tells_the_model_to_date_everything_with_a_year():
    """THE TWO INSTRUCTIONS CONTRADICTED EACH OTHER and the model obeyed the stronger, earlier one.
    One line said to write dates "as day, month name and four-digit year"; a later line asked for
    the year "once, where it is needed". That is why every long page repeated it."""
    from app.rashifal import prompts

    text = prompts.SYSTEM if isinstance(getattr(prompts, "SYSTEM", None), str) else ""
    text = text or "\n".join(v for v in vars(prompts).values() if isinstance(v, str))
    assert "GIVE THE YEAR ONCE PER CALENDAR YEAR" in text
    assert "day, month name and four-digit year" not in text, (
        "the contradicting instruction is back")


def test_a_long_periods_word_floor_stays_in_step_with_its_section_count():
    """A floor set for three sections does not fit sixteen.

    monthly's floor was 160 when monthly carried three sections. It stayed 160 when monthly grew to
    sixteen, which would have accepted ten words a section - and the only reason nothing shipped thin
    is that a monthly page regenerates when the month turns, so the next run had not happened yet.

    This pins the relationship rather than the number: a period with the long section list needs a
    floor that gives each section a sentence. The two three-section long periods are exempt by
    construction - their floors were set against three long sections, not a count.
    """
    from app.rashifal.generate import _MIN_WORDS
    from app.rashifal.prompts import LONG_SECTION_IDS, sections_for

    for period, floor in _MIN_WORDS.items():
        sections = sections_for(period)
        if sections != LONG_SECTION_IDS:
            continue
        per_section = floor / len(sections)
        assert per_section >= 20, (
            f"{period} asks for {len(sections)} sections but its floor is {floor} words "
            f"({per_section:.0f} a section) - that would accept rubble")


def test_the_refresh_estimator_targets_match_the_floors_it_is_estimating():
    """The cost table is only useful if its output guess tracks the pages being generated.

    _TARGET_WORDS said monthly was 400 words while monthly had become a sixteen-section, ~1,250-word
    page. The table therefore reported the OLD monthly price, understating that period's output by
    2.9x - a silent cost jump by construction, in the one tool meant to reveal them.

    Pinned as a floor relationship, not an equality: the target is what a page actually runs to, so
    it must be at least the minimum the generator will accept, in the longest language.
    """
    import importlib.util
    import sys
    from pathlib import Path

    from app.rashifal.generate import min_words

    # IMPORTED, NOT PARSED. The first version of this read the literal out of the source with a
    # regex, and stopped working the moment the table was derived from prompts.TARGET_WORDS instead
    # of typed - which is the very change that fixed it. A test that reads source breaks when the
    # code improves.
    path = Path(__file__).resolve().parents[1] / "scripts/rashifal_refresh.py"
    spec = importlib.util.spec_from_file_location("_refresh_for_test", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["_refresh_for_test"] = module
    spec.loader.exec_module(module)
    targets = module._TARGET_WORDS
    for period, target in targets.items():
        assert target >= min_words(period, "en"), (
            f"the estimator targets {target} words for {period} but the generator demands at least "
            f"{min_words(period, 'en')} - the cost table is reporting a page nobody writes")


# ---- the two 4 December rejections, as tests ----------------------------------------------------


def test_a_ratna_may_be_named_but_never_demanded():
    """4 DECEMBER: the checker rejected pages for naming a stone, and the proprietor wants ratna
    available as an upay. What must NOT come back with it is the reason stones were screened at all -
    "wear it or your career stalls", and anything with a price or a shop attached. allow_gemstone
    lifts exactly one category, so this test states which lines are now allowed and which are not."""
    from app.ai.safety import screen_text

    allowed = [
        "Coral is the stone tradition gives Mesha; a stone for a person is read from the whole chart.",
        "मेष राशीसाठी पोवळे पारंपरिक मानले जाते.",
        "मेष राशि के लिए मूंगा पारंपरिक है।",
    ]
    for line in allowed:
        assert not screen_text(line, allow_gemstone=True), line

    refused = [
        "Without this stone your career will not move.",
        "If you do not wear neelam the losses continue.",
        "Buy a 5-carat pukhraj for Rs 12,000 from our shop.",
        "रत्न घातल्याशिवाय प्रगती होणार नाही.",
    ]
    for line in refused:
        assert screen_text(line, allow_gemstone=True), line


def test_the_rashifal_checker_is_the_caller_that_allows_stones():
    """Not the whole site: app/ai/safety.py keeps naming stones blocked for every other caller. This
    pins that the rashifal path passes the flag, so a refactor cannot quietly restore the rejection."""
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "app" / "rashifal" / "generate.py").read_text(encoding="utf-8")
    assert "screen_text(text, allow_gemstone=True)" in source


def test_the_prompt_asks_for_the_whole_chart_caveat_with_any_stone():
    """A daily reading is built on the Moon sign, and the site's own gemstone note says a stone is
    chosen from the entire chart. So a named stone has to arrive as the SIGN's traditional stone with
    that caveat beside it, or the page contradicts what the rest of the site tells the same reader."""
    from app.rashifal.prompts import SYSTEM_PROMPT

    assert "ratna" in SYSTEM_PROMPT
    tip_rule = [line for line in SYSTEM_PROMPT.splitlines() if "ratna" in line or "whole birth chart" in line]
    joined = " ".join(tip_rule)
    assert "whole birth chart" in joined and "not from the Moon sign alone" in joined
    for banned in ("price", "shop", "yantra", "paid puja"):
        assert banned in SYSTEM_PROMPT.lower(), f"the prompt stopped forbidding {banned}"


def test_the_too_short_message_hands_back_the_count_it_measured():
    """A retry told only the floor is a fresh sample from the same distribution. The message carries
    the draft's own word count and the shortfall, and asks for substance rather than length - because
    `filler` is blocking, so "write more words" would swap one rejection for another."""
    from app.rashifal.generate import min_words, structure_problems

    page = {"headline": "शीर्षक", "summary": "एक दोन तीन", "overview": "थोडक्यात",
            "sections": {"career_money": ["अल्प"], "love_family": ["अल्प"], "health_wellbeing": ["अल्प"]},
            "tip": "उपाय", "key_dates": [], "faq": []}
    problems = structure_problems(page, "mr", {"period": {"slug": "monthly"}, "events": []})
    short = [problem for problem in problems if "too short" in problem]
    assert len(short) == 1, problems
    message = short[0]
    assert "words written" in message and str(min_words("monthly", "mr")) in message
    assert "SUBSTANCE" in message and "padding" in message


def test_a_language_that_fails_keeps_its_previous_reading_rather_than_vanishing():
    """4 DECEMBER, the proprietor's words: "a language must NEVER lose its reading".

    THE BUG. `merge` applies only when the stored brief_hash matches, so a forced regeneration onto a
    NEW brief replaces the row with whatever passed its checks. Two languages pass, the third is
    simply absent, and its page drops from a full reading to the engine's transit facts. No error, no
    blank page, nothing in the row to say it used to say more - from the row's point of view it had
    just been rewritten successfully, which is why this needed deciding rather than noticing.

    What must be true now: the old text is kept, the page is PARTIAL and not "generated" (keeping the
    text puts every language back, so the status would otherwise read as a clean rewrite), and meta
    records which languages are older than their siblings and the brief they were written for."""
    from app.rashifal.periods import window_for

    old_pages = {code: write_page(build_brief("kumbha", "today", NOW), code, 1) for code in ("en", "hi", "mr")}
    window = window_for("today", NOW)
    store.save_page(
        "kumbha", "today",
        period_start=window.start_date.isoformat(), period_end=window.end_date.isoformat(),
        generated_at="2026-12-01T00:00:00", model="test-model",
        brief_hash="a-brief-from-another-day", content=old_pages,
        brief=build_brief("kumbha", "today", NOW), meta={})
    before = store.get_page("kumbha", "today")
    assert sorted(before["content"]) == ["en", "hi", "mr"]

    def hindi_unsafe(data, brief, call):
        data["hi"]["tip"] = "दुर्घटना से बचने के लिए नीलम पहनें।"
        return data

    summary = refresh(["today"], ["kumbha"], moment=NOW, force=True,
                      client=FakeRashifalClient(mutate=hindi_unsafe))
    assert counts(summary) == {"generated": 0, "partial": 1, "skipped": 0, "failed": 0}

    after = store.get_page("kumbha", "today")
    assert sorted(after["content"]) == ["en", "hi", "mr"], "a language lost its reading"
    assert after["content"]["hi"] == before["content"]["hi"], "the kept Hindi is not the previous Hindi"
    assert after["content"]["en"] != before["content"]["en"], "English should have been rewritten"
    # the brief the kept text was written for, truncated to 12 - enough to tell two briefs apart
    assert after["meta"]["carried_languages"] == {"hi": "a-brief-from"}, after["meta"]["carried_languages"]
    assert "hi" in after["meta"]["dropped_languages"]

    outcome = summary.outcomes[0]
    assert outcome.status == "partial", "a carry must never read as a clean rewrite"
    assert outcome.detail.startswith("kept previous hi"), outcome.detail


def test_nothing_is_carried_when_there_was_nothing_to_carry():
    """The first generation of a page has no previous text, so a failing language is still absent -
    and `carried_languages` must stay empty rather than inventing a key, because the admin page and
    the failure e-mail both read its emptiness as "no language is older than the rest"."""
    def hindi_unsafe(data, brief, call):
        data["hi"]["tip"] = "दुर्घटना से बचने के लिए नीलम पहनें।"
        return data

    summary = refresh(["today"], ["dhanu"], moment=NOW, client=FakeRashifalClient(mutate=hindi_unsafe))
    assert counts(summary) == {"generated": 0, "partial": 1, "skipped": 0, "failed": 0}
    page = store.get_page("dhanu", "today")
    assert "hi" not in page["content"] and page["meta"]["carried_languages"] == {}
    assert not summary.outcomes[0].detail.startswith("kept previous")


def test_a_language_whose_every_attempt_fails_keeps_its_reading_when_jobs_are_split(monkeypatch):
    """THE GAP THE FIRST FIX LEFT, found by measuring rather than by reasoning.

    _publish's carry works inside one job that wrote several languages. But split_languages defaults
    to TRUE, so each language is its own job - and a job that fails every attempt publishes nothing
    and never reaches _publish. A SIBLING job saves, its brief has moved on so the save replaces the
    row instead of merging, and the failed language is dropped. That is how Hindi lost its monthly
    reading on 4 December while the outcome line still read "previous content kept".

    This test pins the end-of-run check: the row is compared with what it held before, and anything
    lost is written back."""
    # THE CONFIGURATION PRODUCTION RUNS, which this file's fixture turns OFF for every other test.
    # RASHIFAL_SPLIT_LANGUAGES defaults to 1 in app/rashifal/config.py, so the split path is what the
    # live site uses - and it was the untested one, which is why a language could be lost there
    # while the suite stayed green.
    import app.rashifal.config as rashifal_config

    monkeypatch.setenv("RASHIFAL_SPLIT_LANGUAGES", "1")
    assert rashifal_config.get_rashifal_settings().split_languages

    # THREE outcomes for ONE page, because split means one job per language - which is itself the
    # shape that made the lost language possible.
    first = refresh(["today"], ["makara"], moment=NOW, client=FakeRashifalClient())
    assert counts(first)["generated"] == 3
    before = store.get_page("makara", "today")
    assert sorted(before["content"]) == ["en", "hi", "mr"]

    def hindi_always_unsafe(data, brief, call):
        if "hi" in data:
            data["hi"]["tip"] = "दुर्घटना से बचने के लिए नीलम पहनें।"
        return data

    # THE SAME MOMENT AND THE SAME BRIEF, deliberately. I first wrote this with a later moment,
    # assuming the loss needed a changed brief to defeat the merge. It does not, and the measurement
    # said so: _publish passes merge_run_id, so the FIRST language to save in a new run replaces the
    # previous run's row rather than merging into it, and only languages that succeed in THIS run end
    # up present. So with split on, a language that fails every attempt loses its reading EVERY TIME -
    # not in an edge case involving brief drift.
    summary = refresh(["today"], ["makara"], moment=NOW, force=True,
                      client=FakeRashifalClient(mutate=hindi_always_unsafe))

    after = store.get_page("makara", "today")
    assert sorted(after["content"]) == ["en", "hi", "mr"], "Hindi lost its reading"
    assert after["content"]["hi"] == before["content"]["hi"], "the kept Hindi is not the previous Hindi"
    # THAT THE OTHERS WERE REWRITTEN is shown by the brief, not by comparing text: the fake client
    # writes the same words for the same rashi and period, so identical English proves nothing here.
    # A changed brief_hash proves the row was saved again from the later brief.
    assert after["meta"]["run_id"] != before["meta"]["run_id"], "the row was not rewritten at all"
    assert "hi" in (after["meta"].get("carried_languages") or {}), after["meta"].get("carried_languages")

    hindi = [outcome for outcome in summary.outcomes if "kept previous hi" in outcome.detail]
    assert len(hindi) == 1, [o.detail for o in summary.outcomes]
    assert hindi[0].status == "partial", "a page that kept an older language is not a clean rewrite"


def test_no_outcome_claims_previous_content_was_kept_without_checking():
    """The message "previous content kept" was printed by the failure path REGARDLESS of whether
    anything had been kept - true before languages were split per job, false after, and nobody
    noticed because the sentence sounded like reassurance. The claim now comes only from the code
    that compared the row with its own earlier content."""
    from pathlib import Path

    source = (Path(__file__).resolve().parents[1] / "app" / "rashifal" / "generate.py").read_text(encoding="utf-8")
    # The sentence still exists - but only inside _restore_lost_languages, which says it AFTER
    # comparing the row with what it held. What must never come back is the failure path asserting
    # it blindly, which was false whenever languages were split into separate jobs.
    assert "previous content kept" in source
    for marker in ('f"{job.last_error} - previous content kept"', 'f"{problems[0]} - previous content kept"'):
        assert marker not in source, f"the failure path claims it again without checking: {marker}"
    assert "kept previous" in source          # the other checked claim, for a language put back
