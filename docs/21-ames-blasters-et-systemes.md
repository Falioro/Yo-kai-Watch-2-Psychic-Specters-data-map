# 21 — Gemmes d'âme, Gameplay Blasters & Systèmes joueur

## 1. Gemmes d'âme (`soul_config_0.04b`, `chara_ability_0.04b`, `0x0040E110`)

- **Catalogue :** `387` Gemmes d'âme normales (`SOUL_NORMAL_CONFIG_INFO`) + `27`
  Gemmes d'âme rares (`SOUL_RARE_CONFIG_INFO`) dans `data/res/skill/soul_config_0.04b.cfg.bin`,
  reliées aux `415` objets `ITEM_SOUL` (`item_config_0.04b.cfg.bin`) et aux effets
  de `data/res/skill/chara_ability_0.04b.cfg.bin` (`358` `CHARA_ABILITY_CONFIG_INFO`,
  `359` `CHARA_ABILITY_CONFIG_INFO_EFF_DATA` à 19 champs portant l'échelonnage par niveau,
  `188` `CHARA_ABILITY_EFFECT_INFO`).
- **Combinaison prouvée (`0x0040E110 .. 0x0040E1C0`) :**
  - Multiplicateur de rang du matériau : `.ro 0x007088B0..0x007088C4` (`1.00, 1.08, 1.16, 1.24, 1.32, 1.40`) ;
  - Facteur d'EXP du matériau : **`0.625f`** (`0x3F200000` `@0x0040E1A8`) ;
  - Gemme rare en matériau : **`5 000` EXP** (`0x1388` `@0x0040E1B8`) ;
  - Bonus de synergie : **`+50 %`** (`0x3F000000` `@0x0040E1BC`, même gemme) ou **`+20 %`** (`0x3E4CCCCD` `@0x0040E1C0`, même tribu).

---

## 2. Gameplay Blasters (`data/res/orge/`)

En complément des 14 stages (`ORGE_STAGE`) et du chrono de Terreur (`0x005B0A38`,
`0x005AC040`) documentés dans [13-meteo-et-heure.md](13-meteo-et-heure.md) :

| Fichier (`yw2_a.fa`) | Taille | Contenu prouvé (`nombre × pas`) |
|---|---:|---|
| `data/res/orge/orge_time_def.cfg.bin` | `106 400` o | **`370 × 84` o** `ORGE_ORGE_POP_PARAM` (apparitions Oni/ennemis), **`237 × 28` o** `PLAYER_CMD` (actions joueur), **`160 × 308` o** `ITEM_PARAM` (objets de terrain) |
| `data/res/orge/orge_time_chara_param.cfg.bin` | `41 536` o | **`422 × 56` o** `ORGE_CHARA_PARAM` (stats jouables Blasters), **`127 × 124` o** `ORGE_PARA_PARAM`, **`39`** `CMND_PARAM` |
| `data/res/orge/orge_time_variable_config.cfg.bin` | `928` o | **`48 × 16` o** `VALUE_INFO` (constantes globales dont `60` `@0x03C`, `4.0` `@0x09C`, `30.0` `@0x22C`) |
| `data/res/orge/orge_time_stage.cfg.bin` | `4 816` o | **`14 × 68` o** `ORGE_STAGE` + **`68 × 40` o** `ORGE_RANDOM` |

---

## 3. Systèmes joueur

| Système | Preuve binaire / `.code` |
|---|---|
| **Rang de Yo-kai Watch (`E..S`)** | **`0x0040F420`** lit `*(u8 *)(*(*(0x0081521C) + 0x10) + 0x2E)` (`0=E .. 5=S`), utilisé par `FUN_0048e864` pour filtrer les Yo-kai détectables. |
| **Voyage dans le temps & Téléportation (Mirapo / Miradox)** | `data/res/map/warp_config.cfg.bin` (`2 912` o, **`32`** `WARP_INFO`). |
| **Mini-jeu Course** | `data/res/race/race_config.cfg.bin` (`4 464` o : **`24`** `RACE_INFO`, **`72`** `RACE_INFO_DATA`, **`37`** `RACER_PARAM`) + `race_item_config.cfg.bin` (`592` o). |
| **Mini-jeu Rythme** | `data/res/chart/music_game_variable_config_0.02g.cfg.bin` (`704` o : **`34`** `VALUE_INFO`). |
| **Pêche & Insectes** | `198` espèces `ITEM_CREATURE` (`item_config_0.04b.cfg.bin`) + `data/res/shop/creature_reward_config.cfg.bin` (`720` o). |
| **Suiveurs & Comportement PNJ** | `data/res/battle/enc_chr_act_prm_0.03a.cfg.bin` (`9 600` o, **`392`** `ENC_ACT_PARAM_INFO`) et `*_npc_set_0.01b.cfg.bin` par carte. |
| **Combats en ligne & Matchmaking** | `67` pistes `BTL_ONLINE_BGM_INFO` (`battle_config_0.09k.cfg.bin`), textes `matchingmenu_text_fr.cfg.bin` (`13 328` o) & `orgetime_true_matching_text_fr.cfg.bin` (`5 664` o). |
| **Scan QR & Mots de passe** | `qr_config_0.04b.cfg.bin` (`441` QR2 + `118` QR1) & `password_config_0.01b.cfg.bin` (`170`), voir [15-activites-et-codes.md](15-activites-et-codes.md). |
