# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: experiments/system_repo_walkthroughs/system_repo_source_validation.py
"""Validate walkthrough citations against an optional local source mirror."""

from __future__ import annotations

from dataclasses import asdict
import importlib
from pathlib import Path
import re
from typing import Any

surfaces = importlib.import_module(
    f"{__package__}.system_repo_surfaces" if __package__ else "system_repo_surfaces"
)


def _find_pattern(path: Path, pattern: str) -> bool:
    try:
        # Upstream checkouts are external inputs and are not guaranteed UTF-8.
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    return re.search(pattern, text, flags=re.MULTILINE) is not None


def validate_sources(source_root: Path, *, schema: str) -> tuple[dict[str, Any], bool]:
    results: list[dict[str, Any]] = []
    ok = True
    for surface in surfaces.SOURCE_SURFACES:
        missing_files = [
            rel_path
            for rel_path in surface.required_files
            if not (source_root / rel_path).is_file()
        ]
        pattern_results = []
        for spec in surface.required_patterns:
            path = source_root / spec.path
            found = path.is_file() and _find_pattern(path, spec.pattern)
            pattern_results.append({**asdict(spec), "found": found})
        missing_patterns = [
            result["label"] for result in pattern_results if not result["found"]
        ]
        repo_dir = source_root / surface.name
        optional_missing_repo = surface.optional and not repo_dir.exists()
        status = "ok"
        if optional_missing_repo:
            status = "skipped_optional_repo"
        elif missing_files or missing_patterns:
            status = "failed"
            ok = False
        results.append(
            {
                "name": surface.name,
                "optional": surface.optional,
                "printed_sections": surface.printed_sections,
                "status": status,
                "missing_files": missing_files,
                "missing_patterns": missing_patterns,
                "pattern_results": pattern_results,
            }
        )
    return {
        "schema": schema,
        "source_root": str(source_root),
        "results": results,
        "ok": ok,
    }, ok
