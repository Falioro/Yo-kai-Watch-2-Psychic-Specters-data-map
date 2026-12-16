# 15 — Activités annexes, Trains, Criminels, Trophées & Codes

Inventaire prouvé des **8 tables de systèmes annexes** de `yw2_a.fa` (toutes
encodées dans [`data/tables.json`](../data/tables.json), validées par
[`tools/validate.py`](../tools/validate.py) et consultables via
[`tools/activities.py`](../tools/activities.py)).

---

## 1. Club de Sport / Gym (`data/res/gym/gym_config_0.03d.cfg.bin`)

- **Fichier :** `13 904` o, `492` nœuds (`string_table_offset = 0x20A0`).
- **Contenu prouvé (`nombre × pas`) :**
  - **`4 × 20` o** `GYM_TRAINING_COURSE_INFO` (`@0x1FCC..0x2008`) : les 4 stages
    d'entraînement de statistiques (`[course_id, stat_up, stat_down]`).
  - **`6 × 16` o** `GYM_PARAM_INFO` (`@0x2030..0x2080`) : coûts/seuils GP
    (`100`, `150`, `200`, `250`, `300`, `300`).
  - **`37 × 40` o** `GYM_BOSS_SINGLE_INFO` : les 37 combats de boss individuels
    (+ `37` `GYM_BOSS_SINGLE_ENC_INFO_DATA`).
  - **`7 × 40` o** `GYM_BOSS_RUSH_INFO` (`@0x07C4..0x08B4`, `bossrush01`..`bossrush07`) :
    7 parcours Boss Rush (`37` `GYM_BOSS_RUSH_ENC_INFO_DATA`, récompenses
    `300` à `10 000` GP).
  - **`8 × 48` o** `GYM_TOURNAMENT_INFO` (`@0x001C..0x016C`, `tournament01`..`tournament08`) :
    8 tournois (`80` `GYM_TOURNAMENT_ENC_INFO_DATA`).
  - **`20 × 36` o** `GYM_MISSION_BATTLE_INFO` : 20 combats de mission.

---

## 2. Loterie & Tickets à gratter (`lottery_config_0.02`, `scratch_config_0.03`)

| Fichier (`yw2_a.fa`) | Taille | Nœuds | Structure prouvée (`nombre × pas`) |
|---|---:|---:|---|
| `data/res/lottery/lottery_config_0.02.cfg.bin` | `4 496` o | `186` | **`4`** tableaux (`LOTTERY_INFO × 12` o), **`16`** rangs (`LOTTERY_INFO_RANK × 12` o), **`124`** lots (`LOTTERY_INFO_RANK_PRIZE × 28` o) |
| `data/res/scratch/scratch_config_0.03.cfg.bin` | `8 752` o | `576` | **`12`** cartes (`SCRATCH_INFO × 12` o), **`72`** rangs (`SCRATCH_INFO_RANK × 12` o), **`84`** taux (`SCRATCH_RATE_DATA × 16` o), **`180`** lots (`SCRATCH_INFO_RANK_PRIZE × 16` o) |

---

## 3. Réseau ferroviaire / Trains (`data/res/train/train_config_0.03c.cfg.bin`)

- **Fichier :** `14 736` o, `368` nœuds (`string_table_offset = 0x2FA0`).
- **Structure prouvée :**
  - **`26 × 88` o** `TRAIN_STATION` (26 gares du jeu) ;
  - **`70 × 52` o** `TRAIN_DATA` (70 trajets / rames) ;
  - **`130 × 12` o** `TRAIN_STATION_TRAIN` (130 liaisons gare ↔ train) ;
  - **`77 × 52` o** `TRAIN_EVENT_DATA` (77 événements aléatoires à bord).

---

## 4. Yo-kai Criminels (`data/res/quest/wanted_config_EU_0.03a.cfg.bin`)

- **Fichier (région EU) :** `4 480` o, `154` nœuds (`string_table_offset = 0x0FB0`).
- **Structure prouvée :**
  - **`52 × 44` o** `WANTED_INFO` (rotation hebdomadaire sur **52 semaines**) ;
  - **`39 × 16` o** `WANTED_BONUS_ITEM` (39 récompenses bonus) ;
  - **`5 × 16` o** `WANTED_MAP` + **`30 × 24` o** `WANTED_MAP_ACT` (5 zones et
    30 points d'apparition).

---

## 5. Trophées, QR Codes & Mots de passe

| Fichier (`yw2_a.fa`) | Taille | Nœuds | Contenu prouvé (`nombre × pas`) |
|---|---:|---:|---|
| `data/res/sys/trophy_config_0.03g.cfg.bin` | `5 536` o | `82` | **`80 × 32` o** `TROPHY_INFO` (80 trophées) |
| `data/res/qr/qr_config_0.04b.cfg.bin` | `11 888` o | `583` | **`441 × 20` o** `QR2_INFO`, **`118 × 20` o** `QR1_INFO`, `8` `QR2_RAND_INFO`, `8` `QR1_RAND_INFO` |
| `data/res/password/password_config_0.01b.cfg.bin` | `6 288` o | `172` | **`170 × 36` o** `PASSWORD_INFO` (170 mots de passe bureau de poste) |

---

## Utilisation de `tools/activities.py`

```bash
python tools/activities.py --dir /chemin/extracted --summary
python tools/activities.py --dir /chemin/extracted --gym
```
