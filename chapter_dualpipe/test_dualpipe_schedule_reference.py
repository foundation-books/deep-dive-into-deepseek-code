#!/usr/bin/env python3
"""Dependency-light checks for the pipeline schedule checker."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from dualpipe_schedule_reference import (
    Action,
    audit_schedule,
    build_fill_drain_schedule,
    build_report,
    load_case,
)


def expect_rejection(actions: list[Action], message: str) -> None:
    try:
        audit_schedule(actions, 2)
    except ValueError as exc:
        assert message in str(exc)
    else:
        raise AssertionError("invalid schedule was accepted")


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "schedule_case.json"
    report = build_report(load_case(fixture))
    metrics = report["metrics"]
    assert metrics["stages"] == 4
    assert metrics["window_slots"] == 22
    assert metrics["useful_stage_slots"] == 64
    assert metrics["idle_stage_slots"] == 24
    assert round(metrics["bubble_fraction"], 6) == round(24 / 88, 6)
    assert metrics["maximum_live_activations"] == 32

    small = build_fill_drain_schedule(2, 2)
    assert audit_schedule(small, 2).useful_stage_slots == 8
    expect_rejection([Action("F", 1, 0, 0)], "precedes dependency")
    expect_rejection([Action("F", 0, 0, 0), Action("F", 0, 1, 0)], "multiple actions")
    expect_rejection([Action("F", 0, 0, 0), Action("F", 0, 0, 1)], "duplicate logical")
    expect_rejection([Action("F", 0, 0, 0)], "unfinished forward/backward")
    print("[OK] DualPipe schedule reference checks passed")


if __name__ == "__main__":
    main()
