#!/usr/bin/env python3
"""Tests for the Chapter 7 sparse-customization checkpoint."""

from __future__ import annotations

import unittest

from sparse_customization_checkpoint import (
    ExpertSelection,
    build_toy_report,
    select_experts,
)


class ExpertSelectionTests(unittest.TestCase):
    def test_cumulative_mass_selection(self) -> None:
        self.assertEqual(
            select_experts((0.45, 0.30, 0.15, 0.10), 0.60),
            ExpertSelection((0, 1), 0.75),
        )

    def test_ties_use_ascending_expert_identifier(self) -> None:
        self.assertEqual(
            select_experts((0.25, 0.25, 0.25, 0.25), 0.60),
            ExpertSelection((0, 1, 2), 0.75),
        )

    def test_invalid_scores_are_rejected(self) -> None:
        for scores in (
            (),
            (0.0, 0.0),
            (0.5, -0.1),
            (float("nan"), 1.0),
            (float("inf"), 1.0),
            (float("-inf"), 1.0),
        ):
            with self.subTest(scores=scores), self.assertRaises(ValueError):
                select_experts(scores, 0.60)

    def test_threshold_range_is_checked(self) -> None:
        for threshold in (0.0, -0.1, 1.1):
            with self.subTest(threshold=threshold), self.assertRaises(ValueError):
                select_experts((1.0,), threshold)


class ToyReportTests(unittest.TestCase):
    def test_report_matches_manuscript_accounting(self) -> None:
        report = build_toy_report()
        selections = report["selections"]
        self.assertEqual(
            [selection["experts"] for selection in selections],
            [(0, 1), (2, 1), (0, 1, 2)],
        )
        self.assertEqual(len(report["selected_expert_keys"]), 7)

        ledgers = {row["policy"]: row for row in report["policy_ledgers"]}
        expected = {
            "full_sft": (73, 73, 73),
            "lora": (8, 8, 81),
            "qlora": (8, 8, 81),
            "esft_routed_only": (14, 14, 73),
            "esft_with_shared": (23, 23, 73),
            "esft_with_shared_and_non_expert": (63, 63, 73),
        }
        for policy, units in expected.items():
            row = ledgers[policy]
            self.assertEqual(
                (row["trainable_units"], row["checkpoint_units"], row["loaded_units"]),
                units,
            )

    def test_training_policy_does_not_change_router_contract(self) -> None:
        contract = build_toy_report()["inference_contract"]
        self.assertEqual(contract["router_top_k"], 2)
        self.assertEqual(contract["routed_expert_applications_per_token"], 6)
        self.assertFalse(contract["changed_by_customization_policy"])


if __name__ == "__main__":
    unittest.main()
