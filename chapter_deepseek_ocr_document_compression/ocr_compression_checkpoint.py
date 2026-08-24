#!/usr/bin/env python3
"""Expose the fixed DeepSeek-OCR compression ledger."""

from pathlib import Path

from ocr_compression_reference import build_compression_report, load_case

fixture = Path(__file__).parent / "fixtures" / "ocr_compression_case.json"
report = build_compression_report(load_case(fixture))

assert report["encoder_patch_positions"] == 15616
assert report["paper_decoder_features"] == 976
assert report["runtime_replacement_tokens"] == 977
assert report["text_prompt_tokens"] == 24
assert report["runtime_prompt_tokens"] == 1001


if __name__ == "__main__":
    print("encoder patches=15616; paper decoder features=976")
    print("runtime replacement=977; text=24; prompt total=1001")
