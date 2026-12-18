"""Tests unitaires pour `tools/yokai.py`."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tools import yokai


class TestYokaiSynthetic(unittest.TestCase):
    def test_constants_and_befriend_table(self) -> None:
        self.assertEqual(yokai.TRIBES[9], "Perfides")
        self.assertEqual(len(yokai.RANKS), 6)
        self.assertEqual(len(yokai.ELEM_NAMES), 6)
        self.assertIn("1/8", yokai.BEFRIEND_PCT[1])
        self.assertIn("1/1024", yokai.BEFRIEND_PCT[8])


class TestYokaiReal(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("YKW2_DIR"), "définir YKW2_DIR pour tester sur chara_base/chara_param")
    def test_real_wicked_and_evolutions(self) -> None:
        ext = Path(os.environ["YKW2_DIR"])
        bases = yokai.parse_chara_base((ext / "chara_base_0.04c.cfg.bin").read_bytes())
        params, evolves = yokai.parse_chara_param((ext / "chara_param_0.03a.cfg.bin").read_bytes())
        wicked = [b for b in bases.values() if b.tribe_id == 9]
        self.assertEqual(len(bases), 604)
        self.assertEqual(len(wicked), 18)
        self.assertEqual(len(params), 707)
        self.assertEqual(len(evolves), 39)


if __name__ == "__main__":
    unittest.main()
