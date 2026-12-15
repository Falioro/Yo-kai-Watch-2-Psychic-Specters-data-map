"""Tests unitaires pour `tools/rng.py` (Xorshift128 et LCG prouvés dans `.code`)."""

from __future__ import annotations

import unittest

from tools.rng import LCG, Xorshift128


class TestRNG(unittest.TestCase):
    def test_lcg_matches_arm_mla(self) -> None:
        rng = LCG(0)
        # state = 0 * 0x19660D + 0x3C6EF35F = 0x3C6EF35F -> >> 16 = 0x3C6E
        self.assertEqual(rng.next_u16(), 0x3C6E)
        self.assertEqual(rng.state, 0x3C6EF35F)
        expected_state = (0x3C6EF35F * 0x0019660D + 0x3C6EF35F) & 0xFFFFFFFF
        self.assertEqual(rng.next_u16(), expected_state >> 16)

    def test_xorshift128_step_and_mod(self) -> None:
        rng = Xorshift128(123456789, 362436069, 521288629, 88675123)
        # Premier tirage Marsaglia standard
        v1 = rng.next_u32()
        self.assertEqual(v1, 3701687786)
        v2 = rng.next_mod(100)
        self.assertTrue(0 <= v2 < 100)

    def test_xorshift128_seed_and_float(self) -> None:
        rng = Xorshift128.from_seed(1)
        f = rng.next_float(10.0)
        self.assertTrue(0.0 <= f < 10.0)


if __name__ == "__main__":
    unittest.main()
