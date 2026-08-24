"""Execution and evidence finalization for the NVIDIA capture driver."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time
from collections.abc import Mapping
from typing import Protocol

from capture_executable_checks import missing_executables, required_executables
from evidence_types import (
    ArtifactRecord,
    CommandPlan,
    CommandSpec,
    DoctorPayload,
    EvidenceManifest,
    RunOutcome,
    StageRecord,
    ToolVersion,
)
from teaching_capture_validation import (
    finalize_teaching_capture as finalize_teaching_capture,
)
from validate_evidence import (
    ValidationFailure,
    artifact_record,
    load_json,
    sha256_file,
    validate_document,
    write_json,
)


TRACK_ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = TRACK_ROOT / "evidence" / "lab-protocols.json"


class Runner(Protocol):
    def run(
        self,
        argv: list[str],
        cwd: Path,
        environment: dict[str, str],
        stdout_path: Path,
        stderr_path: Path,
        timeout: float,
    ) -> RunOutcome: ...


class SubprocessRunner:
    """Run argument arrays without a shell and stop timed-out process groups."""

    def run(
        self,
        argv: list[str],
        cwd: Path,
        environment: dict[str, str],
        stdout_path: Path,
        stderr_path: Path,
        timeout: float,
    ) -> RunOutcome:
        stdout_path.parent.mkdir(parents=True, exist_ok=True)
        stderr_path.parent.mkdir(parents=True, exist_ok=True)
        child_environment = os.environ.copy()
        child_environment.update(environment)
        started = time.monotonic()
        with stdout_path.open("wb") as stdout, stderr_path.open("wb") as stderr:
            process = subprocess.Popen(
                argv,
                cwd=cwd,
                env=child_environment,
                stdout=stdout,
                stderr=stderr,
                shell=False,
                start_new_session=True,
            )
            timed_out = False
            try:
                return_code = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    return_code = process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    return_code = process.wait()
        return {
            "return_code": return_code,
            "elapsed_seconds": round(time.monotonic() - started, 6),
            "timed_out": timed_out,
        }


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def tool_version(name: str) -> ToolVersion:
    executable = shutil.which(name)
    if executable is None:
        return {"available": False, "path": None, "version": None}
    try:
        result = subprocess.run(
            [executable, "--version"],
            capture_output=True,
            check=False,
            text=True,
            timeout=10,
        )
        text = (result.stdout or result.stderr).strip().splitlines()
        version = text[0] if text else "version command returned no text"
    except (OSError, subprocess.SubprocessError) as error:
        version = f"version unavailable: {error.__class__.__name__}"
    return {"available": True, "path": executable, "version": version}


def doctor_payload() -> DoctorPayload:
    names = ("cmake", "nvcc", "compute-sanitizer", "ncu", "nsys", "nvidia-smi")
    return {
        "record_kind": "capability_diagnostic",
        "evidence": False,
        "tools": {name: tool_version(name) for name in names},
    }


def base_manifest(
    component: str,
    marker: str,
    boundary: str,
    semantic: Mapping[str, object],
    artifact: Mapping[str, object],
    execution: Mapping[str, object],
    measurement: Mapping[str, object],
) -> EvidenceManifest:
    return {
        "schema_version": 1,
        "record_kind": "evidence_manifest",
        "record_id": f"NV-Track-1-{component}-{utc_now()}",
        "component": component,
        "pending_marker": marker,
        "status": "blocked",
        "claim_boundary": boundary,
        "semantic": dict(semantic),
        "artifact": dict(artifact),
        "execution": dict(execution),
        "measurement": {**measurement, "observations": []},
        "claim": {
            "admission": "protocol_only",
            "supported_statement": None,
            "denominator": None,
            "exclusions": ["Raw capture has not been admitted as a reviewed claim."],
            "review": None,
        },
        "stages": [],
        "artifacts": [],
    }


def teaching_manifest(arguments: argparse.Namespace) -> EvidenceManifest:
    names = [arguments.kernel] if arguments.kernel != "both" else ["naive", "tiled"]
    source = TRACK_ROOT / "src" / "profiled_gemm.cu"
    source_digest = sha256_file(source)
    return base_manifest(
        "teaching-kernel",
        "PENDING_RESULT_APP_NVIDIA_TEACHING_KERNEL_PROFILE",
        "A successful capture supports only this kernel, shape, build, device, and toolchain; it does not establish a production speedup.",
        {
            "operation": "C = A x B",
            "shape": {"m": arguments.m, "n": arguments.n, "k": arguments.k},
            "seed": arguments.seed,
            "dtypes": {
                "input": "float32",
                "output": "float32",
                "accumulator": "float32",
            },
            "layouts": {"a": "row-major", "b": "row-major", "c": "row-major"},
            "oracle": {
                "reference_accumulator": "float64",
                "absolute_tolerance": 0.001,
                "relative_tolerance": 0.001,
            },
        },
        {
            "sources": [
                {
                    "name": "profiled_gemm.cu",
                    "path": "src/profiled_gemm.cu",
                    "expected_revision": f"sha256:{source_digest}",
                    "observed_revision": None,
                    "sha256": None,
                }
            ],
            "cuda_architecture": arguments.cuda_arch,
            "build_type": "RelWithDebInfo",
        },
        {
            "environment": {},
            "selected_symbols": [f"profiled_gemm_{name}" for name in names],
            "target": "build/profiled_gemm",
        },
        {
            "timing_boundary": "Unprofiled CUDA events after warmup; profiler durations remain diagnostic",
            "warmup": arguments.warmup,
            "repetitions": arguments.iterations,
        },
    )


def prepare_run_dir(path: Path) -> Path:
    if os.path.lexists(path):
        raise ValidationFailure(f"run directory already exists: {path}")
    path.mkdir(parents=True)
    if path.is_symlink():
        raise ValidationFailure(f"run directory cannot be a symlink: {path}")
    (path / "logs").mkdir()
    (path / "reports").mkdir()
    return path.resolve()


def collect_artifact(
    path: Path, run_dir: Path, kind: str, stage: str
) -> ArtifactRecord:
    if not path.is_file() or path.stat().st_size == 0:
        raise ValidationFailure(
            f"{stage}: required artifact is missing or empty: {path}"
        )
    return artifact_record(path, run_dir, kind, stage)


def _append_artifact(
    stage: StageRecord,
    artifacts: list[ArtifactRecord],
    record: ArtifactRecord,
) -> None:
    if record["id"] in {item["id"] for item in artifacts}:
        return
    artifacts.append(record)
    stage["artifacts"].append(record["id"])


def execute_stage(
    name: str,
    specifications: list[CommandSpec],
    run_dir: Path,
    environment: dict[str, str],
    timeout: float,
    runner: Runner,
) -> tuple[StageRecord, list[ArtifactRecord]]:
    stage: StageRecord = {
        "name": name,
        "status": "passed",
        "commands": [],
        "artifacts": [],
        "reason": None,
    }
    artifacts: list[ArtifactRecord] = []
    for specification in specifications:
        stdout_path = run_dir / specification["stdout"]
        stderr_path = run_dir / specification["stderr"]
        outcome = runner.run(
            specification["argv"],
            Path(specification["cwd"]),
            environment,
            stdout_path,
            stderr_path,
            timeout,
        )
        stage["commands"].append(
            {
                "label": specification["label"],
                "argv": specification["argv"],
                "return_code": outcome["return_code"],
                "elapsed_seconds": outcome["elapsed_seconds"],
            }
        )
        expected_paths = {
            (run_dir / expected["path"]).resolve()
            for expected in specification["expected"]
        }
        for log_path, kind in ((stdout_path, "stdout"), (stderr_path, "stderr")):
            if (
                log_path.resolve() not in expected_paths
                and log_path.is_file()
                and log_path.stat().st_size
            ):
                _append_artifact(
                    stage, artifacts, artifact_record(log_path, run_dir, kind, name)
                )
        if outcome["return_code"] != 0 or outcome["timed_out"]:
            stage["status"] = "failed"
            stage["reason"] = (
                "command timed out"
                if outcome["timed_out"]
                else "command returned nonzero"
            )
            break
        try:
            for expected in specification["expected"]:
                record = collect_artifact(
                    run_dir / expected["path"], run_dir, expected["kind"], name
                )
                _append_artifact(stage, artifacts, record)
        except ValidationFailure as error:
            stage["status"] = "failed"
            stage["reason"] = str(error)
            break
    return stage, artifacts


def capture(
    run_dir: Path,
    manifest: EvidenceManifest,
    commands: CommandPlan,
    stages: list[str],
    environment: dict[str, str],
    timeout: float,
    teaching: bool,
    target: list[str],
    target_cwd: Path | None = None,
    runner: Runner | None = None,
) -> int:
    runner = runner or SubprocessRunner()
    missing = missing_executables(stages, teaching, target, target_cwd)
    manifest["measurement"]["tool_versions"] = {
        name: tool_version(name)
        for name in sorted(required_executables(stages, teaching))
    }
    if missing:
        manifest["execution"]["blocked_reason"] = (
            f"missing executables: {', '.join(missing)}"
        )
        write_json(run_dir / "evidence-manifest.json", manifest)
        return 3
    failed = False
    for name in stages:
        if failed:
            manifest["stages"].append(
                {
                    "name": name,
                    "status": "blocked",
                    "commands": [],
                    "artifacts": [],
                    "reason": "an earlier gate failed",
                }
            )
            continue
        stage, artifacts = execute_stage(
            name, commands[name], run_dir, environment, timeout, runner
        )
        manifest["stages"].append(stage)
        manifest["artifacts"].extend(artifacts)
        failed = stage["status"] != "passed"
    if teaching and not failed:
        try:
            finalize_teaching_capture(manifest, run_dir, stages)
        except (OSError, ValueError, ValidationFailure) as error:
            failed = True
            manifest["execution"]["finalization_error"] = str(error)
    manifest["status"] = "failed" if failed else "captured"
    manifest["claim"]["admission"] = "raw_capture"
    errors = validate_document(manifest, load_json(PROTOCOL_PATH))
    if errors:
        manifest["status"] = "failed"
        manifest["execution"]["finalization_errors"] = errors
        write_json(run_dir / "evidence-manifest.json", manifest)
        return 5
    write_json(run_dir / "evidence-manifest.json", manifest)
    return 5 if failed else 0
