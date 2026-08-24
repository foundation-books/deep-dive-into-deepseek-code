#!/usr/bin/env python3
"""Dependency-free causal sparse-selection reference for DeepSeek-V3.2."""

from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Any, Sequence


@dataclass(frozen=True)
class SparseSelection:
    query_position: int
    selected_positions: tuple[int, ...]
    local_positions: tuple[int, ...]
    attended_positions: tuple[int, ...]
    dense_causal_entries: int
    sparse_entries: int

    def as_report_row(self) -> dict[str, int | tuple[int, ...]]:
        """Return the stable JSON-facing schema for one query row."""

        return {
            "query_position": self.query_position,
            "selected_positions": self.selected_positions,
            "local_positions": self.local_positions,
            "attended_positions": self.attended_positions,
            "dense_causal_entries": self.dense_causal_entries,
            "sparse_entries": self.sparse_entries,
        }


def _validate_scores(scores: Sequence[float], query_position: int) -> tuple[float, ...]:
    values = tuple(float(score) for score in scores)
    if query_position < 0:
        raise ValueError("query_position must be nonnegative")
    if len(values) != query_position + 1:
        raise ValueError("scores must contain exactly the causal prefix")
    if any(not math.isfinite(score) for score in values):
        raise ValueError("scores must contain only finite values")
    return values


def select_sparse_positions(
    scores: Sequence[float],
    *,
    query_position: int,
    top_k: int,
    local_window: int,
) -> SparseSelection:
    """Select a deterministic causal top-k and union it with an exact window."""

    values = _validate_scores(scores, query_position)
    if top_k <= 0 or top_k > len(values):
        raise ValueError("top_k must fit inside the causal prefix")
    if local_window <= 0:
        raise ValueError("local_window must be positive")

    ranked = sorted(
        range(len(values)), key=lambda position: (-values[position], position)
    )
    selected = tuple(sorted(ranked[:top_k]))
    local_start = max(0, query_position - local_window + 1)
    local = tuple(range(local_start, query_position + 1))
    attended = tuple(sorted(set(selected) | set(local)))
    if any(position > query_position for position in attended):
        raise AssertionError("sparse selection admitted a future position")
    return SparseSelection(
        query_position=query_position,
        selected_positions=selected,
        local_positions=local,
        attended_positions=attended,
        dense_causal_entries=query_position + 1,
        sparse_entries=len(attended),
    )


def build_report(case: dict[str, Any]) -> dict[str, Any]:
    top_k = int(case["top_k"])
    local_window = int(case["local_window"])
    query_rows = case.get("queries")
    if not isinstance(query_rows, list) or not query_rows:
        raise ValueError("queries must be a nonempty list")
    selections = [
        select_sparse_positions(
            row["scores"],
            query_position=int(row["query_position"]),
            top_k=top_k,
            local_window=local_window,
        )
        for row in query_rows
    ]
    return {
        "top_k": top_k,
        "local_window": local_window,
        "queries": [selection.as_report_row() for selection in selections],
        "dense_causal_entries": sum(
            selection.dense_causal_entries for selection in selections
        ),
        "sparse_entries": sum(selection.sparse_entries for selection in selections),
        "interpretation_limit": "declared index scores, not model or kernel output",
    }


def load_case(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("sparse-attention fixture must contain an object")
    return value


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "sparse_attention_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
