#!/usr/bin/env python3
"""Trace the three singular channels in the rectangular Muon example."""

from math import isclose, sqrt

AGGRESSIVE = (3.4445, -4.7750, 2.0315)
CLEANUP = (2.0, -1.5, 0.5)
ChannelVector = tuple[float, ...]


def step(values: ChannelVector, coefficients: ChannelVector) -> ChannelVector:
    a, b, c = coefficients
    return tuple(a * s + b * s**3 + c * s**5 for s in values)


channels: ChannelVector = (12 / sqrt(161), 4 / sqrt(161), 1 / sqrt(161))
for _ in range(8):
    channels = step(channels, AGGRESSIVE)
after_aggressive = channels
for _ in range(2):
    channels = step(channels, CLEANUP)

orthogonality_residual = max(abs(s * s - 1) for s in channels)
scaled_rms = 0.18 * sqrt(4) * sqrt(sum(s * s for s in channels) / 12)

assert [round(s, 6) for s in after_aggressive] == [1.134307, 0.681832, 0.707772]
assert [round(s, 6) for s in channels] == [1.000190, 1.000538, 1.000306]
assert isclose(orthogonality_residual, 0.0010763943, rel_tol=1e-7)
assert isclose(scaled_rms, 0.1800620609, rel_tol=1e-7)

if __name__ == "__main__":
    print("r=10 channels:", tuple(round(s, 6) for s in channels))
    print(f"orthogonality residual={orthogonality_residual:.8f}")
    print(f"scaled RMS={scaled_rms:.6f}")
