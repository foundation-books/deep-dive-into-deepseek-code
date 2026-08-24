#!/usr/bin/env python3
"""Dependency-light checks for exact answers and proof records."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from math_prover_reference import (
    build_report,
    classify_proof_record,
    extract_one_boxed_integer,
    load_case,
    score_exact_answer,
)


def main() -> None:
    root = Path(__file__).parent
    case = load_case(root / "fixtures" / "math_prover_case.json")
    report = build_report(case)
    assert [row["status"] for row in report["answer_rows"]] == [
        "accepted",
        "incorrect",
        "error",
    ]
    assert [row["status"] for row in report["proof_rows"]] == [
        "accepted",
        "failed",
        "incomplete",
        "timeout",
    ]
    assert extract_one_boxed_integer(r"Final: \boxed{-10}") == -10
    assert score_exact_answer(r"Trace wrong; final \boxed{10}", 10) == "accepted"
    assert (
        classify_proof_record(
            {
                "return_code": 0,
                "complete": True,
                "timed_out": False,
                "errors": [],
                "sorries": ["sorry"],
            }
        )
        == "incomplete"
    )
    for invalid in (r"no box", r"\boxed{10} and \boxed{11}", r"\boxed{1+9}"):
        try:
            extract_one_boxed_integer(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid boxed answer was accepted")
    lean_text = (root / "fixtures" / "percentage_difference.lean").read_text(
        encoding="utf-8"
    )
    assert "theorem percentage_difference" in lean_text
    assert "sorry" not in lean_text.lower()
    print("[OK] math-and-prover companion checks passed")


if __name__ == "__main__":
    main()
