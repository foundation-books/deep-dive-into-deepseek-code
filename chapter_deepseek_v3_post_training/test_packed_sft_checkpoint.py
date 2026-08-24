"""Tests for the Chapter 7 packed-SFT checkpoint."""

import math
import unittest

from packed_sft_checkpoint import (
    build_attention_mask,
    build_loss_mask,
    build_toy_report,
    masked_mean,
)


class PackedSFTCheckpointTest(unittest.TestCase):
    def test_attention_mask_is_causal_and_sample_isolated(self) -> None:
        mask = build_attention_mask(("A", "A", "A", "B", "B"))
        expected = (
            (0.0, -math.inf, -math.inf, -math.inf, -math.inf),
            (0.0, 0.0, -math.inf, -math.inf, -math.inf),
            (0.0, 0.0, 0.0, -math.inf, -math.inf),
            (-math.inf, -math.inf, -math.inf, 0.0, -math.inf),
            (-math.inf, -math.inf, -math.inf, 0.0, 0.0),
        )
        self.assertEqual(mask, expected)

    def test_loss_mask_and_masked_mean(self) -> None:
        loss_mask = build_loss_mask((False, True, True, False, True))
        self.assertEqual(loss_mask, (0, 1, 1, 0, 1))
        self.assertAlmostEqual(masked_mean((0.0, 0.2, 0.5, 0.0, 0.8), loss_mask), 0.5)

    def test_toy_report_counts_prevented_causal_leaks(self) -> None:
        report = build_toy_report()
        self.assertEqual(report["prevented_causal_leak_edges"], 6)
        self.assertEqual(report["supervised_token_count"], 3)

    def test_rejects_noncontiguous_sample_blocks(self) -> None:
        with self.assertRaises(ValueError):
            build_attention_mask(("A", "B", "A"))

    def test_rejects_empty_or_unsupervised_inputs(self) -> None:
        with self.assertRaises(ValueError):
            build_attention_mask(())
        with self.assertRaises(ValueError):
            build_loss_mask((False, False))

    def test_rejects_invalid_loss_inputs(self) -> None:
        with self.assertRaises(ValueError):
            masked_mean((0.2,), (1, 0))
        with self.assertRaises(ValueError):
            masked_mean((-0.2,), (1,))
        with self.assertRaises(ValueError):
            masked_mean((0.2,), (2,))


if __name__ == "__main__":
    unittest.main()
