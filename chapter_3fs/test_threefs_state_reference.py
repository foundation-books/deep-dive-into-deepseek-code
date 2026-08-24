#!/usr/bin/env python3
"""Dependency-light checks for the 3FS version and retry-state reference."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from threefs_state_reference import (
    UpdateRequest,
    VersionState,
    build_report,
    load_case,
    process_update,
    replay_usrbio,
)


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "threefs_state_case.json"
    report = build_report(load_case(fixture))
    assert tuple(row["outcome"] for row in report["update_sequence"]) == (
        "applied",
        "duplicate-completed",
    )
    assert report["update_sequence"][0]["state"]["chunk_version"] == 32
    assert report["independent_cases"] == [
        {"name": "stale-table", "outcome": "refresh-chain-table"},
        {"name": "stale-chain", "outcome": "refresh-chain"},
        {"name": "stale-chunk", "outcome": "reject-stale-chunk"},
        {"name": "skipped-chunk", "outcome": "reject-skipped-chunk"},
    ]
    assert report["usrbio_final_states"] == {"iov-0": "absent"}

    completed = VersionState(12, 7, 32, (("op", "sha256:a"),))
    conflicting = UpdateRequest("op", "sha256:b", 12, 7, 31)
    try:
        process_update(completed, conflicting)
    except ValueError as exc:
        assert "different payload" in str(exc)
    else:
        raise AssertionError("conflicting operation retry was accepted")
    try:
        replay_usrbio(
            [
                {"operation": "register", "buffer_id": "iov"},
                {"operation": "submit", "buffer_id": "iov"},
                {"operation": "reuse", "buffer_id": "iov"},
            ]
        )
    except ValueError as exc:
        assert "in-flight" in str(exc)
    else:
        raise AssertionError("in-flight USRBIO buffer was reused")
    print("[OK] 3FS version and retry-state reference checks passed")


if __name__ == "__main__":
    main()
