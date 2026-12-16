# 09 — Sceaux légendaires (`legend_config_0.01b.cfg.bin`)

Fichier : `data/res/character/legend_config_0.01b.cfg.bin` (`yw2_a.fa`, `928` o,
`10` nœuds, encodage UTF-8, pied T2b présent).

## Structure de `LEGEND_DATA_CONFIG` (`8` entrées × `92` o, `20` champs)

| Champs | Type | Rôle |
|---|---|---|
| `0` | `u32` | Identifiant CRC32 du sceau |
| `1` | `u32` | `param_id` du Yo-kai légendaire (`CHARA_PARAM_INFO.field[0]`) |
| `2..17` | `8 × (u32, u32)` | 8 paires `(param_id_requis, indice_visible)` (`1` = silhouette/indice affiché, `0` = caché) |
| `18` | `u32` | Nombre de Yo-kai requis (`8` sur les 8 entrées) |
| `19` | `u32` | Index de page dans le Médallium (`0` à `7`) |

## Les 8 sceaux mesurés (croisés avec `chara_text_fr.cfg.bin`)

| Page | Offset | Légendaire | Les 8 Yo-kai requis (`*` = indice visible par défaut) |
|---:|---|---|---|
| `0` | `0x01C` | **Shogunyan** | Télémir\*, Dracounet, Lulugubre\*, Jibanyan\*, Baku, Flamente\*, Cigalopin\*, Insomnelle |
| `1` | `0x078` | **Komashura** | Scolérique\*, Feulion\*, Cho-cho, Sale de bain, Etna Magma\*, Vexturgeon, Zerberker, Parantonn\* |
| `2` | `0x0D4` | **Gorgouille** | Scarnage, Barakabo, Oronyan, Damona, Tata Câlin, Éterna, Dente, Octorgombre |
| `3` | `0x130` | **Déballerine** | Maître Nyada, Sirénée\*, Faux Kappa\*, Parasolal\*, Métaureaulog\*, Triptic-tac\*, Brumella\*, Démophage |
| `4` | `0x18C` | **Camaïeul** | Mme Papilla\*, Grégri­gry, Donchan, Pépésbrouf\*, Vitapillon, Dynamo, Salsalga\*, Misterre |
| `5` | `0x1E8` | **Savantard** | Fouétar, Pachycoul\*, Bababou, Kyubi, Grainpère, Pégaz\*, Octorgone, Wakapoeira\* |
| `6` | `0x244` | **Cabotin** | Bicorniot, Rugis, Racaïd, Pitou\*, Babalance, Donjouant\*, Volatriste, Sabrille\* |
| `7` | `0x2A0` | **Slurpent** | Vampéric, Chyper, Geeko, Kappadissi, Kyrycorne, Précyeux, Arachnia, Sireine-mère |
