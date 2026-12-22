# ykw2-re-data-map

[![CI](https://github.com/Falioro/ykw2-re-data-map/actions/workflows/ci.yml/badge.svg)](https://github.com/Falioro/ykw2-re-data-map/actions/workflows/ci.yml)
[![Release v1.1.0](https://img.shields.io/badge/release-v1.1.0-blue.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/code-MIT-green.svg)](LICENSE)
[![Docs: CC BY-NC-SA 4.0](https://img.shields.io/badge/docs%20%26%20data-CC%20BY--NC--SA%204.0-lightgrey.svg)](LICENSE-docs.md)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B%20(stdlib%20only)-blue.svg)](https://www.python.org/)

[Français](README.fr.md) | [English](README.md) | [Changelog](CHANGELOG.md) | [Contribuer](CONTRIBUTING.md) | [Licence](LICENSE)

> **Écosystème Yo-kai Watch 3DS RE :** [YKW1 Data Map](https://github.com/Falioro/ykw1-re-data-map) · **[YKW2 Spectres Psychiques Data Map](https://github.com/Falioro/ykw2-re-data-map)** · [YKW3 Data Map](https://github.com/Falioro/ykw3-re-data-map)

Cartographie technique de **Yo-kai Watch 2 : Spectres Psychiques** (Nintendo
3DS, version européenne) : conteneurs NCSD/NCCH/ExeFS/RomFS, archives `ARC0`,
tables `.cfg.bin`, scripts `.xq`, PRNG et adresses `.code` — accompagnée
d'outils Python autonomes (bibliothèque standard uniquement) pour re-vérifier
chaque mesure soi-même.

**Discipline de preuve :** chaque affirmation cite son **offset fichier** ou son
**adresse `.code`/RAM** exacte. Ce qui n'est pas encore prouvé porte la balise
`[à confirmer]`. Aucun fichier du jeu, binaire `.code`, sauvegarde ou clé n'est
présent dans ce dépôt (voir [LEGAL.md](LEGAL.md)).

## Cible mesurée

| Champ | Valeur |
|---|---|
| Jeu | Yo-kai Watch 2 : Spectres Psychiques (Level-5) — **Europe** (`En,Fr,De,Es,It,Nl,Ru`) |
| Support | `.3ds` (CCI/NCSD), `4 Gio` (utilisé `0xE8D38000`), **non chiffrée** |
| Product Code | `CTR-P-BYSP` |
| Title ID | `00040000001B2900` |
| `.code` décompressé | `0x761000` octets (`7 737 344` o), base ARM32 `0x00100000` |

## Carte des systèmes

| # | Page | Système | Statut |
|---|---|---|---|
| 00 | [Conteneur](docs/00-conteneur.md) | NCSD / NCCH / ExHeader / ExeFS / `.code` LZSS | ✅ |
| 01 | [RomFS & ARC0](docs/01-romfs-arc0.md) | IVFC, `yw2_a.fa` (`28 587` fichiers), `yw2_lg_*.fa`, L5CC | ✅ |
| 02 | [CfgBin](docs/02-cfgbin.md) | Format `.cfg.bin` T2b (UTF-8, Key Table, `node_size`) | ✅ |
| 03 | [Tables](docs/03-tables.md) | `34` tables validées (`362` invariants : `chara_base`, `chara_param`, `item_config`, `capsule`, `battle`, `soul`, `quest`, `gym`, `train`, `wanted`, `qr`, `password`, textes FR) | ✅ |
| 05 | [Sauvegarde](docs/05-save.md) | `head.yw` (`YWCipher`), `game1.yw` (AES-128-CCM + `0xF1/F2/F3`, 15 sections & double Fisher-Yates `0x003B0DBC`) | ✅ |
| 06 | [Aléa (PRNG)](docs/06-rng.md) | Xorshift128 (`0x0011FD60` / `0x00867700`), Xorshift128 float (`0x0061DF98`), LCG (`0x001751A4` / `0x0082C6A4`), MT19937 (`0x00303624`) | ✅ |
| 07 | [Bingo-kai](docs/07-bingo-kai.md) | `8` machines (`68` pièces), `600` lots, `142` tables (`2 759` taux), Bingo-kai Oni & Gagnant | ✅ |
| 09 | [Sceaux légendaires](docs/09-legende.md) | `legend_config_0.01b.cfg.bin` (`8` légendaires × `8` requis + drapeaux d'indice) | ✅ |
| 10 | [Scripts `.xq`](docs/10-xq.md) | `XQ32` (`2 789 / 2 789` scripts, `15 394` fonctions, `418 263` instructions) | ✅ |
| 11 | [Combat, Dégâts & Amitié](docs/11-combat.md) | Décompilation C Ghidra : dégâts (`0x0056E330`), précision (`0x0056DBBC`), critiques (`0x00570500`), paliers `-8..+8` (`0x0055D10C`), amitié (`0x00659CD4`), Vitesse, Tribu, Lueurs, IA | ✅ |
| 12 | [Stats, EXP & Âmes](docs/12-stats-et-yokai.md) | Courbes EXP (`0x0070885C` / `0x0040F0D0`), Gemmes d'âme (`0x007088B0` / `0x0040E110`), formule 5 stats (`0x0040F7EC`) | ✅ |
| 13 | [Météo, Heure & Terreur](docs/13-meteo-et-heure.md) | Horloge (`0x0040E594`, `0x005E2E24`), météo (`22` + `66`), Blasters (`14`), chrono Terreur `36 s`–`90 min` & `×4` pluie (`0x005B0A38`, `0x005AC040`) | ✅ |
| 14 | [Roue, Lueurs & Âmultimes](docs/14-roue-lueurs-amultimes.md) | Vitesse (`94` paliers), Bonus de Tribu (`16`), Lueurs (`BTL_SPIRIT_APPEAR_*`), Âmultimes (`100..250`) & 9 courbes `Lv.1..10` | ✅ |
| 15 | [Activités & Codes](docs/15-activites-et-codes.md) | Club de Sport (`37` boss, `7` Boss Rush, `8` tournois), Loterie, Grattage, Trains (`26` gares), Criminels (`52` sem.), `80` Trophées, QR (`559`), Mots de passe (`170`) | ✅ |
| 16 | [Objets, Fusions & Boutiques](docs/16-objets-fusions-boutiques.md) | `item_config` (`1 054` objets), `combine_config` (`99` fusions), `91` boutiques (`710` articles, `419` conditions), layout RAM `0x00815204` (`4` buckets d'inventaire) | ✅ |
| 17 | [Quêtes & Rencontres](docs/17-quetes-et-monde.md) | `quest_config_0.06b` (`147` quêtes, `786` phases, `163` récompenses), `quest_text_fr` (`753`), `common_enc` (`432`) | ✅ |
| 18 | [Fiches Yo-kai & Évolutions](docs/18-yokai-fiches-et-evolutions.md) | `CHARA_BASE` (`604`), `CHARA_PARAM` (`707`), capacités par coup (`1 564`), résistances, nourriture, `39` évolutions, `18` Perfides | ✅ |
| 19 | [IA, Attitudes & Récompenses](docs/19-ia-attitudes-et-recompenses.md) | `battle_ai_0.01` (`13` profils, `105` règles), drops %, formules ARM32 EXP (`0x0055CA74`) & Argent (`0x0055CEEC`) | ✅ |
| 20 | [Rencontres & Yo-kai Spots](docs/20-rencontres-et-yokai-spots.md) | `562` archives `.pck` (`XPCK`), filtrage météo/heure/montre (`0x0048E4F4`, `0x0040F420`), `170` Yo-kai Spots | ✅ |
| 21 | [Âmes, Blasters & Systèmes](docs/21-ames-blasters-et-systemes.md) | Gemmes d'âme (`0x0040E110`), Blasters (`orge_time_def`/`chara_param`), Montre `E..S`, Mirapo (`32`), Courses, Rythme, En ligne | ✅ |
| 99 | [Impasses](docs/99-impasses.md) | Journal des hypothèses réfutées | — |

✅ prouvé · 🟡 partiel (vérification dynamique en attente) · ❌ inconnu

## Outils (`tools/` — stdlib Python uniquement)

| Script | Rôle |
|---|---|
| `tools/lzss.py` | Extraire et décompresser `.code` depuis un `.3ds` (0 octet d'écart contre CTRTool) |
| `tools/l5cc.py` | Décompresser les flux L5CC (méthodes `0`..`4`) |
| `tools/arc0_extract.py` | Lister et extraire n'importe quel fichier de `yw2_a.fa` ou `yw2_lg_*.fa` avec vérification CRC32 |
| `tools/cfgbin.py` | Parseur CfgBin T2b (en-tête, `walk_nodes`, table de chaînes, Key Table, pied T2b) |
| `tools/xq.py` | Parser et désassembler les scripts `XQ32` |
| `tools/rng.py` | Implémentation bit-à-bit de `Xorshift128` (`0x0011FD60`) et `LCG` (`0x001751A4`) |
| `tools/yw_save.py` | Déchiffrer / chiffrer le flux `YWCipher` (`head.yw`, `ODD_PRIMES @ 0x0070865A`) |
| `tools/capsule.py` | Lister les 8 machines Bingo-kai, leurs 68 pièces et les probabilités des 142 tables |
| `tools/crank_predict.py` | Prédire les prochains tirages Bingo-kai (lot + couleur de capsule, prouvé via `0x0040B81C`) |
| `tools/azahar_crank.py` | Lire les 64 slots Xorshift128 en direct dans Azahar (stub GDB `-g 24689`) et prédire ses vrais prochains tirages |
| `tools/azahar_inventory.py` | Lire l'inventaire en direct dans Azahar (`0x00815204`) et éditer/donner (`--give`) n'importe quel objet (à vos risques et périls) |
| `tools/items.py` | Inspecter les `1 054` objets, `99` fusions et `91` boutiques (`710` articles) |
| `tools/quests.py` | Lister/filtrer les `147` quêtes (`786` phases) et textes `quest_text_fr` |
| `tools/activities.py` | Inspecter Club de Sport, Loterie, Grattage, Trains, Criminels, Trophées, QR et Mots de passe |
| `tools/yokai.py` | Afficher la fiche complète par Yo-kai (stats, capacités/coup, résistances, drops, amitié, évolutions, Perfides) |
| `tools/ai_rewards.py` | Calculer EXP/Argent de combat (`0x0055CA74`, `0x0055CEEC`) et inspecter les règles IA `battle_ai_0.01` |
| `tools/encounters.py` | Inspecter les `170` Yo-kai Spots et lister les fichiers `XPCK` des `562` cartes `.pck` |
| `tools/validate.py` | Valider en lecture seule les 34 tables extraites contre [`data/tables.json`](data/tables.json) |

## Miroir CLI Rust (`rust/` — `ykw2`)

Un miroir autonome en Rust pur des 18 outils Python est disponible dans
[`rust/`](rust/), sans dépendance Python à l'exécution (incluant des clients
TCP GDB RSP natifs pour `azahar-crank` et `azahar-inventory`) et vérifié par
tests différentiels Rust vs Python (`cargo test`). `tools/` reste intact.

| Outil Python | Sous-commande Rust |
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
cargo test            # tests unitaires + parité différentielle Rust vs Python
cargo clippy --all-targets -- -D warnings
```

## Démarrage rapide

```powershell
# 1. Tests unitaires autonomes (aucune ROM requise)
python -m unittest discover -s tests -v

# 2. Validation des tables extraites de votre propre dump
python tools/validate.py --dir C:\chemin\vers\ykw2_work\extracted

# 3. Tests complets avec artefacts locaux (hors dépôt)
$env:YKW2_ROM  = "C:\chemin\vers\Yo-Kai Watch 2 - Psychic Specters (Europe) (En,Fr,De,Es,It,Nl,Ru).3ds"
$env:YKW2_WORK = "C:\chemin\vers\ykw2_work"
$env:YKW2_DIR  = "C:\chemin\vers\ykw2_work\extracted"
python -m unittest discover -s tests -v
```

## FAQ pratique

- **Pourquoi `yw2_a.fa` ne contient-il pas les textes français ?**
  Dans Yo-kai Watch 2 EU, les textes et assets localisés sont séparés dans des
  archives ARC0 dédiées par langue (`yw2_lg_fr.fa`, `yw2_lg_engb.fa`, etc.).
- **Pourquoi aucune ROM ni aucun `.cfg.bin` n'est fourni ?**
  Par sécurité et légalité ([LEGAL.md](LEGAL.md)). Tous les tests unitaires
  fonctionnent sans fichier du jeu grâce à des images binaires synthétiques en
  mémoire.
- **Comment vérifier une autre version (US / JP / Fantômes Bouffis / Esprits Farceurs) ?**
  Extrayez les tables avec `tools/arc0_extract.py` puis lancez
  `tools/validate.py` : les différences de compteurs ou de tailles s'afficheront
  ligne par ligne.

## Licence

- `docs/` et `data/` : [CC BY-NC-SA 4.0](LICENSE-docs.md)
- `tools/`, `tests/` et `rust/` : [MIT](LICENSE)

## Avertissement

Projet de recherche indépendant, sans affiliation avec Nintendo, Level-5 ou
leurs filiales. Aucun fichier du jeu n'est hébergé ni distribué ici : uniquement
des notes, des structures, des mesures et des scripts. Vous devez fournir votre
propre dump. Voir [LEGAL.md](LEGAL.md).
