# 07 — Bingo-kai (`capsule_config_0.03` & `capsule_machine_config_0.03`)

Le système de Bingo-kai de Yo-kai Watch 2 : Spectres Psychiques repose sur deux
fichiers `.cfg.bin` dans `yw2_a.fa` (`data/res/capsule/`), vérifiés par
[`tools/capsule.py`](../tools/capsule.py) et [`tools/validate.py`](../tools/validate.py) :

- `capsule_machine_config_0.03.cfg.bin` (`2 240` o, `94` nœuds) : **`8`**
  machines pour **`68`** associations `(pièce → pool de tirage)`.
- `capsule_config_0.03.cfg.bin` (`104 080` o, `3 843` nœuds) : **`600`** lots
  (`CAPSULE_ITEM_INFO`), **`142`** tables de tirage (`CAPSULE_RATE_INFO`,
  `2 759` entrées `CAPSULE_RATE_INFO_DATA`), **`5`** tables Bingo-kai Oni
  (`CPSL_ORGE_CALC_INFO`, `20` entrées) et **`3`** tables d'effets de tirage
  (`CPSL_LOT_EFF_INFO`).

## Les 8 machines (`capsule_machine_config_0.03.cfg.bin`)

| # | Offset | ID Machine | Pièces | Rôle identifié |
|---:|---|---|---:|---|
| `0` | `0x01C` | `0x63CB0BBA` | `32` | **Bingo-kai du Présent** (8 couleurs, 5 étoiles, 4 mystère, 4 frisson, clinquante, 9 régionales, joyeuse, spéciale, Pile ou passe, Super pile ou passe, 10 pièces de jeu 3DS) |
| `1` | `0x33C` | `0x752F5D3C` | `30` | **Bingo-kai du Passé** (tables distinctes pour les 8 couleurs, 5 étoiles et spéciale ; partage les pièces mystère/frisson/régionales/10 pièces de jeu) |
| `2` | `0x62C` | `0x1176EE41` | `1` | **Voie du Mystère** (`Pièce mystère` → `0x15B35EA5`) |
| `3` | `0x664` | `0x887FBFFB` | `1` | **Voie du Mystère** (`Pièce mys. (sanglier)` → `0x62B46E33`) |
| `4` | `0x69C` | `0xFF788F6D` | `1` | **Voie du Mystère** (`Pièce mystère (cerf)` → `0x54294050`) |
| `5` | `0x6D4` | `0x611C1ACE` | `1` | **Voie du Mystère** (`Pièce mys. (papillon)` → `0x232E70C6`) |
| `6` | `0x70C` | `0x725F372A` | `1` | **Machine Pile ou passe** (`Pile ou passe` → `0x377BE3C6`) |
| `7` | `0x744` | `0x69A7A7A9` | `1` | **Bingo-kai gagnant** (`Pièce B-k gagnant` → `0x2443B4DF`, exclusivité Spectres Psychiques) |

## Invariants vérifiés

- **Référentiel des pools :** les **`68 / 68`** `pool_id` référencés dans
  `capsule_machine_config_0.03.cfg.bin` existent tous dans `capsule_config_0.03.cfg.bin`
  (vérifié par `tests/test_capsule.py`).
- **Poids de capsule (`CAPSULE_ITEM_INFO`, `600` entrées × `52` o) :**
  `sum(fields[6..10])` vaut exactement `100` (`402` entrées) ou `0` (`198` entrées).
- **Tables de tirage (`CAPSULE_RATE_INFO`, `142` tables) :** `113` tables ont
  une somme de poids égale à `100`, `24` tables à `200`.

## Exemple d'usage

```powershell
# Lister les 8 machines et leurs 68 pièces (avec noms FR si chara_text_fr / item_text_fr présents)
python tools/capsule.py --dir C:\chemin\vers\extracted --machines

# Afficher les probabilités exactes de la Pièce rouge (Présent : 0x4742B5C2, Passé : 0x49993DF0)
python tools/capsule.py --dir C:\chemin\vers\extracted --pool 0x4742B5C2
```
