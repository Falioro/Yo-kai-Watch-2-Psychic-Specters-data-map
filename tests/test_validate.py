"""Tests unitaires pour `tools/validate.py`."""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tests.test_cfgbin import build_synthetic_cfgbin
from tools.validate import validate_directory, validate_table


class TestValidateSynthetic(unittest.TestCase):
    def test_valid_table_passes(self) -> None:
        buf = build_synthetic_cfgbin(
            [
                ("TEST_BEG", [(1, 2)]),
                ("TEST_ROW", [(1, 30), (1, 70)]),
                ("TEST_ROW", [(1, 0), (1, 0)]),
                ("TEST_END", []),
            ]
        )
        spec = {
            "file": "synth.cfg.bin",
            "size": len(buf),
            "nodes": 4,
            "string_table_offset": 0x40,
            "encoding": "utf-8",
            "tags": {"TEST_ROW": {"count": 2, "fields": 2, "stride": 16}},
            "invariants": [
                {"type": "field_sum_in", "tag": "TEST_ROW", "field_indices": [0, 1], "allowed": [0, 100]}
            ],
        }
        # Lire string_table_offset réel du tampon synthétique
        import struct

        spec["string_table_offset"] = struct.unpack_from("<I", buf, 4)[0]
        res = validate_table(buf, spec)
        self.assertTrue(all(ok for ok, _ in res), res)


@unittest.skipUnless(os.environ.get("YKW2_DIR"), "définir YKW2_DIR pour valider les fichiers extraits")
class TestValidateRealDir(unittest.TestCase):
    def test_all_tables_pass(self) -> None:
        passed, failed = validate_directory(Path(os.environ["YKW2_DIR"]))
        self.assertGreater(passed, 50)
        self.assertEqual(failed, 0)


if __name__ == "__main__":
    unittest.main()
