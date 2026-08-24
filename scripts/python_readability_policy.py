# @generated via scripts/public-source-mirrors.json; do not edit directly.
# Canonical source: book/_maintenance/python_readability_policy.py
"""Path classifications and budgets for Python readability checks."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath


@dataclass(frozen=True)
class ReadabilityBudget:
    label: str
    file_lines: int
    function_lines: int
    branch_points: int
    nested_defs: int


PRODUCTION_LIMITS = (500, 80, 15, 4)
TEST_LIMITS = (600, 100, 16, 16)


def production_budget(label: str) -> ReadabilityBudget:
    return ReadabilityBudget(label, *PRODUCTION_LIMITS)


BOOK_MAINTENANCE_BUDGET = production_budget("book maintenance Python")
SCRIPT_BUDGET = production_budget("script Python")
TEST_MODULE_BUDGET = ReadabilityBudget("test module Python", *TEST_LIMITS)
EMBEDDED_SCRIPT_BUDGET = production_budget("embedded script Python")
EMBEDDED_EXPERIMENT_BUDGET = production_budget("embedded experiment Python")
EXPERIMENT_BUDGET = production_budget("experiment Python")
COMPANION_CODE_BUDGET = production_budget("companion code Python")
COVER_BUDGET = production_budget("cover Python")
FIGURE_GENERATOR_BUDGET = production_budget("chapter figure-generator Python")
SKILL_BUDGET = production_budget("repo-local skill Python")

PREFIX_BUDGETS = (
    ("book/_maintenance/", BOOK_MAINTENANCE_BUDGET, None),
    ("scripts/", SCRIPT_BUDGET, EMBEDDED_SCRIPT_BUDGET),
    ("experiments/", EXPERIMENT_BUDGET, EMBEDDED_EXPERIMENT_BUDGET),
    ("code/", COMPANION_CODE_BUDGET, None),
    ("book/cover/", COVER_BUDGET, None),
    (".agents/skills/", SKILL_BUDGET, None),
)


def is_test_module(logical_path: str) -> bool:
    filename = PurePosixPath(logical_path).name
    return logical_path.endswith(".py") and filename.startswith(("test_", "test-"))


def budget_for(logical_path: str) -> ReadabilityBudget | None:
    if is_test_module(logical_path):
        return TEST_MODULE_BUDGET
    for prefix, python_budget, embedded_budget in PREFIX_BUDGETS:
        if not logical_path.startswith(prefix):
            continue
        if logical_path.endswith(".py"):
            return python_budget
        if embedded_budget is not None and logical_path.endswith((".sh", ".sbatch")):
            return embedded_budget
        return None
    if (
        logical_path.startswith("book/chapter_")
        and "/figures/" in logical_path
        and logical_path.endswith(".py")
    ):
        return FIGURE_GENERATOR_BUDGET
    return None
