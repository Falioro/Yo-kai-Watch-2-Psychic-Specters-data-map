# 14 — Roue Yo-kai, Vitesse, Bonus de Tribu, Lueurs & Âmultimes

Toutes les valeurs ci-dessous sont prouvées directement par les tables binaires
`data/res/battle/battle_config_0.09k.cfg.bin` (`11 296` o, `486` nœuds) et
`data/res/skill/skill_config_0.03p.cfg.bin` (`76 192` o, `2 030` nœuds)
extraites de `yw2_a.fa` et validées par [`tools/validate.py`](../tools/validate.py).

---

## 1. Ordre des tours & Table de Vitesse (`BTL_TURN_WAIT_TIME_INFO`)

Dans `battle_config_0.09k.cfg.bin`, la table `BTL_TURN_WAIT_TIME_INFO` contient
**`94` paliers × `24` octets** (`@0x01F0 .. 0x0AA8`, `4` entiers par palier :
`vitesse_max`, `attente_init_min`, `attente_init_max`, `poids_apres_action`).

| Palier (`Vitesse <=`) | Offset | Attente initiale (`min..max`) | Poids après action |
|---:|---|---|---:|
| `1` | `0x01F0` | `156 .. 187` | `123` |
| `20` | `0x0280` | `150 .. 181` | `117` |
| `50` | `0x0370` | `140 .. 171` | `107` |
| `200` | `0x07C0` | `94 .. 116` | `61` |
| `250` | `0x0838` | `88 .. 106` | `56` |
| `300` | `0x08B0` | `78 .. 96` | `51` |
| `400` | `0x09A0` | `58 .. 76` | `41` |
| `500` | `0x0A90` | `38 .. 56` | `31` |
| `999` | `0x0AA8` | `36 .. 54` | `30` |

---

## 2. Bonus de Tribu (`BTL_FRIEND_BONUS_INFO`)

Dans `battle_config_0.09k.cfg.bin`, `BTL_FRIEND_BONUS_INFO` contient
**`16` entrées × `28` octets** (`@0x001C .. 0x01C0`, `8` tribus × `2` paliers
de `2` ou `3` Yo-kai adjacents sur la Roue Yo-kai). Structure des 5 champs :
`[tribe_id, adjacent_count, effect_id, param1, param2]`.

| `tribe_id` | Tribu | Offset (`2` / `3`) | `2` côte à côte | `3` côte à côte | Effet (`effect_id`) |
|---:|---|---|---:|---:|---|
| `1` | Vaillants | `0x001C` / `0x0038` | `+15 %` | `+25 %` | Force (`1`) |
| `2` | Mystérieux | `0x0054` / `0x0070` | `+15 %` | `+25 %` | Esprit (`2`) |
| `3` | Costauds | `0x008C` / `0x00A8` | `+40 %` | `+60 %` | Défense (`3`) |
| `4` | Mignons | `0x00C4` / `0x00E0` | `+10 %` | `+15 %` | Vitesse (`4`) |
| `5` | Bienveillants | `0x00FC` / `0x0118` | `+15 %` | `+25 %` | Soins prodigués (`5`) |
| `6` | Sombres | `0x0134` / `0x0150` | `+30` | `+60` | Réussite envoûtements (`6`, `param2 = 30 / 60`) |
| `7` | Sinistres | `0x016C` / `0x0188` | `+1` | `+2` | Niveau d'envoûtement (`7`) |
| `8` | Insaisissables | `0x01A4` / `0x01C0` | `-20` | `-40` | Chances d'être envoûté (`8`) |

---

## 3. Lueurs en combat / Wisps (`BTL_SPIRIT_APPEAR_*_INFO`)

Toujours dans `battle_config_0.09k.cfg.bin`, deux tables gouvernent la
probabilité d'apparition des Lueurs (`Part du niveau + Part du tour`) :

### Part du niveau (`BTL_SPIRIT_APPEAR_LV_INFO`, `3 × 16` o, `@0x0AD4 .. 0x0AF4`)

| Offset | Écart (`niv_moy_ennemi - niv_moy_équipe`) | Bonus (%) |
|---|---:|---:|
| `0x0AD4` | `>= 5` | `+10 %` |
| `0x0AE4` | `0 .. 4` | `+5 %` |
| `0x0AF4` | `< 0` (`-1`) | `0 %` |

### Part du tour (`BTL_SPIRIT_APPEAR_TIME_INFO`, `9 × 16` o, `@0x0B18 .. 0x0B98`)

Vérifiée uniquement tous les **6 tours** :

| Offset | Tour | `0x0B18` | `0x0B28` | `0x0B38` | `0x0B48` | `0x0B58` | `0x0B68` | `0x0B78` | `0x0B88` | `0x0B98` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Tour** | — | `6` | `12` | `18` | `24` | `30` | `36` | `42` | `48` | `54+` |
| **Bonus (%)** | — | `+5 %` | `+5 %` | `+10 %` | `+15 %` | `+20 %` | `+25 %` | `+30 %` | `+35 %` | `+40 %` |

---

## 4. Âmultimes & Niveaux des techniques (`skill_config_0.03p.cfg.bin`)

`data/res/skill/skill_config_0.03p.cfg.bin` (`76 192` o, `2 030` nœuds) contient
**`1 310`** capacités (`SKILL_CONFIG_INFO × 44` o) et **`699`** envoûtements
(`SKILL_TORITUKU_INFO × 24` o), plus deux tables de progression exactes :

### Coût de charge des Âmultimes (`SPSKILL_POINT_INFO`, `4 × 12` o, `@0x127D0 .. 0x127F4`)

| Rang | Offset | Points d'âme requis |
|---:|---|---:|
| `1` | `0x127D0` | **`100`** |
| `2` | `0x127DC` | **`150`** |
| `3` | `0x127E8` | **`200`** |
| `4` | `0x127F4` | **`250`** |

### Courbes de croissance `Lv.1..10` (`SKILL_GROWTH_INFO`, `9 × 136` o, `@0x122F4 .. 0x12734`)

Chaque courbe contient **`30` entiers** : `10` seuils d'utilisation (`Lv.1..10`),
`10` multiplicateurs de Puissance (%) et `10` multiplicateurs de coût d'âme (%).

| Type | Offset | Utilisations pour `Lv.10` | Puissance `Lv.1 → Lv.10` | Coût d'âme `Lv.1 → Lv.10` |
|---:|---|---:|---|---|
| `1` | `0x122F4` | `250` | `100 % → 450 %` | `100 %` (fixe) |
| `2` | `0x1237C` | `350` | `100 % → 220 %` | `100 %` (fixe) |
| `3` | `0x12404` | `400` | `100 % → 150 %` | `100 %` (fixe) |
| `4` | `0x1248C` | `70` | `100 % → 262 %` | `100 %` (fixe) |
| `5` | `0x12514` | `100` | `100 % → 220 %` | `100 %` (fixe) |
| `6` | `0x1259C` | `150` | `100 % → 150 %` | `100 %` (fixe) |
| `7` | `0x12624` | `70` | `100 %` (fixe) | `100 % → 75 %` |
| `8` | `0x126AC` | `100` | `100 %` (fixe) | `100 % → 70 %` |
| `9` | `0x12734` | `150` | `100 %` (fixe) | `100 % → 65 %` |
