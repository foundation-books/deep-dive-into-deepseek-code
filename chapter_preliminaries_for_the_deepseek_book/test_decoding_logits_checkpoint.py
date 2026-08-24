#!/usr/bin/env python3
"""Dependency-light checks for the three-logit decoding checkpoint."""

from math import isclose

if not __debug__:
    raise RuntimeError("run this check without PYTHONOPTIMIZE or Python's -O flag")

import decoding_logits_checkpoint as checkpoint


def main() -> None:
    assert checkpoint.greedy_token == "A"
    assert isclose(sum(checkpoint.probabilities), 1.0)
    colder = checkpoint.softmax(checkpoint.logits, temperature=0.5)
    assert tuple(round(value, 6) for value in colder) == (
        0.866813,
        0.117310,
        0.015876,
    )
    try:
        checkpoint.softmax(checkpoint.logits, temperature=0.0)
    except ValueError:
        pass
    else:
        raise AssertionError("non-positive temperature was accepted")
    print("[OK] three-logit decoding checkpoint checks passed")


if __name__ == "__main__":
    main()
