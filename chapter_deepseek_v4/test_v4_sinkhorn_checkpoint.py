#!/usr/bin/env python3
"""Dependency-light checks for the printed V4 Sinkhorn trace."""

from fractions import Fraction as F

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

import v4_sinkhorn_checkpoint as checkpoint


def main() -> None:
    assert checkpoint.sinkhorn_step(checkpoint.m0) == checkpoint.m1
    assert checkpoint.sinkhorn_step(checkpoint.m1) == checkpoint.m2
    assert tuple(map(sum, checkpoint.m2)) == (F(1), F(1))
    print("[OK] V4 exact Sinkhorn checkpoint checks passed")


if __name__ == "__main__":
    main()
