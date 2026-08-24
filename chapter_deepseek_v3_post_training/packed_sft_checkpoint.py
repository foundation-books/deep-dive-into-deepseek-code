"""Executable checks for the packed-SFT example in Chapter 7.

The checkpoint models two independent training samples packed into one token
sequence. It verifies both masks that the chapter distinguishes:

* the attention mask blocks causal attention across sample boundaries; and
* the loss mask averages negative log-likelihood only over target tokens.
"""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from typing import TypedDict


PackedSFTReport = TypedDict(
    "PackedSFTReport",
    {
        "sample_ids": tuple[str, ...],
        "attention_mask": tuple[tuple[str, ...], ...],
        "loss_mask": tuple[int, ...],
        "supervised_token_count": int,
        "masked_mean_nll": float,
        "prevented_causal_leak_edges": int,
    },
)


def _validate_sample_ids(sample_ids: Sequence[str]) -> None:
    if not sample_ids:
        raise ValueError("sample_ids must not be empty")
    if any(not sample_id for sample_id in sample_ids):
        raise ValueError("sample IDs must be non-empty strings")

    closed: set[str] = set()
    previous = sample_ids[0]
    for sample_id in sample_ids[1:]:
        if sample_id != previous:
            closed.add(previous)
            if sample_id in closed:
                raise ValueError("each packed sample must occupy one contiguous block")
            previous = sample_id


def build_attention_mask(sample_ids: Sequence[str]) -> tuple[tuple[float, ...], ...]:
    """Return a causal, sample-isolated additive attention mask."""

    _validate_sample_ids(sample_ids)
    return tuple(
        tuple(
            0.0 if sample_ids[i] == sample_ids[j] and j <= i else -math.inf
            for j in range(len(sample_ids))
        )
        for i in range(len(sample_ids))
    )


def build_loss_mask(target_positions: Sequence[bool]) -> tuple[int, ...]:
    """Return a binary mask whose ones identify supervised target tokens."""

    if not target_positions:
        raise ValueError("target_positions must not be empty")
    mask = tuple(int(is_target) for is_target in target_positions)
    if sum(mask) == 0:
        raise ValueError("at least one target token is required")
    return mask


def masked_mean(nlls: Sequence[float], loss_mask: Sequence[int]) -> float:
    """Average token losses over supervised positions only."""

    if len(nlls) != len(loss_mask) or not nlls:
        raise ValueError("nlls and loss_mask must have the same non-zero length")
    if any(bit not in (0, 1) for bit in loss_mask):
        raise ValueError("loss_mask entries must be zero or one")
    if any(not math.isfinite(value) or value < 0 for value in nlls):
        raise ValueError("negative log-likelihoods must be finite and non-negative")

    denominator = sum(loss_mask)
    if denominator == 0:
        raise ValueError("loss_mask must select at least one token")
    return (
        sum(value * bit for value, bit in zip(nlls, loss_mask, strict=True))
        / denominator
    )


def build_toy_report() -> PackedSFTReport:
    """Construct the five-token A/B pack used in the manuscript."""

    sample_ids = ("A", "A", "A", "B", "B")
    target_positions = (False, True, True, False, True)
    nlls = (0.0, 0.2, 0.5, 0.0, 0.8)
    attention_mask = build_attention_mask(sample_ids)
    loss_mask = build_loss_mask(target_positions)

    prevented_causal_leak_edges = sum(
        1
        for i in range(len(sample_ids))
        for j in range(i + 1)
        if sample_ids[i] != sample_ids[j]
        and math.isinf(attention_mask[i][j])
        and attention_mask[i][j] < 0
    )

    return {
        "sample_ids": sample_ids,
        "attention_mask": tuple(
            tuple("0" if value == 0 else "-inf" for value in row)
            for row in attention_mask
        ),
        "loss_mask": loss_mask,
        "supervised_token_count": sum(loss_mask),
        "masked_mean_nll": masked_mean(nlls, loss_mask),
        "prevented_causal_leak_edges": prevented_causal_leak_edges,
    }


def main() -> None:
    print(json.dumps(build_toy_report(), indent=2))


if __name__ == "__main__":
    main()
