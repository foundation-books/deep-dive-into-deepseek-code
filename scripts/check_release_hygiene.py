#!/usr/bin/env python3
"""Check public companion-code release hygiene."""

from __future__ import annotations

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".pytest_cache", ".venv", "__pycache__", "runs", "venv"}
TEXT_SUFFIXES = {
    ".csv",
    ".json",
    ".md",
    ".patch",
    ".py",
    ".sh",
    ".toml",
    ".txt",
    ".yaml",
    ".yml",
}
REQUIRED_FILES = (
    ".gitignore",
    "README.md",
    "LICENSE",
    "NOTICE.md",
    "Makefile",
    "pyproject.toml",
    "scripts/check_python_readability.py",
    "scripts/generated_python_mirrors.py",
    "scripts/python_readability_policy.py",
    "scripts/check_notebooks.py",
    "scripts/check_release_hygiene.py",
    "scripts/check_release_hygiene_self_test.py",
    "experiments/README.md",
    "experiments/__init__.py",
    "experiments/check_harnesses.py",
    "experiments/devices.example.json",
    "experiments/experiment_common.py",
    "experiments/volume_i_thor/RESULT_COVERAGE.md",
)
ALLOWED_PUBLIC_FILE_NAMES = {".env.example"}
FORBIDDEN_PUBLIC_FILE_NAMES = {".env"}
FORBIDDEN_PUBLIC_FILE_PREFIXES = (".env.",)
FORBIDDEN_PUBLIC_FILE_SUFFIXES = {".key", ".pem", ".sqlite", ".db"}
LOCAL_PATH_PATTERNS = (
    "/" + "Users/",
    "/" + "private/",
    r"C:\\" + "Users" + r"\\",
    "/" + r"home/[A-Za-z0-9._-]+/",
)
LOCAL_PATH_RE = re.compile("(?:" + "|".join(LOCAL_PATH_PATTERNS) + ")")
SECRET_ASSIGNMENT_RE = re.compile(
    r"""
    \b
    (?:
        HF_TOKEN
        | HUGGING_FACE_HUB_TOKEN
        | HUGGINGFACE_TOKEN
        | OPENAI_API_KEY
        | ANTHROPIC_API_KEY
        | WANDB_API_KEY
        | AWS_ACCESS_KEY_ID
        | AWS_SECRET_ACCESS_KEY
        | GITHUB_TOKEN
        | GITLAB_TOKEN
        | [A-Z0-9_]*(?:API_KEY|ACCESS_TOKEN|AUTH_TOKEN|SECRET_KEY|SECRET_TOKEN)
    )
    \b
    \s*(?:=|:)\s*
    (?!
        ["']?
        (?:
            <[^>]+>
            | your[-_a-z0-9]*
            | example
            | placeholder
            | dummy
            | redacted
            | secret
            | xxxx+
        )
        ["']?
        (?:[,#}\s]|$)
    )
    ["']?[A-Za-z0-9_./+=:@-]{8,}
    """,
    re.IGNORECASE | re.VERBOSE,
)
SAFE_SECRET_ENV_READ_RE = re.compile(
    r"""["']?(?:os\.(?:environ|getenv)\b|getenv\b)""",
    re.IGNORECASE,
)
SECRET_LITERAL_RE = re.compile(
    r"""
    -----BEGIN[ ](?:RSA[ ]|OPENSSH[ ]|EC[ ])?PRIVATE[ ]KEY-----
    | \bsk-[A-Za-z0-9_-]{20,}
    | \bgh[pousr]_[A-Za-z0-9_]{20,}
    | \bxox[baprs]-[A-Za-z0-9-]{20,}
    """,
    re.IGNORECASE | re.VERBOSE,
)
PLACEHOLDER_RE = re.compile(r"\b(?:to be announced|coming soon|TBD)\b", re.IGNORECASE)
README_ASSET_RE = re.compile(r"""(?:src|href)=["']([^"']+)["']""")
SHELL_OUT_RE = re.compile(r"^\s*![^#\n]*(?:python|pytest|pip|bash|sh)\b", re.MULTILINE)


@dataclass(frozen=True)
class Violation:
    path: Path
    line: int
    message: str


def display(path: Path) -> str:
    try:
        return str(path.relative_to(CODE_ROOT))
    except ValueError:
        return str(path)


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def git_public_files() -> list[Path] | None:
    try:
        output = subprocess.check_output(
            [
                "git",
                "ls-files",
                "--cached",
                "--others",
                "--exclude-standard",
                "--",
                ".",
            ],
            cwd=CODE_ROOT,
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return sorted(
        CODE_ROOT / line for line in output.splitlines() if (CODE_ROOT / line).is_file()
    )


def walked_public_files() -> list[Path]:
    files: list[Path] = []
    for path in CODE_ROOT.rglob("*"):
        rel_parts = path.relative_to(CODE_ROOT).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if path.is_file():
            files.append(path)
    return sorted(files)


def public_files() -> list[Path]:
    return git_public_files() or walked_public_files()


def audit_required_files() -> list[Violation]:
    violations: list[Violation] = []
    for rel_path in REQUIRED_FILES:
        path = CODE_ROOT / rel_path
        if not path.is_file():
            violations.append(Violation(path, 1, "required release file is missing"))
    return violations


def audit_forbidden_public_files(files: list[Path]) -> list[Violation]:
    violations: list[Violation] = []
    for path in files:
        name = path.name
        if name in ALLOWED_PUBLIC_FILE_NAMES:
            continue
        if (
            name in FORBIDDEN_PUBLIC_FILE_NAMES
            or name.startswith(FORBIDDEN_PUBLIC_FILE_PREFIXES)
            or path.suffix.lower() in FORBIDDEN_PUBLIC_FILE_SUFFIXES
        ):
            violations.append(Violation(path, 1, "forbidden local/private file"))
    return violations


def chapter_homework_dirs(files: list[Path]) -> dict[Path, list[Path]]:
    dirs: dict[Path, list[Path]] = {}
    for path in files:
        try:
            rel_path = path.relative_to(CODE_ROOT)
        except ValueError:
            continue
        if len(rel_path.parts) < 2 or not rel_path.parts[0].startswith("chapter_"):
            continue
        chapter_dir = CODE_ROOT / rel_path.parts[0]
        dirs.setdefault(chapter_dir, []).append(path)
    return dirs


def audit_chapter_homework_triplets(files: list[Path]) -> list[Violation]:
    violations: list[Violation] = []
    for chapter_dir, chapter_files in chapter_homework_dirs(files).items():
        direct_names = {
            path.name for path in chapter_files if path.parent == chapter_dir
        }
        python_names = {name for name in direct_names if name.endswith(".py")}
        starter_stems = {
            name.removesuffix("_starter.py")
            for name in python_names
            if name.endswith("_starter.py")
        }
        solution_stems = {
            name.removesuffix("_solution.py")
            for name in python_names
            if name.endswith("_solution.py")
        }
        if not starter_stems and not solution_stems:
            continue

        violations.extend(
            Violation(
                chapter_dir / f"{stem}_solution.py",
                1,
                "chapter homework starter missing paired solution",
            )
            for stem in sorted(starter_stems - solution_stems)
        )
        violations.extend(
            Violation(
                chapter_dir / f"{stem}_starter.py",
                1,
                "chapter homework solution missing paired starter",
            )
            for stem in sorted(solution_stems - starter_stems)
        )

        if "README.md" not in direct_names:
            violations.append(
                Violation(
                    chapter_dir / "README.md",
                    1,
                    "chapter homework triplet needs README.md",
                )
            )
        has_test = any(
            name.startswith("test_") and name.endswith(".py") for name in direct_names
        )
        if not has_test:
            violations.append(
                Violation(
                    chapter_dir / "test_*.py",
                    1,
                    "chapter homework triplet needs at least one test_*.py",
                )
            )
    return violations


def source_from_notebook_cell(cell: dict[str, object]) -> str:
    source = cell.get("source", [])
    if isinstance(source, list):
        return "".join(str(part) for part in source)
    if isinstance(source, str):
        return source
    return ""


def notebook_text(notebook: dict[str, object]) -> str:
    chunks: list[str] = []
    cells = notebook.get("cells", [])
    if isinstance(cells, list):
        chunks.extend(
            source_from_notebook_cell(cell) for cell in cells if isinstance(cell, dict)
        )
    return "\n".join(chunks)


def audit_notebook(path: Path) -> list[Violation]:
    try:
        raw_text = path.read_text(encoding="utf-8")
        notebook = json.loads(raw_text)
    except json.JSONDecodeError as exc:
        return [Violation(path, exc.lineno, "notebook is not valid JSON")]

    violations = audit_text(path, raw_text)
    cells = notebook.get("cells", [])
    if not isinstance(cells, list):
        return violations + [Violation(path, 1, "notebook has no cells list")]

    for index, cell in enumerate(cells, 1):
        if not isinstance(cell, dict) or cell.get("cell_type") != "code":
            continue
        if cell.get("outputs", []):
            violations.append(Violation(path, index, "notebook code cell has outputs"))
        if cell.get("execution_count") is not None:
            violations.append(
                Violation(path, index, "notebook code cell has execution_count")
            )

    text = notebook_text(notebook)
    violations.extend(
        Violation(path, line_number(text, match.start()), "notebook uses shell-out")
        for match in SHELL_OUT_RE.finditer(text)
    )
    return violations


def audit_readme_links(path: Path, text: str) -> list[Violation]:
    violations: list[Violation] = []
    if path != CODE_ROOT / "README.md":
        return violations
    for match in README_ASSET_RE.finditer(text):
        target = match.group(1)
        if "://" in target or target.startswith("#"):
            continue
        if not (path.parent / target).is_file():
            violations.append(
                Violation(path, line_number(text, match.start()), f"missing {target}")
            )
    return violations


def audit_text_file_shape(path: Path, text: str) -> list[Violation]:
    if text.endswith("\n\n"):
        return [
            Violation(
                path,
                max(1, text.count("\n")),
                "tracked companion text file has a blank line at EOF",
            )
        ]
    return []


def audit_text(path: Path, text: str) -> list[Violation]:
    violations: list[Violation] = []
    checks = (
        (LOCAL_PATH_RE, "tracked companion file leaks a local absolute path"),
        (SECRET_LITERAL_RE, "tracked companion file contains a secret-like literal"),
    )
    for pattern, message in checks:
        violations.extend(
            Violation(path, line_number(text, match.start()), message)
            for match in pattern.finditer(text)
        )
    for match in SECRET_ASSIGNMENT_RE.finditer(text):
        value = re.split(r"\s*(?:=|:)\s*", match.group(0), maxsplit=1)[-1].strip()
        if SAFE_SECRET_ENV_READ_RE.match(value):
            continue
        violations.append(
            Violation(
                path,
                line_number(text, match.start()),
                "tracked companion file appears to assign a secret",
            )
        )

    if path.name.lower() == "readme.md":
        violations.extend(
            Violation(path, line_number(text, match.start()), "README placeholder")
            for match in PLACEHOLDER_RE.finditer(text)
        )
    violations.extend(audit_readme_links(path, text))
    return violations


def audit_file(path: Path) -> list[Violation]:
    if path.suffix.lower() == ".ipynb":
        return audit_notebook(path)
    if path.suffix.lower() not in TEXT_SUFFIXES and path.name != ".gitignore":
        return []
    text = path.read_text(encoding="utf-8")
    violations = audit_text(path, text)
    violations.extend(audit_text_file_shape(path, text))
    return violations


def main() -> int:
    files = public_files()
    violations = audit_required_files()
    violations.extend(audit_forbidden_public_files(files))
    violations.extend(audit_chapter_homework_triplets(files))
    for path in files:
        violations.extend(audit_file(path))

    if violations:
        print(f"[FAIL] release hygiene found {len(violations)} issue(s)")
        for violation in violations:
            print(f"  {display(violation.path)}:{violation.line}: {violation.message}")
        return 1

    print(f"[OK] release hygiene passed ({len(files)} file(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
