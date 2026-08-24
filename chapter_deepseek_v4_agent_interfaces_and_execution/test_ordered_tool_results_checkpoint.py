#!/usr/bin/env python3
"""Dependency-light checks for the ordered tool-result ledger."""

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

import ordered_tool_results_checkpoint as checkpoint


def expect_value_error(completions: tuple[tuple[str, str], ...]) -> None:
    try:
        checkpoint.ordered_commit_trace(checkpoint.CALL_ORDER, completions)
    except ValueError:
        return
    raise AssertionError("invalid completion records were accepted")


def main() -> None:
    assert tuple(call_id for call_id, _ in checkpoint.READ_RESULTS) == (
        "read",
        "search",
    )

    forward = (
        ("read", "contents"),
        ("search", "found"),
    )
    committed = checkpoint.ordered_commit_trace(checkpoint.CALL_ORDER, forward)
    assert committed == forward

    expect_value_error((forward[0], forward[0]))
    expect_value_error((forward[0], ("unknown", "result")))
    assert checkpoint.SUCCESS_TRACE[-1] == ("test", "passed")
    assert checkpoint.DENIED_TRACE[-1] == ("edit", "denied")
    assert checkpoint.NO_SANDBOX_TRACE[-1] == (
        "edit",
        "sandbox-unavailable",
    )
    print("[OK] ordered tool-result checkpoint checks passed")


if __name__ == "__main__":
    main()
