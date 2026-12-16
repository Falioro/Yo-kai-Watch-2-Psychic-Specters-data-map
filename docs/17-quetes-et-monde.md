# 17 — Quêtes & Rencontres (`quest_config_0.06b` & `common_enc_0.03a`)

## 1. Quêtes (`data/res/quest/quest_config_0.06b.cfg.bin`, `102 832` o)

Validé par [`tools/quests.py`](../tools/quests.py) et [`tools/validate.py`](../tools/validate.py) :

| Balise | Entrées | Champs / Pas | Rôle |
|---|---:|---:|---|
| `QUEST_CONFIG` | **`147`** | `17` (`80` o) | Définition de chaque quête (depuis `@0x0001C`) |
| `QUEST_PHASE` | **`786`** | `9` (`44` o) | Étapes séquentielles des quêtes |
| `QUEST_PURPOSE_POS` | `741` | `4` (`24` o) | Marqueurs de carte / coordonnées d'objectif |
| `QUEST_PURPOSE_DETAIL` | `702` | `2` (`16` o) | Détails d'objectif |
| `QUEST_NECESSARY_CONDITION` | `213` | `3` (`20` o) | Prérequis de déblocage |
| `QUEST_RSLT_ITEM` | **`163`** | `2` (`16` o) | Récompenses d'objets en fin de quête |

### Colonnes vérifiées de `QUEST_CONFIG` (`17` champs)

- `field[0]` : `quest_id` (CRC32, ex. `@0x001C` = `0x4AC6E7C3`)
- `field[1]` : catégorie (`1` = histoire / quêtes principales, etc.)
- `field[2]` : numéro séquentiel (`1, 2, 3, ...`)
- `field[5]` : hash titre/descripteur (`0x8467F2EA`, etc.)
- `field[6]` : index de début dans `QUEST_PHASE` (`0`, `6`, `11`, ...)
- `field[7]` : nombre de phases (`6`, `5`, `6`, ...)

### Textes de quêtes (`yw2_lg_fr.fa` → `data/res/text/quest_text_fr.cfg.bin`)

- Taille : **`153 808` o**, `755` nœuds, encodage UTF-8, pied T2b présent.
- **`753` entrées `TEXT_INFO`** (`4` champs, stride `24` o, ex. `@0x001C`
  `0xBEDD9DA2` = *« Une sortie en famille »*, `@0x0034` `0x95F0CE61` = *« Deux
  beignets, deux recettes »*).

---

## 2. Rencontres globales (`data/res/battle/common_enc_0.03a.cfg.bin`, `93 984` o)

- **`432` `ENCOUNT_TABLE`** (`30` champs, stride `136` o) : compositions de
  groupes d'ennemis.
- **`956` `ENCOUNT_CHARA`** (`7` champs, stride `36` o) : instances d'ennemis
  référencées par les tables de rencontres.

## Usage

```powershell
python tools/quests.py --dir C:\chemin\vers\extracted
python tools/quests.py --dir C:\chemin\vers\extracted --grep beignet
```
