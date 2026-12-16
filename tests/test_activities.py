"""Tests unitaires pour `tools/activities.py`."""

from __future__ import annotations

import os
import struct
import unittest
import zlib

from tools import activities, cfgbin


def _build_synthetic_cfgbin(
    records: list[tuple[str, list[tuple[int, int | str]]]],
) -> bytes:
    """Construit un CfgBin T2b minimal en mémoire avec chaînes + table de clés."""
    str_blob = bytearray(b"\x00")
    str_offs: dict[str, int] = {}

    def add_str(s: str) -> int:
        if s not in str_offs:
            str_offs[s] = len(str_blob)
            str_blob.extend(s.encode("utf-8") + b"\x00")
        return str_offs[s]

    body = bytearray()
    key_names: dict[int, str] = {}
    for tag, fields in records:
        crc = zlib.crc32(tag.encode("ascii")) & 0xFFFFFFFF
        key_names[crc] = tag
        nf = len(fields)
        type_bytes_len = (1 + (nf + 3) // 4 + 3) // 4 * 4
        tbytes = bytearray(type_bytes_len)
        tbytes[0] = nf
        vals = bytearray()
        for idx, (ftype, val) in enumerate(fields):
            tbytes[1 + idx // 4] |= (ftype & 3) << ((idx % 4) * 2)
            if ftype == 0:
                vals.extend(struct.pack("<i", add_str(str(val))))
            else:
                vals.extend(struct.pack("<i", int(val)))
        body.extend(struct.pack("<I", crc))
        body.extend(tbytes)
        body.extend(vals)

    str_off = 0x10 + len(body)
    hdr = struct.pack("<4I", len(records), str_off, len(str_blob), len(str_offs))
    pad1 = (0x10 - ((str_off + len(str_blob)) & 0xF)) & 0xF

    # Table de clés
    k_strs = bytearray()
    k_recs = bytearray()
    for crc, name in key_names.items():
        k_recs.extend(struct.pack("<II", crc, len(k_strs)))
        k_strs.extend(name.encode("ascii") + b"\x00")
    k_str_off = 0x10 + len(k_recs)
    k_len = k_str_off + len(k_strs)
    k_hdr = struct.pack("<4I", k_len, len(key_names), k_str_off, len(k_strs))
    footer = struct.pack("<I", cfgbin.FOOTER_MAGIC) + b"\x00\x00\x00\x00\x00\x01\x00\x00\x00\x00\x00\x00"
    return bytes(hdr + body + str_blob + b"\x00" * pad1 + k_hdr + k_recs + k_strs + footer)


class TestActivitiesSynthetic(unittest.TestCase):
    def test_parse_gym_boss_rush_and_tournament(self) -> None:
        buf = _build_synthetic_cfgbin(
            [
                (
                    "GYM_BOSS_RUSH_INFO",
                    [(1, 1), (0, "bossrush01"), (1, 0), (1, 100), (1, 300)],
                ),
                (
                    "GYM_TOURNAMENT_INFO",
                    [(1, 1), (1, 0), (0, "tournament01"), (1, 0), (1, 150), (1, 1000)],
                ),
            ]
        )
        rushes, tournaments = activities.parse_gym(buf)
        self.assertEqual(len(rushes), 1)
        self.assertEqual(rushes[0].name, "bossrush01")
        self.assertEqual((rushes[0].cost_gp, rushes[0].reward_gp), (100, 300))
        self.assertEqual(len(tournaments), 1)
        self.assertEqual(tournaments[0].name, "tournament01")
        self.assertEqual((tournaments[0].cost_gp, tournaments[0].reward_gp), (150, 1000))


class TestActivitiesReal(unittest.TestCase):
    @unittest.skipUnless(os.environ.get("YKW2_DIR"), "définir YKW2_DIR pour tester sur les tables réelles")
    def test_real_gym_counts(self) -> None:
        gpath = os.path.join(os.environ["YKW2_DIR"], "gym_config_0.03d.cfg.bin")
        with open(gpath, "rb") as fh:
            rushes, tournaments = activities.parse_gym(fh.read())
        self.assertEqual(len(rushes), 7)
        self.assertEqual(len(tournaments), 8)


if __name__ == "__main__":
    unittest.main()
