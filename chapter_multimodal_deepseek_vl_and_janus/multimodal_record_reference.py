#!/usr/bin/env python3
"""Dependency-free reference for the canonical multimodal record."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Mapping, Sequence, TypedDict


SHA256 = re.compile(r"[0-9a-f]{64}")
NUMBER_WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4}
CANONICAL_FIELDS = (
    "input_artifacts",
    "processor",
    "model",
    "branch",
    "prompt",
    "run_config",
    "output",
    "scoring",
)


class _ValidatedCommon(TypedDict):
    artifacts: list[object]
    processor: Mapping[str, object]
    model: Mapping[str, object]
    run_config: Mapping[str, object]
    output: Mapping[str, object]
    scoring: Mapping[str, object]
    model_id: str
    model_revision: str
    branch: str
    prompt: str


def _positive_int(value: object, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def _require_hash(value: object, name: str) -> str:
    if not isinstance(value, str) or SHA256.fullmatch(value) is None:
        raise ValueError(f"{name} must be a lowercase SHA-256 digest")
    return value


def _require_mapping(value: object, name: str) -> Mapping[str, object]:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be an object")
    return value


def _require_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a non-empty string")
    return value


def _validate_common(record: Mapping[str, object]) -> _ValidatedCommon:
    missing = [field for field in CANONICAL_FIELDS if field not in record]
    if missing:
        raise ValueError(f"multimodal record is missing fields: {', '.join(missing)}")
    unexpected = [field for field in record if field not in CANONICAL_FIELDS]
    if unexpected:
        raise ValueError(
            f"multimodal record has non-canonical fields: {', '.join(unexpected)}"
        )

    artifacts = record["input_artifacts"]
    if not isinstance(artifacts, list):
        raise ValueError("input_artifacts must be an ordered list")
    processor = _require_mapping(record["processor"], "processor")
    model = _require_mapping(record["model"], "model")
    run_config = _require_mapping(record["run_config"], "run_config")
    output = _require_mapping(record["output"], "output")
    scoring = _require_mapping(record["scoring"], "scoring")
    model_id = _require_text(model.get("id"), "model id")
    model_revision = _require_text(model.get("revision"), "model revision")
    branch = _require_text(record["branch"], "branch")
    prompt = _require_text(record["prompt"], "prompt")
    _require_text(processor.get("name"), "processor name")
    _require_text(processor.get("revision"), "processor revision")
    return {
        "artifacts": artifacts,
        "processor": processor,
        "model": model,
        "run_config": run_config,
        "output": output,
        "scoring": scoring,
        "model_id": model_id,
        "model_revision": model_revision,
        "branch": branch,
        "prompt": prompt,
    }


def patch_positions(width: int, height: int, patch_size: int) -> int:
    """Return patch-grid positions for a declared processor shape."""

    if min(width, height, patch_size) <= 0:
        raise ValueError("image and patch dimensions must be positive")
    if width % patch_size or height % patch_size:
        raise ValueError("processor dimensions must be divisible by patch size")
    return (width // patch_size) * (height // patch_size)


def normalize_box(
    box: Sequence[int], width: int, height: int
) -> tuple[float, float, float, float]:
    """Normalize a valid source-image pixel box."""

    if len(box) != 4 or min(width, height) <= 0:
        raise ValueError("box must have four coordinates and a positive image shape")
    left, top, right, bottom = box
    if not (0 <= left < right <= width and 0 <= top < bottom <= height):
        raise ValueError("box must lie inside the source-image frame")
    return left / width, top / height, right / width, bottom / height


def score_exact_count(text: str, accepted_counts: set[int]) -> str:
    """Classify one normalized count answer."""

    normalized = text.strip().casefold().rstrip(".")
    if normalized in NUMBER_WORDS:
        observed = NUMBER_WORDS[normalized]
    elif re.fullmatch(r"[+-]?\d+", normalized):
        observed = int(normalized)
    else:
        return "invalid"
    return "accepted" if observed in accepted_counts else "incorrect"


def validate_understanding_record(
    record: Mapping[str, object],
) -> dict[str, object]:
    """Validate the understanding specialization of the canonical record."""

    common = _validate_common(record)
    if common["branch"] != "understand":
        raise ValueError("understanding record must select the understand branch")
    artifacts = common["artifacts"]
    if len(artifacts) != 1 or not isinstance(artifacts[0], dict):
        raise ValueError("understanding fixture requires one input artifact")
    image = artifacts[0]
    processor = common["processor"]
    output = common["output"]
    scoring = common["scoring"]
    output_value = output.get("value")
    if output.get("type") != "text" or not isinstance(output_value, str):
        raise ValueError("understanding output must be text")
    scoring_kind = scoring.get("kind")
    if scoring_kind != "exact_count_after_normalization":
        raise ValueError("understanding fixture requires the exact-count contract")
    accepted = scoring.get("accepted_counts")
    if not isinstance(accepted, list) or not all(
        isinstance(value, int) and not isinstance(value, bool) for value in accepted
    ):
        raise ValueError("accepted_counts must contain integers")
    width = _positive_int(processor.get("model_width"), "model_width")
    height = _positive_int(processor.get("model_height"), "model_height")
    patch = _positive_int(processor.get("patch_size"), "patch_size")
    text_tokens = _positive_int(processor.get("text_tokens"), "text_tokens")
    special_tokens = _positive_int(processor.get("special_tokens"), "special_tokens")
    visual_positions = patch_positions(width, height, patch)
    return {
        "branch": common["branch"],
        "model_id": common["model_id"],
        "model_revision": common["model_revision"],
        "input_artifact_count": 1,
        "image_sha256": _require_hash(image.get("sha256"), "input image hash"),
        "source_shape": [
            _positive_int(image.get("width"), "image width"),
            _positive_int(image.get("height"), "image height"),
        ],
        "visual_positions": visual_positions,
        "model_facing_positions": text_tokens + visual_positions + special_tokens,
        "score": score_exact_count(output_value, set(accepted)),
        "scoring_contract": scoring_kind,
        "output_type": "text",
    }


def validate_generation_record(
    record: Mapping[str, object],
) -> dict[str, object]:
    """Validate a generation specialization of the canonical record."""

    common = _validate_common(record)
    if common["branch"] not in {"generate_ar", "generate_flow"}:
        raise ValueError("generation record must select an image-generation branch")
    if common["artifacts"]:
        raise ValueError("text-to-image fixture must not contain input artifacts")
    run_config = common["run_config"]
    output = common["output"]
    scoring = common["scoring"]
    if output.get("type") != "image":
        raise ValueError("generation output must be an image artifact")
    artifact_path = _require_text(output.get("path"), "output path")
    scoring_kind = scoring.get("kind")
    if scoring_kind != "shelf_prompt_rubric":
        raise ValueError("generation fixture requires the shelf prompt rubric")
    requirements = scoring.get("requirements")
    if (
        not isinstance(requirements, list)
        or not requirements
        or not all(isinstance(value, str) and value for value in requirements)
    ):
        raise ValueError("generation scoring requirements must contain text")

    seed = run_config.get("seed")
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError("generation seed must be an integer")
    if common["branch"] == "generate_ar":
        temperature = run_config.get("temperature")
        if not isinstance(temperature, (int, float)) or temperature < 0:
            raise ValueError("generation temperature must be non-negative")
        _positive_int(run_config.get("image_token_count"), "image_token_count")
    else:
        _positive_int(run_config.get("step_count"), "step_count")

    return {
        "branch": common["branch"],
        "model_id": common["model_id"],
        "model_revision": common["model_revision"],
        "input_artifact_count": 0,
        "output_type": "image",
        "artifact_path": artifact_path,
        "artifact_sha256": _require_hash(output.get("sha256"), "output hash"),
        "output_shape": [
            _positive_int(output.get("width"), "output width"),
            _positive_int(output.get("height"), "output height"),
        ],
        "seed": seed,
        "scoring_contract": scoring_kind,
    }


def build_report(case: Mapping[str, object]) -> dict[str, object]:
    """Build paired understanding and generation record reports."""

    understanding = case.get("understanding")
    generation = case.get("generation")
    if not isinstance(understanding, dict) or not isinstance(generation, dict):
        raise ValueError("case requires understanding and generation objects")
    return {
        "understanding": validate_understanding_record(understanding),
        "generation": validate_generation_record(generation),
        "canonical_fields": list(CANONICAL_FIELDS),
        "output_objects_are_distinct": True,
        "interpretation_limit": "record arithmetic and validation, not model execution",
    }


def load_case(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("case fixture must contain an object")
    return value
