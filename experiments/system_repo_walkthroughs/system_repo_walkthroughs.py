#!/usr/bin/env python3
# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/system_repo_walkthroughs/system_repo_walkthroughs.py
"""Build source-surface and contract fixtures for systems repo walkthroughs.

The fixtures in this directory are teaching artifacts. They make the book's
systems chapters executable without importing CUDA, PyTorch, or the source
repos themselves. Optional source validation reads local DeepSeek checkouts and
checks that the paths and symbols cited by the walkthrough still exist.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys
from typing import Any, TypedDict

if __package__:
    from .system_repo_fixture_validation import validate_tracked_outputs
    from .system_repo_source_validation import (
        validate_sources as validate_source_surfaces,
    )
    from .system_repo_surfaces import SOURCE_SURFACES
else:
    fixture_module_dir = Path(__file__).resolve().parent
    if str(fixture_module_dir) not in sys.path:
        sys.path.insert(0, str(fixture_module_dir))
    from system_repo_fixture_validation import (  # type: ignore[import-not-found,no-redef]
        validate_tracked_outputs,
    )
    from system_repo_source_validation import (  # type: ignore[import-not-found,no-redef]
        validate_sources as validate_source_surfaces,
    )
    from system_repo_surfaces import SOURCE_SURFACES  # type: ignore[import-not-found,no-redef]


SCHEMA_VERSION = "system-repo-walkthroughs.v1"
DEFAULT_SOURCE_ROOT = Path("deepseek-open-source")
SOURCE_ROOT_ENV = "DEEPSEEK_SOURCE_ROOT"
FIXTURE_DIR = Path(__file__).resolve().parent


class DispatchToken(TypedDict):
    token: int
    x: list[float]
    routes: list[tuple[int, float]]


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _matrix_shape(matrix: list[list[float]], name: str) -> tuple[int, int]:
    if not matrix:
        raise ValueError(f"{name} must contain at least one row")
    width = len(matrix[0])
    if width == 0:
        raise ValueError(f"{name} rows must contain at least one value")
    for index, row in enumerate(matrix):
        if len(row) != width:
            raise ValueError(
                f"{name} must be rectangular; row {index} has {len(row)} "
                f"values, expected {width}"
            )
    return len(matrix), width


def matrix_multiply(a: list[list[float]], b: list[list[float]]) -> list[list[float]]:
    a_shape = _matrix_shape(a, "left matrix")
    b_shape = _matrix_shape(b, "right matrix")
    if a_shape[1] != b_shape[0]:
        raise ValueError(
            "matrix dimensions are incompatible: "
            f"left is {a_shape[0]}x{a_shape[1]}, right is {b_shape[0]}x{b_shape[1]}"
        )
    return [
        [
            sum(left * right for left, right in zip(row, column, strict=True))
            for column in zip(*b, strict=True)
        ]
        for row in a
    ]


def round_matrix(matrix: list[list[float]], step: float) -> list[list[float]]:
    return [[round(round(value / step) * step, 6) for value in row] for row in matrix]


def max_abs_diff(a: list[list[float]], b: list[list[float]]) -> float:
    a_shape = _matrix_shape(a, "first matrix")
    b_shape = _matrix_shape(b, "second matrix")
    if a_shape != b_shape:
        raise ValueError(
            "matrix shapes differ: "
            f"first is {a_shape[0]}x{a_shape[1]}, "
            f"second is {b_shape[0]}x{b_shape[1]}"
        )
    return round(
        max(
            abs(left - right)
            for row_a, row_b in zip(a, b, strict=True)
            for left, right in zip(row_a, row_b, strict=True)
        ),
        6,
    )


def flashmla_contract() -> dict[str, Any]:
    return {
        "chapter": "22",
        "fixture_type": "shape_and_layout_contract",
        "dense_decode": {
            "q_shape": [2, 1, 4, 576],
            "k_cache_shape": [8, 16, 1, 576],
            "block_table_shape": [2, 8],
            "cache_seqlens": [96, 112],
            "required_inputs": [
                "q",
                "k_cache",
                "block_table",
                "cache_seqlens",
                "tile_scheduler_metadata",
            ],
        },
        "sparse_fp8_decode": {
            "indices_shape": [2, 1, 8],
            "causal": False,
            "is_fp8_kvcache": True,
            "bytes_per_token": {
                "quantized_nope_fp8": 512,
                "scale_factors_float32": 16,
                "rope_bfloat16": 128,
                "total": 656,
            },
        },
    }


def deepgemm_contract() -> dict[str, Any]:
    a = [[1.03, -2.04, 0.47], [0.28, 3.06, -1.42]]
    b = [[2.01, -1.06], [0.53, 1.49], [-1.94, 0.31]]
    reference = matrix_multiply(a, b)
    quantized = matrix_multiply(round_matrix(a, 0.125), round_matrix(b, 0.125))
    return {
        "chapter": "23",
        "fixture_type": "grouped_gemm_tolerance_contract",
        "groups": [
            {"group": 0, "m_rows": 1, "aligned_m": 8},
            {"group": 1, "m_rows": 1, "aligned_m": 8},
        ],
        "compiled_dims_examples": ["", "m", "n", "mn", "mk"],
        "reference_output": reference,
        "quantized_output": quantized,
        "max_abs_diff": max_abs_diff(reference, quantized),
        "pass_condition": "max_abs_diff <= recorded_dtype_and_shape_tolerance",
    }


def deepep_contract() -> dict[str, Any]:
    expert_owner = {0: 0, 1: 0, 2: 1, 3: 1}
    tokens: list[DispatchToken] = [
        {"token": 0, "x": [1.0, 0.0], "routes": [(0, 0.6), (2, 0.4)]},
        {"token": 1, "x": [0.0, 1.0], "routes": [(1, 0.7), (3, 0.3)]},
        {"token": 2, "x": [1.0, 1.0], "routes": [(2, 0.5), (3, 0.5)]},
    ]
    dispatched: list[dict[str, Any]] = []
    combined: dict[int, list[float]] = {row["token"]: [0.0, 0.0] for row in tokens}
    for row in tokens:
        for expert, weight in row["routes"]:
            rank = expert_owner[expert]
            expert_output = [
                round(row["x"][0] + expert * 0.25, 6),
                round(row["x"][1] + rank * 0.5, 6),
            ]
            dispatched.append(
                {
                    "token": row["token"],
                    "expert": expert,
                    "owner_rank": rank,
                    "weight": weight,
                    "expert_output": expert_output,
                }
            )
            combined[row["token"]][0] += weight * expert_output[0]
            combined[row["token"]][1] += weight * expert_output[1]
    return {
        "chapter": "26",
        "fixture_type": "dispatch_combine_replay",
        "expert_owner": expert_owner,
        "dispatched_rows": dispatched,
        "combined_in_original_order": [
            {"token": token, "y": [round(value, 6) for value in combined[token]]}
            for token in sorted(combined)
        ],
        "invariants": {
            "topk_per_token": 2,
            "all_tokens_reconstructed_once": True,
            "combine_order": "ascending original token id",
        },
    }


def eplb_contract() -> dict[str, Any]:
    logical_load = [12.0, 4.0, 9.0, 3.0, 7.0, 2.0]
    num_physical = 8
    phy2log = list(range(len(logical_load)))
    logcnt = [1 for _ in logical_load]
    while len(phy2log) < num_physical:
        next_logical = max(
            range(len(logical_load)),
            key=lambda logical: (logical_load[logical] / logcnt[logical], -logical),
        )
        phy2log.append(next_logical)
        logcnt[next_logical] += 1
    log2phy: list[list[int]] = [[] for _ in logical_load]
    for physical, logical in enumerate(phy2log):
        log2phy[logical].append(physical)
    per_physical_load = [
        round(logical_load[logical] / logcnt[logical], 6) for logical in phy2log
    ]
    return {
        "chapter": "28",
        "fixture_type": "placement_map_invariant",
        "logical_load": logical_load,
        "num_physical_experts": num_physical,
        "phy2log": phy2log,
        "log2phy": log2phy,
        "logcnt": logcnt,
        "per_physical_load": per_physical_load,
        "imbalance_ratio": round(max(per_physical_load) / min(per_physical_load), 6),
    }


def dualpipe_contract() -> dict[str, Any]:
    slots = [
        {"slot": 0, "rank": 0, "op": "F", "microbatch": 0, "direction": "up"},
        {"slot": 0, "rank": 3, "op": "F", "microbatch": 3, "direction": "down"},
        {"slot": 1, "rank": 1, "op": "F&B", "microbatch": 0, "direction": "up"},
        {"slot": 1, "rank": 2, "op": "F&B", "microbatch": 3, "direction": "down"},
        {"slot": 2, "rank": 2, "op": "B", "microbatch": 0, "direction": "up"},
        {"slot": 2, "rank": 1, "op": "B", "microbatch": 3, "direction": "down"},
        {"slot": 3, "rank": 0, "op": "W", "microbatch": 0, "direction": "up"},
        {"slot": 3, "rank": 3, "op": "W", "microbatch": 3, "direction": "down"},
    ]
    return {
        "chapter": "29",
        "fixture_type": "schedule_trace_fields",
        "slots": slots,
        "communication_events_to_record": [
            "append_irecv",
            "append_isend",
            "batch_isend_irecv",
            "WeightGradStore.put",
            "WeightGradStore.pop",
        ],
        "idle_cells_in_toy_window": 8,
        "note": "Toy trace for field naming, not a reproduced DualPipe throughput run.",
    }


def threefs_contract() -> dict[str, Any]:
    return {
        "chapter": "30",
        "fixture_type": "usrbio_call_sequence",
        "call_sequence": [
            "hf3fs_iorcreate4",
            "hf3fs_iovcreate",
            "open",
            "hf3fs_reg_fd",
            "hf3fs_prep_io",
            "hf3fs_submit_ios",
            "hf3fs_wait_for_ios",
            "hf3fs_iovdestroy",
            "hf3fs_iordestroy",
        ],
        "fio_plugin_surface": "benchmarks/fio_usrbio/hf3fs_usrbio.cpp",
        "storage_bench_surface": "benchmarks/storage_bench/StorageBench.cc",
        "required_result_fields": [
            "mountpoint",
            "io_depth",
            "block_size",
            "read_or_write",
            "bytes",
            "latency_p50_ms",
            "latency_p99_ms",
            "throughput_gbps",
        ],
    }


def serving_stack_contract() -> dict[str, Any]:
    return {
        "chapter": "20",
        "fixture_type": "serving_trace_schema",
        "request_record": {
            "model": "deepseek-model-under-test",
            "prompt_tokens": 256,
            "max_new_tokens": 64,
            "sampling": {"temperature": 0.0, "top_p": 1.0},
        },
        "component_trace": [
            "tokenizer_or_chat_template",
            "scheduler_batch_admission",
            "mla_cache_layout",
            "flashmla_or_attention_fallback",
            "moe_router",
            "deepep_dispatch",
            "deepgemm_grouped_compute",
            "deepep_combine",
            "eplb_or_default_expert_placement",
            "detokenizer_and_usage_accounting",
        ],
        "compatibility_checks": [
            "same prompt renders to same token ids across runtime adapters",
            "same seed and sampling config produce comparable deterministic outputs",
            "kernel fallback is recorded, not inferred from throughput alone",
        ],
    }


def build_contracts(command: str) -> dict[str, Any]:
    return {
        "schema": SCHEMA_VERSION,
        "record_id": "SYSTEM_REPO_WALKTHROUGHS_CONTRACTS_2026_06_30",
        "source_boundary": (
            "Dependency-free teaching fixtures. These are not GPU benchmark "
            "results and not reproductions of DeepSeek private training runs."
        ),
        "command": command,
        "contracts": {
            "serving_stack": serving_stack_contract(),
            "flashmla": flashmla_contract(),
            "deepgemm": deepgemm_contract(),
            "deepep": deepep_contract(),
            "eplb": eplb_contract(),
            "dualpipe": dualpipe_contract(),
            "threefs": threefs_contract(),
        },
    }


def build_source_manifest() -> dict[str, Any]:
    return {
        "schema": SCHEMA_VERSION,
        "record_id": "SYSTEM_REPO_WALKTHROUGHS_SOURCE_SURFACES_2026_06_30",
        "source_boundary": (
            "Source-surface checklist for local checkouts recorded in the book "
            "metadata. Optional runtime bridges may be absent from a local mirror."
        ),
        "source_root_default": (
            f"Set {SOURCE_ROOT_ENV} or pass --source-root; "
            f"fallback is {DEFAULT_SOURCE_ROOT}."
        ),
        "surfaces": [asdict(surface) for surface in SOURCE_SURFACES],
        "optional_validation_command": (
            "python3 -B -m experiments.system_repo_walkthroughs."
            "system_repo_walkthroughs validate --source-root <source-root>"
        ),
    }


def validate_sources(source_root: Path) -> tuple[dict[str, Any], bool]:
    return validate_source_surfaces(source_root, schema=SCHEMA_VERSION)


def build_outputs(output_dir: Path, command: str) -> None:
    write_json(
        output_dir / "source_surface_manifest.example.json", build_source_manifest()
    )
    write_json(
        output_dir / "system_repo_contracts.example.json", build_contracts(command)
    )


def self_test(fixture_dir: Path = FIXTURE_DIR) -> None:
    if not __debug__:
        raise RuntimeError(
            "system-repo walkthrough self-test requires assertions; rerun without "
            "PYTHONOPTIMIZE or -O"
        )
    validate_tracked_outputs(fixture_dir, build_contracts, build_source_manifest)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    build = subparsers.add_parser("build", help="write tracked example fixtures")
    build.add_argument(
        "--output-dir",
        type=Path,
        default=Path("experiments/system_repo_walkthroughs"),
    )

    validate = subparsers.add_parser("validate", help="validate local source surfaces")
    validate.add_argument(
        "--source-root",
        type=Path,
        default=Path(os.environ.get(SOURCE_ROOT_ENV, str(DEFAULT_SOURCE_ROOT))),
    )
    validate.add_argument("--output", type=Path)

    subparsers.add_parser("self-test", help="run dependency-free fixture checks")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(list(sys.argv[1:] if argv is None else argv))
    if args.command == "build":
        command = (
            "python3 -B -m experiments.system_repo_walkthroughs."
            "system_repo_walkthroughs build --output-dir "
            f"{args.output_dir}"
        )
        build_outputs(args.output_dir, command)
        print(f"[OK] wrote system repo walkthrough fixtures under {args.output_dir}")
        return 0
    if args.command == "validate":
        payload, ok = validate_sources(args.source_root)
        if args.output:
            write_json(args.output, payload)
        passed = sum(1 for result in payload["results"] if result["status"] == "ok")
        skipped = sum(
            1
            for result in payload["results"]
            if result["status"] == "skipped_optional_repo"
        )
        failed = sum(1 for result in payload["results"] if result["status"] == "failed")
        print(
            f"[{'OK' if ok else 'FAIL'}] source surfaces: "
            f"{passed} ok, {skipped} skipped, {failed} failed"
        )
        return 0 if ok else 1
    if args.command == "self-test":
        self_test()
        print("[OK] system repo walkthrough self-test passed")
        return 0
    raise AssertionError(f"unhandled command {args.command!r}")


if __name__ == "__main__":
    raise SystemExit(main())
