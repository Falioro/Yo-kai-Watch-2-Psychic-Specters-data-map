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

## 4. Layout RAM de l'inventaire (`0x00815204`) & édition en direct (Azahar)

Les objets de l'inventaire n'ont **pas d'adresse RAM fixe par objet** : le jeu alloue dynamiquement des slots dans **4 conteneurs (`bucket`) de `0x2C` octets** regroupés dans `item_mgr = *(u32 *)(*(u32 *)0x00815204 + 0x10)` (`@0x004BEC90`, `@0x004A8388..0x004A8428`) :

| Bucket | Offset dans `item_mgr` | Classe C++ (vtable) | Sous-section save | Capacité max | Catégories (`field[2]`) |
|---|---|---|---|---:|---|
| **`0`** | `+0x04` | `ywGDDInventoryConsume` (`0x007FD398`) | `0x04` (`@0x004A846C`) | **`430`** (`@0x004A8684`) | `ITEM_CONSUME` (`10`, `20`) + `ITEM_CREATURE` (`30` : 102 insectes `field[3]==20`, 96 poissons `field[3]==21`) |
| **`1`** | `+0x30` | `ywGDDInventoryEquipment` (`0x007FD838`) | `0x05` (`@0x004A8E18`) | **`90`** (`@0x004A8F70`) | `ITEM_EQUIPMENT` (`50`) |
| **`2`** | `+0x5C` | `ywGDDInventoryImportant` (`0x007FD860`) | `0x06` (`@0x004A9084`) | **`180`** (`@0x004A9060`) | `ITEM_IMPORTANT` (`60`, `61`, `70`) |
| **`3`** | `+0x88` | `ywGDDInventorySoul` (`0x007FC65C`) | `0x13` (`@0x004A7EFC`) | **`100`** (`@0x004A7ED8`) | `ITEM_SOUL` (`40`) |

Dans chaque conteneur `bucket` : `+0x04` = `slots_base`, `+0x0C` = `used_count`, `+0x10` = `next_uid`, `+0x14` = `capacity` (`u16`), `+0x16` = `stride` (`u16`), `+0x18` = `bitmap_ptr` (`u32[]`, bit `i & 31` du mot `i >> 5`, `@0x005B9A88` / `@0x006699EC`), `+0x28` = `bucket_type` (`s8`).  
Dans chaque slot (`slots_base + i * stride`) : `+0x00` = `vtable`, `+0x04` = `handle` (`(next_uid << 16) | (bucket_type << 12) | slot_idx`), `+0x08` = `item_id` (CRC32), `+0x0C` = quantité (`u8`, buckets 0/1) ou `exp` (`u16`) + `level` (`+0x0E`, `u8`) + `equipped` (`+0x0F`, `u8`) pour le bucket 3.

---

## Usage

```powershell
python tools/items.py --dir C:\chemin\vers\extracted --summary
python tools/items.py --dir C:\chemin\vers\extracted --fusions
python tools/items.py --archive C:\chemin\vers\yw2_a.fa --dir C:\chemin\vers\extracted --shops

# Inventaire en direct sur Azahar (stub GDB 127.0.0.1:24689)
python tools/azahar_inventory.py --dir C:\chemin\vers\extracted --list
python tools/azahar_inventory.py --dir C:\chemin\vers\extracted --search "EXPorbe"
python tools/azahar_inventory.py --dir C:\chemin\vers\extracted --give "Méga EXPorbe" --qty 10 --dry-run
python tools/azahar_inventory.py --dir C:\chemin\vers\extracted --give "Méga EXPorbe" --qty 10
```
