#!/usr/bin/env python3
"""Dependency-free oracle and replay record reference."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Mapping, Sequence


@dataclass(frozen=True)
class Tolerance:
    absolute: float
    relative: float

    def __post_init__(self) -> None:
        if (
            not math.isfinite(self.absolute)
            or not math.isfinite(self.relative)
            or self.absolute < 0
            or self.relative < 0
        ):
            raise ValueError("tolerances must be finite and non-negative")


@dataclass(frozen=True)
class ReplayCase:
    case_id: str
    component: str
    inputs: Mapping[str, Any]
    expected: Any
    required_metadata: Mapping[str, Any]
    tolerance: Tolerance | None

    def __post_init__(self) -> None:
        if not self.case_id or not self.component:
            raise ValueError("case_id and component must be nonempty")


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def stable_hash(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def case_payload(case: ReplayCase) -> dict[str, Any]:
    return {
        "case_id": case.case_id,
        "component": case.component,
        "inputs": case.inputs,
        "expected": case.expected,
        "required_metadata": case.required_metadata,
        "tolerance": None if case.tolerance is None else asdict(case.tolerance),
    }


def finite_vector(value: Any, name: str) -> list[float]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ValueError(f"{name} must be a numerical sequence")
    vector: list[float] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise ValueError(f"{name} must contain only numbers")
        numeric = float(item)
        if not math.isfinite(numeric):
            raise ValueError(f"{name} must contain only finite numbers")
        vector.append(numeric)
    return vector


def numerical_oracle(
    expected: Any, observed: Any, tolerance: Tolerance | None
) -> dict[str, Any]:
    if tolerance is None:
        return {
            "passed": observed == expected,
            "mode": "exact",
            "max_absolute_error": None,
            "max_relative_error": None,
        }
    reference = finite_vector(expected, "expected")
    candidate = finite_vector(observed, "observed")
    if len(reference) != len(candidate):
        raise ValueError("expected and observed numerical vectors must match in length")
    absolute_errors = [
        abs(actual - target)
        for target, actual in zip(reference, candidate, strict=True)
    ]
    relative_errors = [
        error / abs(target) if target else (0.0 if error == 0 else math.inf)
        for target, error in zip(reference, absolute_errors, strict=True)
    ]
    passed = all(
        error <= tolerance.absolute + tolerance.relative * abs(target)
        for target, error in zip(reference, absolute_errors, strict=True)
    )
    return {
        "passed": passed,
        "mode": "absolute-plus-relative",
        "max_absolute_error": max(absolute_errors, default=0.0),
        "max_relative_error": max(relative_errors, default=0.0),
    }


def metadata_oracle(
    required: Mapping[str, Any], observed: Mapping[str, Any]
) -> dict[str, Any]:
    missing = object()
    mismatches: dict[str, dict[str, Any]] = {}
    for key, expected in sorted(required.items()):
        actual = observed.get(key, missing)
        if actual == expected:
            continue
        mismatches[key] = {
            "expected": expected,
            "observed": "<missing>" if actual is missing else actual,
        }
    return {"passed": not mismatches, "mismatches": mismatches}


def failure_class(metadata_passed: bool, numerical_passed: bool) -> str:
    if metadata_passed and numerical_passed:
        return "none"
    if not metadata_passed and not numerical_passed:
        return "both"
    return "metadata" if not metadata_passed else "numerical"


def evaluate_replay(
    case: ReplayCase, observed: Any, observed_metadata: Mapping[str, Any]
) -> dict[str, Any]:
    numerical = numerical_oracle(case.expected, observed, case.tolerance)
    metadata = metadata_oracle(case.required_metadata, observed_metadata)
    return {
        "case_id": case.case_id,
        "component": case.component,
        "case_sha256": stable_hash(case_payload(case)),
        "observation_sha256": stable_hash(
            {"observed": observed, "observed_metadata": observed_metadata}
        ),
        "metadata": metadata,
        "numerical": numerical,
        "failure_class": failure_class(metadata["passed"], numerical["passed"]),
        "interpretation_limit": "declared replay surface, not implementation refinement",
    }


def load_fixture(path: Path) -> tuple[ReplayCase, Any, dict[str, Any]]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("replay fixture must contain an object")
    tolerance_value = value.get("tolerance")
    tolerance = None if tolerance_value is None else Tolerance(**tolerance_value)
    case = ReplayCase(
        case_id=value["case_id"],
        component=value["component"],
        inputs=value["inputs"],
        expected=value["expected"],
        required_metadata=value["required_metadata"],
        tolerance=tolerance,
    )
    observed_metadata = value["observed_metadata"]
    if not isinstance(observed_metadata, dict):
        raise ValueError("observed_metadata must contain an object")
    return case, value["observed"], observed_metadata


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "replay_case.json"
    replay_case, output, metadata = load_fixture(fixture)
    print(
        json.dumps(
            evaluate_replay(replay_case, output, metadata), indent=2, sort_keys=True
        )
    )
