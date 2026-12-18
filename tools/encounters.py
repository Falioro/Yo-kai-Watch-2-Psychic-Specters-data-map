"""Inspection des Yo-kai Spots (`yokaispot_common_0.03c`) et des archives de cartes `XPCK` (`.pck`) dans `yw2_a.fa`.

Stdlib Python uniquement.
"""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import arc0_extract, cfgbin, l5cc  # noqa: E402

XPCK_MAGIC = b"XPCK"


def list_xpck_names(buf: bytes) -> list[str]:
    """Lit les noms de fichiers contenus dans une archive Level-5 `XPCK` (`.pck`)."""
    if len(buf) < 0x14 or buf[:4] != XPCK_MAGIC:
        raise ValueError(f"magic XPCK invalide : {buf[:4]!r}")
    _, _, fn_off_w, data_off_w, _, _ = struct.unpack_from("<H5H", buf, 4)
    fn_off = fn_off_w << 2
    data_off = data_off_w << 2
    if fn_off >= len(buf) or data_off > len(buf) or fn_off >= data_off:
        raise ValueError("offsets XPCK hors bornes")
    names_blob = l5cc.decompress_l5(buf[fn_off:data_off])
    return [part.decode("ascii", errors="replace") for part in names_blob.split(b"\x00") if part]


def count_yokai_spots(buf: bytes) -> dict[str, int]:
    """Compte `YS_DATA`, `YS_YOKAI` et `YS_NPC` dans `yokaispot_common_0.03c.cfg.bin`."""
    keys = cfgbin.read_key_table(buf)
    counts = {"YS_DATA": 0, "YS_YOKAI": 0, "YS_NPC": 0}
    for _, crc, _ in cfgbin.walk_nodes(buf):
        tag = keys.get(crc, "")
        if tag in counts:
            counts[tag] += 1
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspecte les Yo-kai Spots et les cartes .pck (XPCK) de YKW2.")
    parser.add_argument("--dir", type=Path, default=None, help="dossier contenant yokaispot_common_0.03c.cfg.bin")
    parser.add_argument("--spots", action="store_true", help="résumé des Yo-kai Spots")
    parser.add_argument("--archive", type=Path, default=None, help="archive yw2_a.fa pour lire un .pck de carte")
    parser.add_argument("--map", default=None, help="identifiant de carte (ex. t101g00)")
    args = parser.parse_args(argv)

    if args.spots or (args.dir is not None and args.map is None):
        if args.dir is None:
            parser.error("--dir est requis avec --spots")
        p = args.dir / "yokaispot_common_0.03c.cfg.bin"
        if not p.is_file():
            print(f"Erreur : {p} introuvable", file=sys.stderr)
            return 1
        c = count_yokai_spots(p.read_bytes())
        print(f"yokaispot_common_0.03c.cfg.bin : {c['YS_DATA']} YS_DATA, {c['YS_YOKAI']} YS_YOKAI, {c['YS_NPC']} YS_NPC")

    if args.map is not None:
        if args.archive is None:
            parser.error("--archive est requis avec --map")
        idx = arc0_extract.read_arc0_index(args.archive)
        key = f"data/res/map/{args.map}/{args.map}.pck"
        if key not in idx:
            print(f"Erreur : {key} introuvable dans {args.archive}", file=sys.stderr)
            return 1
        raw = arc0_extract.read_entry(args.archive, idx[key])
        names = list_xpck_names(raw)
        print(f"{key} ({len(raw)} o, {len(names)} fichiers XPCK) :")
        for n in names:
            print(f"  {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
