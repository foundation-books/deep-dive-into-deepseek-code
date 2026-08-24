#!/usr/bin/env python3
"""Dependency-light checks for the TileKernels-style MoE route map."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from moe_route_map_reference import (
    aligned_segment_size,
    build_report,
    load_case,
    validate_route_identity,
)


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "moe_route_map_case.json"
    case = load_case(fixture)
    report = build_report(case)
    maps = report["maps"]
    assert [segment["valid"] for segment in maps["segments"]] == [2, 1, 2]
    assert [segment["end"] - segment["start"] for segment in maps["segments"]] == [
        4,
        4,
        4,
    ]
    assert maps["token_slot_to_pos"] == [[8, 0], [4, -1], [1, 9]]
    rounded_output = [
        [round(value, 6) for value in row] for row in report["token_order_output"]
    ]
    assert rounded_output == [[2.2, 22.0], [4.0, 40.0], [7.5, 75.0]]
    assert aligned_segment_size(0, 4) == 0
    assert aligned_segment_size(5, 4) == 8

    corrupted = deepcopy(maps)
    corrupted["pos_to_slot"][9] = 0
    try:
        validate_route_identity(case["topk_idx"], corrupted)
    except ValueError:
        pass
    else:
        raise AssertionError("corrupted inverse route map was accepted")
    print("[OK] TileKernels MoE route-map checks passed")


if __name__ == "__main__":
    main()
