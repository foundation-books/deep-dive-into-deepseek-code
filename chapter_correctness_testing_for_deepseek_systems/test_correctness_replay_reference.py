#!/usr/bin/env python3
"""Dependency-light checks for the correctness replay reference."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from correctness_replay_reference import (
    ReplayCase,
    Tolerance,
    evaluate_replay,
    load_fixture,
    stable_hash,
)


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "replay_case.json"
    case, observed, metadata = load_fixture(fixture)
    result = evaluate_replay(case, observed, metadata)
    assert result["metadata"]["passed"] is True
    assert result["numerical"]["passed"] is True
    assert result["failure_class"] == "none"
    assert (
        result["case_sha256"]
        == evaluate_replay(case, observed, metadata)["case_sha256"]
    )
    assert stable_hash({"a": 1, "b": 2}) == stable_hash({"b": 2, "a": 1})

    metadata_failure = evaluate_replay(case, observed, {**metadata, "dtype": "bf16"})
    missing_metadata = evaluate_replay(case, observed, {})
    numerical_failure = evaluate_replay(case, [1.1, -1.0], metadata)
    both_failure = evaluate_replay(case, [1.1, -1.0], {**metadata, "dtype": "bf16"})
    assert metadata_failure["failure_class"] == "metadata"
    assert (
        missing_metadata["metadata"]["mismatches"]["dtype"]["observed"] == "<missing>"
    )
    assert numerical_failure["failure_class"] == "numerical"
    assert both_failure["failure_class"] == "both"

    exact_case = ReplayCase(
        "exact", "parser", {}, {"value": 7}, {"revision": "r1"}, None
    )
    assert (
        evaluate_replay(exact_case, {"value": 7}, {"revision": "r1"})["failure_class"]
        == "none"
    )
    assert (
        evaluate_replay(exact_case, {"value": 8}, {"revision": "r1"})["failure_class"]
        == "numerical"
    )

    literal_missing = ReplayCase(
        "literal", "metadata", {}, None, {"marker": "<missing>"}, None
    )
    assert evaluate_replay(literal_missing, None, {})["failure_class"] == "metadata"

    try:
        evaluate_replay(
            ReplayCase("bad", "vector", {}, [1.0], {}, Tolerance(0.0, 0.0)),
            [float("nan")],
            {},
        )
    except ValueError as exc:
        assert "finite" in str(exc)
    else:
        raise AssertionError("nonfinite replay output was accepted")

    for absolute, relative in ((float("inf"), 0.0), (0.0, float("nan"))):
        try:
            Tolerance(absolute, relative)
        except ValueError as exc:
            assert "finite" in str(exc)
        else:
            raise AssertionError("nonfinite replay tolerance was accepted")
    print("[OK] correctness oracle and replay checks passed")


if __name__ == "__main__":
    main()
