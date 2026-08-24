# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/experiment_evidence_validators.py
"""Shared reviewed-evidence validators for the experiment manifest.

This module contains the larger public/private mirror-neutral validators.  The
manifest entry point retains inventory selection and private-only records.
"""

from __future__ import annotations

from collections.abc import Sequence
import json
from pathlib import Path

from experiments.harness_manifest_core import Harness, ValidatorMap


REPO_ROOT = Path(__file__).resolve().parent.parent
MAINTAINED_EXPERIMENT_SUFFIXES = frozenset(
    {".cu", ".csv", ".json", ".jsonl", ".md", ".py", ".sbatch", ".sh"}
)
INVENTORY_IGNORED_DIRECTORIES = frozenset(
    {".pytest_cache", ".venv", "__pycache__", "results", "runs", "venv"}
)
INVENTORY_IGNORED_FILENAME_SUFFIXES = (".local.json",)


def validate_maintained_inventory(
    repo_root: Path, shared_files: tuple[str, ...], harnesses: Sequence[Harness]
) -> list[str]:
    experiment_root = repo_root / "experiments"
    declared = set(shared_files)
    for harness in harnesses:
        declared.update(harness.required_files)
    maintained = {
        path.relative_to(repo_root).as_posix()
        for path in experiment_root.rglob("*")
        if path.is_file()
        and path.suffix in MAINTAINED_EXPERIMENT_SUFFIXES
        and not path.name.endswith(INVENTORY_IGNORED_FILENAME_SUFFIXES)
        and not any(
            part in INVENTORY_IGNORED_DIRECTORIES
            for part in path.relative_to(experiment_root).parts
        )
    }
    orphaned = sorted(maintained - declared)
    if not orphaned:
        return []
    return [
        "experiment manifest has unmanifested maintained file(s): "
        + ", ".join(orphaned)
    ]


def validate_phase_declarations(
    harnesses: Sequence[Harness],
    self_test_validators: ValidatorMap,
    evidence_validators: ValidatorMap,
) -> list[str]:
    failures: list[str] = []
    labels = [harness.label for harness in harnesses]
    if len(labels) != len(set(labels)):
        failures.append("experiment manifest contains duplicate harness labels")
    label_set = set(labels)
    for phase, validators in (
        ("self-test", self_test_validators),
        ("evidence-regression", evidence_validators),
    ):
        unknown = sorted(set(validators) - label_set)
        if unknown:
            failures.append(f"{phase} validators name unknown harnesses: {unknown}")
    for harness in harnesses:
        declarations = (
            (
                "self-test",
                harness.label in self_test_validators,
                harness.self_test_exemption,
            ),
            (
                "evidence-regression",
                harness.label in evidence_validators,
                harness.evidence_exemption,
            ),
        )
        for phase, has_validator, exemption in declarations:
            has_exemption = isinstance(exemption, str) and bool(exemption.strip())
            if has_validator == has_exemption:
                disposition = "both" if has_validator else "neither"
                failures.append(
                    f"{harness.label}: {phase} declares {disposition} "
                    "validator/exemption"
                )
    return failures


def validate_evaluation_h200_evidence() -> list[str]:
    """Validate the retained H200 evaluation record against its contract."""

    from experiments.evaluation_h200.review import RESULT_PATH, review_reviewed

    result_path = REPO_ROOT / RESULT_PATH
    try:
        payload = json.loads(result_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"evaluation-h200: could not load reviewed result: {exc}"]
    return [
        f"evaluation-h200: {failure}" for failure in review_reviewed(payload, REPO_ROOT)
    ]


from experiments.experiment_coder_evidence import (  # noqa: E402, F401
    validate_volume_i_coder_evidence,
)
from experiments.experiment_panther_evidence import (  # noqa: E402, F401
    validate_panther_deepep_followups_20260710_payload,
    validate_panther_deepep_followups_20260710_result,
    validate_panther_scaleout_20260706_payload,
    validate_panther_scaleout_20260706_result,
    validate_panther_scaleout_20260709_payload,
    validate_panther_scaleout_20260709_result,
    validate_result_payload_redaction,
    validate_volume_ii_panther_evidence,
)
