# Glossary — Yo-kai Watch 2 (Psychic Specters) Domain & Rust Mapping

| Python Tool | Rust Module | Subcommand | Description |
|---|---|---|---|
| `tools/l5cc.py` | `src/l5cc.rs` | `ykw2 l5cc` | L5CC decompressor (methods 0–4). |
| `tools/lzss.py` | `src/lzss.rs` | `ykw2 lzss` | 3DS reverse-LZSS `.code` extractor. |
| `tools/cfgbin.py` | `src/cfgbin.rs` | `ykw2 cfgbin` | Level-5 T2b CfgBin reader, key/string tables, tag inspector. |
| `tools/rng.py` | `src/rng.rs` | `ykw2 rng` | Xorshift128 (`0x0011FD60` / `0x0061DF98`) & LCG (`0x001751A4`). |
| `tools/yw_save.py` | `src/yw_save.rs` | `ykw2 save` | `YWCipher` (`head.yw` & inner `game1.yw`). |
| `tools/arc0_extract.py` | `src/arc0.rs` | `ykw2 arc0` | `ARC0` (`yw2_a.fa`, `yw2_lg_*.fa`) reader & extractor. |
| `tools/xq.py` | `src/xq.rs` | `ykw2 xq` | `XQ32` / `XSEQ` script disassembler. |
| `tools/capsule.py` | `src/capsule.rs` | `ykw2 capsule` | Crank-a-kai machines, coins & pools. |
| `tools/crank_predict.py` | `src/crank_predict.rs` | `ykw2 crank-predict` | Exact Crank-a-kai draw predictor (`0x0040B81C`). |
| `tools/yokai.py` | `src/yokai.rs` | `ykw2 yokai` | Yo-kai base/param/commands/evolutions inspector. |
| `tools/items.py` | `src/items.rs` | `ykw2 items` | Items, fusions (`combine_config`) & `shop_shp*` reader. |
| `tools/encounters.py` | `src/encounters.rs` | `ykw2 encounters` | Yo-kai Spots & `XPCK` (`.pck`) map archive reader. |
| `tools/quests.py` | `src/quests.rs` | `ykw2 quests` | Quests (`quest_config_0.06b`) & `quest_text_fr` reader. |
| `tools/activities.py` | `src/activities.rs` | `ykw2 activities` | Side activities summary & Gym Boss Rush/tournaments. |
| `tools/ai_rewards.py` | `src/ai_rewards.rs` | `ykw2 ai-rewards` | Exact battle EXP/money formulas & `battle_ai_0.01` rules. |
| `tools/validate.py` | `src/validate.rs` | `ykw2 validate` | Read-only `data/tables.json` validator. |
| `tools/azahar_crank.py` | `src/azahar_crank.rs` | `ykw2 azahar-crank` | Live Azahar GDB RSP Crank-a-kai reader (64 slots + Oni). |
| `tools/azahar_inventory.py` | `src/azahar_inventory.rs` | `ykw2 azahar-inventory` | Live Azahar GDB RSP inventory reader & `--give` editor. |
