#!/usr/bin/env python3
"""Dependency-light checks for long-context workload records."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from long_context_record_reference import (
    admission_record,
    build_report,
    grade_atlas_output,
    load_case,
    prefix_reuse_totals,
    validate_instance,
)


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "long_context_record_case.json"
    case = load_case(fixture)
    report = build_report(case)
    assert report["prefix_reuse"] == {
        "prompt": 50000,
        "reused": 36000,
        "prefilled": 14000,
    }
    assert report["admission"]["admitted"] is False
    assert report["admission"]["overflow_gib"] == 4.0
    assert report["fairness"]["short_tail_pass"] is False
    assert report["fairness"]["long_progress_pass"] is True
    assert report["position_summary"]["front"]["joint_rate"] == 1.0
    assert report["position_summary"]["middle"]["retrieval_rate"] == 0.0
    assert report["position_summary"]["end"]["synthesis_rate"] == 0.0
    assert prefix_reuse_totals(4000, 1000, 10)["prefilled"] == 14000
    assert admission_record(64.0, 48.0, 12.0)["admitted"] is True
    score = grade_atlas_output(
        "ATLAS-CEDAR-17 and ATLAS-PACK-04: 444 calibrated sensors",
        ["ATLAS-CEDAR-17", "ATLAS-PACK-04"],
        ["ATLAS-CEDAR-Q1"],
        "444 calibrated sensors",
    )
    assert score == {"retrieval": True, "synthesis": True, "joint": True}
    try:
        validate_instance(
            {
                "document_tokens": 10,
                "evidence_positions": [5],
                "distractor_positions": [5],
                "required_records": ["A"],
                "distractor_records": ["B"],
                "required_answer": "x",
            }
        )
    except ValueError:
        pass
    else:
        raise AssertionError(
            "overlapping evidence and distractor positions were accepted"
        )
    print("[OK] long-context workload-record checks passed")


if __name__ == "__main__":
    main()
