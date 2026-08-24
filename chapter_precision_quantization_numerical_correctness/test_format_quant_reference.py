#!/usr/bin/env python3
"""Dependency-light checks for concrete low-precision format records."""

from __future__ import annotations

import math
from pathlib import Path

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

from format_quant_reference import (
    build_report,
    decode_e2m1,
    decode_e4m3fn,
    encode_e2m1,
    encode_e4m3fn,
    load_case,
    pack_fp4,
    unpack_fp4,
)


def main() -> None:
    fixture = Path(__file__).parent / "fixtures" / "format_quant_case.json"
    report = build_report(load_case(fixture))
    assert report["e4m3fn"]["codes"] == [0x28, 0xBC, 0x44, 0xB4]
    assert report["e4m3fn"]["max_abs_error"] == 0
    assert report["e2m1"]["codes"] == [0x1, 0xD, 0x7, 0xB]
    assert report["e2m1"]["packed_payload_bytes"] == [0xD1, 0xB7]
    nvfp4 = report["nvfp4_style"]
    assert nvfp4["block_scale_codes"] == [0x30]
    assert nvfp4["packed_payload_bytes"] == [0xD1, 0xB7] * 4
    assert nvfp4["max_abs_error"] == 0

    assert decode_e4m3fn(0x38) == 1.0
    assert decode_e4m3fn(0x7E) == 448.0
    assert math.isnan(decode_e4m3fn(0x7F))
    assert encode_e4m3fn(1000.0) == 0x7E
    assert [decode_e2m1(code) for code in range(8)] == [
        0.0,
        0.5,
        1.0,
        1.5,
        2.0,
        3.0,
        4.0,
        6.0,
    ]
    assert encode_e2m1(5.0) == 0x7
    assert unpack_fp4(pack_fp4([1, 13, 7, 11])) == [1, 13, 7, 11]
    print("[OK] format-aware low-precision checks passed")


if __name__ == "__main__":
    main()
