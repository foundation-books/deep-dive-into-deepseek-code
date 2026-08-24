"""Shared fixtures for the expert NVIDIA companion tests."""

from __future__ import annotations

from argparse import Namespace
from copy import deepcopy
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def load_json(name: str) -> dict:
    return json.loads((ROOT / "evidence" / name).read_text(encoding="utf-8"))


def positive_manifest() -> dict:
    identifier = "logs:correctness.stdout.jsonl"
    return {
        "schema_version": 1,
        "record_kind": "evidence_manifest",
        "record_id": "static-positive",
        "component": "teaching-kernel",
        "pending_marker": "PENDING_RESULT_APP_NVIDIA_TEACHING_KERNEL_PROFILE",
        "status": "captured",
        "claim_boundary": "This fixture proves validator closure only.",
        "semantic": {"operation": "C = A x B"},
        "artifact": {
            "sources": [
                {
                    "expected_revision": "sha256:" + "b" * 64,
                    "observed_revision": "sha256:" + "b" * 64,
                }
            ]
        },
        "execution": {"environment": {}},
        "measurement": {"observations": [{"kind": "correctness"}]},
        "claim": {
            "admission": "raw_capture",
            "supported_statement": None,
            "denominator": None,
            "exclusions": ["not reviewed"],
            "review": None,
        },
        "stages": [
            {
                "name": "correctness",
                "status": "passed",
                "commands": [
                    {
                        "label": "correctness",
                        "argv": ["profiled_gemm", "--correctness-only"],
                        "return_code": 0,
                        "elapsed_seconds": 0.01,
                    }
                ],
                "artifacts": [identifier],
                "reason": None,
            }
        ],
        "artifacts": [
            {
                "id": identifier,
                "kind": "stdout",
                "path": "logs/correctness.stdout.jsonl",
                "sha256": "a" * 64,
                "bytes": 1,
                "produced_by": "correctness",
            }
        ],
    }


def positive_plan(catalog: dict) -> dict:
    protocol = catalog["protocols"]["deepgemm"]
    plan = deepcopy(protocol["template"])
    plan.update(
        {
            "schema_version": 1,
            "record_kind": "capture_plan",
            "component": "deepgemm",
            "pending_marker": protocol["pending_marker"],
            "claim_boundary": protocol["claim_boundary"],
        }
    )
    replacements = {
        "artifact.sources": [{"path": "source.cu", "expected_revision": "abc"}],
        "capture.stages": ["correctness"],
        "execution.target.argv": ["true"],
        "execution.target.cwd": "/tmp",
    }
    for dotted_path in protocol["required_paths"]:
        target = plan
        parts = dotted_path.split(".")
        for part in parts[:-1]:
            target = target[part]
        leaf = parts[-1]
        if target.get(leaf) in (None, "", [], {}):
            target[leaf] = replacements.get(dotted_path, "fixture")
    plan["execution"]["target"]["environment"] = {}
    plan["measurement"]["observations"] = []
    plan["claim"]["admission"] = "protocol_only"
    plan["claim"]["supported_statement"] = None
    return plan


def teaching_observation(
    arguments: Namespace, *, mode: str, milliseconds: float | None
) -> dict:
    kernels = [arguments.kernel] if arguments.kernel != "both" else ["naive", "tiled"]
    return {
        "record_kind": "teaching_kernel_observation",
        "device": "fixture-device",
        "compute_capability": "9.0",
        "shape": {"m": arguments.m, "n": arguments.n, "k": arguments.k},
        "launch": {
            "block": [16, 16, 1],
            "grid": [2, 2, 1],
            "dynamic_shared_memory_bytes": 0,
        },
        "mode": mode,
        "seed": arguments.seed,
        "warmup": arguments.warmup,
        "iterations": arguments.iterations,
        "results": [
            {
                "kernel": kernel,
                "milliseconds": milliseconds,
                "max_absolute_error": 0.0,
                "max_relative_error": 0.0,
                "finite_errors": True,
                "correct": True,
            }
            for kernel in kernels
        ],
    }
