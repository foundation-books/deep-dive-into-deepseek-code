"""Starter scaffold for the systems execution-state exercise."""

__all__ = ["replay_events"]


def replay_events(owner: str, events: list[dict[str, str]]) -> dict[str, object]:
    """Validate issue, commit, completion, publication, and ownership order."""

    _ = owner, events
    raise NotImplementedError("reject premature publication and stale ownership")
