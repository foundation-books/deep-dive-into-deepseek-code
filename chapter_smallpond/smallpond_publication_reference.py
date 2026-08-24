#!/usr/bin/env python3
"""Dependency-free smallpond shuffle and first-success publication reference."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Sequence


MAX_SHUFFLE_OUTPUTS = 4_096_000
ATTEMPT_STATES = {"failed", "running", "succeeded"}


def _require_plain_int(value: int, name: str, *, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")


def _partition_label(producer: int, destination: int) -> str:
    return f"P_{producer}_{destination}"


@dataclass(frozen=True)
class PartitionOutput:
    producer: int
    destination: int
    runtime_id: str
    path: str
    attached: bool

    def __post_init__(self) -> None:
        _require_plain_int(self.producer, "producer", minimum=0)
        _require_plain_int(self.destination, "destination", minimum=0)
        if not self.runtime_id or not self.path:
            raise ValueError("partition runtime and path must not be empty")
        if not isinstance(self.attached, bool):
            raise ValueError("partition attached flag must be boolean")


@dataclass(frozen=True)
class AttemptRecord:
    job_id: str
    task_id: str
    scheduler_epoch: int
    retry: int
    runtime_id: str
    staging_path: str
    state: str
    completion_order: int | None = None
    final_path: str | None = None
    files: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.job_id or not self.task_id or not self.runtime_id:
            raise ValueError("job, task, and runtime identities must not be empty")
        if not self.staging_path:
            raise ValueError("attempt staging path must not be empty")
        _require_plain_int(self.scheduler_epoch, "scheduler_epoch", minimum=0)
        _require_plain_int(self.retry, "retry", minimum=0)
        if self.state not in ATTEMPT_STATES:
            raise ValueError(f"unsupported attempt state: {self.state!r}")
        if self.state == "running":
            if self.completion_order is not None:
                raise ValueError("running attempt must not have a completion order")
        elif self.completion_order is None:
            raise ValueError("terminal attempt requires a completion order")
        else:
            _require_plain_int(self.completion_order, "completion_order", minimum=1)
        if self.state == "succeeded":
            if not self.final_path or not self.files:
                raise ValueError("successful attempt requires a finalized dataset")
        elif self.final_path is not None or self.files:
            raise ValueError("only a successful attempt may expose a final dataset")
        if any(not file_name for file_name in self.files):
            raise ValueError("published file names must not be empty")


def shuffle_dependencies(
    producer_count: int, destination_count: int, destination: int
) -> tuple[str, ...]:
    """Return the exact producer outputs required by one destination."""

    _require_plain_int(producer_count, "producer_count", minimum=1)
    _require_plain_int(destination_count, "destination_count", minimum=1)
    _require_plain_int(destination, "destination", minimum=0)
    if producer_count * destination_count > MAX_SHUFFLE_OUTPUTS:
        raise ValueError("shuffle output count exceeds the public cardinality guard")
    if destination >= destination_count:
        raise ValueError("destination must be smaller than destination_count")
    return tuple(
        _partition_label(producer, destination) for producer in range(producer_count)
    )


def validate_destination_partition(
    producer_count: int,
    destination_count: int,
    destination: int,
    outputs: Sequence[PartitionOutput],
) -> dict[str, Any]:
    """Select one attached dataset per producer and report readiness."""

    required = shuffle_dependencies(producer_count, destination_count, destination)
    selected: dict[int, PartitionOutput] = {}
    ignored: list[dict[str, str]] = []
    for output in outputs:
        label = _partition_label(output.producer, output.destination)
        in_plan = (
            output.producer < producer_count
            and output.destination < destination_count
            and output.destination == destination
        )
        if not in_plan:
            ignored.append({"output": label, "reason": "not-a-declared-dependency"})
            continue
        if not output.attached:
            ignored.append({"output": label, "reason": "attempt-dataset-not-attached"})
            continue
        if output.producer in selected:
            raise ValueError(
                "multiple attached datasets were supplied for one producer dependency"
            )
        selected[output.producer] = output

    missing = [
        required[producer]
        for producer in range(producer_count)
        if producer not in selected
    ]
    selected_rows = [
        {
            "output": required[producer],
            "runtime_id": selected[producer].runtime_id,
            "path": selected[producer].path,
        }
        for producer in sorted(selected)
    ]
    return {
        "destination": destination,
        "required_outputs": list(required),
        "selected_outputs": selected_rows,
        "ignored_outputs": ignored,
        "missing_outputs": missing,
        "ready": not missing,
    }


def _attempt_identity(attempt: AttemptRecord) -> dict[str, Any]:
    return {
        "job_id": attempt.job_id,
        "task_id": attempt.task_id,
        "scheduler_epoch": attempt.scheduler_epoch,
        "retry": attempt.retry,
        "runtime_id": attempt.runtime_id,
    }


def _validate_attempt_collection(attempts: Sequence[AttemptRecord]) -> None:
    if not attempts:
        raise ValueError("attempt trace must not be empty")
    task_keys = {(attempt.job_id, attempt.task_id) for attempt in attempts}
    if len(task_keys) != 1:
        raise ValueError("all attempts must belong to one logical task")
    runtime_ids = [attempt.runtime_id for attempt in attempts]
    staging_paths = [attempt.staging_path for attempt in attempts]
    if len(runtime_ids) != len(set(runtime_ids)):
        raise ValueError("runtime identity was reused across attempts")
    if len(staging_paths) != len(set(staging_paths)):
        raise ValueError("staging identity was reused across attempts")
    completion_orders = [
        attempt.completion_order
        for attempt in attempts
        if attempt.completion_order is not None
    ]
    if len(completion_orders) != len(set(completion_orders)):
        raise ValueError("terminal attempts must have distinct completion order")


def _completed_at(attempt: AttemptRecord) -> int:
    if attempt.completion_order is None:
        raise ValueError("successful attempt requires a completion order")
    return attempt.completion_order


def select_first_success(attempts: Sequence[AttemptRecord]) -> dict[str, Any]:
    """Attach the earliest finalized success and classify every other attempt."""

    _validate_attempt_collection(attempts)
    successes = [attempt for attempt in attempts if attempt.state == "succeeded"]
    if not successes:
        raise ValueError("attempt trace has no successful runtime")
    winner = min(successes, key=_completed_at)
    decisions: list[dict[str, Any]] = []
    for attempt in attempts:
        if attempt is winner:
            decision = "attach-first-success"
        elif attempt.state == "failed":
            decision = "retain-failure-diagnostic"
        elif attempt.state == "running":
            decision = "stop-redundant-attempt"
        else:
            decision = "ignore-later-success"
        decisions.append({"identity": _attempt_identity(attempt), "decision": decision})
    return {
        "winner": _attempt_identity(winner),
        "attached_dataset": {
            "runtime_id": winner.runtime_id,
            "path": winner.final_path,
            "files": list(winner.files),
        },
        "attempt_decisions": decisions,
    }


def _partition_from_case(value: dict[str, Any]) -> PartitionOutput:
    return PartitionOutput(
        producer=value["producer"],
        destination=value["destination"],
        runtime_id=value["runtime_id"],
        path=value["path"],
        attached=value["attached"],
    )


def _attempt_from_case(value: dict[str, Any]) -> AttemptRecord:
    return AttemptRecord(
        job_id=value["job_id"],
        task_id=value["task_id"],
        scheduler_epoch=value["scheduler_epoch"],
        retry=value["retry"],
        runtime_id=value["runtime_id"],
        staging_path=value["staging_path"],
        state=value["state"],
        completion_order=value.get("completion_order"),
        final_path=value.get("final_path"),
        files=tuple(value.get("files", ())),
    )


def build_report(case: dict[str, Any]) -> dict[str, Any]:
    shuffle = case["shuffle"]
    outputs = [_partition_from_case(row) for row in shuffle["outputs"]]
    complete = validate_destination_partition(
        shuffle["producer_count"],
        shuffle["destination_count"],
        shuffle["destination"],
        outputs,
    )
    incomplete = validate_destination_partition(
        shuffle["producer_count"],
        shuffle["destination_count"],
        shuffle["destination"],
        outputs[:-1],
    )
    attempts = [_attempt_from_case(row) for row in case["attempts"]]
    return {
        "shuffle": {
            "total_producer_outputs": (
                shuffle["producer_count"] * shuffle["destination_count"]
            ),
            "complete_destination": complete,
            "incomplete_destination": incomplete,
        },
        "publication": select_first_success(attempts),
        "attempts": [asdict(attempt) for attempt in attempts],
        "interpretation_limit": (
            "logical dependency and publication oracle, not a smallpond execution"
        ),
    }


def load_case(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("smallpond fixture must contain an object")
    return value


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "smallpond_publication_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
