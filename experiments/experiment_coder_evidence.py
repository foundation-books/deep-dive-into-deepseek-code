# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/experiment_coder_evidence.py
"""Reviewed evidence checks for the Volume I coder harness."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

from experiments.experiment_types import (
    EvidenceRecord,
    JsonObject,
    load_evidence_record,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCAL_RESULT_PATH_MARKERS = (
    "/" + "Users/",
    "/" + "home/",
    "/" + "private/var/folders/",
    "/" + "var/folders/",
)


def object_field(record: Mapping[str, object], field: str) -> JsonObject:
    value = record.get(field)
    return value if isinstance(value, dict) else {}


def _validate_interface_counts(
    metrics: JsonObject, expected_counts: dict[str, int], *, model: bool = False
) -> list[str]:
    failures: list[str] = []
    prefix = "model " if model else ""
    for interface, correct_count in expected_counts.items():
        summary = object_field(metrics, interface)
        if summary.get("sample_count") != 10:
            failures.append(f"volume-i-coder: {prefix}{interface} sample count changed")
        if summary.get("correct_count") != correct_count:
            failures.append(
                f"volume-i-coder: {prefix}{interface} correct count changed"
            )
    return failures


def _validate_model_interfaces(model_samples: EvidenceRecord) -> list[str]:
    expected_failures = {
        "general_chat": {"missing_patch": 7, "unapplied_diff": 3},
        "coder_chat": {"missing_patch": 9, "unapplied_diff": 1},
        "fim": {"syntax_error": 10},
        "repo_context": {
            "forbidden_path": 1,
            "missing_patch": 6,
            "unapplied_diff": 3,
        },
    }
    metrics = object_field(model_samples.get("metrics", {}), "by_interface")
    failures = _validate_interface_counts(
        metrics, {interface: 0 for interface in expected_failures}, model=True
    )
    for interface, failure_classes in expected_failures.items():
        summary = object_field(metrics, interface)
        if summary.get("pass_at_1") != 0.0 or summary.get("pass_at_5") != 0.0:
            failures.append(f"volume-i-coder: model {interface} pass@k changed")
        if summary.get("failure_classes") != failure_classes:
            failures.append(
                f"volume-i-coder: model {interface} failure classes changed"
            )
    return failures


def _validate_model_source(model_samples: EvidenceRecord) -> list[str]:
    source = model_samples.get("sample_source", {})
    failures: list[str] = []
    if source.get("sample_count") != 40:
        failures.append("volume-i-coder: model sample source count changed")
    expected_hash = "47c775b8c6e021f754e11c5cd8df666f4ade80b9f559afb2f91392170d467679"
    if source.get("samples_sha256") != expected_hash:
        failures.append("volume-i-coder: model sample source hash changed")
    return failures


def _validate_local_path_redaction(
    records: Mapping[str, EvidenceRecord],
) -> list[str]:
    failures: list[str] = []
    for label, payload in records.items():
        payload_text = json.dumps(payload, sort_keys=True)
        leaked = [
            marker for marker in LOCAL_RESULT_PATH_MARKERS if marker in payload_text
        ]
        if leaked:
            failures.append(
                "volume-i-coder: "
                f"{label} result leaks local absolute path markers: {', '.join(leaked)}"
            )
    return failures


def validate_volume_i_coder_evidence() -> list[str]:
    results_dir = REPO_ROOT / "experiments" / "volume_i_coder" / "results"
    selftest = load_evidence_record(
        results_dir / "boolcfg_patch_harness_selftest_2026_07_03.json"
    )
    model_samples = load_evidence_record(
        results_dir / "boolcfg_deepseek_coder_6p7b_instruct_5090_2026_07_03.json"
    )
    failures: list[str] = []
    if selftest.get("record_id") != "CH16_BOOLCFG_PATCH_HARNESS_SELFTEST_2026_07_03":
        failures.append("volume-i-coder: self-test record_id changed")
    if model_samples.get("record_id") != "CH16_BOOLCFG_PATCH_MODEL_SAMPLES_2026_07_03":
        failures.append("volume-i-coder: model sample record_id changed")
    if model_samples.get("status") != "completed":
        failures.append("volume-i-coder: model sample status changed")
    if model_samples.get("model", {}).get("model_id") != (
        "deepseek-ai/deepseek-coder-6.7b-instruct"
    ):
        failures.append("volume-i-coder: model sample model id changed")
    by_interface = object_field(selftest.get("metrics", {}), "by_interface")
    failures.extend(
        _validate_interface_counts(
            by_interface,
            {"general_chat": 2, "coder_chat": 4, "fim": 6, "repo_context": 5},
        )
    )
    failures.extend(_validate_model_interfaces(model_samples))
    failures.extend(_validate_model_source(model_samples))
    failures.extend(
        _validate_local_path_redaction(
            {"self-test": selftest, "model sample": model_samples}
        )
    )
    return failures
