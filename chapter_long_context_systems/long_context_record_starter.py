"""Starter scaffold for long-context workload and metric records."""

__all__ = ["admission_decision", "grade_atlas_output", "prefix_reuse_totals"]


def prefix_reuse_totals(
    prefix_tokens: int, suffix_tokens: int, requests: int
) -> dict[str, int]:
    """Partition logical prompt positions into reused and prefilled classes."""

    raise NotImplementedError("build the prefix once and reuse it on later requests")


def grade_atlas_output(
    output: str, required_records: set[str], required_answer: str
) -> tuple[bool, bool]:
    """Score retrieval and synthesis independently."""

    raise NotImplementedError("citations and final answer are different predicates")


def admission_decision(capacity: float, active: float, projected: float) -> bool:
    """Return whether the projected request fits the declared active budget."""

    raise NotImplementedError("compare active plus projected against capacity")
