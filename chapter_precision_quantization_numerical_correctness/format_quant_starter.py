"""Starter scaffold for format-aware low-precision exercises."""

__all__ = ["decode_e2m1", "decode_e4m3fn", "pack_fp4"]


def decode_e4m3fn(code: int) -> float:
    """Decode one finite E4M3FN byte code."""

    raise NotImplementedError("separate sign, exponent, mantissa, and NaN code")


def decode_e2m1(code: int) -> float:
    """Decode one E2M1 nibble."""

    raise NotImplementedError("enumerate the finite 0, 0.5, 1, 1.5, 2, 3, 4, 6 grid")


def pack_fp4(codes: list[int]) -> list[int]:
    """Pack low-nibble-first E2M1 codes into bytes."""

    raise NotImplementedError("pair adjacent nibbles and reject odd code counts")
