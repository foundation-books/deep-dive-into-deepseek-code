"""Tests for the logical Mega MoE companion."""

from __future__ import annotations

import unittest

from mega_moe_reference import (
    BarrierGeneration,
    ContributionLedger,
    PoolSlot,
    fused_schedule_reference,
    modular_reference,
    six_token_fixture,
)


class MegaMoEReferenceTests(unittest.TestCase):
    def test_modular_and_schedule_reordered_outputs_match(self) -> None:
        tokens, routes, experts = six_token_fixture()
        self.assertEqual(
            modular_reference(tokens, routes, experts),
            fused_schedule_reference(tokens, routes, experts),
        )

    def test_early_pool_reuse_is_rejected(self) -> None:
        slot = PoolSlot()
        slot.acquire(generation=0)
        with self.assertRaisesRegex(ValueError, "early pool reuse"):
            slot.acquire(generation=1)
        slot.release(generation=0)
        slot.acquire(generation=1)

    def test_missing_contribution_is_rejected(self) -> None:
        ledger = ContributionLedger({0: 2})
        ledger.publish(token_index=0, route_index=0, value=1.25)
        with self.assertRaisesRegex(ValueError, "missing route contribution"):
            ledger.combine(token_index=0)

    def test_stale_barrier_generation_is_rejected(self) -> None:
        barrier = BarrierGeneration(generation=4, num_ranks=3)
        with self.assertRaisesRegex(ValueError, "stale barrier generation"):
            barrier.arrive(rank=0, generation=3)
        for rank in range(3):
            barrier.arrive(rank=rank, generation=4)
        self.assertTrue(barrier.complete)


if __name__ == "__main__":
    unittest.main()
