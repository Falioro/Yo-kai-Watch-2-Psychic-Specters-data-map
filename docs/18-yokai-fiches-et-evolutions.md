# 18 — Fiches Yo-kai détaillées, Capacités, Évolutions & Tribu Perfide

Cartographie complète champ par champ des tables de personnages et capacités de
`yw2_a.fa` (`chara_base_0.04c.cfg.bin`, `chara_param_0.03a.cfg.bin`,
`battle_command_0.04d.cfg.bin`, `skill_config_0.03p.cfg.bin`,
`chara_ability_0.04b.cfg.bin`), consultable par Yo-kai via
[`tools/yokai.py`](../tools/yokai.py).

---

## 1. `CHARA_BASE_YOKAI_INFO` (`chara_base_0.04c.cfg.bin`, `604 × 120` o, 27 champs)

| Index | Champ | Valeurs prouvées |
|---:|---|---|
| `0` | `base_id` | Identifiant CRC32 du Yo-kai (référencé par `CHARA_PARAM_INFO.field[1]`) |
| `4` | `name_id` | Hash `NOUN_INFO` dans `chara_text_fr.cfg.bin` |
| `10` | `desc_id` | Hash `TEXT_INFO` (description Médaillium) dans `chara_text_fr.cfg.bin` |
| `14` | `rank` | `0=E` (`220`), `1=D` (`73`), `2=C` (`61`), `3=B` (`89`), `4=A` (`89`), `5=S` (`72`) |
| `15` | `is_rare` | `0=Normal` (`474`), `1=Rare` (`130`) |
| `16` | `is_legend` | `1=Légendaire` (ex. Shogunyan `@0x11DC4`) |
| `17` | `favorite_food` | Catégorie de nourriture aimée (`1..19`, ex. `19`=Chocobarres, `4`=Glaces, `13`=Poissons, `11`=Ramen) |
| `18` | `disliked_food` | Catégorie de nourriture détestée (`1..19`) |
| `24` | `tribe_id` | **`1`** Vaillants (`55`), **`2`** Mystérieux (`49`), **`3`** Costauds (`52`), **`4`** Mignons (`71`), **`5`** Bienveillants (`52`), **`6`** Sombres (`50`), **`7`** Sinistres (`49`), **`8`** Insaisissables (`45`), **`9`** **Perfides / Wicked (`18`)**, **`0`** Boss/PNJ (`163`) |

---

## 2. `CHARA_PARAM_INFO` (`chara_param_0.03a.cfg.bin`, `707 × 232` o, 53 champs)

Vérifié sur Jibanyan (`@0x06B0C`) et Shogunyan (`@0x10B74`) :

| Index | Champ | Détail prouvé |
|---:|---|---|
| `0`, `1` | `param_id`, `base_id` | Lien vers `CHARA_BASE_YOKAI_INFO` |
| `2..6` | `stats_lv1` | `[PV, FOR, ESP, DÉF, VIT]` au niveau 1 |
| `7..11` | `stats_lv99` | `[PV, FOR, ESP, DÉF, VIT]` au niveau 99 |
| `13`, `14` | `attack_cmd`, `attack_weight` | ID `BATTLE_COMMAND_INFO` + poids IA de base |
| `15`, `16` | `tech_cmd`, `tech_weight` | ID `BATTLE_COMMAND_INFO` + poids IA de base |
| `17`, `18` | `inspirit_cmd`, `inspirit_weight` | ID `BATTLE_COMMAND_INFO` + poids IA de base |
| `19`, `20` | `guard_cmd`, `guard_weight` | ID `BATTLE_COMMAND_INFO` + poids IA (`somme = 100`) |
| `21` | `loaf_rate` | Valeur de flemme personnelle (ex. `3` Jibanyan, `5` Shogunyan) |
| `22..27` | `elem_res[6]` | `float32[6]` : **`[Feu, Glace, Terre, Foudre, Eau, Vent]`** (`<1` résistance, `>1` faiblesse) |
| `28` | `soultimate_cmd` | ID `BATTLE_COMMAND_INFO` de l'Âmultime |
| `30` | `ability_id` | Talent dans `chara_ability_0.04b.cfg.bin` |
| `33`, `34` | `base_money`, `base_exp` | Valeurs de base `B` utilisées par `0x0055CEEC` et `0x0055CA74` |
| `35` | `equip_slots` | Nombre d'emplacements d'équipement (`1` ou `2`) |
| `36..39` | `drop1_id`, `drop1_rate`, `drop2_id`, `drop2_rate` | Butin commun et butin rare (taux directs en **%**) |
| `40` | `exp_curve` | Index `0..6` dans `.ro 0x0070885C` |
| `42` | `befriend_class` | Classe `1..8` (`1/8 = 12,5 %` .. `1/1024 = 0,1 %`, `0x006521E0`) |
| `43..46` | `attitudes[4]` | 4 IDs d'Attitude tirés à l'obtention (`40 % / 30 % / 20 % / 10 %`) |
| `48` | `evolve_index` | `-1` ou index dans `CHARA_EVOLVE_INFO` (`39 × 16` o, `@0x2EBEC..`) |

---

## 3. Capacités chiffrées par coup (`battle_command_0.04d.cfg.bin` + `skill_config_0.03p.cfg.bin`)

Dans `battle_command_0.04d.cfg.bin` (`228 704` o, `1 564` `BATTLE_COMMAND_INFO` × 19 champs) :
- `field[0]` = `command_id`, `field[1]` = `name_id` (`skill_text_fr.cfg.bin`),
- `field[2]` = attente d'action (`3` normal, `5` Âmultime), `field[3]` = type (`0` Attaque, `1` Technique, `2` Envoûtement),
- `field[5]` = **nombre de coups (`hits`)** (ex. Jibanyan *Griffes acérées* `@0x041C4` : `2` coups ; *Fureur du chaton* `@0x11F7C` : `5` coups),
- `field[15]` = index dans `SKILL_CONFIG_INFO` (`skill_config_0.03p.cfg.bin`, `1 310 × 44` o) dont `field[5]` donne la **puissance par coup** (ex. *Griffes acérées* `skill[194]` = `10` × `2` coups ; *Feu* `skill[208]` = `70` × `1` coup).

## 4. Tribu Perfide / Wicked (`tribe_id == 9`) & Évolutions (`CHARA_EVOLVE_INFO`)

- **Tribu Perfide (`9`) :** **`18`** Yo-kai dans `CHARA_BASE_YOKAI_INFO` (`Malcibiade`, `Anguigne`, `Flambert`, `Injustin`, `Fielippine`, `Cyrustre`, `Maudicko`, `Ronéan`, `Gale de bain`, `Mabouhl`, etc.).
- **Évolutions par niveau :** **`39`** entrées `CHARA_EVOLVE_INFO` (`[level, target_param_id]`) dans `chara_param_0.03a.cfg.bin`.

## Utilisation de `tools/yokai.py`

```powershell
python tools/yokai.py --dir C:\chemin\extracted --name "Jibanyan"
python tools/yokai.py --dir C:\chemin\extracted --tribe 9
python tools/yokai.py --dir C:\chemin\extracted --evolutions
```
