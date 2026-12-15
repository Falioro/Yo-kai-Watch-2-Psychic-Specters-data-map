# 11 — Combat, Vitesse, Tribu, Âmultimes & Lueurs

Toutes les tables et valeurs ci-dessous sans balise `[à confirmer]` sont
**prouvées directement** par leurs offsets dans `battle_config_0.09k.cfg.bin`,
`skill_config_0.03p.cfg.bin` et `battle_command_0.04d.cfg.bin` (`yw2_a.fa`).

## 1. Ordre des tours et table de Vitesse (`BTL_TURN_WAIT_TIME_INFO`)

Fichier : `data/res/battle/battle_config_0.09k.cfg.bin` (`94` entrées × `24` o,
`@0x001F0` .. `@0x00AA8`). Chaque entrée porte `[vitesse_seuil, attente_min, attente_max, poids]` :

| Offset | Vitesse jusqu'à | Attente initiale (`min`–`max`) | Poids après action |
|---|---:|---:|---:|
| `0x001F0` | `1` | `156`–`187` | `123` |
| `0x00280` | `20` | `150`–`181` | `117` |
| `0x00AA8` | `999` | `36`–`54` | `30` |

## 2. Bonus de Tribu / Unity (`BTL_FRIEND_BONUS_INFO`)

Fichier : `data/res/battle/battle_config_0.09k.cfg.bin` (`16` entrées × `28` o,
`@0x0001C` .. `@0x001C0`). Format `[tribu_id, nb_voisins, effet_id, valeur_1, valeur_2]` :

| Tribu ID | Tribu | 2 côte à côte (offset) | 3 côte à côte (offset) |
|---:|---|---|---|
| `1` | Vaillants | `+15%` (`@0x0001C`) | `+25%` (`@0x00038`) |
| `2` | Mystérieux | `+15%` (`@0x00054`) | `+25%` (`@0x00070`) |
| `3` | Costauds | `+40%` (`@0x0008C`) | `+60%` (`@0x000A8`) |
| `4` | Mignons | `+10%` (`@0x000C4`) | `+15%` (`@0x000E0`) |
| `5` | Bienveillants | `+15%` (`@0x000FC`) | `+25%` (`@0x00118`) |
| `6` | Sombres | `+30` (`@0x00134`) | `+60` (`@0x00150`) |
| `7` | Sinistres | `+1` (`@0x0016C`) | `+2` (`@0x00188`) |
| `8` | Insaisissables | `-20` (`@0x001A4`) | `-40` (`@0x001C0`) |

## 3. Coût des Âmultimes & Croissance des techniques (`skill_config_0.03p.cfg.bin`)

- **`SPSKILL_POINT_INFO` (`4` entrées × `12` o, `@0x127D0`..`@0x127F4`) :**
  Rang 1 = **`100`**, Rang 2 = **`150`**, Rang 3 = **`200`**, Rang 4 = **`250`** points d'âme.
- **`SKILL_GROWTH_INFO` (`9` entrées × `136` o, `@0x122F4`..`@0x12734`) :**
  30 champs `i32` par type : `[10 seuils d'utilisations (Lv 1..10), 10 % puissance (Lv 1..10), 10 % coût d'âme (Lv 1..10)]` :
  - Types 1–6 (puissance Lv 10) : **`450%`** (`@0x122F4`), **`220%`** (`@0x1237C`),
    **`150%`** (`@0x12404`), **`262%`** (`@0x1248C`), **`220%`** (`@0x12514`),
    **`150%`** (`@0x1259C`).
  - Types 7–9 (coût d'âme Lv 10) : **`75%`** (`@0x12624`), **`70%`** (`@0x126AC`),
    **`65%`** (`@0x12734`).

## 4. Apparition des Lueurs / Wisps (`battle_config_0.09k.cfg.bin`)

- **`BTL_SPIRIT_APPEAR_LV_INFO` (`3` entrées × `16` o, `@0x0AD4`..`@0x0AF4`) :**
  écart moyen de niveau `≥ 5 → +10%` (`@0x0AD4`), `≥ 0 → +5%` (`@0x0AE4`), `< 0 → 0%` (`@0x0AF4`).
- **`BTL_SPIRIT_APPEAR_TIME_INFO` (`9` entrées × `16` o, `@0x0B18`..`@0x0B98`) :**
  tour `6 → +5%`, `12 → +5%`, `18 → +10%`, `24 → +15%`, `30 → +20%`, `36 → +25%`,
  `42 → +30%`, `48 → +35%`, `54 → +40%`.

## 5. Formules `.code` restantes `[à confirmer]`

- `[à confirmer]` Adresses `.code` exactes des formules de dégâts (Attaque / Technique / Critique), précision, garde, paliers de stats (`-8..+8`) et table d'amitié (`1/8`..`1/1024`) à extraire par décompilation Ghidra ciblée.
