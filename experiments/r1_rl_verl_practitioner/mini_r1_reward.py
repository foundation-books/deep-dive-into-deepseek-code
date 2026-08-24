#!/usr/bin/env python3
# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/r1_rl_verl_practitioner/mini_r1_reward.py
"""Toy reward adapter for the Chapter 9 mini-R1 running example."""

from __future__ import annotations

import json
import re
import sys
from typing import Any


EXPECTED_PAIRS = {(5, 12), (12, 5)}
PAIR_RE = re.compile(r"\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)")
SUM_VERIFICATION_RE = re.compile(
    r"(?<![\d.+*/-])(?:5\s*\+\s*12|12\s*\+\s*5)\s*=\s*17(?!\d|\.\d)"
)
PRODUCT_VERIFICATION_RE = re.compile(
    r"(?<![\d.+*/-])(?:5\s*\*\s*12|12\s*\*\s*5)\s*=\s*60(?!\d|\.\d)"
)


def extract_pairs(response: str) -> set[tuple[int, int]]:
    """Extract integer pairs written as `(a,b)` from a response."""

    return {(int(left), int(right)) for left, right in PAIR_RE.findall(response)}


def score_response(
    response: str,
    *,
    expected_pairs: set[tuple[int, int]] | None = None,
    max_chars: int = 1200,
) -> dict[str, Any]:
    """Score the running pair prompt without executing untrusted code."""

    expected = EXPECTED_PAIRS if expected_pairs is None else expected_pairs
    pairs = extract_pairs(response)
    has_final_marker = "final" in response.lower() or "answer" in response.lower()
    has_verification = SUM_VERIFICATION_RE.search(response) is not None
    has_verification = (
        has_verification and PRODUCT_VERIFICATION_RE.search(response) is not None
    )
    correct = pairs == expected
    format_ok = has_final_marker and has_verification
    length_ok = len(response) <= max_chars
    parse_failed = not pairs
    reward = (
        0.0
        if parse_failed
        else float(correct) + 0.1 * float(format_ok) + 0.05 * float(length_ok)
    )
    reasons: list[str] = []
    if parse_failed:
        reasons.append("parse-failure")
    elif not correct:
        reasons.append("missing-or-wrong-ordered-pairs")
    if not format_ok:
        reasons.append("missing-final-marker-or-verification")
    if not length_ok:
        reasons.append("response-too-long")
    return {
        "correct": correct,
        "format_ok": format_ok,
        "length_ok": length_ok,
        "reward": round(reward, 4),
        "extracted_pairs": sorted([list(pair) for pair in pairs]),
        "reasons": reasons,
    }


def self_test() -> None:
    parsed = score_response(
        "Final answer: (5,12) and (12,5). Verification: 5+12=17 and 5*12=60."
    )
    if parsed["reward"] != 1.15 or parsed["reasons"]:
        raise AssertionError(f"positive reward fixture changed: {parsed}")
    parse_failure = score_response("No parseable ordered pair is present.")
    if (
        parse_failure["reward"] != 0.0
        or "parse-failure" not in parse_failure["reasons"]
    ):
        raise AssertionError(
            f"parse failures must receive zero reward: {parse_failure}"
        )
    false_verification = score_response(
        "Final answer: (5,12) and (12,5). Verification: 15+12=17 and 15*12=60."
    )
    if false_verification["format_ok"] or false_verification["reward"] != 1.05:
        raise AssertionError(
            "substring arithmetic must not earn verification credit: "
            f"{false_verification}"
        )


def compute_score(
    data_source: str | None = None,
    solution_str: str | None = None,
    ground_truth: Any | None = None,
    **_: Any,
) -> float:
    """Compatibility wrapper for frameworks that expect a scalar reward."""

    del data_source, ground_truth
    return score_response(solution_str or "")["reward"]


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args == ["--self-test"]:
        self_test()
        print("[OK] mini-R1 reward checks passed")
        return 0
    response = (
        " ".join(args)
        if args
        else ("Final answer: (5,12) and (12,5). Verification: 5+12=17 and 5*12=60.")
    )
    print(json.dumps(score_response(response), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
