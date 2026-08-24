#!/usr/bin/env python3
"""Check public companion notebooks for release-safe structure."""

from __future__ import annotations

from pathlib import Path
import sys

import check_release_hygiene as hygiene


def discover_notebooks() -> list[Path]:
    notebooks: list[Path] = []
    for path in hygiene.CODE_ROOT.rglob("*.ipynb"):
        rel_parts = path.relative_to(hygiene.CODE_ROOT).parts
        if any(part in hygiene.SKIP_DIRS for part in rel_parts):
            continue
        notebooks.append(path)
    return sorted(notebooks)


def display_path(path: Path) -> str:
    return hygiene.display(path)


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] in {"-h", "--help"}:
        print("Usage: scripts/check_notebooks.py [NOTEBOOK.ipynb ...]")
        return 0

    notebooks = [Path(arg) for arg in args] if args else discover_notebooks()
    violations: list[hygiene.Violation] = []
    for notebook in notebooks:
        path = notebook if notebook.is_absolute() else hygiene.CODE_ROOT / notebook
        if not path.is_file():
            violations.append(hygiene.Violation(path, 1, "notebook file is missing"))
            continue
        if path.suffix.lower() != ".ipynb":
            violations.append(
                hygiene.Violation(path, 1, "notebook path must end in .ipynb")
            )
            continue
        violations.extend(hygiene.audit_notebook(path))

    if violations:
        print(
            f"[FAIL] notebook check found {len(violations)} issue(s)", file=sys.stderr
        )
        for violation in violations:
            print(
                f"  {display_path(violation.path)}:{violation.line}: "
                f"{violation.message}",
                file=sys.stderr,
            )
        return 1

    print(f"[OK] notebook check passed ({len(notebooks)} notebook(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
