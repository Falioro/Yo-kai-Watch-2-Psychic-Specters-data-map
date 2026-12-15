# 03 — Cartographie des tables principales (`.cfg.bin`)

Toutes les dimensions ci-dessous sont vérifiées arithmétiquement (`nombre × pas`)
par [`tools/validate.py`](../tools/validate.py) à partir de
[`data/tables.json`](../data/tables.json).

## Synthèse des 15 tables de référence vérifiées

| Fichier | Archive | Taille (o) | Nœuds | Balises principales (`nombre × pas`) |
|---|---|---:|---:|---|
| `chara_base_0.04c.cfg.bin` | `yw2_a.fa` | `110 912` | `1 187` | `604 × 120` `CHARA_BASE_YOKAI_INFO`, `551 × 68` `CHARA_BASE_INFO` |
| `chara_param_0.03a.cfg.bin` | `yw2_a.fa` | `195 696` | `1 265` | `707 × 232` `CHARA_PARAM_INFO`, `185 × 132` `BOSS_PARTS_INFO`, `39 × 16` `CHARA_EVOLVE_INFO` |
| `chara_ability_0.04b.cfg.bin` | `yw2_a.fa` | `63 632` | `1 625` | `358 × 24` `CHARA_ABILITY_CONFIG_INFO`, `359 × 88` `EFF_DATA`, `188 × 84` `EFFECT_INFO` |
| `skill_config_0.03p.cfg.bin` | `yw2_a.fa` | `76 192` | `2 030` | `1 310 × 44` `SKILL_CONFIG_INFO`, `699 × 24` `SKILL_TORITUKU_INFO`, `9 × 136` `SKILL_GROWTH_INFO` |
| `soul_config_0.04b.cfg.bin` | `yw2_a.fa` | `19 968` | `1 603` | `387 × 16` `SOUL_NORMAL_CONFIG_INFO`, `27 × 24` `SOUL_RARE_CONFIG_INFO` |
| `item_config_0.04b.cfg.bin` | `yw2_a.fa` | `130 112` | `2 199` | `1 054 × 20` `ITEM_INDEX` = `415` âmes + `205` conso + `198` créatures + `162` clés + `74` équip. |
| `capsule_config_0.03.cfg.bin` | `yw2_a.fa` | `104 080` | `3 843` | `600 × 52` `CAPSULE_ITEM_INFO`, `142 × 16` `CAPSULE_RATE_INFO`, `2 759 × 24` `RATE_DATA` |
| `legend_config_0.01b.cfg.bin` | `yw2_a.fa` | `928` | `10` | `8 × 92` `LEGEND_DATA_CONFIG` (8 Yo-kai légendaires) |
| `combine_config.cfg.bin` | `yw2_a.fa` | `4 128` | `101` | `99 × 40` `COMBINE_INFO` (99 fusions) |
| `battle_config_0.09k.cfg.bin` | `yw2_a.fa` | `11 296` | `486` | `120` `BTL_PURIFY_EXP_INFO`, `100` `BTL_DROP_TABLE_INFO`, `94` `BTL_TURN_WAIT_TIME_INFO`, `16` `BTL_FRIEND_BONUS_INFO` |
| `battle_command_0.04d.cfg.bin` | `yw2_a.fa` | `228 704` | `3 581` | `1 564 × 88` `BATTLE_COMMAND_INFO`, `1 761 × 44` `STEFF_INFO`, `163 × 20` `COND_INFO`, `86 × 16` `AI_ACT_CONDITION` |
| `common_enc_0.03a.cfg.bin` | `yw2_a.fa` | `93 984` | `1 392` | `432 × 136` `ENCOUNT_TABLE`, `956 × 36` `ENCOUNT_CHARA` |
| `quest_config_0.06b.cfg.bin` | `yw2_a.fa` | `102 832` | `2 764` | `147 × 80` `QUEST_CONFIG`, `786 × 44` `QUEST_PHASE` |
| `chara_text_fr.cfg.bin` | `yw2_lg_fr.fa` | `119 328` | `1 159` | `707 × 68` `NOUN_INFO`, `448 × 24` `TEXT_INFO` |
| `item_text_fr.cfg.bin` | `yw2_lg_fr.fa` | `159 680` | `2 112` | `1 326 × 68` `NOUN_INFO`, `782 × 24` `TEXT_INFO` |

## Invariants internes prouvés

1. **Inventaire des objets (`item_config_0.04b.cfg.bin`) :**
   `ITEM_INDEX` (`1 054`) == `ITEM_SOUL` (`415`) + `ITEM_CONSUME` (`205`) +
   `ITEM_CREATURE` (`198`) + `ITEM_IMPORTANT` (`162`) + `ITEM_EQUIPMENT` (`74`).
2. **Bingo-kai (`capsule_config_0.03.cfg.bin`) :**
   Sur les `600` entrées `CAPSULE_ITEM_INFO`, la somme des 5 poids de tirage
   `fields[6..10]` vaut exactement `100` (`402` entrées) ou `0` (`198` entrées),
   aucune exception (`600 / 600`).
3. **Croisement Yo-kai (`chara_param_0.03a` ↔ `chara_base_0.04c` ↔ `chara_text_fr`) :**
   - `CHARA_PARAM_INFO.field[0]` = `param_id` (CRC32), `field[1]` = `base_id`
     (`706 / 707` pointent directement sur un `CHARA_BASE_YOKAI_INFO.field[0]`).
   - `CHARA_PARAM_INFO.fields[2..6]` = stats de base Lv.1 (`PV, FOR, ESP, DÉF, VIT`).
   - `CHARA_PARAM_INFO.fields[7..11]` = stats max Lv.99 (`PV, FOR, ESP, DÉF, VIT`).
   - Exemple vérifié (`@0x1C` dans `chara_param_0.03a.cfg.bin`) :
     `param_id = 0x79F3AA36`, `base_id = 0x1FF85A03` (**Woko**), Lv.1 = `[33, 9, 5, 6, 8]`, Lv.99 = `[319, 160, 70, 82, 130]`.
   - Exemple vérifié (`@0x1EC`) :
     `param_id = 0x6B4605D8`, `base_id = 0x0D4DF5ED` (**Pagno**), Lv.1 = `[40, 11, 5, 6, 8]`, Lv.99 = `[378, 189, 84, 89, 150]`.
