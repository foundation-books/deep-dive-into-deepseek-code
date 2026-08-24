# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: book/_maintenance/generated_python_mirrors.py
"""Recognize ownership headers on generated public Python mirrors."""

from __future__ import annotations

from pathlib import Path
import re


GENERATED_MIRROR_HEADER_RE = re.compile(
    r"\A(?P<shebang>#![^\n]*\n)?"
    r"# @generated via scripts/public-source-mirrors\.json; do not edit directly\.\n"
    r"# Canonical source: (?P<canonical>[^\n]+)\n"
)


def canonical_mirror_source(source: str) -> str:
    """Remove a generated ownership header while preserving its shebang."""

    return GENERATED_MIRROR_HEADER_RE.sub(r"\g<shebang>", source, count=1)


def canonical_mirror_path(source: str) -> str | None:
    """Return a safe repository-relative canonical path from a generated header."""

    match = GENERATED_MIRROR_HEADER_RE.match(source)
    if match is None:
        return None
    raw_path = match.group("canonical")
    path = Path(raw_path)
    if path.is_absolute() or path.as_posix() != raw_path or ".." in path.parts:
        return None
    return raw_path
