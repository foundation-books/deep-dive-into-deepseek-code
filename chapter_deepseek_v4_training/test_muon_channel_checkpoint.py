#!/usr/bin/env python3
"""Dependency-light checks for the rectangular Muon channel trace."""

from math import isclose, sqrt

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

import muon_channel_checkpoint as checkpoint


def main() -> None:
    initial = (12 / sqrt(161), 4 / sqrt(161), 1 / sqrt(161))
    channels: tuple[float, ...] = initial
    for _ in range(8):
        channels = checkpoint.step(channels, checkpoint.AGGRESSIVE)
    assert channels == checkpoint.after_aggressive
    one_cleanup = checkpoint.step(channels, checkpoint.CLEANUP)
    assert tuple(round(value, 6) for value in one_cleanup) == (
        1.018334,
        0.961875,
        0.972521,
    )
    assert checkpoint.step(one_cleanup, checkpoint.CLEANUP) == checkpoint.channels
    assert isclose(checkpoint.scaled_rms, 0.1800620609, rel_tol=1e-7)
    print("[OK] rectangular Muon channel checkpoint checks passed")


if __name__ == "__main__":
    main()
