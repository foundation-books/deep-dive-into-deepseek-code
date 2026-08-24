#!/usr/bin/env python3
"""Dependency-free 3FS version, retry, and USRBIO ownership reference."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
from typing import Any, Sequence


@dataclass(frozen=True)
class VersionState:
    chain_table_version: int
    chain_version: int
    chunk_version: int
    completed_operations: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class UpdateRequest:
    operation_id: str
    payload_digest: str
    chain_table_version: int
    chain_version: int
    chunk_version: int


def _require_nonnegative_versions(values: Sequence[int]) -> None:
    if any(value < 0 for value in values):
        raise ValueError("versions must be nonnegative")


def process_update(
    state: VersionState, request: UpdateRequest
) -> tuple[VersionState, str]:
    _require_nonnegative_versions(
        (
            state.chain_table_version,
            state.chain_version,
            state.chunk_version,
            request.chain_table_version,
            request.chain_version,
            request.chunk_version,
        )
    )
    if not request.operation_id or not request.payload_digest:
        raise ValueError("operation identity and payload digest must not be empty")
    completed = dict(state.completed_operations)
    if request.operation_id in completed:
        if completed[request.operation_id] != request.payload_digest:
            raise ValueError("operation id was reused with a different payload")
        return state, "duplicate-completed"
    if request.chain_table_version < state.chain_table_version:
        return state, "refresh-chain-table"
    if request.chain_table_version > state.chain_table_version:
        return state, "reject-future-chain-table"
    if request.chain_version < state.chain_version:
        return state, "refresh-chain"
    if request.chain_version > state.chain_version:
        return state, "reject-future-chain"
    if request.chunk_version < state.chunk_version:
        return state, "reject-stale-chunk"
    if request.chunk_version > state.chunk_version:
        return state, "reject-skipped-chunk"
    completed[request.operation_id] = request.payload_digest
    return (
        replace(
            state,
            chunk_version=state.chunk_version + 1,
            completed_operations=tuple(sorted(completed.items())),
        ),
        "applied",
    )


def replay_usrbio(events: Sequence[dict[str, str]]) -> dict[str, str]:
    if not events:
        raise ValueError("USRBIO events must not be empty")
    states: dict[str, str] = {}
    for event in events:
        operation = str(event["operation"])
        buffer_id = str(event["buffer_id"])
        current = states.get(buffer_id, "absent")
        if operation == "register" and current == "absent":
            states[buffer_id] = "registered"
        elif operation == "submit" and current == "registered":
            states[buffer_id] = "in-flight"
        elif operation == "complete" and current == "in-flight":
            states[buffer_id] = "completed"
        elif operation == "reuse" and current == "completed":
            states[buffer_id] = "registered"
        elif operation == "deregister" and current in {"registered", "completed"}:
            states[buffer_id] = "absent"
        else:
            raise ValueError(f"invalid USRBIO transition {current!r} -> {operation!r}")
    return states


def _state_from_case(value: dict[str, Any]) -> VersionState:
    return VersionState(
        chain_table_version=int(value["chain_table_version"]),
        chain_version=int(value["chain_version"]),
        chunk_version=int(value["chunk_version"]),
    )


def _request_from_case(value: dict[str, Any]) -> UpdateRequest:
    return UpdateRequest(
        operation_id=str(value["operation_id"]),
        payload_digest=str(value["payload_digest"]),
        chain_table_version=int(value["chain_table_version"]),
        chain_version=int(value["chain_version"]),
        chunk_version=int(value["chunk_version"]),
    )


def build_report(case: dict[str, Any]) -> dict[str, Any]:
    initial = _state_from_case(case["initial_state"])
    state = initial
    sequence: list[dict[str, Any]] = []
    for request_row in case["update_sequence"]:
        request = _request_from_case(request_row)
        state, outcome = process_update(state, request)
        sequence.append(
            {"request": asdict(request), "outcome": outcome, "state": asdict(state)}
        )

    independent_cases: list[dict[str, Any]] = []
    for row in case["independent_cases"]:
        scenario_state = _state_from_case(row["state"])
        request = _request_from_case(row["request"])
        _, outcome = process_update(scenario_state, request)
        independent_cases.append({"name": str(row["name"]), "outcome": outcome})
    return {
        "initial_state": asdict(initial),
        "update_sequence": sequence,
        "independent_cases": independent_cases,
        "usrbio_final_states": replay_usrbio(case["usrbio_events"]),
        "interpretation_limit": "state oracle, not a deployed 3FS execution",
    }


def load_case(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("3FS state fixture must contain an object")
    return value


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "threefs_state_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
