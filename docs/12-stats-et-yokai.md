# 12 — Stats, Courbes d'EXP & Gemmes d'âme

## 1. Courbes d'EXP (`0x0070885C` & `0x0040F070` / `0x0040F0D0`)

Table `.ro` prouvée à **`0x0070885C` .. `0x00708874`** (`7` `float32`) :

| Type d'EXP | Adresse `.ro` | Facteur `k` (`float32`) | Hex IEEE-754 |
|---:|---|---:|---|
| `0` | `0x0070885C` | `1.00` | `0x3F800000` |
| `1` | `0x00708860` | `0.80` | `0x3F4CCCCD` |
| `2` | `0x00708864` | `0.87` | `0x3F5EB852` |
| `3` | `0x00708868` | `0.94` | `0x3F70A3D7` |
| `4` | `0x0070886C` | `1.06` | `0x3F87AE14` |
| `5` | `0x00708870` | `1.13` | `0x3F90A3D7` |
| `6` | `0x00708874` | `1.20` | `0x3F99999A` |

Preuve dans `.code` (Rizin `pd @ 0x0040F070` et `pd @ 0x0040F0D0`, pools
`0x0040F0CC` et `0x0040F1A8`) :
- Borne de niveau `cmp r5, #0x63` (`99` à `0x0040F0EC`).
- Appelle `0x001F982C(L, 3)` ($L^3$) puis multiplie par `k` (`vmul.f32`) et
  calcule `k * (L^3 - (L-1)^3)` (`vsub.f32` à `0x0040F0B4`).

## 2. Gemmes d'âme (`soul_config_0.04b.cfg.bin`, `0x007088B0`, `0x0040E110`)

- **Tables :** `387` `SOUL_NORMAL_CONFIG_INFO` + `27` `SOUL_RARE_CONFIG_INFO`
  dans `data/res/skill/soul_config_0.04b.cfg.bin` (`415` `ITEM_SOUL` dans
  `item_config_0.04b.cfg.bin`).
- **Multiplicateurs de rang du matériau** (`.ro` **`0x007088B0` .. `0x007088C4`**,
  `6` `float32`, référencé depuis le pool **`0x0040E1B4`**) :
  - Rang E = **`1.00`** (`0x3F800000`)
  - Rang D = **`1.08`** (`0x3F8A3D71`)
  - Rang C = **`1.16`** (`0x3F947AE1`)
  - Rang B = **`1.24`** (`0x3F9EB852`)
  - Rang A = **`1.32`** (`0x3FA8F5C3`)
  - Rang S = **`1.40`** (`0x3FB33333`)
- **Formule de combinaison prouvée dans `.code` (`0x0040E110` .. `0x0040E194`) :**
  - Si matériau = Gemme d'âme rare : retourne directement **`5 000` EXP**
    (`ldrne r0, [0x0040E1B8]` = `0x1388` à `0x0040E130`).
  - Sinon : bonus **`+50%`** (`[0x0040E1BC] = 0x3F000000`, même gemme) ou
    **`+20%`** (`[0x0040E1C0] = 0x3E4CCCCD`, même tribu), accumulé via
    `vmla.f32 s0, s1, s16` (`@0x0040E180`).

## 3. Stats `Lv.1..99` et IVs (`0x0040F8E0..0x0040F920`)

- Bornes `Lv.1` (`fields[2..6]`) et `Lv.99` (`fields[7..11]`) dans
  `CHARA_PARAM_INFO` (`chara_param_0.03a.cfg.bin`, `707` entrées × `232` o),
  chargées via le singleton **`0x008156D8`** (`@0x0040F910`).
- **Fonction de calcul des 5 stats (`PV, FOR, ESP, DÉF, VIT`) se terminant à
  `0x0040F8E0..0x0040F90C` (`strh` × 5 sur `[r4 + 0..8]`)** — pool littéral
  prouvé `@0x0040F910..0x0040F920` :
  - `0x0040F914` : `0x3BA57EB5` = **`1 / 198.0f`** (`0.00505051`, facteur de croissance IV/EV)
  - `0x0040F918` : `0x3F800000` = **`1.0f`**
  - `0x0040F91C` : `0x000003E7` = **`999`** (plafond des stats)
  - `0x0040F920` : `0x3C272F05` = **`1 / 98.0f`** (`0.01020408`, interpolation `(Lv - 1) / 98.0f` entre `Lv.1` et `Lv.99`).
- **Formule exacte des 5 stats prouvée par Ghidra C (`FUN_0040f7ec`, `0x0040F7EC .. 0x0040F90C`) :**
  pour chaque stat $i \in \{\text{PV, FOR, ESP, DÉF, VIT}\}$ avec `Base1 = chara_param+0x08[i]`, `Base99 = chara_param+0x12[i]`, et les 3 tableaux signés (`s8[5]`) `iv1` (`param_4`), `iv2` (`param_5`), `flat` (`param_6`) :
  $$\text{Stat}_i = \operatorname{clamp}\!\left(\left\lfloor \text{Base1}_i + (\text{iv1}_i + \text{Base99}_i - \text{Base1}_i) \cdot \frac{\text{Lv} - 1}{98} + \text{iv2}_i \cdot \left(1 + \frac{\text{Lv}}{198}\right) + \text{flat}_i \right\rfloor,\; 1,\; 999\right)$$
  (constantes exactes `@0x0040F914..0x0040F920` : `1/198.0f`, `1.0f`, `999`, `1/98.0f`).
