#!/usr/bin/env python3
# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: book/_maintenance/check_python_readability.py
"""Enforce readability budgets for maintenance Python files."""

from __future__ import annotations

import ast
from collections.abc import Callable
import importlib
from pathlib import Path
import re
import sys
from typing import TYPE_CHECKING, Protocol, cast


class ReadabilityBudgetView(Protocol):
    label: str
    file_lines: int
    function_lines: int
    branch_points: int
    nested_defs: int


BudgetFor = Callable[[str], ReadabilityBudgetView | None]
_POLICY_MODULE = importlib.import_module(
    f"{__package__}.python_readability_policy"
    if __package__
    else "python_readability_policy"
)
budget_for = cast(BudgetFor, _POLICY_MODULE.budget_for)
_MIRROR_MODULE = importlib.import_module(
    f"{__package__}.generated_python_mirrors"
    if __package__
    else "generated_python_mirrors"
)
canonical_mirror_path = _MIRROR_MODULE.canonical_mirror_path
canonical_mirror_source = _MIRROR_MODULE.canonical_mirror_source

if TYPE_CHECKING:
    from book._maintenance.python_readability_baseline import (
        EMPTY_BASELINE,
        ReadabilityBaseline,
    )
else:
    _BASELINE_MODULE = importlib.import_module(
        f"{__package__}.python_readability_baseline"
        if __package__
        else "python_readability_baseline"
    )
    ReadabilityBaseline = _BASELINE_MODULE.ReadabilityBaseline
    EMPTY_BASELINE = _BASELINE_MODULE.EMPTY_BASELINE


EXTRACTED_SOURCE_RE = re.compile(r"^# Extracted from (?P<source>.+?):[0-9]+$")
SOFT_FILE_LINE_RATIO = 0.9


BRANCH_NODE_TYPES = (
    ast.AsyncFor,
    ast.AsyncWith,
    ast.BoolOp,
    ast.For,
    ast.If,
    ast.IfExp,
    ast.Match,
    ast.Try,
    ast.While,
    ast.With,
)


def repo_relative(path: Path, repo_root: Path) -> str:
    try:
        logical_path = path.resolve().relative_to(repo_root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()
    companion_policy = repo_root / "scripts" / "python_readability_policy.py"
    companion_baseline = repo_root / "scripts" / "python-readability-baseline.json"
    if companion_policy.is_file() and companion_baseline.is_file():
        return f"code/{logical_path}"
    return logical_path


def logical_source(
    path: Path,
    source: str,
    repo_root: Path,
    canonicalize_public_mirrors: bool = False,
) -> str:
    mirror_path = canonical_mirror_path(source)
    source = canonical_mirror_source(source)
    first_line = source.splitlines()[0] if source else ""
    match = EXTRACTED_SOURCE_RE.match(first_line)
    if match is not None:
        return match.group("source")
    logical_path = repo_relative(path, repo_root)
    if canonicalize_public_mirrors:
        if mirror_path is None and logical_path.startswith("code/experiments/"):
            mirror_path = logical_path.removeprefix("code/")
        canonical_path = repo_root / mirror_path if mirror_path else None
        if (
            canonical_path is not None
            and canonical_path.is_file()
            and source == canonical_path.read_text(encoding="utf-8")
        ):
            return cast(str, mirror_path)
    return logical_path


def parent_map(tree: ast.AST) -> dict[ast.AST, ast.AST]:
    parents: dict[ast.AST, ast.AST] = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parents[child] = parent
    return parents


def is_nested_function(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> bool:
    parent = parents.get(node)
    while parent is not None:
        if isinstance(parent, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return True
        parent = parents.get(parent)
    return False


def qualified_function_name(
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    parents: dict[ast.AST, ast.AST],
) -> str:
    parts = [node.name]
    parent = parents.get(node)
    while parent is not None:
        if isinstance(parent, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            parts.append(parent.name)
        parent = parents.get(parent)
    return ".".join(reversed(parts))


class BranchPointCounter(ast.NodeVisitor):
    """Count branches in one function body without entering nested scopes."""

    def __init__(self) -> None:
        self.count = 0

    def generic_visit(self, node: ast.AST) -> None:
        if isinstance(node, BRANCH_NODE_TYPES):
            self.count += 1
        if isinstance(node, (ast.ExceptHandler, ast.match_case)):
            self.count += 1
        if isinstance(node, ast.comprehension):
            self.count += len(node.ifs)
        super().generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        del node

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        del node

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        del node

    def visit_Lambda(self, node: ast.Lambda) -> None:
        del node


def branch_point_count(node: ast.AST) -> int:
    counter = BranchPointCounter()
    for statement in getattr(node, "body", []):
        counter.visit(statement)
    return counter.count


def file_line_failures(
    logical_path: str,
    source: str,
    budget: ReadabilityBudgetView,
    baseline: ReadabilityBaseline,
) -> list[str]:
    file_lines = len(source.splitlines())
    has_ratchet = logical_path in baseline.file_lines
    file_limit = baseline.file_lines.get(logical_path, budget.file_lines)
    exceeds_limit = file_lines > file_limit if has_ratchet else file_lines >= file_limit
    if exceeds_limit:
        qualifier = "ratchet baseline" if has_ratchet else "exclusive limit"
        return [
            f"{logical_path}: file has {file_lines} lines; {qualifier} is "
            f"{file_limit} for {budget.label}"
        ]
    if has_ratchet and file_lines < file_limit:
        return [
            f"{logical_path}: file improved to {file_lines} lines below its ratchet "
            f"baseline of {file_limit}; update the baseline"
        ]
    return []


def file_line_warning(
    logical_path: str,
    source: str,
    budget: ReadabilityBudgetView,
    baseline: ReadabilityBaseline,
) -> str | None:
    """Warn when a touched debt-free module enters the final 10% of its budget."""

    if logical_path in baseline.file_lines:
        return None
    file_lines = len(source.splitlines())
    warning_at = int(budget.file_lines * SOFT_FILE_LINE_RATIO)
    if warning_at <= file_lines < budget.file_lines:
        return (
            f"{logical_path}: file has {file_lines} lines and is near the exclusive "
            f"limit of {budget.file_lines}; review module cohesion before adding more"
        )
    return None


def function_metric_failures(
    logical_path: str,
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    function_name: str,
    budget: ReadabilityBudgetView,
    baseline: ReadabilityBaseline,
) -> list[str]:
    failures: list[str] = []
    function_line_baselines = baseline.function_lines.get(logical_path, {})
    function_lines = (node.end_lineno or node.lineno) - node.lineno + 1
    function_limit = function_line_baselines.get(function_name, budget.function_lines)
    if function_lines > function_limit:
        qualifier = (
            "ratchet baseline" if function_name in function_line_baselines else "limit"
        )
        failures.append(
            f"{logical_path}:{node.lineno}: function {function_name} has "
            f"{function_lines} lines; {qualifier} is {function_limit} for {budget.label}"
        )
    elif function_name in function_line_baselines and function_lines < function_limit:
        failures.append(
            f"{logical_path}:{node.lineno}: function {function_name} improved to "
            f"{function_lines} lines below its ratchet baseline of {function_limit}; "
            "update the baseline"
        )

    branch_baselines = baseline.branch_points.get(logical_path, {})
    branch_points = branch_point_count(node)
    branch_limit = branch_baselines.get(function_name, budget.branch_points)
    if branch_points > branch_limit:
        qualifier = "ratchet baseline" if function_name in branch_baselines else "limit"
        failures.append(
            f"{logical_path}:{node.lineno}: function {function_name} has "
            f"{branch_points} branch point(s); {qualifier} is {branch_limit} "
            f"for {budget.label}"
        )
    elif function_name in branch_baselines and branch_points < branch_limit:
        failures.append(
            f"{logical_path}:{node.lineno}: function {function_name} improved to "
            f"{branch_points} branch point(s) below its ratchet baseline of "
            f"{branch_limit}; update the baseline"
        )
    return failures


def nested_definition_failures(
    logical_path: str,
    nested_defs: int,
    budget: ReadabilityBudgetView,
    baseline: ReadabilityBaseline,
) -> list[str]:
    nested_limit = baseline.nested_defs.get(logical_path, budget.nested_defs)
    if nested_defs > nested_limit:
        qualifier = (
            "ratchet baseline" if logical_path in baseline.nested_defs else "limit"
        )
        return [
            f"{logical_path}: has {nested_defs} nested function(s); {qualifier} is "
            f"{nested_limit} for {budget.label}"
        ]
    if logical_path in baseline.nested_defs and nested_defs < nested_limit:
        return [
            f"{logical_path}: improved to {nested_defs} nested function(s) below its "
            f"ratchet baseline of {nested_limit}; update the baseline"
        ]
    return []


def readability_failures(
    path: Path,
    repo_root: Path,
    baseline: ReadabilityBaseline = EMPTY_BASELINE,
    canonicalize_public_mirrors: bool = False,
) -> list[str]:
    raw_source = path.read_text(encoding="utf-8")
    source = canonical_mirror_source(raw_source)
    compile(source, str(path), "exec")
    logical_path = logical_source(
        path, raw_source, repo_root, canonicalize_public_mirrors
    )
    budget = budget_for(logical_path)
    if budget is None:
        return [f"{logical_path}: has no readability budget classification"]

    tree = ast.parse(source, filename=str(path))
    parents = parent_map(tree)
    failures = file_line_failures(logical_path, source, budget, baseline)
    nested_defs = 0
    seen_functions: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        function_name = qualified_function_name(node, parents)
        seen_functions.add(function_name)
        failures.extend(
            function_metric_failures(
                logical_path, node, function_name, budget, baseline
            )
        )
        if is_nested_function(node, parents):
            nested_defs += 1

    baseline_function_names = set(baseline.function_lines.get(logical_path, {}))
    baseline_function_names.update(baseline.branch_points.get(logical_path, {}))
    for missing_function in sorted(baseline_function_names - seen_functions):
        failures.append(
            f"{logical_path}: readability baseline names missing function "
            f"{missing_function}"
        )

    failures.extend(
        nested_definition_failures(logical_path, nested_defs, budget, baseline)
    )
    return failures


def distinct_input_files(
    files: list[Path], repo_root: Path, canonicalize_public_mirrors: bool
) -> list[Path]:
    """Deduplicate inputs that map to one canonical readability source."""

    cli_module = importlib.import_module(
        f"{__package__}.python_readability_cli"
        if __package__
        else "python_readability_cli"
    )
    return cast(
        list[Path],
        cli_module.distinct_input_files(
            files, repo_root, canonicalize_public_mirrors, logical_source
        ),
    )


def main(argv: list[str]) -> int:
    cli_module = importlib.import_module(
        f"{__package__}.python_readability_cli"
        if __package__
        else "python_readability_cli"
    )
    return cast(
        int,
        cli_module.main(argv, logical_source, readability_failures, file_line_warning),
    )


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
