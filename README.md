# ykw2-re-data-map

[![CI](https://github.com/Falioro/ykw2-re-data-map/actions/workflows/ci.yml/badge.svg)](https://github.com/Falioro/ykw2-re-data-map/actions/workflows/ci.yml)
[![Release v1.1.0](https://img.shields.io/badge/release-v1.1.0-blue.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/code-MIT-green.svg)](LICENSE)
[![Docs: CC BY-NC-SA 4.0](https://img.shields.io/badge/docs%20%26%20data-CC%20BY--NC--SA%204.0-lightgrey.svg)](LICENSE-docs.md)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B%20(stdlib%20only)-blue.svg)](https://www.python.org/)

[Français](README.fr.md) | [English](README.md) | [Changelog](CHANGELOG.md) | [Contributing](CONTRIBUTING.md) | [License](LICENSE)

> **Yo-kai Watch 3DS RE Ecosystem:** [YKW1 Data Map](https://github.com/Falioro/ykw1-re-data-map) · **[YKW2 Psychic Specters Data Map](https://github.com/Falioro/ykw2-re-data-map)** · [YKW3 Data Map](https://github.com/Falioro/ykw3-re-data-map)

Technical reverse-engineering data map of **Yo-kai Watch 2: Psychic Specters**
(Nintendo 3DS, Europe): NCSD/NCCH/ExeFS/RomFS containers, `ARC0` archives,
`.cfg.bin` T2b tables, `.xq` event scripts, PRNGs, save format, combat/stat
formulas, and `.code` addresses — accompanied by standalone Python tools
(standard library only) so every claim can be independently re-verified.

**Evidence discipline:** every claim cites its exact **file offset** or
**`.code`/RAM address**. No ROMs, `.code` binaries, extracted game assets,
saves, or encryption keys are stored in this repository (see
[LEGAL.md](LEGAL.md)).

## Measured Target

| Field | Value |
|---|---|
| Game | Yo-kai Watch 2: Psychic Specters (Level-5) — **Europe** (`En,Fr,De,Es,It,Nl,Ru`) |
| Media | `.3ds` (CCI/NCSD), `4 GiB` (used `0xE8D38000`), **decrypted** |
| Product Code | `CTR-P-BYSP` |
| Title ID | `00040000001B2900` |
| Decompressed `.code` | `0x761000` bytes (`7,737,344` B), ARM32 base `0x00100000` |

## Systems Map

*(Detailed technical notes in `docs/` are written in French with exact hex offsets, `.code` addresses, and Ghidra/Rizin proofs.)*

| # | Page | System | Status |
|---|---|---|---|
| 00 | [Container](docs/00-conteneur.md) | NCSD / NCCH / ExHeader / ExeFS / `.code` LZSS | ✅ |
| 01 | [RomFS & ARC0](docs/01-romfs-arc0.md) | IVFC, `yw2_a.fa` (`28,587` files), `yw2_lg_*.fa`, L5CC | ✅ |
| 02 | [CfgBin](docs/02-cfgbin.md) | `.cfg.bin` T2b format (UTF-8, Key Table, `node_size`) | ✅ |
| 03 | [Tables](docs/03-tables.md) | `34` validated tables (`362` invariants: `chara_base`, `chara_param`, `item_config`, `capsule`, `battle`, `soul`, `quest`, `gym`, `train`, `wanted`, `qr`, `password`, localized texts) | ✅ |
| 05 | [Save Data](docs/05-save.md) | `head.yw` (`YWCipher`), `game1.yw` (AES-128-CCM + `0xF1/F2/F3`, 15 sections & dual Fisher-Yates shuffle `0x003B0DBC`) | ✅ |
| 06 | [RNG (PRNG)](docs/06-rng.md) | Xorshift128 (`0x0011FD60` / `0x00867700`), Xorshift128 float (`0x0061DF98`), LCG (`0x001751A4` / `0x0082C6A4`), MT19937 (`0x00303624`) | ✅ |
| 07 | [Crank-a-kai](docs/07-bingo-kai.md) | `8` machines (`68` coins), `600` prizes, `142` pools (`2,759` rates), Oni & Lucky Crank-a-kai, exact draw RNG (`0x0040B81C`) | ✅ |
| 09 | [Legendary Seals](docs/09-legende.md) | `legend_config_0.01b.cfg.bin` (`8` legendaries × `8` requirements + hint flags) | ✅ |
| 10 | [`.xq` Scripts](docs/10-xq.md) | `XQ32` (`2,789 / 2,789` scripts, `15,394` functions, `418,263` instructions, 94 native APIs & VM dispatch tables) | ✅ |
| 11 | [Combat, Damage & Befriending](docs/11-combat.md) | Ghidra C proofs: damage (`0x0056E330`), accuracy (`0x0056DBBC`), crits (`0x00570500`), stat stages `-8..+8` (`0x0055D10C`), befriending (`0x00659CD4`), AI | ✅ |
| 12 | [Stats, EXP & Soul Gems](docs/12-stats-et-yokai.md) | EXP curves (`0x0070885C` / `0x0040F0D0`), Soul Gems (`0x007088B0` / `0x0040E110`), 5-stat formula (`0x0040F7EC`) | ✅ |
| 13 | [Weather, Clock & Terror Time](docs/13-meteo-et-heure.md) | Clock (`0x0040E594`, `0x005E2E24`), weather (`22` + `66`), Blasters (`14`), Terror Time countdown `36 s`–`90 min` & `×4` rain (`0x005B0A38`, `0x005AC040`) | ✅ |
| 14 | [Wheel, Wisps & Soultimates](docs/14-roue-lueurs-amultimes.md) | Speed / Wait Counter (`94` brackets), Tribe Unity (`16`), Wisps (`BTL_SPIRIT_APPEAR_*`), Soultimate ranks (`100..250`) & 9 `Lv.1..10` growth curves | ✅ |
| 15 | [Side Activities & Codes](docs/15-activites-et-codes.md) | Sports Club / Gym (`37` bosses, `7` Boss Rushes, `8` tournaments), Lottery, Scratch-offs, Trains (`26` stations), Yo-kai Criminals (`52` wks), `80` Trophies, QR (`559`), Passwords (`170`) | ✅ |
| 16 | [Items, Fusions & Shops](docs/16-objets-fusions-boutiques.md) | `item_config` (`1,054` items), `combine_config` (`99` fusions), `91` shops (`710` listings, `419` unlock conditions), RAM layout `0x00815204` (`4` inventory buckets) | ✅ |
| 17 | [Quests & Encounters](docs/17-quetes-et-monde.md) | `quest_config_0.06b` (`147` quests, `786` phases, `163` rewards), `quest_text_fr` (`753`), `common_enc` (`432`) | ✅ |
| 18 | [Yo-kai Sheets & Evolutions](docs/18-yokai-fiches-et-evolutions.md) | `CHARA_BASE` (`604`), `CHARA_PARAM` (`707`), per-hit moves (`1,564`), resistances, food, `39` evolutions, `18` Wicked | ✅ |
| 19 | [Battle AI & Rewards](docs/19-ia-attitudes-et-recompenses.md) | `battle_ai_0.01` (`13` profiles, `105` gambit rules), drop %, ARM32 EXP (`0x0055CA74`) & Money (`0x0055CEEC`) formulas | ✅ |
| 20 | [Map Encounters & Yo-kai Spots](docs/20-rencontres-et-yokai-spots.md) | `562` map `.pck` (`XPCK`), weather/time/Watch filters (`0x0048E4F4`, `0x0040F420`), `170` Yo-kai Spots | ✅ |
| 21 | [Soul Gems, Blasters & Systems](docs/21-ames-blasters-et-systemes.md) | Soul Gems (`0x0040E110`), Blasters (`orge_time_def`/`chara_param`), Watch `E..S`, Warps (`32`), Races, Rhythm, Online | ✅ |
| 99 | [Dead Ends](docs/99-impasses.md) | Log of tested and refuted hypotheses | — |

✅ proved · 🟡 partial (dynamic verification pending) · ❌ unknown

## Tools (`tools/` — Python stdlib only)

| Script | Purpose |
|---|---|
| `tools/lzss.py` | Extract and decompress `.code` from a decrypted `.3ds` ROM (0-byte diff vs. CTRTool & live FCRAM) |
| `tools/l5cc.py` | Decompress Level-5 L5CC streams (methods `0`..`4`) |
| `tools/arc0_extract.py` | List and extract any file from `yw2_a.fa` or `yw2_lg_*.fa` with CRC32 verification |
| `tools/cfgbin.py` | CfgBin T2b parser and CLI inspector (header, `walk_nodes`, string table, Key Table, `--tags`, `--dump`) |
| `tools/xq.py` | Parse and disassemble `XQ32` event scripts |
| `tools/rng.py` | Bit-exact implementation of `Xorshift128` (`0x0011FD60`) and `LCG` (`0x001751A4`) |
| `tools/yw_save.py` | Decrypt / encrypt `YWCipher` streams (`head.yw`, `ODD_PRIMES @ 0x0070865A`) |
| `tools/capsule.py` | List the 8 Crank-a-kai machines, 68 coins, and probabilities across all 142 pools |
| `tools/crank_predict.py` | Predict upcoming Crank-a-kai draws (prize + capsule color, proved via `0x0040B81C`) |
| `tools/azahar_crank.py` | Read all 64 Xorshift128 slots live from Azahar (GDB stub `-g 24689`) and predict your real upcoming draws |
| `tools/azahar_inventory.py` | Read live inventory RAM slots from Azahar (`0x00815204`) and edit/give (`--give`) any item (use at your own risk) |
| `tools/items.py` | Inspect the `1,054` items, `99` fusions, and `91` shops (`710` listings) |
| `tools/quests.py` | List/filter the `147` quests (`786` phases) and localized `quest_text_fr` strings |
| `tools/activities.py` | Inspect Sports Club/Gym, Lottery, Scratch-offs, Trains, Yo-kai Criminals, Trophies, QR Codes, and Passwords |
| `tools/yokai.py` | Inspect full per-Yo-kai sheets (stats, per-hit moves, resistances, drops, befriending %, evolutions, Wicked tribe) |
| `tools/ai_rewards.py` | Compute exact Battle EXP/Money (`0x0055CA74`, `0x0055CEEC`) and inspect `battle_ai_0.01` gambit rules |
| `tools/encounters.py` | Inspect the `170` Yo-kai Spots and list internal `XPCK` files of all `562` map `.pck` archives |
| `tools/validate.py` | Read-only validator checking all 34 extracted tables against [`data/tables.json`](data/tables.json) |

## Rust CLI mirror (`rust/` — `ykw2`)

A standalone pure-Rust mirror of all 18 Python tools lives in [`rust/`](rust/)
with zero Python runtime dependency (including native TCP GDB RSP clients for
`azahar-crank` and `azahar-inventory`) and verified differential parity
(`cargo test`). `tools/` remains completely untouched.

| Python tool | Rust subcommand |
|---|---|
| `tools/l5cc.py` | `ykw2 l5cc <input> [-o <out>]` |
| `tools/lzss.py` | `ykw2 lzss <rom> [-o <out>]` |
| `tools/cfgbin.py` | `ykw2 cfgbin <path> [--tags] [--dump N]` |
| `tools/rng.py` | `ykw2 rng {xorshift\|lcg} [--seed N] [--count N] [--bound N]` |
| `tools/yw_save.py` | `ykw2 save {decrypt\|encrypt} <src> <dst> [--seed N]` |
| `tools/arc0_extract.py` | `ykw2 arc0 --archive <fa> [--list \| --name <path>]` |
| `tools/xq.py` | `ykw2 xq <script.xq>` |
| `tools/capsule.py` | `ykw2 capsule --dir <dir> [--machines \| --pool <id>]` |
| `tools/crank_predict.py` | `ykw2 crank-predict --dir <dir> --pool <id> --state <x y z w>` |
| `tools/yokai.py` | `ykw2 yokai --dir <dir> [--name <q> \| --tribe <n> \| --evolutions]` |
| `tools/items.py` | `ykw2 items --dir <dir> [--summary] [--fusions] [--shops --archive <fa>]` |
| `tools/encounters.py` | `ykw2 encounters [--dir <dir> --spots] [--archive <fa> --map <id>]` |
| `tools/quests.py` | `ykw2 quests --dir <dir> [--grep <q>]` |
| `tools/activities.py` | `ykw2 activities --dir <dir> [--summary] [--gym]` |
| `tools/ai_rewards.py` | `ykw2 ai-rewards [--dir <dir>] [--base-exp N] [--base-money N] [--level N]` |
| `tools/validate.py` | `ykw2 validate --dir <dir> [--spec <json>]` |
| `tools/azahar_crank.py` | `ykw2 azahar-crank [--host H] [--port P] [--dir <dir>] [--oni] [--dump-slots]` |
| `tools/azahar_inventory.py` | `ykw2 azahar-inventory [--dir <dir>] [--list \| --search <q> \| --give <q>]` |

```powershell
cd rust
cargo build --release
cargo test            # unit tests + Rust-vs-Python differential parity
cargo clippy --all-targets -- -D warnings
```

## Quick Start

```powershell
# 1. Autonomous unit tests (no ROM required)
python -m unittest discover -s tests -v

# 2. Read-only validation of extracted .cfg.bin tables from your own dump
python tools/validate.py --dir C:\path\to\ykw2_work\extracted

# 3. Full test suite with local artifacts (kept outside the Git repo)
$env:YKW2_ROM     = "C:\path\to\Yo-Kai Watch 2 - Psychic Specters (Europe) (En,Fr,De,Es,It,Nl,Ru).3ds"
$env:YKW2_WORK    = "C:\path\to\ykw2_work"
$env:YKW2_DIR     = "C:\path\to\ykw2_work\extracted"
$env:YKW2_HEAD_YW = "C:\path\to\save\head.yw"
python -m unittest discover -s tests -v
```

## Practical FAQ

- **Why doesn't `yw2_a.fa` contain localized text?**
  In Yo-kai Watch 2 EU, localized text and assets live in dedicated per-language
  `ARC0` archives (`yw2_lg_engb.fa`, `yw2_lg_fr.fa`, `yw2_lg_de.fa`, etc.).
- **Why are no ROMs or `.cfg.bin` files included?**
  For security and legality ([LEGAL.md](LEGAL.md)). Every unit test runs offline
  without game files using synthetic in-memory binary fixtures.
- **How do I check another region or version (US / JP / Bony Spirits / Fleshy Souls)?**
  Extract the tables with `tools/arc0_extract.py` and run `tools/validate.py`:
  any count, stride, or size differences are reported line by line.

## License

- `docs/` and `data/`: [CC BY-NC-SA 4.0](LICENSE-docs.md)
- `tools/`, `tests/`, and `rust/`: [MIT](LICENSE)

## Disclaimer

Independent research project, not affiliated with, associated with, authorised
or endorsed by Nintendo, Level-5, or any of their subsidiaries. No game file is
hosted or distributed here: only notes, structures, measurements, and scripts.
You must supply your own dump. See [LEGAL.md](LEGAL.md).
