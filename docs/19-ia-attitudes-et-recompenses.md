# 19 — Comportement IA, Attitudes, Butin & Récompenses (EXP / Argent)

## 1. Comportement IA & 12 Attitudes (`battle_ai_0.01.cfg.bin`, `battle_rule_config_0.03g.cfg.bin`)

En plus de la table de dispatch des conditions IA en `.data` (`0x0083EA00`),
les poids et multiplicateurs d'action sont stockés dans deux tables binaires de
`yw2_a.fa` (`data/res/battle/`) :

- **`battle_ai_0.01.cfg.bin`** (`4 864` o) :
  - **`BTL_AI_GAMBIT_INFO`** (`13` entrées × `20` o, `@0x001C..`) : les **12 Attitudes** (+ 1 profil neutre) ;
  - **`BTL_AI_GAMBIT_DATA`** (`105` règles × `32` o, `@0x0134..`) : `[condition_crc32, mult_attaque_%, mult_technique_%, mult_envoutement_%, mult_garde_%, flag]` (ex. `100` = `×1.0`, `300` = `×3.0`, `500` = `×5.0`, `1000` = `×10.0`) ;
  - **`BTL_AI_SP_RATE_INFO`** (`3` entrées `@0x0F60`, seuils `[800, 1000, 1500, 2000]`), **`BTL_AI_PURIFY_RATE_INFO`** (`5` entrées `@0x0FBC`), **`BTL_AI_CHANGE_CHARA_INFO`** (`2` entrées `@0x0E68`, `10` `BTL_AI_CHANGE_CHARA_DATA`).
- **`battle_rule_config_0.03g.cfg.bin`** (`21 936` o) :
  - **`57`** `BTL_RULE_INFO` (`× 12` o) et **`261`** `BTL_RULE_INFO_RULE_DATA` (`× 76` o).
- **Poids de base par Yo-kai :** stockés dans `CHARA_PARAM_INFO.fields[14, 16, 18, 20]` (somme = `100`), flemme en `field[21]`, et `4` Attitudes tirables (`40 % / 30 % / 20 % / 10 %`) en `fields[43..46]`.

---

## 2. Butin / Drops en % (`CHARA_PARAM_INFO` & `BTL_DROP_TABLE_INFO`)

- **Par Yo-kai :** `CHARA_PARAM_INFO.fields[36..39]` donnent directement `(drop1_item_id, drop1_rate_%, drop2_item_id, drop2_rate_%)` (ex. Jibanyan `@0x06B0C` : `40 %` commun / `13 %` rare ; Shogunyan `@0x10B74` : `45 %` / `5 %`).
- **Tables de drop globales :** `BTL_DROP_TABLE_INFO` (`100 × 16` o) dans `battle_config_0.09k.cfg.bin`.

---

## 3. Formules exactes d'EXP et d'Argent de fin de combat (prouvées en ARM32)

Soit `B` la valeur de base du Yo-kai vaincu (`CHARA_PARAM_INFO.field[34]` pour l'EXP, `field[33]` pour l'Argent) et `L` son niveau :

### EXP gagnée — **`0x0055CA74 .. 0x0055CAD0`** (pool `@0x0055CAD4..0x0055CADC` : `10.0f`, `500.0f`, `20.0f`)

$$\text{EXP}(B, L) = \begin{cases}
\left\lfloor \dfrac{L^2 \cdot B}{500} + \dfrac{B}{20} + L \right\rfloor & \text{si } B \le 80 \\[8pt]
\left\lfloor \dfrac{L^2 \cdot B}{10} + \dfrac{B}{10} + L \right\rfloor & \text{si } 81 \le B \le 100 \\[8pt]
B & \text{si } B > 100 \text{ (ou drapeau } r_2 \ne 0\text{)}
\end{cases}$$

### Argent gagné — **`0x0055CEEC .. 0x0055CF48`** (pool `@0x0055CF4C..0x0055CF54` : `10.0f`, `1000.0f`, `1.5f`)

$$\text{Argent}(B, L) = \begin{cases}
\left\lfloor \dfrac{L^2 \cdot B}{1000} + \dfrac{B}{1.5} + L \right\rfloor & \text{si } B \le 80 \\[8pt]
\left\lfloor \dfrac{L^2 \cdot B}{10} + \dfrac{B}{10} + L \right\rfloor & \text{si } 81 \le B \le 100 \\[8pt]
B & \text{si } B > 100 \text{ (ou drapeau } r_2 \ne 0\text{)}
\end{cases}$$

Implémentation bit-à-bit dans [`tools/ai_rewards.py`](../tools/ai_rewards.py) et tests dans [`tests/test_ai_rewards.py`](../tests/test_ai_rewards.py).
