#!/usr/bin/env python3
"""Validate the public companion's chapter-coverage contract."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any, TypeGuard

from chapter_coverage_execution import run_manifest_commands, success_summary


ALLOWED_STATUSES = {"direct", "shared", "intentional-none", "planned"}
STALE_CHAPTER_NUMBER_RE = re.compile(r"\bChapter\s+\d+\b")
READER_SECTION_RE = re.compile(
    r"(?<![A-Za-z0-9])(?P<chapter>\d+|[A-Z])\.(?P<section>\d+)"
)
BOOK_STRUCTURE_RE = re.compile(
    r"\\appendix\b|\\deepseeksetupincludedchapter\{(?P<chapter>[^}]+)\}"
)
COMPANION_PATH_RE = re.compile(r"\\deepseekcompanionpath\{(?P<path>[^{}]+)\}")


def _strip_latex_comments(text: str) -> str:
    lines: list[str] = []
    for line in text.splitlines():
        comment_at: int | None = None
        for index, character in enumerate(line):
            if character != "%":
                continue
            backslashes = 0
            cursor = index - 1
            while cursor >= 0 and line[cursor] == "\\":
                backslashes += 1
                cursor -= 1
            if backslashes % 2 == 0:
                comment_at = index
                break
        lines.append(line if comment_at is None else line[:comment_at])
    return "\n".join(lines)


def discover_expected_chapters(book_root: Path) -> list[tuple[str, str]]:
    """Derive printed chapter identities from the canonical book entrypoint."""

    main_path = book_root / "main.tex"
    try:
        text = _strip_latex_comments(main_path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ValueError(
            f"cannot read canonical book entrypoint {main_path}: {exc}"
        ) from exc
    chapters: list[tuple[str, str]] = []
    numbered_count = 0
    appendix_count = 0
    in_appendix = False
    for match in BOOK_STRUCTURE_RE.finditer(text):
        chapter = match.group("chapter")
        if chapter is None:
            in_appendix = True
            continue
        if in_appendix:
            appendix_count += 1
            if appendix_count > 26:
                raise ValueError("chapter coverage supports at most 26 appendices")
            printed = chr(ord("A") + appendix_count - 1)
        else:
            numbered_count += 1
            printed = str(numbered_count)
        chapters.append((printed, chapter.strip()))
    if not chapters:
        raise ValueError(f"no included chapters found in {main_path}")
    return chapters


def validate_printed_sequence(observed: list[tuple[object, object]]) -> list[str]:
    """Check internal ordering when the manuscript is absent from a release."""

    failures: list[str] = []
    numbered_count = 0
    appendix_count = 0
    in_appendix = False
    seen_chapters: set[str] = set()
    for printed, chapter in observed:
        if not isinstance(chapter, str) or not chapter:
            continue
        if chapter in seen_chapters:
            failures.append(f"{chapter}: chapter identity appears more than once")
        seen_chapters.add(chapter)
        if isinstance(printed, str) and printed.isdigit() and not in_appendix:
            numbered_count += 1
            expected = str(numbered_count)
        else:
            in_appendix = True
            appendix_count += 1
            expected = chr(ord("A") + appendix_count - 1)
        if printed != expected:
            failures.append(
                f"{chapter}: printed label {printed!r} should be {expected!r}"
            )
    return failures


def nonempty_strings(value: object) -> TypeGuard[list[str]]:
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(item, str) and item.strip() for item in value)
    )


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot load {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return value


def validate_artifact_path(code_root: Path, relative: str) -> str | None:
    candidate = Path(relative)
    if candidate.is_absolute() or ".." in candidate.parts:
        return f"artifact path must stay below code/: {relative}"
    resolved = (code_root / candidate).resolve()
    try:
        resolved.relative_to(code_root.resolve())
    except ValueError:
        return f"artifact path resolves outside code/: {relative}"
    if not resolved.exists():
        return f"artifact path does not exist: {relative}"
    return None


def validate_direct_companion(chapter: str, chapter_root: Path) -> list[str]:
    failures: list[str] = []
    readme_path = chapter_root / "README.md"
    if not readme_path.is_file():
        failures.append(f"{chapter}: direct companion requires README.md")
    if not list(chapter_root.glob("test_*.py")):
        failures.append(f"{chapter}: direct companion requires test_*.py")
    if not readme_path.is_file():
        return failures
    match = STALE_CHAPTER_NUMBER_RE.search(readme_path.read_text(encoding="utf-8"))
    if match:
        failures.append(
            f"{chapter}: README uses unstable printed label {match.group(0)!r}"
        )
    return failures


def validate_runnable_entry(
    entry: dict[str, Any], code_root: Path, readme_text: str
) -> list[str]:
    failures: list[str] = []
    chapter = entry["chapter"]
    path_value = entry.get("path")
    if not isinstance(path_value, str) or not path_value.strip():
        return [f"{chapter}: runnable status requires path"]
    path_failure = validate_artifact_path(code_root, path_value)
    if path_failure:
        failures.append(f"{chapter}: {path_failure}")
        return failures
    if not isinstance(entry.get("command"), str) or not entry["command"].strip():
        failures.append(f"{chapter}: runnable status requires command")
    if (
        not isinstance(entry.get("reader_link"), str)
        or not entry["reader_link"].strip()
    ):
        failures.append(f"{chapter}: runnable status requires reader_link")
    if f"`{path_value}/`" not in readme_text:
        failures.append(f"{chapter}: top-level README does not list `{path_value}/`")

    artifacts = entry.get("artifacts")
    if not nonempty_strings(artifacts):
        failures.append(f"{chapter}: runnable status requires artifact inventory")
        return failures
    for artifact in artifacts:
        failure = validate_artifact_path(code_root, str(Path(path_value) / artifact))
        if failure:
            failures.append(f"{chapter}: {failure}")

    if entry["status"] == "direct":
        failures.extend(validate_direct_companion(chapter, code_root / path_value))
    return failures


def validate_nonrunnable_entry(entry: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    chapter = entry["chapter"]
    if entry.get("path") is not None or entry.get("command") is not None:
        failures.append(
            f"{chapter}: non-runnable status must use null path and command"
        )
    if not isinstance(entry.get("rationale"), str) or not entry["rationale"].strip():
        failures.append(f"{chapter}: non-runnable status requires rationale")
    if entry["status"] == "planned" and entry.get("priority") not in {
        "P1",
        "P2",
        "P3",
    }:
        failures.append(f"{chapter}: planned status requires P1/P2/P3 priority")
    return failures


def _names_companion_path(text: str, path_value: str) -> bool:
    """Return whether manuscript text names a companion root or child artifact."""

    if f"code/{path_value}" in text:
        return True
    root = path_value.rstrip("/")
    for match in COMPANION_PATH_RE.finditer(text):
        candidate = match.group("path").rstrip("/")
        if candidate == root or candidate.startswith(f"{root}/"):
            return True
    return False


def validate_reader_link(entry: dict[str, Any], book_root: Path) -> list[str]:
    chapter = str(entry["chapter"])
    printed = str(entry["printed"])
    reader_link = str(entry["reader_link"])
    references = tuple(READER_SECTION_RE.finditer(reader_link))
    if not references:
        return [f"{chapter}: reader_link does not name a printed section"]
    failures: list[str] = []
    section_paths: list[Path] = []
    for reference in references:
        if reference.group("chapter") != printed:
            failures.append(
                f"{chapter}: reader_link {reader_link!r} names another chapter"
            )
            continue
        section = int(reference.group("section"))
        matches = sorted(
            (book_root / chapter / "sections").glob(f"{section:02d}_*.tex")
        )
        if len(matches) != 1:
            failures.append(
                f"{chapter}: reader_link section {printed}.{section} "
                f"resolved to {len(matches)} files"
            )
            continue
        section_paths.append(matches[0])

    path_value = entry.get("path")
    if isinstance(path_value, str) and section_paths:
        expected = f"code/{path_value}"
        if not any(
            _names_companion_path(path.read_text(encoding="utf-8"), path_value)
            for path in section_paths
        ):
            locations = ", ".join(
                str(path.relative_to(book_root)) for path in section_paths
            )
            failures.append(
                f"{chapter}: reader_link section(s) {locations} do not name {expected}"
            )
    return failures


def validate_entry(
    entry: dict[str, Any], code_root: Path, readme_text: str
) -> list[str]:
    failures: list[str] = []
    chapter = entry.get("chapter", "<missing chapter>")
    for key in ("printed", "chapter", "title", "status", "reader_link"):
        if not isinstance(entry.get(key), str) or not entry[key].strip():
            failures.append(f"{chapter}: missing nonempty {key}")
    if entry.get("status") not in ALLOWED_STATUSES:
        failures.append(f"{chapter}: invalid status {entry.get('status')!r}")
        return failures
    if not nonempty_strings(entry.get("concepts")):
        failures.append(f"{chapter}: concepts must be a nonempty string list")
    if not nonempty_strings(entry.get("limitations")):
        failures.append(f"{chapter}: limitations must be a nonempty string list")
    if entry["status"] in {"direct", "shared"}:
        failures.extend(validate_runnable_entry(entry, code_root, readme_text))
    else:
        failures.extend(validate_nonrunnable_entry(entry))
    return failures


def validate_selected_chapters(
    chapters: list[object], selected_chapters: set[str] | None
) -> list[str]:
    if selected_chapters is None:
        return []
    available = {
        entry.get("chapter")
        for entry in chapters
        if isinstance(entry, dict) and isinstance(entry.get("chapter"), str)
    }
    return [
        f"unknown chapter selection: {chapter}"
        for chapter in sorted(selected_chapters - available)
    ]


def validate_chapter_order(chapters: list[object], book_root: Path | None) -> list[str]:
    observed = [
        (entry.get("printed"), entry.get("chapter"))
        for entry in chapters
        if isinstance(entry, dict)
    ]
    if book_root is None:
        return validate_printed_sequence(observed)
    try:
        expected = discover_expected_chapters(book_root)
    except ValueError as exc:
        return [str(exc)]
    if observed != expected:
        return ["manifest chapter order or identity differs from book/main.tex"]
    return []


def validate_manifest(
    manifest: dict[str, Any],
    code_root: Path,
    book_root: Path | None = None,
    selected_chapters: set[str] | None = None,
) -> list[str]:
    failures: list[str] = []
    if manifest.get("version") != 1:
        failures.append("manifest version must be 1")
    if set(manifest.get("statuses", [])) != ALLOWED_STATUSES:
        failures.append("manifest statuses do not match the supported status set")
    chapters = manifest.get("chapters")
    if not isinstance(chapters, list):
        return failures + ["manifest chapters must be a list"]
    failures.extend(validate_selected_chapters(chapters, selected_chapters))
    failures.extend(validate_chapter_order(chapters, book_root))
    readme_path = code_root / "README.md"
    try:
        readme_text = readme_path.read_text(encoding="utf-8")
    except OSError as exc:
        return failures + [f"cannot read top-level companion README: {exc}"]
    for entry in chapters:
        if not isinstance(entry, dict):
            failures.append("manifest chapter entries must be objects")
            continue
        if (
            selected_chapters is not None
            and entry.get("chapter") not in selected_chapters
        ):
            continue
        failures.extend(validate_entry(entry, code_root, readme_text))
        if book_root is not None:
            failures.extend(validate_reader_link(entry, book_root))
    return failures


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    default_root = Path(__file__).resolve().parents[1]
    parser.add_argument("--code-root", type=Path, default=default_root)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--book-root", type=Path)
    parser.add_argument(
        "--chapter",
        action="append",
        default=[],
        help="validate only this chapter entry; repeat to select multiple chapters",
    )
    parser.add_argument("--run-commands", action="store_true")
    return parser


def resolve_book_root(args: argparse.Namespace, code_root: Path) -> Path | None:
    discovered = code_root.parent / "book"
    candidate = args.book_root or (discovered if discovered.is_dir() else None)
    if candidate is None:
        return None
    resolved = candidate.resolve()
    if not resolved.is_dir():
        raise ValueError(f"book root does not exist: {resolved}")
    return resolved


def print_failures(failures: list[str]) -> None:
    print("[FAIL] companion chapter coverage failed", file=sys.stderr)
    for failure in failures:
        print(f"  {failure}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(sys.argv[1:] if argv is None else argv)
    code_root = args.code_root.resolve()
    selected_chapters = set(args.chapter) or None
    manifest_path = args.manifest or code_root / "chapter_coverage.json"
    try:
        book_root = resolve_book_root(args, code_root)
        manifest = load_json(manifest_path)
    except ValueError as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1
    failures = validate_manifest(
        manifest, code_root, book_root, selected_chapters=selected_chapters
    )
    if not failures and args.run_commands:
        failures.extend(
            run_manifest_commands(
                manifest, code_root, selected_chapters=selected_chapters
            )
        )
    if failures:
        print_failures(failures)
        return 1
    print(
        "[OK] companion chapter coverage passed "
        f"({success_summary(manifest, ALLOWED_STATUSES, book_root, args.run_commands, selected_chapters)})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
