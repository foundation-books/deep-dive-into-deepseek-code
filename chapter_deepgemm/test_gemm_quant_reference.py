#!/usr/bin/env python3
"""Dependency-light checks for the GEMM and quantization oracle."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from gemm_quant_reference import (
    Tolerance,
    block_scaled_reconstruct,
    build_report,
    compare_matrices,
    gemm_abt,
    load_case,
)


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "quantized_gemm_case.json"
    report = build_report(load_case(fixture))
    assert report["reconstructed_a"] == [[0.5, 1.0, 0.75, 1.0], [-1.0, 0.0, 1.0, 0.5]]
    assert report["reconstructed_b"] == [
        [1.0, 0.0, 1.0, -1.0],
        [1.0, 1.0, 1.0, 0.0],
        [0.0, -0.5, 2.0, 2.0],
    ]
    assert report["reference_d"] == [[1.25, 2.25, 2.0], [0.0, 0.0, 3.0]]
    assert report["self_check"]["passed"] is True

    close = compare_matrices([[100.0]], [[100.05]], Tolerance(0.01, 0.001))
    far = compare_matrices([[100.0]], [[100.2]], Tolerance(0.01, 0.001))
    assert close["passed"] is True
    assert far["passed"] is False

    invalid_calls = (
        lambda: block_scaled_reconstruct([[1, 2, 3]], [[1]], 2),
        lambda: gemm_abt([[1, 2]], [[1]], None),
        lambda: compare_matrices([[1]], [[1, 2]], Tolerance(0, 0)),
        lambda: Tolerance(float("inf"), 0),
    )
    for call in invalid_calls:
        try:
            call()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid GEMM input was accepted")
    print("[OK] GEMM and block-scale oracle checks passed")


if __name__ == "__main__":
    main()
