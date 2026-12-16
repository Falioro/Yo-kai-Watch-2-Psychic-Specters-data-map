"""Tests unitaires pour `tools/quests.py` (synthétiques + tables réelles optionnelles)."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tests.test_cfgbin import build_synthetic_cfgbin
from tools.quests import parse_quest_texts, parse_quests


class TestQuestsSynthetic(unittest.TestCase):
    def test_parse_quests_and_texts(self) -> None:
        qbuf = build_synthetic_cfgbin(
            [
                ("QUEST_CONFIG", [(1, 0x1111), (1, 1), (1, 1), (1, 171), (1, 0), (1, 0x2222), (1, 0), (1, 2)] + [(1, 0)] * 9),
                ("QUEST_PHASE", [(1, 0)] * 9),
                ("QUEST_PHASE", [(1, 1)] * 9),
                ("QUEST_RSLT_ITEM", [(1, 0x3333), (1, 1)]),
            ]
        )
        quests, phases, rewards = parse_quests(qbuf)
        self.assertEqual(len(quests), 1)
        self.assertEqual(quests[0].phase_count, 2)
        self.assertEqual(phases, 2)
        self.assertEqual(rewards, 1)

        tbuf = build_synthetic_cfgbin(
            [("TEXT_INFO", [(1, 0x9999), (1, 0), (0, 0), (1, 0)])],
            strings=["Une sortie en famille"],
        )
        texts = parse_quest_texts(tbuf)
        self.assertEqual(texts[0x9999], "Une sortie en famille")


@unittest.skipUnless(os.environ.get("YKW2_DIR"), "définir YKW2_DIR pour tester sur quest_config_0.06b")
class TestQuestsReal(unittest.TestCase):
    def test_real_quests_counts(self) -> None:
        d = Path(os.environ["YKW2_DIR"])
        quests, phases, rewards = parse_quests((d / "quest_config_0.06b.cfg.bin").read_bytes())
        self.assertEqual(len(quests), 147)
        self.assertEqual(phases, 786)
        self.assertEqual(rewards, 163)
        texts = parse_quest_texts((d / "quest_text_fr.cfg.bin").read_bytes())
        self.assertGreater(len(texts), 700)


if __name__ == "__main__":
    unittest.main()
