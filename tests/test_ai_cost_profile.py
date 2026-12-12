"""The cost profiler: arithmetic over stored usage, tested on synthetic reports only."""

import json

import pytest

from scripts.ai_cost_profile import estimate, profile


def _report(tmp_path, name, *, language="en", product="kundali-report", calls=()):
    path = tmp_path / f"{name}.json"
    path.write_text(json.dumps({
        "product": product,
        "language": language,
        "meta": {"calls": [
            {"call": key, "attempts": attempts, "cost_estimate_inr": rupees,
             "usage": {"output_tokens": tokens, "input_tokens": 1000}}
            for key, attempts, rupees, tokens in calls
        ]},
    }), encoding="utf-8")
    return path


def test_the_marginal_rate_is_cost_over_output_tokens(tmp_path):
    """The number that transfers to a new product, because content length is the one thing a brief
    can actually specify."""
    _report(tmp_path, "a", calls=[("A", 1, 10.0, 10_000), ("B", 1, 5.0, 5_000)])
    _report(tmp_path, "b", calls=[("A", 1, 10.0, 10_000), ("B", 1, 5.0, 5_000)])
    data = profile(tmp_path)
    assert data["reports"] == 2
    assert data["output_tokens"] == 30_000
    assert data["cost_inr"] == 30.0
    assert data["per_1k_output_inr"] == 1.0
    assert data["per_report_inr"] == 15.0


def test_retries_are_counted_per_call_not_per_report(tmp_path):
    """A call that ran four times is three retries. Reading `attempts` as the count rather than the
    excess would report every successful call as a retry."""
    _report(tmp_path, "a", calls=[("A", 1, 1.0, 1_000), ("B", 4, 4.0, 1_000)])
    data = profile(tmp_path)
    assert data["retries"] == 3
    assert data["by_call"]["B"]["retries"] == 3
    assert data["by_call"]["A"]["retries"] == 0


def test_a_long_call_is_not_mistaken_for_an_expensive_one(tmp_path):
    """THE ERROR THIS SCRIPT CAUGHT IN MY OWN REASONING. I called the flagship's priciest call
    expensive because it retried; it is four times the cost because it writes four times as much,
    and its rate per token is the LOWEST of any call. Cost per call and cost per token have to be
    reported side by side or that mistake is always available."""
    _report(tmp_path, "a", calls=[("long", 1, 12.0, 12_000), ("short", 1, 4.0, 2_000)])
    data = profile(tmp_path)
    assert data["by_call"]["long"]["inr_avg"] > data["by_call"]["short"]["inr_avg"]
    assert data["by_call"]["long"]["inr_per_1k_output"] < data["by_call"]["short"]["inr_per_1k_output"]


def test_a_product_filter_keeps_other_products_out(tmp_path):
    # Two calls each: `profile` skips single-call reports by default, which is what `min_calls` is for.
    _report(tmp_path, "a", product="kundali-report",
            calls=[("A", 1, 10.0, 10_000), ("B", 1, 5.0, 5_000)])
    _report(tmp_path, "b", product="numerology-report",
            calls=[("A", 1, 1.0, 500), ("B", 1, 1.0, 500)])
    assert profile(tmp_path, product="kundali-report")["reports"] == 1
    assert profile(tmp_path)["reports"] == 2


def test_devanagari_is_priced_by_its_own_tokens_per_word():
    """Measured from the same reports: English runs about 2.1 output tokens a word and Devanagari
    about 3.8. Pricing both at one rate per word understates a Hindi or Marathi report by nearly
    half, which is the shape of the error I made this morning."""
    rate = 1.14
    assert estimate(11_000, "en", rate) == pytest.approx(26.3, abs=0.5)
    assert estimate(11_000, "hi", rate) == pytest.approx(47.6, abs=0.5)
    assert estimate(11_000, "mr", rate) == estimate(11_000, "hi", rate)
    assert estimate(11_000, "mr", rate) > 1.7 * estimate(11_000, "en", rate)


def test_reports_with_no_per_call_usage_are_skipped_not_counted_as_free(tmp_path):
    """A report whose calls carry no usage would otherwise drag the average towards zero and make
    everything look cheaper than it is."""
    _report(tmp_path, "good", calls=[("A", 1, 10.0, 10_000), ("B", 1, 5.0, 5_000)])
    (tmp_path / "empty.json").write_text(json.dumps({"product": "x", "meta": {"calls": []}}),
                                         encoding="utf-8")
    (tmp_path / "broken.json").write_text("{not json", encoding="utf-8")
    data = profile(tmp_path)
    assert data["reports"] == 1
    assert data["per_1k_output_inr"] == 1.0


def test_an_empty_directory_says_so_rather_than_dividing_by_zero(tmp_path):
    data = profile(tmp_path)
    assert data["reports"] == 0
    assert data["per_1k_output_inr"] is None and data["per_report_inr"] is None


def test_single_call_reports_are_skipped_by_default_and_can_be_included(tmp_path):
    """The flat products write one call. They are real costs but a different shape of product, so
    they are out of the default profile rather than silently averaged into the book's figures."""
    _report(tmp_path, "flat", calls=[("only", 1, 3.0, 3_000)])
    assert profile(tmp_path)["reports"] == 0
    assert profile(tmp_path, min_calls=1)["reports"] == 1
