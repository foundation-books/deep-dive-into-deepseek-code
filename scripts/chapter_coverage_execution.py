"""Command execution and summaries for the chapter-coverage checker."""

from __future__ import annotations

import os
from pathlib import Path
import shlex
import subprocess
import sys
from typing import Any


def selected_entries(
    manifest: dict[str, Any], selected_chapters: set[str] | None
) -> list[dict[str, Any]]:
    return [
        entry
        for entry in manifest["chapters"]
        if selected_chapters is None or entry["chapter"] in selected_chapters
    ]


def run_manifest_commands(
    manifest: dict[str, Any],
    code_root: Path,
    selected_chapters: set[str] | None = None,
) -> list[str]:
    failures: list[str] = []
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    for entry in selected_entries(manifest, selected_chapters):
        command = entry.get("command")
        if command is None:
            continue
        chapter = str(entry["chapter"])
        try:
            arguments = shlex.split(str(command))
        except ValueError as exc:
            failures.append(f"{chapter}: cannot parse command: {exc}")
            continue
        if not arguments or arguments[0] != "python3":
            failures.append(f"{chapter}: command must use the python3 entry point")
            continue
        result = subprocess.run(
            arguments,
            cwd=code_root,
            env=environment,
            text=True,
            capture_output=True,
            check=False,
        )
        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        if result.returncode != 0:
            failures.append(
                f"{chapter}: command exited with status {result.returncode}: {command}"
            )
    return failures


def success_summary(
    manifest: dict[str, Any],
    allowed_statuses: set[str],
    book_root: Path | None,
    commands_executed: bool,
    selected_chapters: set[str] | None = None,
) -> str:
    statuses = {status: 0 for status in sorted(allowed_statuses)}
    entries = selected_entries(manifest, selected_chapters)
    for entry in entries:
        statuses[entry["status"]] += 1
    status_summary = ", ".join(f"{key}={value}" for key, value in statuses.items())
    reader_links = "checked" if book_root is not None else "not available"
    command_state = "executed" if commands_executed else "not requested"
    return (
        f"{len(entries)} entries; {status_summary}; "
        f"reader-links={reader_links}; commands={command_state}"
    )
