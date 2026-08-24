#!/usr/bin/env python3
"""Dependency-light checks for the canonical multimodal record."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from multimodal_record_reference import (
    CANONICAL_FIELDS,
    build_report,
    load_case,
    normalize_box,
    patch_positions,
    score_exact_count,
)


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "multimodal_record_case.json"
    case = load_case(fixture)
    report = build_report(case)
    assert set(case["understanding"]) == set(CANONICAL_FIELDS)
    assert set(case["generation"]) == set(CANONICAL_FIELDS)
    assert report["canonical_fields"] == list(CANONICAL_FIELDS)
    assert report["understanding"]["branch"] == "understand"
    assert report["generation"]["branch"] == "generate_ar"
    assert report["understanding"]["model_id"] == "book-authored-multimodal-fixture"
    assert report["generation"]["model_id"] == "book-authored-multimodal-fixture"
    assert report["understanding"]["scoring_contract"] == (
        "exact_count_after_normalization"
    )
    assert report["generation"]["scoring_contract"] == "shelf_prompt_rubric"
    assert report["understanding"]["source_shape"] == [1600, 960]
    assert report["understanding"]["image_sha256"] == (
        "2bdd52fe70185ba1505d24577bae12360fd368363aba6c4e0418fe9a3612be2f"
    )
    assert report["understanding"]["visual_positions"] == 576
    assert report["understanding"]["model_facing_positions"] == 658
    assert report["understanding"]["score"] == "accepted"
    assert report["generation"]["output_type"] == "image"
    assert patch_positions(384, 384, 16) == 576
    assert normalize_box((58, 40, 170, 220), 400, 300) == (
        0.145,
        40 / 300,
        0.425,
        220 / 300,
    )
    assert score_exact_count(" 2. ", {2}) == "accepted"
    assert score_exact_count("three", {2}) == "incorrect"
    assert score_exact_count("several", {2}) == "invalid"
    bad_hash = deepcopy(case)
    bad_hash["understanding"]["input_artifacts"][0]["sha256"] = "short"
    try:
        build_report(bad_hash)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid image hash was accepted")
    bad_branch = deepcopy(case)
    bad_branch["generation"]["branch"] = "understand"
    try:
        build_report(bad_branch)
    except ValueError:
        pass
    else:
        raise AssertionError("incompatible generation branch was accepted")
    extra_field = deepcopy(case)
    extra_field["understanding"]["task_type"] = "legacy_vqa"
    try:
        build_report(extra_field)
    except ValueError:
        pass
    else:
        raise AssertionError("non-canonical record field was accepted")
    print("[OK] canonical multimodal record checks passed")


if __name__ == "__main__":
    main()
