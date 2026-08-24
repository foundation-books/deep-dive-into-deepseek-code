#!/usr/bin/env python3
"""Dependency-free validation helpers for NVIDIA evidence packets."""

from __future__ import annotations

import argparse
from pathlib import Path, PurePosixPath
import re
import sys
from collections.abc import Mapping

from evidence_io import (
    artifact_record as artifact_record,
    load_json as load_json,
    sha256_file as sha256_file,
    write_json as write_json,
)
from evidence_types import ValidationFailure as ValidationFailure
from evidence_validation_helpers import (
    MANIFEST_FIELDS,
    empty as _empty,
    get_path as _get_path,
    is_finite_tree as _is_finite_tree,
    is_integer as _is_integer,
    required as _required,
    validate_evidence_closure as _validate_evidence_closure,
    validate_manifest_claim as _validate_manifest_claim,
    validate_plan_structure as _validate_plan_structure,
    validate_stage as _validate_stage,
)


__all__ = ["artifact_record"]

COMPONENTS = {"teaching-kernel", "deepgemm", "flashmla", "deepep", "tensorrt-llm"}
STATUSES = {"pending", "blocked", "failed", "captured", "reviewed"}
SENSITIVE_ENVIRONMENT_NAME = re.compile(
    r"(^|_)(TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|ACCESS_KEY|PRIVATE_KEY|COOKIE)($|_)",
    re.IGNORECASE,
)
SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _is_nonempty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value)


def _validate_environment(environment: object, location: str) -> list[str]:
    if environment is None:
        return []
    if not isinstance(environment, dict):
        return [f"{location}: environment must be an object"]
    errors = []
    for key, value in environment.items():
        if not isinstance(key, str) or not isinstance(value, str):
            errors.append(f"{location}: environment keys and values must be strings")
        elif SENSITIVE_ENVIRONMENT_NAME.search(key):
            errors.append(
                f"{location}: secret-like environment key is forbidden: {key}"
            )
    return errors


def _validate_artifact(artifact: object, index: int) -> list[str]:
    location = f"artifacts[{index}]"
    if not isinstance(artifact, dict):
        return [f"{location}: artifact must be an object"]
    errors = _required(
        artifact, ("id", "kind", "path", "sha256", "bytes", "produced_by"), location
    )
    for field in ("id", "kind", "produced_by"):
        if not _is_nonempty_string(artifact.get(field)):
            errors.append(f"{location}: {field} must be a nonempty string")
    path = artifact.get("path")
    if not isinstance(path, str) or not path:
        errors.append(f"{location}: path must be a nonempty relative path")
    else:
        pure_path = PurePosixPath(path)
        if pure_path.is_absolute() or ".." in pure_path.parts or str(pure_path) != path:
            errors.append(
                f"{location}: path must be normalized and remain inside the run directory"
            )
    if not isinstance(artifact.get("sha256"), str) or not SHA256.fullmatch(
        artifact["sha256"]
    ):
        errors.append(
            f"{location}: sha256 must contain 64 lowercase hexadecimal characters"
        )
    if not _is_integer(artifact.get("bytes")) or artifact.get("bytes", -1) < 0:
        errors.append(f"{location}: bytes must be a nonnegative integer")
    return errors


def validate_protocol_catalog(catalog: Mapping[str, object]) -> list[str]:
    errors = _required(
        catalog, ("schema_version", "record_kind", "protocols"), "catalog"
    )
    if catalog.get("record_kind") != "protocol_catalog":
        errors.append("catalog: record_kind must be protocol_catalog")
    if catalog.get("schema_version") != 1:
        errors.append("catalog: schema_version must be 1")
    protocols = catalog.get("protocols")
    expected = {"deepgemm", "flashmla", "deepep", "tensorrt-llm"}
    if not isinstance(protocols, dict) or set(protocols) != expected:
        errors.append(
            "catalog: protocols must contain exactly the four expert adapters"
        )
        return errors
    for name, protocol in protocols.items():
        if not isinstance(protocol, dict):
            errors.append(f"catalog.protocols.{name}: must be an object")
            continue
        errors.extend(
            _required(
                protocol,
                (
                    "pending_marker",
                    "claim_boundary",
                    "default_stages",
                    "required_paths",
                    "template",
                ),
                f"catalog.protocols.{name}",
            )
        )
        location = f"catalog.protocols.{name}"
        for field in ("pending_marker", "claim_boundary"):
            if not _is_nonempty_string(protocol.get(field)):
                errors.append(f"{location}: {field} must be a nonempty string")
        required_paths = protocol.get("required_paths")
        if not isinstance(required_paths, list) or not all(
            _is_nonempty_string(path) for path in required_paths
        ):
            errors.append(f"{location}: required_paths must be a string array")
        default_stages = protocol.get("default_stages")
        if (
            not isinstance(default_stages, list)
            or not default_stages
            or not all(_is_nonempty_string(stage) for stage in default_stages)
        ):
            errors.append(f"{location}: default_stages must be a nonempty string array")
        if not isinstance(protocol.get("template"), dict):
            errors.append(f"{location}: template must be an object")
    return errors


def _validate_plan_target(plan: Mapping[str, object]) -> list[str]:
    errors = []
    target = _get_path(plan, "execution.target")
    if not isinstance(target, dict):
        errors.append("plan: execution.target must be an object")
    else:
        argv = target.get("argv")
        if (
            not isinstance(argv, list)
            or not argv
            or not all(isinstance(item, str) for item in argv)
        ):
            errors.append("plan: execution.target.argv must be a nonempty string array")
        if not isinstance(target.get("cwd"), str) or not target.get("cwd"):
            errors.append("plan: execution.target.cwd must be a nonempty string")
        errors.extend(
            _validate_environment(
                target.get("environment", {}), "plan.execution.target"
            )
        )
    return errors


def validate_plan(
    plan: Mapping[str, object], catalog: Mapping[str, object]
) -> list[str]:
    errors = _required(
        plan,
        (
            "schema_version",
            "record_kind",
            "component",
            "pending_marker",
            "claim_boundary",
            "semantic",
            "artifact",
            "execution",
            "measurement",
            "claim",
            "capture",
        ),
        "plan",
    )
    component = plan.get("component")
    protocols = catalog.get("protocols", {})
    if plan.get("schema_version") != 1:
        errors.append("plan: schema_version must be 1")
    if plan.get("record_kind") != "capture_plan":
        errors.append("plan: record_kind must be capture_plan")
    if (
        not isinstance(component, str)
        or not isinstance(protocols, dict)
        or component not in protocols
        or not isinstance(protocols[component], dict)
    ):
        errors.append("plan: component has no protocol definition")
        return errors
    protocol = protocols[component]
    if plan.get("pending_marker") != protocol.get("pending_marker"):
        errors.append("plan: pending_marker does not match the protocol catalog")
    if plan.get("claim_boundary") != protocol.get("claim_boundary"):
        errors.append("plan: claim_boundary does not match the protocol catalog")
    errors.extend(_validate_plan_structure(plan, protocol.get("required_paths")))
    errors.extend(_validate_plan_target(plan))
    errors.extend(_validate_plan_claim(plan))
    errors.extend(
        _validate_environment(
            _get_path(plan, "execution.environment"), "plan.execution"
        )
    )
    return errors


def _validate_plan_claim(plan: Mapping[str, object]) -> list[str]:
    errors = []
    claim = plan.get("claim", {})
    if not isinstance(claim, dict) or claim.get("admission") != "protocol_only":
        errors.append("plan: claim.admission must be protocol_only")
    if isinstance(claim, dict) and claim.get("supported_statement") is not None:
        errors.append("plan: supported_statement must remain null before review")
    return errors


def _validate_manifest_layers(manifest: Mapping[str, object]) -> list[str]:
    errors = []
    for layer in ("semantic", "artifact", "execution", "measurement", "claim"):
        if not isinstance(manifest.get(layer), dict):
            errors.append(f"manifest: {layer} must be an object")
    return errors


def _validate_manifest_status_content(
    manifest: Mapping[str, object], status: object
) -> list[str]:
    errors = []
    observations = _get_path(manifest, "measurement.observations")
    if status in {"pending", "blocked"} and observations not in (None, []):
        errors.append(
            "manifest: pending and blocked records cannot contain observations"
        )
    if status == "pending" and (manifest.get("stages") or manifest.get("artifacts")):
        errors.append(
            "manifest: pending records cannot contain run stages or artifacts"
        )
    errors.extend(_validate_evidence_closure(manifest, status))
    return errors


def _validate_manifest_stages(stages: object) -> list[str]:
    errors = []
    if not isinstance(stages, list):
        errors.append("manifest: stages must be an array")
    else:
        for index, stage in enumerate(stages):
            errors.extend(_validate_stage(stage, index))
        names = [
            stage.get("name")
            for stage in stages
            if isinstance(stage, dict) and _is_nonempty_string(stage.get("name"))
        ]
        if len(names) != len(set(names)):
            errors.append("manifest: stage names must be unique")
    return errors


def _validate_manifest_artifacts(artifacts: object, stages: object) -> list[str]:
    if not isinstance(artifacts, list):
        return ["manifest: artifacts must be an array"]
    errors = [
        error
        for index, artifact in enumerate(artifacts)
        for error in _validate_artifact(artifact, index)
    ]
    identifiers = [
        item["id"]
        for item in artifacts
        if isinstance(item, dict) and _is_nonempty_string(item.get("id"))
    ]
    if len(identifiers) != len(set(identifiers)):
        errors.append("manifest: artifact identifiers must be unique")
    stage_records = stages if isinstance(stages, list) else []
    errors.extend(_unresolved_artifact_references(stage_records, set(identifiers)))
    errors.extend(_invalid_artifact_producers(artifacts, stage_records))
    return errors


def _unresolved_artifact_references(
    stages: list[object], identifiers: set[object]
) -> list[str]:
    errors: list[str] = []
    for index, stage in enumerate(stages):
        if not isinstance(stage, dict):
            continue
        references = stage.get("artifacts")
        if not isinstance(references, list):
            continue
        errors.extend(
            f"stages[{index}]: artifact reference does not resolve: {identifier}"
            for identifier in references
            if isinstance(identifier, str) and identifier not in identifiers
        )
    return errors


def _invalid_artifact_producers(
    artifacts: list[object], stages: list[object]
) -> list[str]:
    stage_names = {
        stage["name"]
        for stage in stages
        if isinstance(stage, dict) and _is_nonempty_string(stage.get("name"))
    }
    return [
        f"artifacts[{index}]: produced_by does not name an existing stage"
        for index, artifact in enumerate(artifacts)
        if isinstance(artifact, dict)
        and _is_nonempty_string(artifact.get("produced_by"))
        and artifact.get("produced_by") not in stage_names
    ]


def _validate_manifest_sources(
    manifest: Mapping[str, object], status: object
) -> list[str]:
    errors = []
    sources = _get_path(manifest, "artifact.sources")
    if (
        manifest.get("component") == "teaching-kernel"
        and status in {"captured", "reviewed"}
        and not sources
    ):
        errors.append(
            "manifest.artifact.sources: captured teaching evidence requires a source coordinate"
        )
    if isinstance(sources, list) and status in {"captured", "reviewed"}:
        for index, source in enumerate(sources):
            if not isinstance(source, dict):
                errors.append(f"manifest.artifact.sources[{index}]: must be an object")
            elif _empty(source.get("expected_revision")) or _empty(
                source.get("observed_revision")
            ):
                errors.append(
                    f"manifest.artifact.sources[{index}]: revisions must be resolved"
                )
            elif source.get("expected_revision") != source.get("observed_revision"):
                errors.append(f"manifest.artifact.sources[{index}]: revision mismatch")
    return errors


def validate_manifest(manifest: Mapping[str, object]) -> list[str]:
    errors = _required(
        manifest,
        (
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
        ),
        "manifest",
    )
    extra_fields = sorted(set(manifest) - MANIFEST_FIELDS)
    if extra_fields:
        errors.append(
            "manifest: unsupported top-level field(s): " + ", ".join(extra_fields)
        )
    if manifest.get("schema_version") != 1:
        errors.append("manifest: schema_version must be 1")
    if manifest.get("record_kind") != "evidence_manifest":
        errors.append("manifest: record_kind must be evidence_manifest")
    for field in ("record_id", "pending_marker", "claim_boundary"):
        if not _is_nonempty_string(manifest.get(field)):
            errors.append(f"manifest: {field} must be a nonempty string")
    if manifest.get("component") not in COMPONENTS:
        errors.append("manifest: invalid component")
    status = manifest.get("status")
    if status not in STATUSES:
        errors.append("manifest: invalid status")
    errors.extend(_validate_manifest_layers(manifest))
    errors.extend(_validate_manifest_claim(manifest, status))
    errors.extend(_validate_manifest_status_content(manifest, status))
    errors.extend(_validate_manifest_stages(manifest.get("stages")))
    errors.extend(
        _validate_manifest_artifacts(manifest.get("artifacts"), manifest.get("stages"))
    )
    errors.extend(_validate_manifest_sources(manifest, status))
    errors.extend(
        _validate_environment(
            _get_path(manifest, "execution.environment"), "manifest.execution"
        )
    )
    if not _is_finite_tree(manifest):
        errors.append("manifest: non-finite numbers are forbidden")
    return errors


def validate_document(
    document: Mapping[str, object], catalog: Mapping[str, object]
) -> list[str]:
    kind = document.get("record_kind")
    if kind == "capture_plan":
        return validate_plan(document, catalog)
    if kind == "evidence_manifest":
        return validate_manifest(document)
    if kind == "protocol_catalog":
        return validate_protocol_catalog(document)
    return ["document: unsupported record_kind"]


def require_valid(errors: list[str]) -> None:
    if errors:
        raise ValidationFailure("\n".join(errors))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("document", type=Path)
    parser.add_argument("--protocols", type=Path, required=True)
    arguments = parser.parse_args(argv)
    try:
        catalog = load_json(arguments.protocols)
        require_valid(validate_protocol_catalog(catalog))
        document = load_json(arguments.document)
        require_valid(validate_document(document, catalog))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"ok: {arguments.document}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
