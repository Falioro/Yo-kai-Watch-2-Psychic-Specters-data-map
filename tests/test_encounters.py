"""Tests unitaires pour `tools/encounters.py`."""

from __future__ import annotations

import os
import struct
import unittest
from pathlib import Path

from tools import encounters


class TestEncountersSynthetic(unittest.TestCase):
    def test_list_xpck_names_method0_raw(self) -> None:
        names_raw = b"a.cfg.bin\x00b.xq\x00"
        # L5CC method 0 (raw): header u32 = (len << 3) | 0
        l5 = struct.pack("<I", len(names_raw) << 3) + names_raw
        while len(l5) % 4 != 0:
            l5 += b"\x00"
        fn_off = 0x14
        data_off = fn_off + len(l5)
        hdr = b"XPCK" + struct.pack("<H5HI", 2, 0x14 >> 2, fn_off >> 2, data_off >> 2, 0, len(l5) >> 2, 0)
        buf = hdr + l5
        self.assertEqual(encounters.list_xpck_names(buf), ["a.cfg.bin", "b.xq"])

    def test_invalid_magic_raises(self) -> None:
        with self.assertRaises(ValueError):
            encounters.list_xpck_names(b"NOPE" + b"\x00" * 32)


class TestEncountersReal(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("YKW2_DIR"), "définir YKW2_DIR pour tester sur yokaispot_common_0.03c")
    def test_real_yokai_spots(self) -> None:
        p = Path(os.environ["YKW2_DIR"]) / "yokaispot_common_0.03c.cfg.bin"
        c = encounters.count_yokai_spots(p.read_bytes())
        self.assertEqual(c, {"YS_DATA": 170, "YS_YOKAI": 207, "YS_NPC": 234})


if __name__ == "__main__":
    unittest.main()
