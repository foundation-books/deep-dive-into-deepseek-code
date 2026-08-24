#!/usr/bin/env python3
"""Dependency-free DeepSeek-OCR view and compression accounting reference."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ViewLedger:
    name: str
    count: int
    width: int
    height: int
    patch_size: int
    compression_stride: int
    patches_per_view: int
    features_per_view: int
    total_patches: int
    total_features: int


def view_ledger(view: dict[str, Any]) -> ViewLedger:
    name = str(view["name"])
    count = int(view["count"])
    width = int(view["width"])
    height = int(view["height"])
    patch_size = int(view["patch_size"])
    compression_stride = int(view["compression_stride"])
    if min(count, width, height, patch_size, compression_stride) <= 0:
        raise ValueError("view counts and geometry must be positive")
    if width % patch_size or height % patch_size:
        raise ValueError("view geometry must divide into whole patches")
    patch_width = width // patch_size
    patch_height = height // patch_size
    if patch_width % compression_stride or patch_height % compression_stride:
        raise ValueError("patch grid must divide by the compression stride")
    patches_per_view = patch_width * patch_height
    features_per_view = (patch_width // compression_stride) * (
        patch_height // compression_stride
    )
    return ViewLedger(
        name=name,
        count=count,
        width=width,
        height=height,
        patch_size=patch_size,
        compression_stride=compression_stride,
        patches_per_view=patches_per_view,
        features_per_view=features_per_view,
        total_patches=count * patches_per_view,
        total_features=count * features_per_view,
    )


def build_compression_report(case: dict[str, Any]) -> dict[str, Any]:
    view_rows = case.get("views")
    if not isinstance(view_rows, list) or not view_rows:
        raise ValueError("views must be a nonempty list")
    ledgers = tuple(view_ledger(view) for view in view_rows)
    names = [ledger.name for ledger in ledgers]
    if len(names) != len(set(names)):
        raise ValueError("view names must be unique")
    runtime_replacement_tokens = int(case["runtime_replacement_tokens"])
    text_prompt_tokens = int(case["text_prompt_tokens"])
    if runtime_replacement_tokens < 0 or text_prompt_tokens < 0:
        raise ValueError("runtime prompt counters must be nonnegative")
    paper_features = sum(ledger.total_features for ledger in ledgers)
    return {
        "model_family": str(case["model_family"]),
        "views": [asdict(ledger) for ledger in ledgers],
        "encoder_patch_positions": sum(ledger.total_patches for ledger in ledgers),
        "paper_decoder_features": paper_features,
        "runtime_replacement_tokens": runtime_replacement_tokens,
        "text_prompt_tokens": text_prompt_tokens,
        "runtime_prompt_tokens": runtime_replacement_tokens + text_prompt_tokens,
        "paper_to_patch_ratio": paper_features
        / sum(ledger.total_patches for ledger in ledgers),
        "interpretation_limit": "geometry record, not OCR execution or accuracy",
    }


def load_case(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("OCR compression fixture must contain an object")
    return value


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "ocr_compression_case.json"
    print(
        json.dumps(
            build_compression_report(load_case(fixture)), indent=2, sort_keys=True
        )
    )


if __name__ == "__main__":
    main()
