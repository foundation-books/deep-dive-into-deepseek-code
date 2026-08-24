"""Starter scaffold for V4 accounting and speculative-commit exercises."""

__all__ = ["context_slack", "greedy_commit", "visible_cache_identity"]


def context_slack(limit: int, input_tokens: int, completion_tokens: int) -> int:
    """Return capacity not assigned to input or completion."""

    _ = limit, input_tokens, completion_tokens
    raise NotImplementedError("subtract the two request budgets from the limit")


def visible_cache_identity(prompt: int, cache_hit: int, cache_miss: int) -> bool:
    """Check the externally reported prompt-token split."""

    _ = prompt, cache_hit, cache_miss
    raise NotImplementedError("prompt must equal hit plus miss")


def greedy_commit(prefix: list[str], draft: list[str], target: list[str]) -> list[str]:
    """Commit matching draft tokens and the target token at first mismatch."""

    _ = prefix, draft, target
    raise NotImplementedError("discard provisional state after the first mismatch")
