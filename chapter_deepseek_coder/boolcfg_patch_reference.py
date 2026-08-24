#!/usr/bin/env python3
"""Fixture-only patch reconstruction and restricted boolcfg checker."""

from __future__ import annotations

import ast
from collections.abc import Mapping, Sequence
import json
from pathlib import Path
from typing import cast


class BoolValueError(ValueError):
    """Public fixture error used by the reconstructed parser."""


ALLOWED_AST_TYPES = (
    ast.Module,
    ast.FunctionDef,
    ast.arguments,
    ast.arg,
    ast.Assign,
    ast.Name,
    ast.Call,
    ast.Attribute,
    ast.If,
    ast.Compare,
    ast.Constant,
    ast.Return,
    ast.Raise,
    ast.Load,
    ast.Store,
    ast.Eq,
)


def apply_scoped_replacement(
    files: Mapping[str, str], patch: Mapping[str, object], allowed_paths: set[str]
) -> dict[str, str]:
    """Apply one exact replacement to an in-memory repository state."""

    path = patch.get("path")
    old = patch.get("old")
    new = patch.get("new")
    if (
        not isinstance(path, str)
        or not isinstance(old, str)
        or not isinstance(new, str)
    ):
        raise ValueError("patch path, old, and new fields must be strings")
    if path not in allowed_paths:
        raise ValueError("forbidden-path edit")
    if path not in files:
        raise ValueError("patch target is absent")
    if not old or files[path].count(old) != 1:
        raise ValueError("unapplied replacement: old fragment is not unique")
    if not new:
        raise ValueError("replacement source must be nonempty")
    candidate = dict(files)
    candidate[path] = files[path].replace(old, new, 1)
    return candidate


def validate_restricted_bool_parser(source: str) -> ast.Module:
    """Accept only the tiny syntax surface needed by the authored fixture."""

    tree = ast.parse(source)
    if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
        raise ValueError("source must define exactly one function")
    function = tree.body[0]
    if (
        function.name != "parse_bool"
        or len(function.args.args) != 1
        or function.args.args[0].arg != "text"
    ):
        raise ValueError("source must define parse_bool(text)")
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_AST_TYPES):
            raise ValueError(f"unsafe syntax: {type(node).__name__}")
        if isinstance(node, ast.Attribute) and node.attr not in {"strip", "casefold"}:
            raise ValueError(f"unsafe attribute: {node.attr}")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id != "BoolValueError":
                raise ValueError(f"unsafe call: {node.func.id}")
    return tree


def _eval_text_expression(node: ast.expr, values: Mapping[str, str]) -> str:
    """Evaluate the allowlisted string-expression subset."""

    if isinstance(node, ast.Name) and node.id in values:
        return values[node.id]
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in {"strip", "casefold"}
        and not node.args
        and not node.keywords
    ):
        value = _eval_text_expression(node.func.value, values)
        return value.strip() if node.func.attr == "strip" else value.casefold()
    raise ValueError("unsupported text expression")


def _matching_condition(node: ast.expr, values: Mapping[str, str]) -> bool:
    """Evaluate one allowlisted equality against a string constant."""

    if (
        not isinstance(node, ast.Compare)
        or len(node.ops) != 1
        or not isinstance(node.ops[0], ast.Eq)
        or len(node.comparators) != 1
        or not isinstance(node.comparators[0], ast.Constant)
        or not isinstance(node.comparators[0].value, str)
    ):
        raise ValueError("condition must compare text with one string constant")
    return _eval_text_expression(node.left, values) == node.comparators[0].value


def _returned_boolean(statements: Sequence[ast.stmt]) -> bool:
    """Read the sole boolean return from a matching branch."""

    if (
        len(statements) != 1
        or not isinstance(statements[0], ast.Return)
        or not isinstance(statements[0].value, ast.Constant)
        or not isinstance(statements[0].value.value, bool)
    ):
        raise ValueError("matching branches must return one boolean constant")
    return statements[0].value.value


def _interpret_bool_parser(tree: ast.Module, text: str) -> bool:
    """Interpret the fixture grammar without compiling candidate source."""

    function = cast(ast.FunctionDef, tree.body[0])
    values = {"text": text}
    for statement in function.body:
        if isinstance(statement, ast.Assign):
            if len(statement.targets) != 1 or not isinstance(
                statement.targets[0], ast.Name
            ):
                raise ValueError("assignments require one local name")
            values[statement.targets[0].id] = _eval_text_expression(
                statement.value, values
            )
        elif isinstance(statement, ast.If):
            if statement.orelse:
                raise ValueError("fixture conditions cannot have else branches")
            if _matching_condition(statement.test, values):
                return _returned_boolean(statement.body)
        elif isinstance(statement, ast.Raise):
            if (
                not isinstance(statement.exc, ast.Call)
                or not isinstance(statement.exc.func, ast.Name)
                or statement.exc.func.id != "BoolValueError"
                or len(statement.exc.args) != 1
                or statement.exc.keywords
            ):
                raise ValueError("terminal raise must construct BoolValueError")
            raise BoolValueError(_eval_text_expression(statement.exc.args[0], values))
        else:
            raise ValueError("unsupported parser statement")
    raise ValueError("parser must end in a result or BoolValueError")


def run_behavior_cases(
    source: str, cases: Sequence[Mapping[str, object]]
) -> list[dict[str, object]]:
    """Run fixed cases only after the restricted AST policy accepts source."""

    tree = validate_restricted_bool_parser(source)
    results: list[dict[str, object]] = []
    for case in cases:
        text = case.get("input")
        if not isinstance(text, str):
            raise ValueError("behavior case input must be a string")
        expected_error = case.get("expected_error")
        try:
            observed: object = _interpret_bool_parser(tree, text)
            error_name: str | None = None
        except BoolValueError as exc:
            observed = None
            error_name = type(exc).__name__
        if expected_error is not None:
            passed = expected_error == error_name
        else:
            passed = error_name is None and observed == case.get("expected")
        results.append(
            {
                "input": text,
                "observed": observed,
                "error": error_name,
                "passed": passed,
            }
        )
    return results


def evaluate_patch(case: Mapping[str, object]) -> dict[str, object]:
    """Return the first failed patch stage or the accepted fixture record."""

    files = case.get("files")
    patch = case.get("patch")
    allowed = case.get("allowed_paths")
    cases = case.get("cases")
    if not isinstance(files, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in files.items()
    ):
        raise ValueError("files must map paths to source strings")
    typed_files = cast(dict[str, str], files)
    if (
        not isinstance(patch, dict)
        or not isinstance(allowed, list)
        or not isinstance(cases, list)
    ):
        raise ValueError("case requires patch, allowed_paths, and cases")
    if not all(isinstance(path, str) for path in allowed):
        raise ValueError("allowed_paths must contain strings")
    path = patch.get("path")
    try:
        candidate = apply_scoped_replacement(typed_files, patch, set(allowed))
    except ValueError as exc:
        message = str(exc)
        status = "forbidden-path" if "forbidden-path" in message else "unapplied"
        return {"status": status, "detail": message}
    if not isinstance(path, str):
        raise ValueError("patch path must be a string")
    try:
        results = run_behavior_cases(candidate[path], cases)
    except SyntaxError as exc:
        return {"status": "syntax-error", "detail": str(exc)}
    except ValueError as exc:
        return {"status": "unsafe-source", "detail": str(exc)}
    return {
        "status": "accepted"
        if all(row["passed"] for row in results)
        else "failed-tests",
        "path": path,
        "behavior": results,
        "files_changed": [path],
        "execution_boundary": "restricted authored fixture, not an OS sandbox",
    }


def load_case(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("case fixture must contain an object")
    return value
