# 11 — Combat, Dégâts, Précision, Garde, IA & Amitié

**Statut : ✅** — toutes les tables `.cfg.bin` ci-dessous et les formules
complètes de **dégâts bruts (Attaque, Technique, Critique, Garde, Variance,
plafond `1..999`)**, **précision/esquive**, **amitié (Befriending)**, **Vitesse**,
**Bonus de Tribu**, **Âmultimes** et **Lueurs** sont prouvées par décompilation
C (Ghidra headless sur `code.bin`, base `0x00100000`) et par leurs offsets
exacts.

---

## 1. Formule de dégâts, critiques, garde & plafond (`FUN_0056e330`, `0x0056E330`)

Constantes flottantes vérifiées directement dans les pools littéraux
`0x0056E6FC..0x0056E720`, `0x0056F018..0x0056F024` et `0x0056F458` :

- **Attaque physique (`*param_6 == [0x0056E6F8]`, `STR` via `FUN_00662c34`, `DEF` via `FUN_00662be4` / `DEF_crit` via `FUN_0065ebdc`) :**
  - **Normal (`param_8 == 0`) :**
    $$\text{dmg} = \frac{(\text{FOR} + \text{puiss} \times \text{coups}) \times 0.5 - \text{DÉF} \times 0.25}{\text{coups}}$$
    (`0.5 = 0x3F000000 @ 0x0056E700`, `0.25 = 0x3E800000 @ 0x0056E704`).
  - **Critique (`param_8 != 0`) :**
    $$\text{dmg} = \frac{(\text{FOR} + \text{puiss} \times \text{coups}) \times \frac{2}{3} - \text{DÉF}_{\text{crit}} \times 0.1}{\text{coups}}$$
    (`2/3 = 0x3F2AAAAB @ 0x0056E720`, `0.1 = 0x3DCCCCCD @ 0x0056E708`), multiplié par le talent *Critique extrême* (`[0x0056E724]`) si présent.

- **Technique élémentaire (`*param_6 == [0x0056F010]`, `ESP` via `FUN_00662c0c`, 6 éléments `1..6` via `FUN_0065fa64`) :**
  - *Perce-élément* (`[0x0056F014]`) : remonte toute affinité `< 1.0` à `1.0`.
  - **Normal (`param_8 == 0`) :**
    $$\text{dmg} = \frac{\left((\text{ESP} + \text{puiss} \times \text{coups}) \times \left(\frac{1}{3} + 0.1\right) - \text{DÉF} \times \frac{1}{7}\right) \times \text{affinité}}{\text{coups}}$$
    (`1/3 = 0x3EAAAAAB @ 0x0056F020`, `0.1 = 0x3DCCCCCD @ 0x0056E708`, `1/7 = 0x3E124925 @ 0x0056F024`).
  - **Critique (`param_8 != 0`) :**
    $$\text{dmg} = \frac{\left((\text{ESP} + \text{puiss} \times \text{coups}) \times (0.4 + 0.2) - \text{DÉF}_{\text{crit}} \times \frac{1}{14}\right) \times \text{affinité}}{\text{coups}}$$
    (`0.4 = 0x3ECCCCCD @ 0x0056F018`, `0.2 = 0x3E4CCCCD @ 0x0056E6FC`, `1/14 = 0x3D924925 @ 0x0056F01C`).

- **Garde (`param_7 == 1 || 3`) :**
  Multiplie les dégâts par **`0.5`** (`0x3F000000`), ou **`0.25`** (`0x3E800000`) si le bit `0x20` est actif sur `def + 0x380`, ou par le facteur de talent de garde (`[0x0056F44C]`), puis arrondit au supérieur (`ceil`).
- **Variance & bornage final :**
  Variance via `FUN_0056d128` (hors Garde / dégâts fixes ; en borne basse `param_9 & 1` : `dmg - (1.0 + dmg * 0.1)`), puis **`clamp(int(dmg), 1, 999)`** (`[0x0056F458] = 0x3E7 = 999`).
- **Wrapper d'exécution (`FUN_0056ffd4`, `0x0056FFD4`) :**
  Appelle `FUN_0056e330`, positionne les drapeaux faiblesse (`0x40`, affinité `> 1.0`) / résistance (`0x80`, affinité `< 1.0`), gère le renvoi/absorption et borne à `999` (`[0x0057042C]`).

---

## 2. Précision & Esquive (`FUN_0056dbbc`, `0x0056DBBC`)

Constantes lues dans `battle_variable_config_0.09b.cfg.bin` (`201` entrées `VALUE_INFO`) par `FUN_0055c97c(crc32)` (pools `0x0056E0F0..0x0056E0FC`) :

| Constante | CRC32 | Offset `battle_variable_config_0.09b` | Valeur |
|---|---|---|---:|
| `ACC_BASE` | `0x7113CE94` | `0x009C` | `98.0` |
| `ACC_DIV` | `0x01CC86DE` | `0x00AC` | `5.0` |
| `ACC_MIN` | `0x0DA2CCCB` | `0x00BC` | `75.0` |
| `ACC_MAX` | `0x31AFF392` | `0x00CC` | `98.0` |

1. Calcule `base = clamp((int)((VIT_att - VIT_def) / 5.0 + 98.0), 75, 98)` (`VIT` via `FUN_00662bbc`).
2. Multiplie par la précision propre de l'Attaque (`FUN_006588b0`, bornée `[0.5, 4.0]`), puis soustrait les malus d'esquive (talents adverses comme *Sphère gazeuse* / *Prédiction*).
3. Effectue le tirage sur le **canal 0 (Dés de combat)** : `roll = FUN_0055d920(0, 99)` ; rate (`return 1`) si `(100 - esquive) * int(base * mult) <= roll * 100`.

---

## 3. Coups critiques (`FUN_00570500`, `0x00570500`) & Paliers de stats (`FUN_0055d10c`, `0x0055D10C`)

### Jet de coup critique (`FUN_00570500`, appelé depuis l'orchestrateur `FUN_00570f08`)
- Vérifie d'abord l'immunité critique de la cible (`[0x00570784]`, ex. *Peau brillante* / *Cou de girafe*).
- Constantes lues dans `battle_variable_config_0.09b.cfg.bin` :
  - Facteur d'échelle `scale = 64.0` (`0xD24246F9 @ 0x015C`, pool `0x0057078C`) ;
  - Bonus si la cible flâne (`bit 0x08` sur `cible + 0x3C8`) : `(int)6.5 = +6` (`0xD29257B0 @ 0x016C`, pool `0x00570790`).
- Somme `bonus` = critique propre de l'Attaque (`FUN_006588b0`) + `+6` (flâne) + talents/équipements (`[0x00570794]`, `[0x00570798]`, `[0x0057079C]`).
- Tirage sur le **canal 0** : `roll = FUN_0055d920(0, scale * 99)` ; **critique (`return 1`)** si `roll < (1 + bonus) * scale`, soit exactement **`(1 + bonus) / 99`**.

### Paliers de stats (`-8` à `+8`, `FUN_0065f588` → `FUN_0055d10c`)
`FUN_0055d10c` borne le palier dans `[-8, +8]` (`cmn r0, #8` / `cmp r0, #8`) et lit un tableau de **17 CRC32** en `.data @ 0x0081BF80..0x0081BFC0`, résolus en pourcentages entiers (`i32`) dans `battle_variable_config_0.09b.cfg.bin` (`@0x03FC..@0x04FC`) :

| Palier | Offset `battle_variable_config_0.09b` | Valeur (`%`) | Palier | Offset `battle_variable_config_0.09b` | Valeur (`%`) |
|---:|---|---:|---:|---|---:|
| `-8` | `0x04FC` (`0x732DB3FD`) | `10` (`×0.10`) | `+1` | `0x046C` (`0x070304CC`) | `110` (`×1.10`) |
| `-7` | `0x04EC` (`0xE392AE6C`) | `15` (`×0.15`) | `+2` | `0x045C` (`0x9E0A5576`) | `120` (`×1.20`) |
| `-6` | `0x04DC` (`0x94959EFA`) | `20` (`×0.20`) | `+3` | `0x044C` (`0xE90D65E0`) | `130` (`×1.30`) |
| `-5` | `0x04CC` (`0x0D9CCF40`) | `30` (`×0.30`) | `+4` | `0x043C` (`0x7769F043`) | `140` (`×1.40`) |
| `-4` | `0x04BC` (`0x7A9BFFD6`) | `40` (`×0.40`) | `+5` | `0x042C` (`0x006EC0D5`) | `150` (`×1.50`) |
| `-3` | `0x04AC` (`0xE4FF6A75`) | `55` (`×0.55`) | `+6` | `0x041C` (`0x9967916F`) | `160` (`×1.60`) |
| `-2` | `0x049C` (`0x93F85AE3`) | `70` (`×0.70`) | `+7` | `0x040C` (`0xEE60A1F9`) | `180` (`×1.80`) |
| `-1` | `0x048C` (`0x0AF10B59`) | `85` (`×0.85`) | `+8` | `0x03FC` (`0x7EDFBC68`) | `200` (`×2.00`) |
| `0` | `0x047C` (`0xC69E02AD`) | `100` (`×1.00`) | | | |

---

## 4. Formule d'Amitié / Befriending (`FUN_00659cd4`, `0x00659CD4`)

1. Charge la ligne `u16[11]` de la classe d'amitié via `FUN_006521e0(save_ctx, chara_param, owned_count)` :
   - `row[0]` = dénominateur de base $N$ (`8, 16, 32, 64, 128, 256, 512, 1024`) ;
   - `row[1..4]` = bonus nourriture Rangs `1..4`, multiplié par **`1.5`** (`0xD854C36D @ 0x057C` de `battle_variable_config_0.09b`, pool `0x0065A034`) si nourriture aimée (`+0x1C`), ou par **`0.4`** (`0x0EEE0DA5 @ 0x059C`, pool `0x0065A038`) si détestée (`+0x1D`) ;
   - `row[5]` = bonus **Sympathie** (testé une seule fois via `FUN_0065c440` : **ne se cumule pas**) ;
   - `row[6]` = malus **Antipathie** ;
   - `row[7]` / `row[8]` = bonus **Lueur d'amitié** normale (`+0x5E19 == 1`) / puissante (`+0x5E19 == 2`) ;
   - `row[9]` = bonus **Clochette / Poké** ; `row[10]` = bonus spécial.
2. Jet final sur le **canal 1 (Dés des récompenses)** avec `scale = [0x0065A054] * 16 = 625 * 16 = 10 000` :
   - `denom = N * 10000`
   - `roll = FUN_0055d920(1, denom - 1)`
   - **Devient ami (`return 1`)** si `roll < (bonus_sum * N + base_mult * 10000)`, soit exactement :
     $$P(\text{ami}) = \frac{\text{base\_mult}}{N} + \frac{\text{bonus\_sum}}{10\,000}$$

---

## 5. Tables `.cfg.bin` vérifiées (Vitesse, Tribu, Âmultimes, Lueurs, IA)

- **Table de Vitesse (`BTL_TURN_WAIT_TIME_INFO`, `battle_config_0.09k.cfg.bin`, `@0x001F0`..`@0x00AA8`, `94` entrées × `24` o) :**
  `[1, 156..187, 123]` → `[20, 150..181, 117]` → ... → `[999, 36..54, 30]`.
- **Bonus de Tribu (`BTL_FRIEND_BONUS_INFO`, `battle_config_0.09k.cfg.bin`, `@0x0001C`..`@0x001C0`, `16` entrées × `28` o) :**
  Vaillants `+15/+25%`, Mystérieux `+15/+25%`, Costauds `+40/+60%`, Mignons `+10/+15%`, Bienveillants `+15/+25%`, Sombres `+30/+60`, Sinistres `+1/+2`, Insaisissables `-20/-40`.
- **Âmultimes & Croissance (`skill_config_0.03p.cfg.bin`) :**
  `SPSKILL_POINT_INFO` (`@0x127D0`..`@0x127F4`) = `[100, 150, 200, 250]` ; `SKILL_GROWTH_INFO` (`@0x122F4`..`@0x12734`, `9` entrées × `136` o) = Types 1–6 (`450%/220%/150%/262%/220%/150%`) et Types 7–9 (`75%/70%/65%`).
- **Lueurs / Wisps (`battle_config_0.09k.cfg.bin`) :**
  `BTL_SPIRIT_APPEAR_LV_INFO` (`@0x0AD4`..`@0x0AF4` : `≥5 → +10%`, `≥0 → +5%`, `<0 → 0%`) et `BTL_SPIRIT_APPEAR_TIME_INFO` (`@0x0B18`..`@0x0B98` : tours `6, 12, 18, 24, 30, 36, 42, 48, 54` → `+5%..+40%`).
- **Conditions IA de combat :** table de dispatch `.data @ 0x0083EA00..0x0083EC40+` reliant chaque nom de condition (`IsActorToritukuBad @ 0x00809D2C` → `0x0059167C`, `IsTargetForwardWazaDamageDown @ 0x00809EA4` → `0x005927DC`, etc.) à sa fonction d'évaluation ; règles stockées dans `battle_ai_0.01.cfg.bin` (`4 864` o).
- **Limite d'amitié (`FUN_006521e0`, `0x006521E0`) :** vérifie `owned_count < 6` (`cmp r2, #5`), lit le nibble de classe d'amitié à `chara_param + 0x20` (`>> (owned_count * 4) & 0xF`) et indexe la table de `22` octets (`u16[11]`).
