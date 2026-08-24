#!/usr/bin/env python3
"""Expose exact-answer and typed proof-check outcomes."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, cast

from math_prover_reference import (
    build_report,
    load_case,
    verify_lean_file,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-lean", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).parent
    case = load_case(root / "fixtures" / "math_prover_case.json")
    report = cast(dict[str, Any], build_report(case))
    answer_statuses = tuple(row["status"] for row in report["answer_rows"])
    proof_statuses = tuple(row["status"] for row in report["proof_rows"])

    assert report["expected_answer"] == 10
    assert answer_statuses == ("accepted", "incorrect", "error")
    assert proof_statuses == ("accepted", "failed", "incomplete", "timeout")

    print("answer statuses:", answer_statuses)
    print("proof statuses:", proof_statuses)
    if args.verify_lean:
        lean = verify_lean_file(root / "fixtures" / "percentage_difference.lean")
        print("optional Lean check:", lean)


if __name__ == "__main__":
    main()
