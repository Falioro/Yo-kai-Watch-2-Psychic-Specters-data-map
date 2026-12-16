"""Lecture des quêtes (`quest_config_0.06b.cfg.bin`) et textes (`quest_text_fr.cfg.bin`).

Usage :
    python tools/quests.py --dir /chemin/vers/extracted [--grep mot]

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
    node_values_offset,
    read_key_table,
    read_string_table,
    u32,
    walk_nodes,
)


@dataclass(frozen=True)
class QuestRecord:
    offset: int
    quest_id: int
    category: int
    quest_num: int
    title_hash: int
    phase_start: int
    phase_count: int


def parse_quests(buf: bytes) -> tuple[list[QuestRecord], int, int]:
    """Parse `quest_config_0.06b.cfg.bin` -> `(quests, total_phases, total_reward_items)`."""
    keys = read_key_table(buf)
    quests: list[QuestRecord] = []
    phases = 0
    rewards = 0
    for off, tag, fcnt in walk_nodes(buf):
        tname = keys.get(tag, "")
        if tname == "QUEST_CONFIG" and fcnt >= 17:
            voff = node_values_offset(off, fcnt)
            v = [u32(buf, voff + i * 4) for i in range(17)]
            quests.append(
                QuestRecord(
                    offset=off,
                    quest_id=v[0],
                    category=v[1],
                    quest_num=v[2],
                    title_hash=v[5],
                    phase_start=v[6],
                    phase_count=v[7],
                )
            )
        elif tname == "QUEST_PHASE":
            phases += 1
        elif tname == "QUEST_RSLT_ITEM":
            rewards += 1
    return quests, phases, rewards


def parse_quest_texts(buf: bytes) -> dict[int, str]:
    """Parse `quest_text_fr.cfg.bin` (`TEXT_INFO`) -> `{text_id: chaîne}`."""
    keys = read_key_table(buf)
    strs = read_string_table(buf)
    out: dict[int, str] = {}
    for off, tag, fcnt in walk_nodes(buf):
        if keys.get(tag) == "TEXT_INFO" and fcnt >= 3:
            voff = node_values_offset(off, fcnt)
            tid = u32(buf, voff)
            soff = i32(buf, voff + 8)
            if soff in strs and tid not in out:
                out[tid] = strs[soff]
    return out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", type=Path, required=True, help="dossier contenant les .cfg.bin extraits")
    parser.add_argument("--grep", help="filtrer les textes de quêtes sur une sous-chaîne")
    args = parser.parse_args(argv)

    quests, phases, rewards = parse_quests((args.dir / "quest_config_0.06b.cfg.bin").read_bytes())
    qt_path = args.dir / "quest_text_fr.cfg.bin"
    texts = parse_quest_texts(qt_path.read_bytes()) if qt_path.is_file() else {}

    print(f"Quêtes : {len(quests)} QUEST_CONFIG, {phases} QUEST_PHASE, {rewards} QUEST_RSLT_ITEM, {len(texts)} TEXT_INFO")
    if args.grep:
        needle = args.grep.lower()
        for tid, txt in texts.items():
            if needle in txt.lower():
                print(f"  0x{tid:08X}  {txt}")
    else:
        for q in quests[:10]:
            print(
                f"  @0x{q.offset:04X}  id=0x{q.quest_id:08X}  cat={q.category}  "
                f"num={q.quest_num:>3}  phases={q.phase_count:>2} (début {q.phase_start})"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
