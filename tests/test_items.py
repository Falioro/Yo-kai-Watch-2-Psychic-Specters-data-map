"""Tests unitaires pour `tools/items.py` (synthétiques + tables/archive réelles optionnelles)."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tests.test_cfgbin import build_synthetic_cfgbin
from tools.items import parse_combines, parse_items, parse_shop, parse_shops_from_archive


class TestItemsSynthetic(unittest.TestCase):
    def test_parse_items_combines_and_shop(self) -> None:
        item_buf = build_synthetic_cfgbin(
            [
                ("ITEM_EQUIPMENT", [(1, 0x1001), (1, 0x2001)] + [(1, 0)] * 4 + [(1, 99), (1, 1), (1, 1), (1, 0), (1, 180), (1, 1800)] + [(1, 0)] * 13),
                ("ITEM_CONSUME", [(1, 0x1002), (1, 0x2002)] + [(1, 0)] * 4 + [(1, 99), (1, 1), (1, 1), (1, 0), (1, 30), (1, 100)] + [(1, 0)] * 11),
            ]
        )
        items = parse_items(item_buf)
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0].buy_price, 1800)
        self.assertEqual(items[1].sell_price, 30)

        comb_buf = build_synthetic_cfgbin(
            [
                ("COMBINE_INFO", [(1, 0), (1, 0xAAA), (1, 1), (1, 0xBBB), (1, 0), (1, 0xCCC), (1, 0xDDD), (1, 1)]),
            ]
        )
        combines = parse_combines(comb_buf)
        self.assertEqual(len(combines), 1)
        self.assertEqual((combines[0].kind_a, combines[0].kind_b, combines[0].kind_result), (0, 1, 0))

        shop_buf = build_synthetic_cfgbin(
            [
                ("SHOP_CONFIG_INFO", [(1, 0x1002)] + [(1, 0)] * 10),
                ("SHOP_VALID_CONDITION", [(1, 1), (1, 2)]),
            ]
        )
        shop = parse_shop(shop_buf, "test_shop")
        self.assertEqual(len(shop.items), 1)
        self.assertEqual(shop.condition_count, 1)


@unittest.skipUnless(os.environ.get("YKW2_DIR"), "définir YKW2_DIR pour tester sur les tables réelles")
class TestItemsReal(unittest.TestCase):
    def test_real_items_and_combines(self) -> None:
        d = Path(os.environ["YKW2_DIR"])
        items = parse_items((d / "item_config_0.04b.cfg.bin").read_bytes())
        self.assertEqual(len(items), 1054)
        combines = parse_combines((d / "combine_config.cfg.bin").read_bytes())
        self.assertEqual(len(combines), 99)


@unittest.skipUnless(os.environ.get("YKW2_WORK"), "définir YKW2_WORK pour tester les 91 boutiques dans yw2_a.fa")
class TestShopsReal(unittest.TestCase):
    def test_real_91_shops(self) -> None:
        shops = parse_shops_from_archive(Path(os.environ["YKW2_WORK"]) / "yw2_a.fa")
        self.assertEqual(len(shops), 91)
        self.assertEqual(sum(len(s.items) for s in shops), 710)
        self.assertEqual(sum(s.condition_count for s in shops), 419)


if __name__ == "__main__":
    unittest.main()
