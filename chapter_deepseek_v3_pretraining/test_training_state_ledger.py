#!/usr/bin/env python3
"""Dependency-light checks for the V3 pretraining state ledger."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from training_state_ledger_reference import (
    build_report,
    load_case,
    missing_checkpoint_fields,
    stored_parameter_count,
    validate_routing,
)


def expect_value_error(callable_object: object) -> None:
    try:
        callable_object()
    except ValueError:
        return
    raise AssertionError("invalid input was accepted")


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "training_state_case.json"
    report = build_report(load_case(fixture))
    assert report["stored_parameters"] == 184
    assert report["route_assignments"] == 24
    assert report["rows_bytes"] == {
        "parameters": 368,
        "gradients": 368,
        "optimizer": 1472,
        "activations": 192,
        "dispatch": 480,
        "combine": 384,
        "temporary": 128,
    }
    assert report["communication_peak_bytes"] == 480
    assert report["logical_peak_bytes"] == 3008
    assert report["optimizer_bytes_per_shard"] == 368
    assert missing_checkpoint_fields(["parameters", "optimizer"]) == (
        "scheduler",
        "rng",
        "data",
        "metadata",
    )
    assert stored_parameter_count(64, 16, 8, [24, 24, 24, 24]) == 184
    expect_value_error(lambda: validate_routing(12, 2, [6, 5, 7, 5]))
    expect_value_error(lambda: stored_parameter_count(64, 16, 8, []))
    print("[OK] V3 pretraining state-ledger checks passed")


if __name__ == "__main__":
    main()
