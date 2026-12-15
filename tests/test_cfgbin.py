"""Tests unitaires pour `tools/cfgbin.py` (images synthétiques en mémoire)."""

from __future__ import annotations

import struct
import unittest
import zlib

from tools.cfgbin import (
    FOOTER_MAGIC,
    CfgBinError,
    footer_encoding,
    has_footer,
    node_field_types,
    node_size,
    node_values_offset,
    parse_header,
    read_key_table,
    read_string_table,
    u32,
    walk_nodes,
)


def build_synthetic_cfgbin(
    entries: list[tuple[str, list[tuple[int, int]]]],
    strings: list[str] | None = None,
    encoding: str = "utf-8",
) -> bytes:
    """Construit un tampon CfgBin T2b minimal valide en mémoire.

    `entries` est une liste de `(tag_name, [(field_type, raw_u32_val), ...])`.
    """
    nodes_buf = bytearray()
    tag_names: list[str] = []
    for tname, fields in entries:
        if tname not in tag_names:
            tag_names.append(tname)
        crc = zlib.crc32(tname.encode("ascii")) & 0xFFFFFFFF
        fcnt = len(fields)
        type_bytes_len = (1 + (fcnt + 3) // 4 + 3) // 4 * 4
        desc = bytearray(type_bytes_len)
        desc[0] = fcnt
        for idx, (ft, _) in enumerate(fields):
            desc[1 + (idx // 4)] |= (ft & 0x3) << ((idx % 4) * 2)
        nodes_buf.extend(struct.pack("<I", crc))
        nodes_buf.extend(desc)
        for _, val in fields:
            nodes_buf.extend(struct.pack("<I", val & 0xFFFFFFFF))

    str_table = bytearray()
    for s in strings or []:
        str_table.extend(s.encode(encoding) + b"\x00")

    str_off = 0x10 + len(nodes_buf)
    # Aligner sur 16 octets pour la table de chaînes
    pad_nodes = ((str_off + 0xF) & ~0xF) - str_off
    nodes_buf.extend(b"\xFF" * pad_nodes)
    str_off = 0x10 + len(nodes_buf)

    hdr = struct.pack("<4I", len(entries), str_off, len(str_table), len(strings or []))
    body = bytearray(hdr + nodes_buf + str_table)
    while len(body) % 16 != 0:
        body.append(0xFF)

    # Key table
    knames = bytearray()
    krecs = bytearray()
    for tname in tag_names:
        raw = tname.encode("ascii")
        crc = zlib.crc32(raw) & 0xFFFFFFFF
        krecs.extend(struct.pack("<II", crc, len(knames)))
        knames.extend(raw + b"\x00")
    # Pad records to 16
    while (0x10 + len(krecs)) % 16 != 0:
        krecs.append(0xFF)
    kstr_off = 0x10 + len(krecs)
    ktable = bytearray(struct.pack("<4I", 0, len(tag_names), kstr_off, len(knames)) + krecs + knames)
    while len(ktable) % 16 != 0:
        ktable.append(0xFF)
    struct.pack_into("<I", ktable, 0, len(ktable))

    # Footer T2b
    enc_flag = 1 if encoding == "utf-8" else 0
    footer = struct.pack("<IBBBB", FOOTER_MAGIC, 0xFE, enc_flag, 0, 0) + b"\x01\x00" + b"\xFF" * 6
    return bytes(body + ktable + footer)


class TestCfgBinSynthetic(unittest.TestCase):
    def test_node_size_formula(self) -> None:
        self.assertEqual([node_size(n) for n in (0, 1, 2, 3, 11, 27, 53)], [8, 12, 16, 20, 52, 120, 232])

    def test_roundtrip_walk_keys_strings(self) -> None:
        buf = build_synthetic_cfgbin(
            [
                ("MY_BEGIN", [(1, 2)]),
                ("MY_ITEM", [(0, 0), (1, 42)]),
                ("MY_ITEM", [(0, 5), (1, 99)]),
                ("MY_END", []),
            ],
            strings=["Woko", "Pagno"],
            encoding="utf-8",
        )
        self.assertTrue(has_footer(buf))
        self.assertEqual(footer_encoding(buf), "utf-8")
        hdr = parse_header(buf)
        self.assertEqual(hdr.nodes, 4)
        keys = read_key_table(buf)
        self.assertEqual(set(keys.values()), {"MY_BEGIN", "MY_ITEM", "MY_END"})
        strs = read_string_table(buf)
        self.assertEqual(strs[0], "Woko")
        self.assertEqual(strs[5], "Pagno")

        walked = list(walk_nodes(buf))
        self.assertEqual(len(walked), 4)
        off, tag, fcnt = walked[1]
        self.assertEqual(keys[tag], "MY_ITEM")
        self.assertEqual(node_field_types(buf, off, fcnt), [0, 1])
        voff = node_values_offset(off, fcnt)
        self.assertEqual(u32(buf, voff), 0)
        self.assertEqual(u32(buf, voff + 4), 42)

    def test_truncated_raises(self) -> None:
        with self.assertRaises(CfgBinError):
            parse_header(b"\x00" * 8)


if __name__ == "__main__":
    unittest.main()
