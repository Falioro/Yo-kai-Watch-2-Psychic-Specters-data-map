# 20 — Rencontres par carte, Filtres Heure/Météo/Montre & Yo-kai Spots

## 1. Archives de cartes `.pck` (`XPCK`, `562` cartes dans `yw2_a.fa`)

Les données fines de chaque zone sont regroupées dans **`562` archives `XPCK`**
sous `data/res/map/<map_id>/<map_id>.pck` (ex. `t101g00.pck`, `171 156` o,
`15` fichiers internes compressés L5CC) :

- **`<map>_enc_0.03a.cfg.bin`** : tables de rencontres locales de la carte ;
- **`<map>_enc_pos.cfg.bin`** : positions d'apparition des ennemis ;
- **`<map>_watchmap_0.02c.cfg.bin`** : points de détection de la Lentille Yo-kai
  (arbres, buissons, voitures, distributeurs) ;
- **`<map>_oneplace_0.01h.cfg.bin`** & **`<map>_oneplace_pos_0.01f.cfg.bin`** :
  Yo-kai fixes sur la carte ;
- **`<map>_tbox.cfg.bin`** : coffres au trésor ;
- **`<map>_quest_trigger_0.03c.cfg.bin`** & **`<map>.xq`** : déclencheurs et scripts.

Les groupes de combat partagés résident dans
`data/res/battle/common_enc_0.03a.cfg.bin` (`93 984` o, `432` `ENCOUNT_TABLE_INFO`,
`607` `ENCOUNT_TABLE_INFO_CHARA`) et `data/res/battle/enc_chr_act_prm_0.03a.cfg.bin`
(`9 600` o, `392` `ENC_ACT_PARAM_INFO`).

---

## 2. Filtrage dynamique par heure, météo et rang de montre (prouvé en C Ghidra)

La boucle de rafraîchissement des apparitions sur la carte est prouvée dans
**`FUN_0048e4f4` (`0x0048E4F4`)**, **`FUN_0048e864` (`0x0048E864`)**,
**`FUN_0048ed20` (`0x0048ED20`)**, **`FUN_0048fa28` (`0x0048FA28`)** et
**`FUN_0048fc28` (`0x0048FC28`)** :

- Capacité maximale : **`480`** (`0x1E0`) emplacements d'apparition par carte ;
- Période de renouvellement : **`1 800` frames** (`30` s à 60 Hz, `@0x0048E860` / `@0x0048FC14`) ;
- Filtres appliqués à chaque renouvellement ou transition :
  1. **Météo courante** via `0x0040E254()` ;
  2. **Jour / Nuit** via `0x0040E594(3)` (`0` = `06:00–17:59`, `3` = `18:00–05:59`) ;
  3. **Rang de Yo-kai Watch (`E..S`)** via **`0x0040F420()`** (`*(u8*)(*(*(0x0081521C)+0x10)+0x2E)`), comparé au rang requis du Yo-kai (`(*(byte *)(chara + 0x18) & 0xF) <= watch_rank` dans `FUN_0048e864`).

---

## 3. Yo-kai Spots (`data/res/map/yokaispot_common_0.03c.cfg.bin`)

- **Fichier :** `32 960` o dans `yw2_a.fa` (textes FR dans `data/res/text/menu/yspotmenu_text_fr.cfg.bin`, `21 936` o).
- **Contenu prouvé (`nombre × pas`) :**
  - **`170`** `YS_DATA` (les 170 Yo-kai Spots / lieux insolites) ;
  - **`207`** `YS_YOKAI` (Yo-kai associés aux spots) ;
  - **`234`** `YS_NPC` (PNJ / objets déclencheurs).
- Scripts associés : `seq/event/cmn_yokaispot_event.xq`, `seq/event/ev_yspot_cmn.xq`, `seq/event/ev_yspot_lookat.xq`.
- API native `XQ32` (`0x00817504..0x0081796C`) : `YS_IsActive_Yokai @ 0x004BEB10`, `YS_IsFind_Yokai @ 0x004BF664`, `YS_CheckYokaiBaseID @ 0x004BE594`.

## Utilisation de `tools/encounters.py`

```powershell
# Lister les 170 Yo-kai Spots
python tools/encounters.py --dir C:\chemin\extracted --spots

# Lister les fichiers internes d'une carte .pck (XPCK) depuis yw2_a.fa
python tools/encounters.py --archive C:\chemin\yw2_a.fa --map t101g00
```
