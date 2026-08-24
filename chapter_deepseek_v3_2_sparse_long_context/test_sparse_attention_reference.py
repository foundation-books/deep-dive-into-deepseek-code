#!/usr/bin/env python3
"""Dependency-light checks for the DeepSeek-V3.2 sparse-selection reference."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from sparse_attention_reference import build_report, load_case, select_sparse_positions


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "sparse_attention_case.json"
    report = build_report(load_case(fixture))
    first, second = report["queries"]
    assert first["selected_positions"] == (1, 2, 5)
    assert first["local_positions"] == (4, 5)
    assert first["attended_positions"] == (1, 2, 4, 5)
    assert second["selected_positions"] == (2, 4, 6)
    assert second["local_positions"] == (6, 7)
    assert second["attended_positions"] == (2, 4, 6, 7)
    assert report["dense_causal_entries"] == 14
    assert report["sparse_entries"] == 8

    for kwargs, message in (
        (
            {"scores": [0.1, 0.2], "query_position": 0, "top_k": 1, "local_window": 1},
            "causal prefix",
        ),
        (
            {"scores": [0.1], "query_position": 0, "top_k": 2, "local_window": 1},
            "top_k",
        ),
        (
            {
                "scores": [float("nan")],
                "query_position": 0,
                "top_k": 1,
                "local_window": 1,
            },
            "finite",
        ),
        (
            {"scores": [0.1], "query_position": 0, "top_k": 1, "local_window": 0},
            "local_window",
        ),
    ):
        try:
            select_sparse_positions(**kwargs)
        except ValueError as exc:
            assert message in str(exc)
        else:
            raise AssertionError(f"invalid sparse selection was accepted: {kwargs}")
    print("[OK] DeepSeek-V3.2 sparse-selection reference checks passed")


if __name__ == "__main__":
    main()
