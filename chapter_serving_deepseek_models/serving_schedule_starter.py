"""Starter scaffold for the prefill/decode scheduling exercise."""

from dataclasses import dataclass


@dataclass
class RequestState:
    request_id: str
    prompt_tokens: int
    prefilled_tokens: int
    generated_tokens: int


def next_prefill_chunk(state: RequestState, chunk_size: int) -> int:
    """Return the next bounded prompt chunk."""

    raise NotImplementedError("consume at most the remaining prompt tokens")


def time_to_first_token(arrival_tick: int, token_ticks: list[int]) -> int | None:
    """Return the first logical token delay or None when no token exists."""

    raise NotImplementedError("preserve request identity and the arrival boundary")
