"""Tests unitaires pour `tools/lzss.py` (synthétiques + ROM réelle optionnelle)."""

from __future__ import annotations

import hashlib
import os
import struct
import unittest

from tools.lzss import LZSSError, decompress, decompressed_size, read_code


def _make_literal_only_stream(payload: bytes) -> bytes:
    """Construit un flux LZSS inverse valide ne contenant que des littéraux."""
    rev = bytearray()
    n = len(payload)
    pos = n
    while pos > 0:
        chunk = min(8, pos)
        # Les littéraux sont lus à rebours, puis l'octet de contrôle 0x00.
        for i in range(pos - chunk, pos):
            rev.append(payload[i])
        rev.append(0x00)
        pos -= chunk
    body = bytes(rev)
    # top = 8 (pied), bottom = len(body) + 8
    total = len(body) + 8
    top_bottom = (8 << 24) | total
    delta = len(payload) - total
    if delta < 0:
        # On ajoute du bourrage devant pour garder delta >= 0
        pad = -delta
        body = (b"\x00" * pad) + body
        total = len(body) + 8
        top_bottom = (8 << 24) | (len(body) - pad + 8)
        delta = len(payload) - total
    return body + struct.pack("<II", top_bottom, delta)


class TestLZSSSynthetic(unittest.TestCase):
    def test_too_short_raises(self) -> None:
        with self.assertRaises(LZSSError):
            decompressed_size(b"\x00" * 4)
        with self.assertRaises(LZSSError):
            decompress(b"\x00" * 7)

    def test_inconsistent_footer_raises(self) -> None:
        bad = struct.pack("<II", (0xFF << 24) | 0x000010, 0)
        with self.assertRaises(LZSSError):
            decompress(bad)

    def test_backref_copy(self) -> None:
        # Flux minimal avec recopie : 3 littéraux 'A','B','C' puis recopie de 3 octets à offset 2
        # Plus simple : vérifie un flux de littéraux pur + recopie construite à la main.
        # Sortie voulue : b"ABCDABCD" (8 octets)
        # À rebours :
        #   o=8 -> littéral 'D','C','B','A' -> out[4..8] = b"ABCD"
        #   puis recopie length=4 (bits 12..15 = 1), offset=2 (seg&0xFFF=0 -> +2? non: offset = 4 - 2?
        #   Vérification formule : byte = out[o + offset], puis o -= 1, out[o] = byte.
        #   À o=4, on veut out[3] = out[7] = 'D' -> o + offset = 7 -> offset = 3 -> seg & 0xFFF = 1.
        #   length = 4 -> (seg >> 12) = 1 -> seg = 0x1001.
        # Ordre dans le flux (lu à rebours depuis index = len(data) - 8) :
        #   control = 0b00001000 (4 littéraux puis 1 recopie) -> 0x08
        #   lu à rebours : d'abord control, puis 'D', 'C', 'B', 'A', puis seg_hi, seg_lo
        seg = 0x1001
        stream_body = bytes([seg & 0xFF, (seg >> 8) & 0xFF, ord("A"), ord("B"), ord("C"), ord("D"), 0x08])
        # total = 7 + 8 = 15, dec_size = 8 -> besoin de delta >= 0 : on place dec_size = 16 avec 8 octets bruts devant
        prefix = b"01234567"
        raw = prefix + stream_body
        total = len(raw) + 8  # 23
        # On ne veut pas delta < 0, donc on fait 2 recopies (length=8 -> (seg>>12)=5 -> seg=0x5001 -> 16 octets!)
        # Sortie : prefix(8) + "ABCD"(4) + "ABCD"(4) + "ABCD"(4) + "ABCD"(4) = 24 octets, delta = 1.
        seg2 = 0x5001  # length = 8, offset = 3 -> copie "ABCDABCD" -> non offset 3 copie périodique 4!
        # En fait à o=20, out[20..24]="ABCD", offset=3 => o+3=23 ('D'), o=19, o+3=22 ('C')... donc périodique 4!
        # Pour 12 octets de recopie (length=12 -> nibble=9 -> 0x9001) + 4 littéraux = 16 octets + prefix(8) = 24.
        seg12 = 0x9001
        stream_body = bytes([seg12 & 0xFF, (seg12 >> 8) & 0xFF, ord("A"), ord("B"), ord("C"), ord("D"), 0x08])
        raw = prefix + stream_body
        total = len(raw) + 8  # 23
        dec_size = 24
        top_bottom = (8 << 24) | (len(stream_body) + 8)
        blob = raw + struct.pack("<II", top_bottom, dec_size - total)
        out = decompress(blob)
        self.assertEqual(out, prefix + b"ABCD" * 4)


@unittest.skipUnless(os.environ.get("YKW2_ROM"), "définir YKW2_ROM pour tester sur le dump réel")
class TestLZSSRealRom(unittest.TestCase):
    def test_code_matches_exheader_and_sha256(self) -> None:
        compressed = read_code(os.environ["YKW2_ROM"])
        self.assertEqual(len(compressed), 0x46B32C)
        raw = decompress(compressed)
        self.assertEqual(len(raw), 0x761000)
        self.assertEqual(
            hashlib.sha256(raw).hexdigest().upper(),
            "B536DFCE0A7138F2D5691532604D782B1EA3E20731120CC662BAEE118C370547",
        )


if __name__ == "__main__":
    unittest.main()
