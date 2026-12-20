"""Tests unitaires pour `tools/l5cc.py` (flux L5CC synthétiques en mémoire)."""

from __future__ import annotations

import struct
import unittest

from tools.l5cc import L5CCError, decompress_l5


def _hdr(method: int, size: int) -> bytes:
    return struct.pack("<I", (size << 3) | (method & 7))


class TestL5CC(unittest.TestCase):
    def test_empty_size_zero(self) -> None:
        self.assertEqual(decompress_l5(_hdr(0, 0)), b"")
        self.assertEqual(decompress_l5(_hdr(1, 0)), b"")

    def test_method0_raw(self) -> None:
        payload = b"YKW2_L5CC!"
        self.assertEqual(decompress_l5(_hdr(0, len(payload)) + payload), payload)

    def test_method0_truncated_raises(self) -> None:
        with self.assertRaises(L5CCError):
            decompress_l5(_hdr(0, 10) + b"short")

    def test_method1_lz10_literals_and_overlapping_backref(self) -> None:
        # "A" + "B" + backref(len=5, disp=2) => "ABABABA" (7 bytes)
        # flags: bit7=0 (lit 'A'), bit6=0 (lit 'B'), bit5=1 (ref) -> 0b0010_0000 = 0x20
        # pair: ((5 - 3) << 12) | (2 - 1) = 0x2001
        stream = _hdr(1, 7) + bytes([0x20, ord("A"), ord("B"), 0x20, 0x01])
        self.assertEqual(decompress_l5(stream), b"ABABABA")

    def test_method1_lz10_invalid_disp_raises(self) -> None:
        # flags: bit7=1 (ref) with empty output buffer -> disp > len(out)
        stream = _hdr(1, 4) + bytes([0x80, 0x00, 0x00])
        with self.assertRaises(L5CCError):
            decompress_l5(stream)

    def test_method1_lz10_truncated_raises(self) -> None:
        with self.assertRaises(L5CCError):
            decompress_l5(_hdr(1, 4))
        with self.assertRaises(L5CCError):
            decompress_l5(_hdr(1, 4) + bytes([0x00]))
        with self.assertRaises(L5CCError):
            decompress_l5(_hdr(1, 4) + bytes([0x80, 0x00]))

    def test_method2_huffman_4bit(self) -> None:
        # Arbre minimal : 2 feuilles (nibble 0 -> 0xA, nibble 1 -> 0x5)
        # Pour produire 2 octets [0x5A, 0xA5] => nibbles [0xA, 0x5, 0x5, 0xA] => bits 0, 1, 1, 0
        tree = bytes([1, 0xC0, 0x0A, 0x05])
        bits = struct.pack("<I", 0b0110 << 28)
        self.assertEqual(decompress_l5(_hdr(2, 2) + tree + bits), bytes([0x5A, 0xA5]))

    def test_method3_huffman_8bit(self) -> None:
        # Arbre minimal : 2 feuilles (bit 0 -> ord('X'), bit 1 -> ord('Y'))
        # Produit "XYYX" => bits 0, 1, 1, 0
        tree = bytes([1, 0xC0, ord("X"), ord("Y")])
        bits = struct.pack("<I", 0b0110 << 28)
        self.assertEqual(decompress_l5(_hdr(3, 4) + tree + bits), b"XYYX")

    def test_method2_3_errors(self) -> None:
        with self.assertRaises(L5CCError):
            decompress_l5(_hdr(3, 4))
        # Arbre tronqué (annonce 10 octets mais seulement 2 présents)
        with self.assertRaises(L5CCError):
            decompress_l5(_hdr(3, 4) + bytes([4, 0xC0]))
        # Flux de bits tronqué
        with self.assertRaises(L5CCError):
            decompress_l5(_hdr(3, 4) + bytes([1, 0xC0, 0x41, 0x42]) + b"\x00\x00")

    def test_method4_rle_literals_and_repeat(self) -> None:
        # 2 littéraux ("HI") : flag = 2 - 1 = 1
        # 4 répétitions de '!' : flag = 0x80 | (4 - 3) = 0x81
        stream = _hdr(4, 6) + bytes([0x01, ord("H"), ord("I"), 0x81, ord("!")])
        self.assertEqual(decompress_l5(stream), b"HI!!!!")

    def test_method4_rle_truncated_raises(self) -> None:
        with self.assertRaises(L5CCError):
            decompress_l5(_hdr(4, 4))
        with self.assertRaises(L5CCError):
            decompress_l5(_hdr(4, 4) + bytes([0x80]))
        with self.assertRaises(L5CCError):
            decompress_l5(_hdr(4, 4) + bytes([0x03, 0x41]))

    def test_invalid_header_and_unknown_method(self) -> None:
        with self.assertRaises(L5CCError):
            decompress_l5(b"\x01\x02")
        with self.assertRaises(L5CCError):
            decompress_l5(_hdr(5, 8) + b"\x00" * 8)


if __name__ == "__main__":
    unittest.main()
