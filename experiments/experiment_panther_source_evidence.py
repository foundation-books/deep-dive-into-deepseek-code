# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/experiment_panther_source_evidence.py
"""Source and stress-result checks for Panther experiment evidence."""

from __future__ import annotations

import json
from pathlib import Path

from experiments.experiment_panther_bandwidth_evidence import (
    _validate_deepep_bandwidth_result,
)


REPO_ROOT = Path(__file__).resolve().parent.parent


def _missing_tokens(text: str, tokens: tuple[str, ...], subject: str) -> list[str]:
    return [
        f"volume-ii-panther: {subject} missing {token}"
        for token in tokens
        if token not in text
    ]


def _validate_stress_scenarios(result: dict[str, object]) -> list[str]:
    expected = {
        "correctness_full_small": {"testing_line_count": 144},
        "perf_full_small": {"testing_line_count": 144, "metric_record_count": 1440},
        "deepseek_balanced_trace": {"metric_record_count": 10},
        "deepseek_skew_2_trace": {"metric_record_count": 10},
        "deepseek_skew_4_trace": {"metric_record_count": 10},
        "deepseek_skew_8_trace": {"metric_record_count": 10},
        "deterministic_first_small": {"testing_line_count": 1},
    }
    scenarios = result.get("scenario_status", {})
    failures: list[str] = []
    for label, fields in expected.items():
        row = scenarios.get(label) if isinstance(scenarios, dict) else None
        if not isinstance(row, dict):
            failures.append(f"volume-ii-panther: DeepEP stress missing {label}")
            continue
        if row.get("status") != "ok" or row.get("status_code") != 0:
            failures.append(f"volume-ii-panther: DeepEP stress {label} is not ok")
        failures.extend(
            f"volume-ii-panther: DeepEP stress {label} {field} changed"
            for field, value in fields.items()
            if row.get(field) != value
        )
    return failures


def _validate_stress_result(result: dict[str, object]) -> list[str]:
    failures: list[str] = []
    if result.get("record_id") != "VOL2_PANTHER_H200_DEEPEP_STRESS_2026_07_03":
        failures.append("volume-ii-panther: DeepEP stress result record_id changed")
    failures.extend(
        _missing_tokens(
            str(result.get("claim_boundary", "")),
            (
                "inter-node scale-out",
                "stale-handle rejection",
                "serving-runtime throughput",
            ),
            "DeepEP stress claim boundary",
        )
    )
    expected_open = {
        "inter-node scale-out DeepEP result",
        "stale cached-handle rejection or failure test",
        "serving-runtime throughput with DeepEP enabled",
    }
    remaining_value = result.get("remaining_open", [])
    remaining = set(remaining_value) if isinstance(remaining_value, list) else set()
    if remaining != expected_open:
        failures.append(
            f"volume-ii-panther: DeepEP stress remaining_open changed: {sorted(remaining)}"
        )
    failures.extend(_validate_stress_scenarios(result))
    traces_value = result.get("deepseek_shape_skew_traces", [])
    traces = traces_value if isinstance(traces_value, list) else []
    observed = {
        row.get("label"): row.get("unbalanced_ratio")
        for row in traces
        if isinstance(row, dict)
    }
    expected = {
        "deepseek_balanced_trace": 1,
        "deepseek_skew_2_trace": 2,
        "deepseek_skew_4_trace": 4,
        "deepseek_skew_8_trace": 8,
    }
    if observed != expected:
        failures.append(
            f"volume-ii-panther: DeepEP stress skew sweep changed: {observed}"
        )
    return failures


def _validate_physical_hca_identity(result: dict[str, object]) -> list[str]:
    failures: list[str] = []
    expected_record = "VOL2_PANTHER_H200_DEEPEP_DD758CA_MLX5_0_MATRIX_2026_07_19"
    if result.get("record_id") != expected_record:
        failures.append(
            "volume-ii-panther: physical-HCA scale-out result record_id changed"
        )

    commits = result.get("source_commits", {})
    if not isinstance(commits, dict) or commits.get("DeepEP") != (
        "dd758caf451848bd150e1046af3d0a73e5fff38d"
    ):
        failures.append(
            "volume-ii-panther: physical-HCA scale-out DeepEP revision changed"
        )

    environment = result.get("environment", {})
    runtime = (
        environment.get("runtime_settings", {}) if isinstance(environment, dict) else {}
    )
    if not isinstance(environment, dict) or environment.get("slurm_job_id") != "347287":
        failures.append("volume-ii-panther: physical-HCA scale-out Slurm job changed")
    expected_runtime = {
        "NCCL_IB_HCA": "mlx5_0",
        "EP_NIC_NAME": "mlx5_0",
        "NCCL_IB_MERGE_NICS": "0",
        "EP_DISABLE_GIN": "0",
    }
    if not isinstance(runtime, dict) or any(
        runtime.get(key) != value for key, value in expected_runtime.items()
    ):
        failures.append(
            "volume-ii-panther: physical-HCA scale-out transport settings changed"
        )
    return failures


def _validate_physical_hca_matrix(result: dict[str, object]) -> list[str]:
    failures: list[str] = []

    matrix = result.get("matrix", {})
    scenarios_value = matrix.get("scenarios", []) if isinstance(matrix, dict) else []
    scenarios = scenarios_value if isinstance(scenarios_value, list) else []
    expected_labels = {
        "scaleout_bracket_t1024_h1024_k2_e32_balanced",
        "scaleout_bracket_t2048_h2048_k4_e64_balanced",
        "scaleout_bracket_t2048_h2048_k4_e64_skew4",
        "scaleout_bracket_t4096_h4096_k4_e128_balanced",
        "scaleout_deepseek_balanced_trace",
        "scaleout_deepseek_skew_4_trace",
    }
    observed_labels = {row.get("label") for row in scenarios if isinstance(row, dict)}
    if (
        not isinstance(matrix, dict)
        or matrix.get("status") != "ok"
        or matrix.get("scenario_count") != 6
        or observed_labels != expected_labels
    ):
        failures.append(
            "volume-ii-panther: physical-HCA scale-out matrix coverage changed"
        )
    for row in scenarios:
        failures.extend(_physical_hca_scenario_failures(row))
    diagnostics = (
        matrix.get("failure_diagnostics_all_scenarios", {})
        if isinstance(matrix, dict)
        else {}
    )
    if not isinstance(diagnostics, dict) or any(
        diagnostics.get(key) != 0
        for key in (
            "deepep_timeout_line_count",
            "cuda_launch_failed_count",
            "cuda_illegal_memory_access_count",
            "qp_connection_timeout_count",
        )
    ):
        failures.append(
            "volume-ii-panther: physical-HCA scale-out failure counts changed"
        )
    return failures


def _physical_hca_scenario_failures(row: object) -> list[str]:
    if not isinstance(row, dict):
        return ["volume-ii-panther: physical-HCA scale-out has a malformed scenario"]
    if (
        row.get("status") == "ok"
        and row.get("status_codes") == [0, 0]
        and row.get("metric_record_count") == 20
    ):
        return []
    return [
        "volume-ii-panther: physical-HCA scale-out "
        f"{row.get('label')} status or metric count changed"
    ]


def _validate_physical_hca_controls(result: dict[str, object]) -> list[str]:
    failures: list[str] = []

    bandwidth = result.get("bandwidth", {})
    if (
        not isinstance(bandwidth, dict)
        or bandwidth.get("status") != "not_admitted"
        or bandwidth.get("reported_scaleout_gbps") != 0
    ):
        failures.append(
            "volume-ii-panther: physical-HCA zero-bandwidth evidence boundary changed"
        )

    controls_value = result.get("topology_controls", [])
    controls = controls_value if isinstance(controls_value, list) else []
    controls_by_job = {
        row.get("job_id"): row for row in controls if isinstance(row, dict)
    }
    all_hca = controls_by_job.get("347290", {})
    if (
        all_hca.get("status") != "blocked_topology"
        or all_hca.get("status_codes") != [1, 1]
        or all_hca.get("qp_connection_timeout_count") != 139
    ):
        failures.append("volume-ii-panther: all-physical-HCA topology control changed")
    second_hca = controls_by_job.get("347292", {})
    if second_hca.get("status") != "ok" or second_hca.get("metric_record_count") != 20:
        failures.append("volume-ii-panther: mlx5_2 physical-HCA control changed")
    return failures


def _validate_physical_hca_trace_profile(result: dict[str, object]) -> list[str]:
    failures: list[str] = []

    profile = result.get("trace_profile", {})
    profile_rows_value = profile.get("rows", []) if isinstance(profile, dict) else []
    profile_rows = profile_rows_value if isinstance(profile_rows_value, list) else []
    profile_by_ratio = {
        row.get("route_ratio"): row for row in profile_rows if isinstance(row, dict)
    }
    expected_profile = {
        "1:1": (315399.784, 97.330, 605169.803, 146.148),
        "4:1": (223018.958, 59934.201, 535152.964, 13150.844),
    }
    for ratio, means in expected_profile.items():
        row = profile_by_ratio.get(ratio, {})
        observed = (
            row.get("hybrid_dispatch_impl", {}).get("mean_us"),
            row.get("dispatch_barrier_impl", {}).get("mean_us"),
            row.get("hybrid_combine_impl", {}).get("mean_us"),
            row.get("combine_barrier_impl", {}).get("mean_us"),
        )
        if observed != means:
            failures.append(
                f"volume-ii-panther: physical-HCA {ratio} trace profile changed"
            )
    return failures


def _validate_physical_hca_scaleout_result(
    result: dict[str, object],
) -> list[str]:
    failures: list[str] = []
    for validator in (
        _validate_physical_hca_identity,
        _validate_physical_hca_matrix,
        _validate_physical_hca_controls,
        _validate_physical_hca_trace_profile,
    ):
        failures.extend(validator(result))
    return failures


def _validate_panther_run_sources(experiment: Path) -> list[str]:
    failures = _missing_tokens(
        (experiment / "run_panther_volume_ii_moe.sh").read_text(encoding="utf-8"),
        (
            "prepare_deepep_runtime_cache",
            "DEEPEP_TMPDIR",
            "EP_JIT_CACHE_DIR",
            "CUDA_CACHE_PATH",
            "TORCHINDUCTOR_CACHE_DIR",
        ),
        "run script",
    )
    failures.extend(
        _missing_tokens(
            (experiment / "README.md").read_text(encoding="utf-8"),
            (
                "DEEPEP_TMPDIR",
                "EP_JIT_CACHE_DIR",
                "CUDA_CACHE_PATH",
                "TORCHINDUCTOR_CACHE_DIR",
            ),
            "README",
        )
    )
    failures.extend(
        _missing_tokens(
            (experiment / "run_panther_deepep_stress.sh").read_text(encoding="utf-8"),
            (
                "NCCL_NVLS_ENABLE",
                "NCCL_IB_HCA",
                "EP_NIC_NAME",
                "correctness_full_small",
                "perf_full_small",
                "for ratio in 2 4 8",
                "deepseek_skew_${ratio}_trace",
                "panther_deepep_stress_summary.py",
            ),
            "DeepEP stress script",
        )
    )
    return failures


def _validate_panther_scaleout_sources(experiment: Path) -> list[str]:
    failures = _missing_tokens(
        (experiment / "run_panther_deepep_scaleout.sh").read_text(encoding="utf-8"),
        ("PYTHONPYCACHEPREFIX", "panther_deepep_scaleout_summary.py"),
        "DeepEP scale-out driver",
    )
    failures.extend(
        _missing_tokens(
            (experiment / "run_panther_deepep_scaleout_node.sh").read_text(
                encoding="utf-8"
            ),
            (
                "DEEPEP_SCALEOUT_NUM_SMS",
                "DEEPEP_SCALEOUT_NUM_QPS",
                "DEEPEP_SCALEOUT_NUM_ALLOCATED_QPS",
                "DEEPEP_SCALEOUT_ALLOW_HYBRID_MODE",
                "SCALEOUT_RESOURCE_ARGS",
                "EP_DISABLE_GIN",
                "NCCL_IB_MERGE_NICS",
                "ibv_devices",
                "ip -brief address",
            ),
            "DeepEP scale-out script",
        )
    )
    failures.extend(
        _missing_tokens(
            (experiment / "panther_deepep_scaleout_metrics.py").read_text(
                encoding="utf-8"
            ),
            ("top_non_spin_kernels", "trace_read_errors"),
            "DeepEP scale-out trace summary",
        )
    )
    return failures


def validate_volume_ii_panther_source_evidence(
    repo_root: Path = REPO_ROOT,
) -> list[str]:
    experiment = repo_root / "experiments" / "volume_ii_panther"
    failures = _validate_panther_run_sources(experiment)
    failures.extend(_validate_panther_scaleout_sources(experiment))
    result_path = experiment / "results" / "panther_h200_deepep_stress_2026_07_03.json"
    failures.extend(
        _validate_stress_result(json.loads(result_path.read_text(encoding="utf-8")))
    )
    physical_hca_path = (
        experiment
        / "results"
        / "panther_h200_deepep_physical_hca_scaleout_2026_07_19.json"
    )
    failures.extend(
        _validate_physical_hca_scaleout_result(
            json.loads(physical_hca_path.read_text(encoding="utf-8"))
        )
    )
    bandwidth_path = (
        experiment / "results" / "panther_h200_deepep_bandwidth_2026_07_20.json"
    )
    failures.extend(
        _validate_deepep_bandwidth_result(
            json.loads(bandwidth_path.read_text(encoding="utf-8"))
        )
    )
    return failures
