# 16 — Objets, Fusions & Boutiques

Toutes les structures et invariants ci-dessous sont mesurés sur `yw2_a.fa` et
`yw2_lg_fr.fa`, et re-vérifiables via [`tools/items.py`](../tools/items.py) et
[`tools/validate.py`](../tools/validate.py).

## 1. Objets (`data/res/item/item_config_0.04b.cfg.bin`, `130 112` o)

L'invariant exact `ITEM_INDEX == 1 054` répartit les objets en **5 catégories** :

| Balise | Entrées | Champs / Pas | Offset début | Rôle |
|---|---:|---:|---|---|
| `ITEM_EQUIPMENT` | `74` | `25` (`112` o) | `0x0001C` | Équipements (badges, bracelets, anneaux, amulettes) |
| `ITEM_SOUL` | `415` | `25` (`112` o) | `0x02090` | Gemmes d'âme (`387` normales + `27` rares + `1` générique) |
| `ITEM_CONSUME` | `205` | `23` (`104` o) | `0x0D634` | Consommables (nourriture, remèdes, livres, EXPorbes, pièces) |
| `ITEM_IMPORTANT` | `162` | `18` (`84` o) | — | Objets clés / histoire / billets |
| `ITEM_CREATURE` | `198` | `19` (`88` o) | — | Insectes & poissons |

### Colonnes communes vérifiées (champs `0..11`)

- `field[0]` : `item_id` (CRC32)
- `field[1]` : `name_id` (résolu dans `item_text_fr.cfg.bin`, `1 326` `NOUN_INFO` + `782` `TEXT_INFO`)
- `field[6]` : pile maximale dans l'inventaire (`99` pour équipements/consommables, `1` pour âmes)
- `field[10]` : prix de vente (ex. `@0x0001C` équipement = `180`, `@0x0D634` consommable = `30`)
- `field[11]` : prix d'achat (ex. `@0x0001C` = `1 800`, `@0x0D634` = `100`)

---

## 2. Fusions (`data/res/shop/combine_config.cfg.bin`, `4 128` o)

**`99` recettes `COMBINE_INFO`** (`8` champs, stride `40` o, depuis `@0x0001C`) :
`[kind_a, id_a, kind_b, id_b, kind_result, id_result, combine_id, flag]`, avec
`0 = Yo-kai` (`CHARA_PARAM_INFO`) et `1 = Objet` (`item_config_0.04b`).

| Type de fusion (`kind_a, kind_b → kind_result`) | Nombre |
|---|---:|
| Yo-kai + Objet → Yo-kai (`0, 1 → 0`) | **`47`** |
| Objet + Objet → Objet (`1, 1 → 1`) | **`36`** |
| Yo-kai + Yo-kai → Yo-kai (`0, 0 → 0`) | **`16`** |
| **Total** | **`99`** |

---

## 3. Boutiques (`data/res/shop/shop_shp*.cfg.bin`, `91` fichiers dans `yw2_a.fa`)

- **`91` fichiers** (`shop_shpB001_0.01n.cfg.bin`, etc.) ;
- **`710` articles** (`SHOP_CONFIG_INFO`, `11` champs, `field[0] = item_id`) ;
- **`419` conditions de déblocage** (`SHOP_VALID_CONDITION`) réparties sur `61`
  boutiques conditionnées (rang de montre, chapitre, version).

## Usage

```powershell
python tools/items.py --dir C:\chemin\vers\extracted --summary
python tools/items.py --dir C:\chemin\vers\extracted --fusions
python tools/items.py --archive C:\chemin\vers\yw2_a.fa --dir C:\chemin\vers\extracted --shops
```
