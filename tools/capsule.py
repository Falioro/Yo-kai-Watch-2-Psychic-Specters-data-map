"""Lecture des tables du Bingo-kai (`capsule_config_0.03` & `capsule_machine_config_0.03`).

Usage :
    python tools/capsule.py --dir /chemin/vers/extracted --machines
    python tools/capsule.py --dir /chemin/vers/extracted --pool 0x4742B5C2

Aucune dépendance (stdlib Python uniquement).
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.cfgbin import (  # noqa: E402
    i32,
    node_field_types,
    node_values_offset,
    read_key_table,
    read_string_table,
    u32,
    walk_nodes,
)


@dataclass(frozen=True)
class CapsuleItem:
    offset: int
    item_hash: int
    kind: int
    reward_id: int
    weights: tuple[int, int, int, int, int]


@dataclass(frozen=True)
class RateEntry:
    capsule_hash: int
    weight: int
    extra1: int
    extra2: int


@dataclass(frozen=True)
class RatePool:
    offset: int
    pool_id: int
    pool_index: int
    entries: tuple[RateEntry, ...]

    @property
    def total_weight(self) -> int:
        return sum(e.weight for e in self.entries)


@dataclass(frozen=True)
class MachineCoin:
    offset: int
    coin_item_id: int
    play_coins: int
    pool_id: int
    flags: int


@dataclass(frozen=True)
class CapsuleMachine:
    offset: int
    machine_id: int
    coins: tuple[MachineCoin, ...]


def parse_capsule_config(buf: bytes) -> tuple[dict[int, CapsuleItem], dict[int, RatePool]]:
    """Parse `capsule_config_0.03.cfg.bin` -> `(items_by_hash, pools_by_id)`."""
    keys = read_key_table(buf)
    items: dict[int, CapsuleItem] = {}
    pools: dict[int, RatePool] = {}
    cur_pool_meta: tuple[int, int, int] | None = None
    cur_entries: list[RateEntry] = []

    def flush_pool() -> None:
        nonlocal cur_pool_meta, cur_entries
        if cur_pool_meta is not None:
            off, pid, pidx = cur_pool_meta
            pools[pid] = RatePool(
                offset=off, pool_id=pid, pool_index=pidx, entries=tuple(cur_entries)
            )
            cur_pool_meta = None
            cur_entries = []

    for off, tag, fcnt in walk_nodes(buf):
        tname = keys.get(tag, "")
        voff = node_values_offset(off, fcnt)
        if tname == "CAPSULE_ITEM_INFO" and fcnt >= 11:
            vals = [u32(buf, voff + i * 4) for i in range(11)]
            items[vals[0]] = CapsuleItem(
                offset=off,
                item_hash=vals[0],
                kind=vals[1],
                reward_id=vals[2],
                weights=(vals[6], vals[7], vals[8], vals[9], vals[10]),
            )
        elif tname == "CAPSULE_RATE_INFO" and fcnt >= 2:
            flush_pool()
            cur_pool_meta = (off, u32(buf, voff), u32(buf, voff + 4))
        elif tname == "CAPSULE_RATE_INFO_DATA" and fcnt >= 4 and cur_pool_meta is not None:
            cur_entries.append(
                RateEntry(
                    capsule_hash=u32(buf, voff),
                    weight=u32(buf, voff + 4),
                    extra1=u32(buf, voff + 8),
                    extra2=u32(buf, voff + 12),
                )
            )
    flush_pool()
    return items, pools


def parse_machine_config(buf: bytes) -> list[CapsuleMachine]:
    """Parse `capsule_machine_config_0.03.cfg.bin` -> liste des machines."""
    keys = read_key_table(buf)
    machines: list[CapsuleMachine] = []
    cur_meta: tuple[int, int] | None = None
    cur_coins: list[MachineCoin] = []

    def flush() -> None:
        nonlocal cur_meta, cur_coins
        if cur_meta is not None:
            machines.append(
                CapsuleMachine(offset=cur_meta[0], machine_id=cur_meta[1], coins=tuple(cur_coins))
            )
            cur_meta = None
            cur_coins = []

    for off, tag, fcnt in walk_nodes(buf):
        tname = keys.get(tag, "")
        voff = node_values_offset(off, fcnt)
        if tname == "CAPSULE_MACHINE_CONFIG_INFO" and fcnt >= 1:
            flush()
            cur_meta = (off, u32(buf, voff))
        elif tname == "CAPSULE_MACHINE_CONFIG_INFO_DATA" and fcnt >= 4 and cur_meta is not None:
            cur_coins.append(
                MachineCoin(
                    offset=off,
                    coin_item_id=u32(buf, voff),
                    play_coins=u32(buf, voff + 4),
                    pool_id=u32(buf, voff + 8),
                    flags=u32(buf, voff + 12),
                )
            )
    flush()
    return machines


def _load_noun_map(path: Path) -> dict[int, str]:
    if not path.is_file():
        return {}
    buf = path.read_bytes()
    keys = read_key_table(buf)
    strs = read_string_table(buf)
    out: dict[int, str] = {}
    for off, tag, fcnt in walk_nodes(buf):
        if keys.get(tag) == "NOUN_INFO":
            voff = node_values_offset(off, fcnt)
            tid = u32(buf, voff)
            for idx, ft in enumerate(node_field_types(buf, off, fcnt)):
                if ft == 0:
                    soff = i32(buf, voff + idx * 4)
                    if soff in strs:
                        out[tid] = strs[soff]
                        break
    return out


def build_name_resolver(extracted_dir: Path) -> dict[int, str]:
    """Construit `{reward_or_coin_id: nom_fr}` si les tables de texte sont présentes."""
    ctext = _load_noun_map(extracted_dir / "chara_text_fr.cfg.bin")
    itext = _load_noun_map(extracted_dir / "item_text_fr.cfg.bin")
    resolved: dict[int, str] = {}

    cb_path = extracted_dir / "chara_base_0.04c.cfg.bin"
    cp_path = extracted_dir / "chara_param_0.03a.cfg.bin"
    if cb_path.is_file() and cp_path.is_file():
        cb = cb_path.read_bytes()
        cbk = read_key_table(cb)
        base_names: dict[int, str] = {}
        for off, tag, fcnt in walk_nodes(cb):
            if cbk.get(tag) == "CHARA_BASE_YOKAI_INFO":
                voff = node_values_offset(off, fcnt)
                vals = [u32(cb, voff + i * 4) for i in range(fcnt)]
                nm = next((ctext[v] for v in vals if v in ctext), None)
                if nm:
                    base_names[vals[0]] = nm
        cp = cp_path.read_bytes()
        cpk = read_key_table(cp)
        for off, tag, fcnt in walk_nodes(cp):
            if cpk.get(tag) == "CHARA_PARAM_INFO":
                voff = node_values_offset(off, fcnt)
                pid, bid = u32(cp, voff), u32(cp, voff + 4)
                if bid in base_names:
                    resolved[pid] = base_names[bid]

    ic_path = extracted_dir / "item_config_0.04b.cfg.bin"
    if ic_path.is_file():
        ic = ic_path.read_bytes()
        ick = read_key_table(ic)
        for off, tag, fcnt in walk_nodes(ic):
            if ick.get(tag) in (
                "ITEM_CONSUME",
                "ITEM_EQUIPMENT",
                "ITEM_IMPORTANT",
                "ITEM_CREATURE",
                "ITEM_SOUL",
            ):
                voff = node_values_offset(off, fcnt)
                vals = [u32(ic, voff + i * 4) for i in range(fcnt)]
                nm = next((itext[v] for v in vals[1:] if v in itext), None)
                if nm:
                    resolved[vals[0]] = nm

    return resolved


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", type=Path, required=True, help="dossier contenant les .cfg.bin extraits")
    parser.add_argument("--machines", action="store_true", help="lister les 8 machines et leurs pièces")
    parser.add_argument("--pool", help="afficher le détail d'un pool (ex. 0x4742B5C2)")
    args = parser.parse_args(argv)

    items, pools = parse_capsule_config((args.dir / "capsule_config_0.03.cfg.bin").read_bytes())
    machines = parse_machine_config((args.dir / "capsule_machine_config_0.03.cfg.bin").read_bytes())
    names = build_name_resolver(args.dir)

    if args.machines:
        for idx, m in enumerate(machines):
            print(f"Machine #{idx} @0x{m.offset:03X} id=0x{m.machine_id:08X} ({len(m.coins)} pièces)")
            for c in m.coins:
                label = names.get(c.coin_item_id, f"PlayCoins({c.play_coins})" if c.coin_item_id == 0 else f"0x{c.coin_item_id:08X}")
                pool = pools.get(c.pool_id)
                n_items = len(pool.entries) if pool else 0
                tot = pool.total_weight if pool else 0
                print(f"  {label:<26} -> pool 0x{c.pool_id:08X} ({n_items:>2} lots, somme poids={tot})")
        return 0

    if args.pool:
        pid = int(args.pool, 0)
        pool = pools.get(pid)
        if pool is None:
            print(f"pool 0x{pid:08X} introuvable", file=sys.stderr)
            return 1
        tot = pool.total_weight or 1
        print(f"Pool 0x{pid:08X} @0x{pool.offset:05X} ({len(pool.entries)} lots, somme={pool.total_weight}):")
        for e in pool.entries:
            ci = items.get(e.capsule_hash)
            rname = names.get(ci.reward_id, f"0x{ci.reward_id:08X}") if ci else f"0x{e.capsule_hash:08X}"
            pct = 100.0 * e.weight / tot
            print(f"  {pct:6.2f}% (poids {e.weight:>3})  {rname}")
        return 0

    print(f"{len(machines)} machines, {len(items)} lots CAPSULE_ITEM_INFO, {len(pools)} tables CAPSULE_RATE_INFO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
