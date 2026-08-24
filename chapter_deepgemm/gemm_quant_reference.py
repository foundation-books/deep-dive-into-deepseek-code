#!/usr/bin/env python3
"""Standard-library GEMM, block-scale, and tolerance references."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
from typing import Any, Sequence


Matrix = list[list[float]]


def matrix_shape(matrix: Sequence[Sequence[float]], name: str) -> tuple[int, int]:
    if not matrix or not matrix[0]:
        raise ValueError(f"{name} must be nonempty")
    width = len(matrix[0])
    if any(len(row) != width for row in matrix):
        raise ValueError(f"{name} must be rectangular")
    if any(not math.isfinite(float(value)) for row in matrix for value in row):
        raise ValueError(f"{name} must contain finite values")
    return len(matrix), width


def block_scaled_reconstruct(
    payload: Sequence[Sequence[float]],
    scales: Sequence[Sequence[float]],
    block_width: int,
) -> Matrix:
    """Reconstruct each payload value with its row-local K-block scale."""

    rows, width = matrix_shape(payload, "payload")
    scale_rows, scale_width = matrix_shape(scales, "scales")
    if block_width <= 0:
        raise ValueError("block_width must be positive")
    expected_scale_width = (width + block_width - 1) // block_width
    if scale_rows != rows or scale_width != expected_scale_width:
        raise ValueError(
            "scale shape must be rows by ceil(payload_width / block_width)"
        )
    return [
        [
            float(value) * float(scales[row][column // block_width])
            for column, value in enumerate(payload[row])
        ]
        for row in range(rows)
    ]


def gemm_abt(
    a: Sequence[Sequence[float]],
    b: Sequence[Sequence[float]],
    c: Sequence[Sequence[float]] | None = None,
) -> Matrix:
    """Compute D = C + A B^T with double-precision Python floats."""

    m, k = matrix_shape(a, "A")
    n, b_k = matrix_shape(b, "B")
    if b_k != k:
        raise ValueError("A and B must share the reduction width K")
    if c is None:
        additive = [[0.0] * n for _ in range(m)]
    else:
        c_m, c_n = matrix_shape(c, "C")
        if (c_m, c_n) != (m, n):
            raise ValueError("C must have shape M by N")
        additive = [[float(value) for value in row] for row in c]
    return [
        [
            additive[row][column]
            + math.fsum(
                float(a[row][inner]) * float(b[column][inner]) for inner in range(k)
            )
            for column in range(n)
        ]
        for row in range(m)
    ]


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


def compare_matrices(
    reference: Sequence[Sequence[float]],
    candidate: Sequence[Sequence[float]],
    tolerance: Tolerance,
) -> dict[str, float | bool]:
    ref_shape = matrix_shape(reference, "reference")
    if matrix_shape(candidate, "candidate") != ref_shape:
        raise ValueError("reference and candidate shapes must match")
    errors = [
        abs(float(actual) - float(expected))
        for ref_row, candidate_row in zip(reference, candidate, strict=True)
        for expected, actual in zip(ref_row, candidate_row, strict=True)
    ]
    allowed = [
        tolerance.absolute + tolerance.relative * abs(float(expected))
        for ref_row in reference
        for expected in ref_row
    ]
    relative_errors = [
        error / abs(float(expected)) if expected else (0.0 if error == 0 else math.inf)
        for ref_row, error_row in zip(
            reference,
            [
                errors[index : index + ref_shape[1]]
                for index in range(0, len(errors), ref_shape[1])
            ],
            strict=True,
        )
        for expected, error in zip(ref_row, error_row, strict=True)
    ]
    return {
        "passed": all(
            error <= limit for error, limit in zip(errors, allowed, strict=True)
        ),
        "max_absolute_error": max(errors, default=0.0),
        "max_relative_error": max(relative_errors, default=0.0),
    }


def build_report(case: dict[str, Any]) -> dict[str, Any]:
    block_width = int(case["block_width"])
    a = block_scaled_reconstruct(case["a_payload"], case["a_scales"], block_width)
    b = block_scaled_reconstruct(case["b_payload"], case["b_scales"], block_width)
    reference = gemm_abt(a, b, case["c"])
    tolerance = Tolerance(**case["tolerance"])
    return {
        "reconstructed_a": a,
        "reconstructed_b": b,
        "reference_d": reference,
        "self_check": compare_matrices(reference, reference, tolerance),
        "tolerance": asdict(tolerance),
        "interpretation_limit": "format-neutral CPU oracle, not a DeepGEMM kernel",
    }


def load_case(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("GEMM fixture must contain an object")
    return value


if __name__ == "__main__":
    fixture = Path(__file__).parent / "fixtures" / "quantized_gemm_case.json"
    print(json.dumps(build_report(load_case(fixture)), indent=2, sort_keys=True))
