"""Lecture des objets (`item_config_0.04b`), fusions (`combine_config`) et boutiques (`shop_shp*`).

Usage :
    python tools/items.py --dir /chemin/vers/extracted --summary
    python tools/items.py --dir /chemin/vers/extracted --fusions
    python tools/items.py --archive yw2_a.fa --dir /chemin/vers/extracted --shops

Aucune dépendance (stdlib Python uniquement).
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.arc0_extract import read_arc0_index, read_entry  # noqa: E402
from tools.capsule import build_name_resolver  # noqa: E402
from tools.cfgbin import node_values_offset, read_key_table, u32, walk_nodes  # noqa: E402

ITEM_CATEGORIES = (
    "ITEM_EQUIPMENT",
    "ITEM_SOUL",
    "ITEM_CONSUME",
    "ITEM_IMPORTANT",
    "ITEM_CREATURE",
)


@dataclass(frozen=True)
class ItemRecord:
    offset: int
    category: str
    item_id: int
    name_id: int
    max_stack: int
    sell_price: int
    buy_price: int


@dataclass(frozen=True)
class CombineRecipe:
    offset: int
    kind_a: int
    id_a: int
    kind_b: int
    id_b: int
    kind_result: int
    id_result: int
    combine_id: int
    flag: int


@dataclass(frozen=True)
class ShopEntry:
    offset: int
    item_id: int
    fields: tuple[int, ...]


@dataclass(frozen=True)
class ShopData:
    name: str
    items: tuple[ShopEntry, ...]
    condition_count: int


def parse_items(buf: bytes) -> list[ItemRecord]:
    """Parse `item_config_0.04b.cfg.bin` -> liste des objets des 5 catégories."""
    keys = read_key_table(buf)
    out: list[ItemRecord] = []
    for off, tag, fcnt in walk_nodes(buf):
        tname = keys.get(tag, "")
        if tname in ITEM_CATEGORIES and fcnt >= 12:
            voff = node_values_offset(off, fcnt)
            vals = [u32(buf, voff + i * 4) for i in range(12)]
            out.append(
                ItemRecord(
                    offset=off,
                    category=tname,
                    item_id=vals[0],
                    name_id=vals[1],
                    max_stack=vals[6],
                    sell_price=vals[10],
                    buy_price=vals[11],
                )
            )
    return out


def parse_combines(buf: bytes) -> list[CombineRecipe]:
    """Parse `combine_config.cfg.bin` -> liste des recettes `COMBINE_INFO`."""
    keys = read_key_table(buf)
    out: list[CombineRecipe] = []
    for off, tag, fcnt in walk_nodes(buf):
        if keys.get(tag) == "COMBINE_INFO" and fcnt >= 8:
            voff = node_values_offset(off, fcnt)
            v = [u32(buf, voff + i * 4) for i in range(8)]
            out.append(
                CombineRecipe(
                    offset=off,
                    kind_a=v[0],
                    id_a=v[1],
                    kind_b=v[2],
                    id_b=v[3],
                    kind_result=v[4],
                    id_result=v[5],
                    combine_id=v[6],
                    flag=v[7],
                )
            )
    return out


def parse_shop(buf: bytes, name: str = "") -> ShopData:
    """Parse un fichier `shop_shp*.cfg.bin`."""
    keys = read_key_table(buf)
    items: list[ShopEntry] = []
    conds = 0
    for off, tag, fcnt in walk_nodes(buf):
        tname = keys.get(tag, "")
        if tname == "SHOP_CONFIG_INFO" and fcnt >= 1:
            voff = node_values_offset(off, fcnt)
            vals = tuple(u32(buf, voff + i * 4) for i in range(fcnt))
            items.append(ShopEntry(offset=off, item_id=vals[0], fields=vals))
        elif tname == "SHOP_VALID_CONDITION":
            conds += 1
    return ShopData(name=name, items=tuple(items), condition_count=conds)


def parse_shops_from_archive(archive: str | Path) -> list[ShopData]:
    """Lit toutes les boutiques `data/res/shop/shop_shp*.cfg.bin` dans `yw2_a.fa`."""
    idx = read_arc0_index(archive, verify_crc=False)
    shops: list[ShopData] = []
    for name in sorted(k for k in idx if "shop/shop_shp" in k and k.endswith(".cfg.bin")):
        shops.append(parse_shop(read_entry(archive, idx[name]), name=Path(name).name))
    return shops


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", type=Path, required=True, help="dossier contenant les .cfg.bin extraits")
    parser.add_argument("--archive", type=Path, default=None, help="archive yw2_a.fa pour lister les 91 boutiques")
    parser.add_argument("--summary", action="store_true", help="résumé quantitatif")
    parser.add_argument("--fusions", action="store_true", help="afficher les 99 fusions")
    parser.add_argument("--shops", action="store_true", help="afficher les 91 boutiques (nécessite --archive)")
    args = parser.parse_args(argv)

    if not args.dir.is_dir():
        print(f"Erreur : dossier introuvable : {args.dir}", file=sys.stderr)
        return 1
    try:
        names = build_name_resolver(args.dir)
        items = parse_items((args.dir / "item_config_0.04b.cfg.bin").read_bytes())
        combines = parse_combines((args.dir / "combine_config.cfg.bin").read_bytes())
    except FileNotFoundError as exc:
        print(f"Erreur : fichier requis introuvable : {exc.filename}", file=sys.stderr)
        return 1

    if args.summary or not (args.fusions or args.shops):
        cats = Counter(it.category for it in items)
        print(f"Objets : {len(items)} au total -> {dict(cats)}")
        ck = Counter((r.kind_a, r.kind_b, r.kind_result) for r in combines)
        print(
            f"Fusions : {len(combines)} au total "
            f"(Yo-kai+Objet={ck[(0, 1, 0)]}, Objet+Objet={ck[(1, 1, 1)]}, Yo-kai+Yo-kai={ck[(0, 0, 0)]})"
        )

    if args.fusions:
        for r in combines:
            a = names.get(r.id_a, f"0x{r.id_a:08X}")
            b = names.get(r.id_b, f"0x{r.id_b:08X}")
            res = names.get(r.id_result, f"0x{r.id_result:08X}")
            print(f"@0x{r.offset:04X}  {a} + {b} -> {res}")

    if args.shops:
        if args.archive is None:
            parser.error("--archive est requis avec --shops")
        shops = parse_shops_from_archive(args.archive)
        tot_items = sum(len(s.items) for s in shops)
        tot_conds = sum(s.condition_count for s in shops)
        print(f"Boutiques : {len(shops)} fichiers, {tot_items} articles, {tot_conds} conditions")
        for s in shops[:15]:
            sample = ", ".join(names.get(e.item_id, f"0x{e.item_id:08X}") for e in s.items[:3])
            print(f"  {s.name:<32} ({len(s.items):>2} articles, {s.condition_count:>2} cond.) : {sample}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
