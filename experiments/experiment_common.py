#!/usr/bin/env python3
# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/experiment_common.py
"""Shared helpers for DeepSeek book experiment harnesses.

This module has no third-party dependencies.  It uses small repository-owned
schema modules, so staged workers must preserve the ``experiments`` package
layout rather than copying this file as a standalone module.
"""

from __future__ import annotations

import csv
import json
import math
import re
import subprocess
import time
from collections.abc import Iterable
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import overload, TypedDict

from experiments.experiment_manifest_validation import scp_to_remote_command
from experiments.experiment_streaming import (
    StreamingAssertion as StreamingAssertion,
    assert_streaming_consistency as assert_streaming_consistency,
    streaming_consistency_assertion as streaming_consistency_assertion,
)
from experiments.experiment_types import JsonObject, JsonValue

CSV_LINETERMINATOR = "\n"
COMMON_SUPPORT_PATH = Path(__file__).resolve()
COMMON_SUPPORT_BASENAME = COMMON_SUPPORT_PATH.name
SOURCE_PATCH_CLEAN_HINT = (
    "regenerate stored Thor source patches with `git diff -U0` so blank source "
    "context lines do not become trailing whitespace in the book repo"
)
LOCAL_IDENTITY_RE = re.compile(
    "/" + r"Users/[^/\s]+"
    r"|/" + r"home/[^/\s]+"
    r"|/" + r"private/var/folders/[^/\s]+/[^/\s]+"
    r"|/" + r"var/folders/[^/\s]+/[^/\s]+"
)


class CommandCaptureRequired(TypedDict):
    """Fields returned by :func:`run_command_capture` on every code path."""

    argv: list[str]
    returncode: int | None
    stdout: str
    stderr: str
    elapsed_seconds: float


class CommandCaptureResult(CommandCaptureRequired, total=False):
    """Captured command result; ``error`` is present for classified failures."""

    error: str


@overload
def redact_local_identity(value: str) -> str: ...


@overload
def redact_local_identity(value: Mapping[str, object]) -> JsonObject: ...


@overload
def redact_local_identity(value: object) -> JsonValue: ...


def redact_local_identity(value: object) -> JsonValue:
    """Remove local machine/user path details from JSON-serializable data."""

    if isinstance(value, str):
        return LOCAL_IDENTITY_RE.sub("<local>", value)
    if isinstance(value, dict):
        return {
            str(redact_local_identity(str(key))): redact_local_identity(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact_local_identity(item) for item in value]
    if value is None or isinstance(value, (int, float, bool)):
        return value
    return LOCAL_IDENTITY_RE.sub("<local>", str(value))


def redact_json_object(value: Mapping[str, object]) -> JsonObject:
    """Redact a mapping while preserving its JSON-object return type."""

    redacted = redact_local_identity(value)
    if not isinstance(redacted, dict):  # Defensive guard for the overload contract.
        raise TypeError("redacted mapping did not produce a JSON object")
    return redacted


def sanitize_json(value: object) -> JsonValue:
    """Return the stable JSON representation used by experiment evidence."""

    if isinstance(value, float):
        if math.isnan(value):
            return "nan"
        if math.isinf(value):
            return "inf" if value > 0 else "-inf"
        return value
    if isinstance(value, dict):
        return {str(key): sanitize_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [sanitize_json(item) for item in value]
    if value is None or isinstance(value, (str, int, bool)):
        return redact_local_identity(value)
    return redact_local_identity(str(value))


def write_json(path: Path, payload: object) -> None:
    """Write raw JSON without applying evidence redaction or coercion."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def write_evidence_json(path: Path, payload: object) -> None:
    """Write stable evidence JSON after redacting local identity details."""

    write_json(path, redact_local_identity(sanitize_json(payload)))


def append_jsonl(path: Path, payload: object) -> None:
    """Append raw JSON Lines without evidence redaction or coercion."""

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, sort_keys=True) + "\n")


def append_evidence_jsonl(path: Path, payload: object) -> None:
    """Append stable, redacted evidence JSON Lines."""

    append_jsonl(path, redact_local_identity(sanitize_json(payload)))


def write_csv(
    path: Path,
    rows: Iterable[Mapping[str, object]],
    fieldnames: Iterable[str],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(fieldnames)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=fields,
            extrasaction="ignore",
            lineterminator=CSV_LINETERMINATOR,
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fields})


def utc_run_id(prefix: str) -> str:
    return datetime.now(timezone.utc).strftime(f"{prefix}-%Y%m%dT%H%M%SZ")


@dataclass(frozen=True)
class CommandResult:
    argv: list[str]
    returncode: int | None
    stdout: str
    stderr: str
    elapsed_seconds: float

    def to_dict(self) -> CommandCaptureResult:
        return {
            "argv": self.argv,
            "returncode": self.returncode,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "elapsed_seconds": self.elapsed_seconds,
        }


def execute_command(
    argv: list[str],
    *,
    cwd: Path | None = None,
    timeout: int | None = None,
    strip_output: bool = False,
) -> CommandResult:
    """Execute a subprocess with one normalized result and error contract."""

    started = time.perf_counter()
    try:
        completed = subprocess.run(
            argv,
            cwd=str(cwd) if cwd else None,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        stdout = completed.stdout
        stderr = completed.stderr
        returncode: int | None = completed.returncode
    except FileNotFoundError as exc:
        stdout, stderr, returncode = "", str(exc), 127
    except subprocess.TimeoutExpired as exc:
        stdout = _subprocess_output_text(exc.stdout)
        stderr = _subprocess_output_text(exc.stderr)
        returncode = 124
    if strip_output:
        stdout, stderr = stdout.strip(), stderr.strip()
    return CommandResult(
        argv=argv,
        returncode=returncode,
        stdout=stdout,
        stderr=stderr,
        elapsed_seconds=round(time.perf_counter() - started, 6),
    )


def run_logged(argv: list[str], log_prefix: Path, timeout: int | None = None) -> int:
    """Run a command and write stdout/stderr to sibling log files."""

    log_prefix.parent.mkdir(parents=True, exist_ok=True)
    with (
        (log_prefix.with_suffix(".stdout.log")).open("w", encoding="utf-8") as stdout,
        (log_prefix.with_suffix(".stderr.log")).open("w", encoding="utf-8") as stderr,
    ):
        result = execute_command(argv, timeout=timeout)
        stdout.write(result.stdout)
        stderr.write(result.stderr)
    return result.returncode if result.returncode is not None else 1


def run_capture_json(
    argv: list[str], log_prefix: Path, timeout: int | None = None
) -> CommandCaptureResult:
    """Run a command, capture stdout/stderr in a JSON log, and return the result."""

    log_prefix.parent.mkdir(parents=True, exist_ok=True)
    result = execute_command(argv, timeout=timeout)
    payload = result.to_dict()
    write_evidence_json(log_prefix.with_suffix(".json"), payload)
    return payload


def run_command_capture(
    argv: list[str],
    cwd: Path | None = None,
    timeout: int = 30,
    *,
    strip_output: bool = True,
) -> CommandCaptureResult:
    result = execute_command(argv, cwd=cwd, timeout=timeout, strip_output=strip_output)
    payload = result.to_dict()
    if result.returncode == 124:
        payload["error"] = "timeout"
    return payload


def git_head(path: Path, *, timeout: int = 30) -> str | None:
    """Return a checkout's HEAD revision, or ``None`` when it is unavailable."""

    result = run_command_capture(
        ["git", "-C", str(path), "rev-parse", "HEAD"],
        timeout=timeout,
        strip_output=False,
    )
    if result.get("returncode") == 0:
        return str(result.get("stdout", "")).strip()
    return None


def _subprocess_output_text(value: str | bytes | None) -> str:
    """Normalize subprocess exception output to the public string contract."""

    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def copy_common_support(host: str, remote_output: str, log_prefix: Path) -> int:
    remote_path = f"{remote_output}/{COMMON_SUPPORT_BASENAME}"
    command = scp_to_remote_command(host, COMMON_SUPPORT_PATH, remote_path)
    return run_logged(command, log_prefix)


def source_patch_artifact_errors(
    path: Path,
    *,
    clean_hint: str = SOURCE_PATCH_CLEAN_HINT,
) -> list[str]:
    errors: list[str] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    except UnicodeDecodeError as exc:
        return [f"{path}: invalid UTF-8 at byte {exc.start}"]
    except OSError as exc:
        return [f"{path}: could not read source patch: {exc}"]

    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.rstrip("\n")
        if line.endswith("\r"):
            errors.append(f"{path}:{line_number}: CRLF line ending")
            line = line[:-1]
        if line.endswith((" ", "\t")):
            if line.strip(" \t") == "":
                errors.append(
                    f"{path}:{line_number}: blank patch context line; {clean_hint}"
                )
            else:
                errors.append(
                    f"{path}:{line_number}: trailing whitespace; {clean_hint}"
                )
        if line.startswith(("<<<<<<<", "=======", ">>>>>>>")):
            errors.append(f"{path}:{line_number}: merge-conflict marker")
    return errors


def validate_source_patch_artifacts(
    source_patches: Iterable[str],
    *,
    artifact_label: str = "Thor source patch",
) -> None:
    errors: list[str] = []
    for patch_arg in source_patches:
        path = Path(patch_arg).expanduser()
        if not path.is_file():
            errors.append(f"{path}: source patch does not exist")
            continue
        errors.extend(source_patch_artifact_errors(path))
    if errors:
        formatted = "\n  ".join(errors)
        raise ValueError(f"Invalid {artifact_label} artifact(s):\n  {formatted}")
