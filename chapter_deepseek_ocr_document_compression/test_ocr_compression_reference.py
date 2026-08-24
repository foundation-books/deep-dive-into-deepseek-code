#!/usr/bin/env python3
"""Dependency-light checks for the DeepSeek-OCR compression-ledger reference."""

from __future__ import annotations

from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from ocr_compression_reference import (
    build_compression_report,
    load_case,
    view_ledger,
)


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "ocr_compression_case.json"
    report = build_compression_report(load_case(fixture))
    local, global_view = report["views"]
    assert local["patches_per_view"] == 2304
    assert local["features_per_view"] == 144
    assert global_view["patches_per_view"] == 4096
    assert global_view["features_per_view"] == 256
    assert report["encoder_patch_positions"] == 15_616
    assert report["paper_decoder_features"] == 976
    assert report["runtime_replacement_tokens"] == 977
    assert report["runtime_prompt_tokens"] == 1001
    assert report["paper_to_patch_ratio"] == 1 / 16

    for view, message in (
        (
            {
                "name": "bad",
                "count": 1,
                "width": 770,
                "height": 768,
                "patch_size": 16,
                "compression_stride": 4,
            },
            "whole patches",
        ),
        (
            {
                "name": "bad",
                "count": 1,
                "width": 768,
                "height": 768,
                "patch_size": 16,
                "compression_stride": 5,
            },
            "compression stride",
        ),
    ):
        try:
            view_ledger(view)
        except ValueError as exc:
            assert message in str(exc)
        else:
            raise AssertionError(f"invalid OCR view was accepted: {view}")
    print("[OK] DeepSeek-OCR compression-ledger reference checks passed")


if __name__ == "__main__":
    main()
