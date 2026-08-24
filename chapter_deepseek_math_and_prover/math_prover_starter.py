"""Starter scaffold for exact-answer and proof-record exercises."""

__all__ = ["classify_proof_record", "extract_one_boxed_integer", "score_exact_answer"]


def extract_one_boxed_integer(text: str) -> int:
    """Extract exactly one non-nested boxed integer."""

    raise NotImplementedError("separate parse failure from an incorrect integer")


def score_exact_answer(text: str, expected: int) -> str:
    """Return accepted, incorrect, or error."""

    raise NotImplementedError("parse first, then compare the checked object")


def classify_proof_record(record: dict[str, object]) -> str:
    """Classify checker output without treating generated proof text as proof."""

    raise NotImplementedError("require checker success, completeness, and no sorry")
