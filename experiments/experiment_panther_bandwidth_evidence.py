# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/experiment_panther_bandwidth_evidence.py
"""DeepEP bandwidth-result checks for Panther experiment evidence."""

from __future__ import annotations


def _validate_deepep_bandwidth_identity(result: dict[str, object]) -> list[str]:
    failures: list[str] = []
    expected_record = (
        "VOL2_PANTHER_H200_DEEPEP_DD758CA_MLX5_0_BANDWIDTH_REVIEWED_2026_07_20"
    )
    if result.get("record_id") != expected_record:
        failures.append("volume-ii-panther: DeepEP bandwidth record_id changed")
    if result.get("evidence_state") != "reviewed":
        failures.append("volume-ii-panther: DeepEP bandwidth review state changed")

    commits = result.get("source_commits", {})
    if not isinstance(commits, dict) or commits.get("DeepEP") != (
        "dd758caf451848bd150e1046af3d0a73e5fff38d"
    ):
        failures.append("volume-ii-panther: DeepEP bandwidth revision changed")

    source_jobs = result.get("source_jobs", {})
    expected_jobs = {
        "347676": ("COMPLETED", "0:0", None),
        "347703": ("COMPLETED", "0:0", None),
        "347673": ("CANCELLED", None, "blocked_infrastructure"),
    }
    if not isinstance(source_jobs, dict):
        failures.append("volume-ii-panther: DeepEP bandwidth jobs are malformed")
    else:
        for job_id, (state, exit_code, evidence_class) in expected_jobs.items():
            row = source_jobs.get(job_id, {})
            if (
                not isinstance(row, dict)
                or row.get("state") != state
                or (exit_code is not None and row.get("exit_code") != exit_code)
                or (
                    evidence_class is not None
                    and row.get("evidence_class") != evidence_class
                )
            ):
                failures.append(
                    f"volume-ii-panther: DeepEP bandwidth job {job_id} changed"
                )
    return failures


def _validate_deepep_bandwidth_measurement_contract(
    result: dict[str, object],
) -> list[str]:
    failures: list[str] = []

    correctness = result.get("correctness", {})
    expected_correctness = {
        "status": "ok",
        "scenario_count": 8,
        "blocked_scenario_count": 0,
        "small_shape_testing_lines_total": 288,
    }
    if not isinstance(correctness, dict) or any(
        correctness.get(key) != value for key, value in expected_correctness.items()
    ):
        failures.append("volume-ii-panther: DeepEP bandwidth correctness changed")

    instrumentation = result.get("instrumentation", {})
    expected_instrumentation = {
        "decimals": 3,
        "replacement_count": 15,
        "source_tree_mutated": False,
    }
    if not isinstance(instrumentation, dict) or any(
        instrumentation.get(key) != value
        for key, value in expected_instrumentation.items()
    ):
        failures.append("volume-ii-panther: DeepEP bandwidth instrumentation changed")
    return failures


def _validate_deepep_bandwidth_sweep(result: dict[str, object]) -> list[str]:
    failures: list[str] = []

    sweep = result.get("shape_sweep", {})
    sweep_rows_value = sweep.get("rows", []) if isinstance(sweep, dict) else []
    sweep_rows = sweep_rows_value if isinstance(sweep_rows_value, list) else []
    sweep_by_label = {
        row.get("label"): row for row in sweep_rows if isinstance(row, dict)
    }
    expected_sweep = {
        "scaleout_deepseek_balanced_trace": ((0.095, 5.988), (0.096, 0.096)),
        "scaleout_deepseek_skew_4_trace": ((0.135, 2.393), (0.031, 0.079)),
    }
    if (
        not isinstance(sweep, dict)
        or sweep.get("status") != "ok"
        or len(sweep_rows) != 7
    ):
        failures.append("volume-ii-panther: DeepEP bandwidth shape sweep changed")
    for label, (dispatch_range, combine_range) in expected_sweep.items():
        row = sweep_by_label.get(label, {})
        dispatch = row.get("ordinary_dispatch_scaleout_gb_per_s", {})
        combine = row.get("ordinary_combine_scaleout_gb_per_s", {})
        observed = (
            (dispatch.get("min"), dispatch.get("max"))
            if isinstance(dispatch, dict)
            else None,
            (combine.get("min"), combine.get("max"))
            if isinstance(combine, dict)
            else None,
        )
        if observed != (dispatch_range, combine_range):
            failures.append(
                f"volume-ii-panther: DeepEP bandwidth sweep {label} changed"
            )
    return failures


def _validate_deepep_bandwidth_replication(result: dict[str, object]) -> list[str]:
    failures: list[str] = []

    replication = result.get("deepseek_shape_replication", {})
    replication_rows_value = (
        replication.get("rows", []) if isinstance(replication, dict) else []
    )
    replication_rows = (
        replication_rows_value if isinstance(replication_rows_value, list) else []
    )
    replication_by_key = {
        (row.get("job_id"), row.get("route_ratio")): row
        for row in replication_rows
        if isinstance(row, dict)
    }
    expected_dispatch = {
        ("347676", "1:1"): [0.095, 5.988],
        ("347703", "1:1"): [0.095, 5.971],
        ("347676", "4:1"): [0.135, 2.393],
        ("347703", "4:1"): [0.135, 2.179],
    }
    if (
        not isinstance(replication, dict)
        or replication.get("status") != "ok"
        or len(replication_rows) != 4
    ):
        failures.append("volume-ii-panther: DeepEP bandwidth replication changed")
    for key, expected_range in expected_dispatch.items():
        row = replication_by_key.get(key, {})
        operations = row.get("operations_scaleout_gb_per_s", {})
        observed_range = (
            operations.get("dispatch") if isinstance(operations, dict) else None
        )
        if observed_range != expected_range:
            failures.append(
                "volume-ii-panther: DeepEP bandwidth replication "
                f"{key[0]} {key[1]} changed"
            )
    return failures


def _validate_deepep_bandwidth_review(result: dict[str, object]) -> list[str]:
    failures: list[str] = []

    review = result.get("review", {})
    artifacts = review.get("raw_artifacts", {}) if isinstance(review, dict) else {}
    expected_hashes = {
        "primary_summary_sha256": (
            "3a904a551d0d121dbbca47f35c03691c2af76e82d7a7a78b205fde2adb7dc302"
        ),
        "replicate_summary_sha256": (
            "3dc0418b2e2ee65c6540314b5a9d1c08eb5c13e2ad46f09c7b6548c77a47596b"
        ),
    }
    if not isinstance(artifacts, dict) or any(
        artifacts.get(key) != value for key, value in expected_hashes.items()
    ):
        failures.append("volume-ii-panther: DeepEP bandwidth raw hashes changed")

    remaining_value = result.get("remaining_open", [])
    remaining = set(remaining_value) if isinstance(remaining_value, list) else set()
    required_open = {
        "clean stale cached-handle rejection",
        "serving-runtime throughput with DeepEP enabled",
        "compute-aligned communication-bubble trace",
    }
    if not required_open.issubset(remaining):
        failures.append("volume-ii-panther: DeepEP bandwidth open boundary changed")
    return failures


def _validate_deepep_bandwidth_result(result: dict[str, object]) -> list[str]:
    failures: list[str] = []
    for validator in (
        _validate_deepep_bandwidth_identity,
        _validate_deepep_bandwidth_measurement_contract,
        _validate_deepep_bandwidth_sweep,
        _validate_deepep_bandwidth_replication,
        _validate_deepep_bandwidth_review,
    ):
        failures.extend(validator(result))
    return failures
