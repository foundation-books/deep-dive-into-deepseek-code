# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/experiment_panther_evidence.py
"""Reviewed evidence checks for Panther scale-out experiments."""

from __future__ import annotations

import json
from pathlib import Path

from experiments.experiment_types import load_json_object
from experiments.experiment_panther_followup_evidence import (
    followup_coverage as _followup_coverage,
    followup_packages as _followup_packages,
    validate_followup_payload,
)


REPO_ROOT = Path(__file__).resolve().parent.parent
PANTHER_SCALEOUT_20260709_OK_LABELS = (
    "scaleout_correctness_full_small",
    "scaleout_perf_first_small",
)
PANTHER_SCALEOUT_20260709_BLOCKED_LABELS = (
    "scaleout_bracket_t1024_h1024_k2_e32_balanced",
    "scaleout_bracket_t2048_h2048_k4_e64_balanced",
    "scaleout_bracket_t2048_h2048_k4_e64_skew4",
    "scaleout_bracket_t4096_h4096_k4_e128_balanced",
    "scaleout_deepseek_balanced_trace",
    "scaleout_deepseek_skew_4_trace",
)
PANTHER_SCALEOUT_20260709_LABELS = frozenset(
    PANTHER_SCALEOUT_20260709_OK_LABELS + PANTHER_SCALEOUT_20260709_BLOCKED_LABELS
)
PANTHER_SCALEOUT_20260709_BRACKET_LABELS = (
    "scaleout_bracket_t1024_h1024_k2_e32_balanced",
    "scaleout_bracket_t2048_h2048_k4_e64_balanced",
    "scaleout_bracket_t2048_h2048_k4_e64_skew4",
    "scaleout_bracket_t4096_h4096_k4_e128_balanced",
)

LOCAL_RESULT_PATH_MARKERS = (
    "/" + "Users/",
    "/" + "home/",
    "/" + "private/var/folders/",
    "/" + "var/folders/",
)

PANTHER_RESULT_REDACTION_MARKERS = (
    "/export/home",
    "LOGON_NAME",
    "PASSWORD",
    "SSHPASS",
    "@panther",
    "panther-login",
    "crird",
    "10.141.",
)


def validate_result_payload_redaction(scope: str, result: object) -> list[str]:
    payload_text = json.dumps(result, sort_keys=True)
    failures: list[str] = []
    leaked_path_markers = [
        marker for marker in LOCAL_RESULT_PATH_MARKERS if marker in payload_text
    ]
    if leaked_path_markers:
        failures.append(
            f"volume-ii-panther: {scope} leaks local path markers: "
            f"{', '.join(leaked_path_markers)}"
        )
    leaked_panther_markers = [
        marker for marker in PANTHER_RESULT_REDACTION_MARKERS if marker in payload_text
    ]
    if leaked_panther_markers:
        failures.append(
            f"volume-ii-panther: {scope} leaks unredacted Panther markers: "
            f"{', '.join(leaked_panther_markers)}"
        )
    return failures


def validate_panther_scaleout_20260706_result() -> list[str]:
    result_path = (
        REPO_ROOT
        / "experiments"
        / "volume_ii_panther"
        / "results"
        / "panther_h200_deepep_scaleout_2026_07_06.json"
    )
    result = load_json_object(result_path)
    return validate_panther_scaleout_20260706_payload(result)


def _scaleout_06_environment(environment: object) -> list[str]:
    if not isinstance(environment, dict):
        return ["volume-ii-panther: DeepEP scale-out environment changed"]
    failures: list[str] = []
    if environment.get("node_count") != 2:
        failures.append("volume-ii-panther: DeepEP scale-out node_count changed")
    if environment.get("nodes") != ["redacted", "redacted"]:
        failures.append(
            "volume-ii-panther: DeepEP scale-out node names are not redacted"
        )
    runtime = environment.get("runtime_settings", {})
    if not isinstance(runtime, dict):
        return failures + [
            "volume-ii-panther: DeepEP scale-out runtime settings changed"
        ]
    expected = {
        "EP_NIC_NAME": "mlx5_bond_0",
        "GPUS_PER_NODE": "2",
        "MASTER_ADDR": "redacted-master",
        "NCCL_IB_HCA": "mlx5_bond_0",
        "NCCL_NVLS_ENABLE": "0",
        "WORLD_SIZE": "2",
    }
    for key, value in expected.items():
        if runtime.get(key) != value:
            failures.append(
                f"volume-ii-panther: DeepEP scale-out runtime {key} changed"
            )
    return failures


def _scaleout_06_nodes(node_records: object) -> list[str]:
    if not isinstance(node_records, list):
        return [
            "volume-ii-panther: DeepEP scale-out node_records changed",
            "volume-ii-panther: DeepEP scale-out hostnames are not redacted",
        ]
    hostnames = []
    for node in node_records:
        stack = node.get("python_stack", {}) if isinstance(node, dict) else {}
        hostnames.append(stack.get("hostname") if isinstance(stack, dict) else None)
    if hostnames == ["redacted", "redacted"]:
        return []
    return ["volume-ii-panther: DeepEP scale-out hostnames are not redacted"]


def _scaleout_06_expected_scenarios() -> dict[str, dict[str, object]]:
    return {
        "scaleout_correctness_full_small": {
            "status": "ok",
            "status_codes": [0, 0],
            "testing_line_count_total": 288,
        },
        "scaleout_perf_first_small": {
            "status": "ok",
            "status_codes": [0, 0],
            "testing_line_count_total": 2,
        },
        "scaleout_deepseek_balanced_trace": {
            "status": "blocked",
            "status_codes": [1, 1],
            "testing_line_count_total": 2,
        },
        "scaleout_deepseek_skew_4_trace": {
            "status": "blocked",
            "status_codes": [1, 1],
            "testing_line_count_total": 2,
        },
    }


def _scaleout_06_scenario_row(
    label: str, row: object, expected: dict[str, object]
) -> list[str]:
    if not isinstance(row, dict):
        return [f"volume-ii-panther: DeepEP scale-out missing {label}"]
    failures: list[str] = []
    if row.get("node_count") != 2:
        failures.append(
            f"volume-ii-panther: DeepEP scale-out {label} node_count changed"
        )
    for field, value in expected.items():
        if row.get(field) != value:
            failures.append(
                f"volume-ii-panther: DeepEP scale-out {label} {field} changed"
            )
    if label == "scaleout_perf_first_small":
        summary = row.get("metric_summary_all_nodes", {})
        count = summary.get("record_count") if isinstance(summary, dict) else None
        if count != 20:
            failures.append(
                "volume-ii-panther: DeepEP scale-out first-mode record_count changed"
            )
    return failures


def _scaleout_06_scenarios(scenarios: object) -> list[str]:
    if not isinstance(scenarios, dict):
        return ["volume-ii-panther: DeepEP scale-out scenario_status changed"]
    expected = _scaleout_06_expected_scenarios()
    failures: list[str] = []
    if set(scenarios) != set(expected):
        failures.append(
            "volume-ii-panther: DeepEP scale-out scenarios changed: "
            f"{sorted(scenarios)}"
        )
    for label, fields in expected.items():
        failures.extend(_scaleout_06_scenario_row(label, scenarios.get(label), fields))
    return failures


def validate_panther_scaleout_20260706_payload(result: object) -> list[str]:
    if not isinstance(result, dict):
        return ["volume-ii-panther: DeepEP scale-out result is not an object"]
    failures = validate_result_payload_redaction("DeepEP scale-out result", result)
    if result.get("record_id") != "VOL2_PANTHER_H200_DEEPEP_SCALEOUT_2026_07_06":
        failures.append("volume-ii-panther: DeepEP scale-out record_id changed")
    failures.extend(_scaleout_06_environment(result.get("environment", {})))
    failures.extend(_scaleout_06_nodes(result.get("node_records", [])))
    failures.extend(_scaleout_06_scenarios(result.get("scenario_status", {})))
    return failures


def validate_panther_scaleout_20260709_result() -> list[str]:
    result_path = (
        REPO_ROOT
        / "experiments"
        / "volume_ii_panther"
        / "results"
        / "panther_h200_deepep_scaleout_2026_07_09.json"
    )
    result = load_json_object(result_path)
    return validate_panther_scaleout_20260709_payload(result)


def _scaleout_09_coverage(coverage: object) -> list[str]:
    if not isinstance(coverage, dict):
        return ["volume-ii-panther: DeepEP scale-out 2026-07-09 coverage changed"]
    expected = {
        "scenario_count": len(PANTHER_SCALEOUT_20260709_LABELS),
        "ok_labels": list(PANTHER_SCALEOUT_20260709_OK_LABELS),
        "blocked_labels": list(PANTHER_SCALEOUT_20260709_BLOCKED_LABELS),
        "bracket_labels": list(PANTHER_SCALEOUT_20260709_BRACKET_LABELS),
        "bracket_ok_labels": [],
    }
    labels = {
        "scenario_count": "scenario_count",
        "ok_labels": "ok labels",
        "blocked_labels": "blocked labels",
        "bracket_labels": "bracket labels",
        "bracket_ok_labels": "bracket ok labels",
    }
    return [
        f"volume-ii-panther: DeepEP scale-out 2026-07-09 {labels[field]} changed"
        for field, value in expected.items()
        if coverage.get(field) != value
    ]


def _scaleout_09_scenarios(scenarios: object) -> list[str]:
    if not isinstance(scenarios, dict):
        return [
            "volume-ii-panther: DeepEP scale-out 2026-07-09 scenario_status changed"
        ]
    failures: list[str] = []
    if frozenset(scenarios) != PANTHER_SCALEOUT_20260709_LABELS:
        failures.append(
            "volume-ii-panther: DeepEP scale-out 2026-07-09 scenario labels changed"
        )
    for label in PANTHER_SCALEOUT_20260709_OK_LABELS:
        row = scenarios.get(label, {})
        if not isinstance(row, dict):
            failures.append(
                f"volume-ii-panther: DeepEP scale-out 2026-07-09 missing {label}"
            )
        elif row.get("status") != "ok" or row.get("status_codes") != [0, 0]:
            failures.append(
                f"volume-ii-panther: DeepEP scale-out 2026-07-09 {label} is not ok"
            )
    for label in PANTHER_SCALEOUT_20260709_BLOCKED_LABELS:
        row = scenarios.get(label, {})
        if not isinstance(row, dict) or row.get("status") != "blocked":
            failures.append(
                f"volume-ii-panther: DeepEP scale-out 2026-07-09 {label} is not blocked"
            )
    return failures


def validate_panther_scaleout_20260709_payload(result: object) -> list[str]:
    if not isinstance(result, dict):
        return [
            "volume-ii-panther: DeepEP scale-out 2026-07-09 result is not an object"
        ]
    failures = validate_result_payload_redaction(
        "DeepEP scale-out 2026-07-09 result", result
    )
    if result.get("record_id") != "VOL2_PANTHER_H200_DEEPEP_SCALEOUT_2026_07_09":
        failures.append(
            "volume-ii-panther: DeepEP scale-out 2026-07-09 record_id changed"
        )
    failures.extend(_scaleout_09_coverage(result.get("coverage", {})))
    failures.extend(_scaleout_09_scenarios(result.get("scenario_status", {})))
    return failures


def validate_panther_deepep_followups_20260710_result() -> list[str]:
    result_path = (
        REPO_ROOT
        / "experiments"
        / "volume_ii_panther"
        / "results"
        / "panther_h200_deepep_followups_2026_07_10.json"
    )
    result = load_json_object(result_path)
    return validate_panther_deepep_followups_20260710_payload(result)


def validate_panther_deepep_followups_20260710_payload(result: object) -> list[str]:
    return validate_followup_payload(result, validate_result_payload_redaction)


from experiments.experiment_panther_campaign_evidence import (  # noqa: E402
    validate_panther_campaign_20260719_results as validate_campaign_results,
)


def validate_panther_campaign_20260719_results() -> list[str]:
    return validate_campaign_results(
        REPO_ROOT,
        validate_result_payload_redaction,
        _scaleout_09_coverage,
        _scaleout_09_scenarios,
        _followup_coverage,
        _followup_packages,
    )


from experiments.experiment_panther_source_evidence import (  # noqa: E402
    validate_volume_ii_panther_source_evidence,
)


def validate_volume_ii_panther_evidence(repo_root: Path = REPO_ROOT) -> list[str]:
    """Validate source contracts and every retained Panther evidence record."""

    failures = validate_volume_ii_panther_source_evidence(repo_root)
    failures.extend(validate_panther_scaleout_20260706_result())
    failures.extend(validate_panther_scaleout_20260709_result())
    failures.extend(validate_panther_deepep_followups_20260710_result())
    failures.extend(validate_panther_campaign_20260719_results())
    return failures
