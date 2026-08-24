# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/experiment_panther_campaign_evidence.py
"""Reviewed evidence checks for the July 19 Panther campaign."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from experiments.experiment_types import load_json_object


ObjectValidator = Callable[[object], list[str]]
RedactionValidator = Callable[[str, object], list[str]]

PANTHER_CAMPAIGN_20260719_RESULTS = {
    "MoE diagnostic": (
        "experiments/volume_ii_panther/results/"
        "panther_h200_moe_diagnostic_2026_07_19.json",
        "VOL2_PANTHER_H200_MOE_DIAGNOSTIC_2026_07_19",
        "job_346692_stdout_sha256",
        "122d431f2806d95cbd30826b54abc774ce21bbb05cb3b6ae72a5ddf6c1ba161b",
    ),
    "DeepEP stress replication": (
        "experiments/volume_ii_panther/results/"
        "panther_h200_deepep_stress_2026_07_18.json",
        "VOL2_PANTHER_H200_DEEPEP_STRESS_2026_07_18",
        "summary_json_sha256",
        "43dc57346dd7ebc53a8575b551b0cad8aa607ee7b7f24d86c19a4f0c81ceee49",
    ),
    "DeepEP scale-out replication": (
        "experiments/volume_ii_panther/results/"
        "panther_h200_deepep_scaleout_2026_07_18.json",
        "VOL2_PANTHER_H200_DEEPEP_SCALEOUT_2026_07_18",
        "summary_json_sha256",
        "70c1de4a681dce4f74aabc4a064956c538546dfbcf9089d97ecbb7533dd51c2d",
    ),
    "DeepEP scale-out synchronization retry": (
        "experiments/volume_ii_panther/results/"
        "panther_h200_deepep_scaleout_2026_07_19.json",
        "VOL2_PANTHER_H200_DEEPEP_SCALEOUT_2026_07_19_SM90FIX_60D4403",
        "summary_json_sha256",
        "db475ba53e231bdc76d5435519fd2ce0b9a6bb7ad8f3df2a9130d28635c42a3b",
    ),
    "DeepEP follow-up replication": (
        "experiments/volume_ii_panther/results/"
        "panther_h200_deepep_followups_2026_07_19.json",
        "VOL2_PANTHER_H200_DEEPEP_FOLLOWUPS_2026_07_19",
        "summary_json_sha256",
        "a6bdc5fc36413320e7abf0cb84f6ce4bc4e9803e6e71d2a80e7443b767d84c7a",
    ),
    "serving trace diagnostic": (
        "experiments/volume_ii_panther/results/"
        "panther_h200_serving_trace_2026_07_19_diagnostic.json",
        "VOL2_PANTHER_H200_SERVING_TRACE_DIAGNOSTIC_2026_07_19",
        "status_json_sha256",
        "fc328f08dce34fc1a6dc9a2c03474730e0cd77ec00c1f71a38346734ecccb9a3",
    ),
    "serving trace replication": (
        "experiments/volume_ii_panther/results/"
        "panther_h200_serving_trace_2026_07_19.json",
        "CH20_CH32_CH34_CH35_PANTHER_H200_SERVING_TRACE_2026_07_19",
        "result_json_sha256",
        "3c52862f764ec92df94d97e439ee4b467da8434ae164e80647e3b0092eab3038",
    ),
    "kernel sweep replication": (
        "experiments/kernel_sweep/results/kernel_sweep_h200_20260719_job346695.json",
        "VOL2_KERNEL_SWEEP_H200_346695",
        "raw_json_sha256",
        "18e32280c7004379d4d21ccb3a7ea98a2d0119ca76f7dfb64acbbc5187a0f03a",
    ),
}


def _campaign_review_failures(
    label: str,
    result: object,
    expected_hash_key: str,
    expected_hash: str,
    redaction_validator: RedactionValidator,
) -> list[str]:
    if not isinstance(result, dict):
        return [f"volume-ii-panther: {label} result is not an object"]
    failures = redaction_validator(label, result)
    review = result.get("review", {})
    raw_artifacts = review.get("raw_artifacts", {}) if isinstance(review, dict) else {}
    if (
        not isinstance(raw_artifacts, dict)
        or raw_artifacts.get(expected_hash_key) != expected_hash
    ):
        failures.append(f"volume-ii-panther: {label} raw artifact hash changed")
    if not isinstance(review, dict) or review.get("reviewed_utc") != "2026-07-19":
        failures.append(f"volume-ii-panther: {label} review date changed")
    return failures


def _campaign_moe_failures(result: object) -> list[str]:
    if not isinstance(result, dict):
        return ["volume-ii-panther: campaign MoE result changed"]
    failures: list[str] = []
    if result.get("status") != "partial":
        failures.append("volume-ii-panther: campaign MoE status changed")
    jobs = result.get("source_jobs", {})
    if not isinstance(jobs, dict) or set(jobs) != {"346691", "346692", "346698"}:
        failures.append("volume-ii-panther: campaign MoE source jobs changed")
    records = result.get("records", [])
    by_label = (
        {
            row.get("label"): row
            for row in records
            if isinstance(row, dict) and isinstance(row.get("label"), str)
        }
        if isinstance(records, list)
        else {}
    )
    expected_ok = {
        "moe_dispatch_combine_replay",
        "eplb_rebalance",
        "dualpipe_schedule",
        "torch_peer_bandwidth",
        "cuda_peer_copy_baseline",
    }
    if any(by_label.get(label, {}).get("status") != "ok" for label in expected_ok):
        failures.append("volume-ii-panther: campaign MoE completed rows changed")
    peer = by_label.get("cuda_peer_copy_baseline", {})
    if peer.get("range_gb_per_s") != [395.104, 397.538]:
        failures.append("volume-ii-panther: campaign CUDA peer-copy range changed")
    if by_label.get("deepep_optional_build", {}).get("status") != "blocked_build":
        failures.append("volume-ii-panther: campaign DeepEP build blocker changed")
    return failures


def _campaign_stress_failures(result: object) -> list[str]:
    if not isinstance(result, dict):
        return ["volume-ii-panther: campaign stress result changed"]
    expected = {
        "correctness_full_small": (144, 0),
        "perf_full_small": (144, 1440),
        "deepseek_balanced_trace": (1, 10),
        "deepseek_skew_2_trace": (1, 10),
        "deepseek_skew_4_trace": (1, 10),
        "deepseek_skew_8_trace": (1, 10),
        "deterministic_first_small": (1, 0),
    }
    scenarios = result.get("scenarios", [])
    by_label = (
        {
            row.get("label"): row
            for row in scenarios
            if isinstance(row, dict) and isinstance(row.get("label"), str)
        }
        if isinstance(scenarios, list)
        else {}
    )
    failures: list[str] = []
    if set(by_label) != set(expected):
        failures.append("volume-ii-panther: campaign stress labels changed")
    for label, (testing_lines, metric_rows) in expected.items():
        row = by_label.get(label, {})
        metrics = row.get("metrics", {}) if isinstance(row, dict) else {}
        if (
            row.get("status") != "ok"
            or row.get("testing_line_count") != testing_lines
            or not isinstance(metrics, dict)
            or metrics.get("record_count") != metric_rows
        ):
            failures.append(f"volume-ii-panther: campaign stress {label} changed")
    return failures


def _campaign_scaleout_failures(
    result: object,
    coverage_validator: ObjectValidator,
    scenarios_validator: ObjectValidator,
) -> list[str]:
    if not isinstance(result, dict):
        return ["volume-ii-panther: campaign scale-out result changed"]
    failures = coverage_validator(result.get("coverage", {}))
    failures.extend(scenarios_validator(result.get("scenario_status", {})))
    review = result.get("review", {})
    slurm = review.get("slurm", {}) if isinstance(review, dict) else {}
    if not isinstance(slurm, dict) or slurm.get("state") != "FAILED":
        failures.append("volume-ii-panther: campaign scale-out Slurm state changed")
    return failures


def _campaign_followup_failures(
    result: object,
    coverage_validator: ObjectValidator,
    packages_validator: ObjectValidator,
) -> list[str]:
    if not isinstance(result, dict):
        return ["volume-ii-panther: campaign follow-up result changed"]
    failures = coverage_validator(result)
    scenarios = result.get("scenario_status", {})
    if not isinstance(scenarios, dict):
        return failures + ["volume-ii-panther: campaign follow-up scenarios changed"]
    stale = scenarios.get("stale_cached_handle_rejection", {})
    serving = scenarios.get("serving_runtime_throughput_deepep", {})
    if (
        not isinstance(stale, dict)
        or stale.get("status") != "blocked_runtime"
        or stale.get("source_job") != "346697"
    ):
        failures.append("volume-ii-panther: campaign stale-handle blocker changed")
    if (
        not isinstance(serving, dict)
        or serving.get("status") != "blocked_dependency"
        or serving.get("source_job") != "346697"
    ):
        failures.append("volume-ii-panther: campaign serving blocker changed")
    failures.extend(
        packages_validator(
            serving.get("package_status", {}) if isinstance(serving, dict) else {}
        )
    )
    return failures


def _campaign_serving_failures(result: object) -> list[str]:
    if not isinstance(result, dict):
        return ["volume-ii-panther: campaign serving diagnostic changed"]
    failures: list[str] = []
    failure = result.get("failure", {})
    if result.get("status") != "blocked_harness_import":
        failures.append("volume-ii-panther: campaign serving diagnostic status changed")
    if (
        not isinstance(failure, dict)
        or failure.get("measurement_artifact_created") is not False
        or failure.get("type") != "ModuleNotFoundError"
    ):
        failures.append(
            "volume-ii-panther: campaign serving diagnostic failure changed"
        )
    return failures


def _campaign_serving_replication_failures(result: object) -> list[str]:
    if not isinstance(result, dict):
        return ["volume-ii-panther: campaign serving replication changed"]
    expected_revision = "e063262dac8366fc1f28a4da0ff3c50ea66259ca"
    tokenizer = result.get("tokenizer", {})
    generation = result.get("generation", {})
    cache = generation.get("cache_summary", {}) if isinstance(generation, dict) else {}
    review = result.get("review", {})
    slurm = review.get("slurm", {}) if isinstance(review, dict) else {}
    checks = (
        (
            result.get("status") == "completed",
            "campaign serving replication status changed",
        ),
        (
            _record_matches(
                tokenizer,
                {
                    "requested_revision": expected_revision,
                    "resolved_revision": expected_revision,
                    "rendered_token_count": 89,
                    "direct_template_token_count": 89,
                    "direct_ids_match_rendered": True,
                },
            ),
            "campaign serving tokenizer record changed",
        ),
        (
            _record_matches(
                generation,
                {
                    "status": "completed",
                    "requested_revision": expected_revision,
                    "resolved_revision": expected_revision,
                    "input_token_count": 89,
                    "generated_token_count": 48,
                    "generated_text_sha256": (
                        "9b7d03ffb912ef44c222f25abf32b197a91bfad1ab452a0c1e2336ab391f0a33"
                    ),
                },
            ),
            "campaign serving generation record changed",
        ),
        (
            _record_matches(cache, {"total_bytes": 26738688}),
            "campaign serving cache record changed",
        ),
        (
            _record_matches(
                slurm,
                {"job_id": "346726", "state": "COMPLETED", "exit_code": "0:0"},
            ),
            "campaign serving Slurm record changed",
        ),
    )
    return [f"volume-ii-panther: {message}" for passed, message in checks if not passed]


def _record_matches(record: object, expected: dict[str, object]) -> bool:
    return isinstance(record, dict) and all(
        record.get(field) == value for field, value in expected.items()
    )


def _campaign_kernel_failures(result: object) -> list[str]:
    if not isinstance(result, dict):
        return ["volume-ii-panther: campaign kernel result changed"]
    failures: list[str] = []
    if result.get("status") != "partial" or result.get("status_counts") != {
        "blocked": 1,
        "not_applicable": 1,
        "ok": 18,
    }:
        failures.append("volume-ii-panther: campaign kernel status counts changed")
    records = result.get("records", [])
    if not isinstance(records, list) or len(records) != 20:
        failures.append("volume-ii-panther: campaign kernel row count changed")
    return failures


def validate_panther_campaign_20260719_results(
    repo_root: Path,
    redaction_validator: RedactionValidator,
    scaleout_coverage_validator: ObjectValidator,
    scaleout_scenarios_validator: ObjectValidator,
    followup_coverage_validator: ObjectValidator,
    followup_packages_validator: ObjectValidator,
) -> list[str]:
    """Freeze reviewed outcomes and blockers from the July 19 campaign."""

    loaded: dict[str, object] = {}
    failures: list[str] = []
    for label, (
        relative,
        record_id,
        hash_key,
        raw_hash,
    ) in PANTHER_CAMPAIGN_20260719_RESULTS.items():
        result = load_json_object(repo_root / relative)
        loaded[label] = result
        failures.extend(
            _campaign_review_failures(
                label, result, hash_key, raw_hash, redaction_validator
            )
        )
        if not isinstance(result, dict) or result.get("record_id") != record_id:
            failures.append(f"volume-ii-panther: {label} record_id changed")
    failures.extend(_campaign_moe_failures(loaded["MoE diagnostic"]))
    failures.extend(_campaign_stress_failures(loaded["DeepEP stress replication"]))
    failures.extend(
        _campaign_scaleout_failures(
            loaded["DeepEP scale-out replication"],
            scaleout_coverage_validator,
            scaleout_scenarios_validator,
        )
    )
    failures.extend(
        _campaign_scaleout_failures(
            loaded["DeepEP scale-out synchronization retry"],
            scaleout_coverage_validator,
            scaleout_scenarios_validator,
        )
    )
    failures.extend(
        _campaign_followup_failures(
            loaded["DeepEP follow-up replication"],
            followup_coverage_validator,
            followup_packages_validator,
        )
    )
    failures.extend(_campaign_serving_failures(loaded["serving trace diagnostic"]))
    failures.extend(
        _campaign_serving_replication_failures(loaded["serving trace replication"])
    )
    failures.extend(_campaign_kernel_failures(loaded["kernel sweep replication"]))
    return failures
