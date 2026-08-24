#!/usr/bin/env python3
"""Resolve and capture correctness-gated NVIDIA profiling evidence."""

from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
from typing import cast

from capture_commands import (
    PROFILE_STAGES,
    TEACHING_STAGES,
    TOOL_EXECUTABLES,
    component_commands,
    normalize_teaching_stages,
    teaching_commands,
)
from capture_runtime import (
    base_manifest,
    capture,
    doctor_payload,
    prepare_run_dir,
    teaching_manifest,
)
from evidence_types import CapturePlan, CommandPlan, ProtocolCatalog
from validate_evidence import (
    ValidationFailure,
    load_json,
    require_valid,
    validate_document,
    validate_protocol_catalog,
)


TRACK_ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = TRACK_ROOT / "evidence" / "lab-protocols.json"
SCHEMA_PATH = TRACK_ROOT / "evidence" / "evidence-manifest.schema.json"


def print_json(value: object) -> None:
    print(json.dumps(value, indent=2, sort_keys=True, allow_nan=False))


def load_catalog() -> ProtocolCatalog:
    catalog = load_json(PROTOCOL_PATH)
    require_valid(validate_protocol_catalog(catalog))
    return cast(ProtocolCatalog, catalog)


def handle_doctor(arguments: argparse.Namespace) -> int:
    payload = doctor_payload()
    if arguments.json:
        print_json(payload)
    else:
        for name, record in payload["tools"].items():
            state = record["path"] if record["available"] else "unavailable"
            print(f"{name}: {state}")
    missing: list[str] = []
    for requirement in arguments.require:
        missing.extend(
            name for name in TOOL_EXECUTABLES[requirement] if shutil.which(name) is None
        )
    return 3 if missing else 0


def dry_run_payload(component: str, commands: CommandPlan) -> dict[str, object]:
    return {
        "record_kind": "resolved_command_plan",
        "evidence": False,
        "component": component,
        "stages": commands,
    }


def handle_teaching(arguments: argparse.Namespace) -> int:
    stages = normalize_teaching_stages(arguments.stage)
    unresolved_dir = Path(arguments.run_dir).expanduser().resolve()
    commands = teaching_commands(arguments, unresolved_dir, stages)
    if arguments.dry_run:
        print_json(dry_run_payload("teaching-kernel", commands))
        return 0
    run_dir = prepare_run_dir(Path(arguments.run_dir).expanduser())
    commands = teaching_commands(arguments, run_dir, stages)
    return capture(
        run_dir,
        teaching_manifest(arguments),
        commands,
        stages,
        {},
        arguments.timeout,
        True,
        [],
    )


def validate_component_stages(stages: list[str]) -> None:
    supported = {
        "correctness",
        "memcheck",
        "initcheck",
        "racecheck",
        "synccheck",
        "timing",
        "ncu",
        "nsys",
    }
    unknown = set(stages) - supported
    if unknown:
        raise ValidationFailure(
            f"unsupported component stages: {', '.join(sorted(unknown))}"
        )
    if PROFILE_STAGES.intersection(stages):
        missing = {"correctness", "timing"} - set(stages)
        if missing:
            raise ValidationFailure(
                "profiling stages require correctness and unprofiled timing gates"
            )


def handle_component(arguments: argparse.Namespace) -> int:
    catalog = load_catalog()
    plan = load_json(arguments.plan)
    require_valid(validate_document(plan, catalog))
    typed_plan = cast(CapturePlan, plan)
    if typed_plan["component"] != arguments.protocol:
        raise ValidationFailure("--protocol does not match the plan component")
    stages = arguments.stage or list(typed_plan["capture"]["stages"])
    validate_component_stages(stages)
    unresolved_dir = Path(arguments.run_dir).expanduser().resolve()
    commands = component_commands(typed_plan, unresolved_dir, stages)
    if arguments.dry_run:
        print_json(dry_run_payload(typed_plan["component"], commands))
        return 0
    run_dir = prepare_run_dir(Path(arguments.run_dir).expanduser())
    commands = component_commands(typed_plan, run_dir, stages)
    manifest = base_manifest(
        typed_plan["component"],
        typed_plan["pending_marker"],
        typed_plan["claim_boundary"],
        deepcopy(typed_plan["semantic"]),
        deepcopy(typed_plan["artifact"]),
        deepcopy(typed_plan["execution"]),
        deepcopy(typed_plan["measurement"]),
    )
    environment = dict(typed_plan["execution"]["target"].get("environment", {}))
    target = list(typed_plan["execution"]["target"]["argv"])
    target_cwd = Path(typed_plan["execution"]["target"]["cwd"]).resolve()
    return capture(
        run_dir,
        manifest,
        commands,
        stages,
        environment,
        arguments.timeout,
        False,
        target,
        target_cwd,
    )


def handle_validate(arguments: argparse.Namespace) -> int:
    catalog = load_catalog()
    schema = load_json(SCHEMA_PATH)
    properties = schema.get("properties")
    if (
        schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema"
        or not isinstance(properties, dict)
        or properties.get("schema_version") != {"const": 1}
    ):
        raise ValidationFailure("evidence manifest schema contract is invalid")
    document = load_json(arguments.manifest)
    require_valid(validate_document(document, catalog))
    print(f"ok: {arguments.manifest}")
    return 0


def handle_print_plan(arguments: argparse.Namespace) -> int:
    protocol = load_catalog()["protocols"][arguments.protocol]
    plan = deepcopy(protocol["template"])
    plan.update(
        {
            "schema_version": 1,
            "record_kind": "capture_plan_template",
            "component": arguments.protocol,
            "pending_marker": protocol["pending_marker"],
            "claim_boundary": protocol["claim_boundary"],
        }
    )
    print_json(plan)
    return 0


def add_teaching_parser(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    parser = subparsers.add_parser(
        "teaching", help="capture the deterministic teaching kernel"
    )
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--cuda-arch", required=True, type=int)
    parser.add_argument("--m", type=int, default=128)
    parser.add_argument("--n", type=int, default=128)
    parser.add_argument("--k", type=int, default=128)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--kernel", choices=("naive", "tiled", "both"), default="both")
    parser.add_argument("--warmup", type=int, default=2)
    parser.add_argument("--iterations", type=int, default=5)
    parser.add_argument("--stage", action="append", choices=TEACHING_STAGES)
    parser.add_argument("--timeout", type=float, default=600.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.set_defaults(handler=handle_teaching)


def add_component_parser(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    parser = subparsers.add_parser("component", help="capture an expert component plan")
    parser.add_argument(
        "--protocol",
        required=True,
        choices=("deepgemm", "flashmla", "deepep", "tensorrt-llm"),
    )
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--run-dir", required=True)
    parser.add_argument("--stage", action="append")
    parser.add_argument("--timeout", type=float, default=3600.0)
    parser.add_argument("--dry-run", action="store_true")
    parser.set_defaults(handler=handle_component)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    doctor = subparsers.add_parser(
        "doctor", help="report capability without producing evidence"
    )
    doctor.add_argument("--json", action="store_true")
    doctor.add_argument(
        "--require", action="append", choices=sorted(TOOL_EXECUTABLES), default=[]
    )
    doctor.set_defaults(handler=handle_doctor)
    add_teaching_parser(subparsers)
    add_component_parser(subparsers)
    validate = subparsers.add_parser("validate", help="validate a plan or manifest")
    validate.add_argument("--manifest", required=True, type=Path)
    validate.set_defaults(handler=handle_validate)
    print_plan = subparsers.add_parser(
        "print-plan", help="print a non-evidence component template"
    )
    print_plan.add_argument(
        "--protocol",
        required=True,
        choices=("deepgemm", "flashmla", "deepep", "tensorrt-llm"),
    )
    print_plan.set_defaults(handler=handle_print_plan)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    try:
        return arguments.handler(arguments)
    except (OSError, ValueError, ValidationFailure) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
