# 06 — Générateurs pseudo-aléatoires (PRNG)

L'analyse statique de `.code` (`0x00100000`) via Rizin et scan d'instructions
ARM32 établit la présence de **trois familles de PRNG** dans Yo-kai Watch 2 :
Spectres Psychiques (EU). Toutes les adresses ci-dessous sont prouvées par
désassemblage direct.

## 1. Xorshift128 global — `0x0011FD60` (PRNG principal du jeu)

- **État en `.bss` :** **`0x00867700`** (4 mots `u32` = `16` octets : `x, y, z, w`)
- **Appelants directs (`BL`) dans `.text` :** **`89`** sites
- **Signature :** `uint32_t xorshift128_mod(uint32_t bound)` (`r0 = bound`)

Désassemblage vérifié (`rizin -q -a arm -b 32 -m 0x00100000 -c "pd 18 @ 0x0011FD60"`) :

```arm
0x0011fd60  ldr  r2, [0x0011fda8]    ; r2 = 0x00867700 (état [x, y, z, w])
0x0011fd64  movs r1, r0              ; r1 = bound (teste bound == 0)
0x0011fd68  push {r4, lr}
0x0011fd6c  ldm  r2, {r0, r3}        ; r0 = x, r3 = y
0x0011fd70  str  r3, [r2]            ; x = y
0x0011fd74  ldr  r3, [r2, #8]        ; r3 = z
0x0011fd78  eor  r0, r0, r0, lsl #11 ; t = x ^ (x << 11)
0x0011fd7c  str  r3, [r2, #4]        ; y = z
0x0011fd80  eor  r3, r0, r0, lsr #8  ; t = t ^ (t >> 8)
0x0011fd84  ldr  r0, [r2, #0xc]      ; r0 = w
0x0011fd88  str  r0, [r2, #8]        ; z = w
0x0011fd8c  eor  ip, r0, r0, lsr #19 ; w ^ (w >> 19)
0x0011fd90  eor  r0, ip, r3          ; new_w = (w ^ (w >> 19)) ^ t
0x0011fd94  str  r0, [r2, #0xc]      ; w = new_w
0x0011fd98  beq  0x0011fda4          ; si bound == 0 -> retourne new_w brut
0x0011fd9c  bl   0x00166a64          ; __aeabi_uidivmod(new_w, bound) -> r1 = reste
0x0011fda0  mov  r0, r1
0x0011fda4  pop  {r4, pc}
```

### Variante objet (`0x0061DF24`, `0x0061E028`, `0x0061DF98`)

Utilisée pour les générateurs indépendants (dés de combat / récompenses /
instances dédiées) :
- **`0x0061DF24`** (`62` appelants `BL`) : `Xorshift128::seed(uint32_t seed)`.
  Si `seed == 0`, initialise l'état par défaut
  `[0x6C078966, 0xDD5254A5, 0xB9523B81, 0x03DF95B3]` (`@0x0061DF84..0x0061DF90`) ;
  sinon dérive `state[0..3]` avec la constante Knuth/MT **`0x6C078965`**
  (`@0x0061DF94`) : `s[i] = (0x6C078965 * (s[i-1] ^ (s[i-1] >> 30)) + i) & 0xFFFFFFFF`.
- **`0x0061E028`** (`46` appelants `BL`) : `uint32_t Xorshift128::next_u32()`
  (avancement Xorshift128 `11, 8, 19` sur `r0[0..3]`).
- **`0x0061DF98`** (`19` appelants `BL`) : `float Xorshift128::next_float(float scale)`
  (avancement Xorshift128, masque 24 bits `bic r0, r1, #0xFF000000`, conversion
  `float32`, multiplication par `[0x0061DFD8]` = `0x33800001` ≈ `2^-24` puis `scale`).
- **Persistance dans la sauvegarde (prouvé par Ghidra C `FUN_0040b81c` et `FUN_003b0dbc`) :**
  - Les états Xorshift128 (`4 × u32`) du **Bingo-kai** sont stockés dans la
    **section `0x0E`** de `game1.yw` (`*(*(0x0081524C) + 0x10)`), aux slots
    `pool_index - 1` (ou `0x3C` = `60` pour le Bingo-kai Oni), lus via
    `0x006496A0` et sauvegardés via `0x004742A8` (voir [07-bingo-kai.md](07-bingo-kai.md)).
  - Deux instances locales `Xorshift128` (`0x0061DF24` + `0x0061DFDC`) servent
    également au mélange Fisher-Yates anti-falsification des 15 sections de
    `game1.yw` dans `FUN_003b0dbc` (`0x003B0DBC`, graines = `CRC32` des
    sections `0x01` et `0x07`).

## 2. LCG global — `0x001751A4`

- **État en `.data` :** **`0x0082C6A4`** (`u32`)
- **Appelants directs (`BL`) dans `.text` :** **`4`** sites (`0x0015DF64`,
  `0x0016D480`, `0x00640B50`, `0x006414D8`)
- **Formule exacte (prouvée `@0x001751A4..0x001751C0`) :**
  - Multiplicateur : `0x0019660D` (`1 664 525`, pool `@0x001751C8`)
  - Incrément : `0x3C6EF35F` (`1 013 904 223`, pool `@0x001751CC`)
  - Sortie : `state >> 16` (`lsr r0, r2, #16`, entier `0..65535`).

## 3. Mersenne Twister (MT19937) — `0x00303624`

- Boucle d'initialisation de **`624`** (`0x270`) mots (`0x9C0` octets) avec le
  multiplicateur `0x10DCD` (`69 069`, pool `@0x003036B8`).

## Implémentation de référence

[`tools/rng.py`](../tools/rng.py) implémente `Xorshift128` et `LCG` à l'octet
près, couverts par [`tests/test_rng.py`](../tests/test_rng.py).
