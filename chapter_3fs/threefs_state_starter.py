"""Starter scaffold for the 3FS version and retry-state exercise."""

__all__ = ["process_update", "replay_usrbio"]


def process_update(
    state: dict[str, object], request: dict[str, object]
) -> dict[str, object]:
    """Classify table, chain, chunk, and operation-identity state separately."""

    _ = state, request
    raise NotImplementedError("refresh, reject, apply, or recognize the retry")


def replay_usrbio(events: list[dict[str, str]]) -> dict[str, str]:
    """Reject buffer reuse or deregistration before completion."""

    _ = events
    raise NotImplementedError("preserve registered-buffer ownership")
