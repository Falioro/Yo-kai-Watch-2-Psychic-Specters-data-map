"""Tests unitaires pour `tools/yw_save.py` (synthétiques + `head.yw` optionnel)."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tools.yw_save import ODD_PRIMES, YWSaveError, decrypt, encrypt


class TestYWSaveSynthetic(unittest.TestCase):
    def test_primes_table_length_and_bounds(self) -> None:
        self.assertEqual(len(ODD_PRIMES), 256)
        self.assertEqual(ODD_PRIMES[0], 3)
        self.assertEqual(ODD_PRIMES[-1], 1621)

    def test_roundtrip_over_64k(self) -> None:
        # Teste aussi le rebouclage `(i >> 8) & 0xFF` au-delà de 65 536 octets.
        plain = b"\xfe\xff\x01\x02" + b"\x00" * 70000 + b"\xff\xfe"
        enc = encrypt(plain, seed=0x12345678)
        self.assertEqual(len(enc), len(plain) + 8)
        dec, ok = decrypt(enc)
        self.assertTrue(ok)
        self.assertEqual(dec, plain)

    def test_corrupted_crc_detected(self) -> None:
        enc = bytearray(encrypt(b"hello world", seed=0x42))
        enc[0] ^= 0x01
        _, ok = decrypt(bytes(enc))
        self.assertFalse(ok)

    def test_too_short_raises(self) -> None:
        with self.assertRaises(YWSaveError):
            decrypt(b"\x00" * 7)


@unittest.skipUnless(os.environ.get("YKW2_HEAD_YW"), "définir YKW2_HEAD_YW pour tester sur un vrai head.yw")
class TestYWSaveRealHead(unittest.TestCase):
    def test_real_head_yw_decrypts_cleanly(self) -> None:
        raw = Path(os.environ["YKW2_HEAD_YW"]).read_bytes()
        self.assertEqual(len(raw), 21844)
        plain, ok = decrypt(raw)
        self.assertTrue(ok)
        self.assertEqual(plain[:2], b"\xfe\xff")
        self.assertEqual(plain[-4:-2], b"\xff\xfe")


if __name__ == "__main__":
    unittest.main()
