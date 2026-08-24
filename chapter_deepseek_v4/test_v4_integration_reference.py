#!/usr/bin/env python3
"""Dependency-light checks for V4 accounting and speculative state."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from v4_integration_reference import (
    build_report,
    greedy_speculative_commit,
    load_case,
    validate_context_budget,
    validate_heterogeneous_cache,
    validate_visible_usage,
)


def expect_value_error(callable_object: object) -> None:
    try:
        callable_object()
    except ValueError:
        return
    raise AssertionError("invalid V4 record was accepted")


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "v4_integration_case.json"
    report = build_report(load_case(fixture))
    assert report["context"]["slack"] == 20000
    assert report["usage"]["cache_hit"] == 8000
    assert report["resource_units"] == 0.034
    assert report["speculative"] == {
        "accepted_extension": ["a", "b", "x"],
        "rejected_draft_suffix": ["c"],
        "first_mismatch": 2,
        "committed_prefix": ["P", "a", "b", "x"],
        "persistent_state_length": 4,
    }
    all_match = greedy_speculative_commit(["P"], ["a", "b"], ["a", "b"])
    assert all_match["committed_prefix"] == ["P", "a", "b"]
    assert all_match["rejected_draft_suffix"] == []
    expect_value_error(
        lambda: validate_visible_usage(
            {"prompt": 10, "cache_hit": 8, "cache_miss": 1, "completion": 2}
        )
    )
    expect_value_error(
        lambda: validate_context_budget(
            {"limit": 100, "input": 80, "completion": 30, "slack": 0}
        )
    )
    expect_value_error(
        lambda: validate_heterogeneous_cache(
            {
                "csa_compressed_blocks": 1,
                "hca_compressed_blocks": 1,
                "csa_indexer_entries": 1,
                "sliding_window_tokens": 1,
                "uncompressed_tail_tokens": 16,
                "compression_block_tokens": 16,
            }
        )
    )
    print("[OK] V4 integration-record checks passed")


if __name__ == "__main__":
    main()
