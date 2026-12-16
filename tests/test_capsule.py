"""Tests unitaires pour `tools/capsule.py` (synthétiques + tables réelles optionnelles)."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tests.test_cfgbin import build_synthetic_cfgbin
from tools.capsule import parse_capsule_config, parse_machine_config


class TestCapsuleSynthetic(unittest.TestCase):
    def test_parse_capsule_and_machine(self) -> None:
        cap_buf = build_synthetic_cfgbin(
            [
                ("CAPSULE_ITEM_INFO_LIST_BEG", [(1, 2)]),
                ("CAPSULE_ITEM_INFO", [(1, 0x1111), (1, 0), (1, 0xAAAA), (1, 0), (1, 0), (1, 0), (1, 0), (1, 20), (1, 80), (1, 0), (1, 0)]),
                ("CAPSULE_ITEM_INFO", [(1, 0x2222), (1, 1), (1, 0xBBBB), (1, 0), (1, 0), (1, 0), (1, 0), (1, 0), (1, 0), (1, 0), (1, 0)]),
                ("CAPSULE_ITEM_INFO_LIST_END", []),
                ("CAPSULE_RATE_INFO_LIST_BEG", [(1, 1)]),
                ("CAPSULE_RATE_INFO", [(1, 0x4742B5C2), (1, 1)]),
                ("CAPSULE_RATE_INFO_DATA_LIST_BEG", [(1, 2)]),
                ("CAPSULE_RATE_INFO_DATA", [(1, 0x1111), (1, 25), (1, 0), (1, 0)]),
                ("CAPSULE_RATE_INFO_DATA", [(1, 0x2222), (1, 75), (1, 0), (1, 0)]),
                ("CAPSULE_RATE_INFO_DATA_LIST_END", []),
                ("CAPSULE_RATE_INFO_LIST_END", []),
            ]
        )
        items, pools = parse_capsule_config(cap_buf)
        self.assertEqual(len(items), 2)
        self.assertEqual(sum(items[0x1111].weights), 100)
        self.assertEqual(pools[0x4742B5C2].total_weight, 100)

        mach_buf = build_synthetic_cfgbin(
            [
                ("CAPSULE_MACHINE_CONFIG_INFO_LIST_BEG", [(1, 1)]),
                ("CAPSULE_MACHINE_CONFIG_INFO", [(1, 0x63CB0BBA)]),
                ("CAPSULE_MACHINE_CONFIG_INFO_DATA_LIST_BEG", [(1, 1)]),
                ("CAPSULE_MACHINE_CONFIG_INFO_DATA", [(1, 0xC014), (1, 0), (1, 0x4742B5C2), (1, 0)]),
                ("CAPSULE_MACHINE_CONFIG_INFO_DATA_LIST_END", []),
                ("CAPSULE_MACHINE_CONFIG_INFO_LIST_END", []),
            ]
        )
        machines = parse_machine_config(mach_buf)
        self.assertEqual(len(machines), 1)
        self.assertEqual(machines[0].coins[0].pool_id, 0x4742B5C2)


@unittest.skipUnless(os.environ.get("YKW2_DIR"), "définir YKW2_DIR pour tester sur les tables réelles")
class TestCapsuleReal(unittest.TestCase):
    def test_real_capsule_counts(self) -> None:
        d = Path(os.environ["YKW2_DIR"])
        items, pools = parse_capsule_config((d / "capsule_config_0.03.cfg.bin").read_bytes())
        machines = parse_machine_config((d / "capsule_machine_config_0.03.cfg.bin").read_bytes())
        self.assertEqual(len(items), 600)
        self.assertEqual(len(pools), 142)
        self.assertEqual(len(machines), 8)
        self.assertEqual(sum(len(m.coins) for m in machines), 68)
        # Vérifie que chaque pool référencé par une machine existe dans capsule_config
        for m in machines:
            for c in m.coins:
                self.assertIn(c.pool_id, pools)


if __name__ == "__main__":
    unittest.main()
