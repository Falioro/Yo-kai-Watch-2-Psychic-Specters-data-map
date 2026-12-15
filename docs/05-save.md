# 05 — Sauvegarde (`head.yw` / `game1.yw`)

## Faits établis par analyse statique et vérification sur sauvegarde réelle (Azahar)

| Élément | Valeur prouvée | Preuve |
|---|---|---|
| Partition sauvegarde / ExtData | **`512 Kio`** (`0x80000`), ExtData **`0x000019AB`** | ExHeader (`00040000001B2900`) |
| Taille de `head.yw` | **`21 844` octets** (`0x5554`) | Sauvegarde Azahar réelle |
| Taille de `game1.yw` | **`71 084` octets** (`0x115AC`) | Sauvegarde Azahar réelle |
| Singleton racine sauvegarde | **`0x00815224`** | Chargé à `0x00605844` et `0x0060566C` |
| Chargeur slot / I/O | **`0x006055E0`** → **`0x002033F4`** → **`0x006746D8`** | Rizin `pd @ 0x006055E0`, `0x002033F4` |
| Table `ODD_PRIMES` (`u16[256]`) | **`0x0070865A`** (`3, 5, 7, ..., 1621`) | `.ro` + pools `0x0040EC30` / `0x0040ECE8` |
| Routine `YWCipher` | **`0x0040EB88`** / **`0x0040EC34`** | Rizin `pd @ 0x0040EBA0` (index `(i >> 8) & 0xFF`) |
| CRC32 du corps chiffré | **`0x001677B0`** | Appelé juste après `0x0040EC34` (`@0x003DF014`, `@0x003B281C`) |
| S-box AES-128 | **`0x0070D2CC`** (pools `0x006B8158`, `0x006B8764`) | `.ro` (absent de YKW1, ajouté dans YKW2) |

## Structure prouvée de `head.yw` (`21 844` o)

`head.yw` utilise uniquement **`YWCipher`** + pied de 8 octets (`CRC32` du
corps chiffré + `seed` 32 bits), vérifié par [`tools/yw_save.py`](../tools/yw_save.py) :

- Corps chiffré : `0x0000` .. `0x554B` (`21 836` o)
- Pied : `CRC32` (`-0x08`) + `seed` (`-0x04`) — **CRC32 valide sur le dump réel**,
  clair à **99,7 % de zéros** (`21 776 / 21 836`).
- Arbre de sections du clair :
  - `@0x0000` : en-tête de section racine **`FE FF`** (`0xFFFE`), taille utile
    **`0x5540`** (`21 824` o) ;
  - `@0x5548` : marqueur de fin **`FF FE 6D 08`** (`0x0008 + 0x5540 + 0x0004 = 0x554C = 21 836` o).

## Architecture observée de `game1.yw` (`71 084` o)

Contrairement à Yo-kai Watch 1 (qui n'utilisait que `YWCipher`), `game1.yw`
dans Yo-kai Watch 2 ajoute une **couche externe AES-128-CCM** (`0x0070D2CC`) :

- `@0x0000..0x000F` (`16` octets) : en-tête constitué d'un **nonce de 12 octets**
  suivi de `00 00 00 00` (observé directement sur le dump réel).
- `@0x0010..` : charge utile protégée par AES-128-CCM par-dessus le format de
  sections interne (aucune clé propriétaire n'est stockée dans ce dépôt, voir
  [LEGAL.md](../LEGAL.md)).
- `[à confirmer]` Arbre complet des sections internes (`0x01`, `0x07`, `0x0E`,
  etc.) de `game1.yw` après déchiffrement externe / diff avant-après action.
