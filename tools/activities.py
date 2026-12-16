"""Analyse des activités annexes de Yo-kai Watch 2 (Gym, Loterie, Trains, Criminels, Trophées, QR, Mots de passe).

Stdlib Python uniquement. Lit les `.cfg.bin` extraits de `yw2_a.fa`.
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass

try:
    from tools import cfgbin
except ModuleNotFoundError:
    import cfgbin  # type: ignore[no-redef]


@dataclass(frozen=True)
class GymBossRush:
    name: str
    cost_gp: int
    reward_gp: int
    offset: int


@dataclass(frozen=True)
class GymTournament:
    name: str
    cost_gp: int
    reward_gp: int
    offset: int


def _read_fields(buf: bytes, offset: int, nf: int, strings: dict[int, str]) -> list[int | float | str]:
    types = cfgbin.node_field_types(buf, offset, nf)
    voff = cfgbin.node_values_offset(offset, nf)
    out: list[int | float | str] = []
    for idx, ftype in enumerate(types):
        pos = voff + 4 * idx
        if ftype == 0:
            so = cfgbin.i32(buf, pos)
            out.append(strings.get(so, ""))
        elif ftype == 2:
            out.append(cfgbin.f32(buf, pos))
        else:
            out.append(cfgbin.i32(buf, pos))
    return out


def count_tags(buf: bytes) -> dict[str, int]:
    """Retourne `{nom_balise: occurrences}` pour un fichier `.cfg.bin`."""
    keys = cfgbin.read_key_table(buf)
    counts: dict[str, int] = {}
    for _, crc, _ in cfgbin.walk_nodes(buf):
        tag = keys.get(crc, f"0x{crc:08X}")
        counts[tag] = counts.get(tag, 0) + 1
    return counts


def parse_gym(buf: bytes) -> tuple[list[GymBossRush], list[GymTournament]]:
    """Extrait les parcours Boss Rush et les tournois de `gym_config_0.03d.cfg.bin`."""
    keys = cfgbin.read_key_table(buf)
    strings = cfgbin.read_string_table(buf)
    rushes: list[GymBossRush] = []
    tournaments: list[GymTournament] = []
    for off, crc, nf in cfgbin.walk_nodes(buf):
        tag = keys.get(crc, "")
        if tag == "GYM_BOSS_RUSH_INFO" and nf >= 5:
            vals = _read_fields(buf, off, nf, strings)
            rushes.append(GymBossRush(str(vals[1]), int(vals[3]), int(vals[4]), off))
        elif tag == "GYM_TOURNAMENT_INFO" and nf >= 6:
            vals = _read_fields(buf, off, nf, strings)
            tournaments.append(GymTournament(str(vals[2]), int(vals[4]), int(vals[5]), off))
    return rushes, tournaments


ACTIVITY_FILES: list[tuple[str, str, list[str]]] = [
    ("Gym / Club de Sport", "gym_config_0.03d.cfg.bin", ["GYM_BOSS_SINGLE_INFO", "GYM_BOSS_RUSH_INFO", "GYM_TOURNAMENT_INFO", "GYM_TRAINING_COURSE_INFO"]),
    ("Loterie", "lottery_config_0.02.cfg.bin", ["LOTTERY_INFO", "LOTTERY_INFO_RANK", "LOTTERY_INFO_RANK_PRIZE"]),
    ("Tickets à gratter", "scratch_config_0.03.cfg.bin", ["SCRATCH_INFO", "SCRATCH_RATE_DATA", "SCRATCH_INFO_RANK_PRIZE"]),
    ("Trains", "train_config_0.03c.cfg.bin", ["TRAIN_STATION", "TRAIN_DATA", "TRAIN_EVENT_DATA"]),
    ("Yo-kai Criminels (EU)", "wanted_config_EU_0.03a.cfg.bin", ["WANTED_INFO", "WANTED_BONUS_ITEM", "WANTED_MAP_ACT"]),
    ("Trophées", "trophy_config_0.03g.cfg.bin", ["TROPHY_INFO"]),
    ("QR Codes", "qr_config_0.04b.cfg.bin", ["QR2_INFO", "QR1_INFO"]),
    ("Mots de passe", "password_config_0.01b.cfg.bin", ["PASSWORD_INFO"]),
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspecte les tables d'activités annexes de YKW2.")
    parser.add_argument("--dir", required=True, help="Dossier contenant les .cfg.bin extraits")
    parser.add_argument("--summary", action="store_true", help="Résumé de toutes les tables annexes")
    parser.add_argument("--gym", action="store_true", help="Liste les Boss Rush et tournois du Club de Sport")
    args = parser.parse_args(argv)

    if not args.summary and not args.gym:
        args.summary = True

    if args.summary:
        for label, fname, key_tags in ACTIVITY_FILES:
            path = os.path.join(args.dir, fname)
            if not os.path.exists(path):
                print(f"[absent] {label} ({fname})")
                continue
            with open(path, "rb") as fh:
                counts = count_tags(fh.read())
            parts = ", ".join(f"{t}={counts.get(t, 0)}" for t in key_tags)
            print(f"{label:24s} ({fname}): {parts}")

    if args.gym:
        gpath = os.path.join(args.dir, "gym_config_0.03d.cfg.bin")
        if not os.path.exists(gpath):
            print(f"Erreur : {gpath} introuvable", file=sys.stderr)
            return 1
        with open(gpath, "rb") as fh:
            rushes, tournaments = parse_gym(fh.read())
        print(f"\nBoss Rush ({len(rushes)}) :")
        for r in rushes:
            print(f"  @0x{r.offset:04X}  {r.name:12s}  coût={r.cost_gp:3d} GP  récompense={r.reward_gp:5d} GP")
        print(f"\nTournois ({len(tournaments)}) :")
        for t in tournaments:
            print(f"  @0x{t.offset:04X}  {t.name:14s}  coût={t.cost_gp:3d} GP  récompense={t.reward_gp:5d} GP")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
