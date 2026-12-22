"""Tests d'intégrité du dépôt (compatibles CI, sans ROM requise)."""

from __future__ import annotations

import json
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

FORBIDDEN_SUFFIXES = (
    ".3ds",
    ".cia",
    ".fa",
    ".cfg.bin",
    ".xq",
    ".yw",
    ".bin",
    ".sav",
    ".cxi",
    ".ncch",
    ".ncsd",
)

ROOT_MARKDOWN_FILES = (
    "README.md",
    "README.fr.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "LEGAL.md",
    "LICENSE-docs.md",
)

ADDR_KEY_RE = re.compile(r"^\s*(addr|[a-z0-9_]*_ptr|vtable_[a-z0-9_]+):\s*(0x[0-9A-Fa-f]+)\s*$")
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


class TestRepoIntegrity(unittest.TestCase):
    def test_markdown_relative_links(self) -> None:
        md_files = [ROOT / name for name in ROOT_MARKDOWN_FILES if (ROOT / name).is_file()]
        md_files.extend(sorted((ROOT / "docs").glob("*.md")))
        broken: list[tuple[str, str]] = []
        for md in md_files:
            text = md.read_text(encoding="utf-8")
            for match in MD_LINK_RE.finditer(text):
                target = match.group(1).strip()
                if target.startswith(("http://", "https://", "#", "mailto:")):
                    continue
                clean = target.split("#", 1)[0]
                if not clean:
                    continue
                resolved = (md.parent / clean).resolve()
                if not resolved.exists():
                    broken.append((str(md.relative_to(ROOT)), target))
        self.assertEqual(broken, [], f"Liens Markdown relatifs cassés : {broken}")

    def test_no_unconfirmed_markers_in_docs(self) -> None:
        hits: list[str] = []
        for md in sorted((ROOT / "docs").glob("*.md")):
            text = md.read_text(encoding="utf-8")
            if "à confirmer" in text.lower():
                hits.append(str(md.relative_to(ROOT)))
        self.assertEqual(hits, [], f"Balises [à confirmer] restantes : {hits}")

    def test_no_forbidden_proprietary_files(self) -> None:
        # Utilise git ls-files si disponible, sinon parcourt l'arborescence hors .git
        try:
            proc = subprocess.run(
                ["git", "ls-files"],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=True,
            )
            rel_paths = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
        except (OSError, subprocess.CalledProcessError):
            rel_paths = [
                str(p.relative_to(ROOT))
                for p in ROOT.rglob("*")
                if p.is_file() and ".git" not in p.parts
            ]
        forbidden = [
            rp for rp in rel_paths if rp.lower().endswith(FORBIDDEN_SUFFIXES)
        ]
        self.assertEqual(forbidden, [], f"Fichiers interdits par LEGAL.md : {forbidden}")

    def test_tables_json_schema(self) -> None:
        data = json.loads((ROOT / "data" / "tables.json").read_text(encoding="utf-8"))
        tables = data.get("tables")
        self.assertIsInstance(tables, list)
        self.assertEqual(len(tables), 34)
        required = ("file", "archive", "archive_path", "size", "nodes", "string_table_offset", "encoding", "tags")
        for idx, entry in enumerate(tables):
            for key in required:
                self.assertIn(key, entry, f"table[{idx}] ({entry.get('file')}) sans clé {key!r}")
            self.assertIsInstance(entry["tags"], dict)
            self.assertGreater(len(entry["tags"]), 0, f"table[{idx}] sans tags")

    def test_addresses_yml_hex_bounds(self) -> None:
        text = (ROOT / "data" / "addresses.yml").read_text(encoding="utf-8")
        checked = 0
        out_of_bounds: list[tuple[str, str]] = []
        for lineno, line in enumerate(text.splitlines(), 1):
            m = ADDR_KEY_RE.match(line)
            if not m:
                continue
            val = int(m.group(2), 16)
            checked += 1
            if not (0x00100000 <= val <= 0x00920000):
                out_of_bounds.append((f"L{lineno}:{m.group(1)}", m.group(2)))
        self.assertGreater(checked, 40, "Trop peu d'adresses vérifiées dans data/addresses.yml")
        self.assertEqual(out_of_bounds, [], f"Adresses hors plage .code/RAM : {out_of_bounds}")


if __name__ == "__main__":
    unittest.main()
