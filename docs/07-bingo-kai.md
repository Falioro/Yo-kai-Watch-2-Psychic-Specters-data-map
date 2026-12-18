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
- **Tables de tirage (`CAPSULE_RATE_INFO`, `142` tables) :**
  - **`47`** pools uniques utilisés par les `8` machines à pièces (`68` associations, dont `PlayCoins(10)` qui pointe vers le même pool `0xFFFED2A7` au Présent et au Passé dans la version EU) ;
  - **`95`** pools restants = **`19` machines Bingo-kai Oni / Blasters** (`1` Heure de la Terreur + `4` parcours Blasters + `14` stages Boss) × **`5` rangs de prix (`1..5`)** (`47 + 95 = 142`, **100 % des pools expliqués**). Tous les `95` pools Oni/Blasters ont **`pool_index == 0`** → ils partagent tous le slot Xorshift128 **`0x3C` (`60`)**.
  - Sommes de poids : `113` tables à `100`, `24` tables à `200`.

## Algorithme de tirage prouvé dans `.code` (`ywCLoopCapsule`, `FUN_0040b81c`)

Décompilé avec Ghidra headless (`N2yw14ywCLoopCapsuleE @ 0x007F1A9B`, vtable
`@0x007FADE4`, routine de tirage **`0x0040B81C`**) :

1. **État Xorshift128 sauvegardé par slot (`16` octets = `4 × u32`) :**
   - Gestionnaire en RAM : `*(*(0x0081524C) + 0x10)` (lecture `0x006496A0`, écriture `0x004742A8`).
   - Index de slot : **`slot = pool_index - 1`** (`CAPSULE_RATE_INFO.field[1] - 1`),
     ou **`slot = 0x3C` (`60`)** par défaut et pour le **Bingo-kai Oni** (`bound = 10 000 = 0x2710 @ 0x0040BC60`).
2. **Sélection du lot :** `0x00674668` calcule `state[3] % total_weight` **sans avancer l'état**, puis le jeu prend `roll = (state[3] % total_weight) + 1` et sélectionne le premier lot dont le poids cumulé atteint `roll`.
3. **Avancement :** `0x0061E028(&state)` avance l'état Xorshift128 de **1 pas** et le sauvegarde (`0x004742A8`).
4. **Couleur de capsule :** utilise `(new_state[3] % sum(weights)) + 1` sur `CAPSULE_ITEM_INFO.fields[6..10]` sans réavancer l'état.

👉 **Tous les Bingo-kai (les 8 machines à pièces + le Bingo-kai Oni) sont donc 100 % prédictibles** dès que l'état Xorshift128 du slot est lu (en RAM via Azahar + GDB ou depuis la sauvegarde déchiffrée).

## Tables complémentaires (`capsule_config_0.03.cfg.bin`)

- **Effets de tirage (`CPSL_LOT_EFF_INFO`, `@0x190C4..0x1916C`) :** 3 niveaux (`2`, `3`, `4`) avec probabilités `1 % / 99 %`, `10 % / 90 %` et `30 % / 70 %` (`CPSL_LOT_EFF_INFO_DATA`, `6` entrées).
- **Paliers Bingo-kai Oni (`CPSL_ORGE_CALC_INFO`, `@0x19198..0x19360`) :** 5 profils de calcul de rang (`1..5`) à partir des Orbes Oni, chacun composé de `4` couples `(multiplicateur, seuil)` dans `CPSL_ORGE_CALC_INFO_DATA` (`20` entrées ; ex. profil 1 `@0x191B0..0x191E0` : `[15, 0]`, `[5.5, 2]`, `[2.5, 3]`, `[1, 10]`).
- **Garantie pièces régionales (*Traveler's Coins*) :** `FUN_0040b81c` incrémente/met à jour le compteur associé à `CAPSULE_RATE_INFO_DATA.field[2]` via `0x00413F58` (garantie au 15ᵉ tirage sans le Yo-kai régional).

## Les 19 machines Bingo-kai Oni & Blasters (`95` pools × `5` rangs, `@0x0C27C..0x179AC`)

Tous les `95` pools ci-dessous ont `pool_index == 0` et partagent le slot Xorshift128 **`0x3C` (`60`)** :

| # | Offset | Machine Oni / Blasters | Plage `pool_id` (rangs `1..5`) |
|---:|---|---|---|
| `0` | `0x0C27C` | Après Heure de la Terreur | `0xF6FEA97B .. 0xF1936D62` |
| `1` | `0x0C918` | Blasters — Parcours 1 | `0x2F478EA3 .. 0x282A4ABA` |
| `2` | `0x0CF24` | Blasters — Parcours 2 | `0x2E85E494 .. 0x29E8208D` |
| `3` | `0x0D548` | Blasters — Parcours 3 | `0x2CC35ACD .. 0x2BAE9ED4` |
| `4` | `0x0DBE4` | Blasters — Parcours 4 | `0x2D0130FA .. 0x2A6CF4E3` |
| `5` | `0x0E2C8` | Gourmet (nourriture) | `0x1B07FBBF .. 0x1C6A3FA6` |
| `6` | `0x0F114` | Savvy (EXPorbes) | `0x194145E6 .. 0x1E2C81FF` |
| `7` | `0x0F300` | Shinies (poupées / équipements) | `0x18832FD1 .. 0x1FEEEBC8` |
| `8` | `0x1002C` | Vitality (insectes / poissons) | `0x1DCC3954 .. 0x1AA1FD4D` |
| `9` | `0x12978` | Enigma (Ogralos) | `0x1C0E5363 .. 0x1B63977A` |
| `10` | `0x131AC` | Tentacle (McKraken) | `0x1E48ED3A .. 0x19252923` |
| `11` | `0x139F8` | Pound (Demuncher) | `0x1F8A870D .. 0x18E74314` |
| `12` | `0x14244` | Iron (Orqanos) | `0x14D6C030 .. 0x13BB0429` |
| `13` | `0x14A78` | Gloom (Lady Perpétua) | `0x1514AA07 .. 0x12796E1E` |
| `14` | `0x15264` | Tragedy (Potofeu) | `0xA279F6ED .. 0xA51432F4` |
| `15` | `0x15A98` | Flame (Rubeus J) | `0xA3BB9CDA .. 0xA4D658C3` |
| `16` | `0x1629C` | Swirl (Hardy Hound) | `0xA1FD2283 .. 0xA690E69A` |
| `17` | `0x16A40` | Ultimate (Hinozall) | `0xA03F48B4 .. 0xA7528CAD` |
| `18` | `0x179AC` | Destiny Dispenser (Triple Boss Rush) | `0x1AC59188 .. 0x1DA85591` |

## Exemple d'usage

```powershell
# Lister les 8 machines et leurs 68 pièces (avec noms FR si chara_text_fr / item_text_fr présents)
python tools/capsule.py --dir C:\chemin\vers\extracted --machines

# Afficher les probabilités exactes de la Pièce rouge (Présent : 0x4742B5C2, Passé : 0x49993DF0)
python tools/capsule.py --dir C:\chemin\vers\extracted --pool 0x4742B5C2

# Prédire les 10 prochains tirages à partir d'un état Xorshift128 (x y z w)
python tools/crank_predict.py --dir C:\chemin\vers\extracted `
    --pool 0x4742B5C2 --state 0x6C078966 0xDD5254A5 0xB9523B81 0x03DF95B3 --count 10

# Prédire en direct depuis Azahar (stub GDB -g 24689, partie chargée)
python tools/azahar_crank.py --dir C:\chemin\vers\extracted --machine 0 --count 5
python tools/azahar_crank.py --dir C:\chemin\vers\extracted --coin "5 étoiles" --oni --count 10
```
