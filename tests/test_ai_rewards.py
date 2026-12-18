"""Tests unitaires pour `tools/ai_rewards.py`."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tools import ai_rewards


class TestAIRewardsSynthetic(unittest.TestCase):
    def test_exp_formula_three_regimes(self) -> None:
        # B <= 80: 50^2 * 20 / 500 + 20 / 20 + 50 = 100 + 1 + 50 = 151
        self.assertEqual(ai_rewards.calc_battle_exp(20, 50), 151)
        # 81 <= B <= 100: 10^2 * 90 / 10 + 90 / 10 + 10 = 900 + 9 + 10 = 919
        self.assertEqual(ai_rewards.calc_battle_exp(90, 10), 919)
        # B > 100: B fixe
        self.assertEqual(ai_rewards.calc_battle_exp(500, 99), 500)

    def test_money_formula_three_regimes(self) -> None:
        # B <= 80: 50^2 * 30 / 1000 + 30 / 1.5 + 50 = 75 + 20 + 50 = 145
        self.assertEqual(ai_rewards.calc_battle_money(30, 50), 145)
        # 81 <= B <= 100: 10^2 * 90 / 10 + 90 / 10 + 10 = 919
        self.assertEqual(ai_rewards.calc_battle_money(90, 10), 919)
        # B > 100: B fixe
        self.assertEqual(ai_rewards.calc_battle_money(250, 99), 250)


class TestAIRewardsReal(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("YKW2_DIR"), "définir YKW2_DIR pour tester sur battle_ai_0.01")
    def test_real_battle_ai_counts(self) -> None:
        p = Path(os.environ["YKW2_DIR"]) / "battle_ai_0.01.cfg.bin"
        profiles, rules = ai_rewards.parse_battle_ai(p.read_bytes())
        self.assertEqual(profiles, 13)
        self.assertEqual(len(rules), 105)


if __name__ == "__main__":
    unittest.main()
