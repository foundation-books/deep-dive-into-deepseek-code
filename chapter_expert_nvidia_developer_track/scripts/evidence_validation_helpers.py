"""Small type-narrowing helpers for NVIDIA evidence validation."""

from __future__ import annotations

import math
from collections.abc import Mapping


MANIFEST_FIELDS = {
    "schema_version",
    "record_kind",
    "record_id",
    "component",
    "pending_marker",
    "status",
    "claim_boundary",
    "semantic",
    "artifact",
    "execution",
    "measurement",
    "claim",
    "stages",
    "artifacts",
}
STAGE_STATUSES = {"not_run", "blocked", "failed", "passed", "skipped"}
ADMISSIONS = {"protocol_only", "raw_capture", "reviewed_claim"}


def required(
    mapping: Mapping[str, object], names: tuple[str, ...], location: str
) -> list[str]:
    return [
        f"{location}: missing required field {name}"
        for name in names
        if name not in mapping
    ]


def is_integer(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_finite_tree(value: object) -> bool:
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(is_finite_tree(item) for item in value.values())
    if isinstance(value, list):
        return all(is_finite_tree(item) for item in value)
    return True


def get_path(mapping: Mapping[str, object], dotted_path: str) -> object:
    value: object = mapping
    for name in dotted_path.split("."):
        if not isinstance(value, dict) or name not in value:
            return None
        value = value[name]
    return value


def empty(value: object) -> bool:
    return value is None or value == "" or value == [] or value == {}


def validate_plan_structure(
    plan: Mapping[str, object], required_paths: object
) -> list[str]:
    errors = [
        f"plan: {layer} must be an object"
        for layer in (
            "semantic",
            "artifact",
            "execution",
            "measurement",
            "claim",
            "capture",
        )
        if not isinstance(plan.get(layer), dict)
    ]
    paths = required_paths if isinstance(required_paths, list) else []
    errors.extend(
        f"plan: required protocol field is empty: {path}"
        for path in paths
        if not isinstance(path, str) or empty(get_path(plan, path))
    )
    if get_path(plan, "measurement.observations") != []:
        errors.append("plan: measurement.observations must be an empty array")
    errors.extend(_validate_capture_stages(get_path(plan, "capture.stages")))
    if not is_finite_tree(plan):
        errors.append("plan: non-finite numbers are forbidden")
    return errors


def _validate_capture_stages(stages: object) -> list[str]:
    if (
        not isinstance(stages, list)
        or not stages
        or not all(isinstance(stage, str) and stage for stage in stages)
    ):
        return ["plan: capture.stages must be a nonempty string array"]
    if len(stages) != len(set(stages)):
        return ["plan: capture.stages must not contain duplicates"]
    return []


def validate_manifest_claim(
    manifest: Mapping[str, object], status: object
) -> list[str]:
    raw_claim = manifest.get("claim", {})
    claim = raw_claim if isinstance(raw_claim, dict) else {}
    errors = required(
        claim,
        ("admission", "supported_statement", "denominator", "exclusions", "review"),
        "manifest.claim",
    )
    errors.extend(_validate_claim_admission(claim, status))
    errors.extend(_validate_claim_types(claim))
    return errors


def _validate_claim_admission(claim: Mapping[str, object], status: object) -> list[str]:
    errors = []
    admission = claim.get("admission")
    if admission not in ADMISSIONS:
        errors.append("manifest: invalid claim admission")
    if status in {"pending", "blocked"} and admission != "protocol_only":
        errors.append("manifest: pending and blocked records must remain protocol_only")
    if status == "captured" and admission != "raw_capture":
        errors.append("manifest: captured records must use raw_capture admission")
    if status == "reviewed":
        if admission != "reviewed_claim" or empty(claim.get("supported_statement")):
            errors.append(
                "manifest: reviewed records require an admitted supported statement"
            )
        if empty(claim.get("review")):
            errors.append("manifest: reviewed records require review metadata")
    return errors


def _validate_claim_types(claim: Mapping[str, object]) -> list[str]:
    errors = []
    for field in ("supported_statement", "denominator"):
        if claim.get(field) is not None and not isinstance(claim.get(field), str):
            errors.append(f"manifest.claim: {field} must be a string or null")
    exclusions = claim.get("exclusions")
    if not isinstance(exclusions, list) or not all(
        isinstance(item, str) for item in exclusions
    ):
        errors.append("manifest.claim: exclusions must be a string array")
    review = claim.get("review")
    if review is not None and not isinstance(review, dict):
        errors.append("manifest.claim: review must be an object or null")
    return errors


def validate_command(command: object, location: str) -> list[str]:
    if not isinstance(command, dict):
        return [f"{location}: command must be an object"]
    errors = required(command, ("label", "argv", "return_code"), location)
    if not isinstance(command.get("label"), str) or not command.get("label"):
        errors.append(f"{location}: label must be a nonempty string")
    argv = command.get("argv")
    if (
        not isinstance(argv, list)
        or not argv
        or not all(isinstance(item, str) for item in argv)
    ):
        errors.append(f"{location}: argv must be a nonempty string array")
    return_code = command.get("return_code")
    if return_code is not None and not is_integer(return_code):
        errors.append(f"{location}: return_code must be an integer or null")
    elapsed = command.get("elapsed_seconds")
    if elapsed is not None and (
        not isinstance(elapsed, (int, float))
        or isinstance(elapsed, bool)
        or not math.isfinite(float(elapsed))
        or elapsed < 0
    ):
        errors.append(f"{location}: elapsed_seconds must be finite and nonnegative")
    return errors


def validate_stage(stage: object, index: int) -> list[str]:
    location = f"stages[{index}]"
    if not isinstance(stage, dict):
        return [f"{location}: stage must be an object"]
    errors = required(stage, ("name", "status", "commands", "artifacts"), location)
    if not isinstance(stage.get("name"), str) or not stage.get("name"):
        errors.append(f"{location}: name must be a nonempty string")
    status = stage.get("status")
    if status not in STAGE_STATUSES:
        errors.append(f"{location}: invalid stage status")
    commands = stage.get("commands")
    if not isinstance(commands, list):
        errors.append(f"{location}: commands must be an array")
    else:
        for command_index, command in enumerate(commands):
            errors.extend(
                validate_command(command, f"{location}.commands[{command_index}]")
            )
        if status == "passed":
            if not commands:
                errors.append(f"{location}: passed stage must contain a command")
            elif any(
                not isinstance(command, dict)
                or not is_integer(command.get("return_code"))
                or command.get("return_code") != 0
                for command in commands
            ):
                errors.append(f"{location}: passed stage commands must return zero")
    artifacts = stage.get("artifacts")
    if not isinstance(artifacts, list) or not all(
        isinstance(item, str) for item in artifacts
    ):
        errors.append(f"{location}: artifacts must be a string array")
    reason = stage.get("reason")
    if reason is not None and not isinstance(reason, str):
        errors.append(f"{location}: reason must be a string or null")
    return errors


def validate_evidence_closure(
    manifest: Mapping[str, object], status: object
) -> list[str]:
    """Require successful run evidence before captured/reviewed admission."""

    if status not in {"captured", "reviewed"}:
        return []
    errors: list[str] = []
    stages = manifest.get("stages")
    artifacts = manifest.get("artifacts")
    observations = get_path(manifest, "measurement.observations")
    errors.extend(_closure_stage_errors(stages))
    if not isinstance(artifacts, list) or not artifacts:
        errors.append(
            "manifest: captured and reviewed records require captured artifacts"
        )
    if manifest.get("component") == "teaching-kernel" and (
        not isinstance(observations, list) or not observations
    ):
        errors.append("manifest: captured teaching evidence requires observations")
    return errors


def _closure_stage_errors(stages: object) -> list[str]:
    if not isinstance(stages, list) or not stages:
        return ["manifest: captured and reviewed records require run stages"]
    errors = []
    if any(
        not isinstance(stage, dict) or stage.get("status") not in {"passed", "skipped"}
        for stage in stages
    ):
        errors.append(
            "manifest: captured and reviewed records require closed successful stages"
        )
    if not any(
        isinstance(stage, dict)
        and stage.get("name") == "correctness"
        and stage.get("status") == "passed"
        for stage in stages
    ):
        errors.append(
            "manifest: captured and reviewed records require a passed correctness stage"
        )
    return errors
