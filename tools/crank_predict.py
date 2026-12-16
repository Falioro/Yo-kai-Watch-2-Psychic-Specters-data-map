"""Prédicteur exact des tirages du Bingo-kai de Yo-kai Watch 2 (`FUN_0040b81c`).

Algorithme prouvé au bit près par décompilation C (Ghidra headless) de
`ywCLoopCapsule::draw` (`0x0040B81C`) et `0x00674668` :

1. Chaque `CAPSULE_RATE_INFO` possède un `pool_index` (`field[1]`). Son état
   Xorshift128 (4 × `u32` = `x, y, z, w`) est stocké dans le slot
   `slot = pool_index - 1` (ou `0x3C = 60` par défaut / Bingo-kai Oni) sous
   `*(*(0x0081524C) + 0x10)` (lu par `0x006496A0`, écrit par `0x004742A8`).
2. Sélection du lot :
       roll = (state[3] % total_weight) + 1
   On accumule les poids des entrées `CAPSULE_RATE_INFO_DATA` du pool jusqu'à
   `cumul >= roll`.
3. Avancement de l'état : 1 pas Xorshift128 (`0x0061E028`).
4. Couleur de la capsule :
       color_roll = (new_state[3] % sum(weights)) + 1
   sur les 5 poids `CAPSULE_ITEM_INFO.fields[6..10]` (sans réavancer l'état).

Usage :
    python tools/crank_predict.py --dir /chemin/vers/extracted \\
        --pool 0x4742B5C2 --state 0x12345678 0x23456789 0x3456789A 0x456789AB --count 10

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

from tools.capsule import (  # noqa: E402
    CapsuleItem,
    RatePool,
    build_name_resolver,
    parse_capsule_config,
)
from tools.rng import Xorshift128  # noqa: E402

CAPSULE_COLORS = ("Grise", "Bleue", "Rouge", "Dorée", "Noire")


@dataclass(frozen=True)
class CrankDraw:
    step: int
    roll: int
    total_weight: int
    capsule_hash: int
    reward_id: int
    color_index: int
    state_before: tuple[int, int, int, int]
    state_after: tuple[int, int, int, int]


def slot_for_pool(pool: RatePool) -> int:
    """Retourne l'index de slot sauvegarde (`0x0040B81C`, lignes 1343–1348)."""
    return 0x3C if pool.pool_index < 1 else pool.pool_index - 1


def _pick_color(weights: tuple[int, int, int, int, int], w_val: int) -> int:
    tot = sum(weights)
    if tot <= 0:
        return -1
    roll = (w_val % tot) + 1
    cumul = 0
    for idx, weight in enumerate(weights):
        cumul += weight
        if weight > 0 and roll <= cumul:
            return idx
    return -1


def predict_pool(
    pool: RatePool,
    items: dict[int, CapsuleItem],
    state: tuple[int, int, int, int],
    count: int = 10,
) -> list[CrankDraw]:
    """Prédit les `count` prochains tirages d'un pool à partir de `state = (x, y, z, w)`."""
    rng = Xorshift128(*state)
    tot = pool.total_weight
    if tot <= 0:
        return []
    draws: list[CrankDraw] = []
    for step in range(1, count + 1):
        before = (rng.state[0], rng.state[1], rng.state[2], rng.state[3])
        # 0x00674668 lit state[3] SANS avancer l'état, puis +1
        roll = (rng.state[3] % tot) + 1
        chosen_hash = pool.entries[-1].capsule_hash
        cumul = 0
        for entry in pool.entries:
            cumul += entry.weight
            if entry.weight > 0 and roll <= cumul:
                chosen_hash = entry.capsule_hash
                break
        # 0x0061E028 avance l'état de 1 pas
        rng.next_u32()
        after = (rng.state[0], rng.state[1], rng.state[2], rng.state[3])
        item = items.get(chosen_hash)
        reward_id = item.reward_id if item else chosen_hash
        color_idx = _pick_color(item.weights, rng.state[3]) if item else -1
        draws.append(
            CrankDraw(
                step=step,
                roll=roll,
                total_weight=tot,
                capsule_hash=chosen_hash,
                reward_id=reward_id,
                color_index=color_idx,
                state_before=before,
                state_after=after,
            )
        )
    return draws


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", type=Path, required=True, help="dossier contenant les .cfg.bin extraits")
    parser.add_argument("--pool", required=True, help="ID du pool (ex. 0x4742B5C2 pour Pièce rouge Présent)")
    parser.add_argument(
        "--state",
        nargs=4,
        required=True,
        help="4 mots u32 Xorshift128 (x y z w, ex. 0x6C078966 0xDD5254A5 0xB9523B81 0x03DF95B3)",
    )
    parser.add_argument("--count", type=int, default=10, help="nombre de tirages à prédire")
    args = parser.parse_args(argv)

    items, pools = parse_capsule_config((args.dir / "capsule_config_0.03.cfg.bin").read_bytes())
    names = build_name_resolver(args.dir)
    pid = int(args.pool, 0)
    pool = pools.get(pid)
    if pool is None:
        print(f"pool 0x{pid:08X} introuvable", file=sys.stderr)
        return 1

    st = tuple(int(x, 0) & 0xFFFFFFFF for x in args.state)
    draws = predict_pool(pool, items, st, count=args.count)  # type: ignore[arg-type]
    print(f"Pool 0x{pid:08X} (slot sauvegarde {slot_for_pool(pool)}, somme={pool.total_weight}) :")
    for d in draws:
        rname = names.get(d.reward_id, f"0x{d.reward_id:08X}")
        col = CAPSULE_COLORS[d.color_index] if 0 <= d.color_index < len(CAPSULE_COLORS) else "-"
        print(f"  #{d.step:>2}  roll={d.roll:>3}/{d.total_weight}  [{col:<6}]  {rname}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
