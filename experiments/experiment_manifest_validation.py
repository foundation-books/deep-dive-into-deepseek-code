# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/experiment_manifest_validation.py
"""Shared dependency-light validators for private and public harness manifests."""

from __future__ import annotations

import json
import re
import shlex
from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Protocol, TypeVar

from experiments.experiment_types import JsonObject, load_json_object


class Scenario(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def suites(self) -> Iterable[str]: ...

    @property
    def chapters(self) -> Iterable[str]: ...

    @property
    def purpose(self) -> str: ...


ScenarioT = TypeVar("ScenarioT", bound=Scenario)


def validate_python(path: Path) -> None:
    """Compile source so interpreter-level syntax errors are not false-passed."""

    compile(
        path.read_text(encoding="utf-8"),
        str(path),
        "exec",
        dont_inherit=True,
    )


def validate_jsonl(path: Path) -> None:
    records = 0
    for line_number, line in enumerate(
        path.read_text(encoding="utf-8").splitlines(), 1
    ):
        if not line.strip():
            continue
        try:
            json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"line {line_number}: {exc.msg}") from exc
        records += 1
    if records == 0:
        raise ValueError("no JSONL records found")


def validate_required_files(
    repo_root: Path, label: str, required_files: tuple[str, ...]
) -> list[str]:
    failures: list[str] = []
    for rel_path in required_files:
        failures.extend(_required_file_failures(repo_root, label, rel_path))
    return failures


def _required_file_failures(repo_root: Path, label: str, rel_path: str) -> list[str]:
    path = repo_root / rel_path
    if not path.is_file():
        return [f"{label}: missing {rel_path}"]
    validators = {
        ".py": ("Python syntax", validate_python),
        ".json": (
            "JSON",
            lambda target: json.loads(target.read_text(encoding="utf-8")),
        ),
        ".jsonl": ("JSONL", validate_jsonl),
    }
    validator_record = validators.get(path.suffix)
    if validator_record is None:
        return []
    kind, validator = validator_record
    try:
        validator(path)
    except (SyntaxError, json.JSONDecodeError) as exc:
        return [
            f"{label}: invalid {kind} in {rel_path}: {exc.msg} at line {exc.lineno}"
        ]
    except ValueError as exc:
        return [f"{label}: invalid {kind} in {rel_path}: {exc}"]
    except (OSError, UnicodeError) as exc:
        return [f"{label}: could not read {rel_path}: {exc}"]
    return []


SHELL_EXPANSION_HINT = (
    "use an explicit absolute remote path; this field is shell-quoted before use"
)
SAFE_PATH_SEGMENT_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*\Z")


def shell_join(parts: Iterable[object]) -> str:
    return " ".join(shlex.quote(str(part)) for part in parts)


def shell_join_env(env: Mapping[str, object], *, sort_keys: bool = True) -> str:
    items: Iterable[tuple[str, object]] = env.items()
    if sort_keys:
        items = sorted(items)
    return " ".join(
        f"{shlex.quote(str(key))}={shlex.quote(str(value))}" for key, value in items
    )


def login_shell_command(command: str) -> str:
    return f"bash -lc {shlex.quote(command)}"


def validate_ssh_destination(
    value: object,
    *,
    field_name: str = "host",
    location: str = "remote device",
) -> str:
    """Reject destinations that OpenSSH could parse as options or controls."""

    if not isinstance(value, str) or not value:
        raise ValueError(f"{location} must contain a non-empty {field_name}")
    if value.startswith("-"):
        raise ValueError(f"{location} {field_name} must not start with '-'")
    if value != value.strip() or any(character.isspace() for character in value):
        raise ValueError(f"{location} {field_name} must not contain whitespace")
    if any(ord(character) < 32 or ord(character) == 127 for character in value):
        raise ValueError(f"{location} {field_name} must not contain control characters")
    return value


def remote_output_path(
    device: Mapping[str, object], run_id: str, default_root: str
) -> str:
    root = str(device.get("remote_output_root", default_root)).rstrip("/")
    return f"{root}/{run_id}/{device['label']}"


def remote_script_path(remote_output: str, script_name: str) -> str:
    return f"{remote_output.rstrip('/')}/{script_name}"


def ssh_mkdir_command(host: str, remote_output: str) -> list[str]:
    destination = validate_ssh_destination(host, location="SSH mkdir command")
    return ["ssh", destination, shell_join(["mkdir", "-p", remote_output])]


def scp_to_remote_command(host: str, local_path: Path, remote_path: str) -> list[str]:
    destination = validate_ssh_destination(host, location="SCP upload command")
    return ["scp", str(local_path), f"{destination}:{remote_path}"]


def scp_from_remote_command(host: str, remote_path: str, local_path: Path) -> list[str]:
    destination = validate_ssh_destination(host, location="SCP download command")
    return ["scp", f"{destination}:{remote_path}", str(local_path)]


def scp_tree_from_remote_command(
    host: str, remote_path: str, local_path: Path
) -> list[str]:
    destination = validate_ssh_destination(host, location="SCP tree command")
    return ["scp", "-r", f"{destination}:{remote_path}", str(local_path)]


def scp_remote_contents_command(
    host: str, remote_output: str, local_dir: Path
) -> list[str]:
    return scp_tree_from_remote_command(
        host, f"{remote_output.rstrip('/')}/.", local_dir
    )


def remote_worker_command_line(
    *,
    checkout: str,
    prelude: str,
    env: Mapping[str, object],
    worker_parts: Iterable[object],
    setup_commands: Iterable[str] = (),
) -> str:
    run_line = f"cd {shlex.quote(checkout)}"
    for command in setup_commands:
        run_line += f" && {command}"
    if prelude:
        run_line += f" && {prelude}"
    env_prefix = shell_join_env(env)
    worker_command = shell_join(worker_parts)
    if env_prefix:
        run_line += f" && {env_prefix} {worker_command}"
    else:
        run_line += f" && {worker_command}"
    return run_line


def scenario_names(scenarios: Iterable[Scenario]) -> set[str]:
    return {str(scenario.name) for scenario in scenarios}


def scenario_suite_names(scenario: Scenario) -> set[str]:
    return {str(suite) for suite in scenario.suites}


def scenario_matches_suite(
    scenario: Scenario,
    suite: str | None,
    *,
    excluded_suites_for_all: set[str] | None = None,
    empty_suites: set[str] | None = None,
) -> bool:
    if suite is None:
        return True
    if suite == "all":
        return not (excluded_suites_for_all or set()).intersection(
            scenario_suite_names(scenario)
        )
    if suite in (empty_suites or set()):
        return False
    return suite in scenario_suite_names(scenario)


def selected_scenarios_by_suite(
    scenarios: Iterable[ScenarioT],
    *,
    suite: str,
    names: list[str] | None,
    excluded_suites_for_all: set[str] | None = None,
    empty_suites: set[str] | None = None,
) -> list[ScenarioT]:
    scenario_list = list(scenarios)
    if names:
        wanted = set(names)
        unknown = wanted - scenario_names(scenario_list)
        if unknown:
            raise SystemExit(f"Unknown scenario(s): {', '.join(sorted(unknown))}")
        return [scenario for scenario in scenario_list if scenario.name in wanted]

    excluded = excluded_suites_for_all or set()
    if suite == "all":
        return [
            scenario
            for scenario in scenario_list
            if scenario_matches_suite(
                scenario,
                suite,
                excluded_suites_for_all=excluded,
                empty_suites=empty_suites,
            )
        ]
    if suite in (empty_suites or set()):
        return []
    return [
        scenario
        for scenario in scenario_list
        if scenario_matches_suite(scenario, suite, empty_suites=empty_suites)
    ]


def format_scenario_listing(scenario: Scenario) -> str:
    return (
        f"{scenario.name}\t"
        f"suites={','.join(scenario.suites)}\t"
        f"chapters={','.join(scenario.chapters)}\t"
        f"{scenario.purpose}"
    )


def load_device_config(path: Path, *, require_nonempty: bool = True) -> JsonObject:
    config = load_json_object(path)
    validate_device_config(config, path, require_nonempty=require_nonempty)
    return config


def validate_device_config(
    config: Mapping[str, object],
    path: Path,
    *,
    require_nonempty: bool = True,
) -> None:
    devices = config.get("devices")
    if not isinstance(devices, list) or (require_nonempty and not devices):
        qualifier = "nonempty " if require_nonempty else ""
        raise ValueError(f"{path} must contain a {qualifier}devices list")
    validate_device_list(devices, path)

    top_level_checkout = config.get("source_checkout")
    if top_level_checkout is not None:
        validate_explicit_remote_path(
            top_level_checkout,
            field_name="source_checkout",
            location=f"{path} source_checkout",
        )

    for index, device in enumerate(devices):
        validate_remote_device_fields(
            device,
            path,
            index,
            top_level_checkout=top_level_checkout,
        )


def validate_device_list(devices: list[object], path: Path) -> None:
    labels: list[str] = []
    for index, device in enumerate(devices):
        if not isinstance(device, dict):
            raise ValueError(f"{path} devices[{index}] must be an object")
        label = device.get("label")
        if not isinstance(label, str) or not label:
            raise ValueError(f"{path} devices[{index}] must contain a non-empty label")
        validate_safe_path_segment(
            label,
            field_name="label",
            location=f"{path} devices[{index}]",
        )
        labels.append(label)

    duplicates = sorted(label for label, count in Counter(labels).items() if count > 1)
    if duplicates:
        raise ValueError(
            f"{path} contains duplicate device label(s): {', '.join(duplicates)}"
        )


def validate_safe_path_segment(
    value: str,
    *,
    field_name: str,
    location: str,
) -> str:
    """Validate an identifier before it is joined to a local or remote path."""

    if value in {".", ".."} or SAFE_PATH_SEGMENT_RE.fullmatch(value) is None:
        raise ValueError(
            f"{location} {field_name} must be one safe path segment that starts with "
            "a letter or digit and contains only letters, digits, '.', '_', or '-'"
        )
    return value


def validate_required_string(
    device: Mapping[str, object],
    path: Path,
    index: int,
    field_name: str,
) -> str:
    value = device.get(field_name)
    if not isinstance(value, str) or not value:
        raise ValueError(
            f"{path} devices[{index}] must contain a non-empty {field_name}"
        )
    return value


def validate_optional_string(
    device: Mapping[str, object],
    path: Path,
    index: int,
    field_name: str,
) -> str | None:
    if field_name not in device:
        return None
    value = device[field_name]
    if not isinstance(value, str):
        raise ValueError(f"{path} devices[{index}].{field_name} must be a string")
    return value


def validate_explicit_remote_path(
    value: object,
    *,
    field_name: str,
    location: str,
) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{location} must contain a non-empty {field_name}")
    if value.startswith("~") or "$" in value:
        raise ValueError(
            f"{location} must not rely on shell expansion; {SHELL_EXPANSION_HINT}"
        )
    if not value.startswith("/"):
        raise ValueError(f"{location} must be an absolute remote path")
    return value


def validate_remote_device_fields(
    device: Mapping[str, object],
    path: Path,
    index: int,
    *,
    top_level_checkout: object = None,
) -> None:
    host = validate_required_string(device, path, index, "host")
    validate_ssh_destination(
        host,
        field_name="host",
        location=f"{path} devices[{index}]",
    )
    validate_optional_string(device, path, index, "python")
    validate_optional_string(device, path, index, "prelude")

    checkout = device.get("source_checkout", top_level_checkout)
    validate_explicit_remote_path(
        checkout,
        field_name="source_checkout",
        location=f"{path} devices[{index}].source_checkout",
    )
    if "remote_output_root" in device:
        validate_explicit_remote_path(
            device["remote_output_root"],
            field_name="remote_output_root",
            location=f"{path} devices[{index}].remote_output_root",
        )

    env = device.get("env", {})
    if not isinstance(env, dict):
        raise ValueError(f"{path} devices[{index}].env must be an object")
    for key in env:
        if not isinstance(key, str):
            raise ValueError(f"{path} devices[{index}].env keys must be strings")
