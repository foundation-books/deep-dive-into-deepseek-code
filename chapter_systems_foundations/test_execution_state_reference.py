#!/usr/bin/env python3
"""Dependency-light checks for the systems execution-state reference."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from execution_state_reference import build_report, load_case, replay_events


def expect_rejection(events: list[dict[str, str]], message: str) -> None:
    try:
        replay_events("producer", events)
    except ValueError as exc:
        assert message in str(exc)
    else:
        raise AssertionError(f"invalid execution trace was accepted: {events}")


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "execution_state_case.json"
    report = build_report(load_case(fixture))
    phases = tuple(row["phase"] for row in report["transitions"])
    assert phases == (
        "issued",
        "committed",
        "completed",
        "waited",
        "published",
        "owned",
    )
    assert report["final_state"]["owner"] == "consumer-warpgroup"
    assert report["final_state"]["work_id"] == "tile-7"
    assert report["final_state"]["publication_id"] == "ready-7"

    issue = {"operation": "issue", "actor": "producer", "work_id": "w"}
    commit = {"operation": "commit", "actor": "producer"}
    expect_rejection([issue, {"operation": "wait", "actor": "producer"}], "completed")
    expect_rejection(
        [
            issue,
            commit,
            {"operation": "publish", "actor": "producer", "publication_id": "p"},
        ],
        "completed wait",
    )
    expect_rejection(
        [{"operation": "issue", "actor": "stale", "work_id": "w"}], "does not own"
    )
    print("[OK] systems execution-state reference checks passed")


if __name__ == "__main__":
    main()
