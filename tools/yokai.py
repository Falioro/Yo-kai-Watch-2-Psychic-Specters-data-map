"""Inspecteur complet de fiches Yo-kai (stats, résistances, capacités par coup, drops, amitié, évolutions, tribu Perfide).

Stdlib Python uniquement. Lit les `.cfg.bin` extraits de `yw2_a.fa` et `yw2_lg_fr.fa`.
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import cfgbin  # noqa: E402

RANKS = ("E", "D", "C", "B", "A", "S")
TRIBES = {
    0: "Boss/PNJ",
    1: "Vaillants",
    2: "Mystérieux",
    3: "Costauds",
    4: "Mignons",
    5: "Bienveillants",
    6: "Sombres",
    7: "Sinistres",
    8: "Insaisissables",
    9: "Perfides",
}
ELEM_NAMES = ("Feu", "Glace", "Terre", "Foudre", "Eau", "Vent")
BEFRIEND_PCT = {
    0: "0 % (non recrutable)",
    1: "12,5 % (1/8)",
    2: "6,25 % (1/16)",
    3: "3,13 % (1/32)",
    4: "1,56 % (1/64)",
    5: "0,78 % (1/128)",
    6: "0,39 % (1/256)",
    7: "0,20 % (1/512)",
    8: "0,10 % (1/1024)",
}


@dataclass(frozen=True)
class YokaiBase:
    offset: int
    base_id: int
    name_id: int
    rank: int
    is_rare: bool
    is_legend: bool
    fav_food: int
    hate_food: int
    tribe_id: int


@dataclass(frozen=True)
class YokaiParam:
    offset: int
    param_id: int
    base_id: int
    stats_lv1: tuple[int, int, int, int, int]
    stats_lv99: tuple[int, int, int, int, int]
    cmd_ids: tuple[int, int, int, int, int]  # atk, tech, insp, guard, soultimate
    weights: tuple[int, int, int, int]  # atk, tech, insp, guard
    loaf_rate: int
    elem_res: tuple[float, float, float, float, float, float]
    ability_id: int
    base_money: int
    base_exp: int
    drop1: tuple[int, int]
    drop2: tuple[int, int]
    exp_curve: int
    befriend_class: int
    evolve_index: int


def load_text_map(path: Path) -> dict[int, str]:
    if not path.is_file():
        return {}
    buf = path.read_bytes()
    keys = cfgbin.read_key_table(buf)
    strs = cfgbin.read_string_table(buf)
    out: dict[int, str] = {}
    for off, crc, nf in cfgbin.walk_nodes(buf):
        tag = keys.get(crc, "")
        if tag == "NOUN_INFO" and nf >= 6:
            v = cfgbin.node_values(buf, off, nf, strs)
            out[int(v[0]) & 0xFFFFFFFF] = str(v[5])
        elif tag == "TEXT_INFO" and nf >= 3:
            v = cfgbin.node_values(buf, off, nf, strs)
            out.setdefault(int(v[0]) & 0xFFFFFFFF, str(v[2]))
    return out


def parse_chara_base(buf: bytes) -> dict[int, YokaiBase]:
    keys = cfgbin.read_key_table(buf)
    strs = cfgbin.read_string_table(buf)
    out: dict[int, YokaiBase] = {}
    for off, crc, nf in cfgbin.walk_nodes(buf):
        if keys.get(crc) == "CHARA_BASE_YOKAI_INFO" and nf >= 25:
            v = cfgbin.node_values(buf, off, nf, strs)
            bid = int(v[0]) & 0xFFFFFFFF
            out[bid] = YokaiBase(
                offset=off,
                base_id=bid,
                name_id=int(v[4]) & 0xFFFFFFFF,
                rank=int(v[14]),
                is_rare=bool(v[15]),
                is_legend=bool(v[16]),
                fav_food=int(v[17]),
                hate_food=int(v[18]),
                tribe_id=int(v[24]),
            )
    return out


def parse_chara_param(buf: bytes) -> tuple[list[YokaiParam], list[tuple[int, int]]]:
    keys = cfgbin.read_key_table(buf)
    strs = cfgbin.read_string_table(buf)
    params: list[YokaiParam] = []
    evolves: list[tuple[int, int]] = []
    for off, crc, nf in cfgbin.walk_nodes(buf):
        tag = keys.get(crc)
        if tag == "CHARA_PARAM_INFO" and nf >= 49:
            v = cfgbin.node_values(buf, off, nf, strs)
            params.append(
                YokaiParam(
                    offset=off,
                    param_id=int(v[0]) & 0xFFFFFFFF,
                    base_id=int(v[1]) & 0xFFFFFFFF,
                    stats_lv1=(int(v[2]), int(v[3]), int(v[4]), int(v[5]), int(v[6])),
                    stats_lv99=(int(v[7]), int(v[8]), int(v[9]), int(v[10]), int(v[11])),
                    cmd_ids=(
                        int(v[13]) & 0xFFFFFFFF,
                        int(v[15]) & 0xFFFFFFFF,
                        int(v[17]) & 0xFFFFFFFF,
                        int(v[19]) & 0xFFFFFFFF,
                        int(v[28]) & 0xFFFFFFFF,
                    ),
                    weights=(int(v[14]), int(v[16]), int(v[18]), int(v[20])),
                    loaf_rate=int(v[21]),
                    elem_res=(
                        float(v[22]),
                        float(v[23]),
                        float(v[24]),
                        float(v[25]),
                        float(v[26]),
                        float(v[27]),
                    ),
                    ability_id=int(v[30]) & 0xFFFFFFFF,
                    base_money=int(v[33]),
                    base_exp=int(v[34]),
                    drop1=(int(v[36]) & 0xFFFFFFFF, int(v[37])),
                    drop2=(int(v[38]) & 0xFFFFFFFF, int(v[39])),
                    exp_curve=int(v[40]),
                    befriend_class=int(v[42]),
                    evolve_index=int(v[48]),
                )
            )
        elif tag == "CHARA_EVOLVE_INFO" and nf >= 2:
            v = cfgbin.node_values(buf, off, nf, strs)
            evolves.append((int(v[0]), int(v[1]) & 0xFFFFFFFF))
    return params, evolves


def parse_commands(cmd_buf: bytes, skill_buf: bytes) -> dict[int, tuple[int, int, int]]:
    """Retourne `{command_id: (name_id, hits, power_per_hit)}`."""
    sk_k, sk_s = cfgbin.read_key_table(skill_buf), cfgbin.read_string_table(skill_buf)
    skill_powers: list[int] = [
        int(cfgbin.node_values(skill_buf, off, nf, sk_s)[5])
        for off, crc, nf in cfgbin.walk_nodes(skill_buf)
        if sk_k.get(crc) == "SKILL_CONFIG_INFO" and nf >= 6
    ]
    ck, cs = cfgbin.read_key_table(cmd_buf), cfgbin.read_string_table(cmd_buf)
    out: dict[int, tuple[int, int, int]] = {}
    for off, crc, nf in cfgbin.walk_nodes(cmd_buf):
        if ck.get(crc) == "BATTLE_COMMAND_INFO" and nf >= 16:
            v = cfgbin.node_values(cmd_buf, off, nf, cs)
            cid = int(v[0]) & 0xFFFFFFFF
            sidx = int(v[15])
            pwr = skill_powers[sidx] if 0 <= sidx < len(skill_powers) else 0
            out[cid] = (int(v[1]) & 0xFFFFFFFF, int(v[5]), pwr)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspecte les fiches complètes Yo-kai de YKW2.")
    parser.add_argument("--dir", type=Path, required=True, help="dossier contenant les .cfg.bin extraits")
    parser.add_argument("--name", default=None, help="filtrer par nom FR (ex. 'Jibanyan')")
    parser.add_argument("--tribe", type=int, default=None, help="lister les Yo-kai d'une tribu (1..9, 9=Perfides)")
    parser.add_argument("--evolutions", action="store_true", help="lister les 39 évolutions par niveau")
    args = parser.parse_args(argv)

    if not args.dir.is_dir():
        print(f"Erreur : dossier introuvable : {args.dir}", file=sys.stderr)
        return 1

    try:
        bases = parse_chara_base((args.dir / "chara_base_0.04c.cfg.bin").read_bytes())
        params, evolves = parse_chara_param((args.dir / "chara_param_0.03a.cfg.bin").read_bytes())
    except FileNotFoundError as exc:
        print(f"Erreur : fichier requis introuvable : {exc.filename}", file=sys.stderr)
        return 1

    chara_names = load_text_map(args.dir / "chara_text_fr.cfg.bin")
    skill_names = load_text_map(args.dir / "skill_text_fr.cfg.bin")
    ability_names = load_text_map(args.dir / "chara_ability_text_fr.cfg.bin")
    item_names = load_text_map(args.dir / "item_text_fr.cfg.bin")

    cmds: dict[int, tuple[int, int, int]] = {}
    if (args.dir / "battle_command_0.04d.cfg.bin").is_file() and (args.dir / "skill_config_0.03p.cfg.bin").is_file():
        cmds = parse_commands(
            (args.dir / "battle_command_0.04d.cfg.bin").read_bytes(),
            (args.dir / "skill_config_0.03p.cfg.bin").read_bytes(),
        )

    param_by_id = {p.param_id: p for p in params}

    if args.evolutions:
        print(f"Évolutions par niveau ({len(evolves)}) :")
        for p in params:
            if 0 <= p.evolve_index < len(evolves):
                lv, target_pid = evolves[p.evolve_index]
                src_b = bases.get(p.base_id)
                dst_p = param_by_id.get(target_pid)
                dst_b = bases.get(dst_p.base_id) if dst_p else None
                src_nm = chara_names.get(src_b.name_id, f"0x{p.param_id:08X}") if src_b else f"0x{p.param_id:08X}"
                dst_nm = chara_names.get(dst_b.name_id, f"0x{target_pid:08X}") if dst_b else f"0x{target_pid:08X}"
                print(f"  {src_nm:<20} --(Nv.{lv:2d})--> {dst_nm}")
        return 0

    if args.tribe is not None:
        matched = [b for b in bases.values() if b.tribe_id == args.tribe]
        print(f"Tribu {args.tribe} ({TRIBES.get(args.tribe, '?')}) : {len(matched)} Yo-kai")
        for b in matched:
            nm = chara_names.get(b.name_id, f"0x{b.base_id:08X}")
            rk = RANKS[b.rank] if 0 <= b.rank < len(RANKS) else "?"
            print(f"  @0x{b.offset:05X}  [{rk}] {nm}")
        return 0

    needle = args.name.lower() if args.name else None
    shown = 0
    for p in params:
        b = bases.get(p.base_id)
        if b is None:
            continue
        nm = chara_names.get(b.name_id, f"0x{b.base_id:08X}")
        if needle and needle not in nm.lower():
            continue
        rk = RANKS[b.rank] if 0 <= b.rank < len(RANKS) else "?"
        tr = TRIBES.get(b.tribe_id, str(b.tribe_id))
        print(f"=== {nm} [Rang {rk}, {tr}] (@0x{p.offset:05X}) ===")
        print(f"  Stats Lv.1  : PV={p.stats_lv1[0]} FOR={p.stats_lv1[1]} ESP={p.stats_lv1[2]} DÉF={p.stats_lv1[3]} VIT={p.stats_lv1[4]}")
        print(f"  Stats Lv.99 : PV={p.stats_lv99[0]} FOR={p.stats_lv99[1]} ESP={p.stats_lv99[2]} DÉF={p.stats_lv99[3]} VIT={p.stats_lv99[4]}")
        res_s = ", ".join(f"{ELEM_NAMES[i]}=×{p.elem_res[i]:.1f}" for i in range(6))
        print(f"  Résistances : {res_s}")
        print(f"  Poids IA    : Att={p.weights[0]} Tech={p.weights[1]} Env={p.weights[2]} Garde={p.weights[3]} (flemme={p.loaf_rate})")
        for lbl, cid in zip(("Attaque", "Technique", "Envoûtement", "Âmultime"), (p.cmd_ids[0], p.cmd_ids[1], p.cmd_ids[2], p.cmd_ids[4])):
            if cid in cmds:
                nid, hits, pwr = cmds[cid]
                snm = skill_names.get(nid, f"0x{cid:08X}")
                print(f"  {lbl:<11s} : {snm} ({hits} coup(s), puiss={pwr})")
        print(f"  Talent      : {ability_names.get(p.ability_id, f'0x{p.ability_id:08X}')}")
        print(f"  Amitié      : classe {p.befriend_class} -> {BEFRIEND_PCT.get(p.befriend_class, '?')} | Nourriture aimée={b.fav_food}, détestée={b.hate_food}")
        d1 = item_names.get(p.drop1[0], f"0x{p.drop1[0]:08X}")
        d2 = item_names.get(p.drop2[0], f"0x{p.drop2[0]:08X}")
        print(f"  Drops / EXP : {d1} ({p.drop1[1]} %), {d2} ({p.drop2[1]} %) | Base EXP={p.base_exp}, Argent={p.base_money}, Courbe={p.exp_curve}")
        shown += 1
        if shown >= 5 and needle is None:
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
