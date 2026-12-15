"""Tests unitaires pour `tools/l5cc.py` et `tools/arc0_extract.py`."""

from __future__ import annotations

import os
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from tools.arc0_extract import (
    ARC0_HEADER_SIZE,
    ArchiveError,
    read_arc0_header,
    read_arc0_index,
    read_entry,
)
from tools.l5cc import L5CCError, decompress_l5


def _pack_l5_raw(payload: bytes) -> bytes:
    """Emballe `payload` en bloc L5CC méthode 0 (brut)."""
    return struct.pack("<I", (len(payload) << 3) | 0) + payload


def _build_synthetic_arc0(files: dict[str, bytes]) -> bytes:
    """Construit une archive ARC0 minimale valide en mémoire."""
    # Regroupe par dossier
    by_dir: dict[str, list[tuple[str, bytes]]] = {}
    for full, content in files.items():
        if "/" in full:
            dname, fname = full.rsplit("/", 1)
            dname += "/"
        else:
            dname, fname = "", full
        by_dir.setdefault(dname, []).append((fname, content))

    names_buf = bytearray()
    dirs_buf = bytearray()
    entries_buf = bytearray()
    data_buf = bytearray()

    file_idx = 0
    for dname, items in by_dir.items():
        dname_raw = dname.encode("cp932")
        dname_off = len(names_buf)
        names_buf.extend(dname_raw + b"\x00")
        dir_crc = 0xFFFFFFFF if not dname_raw else (zlib.crc32(dname_raw) & 0xFFFFFFFF)

        fnames_base = len(names_buf)
        first_file = file_idx
        for fname, content in items:
            fname_raw = fname.encode("cp932")
            name_off = len(names_buf) - fnames_base
            names_buf.extend(fname_raw + b"\x00")
            fcrc = zlib.crc32(fname_raw) & 0xFFFFFFFF
            rel_off = len(data_buf)
            data_buf.extend(content)
            entries_buf.extend(struct.pack("<4I", fcrc, name_off, rel_off, len(content)))
            file_idx += 1

        dirs_buf.extend(
            struct.pack("<IHHHHII", dir_crc, 0, 0, first_file, len(items), fnames_base, dname_off)
        )

    dirs_l5 = _pack_l5_raw(bytes(dirs_buf))
    dir_hashes = b"\x00" * (4 * len(by_dir))
    entries_l5 = _pack_l5_raw(bytes(entries_buf))
    names_l5 = _pack_l5_raw(bytes(names_buf))

    dirs_off = ARC0_HEADER_SIZE
    dir_hashes_off = dirs_off + len(dirs_l5)
    entries_off = dir_hashes_off + len(dir_hashes)
    names_off = entries_off + len(entries_l5)
    data_off = names_off + len(names_l5)

    hdr = (
        b"ARC0"
        + struct.pack(
            "<7I",
            dirs_off,
            dir_hashes_off,
            entries_off,
            names_off,
            data_off,
            len(by_dir),
            file_idx,
        )
        + b"\x00" * (ARC0_HEADER_SIZE - 32)
    )
    return hdr + dirs_l5 + dir_hashes + entries_l5 + names_l5 + bytes(data_buf)


class TestL5CC(unittest.TestCase):
    def test_method_0_raw(self) -> None:
        self.assertEqual(decompress_l5(_pack_l5_raw(b"hello")), b"hello")

    def test_method_4_rle(self) -> None:
        # 5 fois 'A' (0x80 | 2, 'A') + 2 littéraux 'B','C' (0x01, 'B', 'C') = 7 octets
        blob = struct.pack("<I", (7 << 3) | 4) + bytes([0x82, ord("A"), 0x01, ord("B"), ord("C")])
        self.assertEqual(decompress_l5(blob), b"AAAAABC")

    def test_invalid_method_raises(self) -> None:
        with self.assertRaises(L5CCError):
            decompress_l5(struct.pack("<I", (4 << 3) | 7) + b"1234")


class TestArc0Synthetic(unittest.TestCase):
    def test_roundtrip_and_crc_verification(self) -> None:
        arc_bytes = _build_synthetic_arc0(
            {
                "data/res/a.bin": b"alpha",
                "data/res/b.bin": b"beta1234",
            }
        )
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "test.fa"
            p.write_bytes(arc_bytes)
            hdr = read_arc0_header(p)
            self.assertEqual(hdr.file_count, 2)
            idx = read_arc0_index(p, verify_crc=True)
            self.assertEqual(set(idx.keys()), {"data/res/a.bin", "data/res/b.bin"})
            self.assertEqual(read_entry(p, idx["data/res/a.bin"]), b"alpha")
            self.assertEqual(read_entry(p, idx["data/res/b.bin"]), b"beta1234")

    def test_bad_magic_raises(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.fa"
            p.write_bytes(b"NOPE" + b"\x00" * 64)
            with self.assertRaises(ArchiveError):
                read_arc0_header(p)


@unittest.skipUnless(os.environ.get("YKW2_WORK"), "définir YKW2_WORK pour tester sur yw2_a.fa")
class TestArc0Real(unittest.TestCase):
    def test_yw2_a_counts(self) -> None:
        p = Path(os.environ["YKW2_WORK"]) / "yw2_a.fa"
        hdr = read_arc0_header(p)
        self.assertEqual(hdr.data_off, 0x8DC08)
        self.assertEqual(hdr.file_count, 28587)
        idx = read_arc0_index(p, verify_crc=True)
        self.assertEqual(len(idx), 28587)


if __name__ == "__main__":
    unittest.main()
