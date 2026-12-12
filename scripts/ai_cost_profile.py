#!/usr/bin/env python3
"""What our reports actually cost to write, from the reports we have already written.

    .venv/bin/python scripts/ai_cost_profile.py [--dir var/reports] [--product kundali-report]

Every figure is measured, not estimated: each generated report stores its own per-call usage and
`cost_estimate_inr`, so this is arithmetic over what the API actually billed rather than a model of it.
Use it to price a new product - the marginal rate per thousand output tokens is the number that
transfers, because a new product's content length is the one thing we can estimate well.

PRINTS AGGREGATES ONLY. These files are real customers' reports: no sentence, name, date of birth or
chart detail is read into the output, and nothing here opens the `data` block at all.

WHAT IT TOLD US THE FIRST TIME, which is why it exists as a script and not a one-off command:

  * The marginal rate was Rs 1.14 per 1,000 output tokens, all-in - cached input and retries included.
  * The flagship's most expensive call was the most EFFICIENT per token. It costs four times a typical
    call because it writes four times as much, and I had already written down the wrong reason (its
    retries) before working that out.
  * The cache-warming call pays about twice everyone else's rate per output token, because it writes
    the ~18k-token prefix the other calls then read. That is the design working, not a fault.
"""

from __future__ import annotations

import argparse
import json
import pathlib
from collections import defaultdict


def profile(directory: pathlib.Path, product: str | None = None, min_calls: int = 2) -> dict:
    """Per-call token and cost figures across every stored report, plus the marginal rate."""
    out: dict[str, list[int]] = defaultdict(list)
    cost: dict[str, list[float]] = defaultdict(list)
    attempts: dict[str, int] = defaultdict(int)
    reports = 0
    by_language: dict[str, list[float]] = defaultdict(list)

    for path in sorted(directory.glob("*.json")):
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if product and report.get("product") != product:
            continue
        meta = report.get("meta") or {}
        calls = meta.get("calls") or []
        if len(calls) < min_calls:
            continue
        reports += 1
        total = 0.0
        for call in calls:
            usage = call.get("usage") or {}
            tokens = usage.get("output_tokens")
            if not tokens:
                continue
            key = str(call.get("call"))
            out[key].append(tokens)
            rupees = float(call.get("cost_estimate_inr") or 0.0)
            cost[key].append(rupees)
            total += rupees
            attempts[key] += max(0, (call.get("attempts") or 1) - 1)
        if total:
            by_language[report.get("language") or "?"].append(total)

    all_tokens = sum(sum(v) for v in out.values())
    all_cost = sum(sum(v) for v in cost.values())
    return {
        "reports": reports,
        "calls": sum(len(v) for v in out.values()),
        "retries": sum(attempts.values()),
        "output_tokens": all_tokens,
        "cost_inr": round(all_cost, 2),
        "per_1k_output_inr": round(1000 * all_cost / all_tokens, 3) if all_tokens else None,
        "per_report_inr": round(all_cost / reports, 2) if reports else None,
        "by_call": {
            key: {
                "runs": len(out[key]),
                "retries": attempts[key],
                "output_tokens_avg": round(sum(out[key]) / len(out[key])),
                "inr_avg": round(sum(cost[key]) / len(cost[key]), 2),
                "inr_per_1k_output": round(1000 * sum(cost[key]) / sum(out[key]), 2),
            }
            for key in sorted(out, key=lambda k: -sum(out[k]) / len(out[k]))
        },
        "by_language_inr_per_report": {
            lang: round(sum(totals) / len(totals), 2) for lang, totals in sorted(by_language.items())
        },
    }


def estimate(words: int, language: str, per_1k: float) -> float:
    """Rupees for a product of `words` words, at the measured marginal rate.

    Tokens per word differ by script, measured from the same reports: English runs about 2.1 output
    tokens a word, Devanagari about 3.8. Estimating in WORDS and converting is the right way round,
    because words are what a brief can actually specify.
    """
    per_word = 3.8 if language in ("hi", "mr") else 2.1
    return round(words * per_word / 1000 * per_1k, 2)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", default="var/reports")
    parser.add_argument("--product", default=None)
    parser.add_argument("--estimate-words", type=int, default=None,
                        help="price a planned product of this many words")
    args = parser.parse_args()

    data = profile(pathlib.Path(args.dir), args.product)
    if not data["reports"]:
        print("no reports with per-call usage found")
        return

    print(f"{data['reports']} reports, {data['calls']} calls, {data['retries']} retries "
          f"({100 * data['retries'] / max(1, data['calls']):.1f}%)")
    print(f"Rs {data['per_report_inr']} per report, "
          f"Rs {data['per_1k_output_inr']} per 1,000 output tokens")
    print(f"by language: {data['by_language_inr_per_report']}")
    print()
    print(f"{'call':<14}{'runs':>5}{'retries':>8}{'out tok':>9}{'Rs':>7}{'Rs/1k':>7}")
    for key, row in data["by_call"].items():
        print(f"{key:<14}{row['runs']:>5}{row['retries']:>8}{row['output_tokens_avg']:>9}"
              f"{row['inr_avg']:>7.2f}{row['inr_per_1k_output']:>7.2f}")

    if args.estimate_words:
        print()
        rate = data["per_1k_output_inr"]
        for lang in ("en", "hi", "mr"):
            print(f"a {args.estimate_words}-word product in {lang}: "
                  f"Rs {estimate(args.estimate_words, lang, rate)}")


if __name__ == "__main__":
    main()
