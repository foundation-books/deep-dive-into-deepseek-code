#!/usr/bin/env python3
"""Compute the chapter's three-logit decoding checkpoint."""

from math import exp, isclose


def softmax(logits: tuple[float, ...], temperature: float) -> tuple[float, ...]:
    if temperature <= 0:
        raise ValueError("temperature must be positive")
    shifted = tuple((value - max(logits)) / temperature for value in logits)
    weights = tuple(exp(value) for value in shifted)
    total = sum(weights)
    return tuple(weight / total for weight in weights)


tokens = ("A", "B", "C")
logits = (2.0, 1.0, 0.0)
probabilities = softmax(logits, temperature=1.0)
greedy_token = tokens[max(range(len(logits)), key=logits.__getitem__)]

assert greedy_token == "A"
assert isclose(sum(probabilities), 1.0)
assert tuple(round(value, 6) for value in probabilities) == (
    0.665241,
    0.244728,
    0.090031,
)

if __name__ == "__main__":
    rounded = tuple(round(value, 6) for value in probabilities)
    print(f"T=1 probabilities={rounded}; greedy={greedy_token}")
