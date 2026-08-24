#!/usr/bin/env python3
"""Expose the fixed DeepSeek-V3.2 sparse-selection trace."""

from pathlib import Path

from sparse_attention_reference import build_report, load_case

fixture = Path(__file__).parent / "fixtures" / "sparse_attention_case.json"
report = build_report(load_case(fixture))
selected = tuple(tuple(row["selected_positions"]) for row in report["queries"])
local = tuple(tuple(row["local_positions"]) for row in report["queries"])
attended = tuple(tuple(row["attended_positions"]) for row in report["queries"])

assert report["dense_causal_entries"] == 14
assert report["sparse_entries"] == 8
assert selected == ((1, 2, 5), (2, 4, 6))
assert local == ((4, 5), (6, 7))
assert attended == ((1, 2, 4, 5), (2, 4, 6, 7))


if __name__ == "__main__":
    print(f"selected={selected}; local={local}")
    print(f"attended={attended}")
    print("entries: dense=14; sparse=8")
