"""Starter scaffold for the fixture-only boolcfg patch exercise."""

__all__ = ["apply_scoped_replacement", "classify_candidate"]


def apply_scoped_replacement(
    files: dict[str, str], patch: dict[str, str], allowed_paths: set[str]
) -> dict[str, str]:
    """Return a candidate repository state after an in-scope replacement."""

    raise NotImplementedError("check path scope and require one exact old fragment")


def classify_candidate(source: str, cases: list[dict[str, object]]) -> str:
    """Separate syntax, safety-policy, and behavioral-test failures."""

    raise NotImplementedError("parse and validate before running fixed cases")
