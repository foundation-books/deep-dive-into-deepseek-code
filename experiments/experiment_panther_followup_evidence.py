# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/experiment_panther_followup_evidence.py
"""Validation helpers for retained Panther DeepEP follow-up evidence."""

from __future__ import annotations

from collections.abc import Callable

RedactionValidator = Callable[[str, object], list[str]]


def followup_coverage(result: object) -> list[str]:
    if not isinstance(result, dict):
        return ["volume-ii-panther: DeepEP follow-ups result changed"]
    failures: list[str] = []
    coverage = result.get("coverage", {})
    if not isinstance(coverage, dict):
        failures.append("volume-ii-panther: DeepEP follow-ups coverage changed")
    else:
        expected = {
            "scenario_count": 2,
            "ok_labels": [],
            "blocked_labels": [
                "stale_cached_handle_rejection",
                "serving_runtime_throughput_deepep",
            ],
        }
        labels = {
            "scenario_count": "scenario_count",
            "ok_labels": "ok labels",
            "blocked_labels": "blocked labels",
        }
        failures.extend(
            f"volume-ii-panther: DeepEP follow-ups {labels[field]} changed"
            for field, value in expected.items()
            if coverage.get(field) != value
        )
    expected_open = [
        "stale cached-handle rejection as a clean failure/recompute path",
        "serving-runtime throughput with DeepEP enabled in an SGLang-capable environment",
    ]
    if result.get("remaining_open") != expected_open:
        failures.append("volume-ii-panther: DeepEP follow-ups remaining_open changed")
    return failures


def followup_stale(stale: object) -> list[str]:
    if not isinstance(stale, dict):
        return ["volume-ii-panther: DeepEP follow-ups missing stale row"]
    failures: list[str] = []
    expected_fields = {
        "status": ("blocked_runtime", "stale status"),
        "source_job": ("344450", "stale job"),
    }
    failures.extend(
        f"volume-ii-panther: DeepEP follow-ups {label} changed"
        for field, (value, label) in expected_fields.items()
        if stale.get(field) != value
    )
    result = stale.get("result", "")
    if not isinstance(result, str) or "failure 719" not in result:
        failures.append("volume-ii-panther: DeepEP follow-ups stale failure changed")
    assertions = stale.get("stdout_assertion_samples", [])
    if not isinstance(assertions, list):
        failures.append(
            "volume-ii-panther: DeepEP follow-ups stale assertion samples changed"
        )
        assertions = []
    has_expected_assertion = any(
        isinstance(sample, str) and "dispatch_copy_epilogue.cuh:106" in sample
        for sample in assertions
    )
    if not has_expected_assertion:
        failures.append("volume-ii-panther: DeepEP follow-ups stale assertion changed")
    return failures


def followup_packages(package_status: object) -> list[str]:
    failures: list[str] = []
    if not isinstance(package_status, dict):
        failures.append("volume-ii-panther: DeepEP follow-ups package status changed")
        package_status = {}
    for package, expected in {"torch": True, "deep_ep": True, "sglang": False}.items():
        row = package_status.get(package, {})
        installed = row.get("installed") if isinstance(row, dict) else None
        if installed is not expected:
            failures.append(
                f"volume-ii-panther: DeepEP follow-ups package {package} "
                f"installed={installed}"
            )
    return failures


def followup_serving(serving: object) -> list[str]:
    if not isinstance(serving, dict):
        return ["volume-ii-panther: DeepEP follow-ups missing serving row"]
    expected = {
        "status": ("blocked_dependency", "serving status"),
        "source_job": ("344448", "serving job"),
        "error": (
            "SGLang DeepEP token dispatcher surface is not installed",
            "serving error",
        ),
        "sglang_deepep_surface_available": (False, "serving surface"),
    }
    failures = [
        f"volume-ii-panther: DeepEP follow-ups {label} changed"
        for field, (value, label) in expected.items()
        if serving.get(field) != value
    ]
    failures.extend(followup_packages(serving.get("package_status", {})))
    return failures


def validate_followup_payload(
    result: object, redaction_validator: RedactionValidator
) -> list[str]:
    if not isinstance(result, dict):
        return [
            "volume-ii-panther: DeepEP follow-ups 2026-07-10 result is not an object"
        ]
    failures = redaction_validator("DeepEP follow-ups 2026-07-10 result", result)
    if result.get("record_id") != "VOL2_PANTHER_H200_DEEPEP_FOLLOWUPS_2026_07_10":
        failures.append(
            "volume-ii-panther: DeepEP follow-ups 2026-07-10 record_id changed"
        )
    failures.extend(followup_coverage(result))
    scenarios = result.get("scenario_status", {})
    if not isinstance(scenarios, dict):
        return failures + [
            "volume-ii-panther: DeepEP follow-ups scenario_status changed"
        ]
    failures.extend(followup_stale(scenarios.get("stale_cached_handle_rejection", {})))
    failures.extend(
        followup_serving(scenarios.get("serving_runtime_throughput_deepep", {}))
    )
    return failures
