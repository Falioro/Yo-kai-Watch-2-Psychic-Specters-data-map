"""Validateur en lecture seule des tables `.cfg.bin` extraites contre `data/tables.json`.

Usage :
    python tools/validate.py --dir /chemin/vers/extracted

Aucune dépendance (stdlib Python uniquement). Ne modifie aucun fichier.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.cfgbin import (  # noqa: E402
    CfgBinError,
    footer_encoding,
    has_footer,
    node_size,
    node_values_offset,
    parse_header,
    read_key_table,
    u32,
    walk_nodes,
)

DEFAULT_SPEC = ROOT / "data" / "tables.json"


def validate_table(buf: bytes, spec: dict) -> list[tuple[bool, str]]:
    """Valide un tampon `.cfg.bin` contre son entrée de spécification `tables.json`."""
    results: list[tuple[bool, str]] = []

    def check(cond: bool, msg: str) -> None:
        results.append((cond, msg))

    check(len(buf) == spec["size"], f"taille = {len(buf)} (attendu {spec['size']})")
    check(has_footer(buf), "pied T2b présent")
    enc = footer_encoding(buf)
    if "encoding" in spec:
        check(enc == spec["encoding"], f"encodage = {enc} (attendu {spec['encoding']})")

    try:
        hdr = parse_header(buf)
        nodes = list(walk_nodes(buf))
    except CfgBinError as exc:
        check(False, f"erreur parse : {exc}")
        return results

    check(hdr.nodes == spec["nodes"], f"nœuds @0x00 = {hdr.nodes} (attendu {spec['nodes']})")
    check(
        hdr.string_table_offset == spec["string_table_offset"],
        f"string_table_offset @0x04 = 0x{hdr.string_table_offset:X} "
        f"(attendu 0x{spec['string_table_offset']:X})",
    )

    keys = read_key_table(buf)
    by_tag: dict[str, list[tuple[int, int, int]]] = {}
    for off, tag, fcnt in nodes:
        tname = keys.get(tag, f"0x{tag:08X}")
        by_tag.setdefault(tname, []).append((off, fcnt, node_size(fcnt)))

    for tname, tspec in spec.get("tags", {}).items():
        found = by_tag.get(tname, [])
        check(
            len(found) == tspec["count"],
            f"{tname} : {len(found)} entrées (attendu {tspec['count']})",
        )
        if found:
            strides = Counter((fcnt, sz) for _, fcnt, sz in found)
            expected_pair = (tspec["fields"], tspec["stride"])
            ok_stride = list(strides.keys()) == [expected_pair]
            check(
                ok_stride,
                f"{tname} : {len(found)} × {tspec['stride']} o "
                f"({tspec['fields']} champs) == {len(found) * tspec['stride']} o",
            )

    for inv in spec.get("invariants", []):
        itype = inv["type"]
        if itype == "tag_count_sum":
            target_n = len(by_tag.get(inv["target"], []))
            parts_n = sum(len(by_tag.get(p, [])) for p in inv["parts"])
            check(
                target_n == parts_n,
                f"invariant {inv['target']} ({target_n}) == somme({', '.join(inv['parts'])}) ({parts_n})",
            )
        elif itype == "field_sum_in":
            tname = inv["tag"]
            idxs = inv["field_indices"]
            allowed = set(inv["allowed"])
            entries = by_tag.get(tname, [])
            ok_cnt = 0
            for off, fcnt, _ in entries:
                voff = node_values_offset(off, fcnt)
                total = sum(u32(buf, voff + i * 4) for i in idxs)
                if total in allowed:
                    ok_cnt += 1
            check(
                ok_cnt == len(entries) and len(entries) > 0,
                f"invariant {tname} somme(champs {idxs}) dans {sorted(allowed)} : {ok_cnt}/{len(entries)}",
            )

    return results


def validate_directory(extracted_dir: Path, spec_path: Path = DEFAULT_SPEC) -> tuple[int, int]:
    """Valide tous les fichiers listés dans `spec_path` présents dans `extracted_dir`."""
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    passed = 0
    failed = 0
    for entry in spec["tables"]:
        fpath = extracted_dir / entry["file"]
        print(entry["file"])
        if not fpath.is_file():
            print("  [skip] absent du dossier")
            continue
        for ok, msg in validate_table(fpath.read_bytes(), entry):
            tag = "[ok]  " if ok else "[FAIL]"
            print(f"  {tag} {msg}")
            if ok:
                passed += 1
            else:
                failed += 1
    return passed, failed


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", type=Path, required=True, help="dossier contenant les .cfg.bin extraits")
    parser.add_argument("--spec", type=Path, default=DEFAULT_SPEC, help="fichier tables.json")
    args = parser.parse_args(argv)

    passed, failed = validate_directory(args.dir, args.spec)
    print(f"\nBilan : {passed} vérifications OK, {failed} échec(s).")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
