"""Tests unitaires pour `tools/crank_predict.py`."""

from __future__ import annotations

import unittest

from tools.capsule import CapsuleItem, RateEntry, RatePool
from tools.crank_predict import predict_pool, slot_for_pool


class TestCrankPredict(unittest.TestCase):
    def test_slot_mapping(self) -> None:
        p0 = RatePool(offset=0, pool_id=1, pool_index=0, entries=())
        p1 = RatePool(offset=0, pool_id=2, pool_index=1, entries=())
        p5 = RatePool(offset=0, pool_id=3, pool_index=5, entries=())
        self.assertEqual(slot_for_pool(p0), 0x3C)
        self.assertEqual(slot_for_pool(p1), 0)
        self.assertEqual(slot_for_pool(p5), 4)

    def test_predict_exact_state_advance_and_roll(self) -> None:
        items = {
            0x10: CapsuleItem(0, 0x10, 0, 0xA0, (0, 20, 80, 0, 0)),
            0x20: CapsuleItem(0, 0x20, 1, 0xB0, (0, 0, 0, 100, 0)),
        }
        pool = RatePool(
            offset=0,
            pool_id=0x4742B5C2,
            pool_index=1,
            entries=(
                RateEntry(0x10, 30, 0, 0),
                RateEntry(0x20, 70, 0, 0),
            ),
        )
        # state[3] = 29 -> (29 % 100) + 1 = 30 -> choisit 0x10 (poids 30)
        draws = predict_pool(pool, items, (1, 2, 3, 29), count=3)
        self.assertEqual(len(draws), 3)
        self.assertEqual(draws[0].roll, 30)
        self.assertEqual(draws[0].reward_id, 0xA0)
        self.assertNotEqual(draws[0].state_before, draws[0].state_after)
        self.assertEqual(draws[0].state_after, draws[1].state_before)


if __name__ == "__main__":
    unittest.main()
