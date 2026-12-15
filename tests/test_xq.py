"""Tests unitaires pour `tools/xq.py` (script XQ32 synthétique en mémoire)."""

from __future__ import annotations

import struct
import unittest
import zlib

from tools.xq import ARG_INT, ARG_STRING, XQError, disassemble, parse


def _l5_raw(payload: bytes) -> bytes:
    return struct.pack("<I", (len(payload) << 3) | 0) + payload


def _pad4(buf: bytearray) -> None:
    while len(buf) % 4 != 0:
        buf.append(0)


def build_synthetic_xq() -> bytes:
    """Construit un script XQ32 valide avec 1 fonction, 1 symbole, 2 instructions."""
    strs = b"main\x00lbl0\x00hello\x00"
    func_raw = struct.pack(
        "<II8H",
        0,
        zlib.crc32(b"main") & 0xFFFFFFFF,
        0,
        2,
        0,
        1,
        0,
        0,
        0,
        0,
    )
    sym_raw = struct.pack("<3I", 5, zlib.crc32(b"lbl0") & 0xFFFFFFFF, 1)
    # [0] cmd_500("hello"), [1] ret(0)
    inst_raw = struct.pack("<4HI", 0, 1, 0, 500, 0) + struct.pack("<4HI", 1, 1, 0, 11, 0)
    arg_raw = struct.pack("<II", ARG_STRING, 10) + struct.pack("<II", ARG_INT, 0)

    out = bytearray(32)
    f_off = len(out) // 4
    out.extend(_l5_raw(func_raw))
    _pad4(out)
    s_off = len(out) // 4
    out.extend(_l5_raw(sym_raw))
    _pad4(out)
    i_off = len(out) // 4
    out.extend(_l5_raw(inst_raw))
    _pad4(out)
    a_off = len(out) // 4
    out.extend(_l5_raw(arg_raw))
    _pad4(out)
    str_off = len(out) // 4
    out.extend(_l5_raw(strs))
    _pad4(out)

    struct.pack_into("<4s10H", out, 0, b"XQ32", 1, f_off, s_off, 1, i_off, 2, a_off, 2, 1, str_off)
    return bytes(out)


class TestXQSynthetic(unittest.TestCase):
    def test_parse_and_disassemble(self) -> None:
        sc = parse(build_synthetic_xq())
        self.assertEqual(sc.magic, b"XQ32")
        self.assertEqual(len(sc.functions), 1)
        self.assertEqual(sc.functions[0].name, "main")
        self.assertEqual(len(sc.instructions), 2)
        asm = disassemble(sc)
        self.assertIn("log('hello')", asm)
        self.assertIn("ret(0)", asm)

    def test_bad_magic_raises(self) -> None:
        with self.assertRaises(XQError):
            parse(b"NOPE" + b"\x00" * 32)


if __name__ == "__main__":
    unittest.main()
