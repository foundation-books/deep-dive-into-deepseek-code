#!/usr/bin/env python3
"""Dependency-light checks for the smallpond publication reference."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from smallpond_publication_reference import (
    AttemptRecord,
    PartitionOutput,
    build_report,
    load_case,
    select_first_success,
    shuffle_dependencies,
    validate_destination_partition,
)


def _expect_value_error(action: Callable[[], object], expected: str) -> None:
    try:
        action()
    except ValueError as exc:
        assert expected in str(exc)
    else:
        raise AssertionError(f"expected ValueError containing {expected!r}")


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "smallpond_publication_case.json"
    report = build_report(load_case(fixture))
    complete = report["shuffle"]["complete_destination"]
    incomplete = report["shuffle"]["incomplete_destination"]
    assert report["shuffle"]["total_producer_outputs"] == 12
    assert complete["required_outputs"] == ["P_0_2", "P_1_2", "P_2_2", "P_3_2"]
    assert complete["ready"] is True
    assert incomplete["ready"] is False
    assert incomplete["missing_outputs"] == ["P_3_2"]
    assert report["publication"]["winner"] == {
        "job_id": "job-prices",
        "task_id": "partition-2",
        "scheduler_epoch": 5,
        "retry": 1,
        "runtime_id": "runtime-speculative",
    }
    assert report["publication"]["attached_dataset"]["files"] == ["part-00002.parquet"]
    assert [row["decision"] for row in report["publication"]["attempt_decisions"]] == [
        "retain-failure-diagnostic",
        "stop-redundant-attempt",
        "attach-first-success",
    ]

    visible_but_unattached = PartitionOutput(
        0, 2, "failed-runtime", "/staging/failed/part-2.parquet", False
    )
    status = validate_destination_partition(1, 3, 2, [visible_but_unattached])
    assert status["ready"] is False
    assert status["missing_outputs"] == ["P_0_2"]
    assert status["ignored_outputs"][0]["reason"] == "attempt-dataset-not-attached"

    attached_a = PartitionOutput(0, 0, "runtime-a", "/final/a", True)
    attached_b = PartitionOutput(0, 0, "runtime-b", "/final/b", True)
    _expect_value_error(
        lambda: validate_destination_partition(1, 1, 0, [attached_a, attached_b]),
        "multiple attached datasets",
    )
    _expect_value_error(
        lambda: shuffle_dependencies(2_048_001, 2, 0), "cardinality guard"
    )

    successful = AttemptRecord(
        "job",
        "task",
        1,
        0,
        "runtime",
        "/stage/runtime",
        "succeeded",
        1,
        "/final/task",
        ("part.parquet",),
    )
    reused_runtime = AttemptRecord(
        "job", "task", 1, 0, "runtime", "/stage/other", "running"
    )
    _expect_value_error(
        lambda: select_first_success([successful, reused_runtime]),
        "runtime identity was reused",
    )
    _expect_value_error(
        lambda: AttemptRecord("job", "task", 1, 0, "bad", "/stage/bad", "succeeded", 1),
        "finalized dataset",
    )
    print("[OK] smallpond shuffle and first-success publication checks passed")


if __name__ == "__main__":
    main()
