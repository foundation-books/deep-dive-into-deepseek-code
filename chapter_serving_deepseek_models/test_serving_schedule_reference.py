#!/usr/bin/env python3
"""Dependency-light checks for the serving schedule reference."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from serving_schedule_reference import RequestSpec, load_case, simulate


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "two_request_schedule.json"
    requests, chunk_size = load_case(fixture)
    report = simulate(requests, chunk_size)
    assert [row["prefill"]["tokens"] for row in report["timeline"][:3]] == [
        1000,
        1000,
        1000,
    ]
    ready = report["requests"]["decode-ready"]
    arriving = report["requests"]["new-prompt"]
    assert ready["token_ticks"] == [0, 1, 2, 3]
    assert ready["inter_token_tick_gaps"] == [1, 1, 1]
    assert arriving["first_token_tick"] == 3
    assert arriving["time_to_first_token_ticks"] == 3
    assert arriving["token_ticks"] == [3, 4]

    invalid_cases = (
        ([RequestSpec("dup", 0, 1, 1), RequestSpec("dup", 0, 1, 1)], 1),
        ([RequestSpec("one", 0, 1, 1)], 0),
    )
    for specs, size in invalid_cases:
        try:
            simulate(specs, size)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid schedule input was accepted")

    future_empty = RequestSpec("future-empty", 100, 0, 0)
    try:
        simulate([future_empty], 1, max_ticks=1)
    except RuntimeError as exc:
        assert "did not finish" in str(exc)
    else:
        raise AssertionError("a future request completed before its arrival")
    future_report = simulate([future_empty], 1, max_ticks=101)
    assert future_report["requests"]["future-empty"]["completion_tick"] == 100
    print("[OK] serving schedule reference checks passed")


if __name__ == "__main__":
    main()
