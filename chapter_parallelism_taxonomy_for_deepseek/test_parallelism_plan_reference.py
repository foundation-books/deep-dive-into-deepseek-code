#!/usr/bin/env python3
"""Dependency-light checks for the parallelism ownership-plan reference."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from parallelism_plan_reference import (
    build_report,
    collective_volume,
    load_case,
    rank_coordinates,
    validate_group_family,
)


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "parallelism_plan_case.json"
    report = build_report(load_case(fixture))
    assert len(report["coordinates"]) == 8
    assert report["coordinates"][0] == {"rank": 0, "pp": 0, "tp": 0, "dp": 0}
    assert report["coordinates"][7] == {"rank": 7, "pp": 1, "tp": 1, "dp": 1}
    assert report["overlapping_degrees"] == {"ep": 4, "sp": 1}
    projection, optimizer, experts = report["sharded_objects"]
    assert projection["units_per_rank"] == 512
    assert projection["participants"] == (0, 2)
    assert optimizer["units_per_rank"] == 1024
    assert experts["units_per_rank"] == 2
    all_gather = report["collectives"][0]
    assert all_gather["aggregate_input_bytes"] == 1024
    assert all_gather["bytes_per_rank_output"] == 1024
    assert all_gather["aggregate_output_bytes"] == 2048

    try:
        rank_coordinates(8, {"dp": 2, "tp": 2})
    except ValueError as exc:
        assert "product" in str(exc)
    else:
        raise AssertionError("incomplete independent coordinate plan was accepted")
    try:
        validate_group_family(4, "bad", [[0, 1], [1, 2]])
    except ValueError as exc:
        assert "partition" in str(exc)
    else:
        raise AssertionError("overlapping ranks inside one group family were accepted")
    try:
        collective_volume(
            {
                "name": "bad",
                "operation": "reduce_scatter",
                "participants": [0, 1, 2],
                "bytes_per_rank": 10,
            }
        )
    except ValueError as exc:
        assert "divide" in str(exc)
    else:
        raise AssertionError("nondivisible reduce-scatter was accepted")
    print("[OK] parallelism ownership-plan reference checks passed")


if __name__ == "__main__":
    main()
