# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: book/_maintenance/python_readability_cli.py
"""Command-line orchestration for the Python readability checker."""

from __future__ import annotations

import argparse
from collections.abc import Callable
import importlib
from pathlib import Path
import subprocess
import sys
from typing import TYPE_CHECKING, Protocol, cast


class ReadabilityBudgetView(Protocol):
    file_lines: int


if TYPE_CHECKING:
    from book._maintenance.python_readability_baseline import (
        ReadabilityBaseline,
        baseline_debt_ceiling_failures,
        baseline_retirement_failures_since,
        changed_paths_since,
        load_baseline,
    )
else:
    _BASELINE_MODULE = importlib.import_module(
        f"{__package__}.python_readability_baseline"
        if __package__
        else "python_readability_baseline"
    )
    ReadabilityBaseline = _BASELINE_MODULE.ReadabilityBaseline
    load_baseline = _BASELINE_MODULE.load_baseline
    baseline_debt_ceiling_failures = _BASELINE_MODULE.baseline_debt_ceiling_failures
    baseline_retirement_failures_since = (
        _BASELINE_MODULE.baseline_retirement_failures_since
    )
    changed_paths_since = _BASELINE_MODULE.changed_paths_since

_POLICY_MODULE = importlib.import_module(
    f"{__package__}.python_readability_policy"
    if __package__
    else "python_readability_policy"
)
budget_for = _POLICY_MODULE.budget_for
_MIRROR_MODULE = importlib.import_module(
    f"{__package__}.generated_python_mirrors"
    if __package__
    else "generated_python_mirrors"
)
canonical_mirror_source = _MIRROR_MODULE.canonical_mirror_source


LogicalSource = Callable[[Path, str, Path, bool], str]
ReadabilityFailures = Callable[[Path, Path, ReadabilityBaseline, bool], list[str]]
FileLineWarning = Callable[
    [str, str, ReadabilityBudgetView, ReadabilityBaseline], str | None
]
GENERATED_DIRECTORY_NAMES = frozenset({"results", "runs"})
ROOT_BASELINE_PATH = Path("book/_maintenance/python-readability-baseline.json")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=Path.cwd(),
        help="Repository root used to classify relative maintenance paths",
    )
    parser.add_argument(
        "--baseline",
        type=Path,
        default=Path(__file__).with_name("python-readability-baseline.json"),
        help="per-file no-growth baseline for legacy readability debt",
    )
    parser.add_argument(
        "--retirement-base",
        metavar="REVISION",
        help=(
            "Git revision used to reject debt swaps and require touched legacy "
            "files to lower at least one exemption"
        ),
    )
    parser.add_argument(
        "--warn-near-limit-base",
        metavar="REVISION",
        help="warn when files changed since this revision enter 90%% of their limit",
    )
    parser.add_argument(
        "paths",
        nargs="+",
        type=Path,
        help="Python files or directories (directories are searched recursively)",
    )
    return parser.parse_args(argv)


def uses_root_baseline(baseline_path: Path, repo_root: Path) -> bool:
    return baseline_path.resolve() == (repo_root / ROOT_BASELINE_PATH).resolve()


def input_files(paths: list[Path]) -> tuple[list[Path], list[str]]:
    """Expand input directories and report unusable paths without tracebacks."""

    files: list[Path] = []
    errors: list[str] = []
    for path in paths:
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            files.extend(
                candidate
                for candidate in path.rglob("*.py")
                if candidate.is_file()
                and GENERATED_DIRECTORY_NAMES.isdisjoint(
                    candidate.relative_to(path).parts
                )
            )
        elif path.exists():
            errors.append(f"input path is not a regular file or directory: {path}")
        else:
            errors.append(f"input path does not exist: {path}")
    return sorted(dict.fromkeys(files)), errors


def distinct_input_files(
    files: list[Path],
    repo_root: Path,
    canonicalize_public_mirrors: bool,
    logical_source: LogicalSource,
) -> list[Path]:
    """Deduplicate inputs that resolve to the same readability-policy source."""

    seen_logical_paths: set[str] = set()
    distinct: list[Path] = []
    for path in files:
        source = path.read_text(encoding="utf-8")
        logical_path = logical_source(
            path, source, repo_root, canonicalize_public_mirrors
        )
        if logical_path in seen_logical_paths:
            continue
        seen_logical_paths.add(logical_path)
        distinct.append(path)
    return distinct


def baseline_paths(baseline: ReadabilityBaseline) -> set[str]:
    paths = set(baseline.file_lines)
    paths.update(baseline.function_lines)
    paths.update(baseline.branch_points)
    paths.update(baseline.nested_defs)
    return paths


def baseline_path_failures(
    baseline: ReadabilityBaseline,
    repo_root: Path,
    selected_logical_paths: set[str],
) -> list[str]:
    failures: list[str] = []
    for logical_path in sorted(baseline_paths(baseline)):
        if logical_path in selected_logical_paths:
            continue
        if not (repo_root / logical_path).is_file():
            failures.append(f"{logical_path}: readability baseline path does not exist")
        elif budget_for(logical_path) is None:
            failures.append(
                f"{logical_path}: readability baseline path has no budget classification"
            )
    return failures


def selected_paths(
    files: list[Path],
    repo_root: Path,
    canonicalize_public_mirrors: bool,
    logical_source: LogicalSource,
) -> set[str]:
    return {
        logical_source(
            path,
            path.read_text(encoding="utf-8"),
            repo_root,
            canonicalize_public_mirrors,
        )
        for path in files
    }


def revision_paths(repo_root: Path, revision: str | None, label: str) -> set[str]:
    if not revision:
        return set()
    try:
        return cast(set[str], changed_paths_since(repo_root, revision))
    except ValueError as exc:
        raise ValueError(f"invalid Python readability {label} base: {exc}") from exc


def previous_file_line_count(
    repo_root: Path, revision: str | None, logical_path: str
) -> int | None:
    """Read one Python module's line count at a validated Git comparison base."""

    if revision is None or not logical_path.endswith(".py"):
        return None
    result = subprocess.run(
        ["git", "-C", str(repo_root), "show", f"{revision}:{logical_path}"],
        check=False,
        capture_output=True,
    )
    if result.returncode != 0:
        return None
    try:
        return len(result.stdout.decode("utf-8").splitlines())
    except UnicodeDecodeError as exc:
        raise ValueError(
            f"{logical_path}: source at readability warning base must be UTF-8"
        ) from exc


def near_limit_growth_failure(
    logical_path: str,
    source: str,
    budget: ReadabilityBudgetView,
    previous_lines: int | None,
) -> str | None:
    """Reject new or growing modules in the final ten percent of file headroom."""

    current_lines = len(source.splitlines())
    warning_at = int(budget.file_lines * 0.9)
    if current_lines < warning_at:
        return None
    if previous_lines is None:
        return (
            f"{logical_path}: new module has {current_lines} lines in the final 10% "
            f"of its {budget.file_lines}-line budget; split it before adding it"
        )
    if current_lines > previous_lines:
        return (
            f"{logical_path}: near-limit module grew from {previous_lines} to "
            f"{current_lines} lines; reduce or preserve its existing size"
        )
    return None


def retirement_failures(
    baseline: ReadabilityBaseline,
    baseline_path: Path,
    repo_root: Path,
    revision: str | None,
    selected: set[str],
) -> list[str]:
    if not revision:
        return []
    try:
        return baseline_retirement_failures_since(
            baseline, baseline_path, repo_root, revision, selected
        )
    except ValueError as exc:
        raise ValueError(f"invalid Python readability retirement base: {exc}") from exc


def evaluate_files(
    files: list[Path],
    repo_root: Path,
    baseline: ReadabilityBaseline,
    canonicalize_public_mirrors: bool,
    warning_paths: set[str],
    warning_revision: str | None,
    logical_source: LogicalSource,
    readability_failures: ReadabilityFailures,
    file_line_warning: FileLineWarning,
) -> tuple[list[str], list[str]]:
    failures: list[str] = []
    warnings: list[str] = []
    for path in files:
        raw_source = path.read_text(encoding="utf-8")
        logical_path = logical_source(
            path, raw_source, repo_root, canonicalize_public_mirrors
        )
        failures.extend(
            readability_failures(path, repo_root, baseline, canonicalize_public_mirrors)
        )
        budget = budget_for(logical_path)
        if logical_path not in warning_paths or budget is None:
            continue
        warning = file_line_warning(
            logical_path,
            canonical_mirror_source(raw_source),
            budget,
            baseline,
        )
        if warning is not None:
            canonical_source = canonical_mirror_source(raw_source)
            growth_failure = near_limit_growth_failure(
                logical_path,
                canonical_source,
                budget,
                previous_file_line_count(repo_root, warning_revision, logical_path),
            )
            if growth_failure is not None:
                failures.append(growth_failure)
            else:
                warnings.append(warning)
    return failures, warnings


def report_failures(failures: list[str], warnings: list[str]) -> int:
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if not failures:
        return 0
    print("error: maintenance Python readability budget failed", file=sys.stderr)
    for failure in failures:
        print(f"  - {failure}", file=sys.stderr)
    return 1


def main(
    argv: list[str],
    logical_source: LogicalSource,
    readability_failures: ReadabilityFailures,
    file_line_warning: FileLineWarning,
) -> int:
    args = parse_args(argv)
    try:
        baseline = load_baseline(args.baseline)
    except (OSError, ValueError) as exc:
        print(f"error: invalid Python readability baseline: {exc}", file=sys.stderr)
        return 2
    files, input_errors = input_files(args.paths)
    if input_errors or not files:
        errors = input_errors or ["no Python files found in input paths"]
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 2
    canonicalize = uses_root_baseline(args.baseline, args.repo_root)
    files = distinct_input_files(files, args.repo_root, canonicalize, logical_source)
    selected = selected_paths(files, args.repo_root, canonicalize, logical_source)
    try:
        warning_paths = revision_paths(
            args.repo_root, args.warn_near_limit_base, "warning"
        )
        failures = baseline_debt_ceiling_failures(baseline)
        failures.extend(
            retirement_failures(
                baseline,
                args.baseline,
                args.repo_root,
                args.retirement_base,
                selected,
            )
        )
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    failures.extend(baseline_path_failures(baseline, args.repo_root, selected))
    file_failures, warnings = evaluate_files(
        files,
        args.repo_root,
        baseline,
        canonicalize,
        warning_paths,
        args.warn_near_limit_base,
        logical_source,
        readability_failures,
        file_line_warning,
    )
    failures.extend(file_failures)
    return report_failures(failures, warnings)
