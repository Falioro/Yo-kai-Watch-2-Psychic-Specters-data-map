"""Calcul exact EXP / Argent de combat (`0x0055CA74`, `0x0055CEEC`) et inspection des règles IA (`battle_ai_0.01`).

Stdlib Python uniquement.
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


@dataclass(frozen=True)
class GambitRule:
    offset: int
    condition_crc: int
    atk_mult: int
    tech_mult: int
    insp_mult: int
    guard_mult: int
    flag: int


def calc_battle_exp(base_exp: int, level: int, fixed_flag: bool = False) -> int:
    """Formule exacte d'EXP gagnée prouvée à `0x0055CA74..0x0055CAD0`."""
    if fixed_flag or base_exp > 100:
        return base_exp
    if base_exp > 80:
        return int((level * level * base_exp) / 10.0 + base_exp / 10.0 + level)
    return int((level * level * base_exp) / 500.0 + base_exp / 20.0 + level)


def calc_battle_money(base_money: int, level: int, fixed_flag: bool = False) -> int:
    """Formule exacte d'Argent gagné prouvée à `0x0055CEEC..0x0055CF48`."""
    if fixed_flag or base_money > 100:
        return base_money
    if base_money > 80:
        return int((level * level * base_money) / 10.0 + base_money / 10.0 + level)
    return int((level * level * base_money) / 1000.0 + base_money / 1.5 + level)


def parse_battle_ai(buf: bytes) -> tuple[int, list[GambitRule]]:
    """Lit `battle_ai_0.01.cfg.bin` -> `(nb_gambit_profiles, regles)`."""
    keys = cfgbin.read_key_table(buf)
    strs = cfgbin.read_string_table(buf)
    profiles = 0
    rules: list[GambitRule] = []
    for off, crc, nf in cfgbin.walk_nodes(buf):
        tag = keys.get(crc)
        if tag == "BTL_AI_GAMBIT_INFO":
            profiles += 1
        elif tag == "BTL_AI_GAMBIT_DATA" and nf >= 6:
            v = cfgbin.node_values(buf, off, nf, strs)
            rules.append(
                GambitRule(
                    offset=off,
                    condition_crc=int(v[0]) & 0xFFFFFFFF,
                    atk_mult=int(v[1]),
                    tech_mult=int(v[2]),
                    insp_mult=int(v[3]),
                    guard_mult=int(v[4]),
                    flag=int(v[5]),
                )
            )
    return profiles, rules


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Calcule EXP/Argent de combat et inspecte battle_ai_0.01.cfg.bin.")
    parser.add_argument("--dir", type=Path, default=None, help="dossier contenant battle_ai_0.01.cfg.bin")
    parser.add_argument("--base-exp", type=int, default=None, help="valeur de base EXP du Yo-kai vaincu")
    parser.add_argument("--base-money", type=int, default=None, help="valeur de base Argent du Yo-kai vaincu")
    parser.add_argument("--level", type=int, default=50, help="niveau du Yo-kai vaincu (défaut: 50)")
    args = parser.parse_args(argv)

    if args.base_exp is not None:
        print(f"EXP (B={args.base_exp}, Lv={args.level}) = {calc_battle_exp(args.base_exp, args.level)}")
    if args.base_money is not None:
        print(f"Argent (B={args.base_money}, Lv={args.level}) = {calc_battle_money(args.base_money, args.level)}")

    if args.dir is not None:
        p = args.dir / "battle_ai_0.01.cfg.bin"
        if not p.is_file():
            print(f"Erreur : {p} introuvable", file=sys.stderr)
            return 1
        profiles, rules = parse_battle_ai(p.read_bytes())
        print(f"battle_ai_0.01.cfg.bin : {profiles} profils BTL_AI_GAMBIT_INFO, {len(rules)} règles BTL_AI_GAMBIT_DATA")
        for r in rules[:10]:
            print(
                f"  @0x{r.offset:04X} cond=0x{r.condition_crc:08X}  "
                f"Att=×{r.atk_mult/100:.2f} Tech=×{r.tech_mult/100:.2f} "
                f"Env=×{r.insp_mult/100:.2f} Garde=×{r.guard_mult/100:.2f}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
