#!/usr/bin/env python3
"""Finite E4M3FN, E2M1, and NVFP4-style scale-record reference."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable, Mapping, Sequence, cast


def _require_code(code: int, maximum: int, name: str) -> None:
    if isinstance(code, bool) or not isinstance(code, int) or not 0 <= code <= maximum:
        raise ValueError(f"{name} code is outside its payload width")


def decode_e4m3fn(code: int) -> float:
    """Decode one E4M3FN byte; the all-ones mantissa at exponent 15 is NaN."""

    _require_code(code, 0xFF, "E4M3FN")
    sign = -1.0 if code & 0x80 else 1.0
    exponent = (code >> 3) & 0xF
    mantissa = code & 0x7
    if exponent == 0xF and mantissa == 0x7:
        return math.nan
    if exponent == 0:
        magnitude = (mantissa / 8) * 2**-6
    else:
        magnitude = (1 + mantissa / 8) * 2 ** (exponent - 7)
    return sign * magnitude


def decode_e2m1(code: int) -> float:
    """Decode one finite E2M1 nibble."""

    _require_code(code, 0xF, "E2M1")
    sign = -1.0 if code & 0x8 else 1.0
    exponent = (code >> 1) & 0x3
    mantissa = code & 0x1
    if exponent == 0:
        magnitude = 0.0 if mantissa == 0 else 0.5
    else:
        magnitude = (1 + mantissa / 2) * 2 ** (exponent - 1)
    return sign * magnitude


def _encode_nearest(value: float, codes: range, decoder: Callable[[int], float]) -> int:
    if not math.isfinite(value):
        raise ValueError("quantizer input must be finite")
    candidates = [code for code in codes if math.isfinite(decoder(code))]
    return min(
        candidates,
        key=lambda code: (
            abs(decoder(code) - value),
            -abs(decoder(code)),
            code,
        ),
    )


def encode_e4m3fn(value: float) -> int:
    """Encode the nearest finite E4M3FN value, saturating beyond finite range."""

    return _encode_nearest(value, range(0x100), decode_e4m3fn)


def encode_e2m1(value: float) -> int:
    """Encode the nearest finite E2M1 value with ties away from zero."""

    return _encode_nearest(value, range(0x10), decode_e2m1)


def quantize_scaled(
    values: Sequence[float], scale: float, *, format_name: str
) -> dict[str, object]:
    """Encode and reconstruct one scaled finite payload vector."""

    if not values or not math.isfinite(scale) or scale <= 0:
        raise ValueError("values must be nonempty and scale positive and finite")
    if format_name == "e4m3fn":
        encoder, decoder = encode_e4m3fn, decode_e4m3fn
    elif format_name == "e2m1":
        encoder, decoder = encode_e2m1, decode_e2m1
    else:
        raise ValueError("unsupported format name")
    codes = [encoder(float(value) / scale) for value in values]
    reconstructed = [decoder(code) * scale for code in codes]
    errors = [
        observed - float(expected)
        for observed, expected in zip(reconstructed, values, strict=True)
    ]
    return {
        "format": format_name,
        "scale": scale,
        "codes": codes,
        "reconstructed": reconstructed,
        "errors": errors,
        "max_abs_error": max(abs(error) for error in errors),
    }


def pack_fp4(codes: Sequence[int]) -> list[int]:
    """Pack adjacent E2M1 codes low nibble first."""

    if not codes or len(codes) % 2:
        raise ValueError("FP4 packing requires a nonempty even code count")
    for code in codes:
        _require_code(code, 0xF, "FP4")
    return [codes[index] | (codes[index + 1] << 4) for index in range(0, len(codes), 2)]


def unpack_fp4(payload: Sequence[int]) -> list[int]:
    """Unpack low-nibble-first FP4 bytes."""

    if not payload:
        raise ValueError("packed payload must be nonempty")
    codes: list[int] = []
    for byte in payload:
        _require_code(byte, 0xFF, "packed FP4")
        codes.extend((byte & 0xF, byte >> 4))
    return codes


def build_nvfp4_style_record(
    values: Sequence[float], *, tensor_scale: float, block_size: int
) -> dict[str, object]:
    """Build an E2M1 payload plus E4M3FN block-scale and tensor-scale record."""

    if (
        not values
        or block_size != 16
        or len(values) % block_size
        or not math.isfinite(tensor_scale)
        or tensor_scale <= 0
    ):
        raise ValueError(
            "NVFP4-style record requires 16-value blocks and a positive scale"
        )
    payload_codes: list[int] = []
    block_scale_codes: list[int] = []
    reconstructed: list[float] = []
    for start in range(0, len(values), block_size):
        block = [float(value) for value in values[start : start + block_size]]
        if any(not math.isfinite(value) for value in block):
            raise ValueError("NVFP4-style inputs must be finite")
        ideal_scale = max(abs(value) for value in block) / (6 * tensor_scale)
        if ideal_scale == 0:
            ideal_scale = 1.0
        block_scale_code = encode_e4m3fn(ideal_scale)
        block_scale = decode_e4m3fn(block_scale_code)
        if block_scale <= 0:
            raise ValueError("encoded block scale must reconstruct positively")
        codes = [encode_e2m1(value / (tensor_scale * block_scale)) for value in block]
        payload_codes.extend(codes)
        block_scale_codes.append(block_scale_code)
        reconstructed.extend(
            tensor_scale * block_scale * decode_e2m1(code) for code in codes
        )
    errors = [
        observed - float(expected)
        for observed, expected in zip(reconstructed, values, strict=True)
    ]
    return {
        "payload_format": "e2m1",
        "block_scale_format": "e4m3fn",
        "tensor_scale_format": "declared-float",
        "block_size": block_size,
        "tensor_scale": tensor_scale,
        "block_scale_codes": block_scale_codes,
        "payload_codes": payload_codes,
        "packed_payload_bytes": pack_fp4(payload_codes),
        "reconstructed": reconstructed,
        "max_abs_error": max(abs(error) for error in errors),
    }


def build_report(case: Mapping[str, object]) -> dict[str, object]:
    """Build the fixed FP8, FP4, and NVFP4-style records."""

    values = case.get("values")
    nv_values = case.get("nvfp4_values")
    fp8_scale = case.get("fp8_scale")
    fp4_scale = case.get("fp4_scale")
    tensor_scale = case.get("nvfp4_tensor_scale")
    block_size = case.get("nvfp4_block_size")
    if not isinstance(values, list) or not isinstance(nv_values, list):
        raise ValueError("values and nvfp4_values must be lists")
    if (
        not isinstance(fp8_scale, (int, float))
        or not isinstance(fp4_scale, (int, float))
        or not isinstance(tensor_scale, (int, float))
    ):
        raise ValueError("scale fields must be numeric")
    if not isinstance(block_size, int):
        raise ValueError("nvfp4_block_size must be an integer")
    fp8 = quantize_scaled(values, float(fp8_scale), format_name="e4m3fn")
    fp4 = quantize_scaled(values, float(fp4_scale), format_name="e2m1")
    fp4_codes = cast(list[int], fp4["codes"])
    fp4["packed_payload_bytes"] = pack_fp4(fp4_codes)
    return {
        "e4m3fn": fp8,
        "e2m1": fp4,
        "nvfp4_style": build_nvfp4_style_record(
            nv_values, tensor_scale=float(tensor_scale), block_size=block_size
        ),
        "interpretation_limit": "finite CPU code-point oracle, not hardware execution",
    }


def load_case(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("case fixture must contain an object")
    return value
