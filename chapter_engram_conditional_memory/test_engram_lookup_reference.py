#!/usr/bin/env python3
"""Dependency-light checks for the Engram lookup-and-collision reference."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from engram_lookup_reference import (
    build_lookup_record,
    build_report,
    fixed_suffix,
    load_case,
)
import engram_address_checkpoint as address_checkpoint
import engram_branch_gate_checkpoint as branch_gate_checkpoint


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "engram_lookup_case.json"
    case = load_case(fixture)
    report = build_report(case)
    first, second = report["records"]
    assert first["canonical_suffix"] == (3, 5)
    assert second["canonical_suffix"] == (7, 1)
    assert first["addresses"][0]["row"] == second["addresses"][0]["row"] == 0
    assert first["addresses"][1]["row"] == 6
    assert second["addresses"][1]["row"] == 13
    assert report["collisions"] == [
        {
            "head": "h1",
            "table": "memory_a",
            "row": 0,
            "record_ids": ("suffix-3-5", "suffix-7-1"),
        }
    ]
    assert first["gate"] > second["gate"]
    assert fixed_suffix([5], 0, 2, 0) == (0, 5)
    assert address_checkpoint.addresses_a == (5, 4, 7, 12)
    assert address_checkpoint.addresses_b == (5, 2, 0, 3)
    assert address_checkpoint.colliding_heads == (1,)
    assert branch_gate_checkpoint.value_a == (1.5, 0.5)
    assert branch_gate_checkpoint.gates == (0.804, 0.500, 0.196, 0.804)

    missing_row = dict(case)
    missing_row["tables"] = {"memory_a": {}, "memory_b": case["tables"]["memory_b"]}
    try:
        build_lookup_record(
            case["records"][0],
            order=case["order"],
            pad_id=case["pad_id"],
            heads=case["heads"],
            tables=missing_row["tables"],
            gate_weights=case["gate_weights"],
            gate_bias=case["gate_bias"],
        )
    except ValueError as exc:
        assert "missing row" in str(exc)
    else:
        raise AssertionError("missing Engram row was accepted")
    print("[OK] Engram lookup-and-collision reference checks passed")


if __name__ == "__main__":
    main()
