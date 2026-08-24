#!/usr/bin/env python3
"""Dependency-light checks for the EPLB placement reference."""

from __future__ import annotations

import math
from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from eplb_placement_reference import (
    Placement,
    allocate_replica_counts,
    balance_metrics,
    build_placement,
    build_report,
    load_case,
    validate_placement,
)


def check_replica_budget_sweep() -> None:
    expected_maximums = (
        70.0,
        55.0,
        56.66666666666667,
        55.5,
        55.33333333333333,
        55.89285714285714,
        55.22222222222222,
        55.142857142857146,
    )
    for physical_slots, expected_maximum in zip(
        range(4, 33, 4), expected_maximums, strict=True
    ):
        _, placement = build_placement([70, 60, 50, 40], physical_slots, 4)
        metrics = balance_metrics(placement.device_loads)
        assert math.isclose(metrics["mean"], 55.0, abs_tol=1e-12)
        assert math.isclose(metrics["maximum"], expected_maximum, abs_tol=1e-12)


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "placement_case.json"
    report = build_report(load_case(fixture))
    placement = report["placement"]
    assert placement["logcnt"] == (2, 2, 2, 2)
    assert placement["device_loads"] == (55.0, 55.0, 55.0, 55.0)
    assert report["balance"]["max_over_mean"] == 1.0
    assert report["balance"]["coefficient_of_variation"] == 0.0
    assert allocate_replica_counts([100, 1], 3) == (2, 1)
    check_replica_budget_sweep()

    stale = Placement(
        devices=((0,), (1,)),
        device_loads=(1.0, 1.0),
        phy2log=(0, 1),
        log2phy=((1,), (0,)),
        logcnt=(1, 1),
    )
    try:
        validate_placement(stale)
    except ValueError as exc:
        assert "does not map back" in str(exc)
    else:
        raise AssertionError("stale inverse placement was accepted")

    duplicate_inverse = Placement(
        devices=((0,), (1,)),
        device_loads=(1.0, 1.0),
        phy2log=(0, 0),
        log2phy=((0, 0),),
        logcnt=(2,),
    )
    try:
        validate_placement(duplicate_inverse)
    except ValueError as exc:
        assert "every physical slot exactly once" in str(exc)
    else:
        raise AssertionError("duplicate inverse slot was accepted")

    for loads, slots in (([1, 2], 1), ([0, 0], 2)):
        try:
            allocate_replica_counts(loads, slots)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid replica allocation was accepted")
    print("[OK] EPLB placement reference checks passed")


if __name__ == "__main__":
    main()
