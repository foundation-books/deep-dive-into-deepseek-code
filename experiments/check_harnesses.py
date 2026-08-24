"""Validate the curated public projection of the experiment harness inventory."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

from . import experiment_evidence_validators as evidence_validators
from . import experiment_manifest_validation as manifest_validation
from . import harness_self_tests
from .harness_manifest_core import (
    Harness,
    run_manifest_cli,
    run_phase_validators,
    select_harnesses as select_manifest_harnesses,
)

EXPERIMENT_ROOT = Path(__file__).resolve().parent
REPO_ROOT = EXPERIMENT_ROOT.parent
PUBLIC_COMPANION_MODE = (REPO_ROOT / "NOTICE.md").is_file()
MANIFEST_ARCHITECTURE = "public-monolith-v1"
PUBLIC_COMPANION_PRIVATE_LABELS = frozenset(
    {
        "jetson-thor",
        "kernel-sweep",
        "r1-distill-sampling-5090",
        "serving-runtime-5090",
        "v4-workload-frontier",
    }
)

SHARED_REQUIRED_FILES = (
    "experiments/README.md",
    "experiments/__init__.py",
    "experiments/check_harnesses.py",
    "experiments/experiment_common.py",
    "experiments/experiment_coder_evidence.py",
    "experiments/experiment_evidence_validators.py",
    "experiments/experiment_panther_bandwidth_evidence.py",
    "experiments/experiment_panther_campaign_evidence.py",
    "experiments/experiment_panther_evidence.py",
    "experiments/experiment_panther_followup_evidence.py",
    "experiments/experiment_panther_source_evidence.py",
    "experiments/experiment_streaming.py",
    "experiments/experiment_types.py",
    "experiments/experiment_manifest_validation.py",
    "experiments/harness_self_tests.py",
    "experiments/harness_manifest_core.py",
    "experiments/devices.example.json",
)

LOCAL_RESULT_PATH_MARKERS = (
    "/" + "Users/",
    "/" + "home/",
    "/" + "private/var/folders/",
    "/" + "var/folders/",
)


HARNESSES = (
    Harness(
        "volume-i-thor-ledger",
        ("experiments/volume_i_thor/RESULT_COVERAGE.md",),
        public=True,
        self_test_exemption="documentation-only result coverage ledger",
        evidence_exemption="coverage ledger is validated by manuscript audits",
    ),
    Harness(
        "volume-i-multimodal",
        (
            "experiments/volume_i_multimodal/README.md",
            "experiments/volume_i_multimodal/market_shelf_trace.py",
        ),
        evidence_exemption="no frozen result is part of this manifest contract",
    ),
    Harness(
        "volume-i-coder",
        (
            "experiments/volume_i_coder/README.md",
            "experiments/volume_i_coder/boolcfg_patch_harness.py",
            "experiments/volume_i_coder/deepseek_boolcfg_sampler.py",
            "experiments/volume_i_coder/results/README.md",
            (
                "experiments/volume_i_coder/results/"
                "boolcfg_patch_harness_selftest_2026_07_03.json"
            ),
            (
                "experiments/volume_i_coder/results/"
                "boolcfg_deepseek_coder_6p7b_instruct_5090_2026_07_03.json"
            ),
        ),
    ),
    Harness(
        "r1-rl-verl-practitioner",
        (
            "experiments/r1_rl_verl_practitioner/README.md",
            "experiments/r1_rl_verl_practitioner/mini_r1_prompts.jsonl",
            "experiments/r1_rl_verl_practitioner/mini_r1_reward.py",
            "experiments/r1_rl_verl_practitioner/mini_r1_verl_record.example.json",
            "experiments/r1_rl_verl_practitioner/toy_reward_and_grpo.py",
        ),
        public=True,
        evidence_exemption="public companion omits reviewed hardware evidence",
    ),
    Harness(
        "system-repo-walkthroughs",
        (
            "experiments/system_repo_walkthroughs/README.md",
            "experiments/system_repo_walkthroughs/system_repo_fixture_validation.py",
            "experiments/system_repo_walkthroughs/system_repo_source_validation.py",
            "experiments/system_repo_walkthroughs/system_repo_walkthroughs.py",
            "experiments/system_repo_walkthroughs/system_repo_surfaces.py",
            "experiments/system_repo_walkthroughs/source_surface_manifest.example.json",
            "experiments/system_repo_walkthroughs/system_repo_contracts.example.json",
        ),
        public=True,
        evidence_exemption="source-surface fixtures have no runtime result record",
    ),
    Harness(
        "volume-ii-panther",
        (
            "experiments/volume_ii_panther/README.md",
            "experiments/volume_ii_panther/panther_volume_ii_probe.py",
            "experiments/volume_ii_panther/run_panther_volume_ii_moe.sh",
            "experiments/volume_ii_panther/panther_volume_ii_moe_h200.sbatch",
            "experiments/volume_ii_panther/panther_volume_ii_moe_gpu_short.sbatch",
            "experiments/volume_ii_panther/panther_h200_peer_bw.sbatch",
            "experiments/volume_ii_panther/panther_torch_h200_install.sbatch",
            "experiments/volume_ii_panther/panther_deepep_stress_h200.sbatch",
            "experiments/volume_ii_panther/run_panther_deepep_stress.sh",
            "experiments/volume_ii_panther/panther_deepep_stress_summary.py",
            "experiments/volume_ii_panther/panther_deepep_scaleout_h200.sbatch",
            "experiments/volume_ii_panther/run_panther_deepep_scaleout.sh",
            "experiments/volume_ii_panther/run_panther_deepep_scaleout_node.sh",
            "experiments/volume_ii_panther/panther_deepep_scaleout_summary.py",
            "experiments/volume_ii_panther/panther_deepep_followups_h200.sbatch",
            "experiments/volume_ii_panther/run_panther_deepep_followups.sh",
            "experiments/volume_ii_panther/panther_deepep_followups_summary.py",
            "experiments/volume_ii_panther/panther_deepep_stale_handle_probe.py",
            "experiments/volume_ii_panther/panther_deepep_serving_throughput_probe.py",
            "experiments/volume_ii_panther/results/panther_h200_moe_2026_07_02.json",
            (
                "experiments/volume_ii_panther/results/"
                "panther_h200_deepep_stress_2026_07_03.json"
            ),
            (
                "experiments/volume_ii_panther/results/"
                "panther_h200_deepep_scaleout_2026_07_06.json"
            ),
            (
                "experiments/volume_ii_panther/results/"
                "panther_h200_deepep_scaleout_2026_07_09.json"
            ),
            (
                "experiments/volume_ii_panther/results/"
                "panther_h200_deepep_followups_2026_07_10.json"
            ),
        ),
        self_test_exemption="cluster jobs require Panther hardware and scheduler",
    ),
)


validate_python = manifest_validation.validate_python
validate_jsonl = manifest_validation.validate_jsonl


def validate_required_files(label: str, required_files: tuple[str, ...]) -> list[str]:
    return manifest_validation.validate_required_files(REPO_ROOT, label, required_files)


def validate_volume_ii_panther_evidence() -> list[str]:
    return evidence_validators.validate_volume_ii_panther_evidence(REPO_ROOT)


validate_result_payload_redaction = (
    evidence_validators.validate_result_payload_redaction
)
validate_panther_scaleout_20260706_result = (
    evidence_validators.validate_panther_scaleout_20260706_result
)
validate_panther_scaleout_20260706_payload = (
    evidence_validators.validate_panther_scaleout_20260706_payload
)
validate_panther_scaleout_20260709_result = (
    evidence_validators.validate_panther_scaleout_20260709_result
)
validate_panther_scaleout_20260709_payload = (
    evidence_validators.validate_panther_scaleout_20260709_payload
)
validate_panther_deepep_followups_20260710_result = (
    evidence_validators.validate_panther_deepep_followups_20260710_result
)
validate_panther_deepep_followups_20260710_payload = (
    evidence_validators.validate_panther_deepep_followups_20260710_payload
)


def validate_volume_i_multimodal_self_test() -> list[str]:
    module_path = (
        REPO_ROOT / "experiments" / "volume_i_multimodal" / "market_shelf_trace.py"
    )
    try:
        module = load_module_from_path("market_shelf_trace", module_path)
        module.self_test()
    except Exception as exc:
        return [f"volume-i-multimodal: self-test failed: {exc}"]
    return []


def validate_volume_i_coder_self_test() -> list[str]:
    module_path = (
        REPO_ROOT / "experiments" / "volume_i_coder" / "boolcfg_patch_harness.py"
    )
    try:
        module = load_module_from_path("boolcfg_patch_harness", module_path)
        module.self_test(allow_trusted_generated_code=True)
    except Exception as exc:
        return [f"volume-i-coder: self-test failed: {exc}"]
    return []


validate_volume_i_coder_evidence = evidence_validators.validate_volume_i_coder_evidence


def load_manifest_validation_module() -> ModuleType:
    """Load manifest validation from the active projected repository root.

    Public-release isolation tests replace ``REPO_ROOT`` with a temporary
    projection, so this path-based fixture boundary cannot use the installed
    ``experiments`` package.
    """

    module_path = REPO_ROOT / "experiments" / "experiment_manifest_validation.py"
    spec = importlib.util.spec_from_file_location(
        "experiment_manifest_validation", module_path
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load import spec for {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_module_from_path(module_name: str, module_path: Path) -> ModuleType:
    """Load a self-test target from the active projected repository root.

    Harness self-tests deliberately exercise files in an isolated public
    projection rather than sibling modules from the importing package.
    """

    spec = importlib.util.spec_from_file_location(module_name, module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not load import spec for {module_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def validate_manifest_helper_contracts() -> list[str]:
    try:
        validation = load_manifest_validation_module()
    except Exception as exc:
        return [
            f"shared-support: could not import experiment_manifest_validation.py: {exc}"
        ]

    config_path = REPO_ROOT / "experiments" / "devices.example.json"
    try:
        validation.load_device_config(config_path)
    except Exception as exc:
        return [f"shared-support: devices.example.json failed validation: {exc}"]

    if (
        validation.remote_output_path(
            {"label": "gpu-a", "remote_output_root": "/tmp/out"},
            "run-1",
            "/tmp/default",
        )
        != "/tmp/out/run-1/gpu-a"
    ):
        return ["shared-support: remote_output_path contract changed"]

    return []


def validate_r1_rl_verl_practitioner_self_test() -> list[str]:
    return harness_self_tests.validate_r1_rl_verl_practitioner(REPO_ROOT)


def validate_system_repo_walkthroughs_self_test() -> list[str]:
    return harness_self_tests.validate_system_repo_walkthroughs(REPO_ROOT)


SELF_TEST_VALIDATORS = {
    "r1-rl-verl-practitioner": validate_r1_rl_verl_practitioner_self_test,
    "system-repo-walkthroughs": validate_system_repo_walkthroughs_self_test,
    "volume-i-coder": validate_volume_i_coder_self_test,
    "volume-i-multimodal": validate_volume_i_multimodal_self_test,
}

EVIDENCE_VALIDATORS = {
    "volume-i-coder": validate_volume_i_coder_evidence,
    "volume-ii-panther": validate_volume_ii_panther_evidence,
}


def validate_public_companion_boundary() -> list[str]:
    if not PUBLIC_COMPANION_MODE:
        return []
    labels = {harness.label for harness in HARNESSES}
    labels.update(SELF_TEST_VALIDATORS)
    labels.update(EVIDENCE_VALIDATORS)
    leaked = sorted(labels & PUBLIC_COMPANION_PRIVATE_LABELS)
    if not leaked:
        return []
    return ["public companion includes private harness label(s): " + ", ".join(leaked)]


def select_harnesses(labels: list[str]) -> tuple[Harness, ...]:
    return select_manifest_harnesses(
        HARNESSES, labels, public_only=PUBLIC_COMPANION_MODE
    )


def validate_manifest(
    command: str = "check", only_labels: list[str] | None = None
) -> list[str]:
    failures: list[str] = []
    if command in {"self-test", "full"} and not __debug__:
        failures.append(
            "self-test execution requires Python assertions; rerun without "
            "PYTHONOPTIMIZE or -O"
        )
        return failures
    if MANIFEST_ARCHITECTURE != "public-monolith-v1":
        failures.append("public experiment manifest architecture marker is invalid")
    failures.extend(validate_public_companion_boundary())
    failures.extend(
        evidence_validators.validate_maintained_inventory(
            REPO_ROOT, SHARED_REQUIRED_FILES, HARNESSES
        )
    )
    failures.extend(
        evidence_validators.validate_phase_declarations(
            HARNESSES, SELF_TEST_VALIDATORS, EVIDENCE_VALIDATORS
        )
    )
    try:
        selected = select_harnesses(only_labels or [])
    except ValueError as exc:
        return [str(exc)]

    shared_failures = validate_required_files("shared", SHARED_REQUIRED_FILES)
    failures.extend(shared_failures)
    harness_structure_ok: dict[str, bool] = {}
    for harness in selected:
        harness_failures = validate_required_files(
            harness.label, harness.required_files
        )
        failures.extend(harness_failures)
        harness_structure_ok[harness.label] = not harness_failures

    shared_ok = not shared_failures
    if shared_ok:
        helper_failures = validate_manifest_helper_contracts()
        failures.extend(helper_failures)
        shared_ok = not helper_failures

    failures.extend(
        run_phase_validators(
            selected,
            shared_ok=shared_ok,
            harness_structure_ok=harness_structure_ok,
            command=command,
            self_test_validators=SELF_TEST_VALIDATORS,
            evidence_validators=EVIDENCE_VALIDATORS,
        )
    )
    return failures


def main(argv: list[str] | None = None) -> int:
    return run_manifest_cli(HARNESSES, validate_manifest, argv)


if __name__ == "__main__":
    raise SystemExit(main())
