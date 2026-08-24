"""Validate captured teaching-kernel observations before evidence admission."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import cast

from evidence_io import sha256_file
from evidence_types import EvidenceManifest, TeachingObservation, ValidationFailure


TRACK_ROOT = Path(__file__).resolve().parents[1]


def _read_observation(path: Path) -> TeachingObservation:
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line]
    if len(lines) != 1:
        raise ValidationFailure(f"expected one JSON observation in {path}")
    value: object = json.loads(lines[0])
    if (
        not isinstance(value, dict)
        or value.get("record_kind") != "teaching_kernel_observation"
    ):
        raise ValidationFailure(f"invalid teaching-kernel observation in {path}")
    results = value.get("results")
    if not isinstance(results, list) or not results:
        raise ValidationFailure(f"teaching-kernel observation has no results: {path}")
    return cast(TeachingObservation, value)


def _teaching_expectations(
    manifest: EvidenceManifest,
) -> tuple[dict[str, int], tuple[str, ...], int, int, int]:
    raw_shape = manifest["semantic"].get("shape")
    if not isinstance(raw_shape, dict):
        raise ValidationFailure("teaching manifest is missing its requested shape")
    shape: dict[str, int] = {}
    for name in ("m", "n", "k"):
        value = raw_shape.get(name)
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise ValidationFailure(f"teaching manifest shape.{name} must be positive")
        shape[name] = value

    raw_symbols = manifest["execution"].get("selected_symbols")
    prefix = "profiled_gemm_"
    if (
        not isinstance(raw_symbols, list)
        or not raw_symbols
        or not all(
            isinstance(symbol, str) and symbol.startswith(prefix)
            for symbol in raw_symbols
        )
    ):
        raise ValidationFailure("teaching manifest has invalid selected symbols")
    kernels = tuple(symbol.removeprefix(prefix) for symbol in raw_symbols)
    if len(kernels) != len(set(kernels)) or any(
        kernel not in {"naive", "tiled"} for kernel in kernels
    ):
        raise ValidationFailure("teaching manifest has invalid selected kernels")

    settings: list[int] = []
    for location, value in (
        ("semantic.seed", manifest["semantic"].get("seed")),
        ("measurement.warmup", manifest["measurement"].get("warmup")),
        ("measurement.repetitions", manifest["measurement"].get("repetitions")),
    ):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValidationFailure(f"teaching manifest {location} must be nonnegative")
        settings.append(value)
    if settings[2] == 0:
        raise ValidationFailure("teaching manifest repetitions must be positive")
    return shape, kernels, settings[0], settings[1], settings[2]


def _nonnegative_finite_number(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(float(value))
        and value >= 0
    )


def _validate_teaching_result(
    result: object, *, label: str, index: int, timed: bool
) -> str:
    location = f"{label} result[{index}]"
    if not isinstance(result, dict):
        raise ValidationFailure(f"{location} must be an object")
    kernel = result.get("kernel")
    if not isinstance(kernel, str) or not kernel:
        raise ValidationFailure(f"{location} has no kernel identity")
    if result.get("correct") is not True or result.get("finite_errors") is not True:
        raise ValidationFailure(f"{location} did not publish finite correctness")
    for field in ("max_absolute_error", "max_relative_error"):
        if not _nonnegative_finite_number(result.get(field)):
            raise ValidationFailure(
                f"{location}.{field} must be finite and nonnegative"
            )
    milliseconds = result.get("milliseconds")
    if timed and not _nonnegative_finite_number(milliseconds):
        raise ValidationFailure(
            f"{location}.milliseconds must be finite and nonnegative"
        )
    if not timed and milliseconds is not None:
        raise ValidationFailure(f"{location} contains timing in correctness-only mode")
    return kernel


def _validate_teaching_observation(
    observation: TeachingObservation,
    *,
    label: str,
    mode: str,
    shape: dict[str, int],
    kernels: tuple[str, ...],
    seed: int,
    warmup: int,
    iterations: int,
) -> None:
    expected_fields: tuple[tuple[str, object], ...] = (
        ("mode", mode),
        ("seed", seed),
        ("warmup", warmup),
        ("iterations", iterations),
    )
    for field, expected in expected_fields:
        if observation.get(field) != expected or isinstance(
            observation.get(field), bool
        ):
            raise ValidationFailure(
                f"{label} observation {field} does not match the requested run"
            )
    observed_shape = observation.get("shape")
    if not isinstance(observed_shape, dict) or any(
        not isinstance(observed_shape.get(name), int)
        or isinstance(observed_shape.get(name), bool)
        or observed_shape.get(name) != value
        for name, value in shape.items()
    ):
        raise ValidationFailure(
            f"{label} observation shape does not match the requested run"
        )
    for field in ("device", "compute_capability"):
        value = observation.get(field)
        if not isinstance(value, str) or not value:
            raise ValidationFailure(f"{label} observation has no {field}")
    launch = observation.get("launch")
    if not isinstance(launch, dict) or not launch:
        raise ValidationFailure(f"{label} observation has no launch identity")
    results = observation.get("results")
    if not isinstance(results, list) or not results:
        raise ValidationFailure(f"{label} observation has no results")
    observed_kernels = tuple(
        _validate_teaching_result(
            result, label=label, index=index, timed=mode == "timed"
        )
        for index, result in enumerate(results)
    )
    if observed_kernels != kernels:
        raise ValidationFailure(
            f"{label} observation kernels do not match the requested run"
        )


def finalize_teaching_capture(
    manifest: EvidenceManifest, run_dir: Path, stages: list[str]
) -> None:
    shape, kernels, seed, warmup, iterations = _teaching_expectations(manifest)
    observations: list[dict[str, object]] = []
    correctness: TeachingObservation | None = None
    if "correctness" in stages:
        correctness = _read_observation(run_dir / "logs/correctness.stdout.jsonl")
        _validate_teaching_observation(
            correctness,
            label="correctness",
            mode="correctness-only",
            shape=shape,
            kernels=kernels,
            seed=seed,
            warmup=warmup,
            iterations=iterations,
        )
        observations.append({"kind": "correctness", "record": correctness})
        manifest["execution"]["device"] = {
            "name": correctness.get("device"),
            "compute_capability": correctness.get("compute_capability"),
        }
        manifest["execution"]["launch"] = correctness.get("launch")
    if "timing" in stages:
        timing = _read_observation(run_dir / "logs/timing.stdout.jsonl")
        _validate_teaching_observation(
            timing,
            label="timing",
            mode="timed",
            shape=shape,
            kernels=kernels,
            seed=seed,
            warmup=warmup,
            iterations=iterations,
        )
        if correctness is None:
            raise ValidationFailure("timing observation requires correctness identity")
        for field in ("device", "compute_capability", "launch"):
            if timing.get(field) != correctness.get(field):
                raise ValidationFailure(
                    f"timing observation {field} differs from correctness"
                )
        observations.append({"kind": "unprofiled_timing", "record": timing})
    manifest["measurement"]["observations"] = observations
    source = TRACK_ROOT / "src" / "profiled_gemm.cu"
    source_digest = sha256_file(source)
    sources = manifest["artifact"].get("sources")
    if not isinstance(sources, list) or not sources or not isinstance(sources[0], dict):
        raise ValidationFailure("teaching manifest is missing its source record")
    sources[0]["observed_revision"] = f"sha256:{source_digest}"
    sources[0]["sha256"] = source_digest
