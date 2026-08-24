#!/usr/bin/env python3
"""Regression checks for companion chapter coverage validation."""

from __future__ import annotations

from pathlib import Path
import tempfile

from check_chapter_coverage import (
    discover_expected_chapters,
    run_manifest_commands,
    validate_manifest,
    validate_printed_sequence,
    validate_reader_link,
)


def check_book_chapter_discovery(root: Path) -> None:
    root.mkdir(parents=True)
    (root / "main.tex").write_text(
        """% \\deepseeksetupincludedchapter{chapter_ignored}
\\chapter{One}
\\deepseeksetupincludedchapter{chapter_one}
\\chapter{Two}
\\deepseeksetupincludedchapter{chapter_two} % retained comment
\\appendix
\\chapter{Appendix}
\\deepseeksetupincludedchapter{chapter_appendix}
""",
        encoding="utf-8",
    )
    assert discover_expected_chapters(root) == [
        ("1", "chapter_one"),
        ("2", "chapter_two"),
        ("A", "chapter_appendix"),
    ]
    assert (
        validate_printed_sequence(
            [("1", "chapter_one"), ("2", "chapter_two"), ("A", "chapter_appendix")]
        )
        == []
    )
    failures = validate_printed_sequence(
        [("1", "chapter_one"), ("3", "chapter_two"), ("A", "chapter_appendix")]
    )
    assert len(failures) == 1 and "should be '2'" in failures[0]


def check_reader_link_validation(root: Path) -> None:
    section_root = root / "chapter_demo" / "sections"
    section_root.mkdir(parents=True)
    section = section_root / "03_demo.tex"
    section.write_text(
        "Run \\path{code/chapter_demo/} for the fixed record.\n",
        encoding="utf-8",
    )
    entry = {
        "chapter": "chapter_demo",
        "printed": "7",
        "reader_link": "7.3 exercise 1",
        "path": "chapter_demo",
    }
    assert validate_reader_link(entry, root) == []

    section.write_text(
        "Run \\deepseekcompanionpath{chapter_demo/} for the fixed record.\n",
        encoding="utf-8",
    )
    assert validate_reader_link(entry, root) == []

    section.write_text(
        "Inspect \\deepseekcompanionpath{chapter_demo/checkpoint.py}.\n",
        encoding="utf-8",
    )
    assert validate_reader_link(entry, root) == []

    section.write_text(
        "Do not confuse \\deepseekcompanionpath{chapter_demo_extra/}.\n",
        encoding="utf-8",
    )
    failures = validate_reader_link(entry, root)
    assert len(failures) == 1 and "do not name" in failures[0]

    section.write_text("No companion path here.\n", encoding="utf-8")
    failures = validate_reader_link(entry, root)
    assert len(failures) == 1 and "do not name" in failures[0]

    wrong_chapter = dict(entry, reader_link="8.3")
    failures = validate_reader_link(wrong_chapter, root)
    assert any("another chapter" in failure for failure in failures)


def check_command_runner(root: Path) -> None:
    root.mkdir(parents=True)
    valid = {
        "chapters": [
            {
                "chapter": "chapter_demo",
                "command": "python3 -c 'print(\"[OK] fixture command\")'",
            }
        ]
    }
    assert run_manifest_commands(valid, root) == []

    unsafe = {"chapters": [{"chapter": "chapter_other", "command": "echo bypass"}]}
    failures = run_manifest_commands(unsafe, root)
    assert len(failures) == 1 and "python3 entry point" in failures[0]
    mixed = {"chapters": valid["chapters"] + unsafe["chapters"]}
    assert run_manifest_commands(mixed, root, {"chapter_demo"}) == []


def check_chapter_selection(root: Path) -> None:
    root.mkdir(parents=True)
    (root / "README.md").write_text("# Companion\n", encoding="utf-8")
    manifest = {
        "version": 1,
        "statuses": sorted({"direct", "shared", "intentional-none", "planned"}),
        "chapters": [
            {
                "printed": "1",
                "chapter": "chapter_good",
                "title": "Good",
                "status": "intentional-none",
                "reader_link": "1.1",
                "concepts": ["selection"],
                "limitations": ["fixture"],
                "path": None,
                "command": None,
                "rationale": "No runnable artifact is needed.",
            },
            {
                "printed": "2",
                "chapter": "chapter_bad",
                "title": "Bad",
                "status": "intentional-none",
                "reader_link": "2.1",
                "concepts": [],
                "limitations": ["fixture"],
                "path": None,
                "command": None,
                "rationale": "No runnable artifact is needed.",
            },
        ],
    }
    failures = validate_manifest(manifest, root)
    assert any("chapter_bad: concepts" in failure for failure in failures)
    assert validate_manifest(manifest, root, selected_chapters={"chapter_good"}) == []
    failures = validate_manifest(manifest, root, selected_chapters={"chapter_missing"})
    assert failures == ["unknown chapter selection: chapter_missing"]


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        check_book_chapter_discovery(root / "discovery-book")
        check_reader_link_validation(root / "book")
        check_command_runner(root / "code")
        check_chapter_selection(root / "selection-code")
    print("[OK] companion chapter coverage checker self-test passed")


if __name__ == "__main__":
    main()
