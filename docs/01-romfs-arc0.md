# 01 — RomFS (IVFC) et archives ARC0 (`yw2_a.fa`, `yw2_lg_*.fa`)

## Couche RomFS / IVFC

Dans la partition 0 (`0x00004000`), la région RomFS commence à l'offset relatif
`0x004BC000` (offset absolu `.3ds` : **`0x004C0000`**), pour une taille totale
de `0xE52E9000` octets.

| Champ IVFC / RomFS | Valeur mesurée |
|---|---|
| IVFC Level 2 (actual RomFS) | offset relatif RomFS `0x00001000` (absolu `.3ds` : **`0x004C1000`**) |
| Taille Level 2 | `0xE3641DE0` (`3 814 989 280` o) |
| En-tête RomFS | `0x28` octets |
| Table dossiers (`DirEntryTable`) | `+0x0000003C`, taille `0x000000A4` |
| Table fichiers (`FileEntryTable`) | `+0x00006FDC`, taille `0x00091AD0` |
| Début des données RomFS (`Data offset`) | `+0x00098AB0` (absolu `.3ds` : **`0x00559AB0`**) |

### Fichiers racine du RomFS

Contrairement à Yo-kai Watch 1 (une seule archive `yw1_a.fa`), Yo-kai Watch 2
EU sépare les données communes (`yw2_a.fa`) des archives localisées
(`yw2_lg_<lang>.fa`) :

| Fichier RomFS | Offset absolu `.3ds` | Taille (octets) | Rôle |
|---|---|---|---|
| `yw2_a.fa` | `0x000559AB0` | `967 055 688` | Archive principale (tables, scripts `.xq`, modèles, cartes) |
| `yw2_lg_de.fa` | `0x039F9B400` | `134 495 136` | Textes & assets allemands |
| `yw2_lg_engb.fa` | `0x041FDEFA0` | `133 166 756` | Textes & assets anglais (GB) |
| `yw2_lg_es.fa` | `0x049EDE650` | `133 920 492` | Textes & assets espagnols |
| `yw2_lg_fr.fa` | `0x051E95D40` | `134 710 088` | Textes & assets français |
| `yw2_lg_it.fa` | `0x059F0E090` | `133 524 532` | Textes & assets italiens |
| `yw2_lg_nl.fa` | `0x061E64CD0` | `133 238 340` | Textes & assets néerlandais |
| `yw2_lg_ru.fa` | `0x069D75B20` | `136 836 304` | Textes & assets russes |
| `mov/*.moflex` | `0x071FF4FF0`+ | 74 fichiers | Cinématiques Moflex |
| `snd/product/*.bcsar` | `0x08BE69E90`+ | 7 fichiers | Banques audio BCSAR |
| `snd/product/stream/*.bcstm` | `0x094AE87A0`+ | 7 011 fichiers | Flux audio BCSTM |

## Format ARC0 (vérifié sur `yw2_a.fa`, `yw2_lg_fr.fa`, `yw2_lg_engb.fa`)

En-tête `ARC0` de `0x48` octets :

| Offset | Type | Champ | `yw2_a.fa` | `yw2_lg_fr.fa` | `yw2_lg_engb.fa` |
|---|---|---|---|---|---|
| `+0x00` | `char[4]` | Magie | `ARC0` | `ARC0` | `ARC0` |
| `+0x04` | `u32` | `dirs_off` | `0x00048` | `0x00048` | `0x00048` |
| `+0x08` | `u32` | `dir_hashes_off` | `0x110D0` | `0x03DB8` | `0x03DD8` |
| `+0x0C` | `u32` | `entries_off` | `0x15774` | `0x04F78` | `0x04F98` |
| `+0x10` | `u32` | `names_off` | `0x6E3F4` | `0x179E8` | `0x17A74` |
| `+0x14` | `u32` | `data_off` (base des offsets fichiers) | `0x8DC08` | `0x1F0D8` | `0x1F8B0` |
| `+0x18` | `u16/u16` | `dir_count` (mots bas) | `4 503` (`0x1197`) | `1 118` (`0x045E`) | `1 118` (`0x045E`) |
| `+0x1C` | `u32` | `file_count` | **`28 587`** (`0x6FAB`) | **`5 979`** (`0x175B`) | **`5 977`** (`0x1759`) |

Chaque table (`dirs`, `entries`, `names`) est compressée en **L5CC**
(`tools/l5cc.py`, méthodes `0` brut, `1` LZ10, `2` Huffman 4b, `3` Huffman 8b,
`4` RLE) :

- `dirs` : enregistrements de `20` octets (`<IHHHHII`), CRC32 IEEE du chemin de
  dossier CP932 vérifié à **100 %**.
- `entries` : enregistrements de `16` octets (`<4I` : `crc32`, `name_off`,
  `rel_off`, `size`), CRC32 IEEE du nom de fichier vérifié à **100 %** sur les
  `28 587` + `5 979` + `5 977` entrées.
- Offset absolu d'un fichier dans son `.fa` : **`data_off + rel_off`**.

## Répartition des extensions dans `yw2_a.fa` (`28 587` fichiers)

| Extension | Nombre | Usage |
|---|---|---|
| `.xc` | `7 796` | Conteneurs graphiques / animations |
| `.bin` (dont `.cfg.bin`) | `6 805` | Tables de configuration et données binaires |
| `.npcbin` | `5 243` | Placements / données PNJ par carte |
| `.xq` | `2 789` | Scripts d'événements bytecode (`XQ32`/`XSEQ`) |
| `.xi` | `2 050` | Textures |
| `.pck` | `1 113` | Packs imbriqués |
| `.xv` / `.xa` | `866` / `788` | Effets / animations |

## Usage des outils

```powershell
# Lister les tables .cfg.bin de combat dans yw2_a.fa
python tools/arc0_extract.py --archive work/yw2_a.fa --list --grep battle

# Extraire un fichier précis
python tools/arc0_extract.py --archive work/yw2_a.fa `
    --name data/res/character/chara_param_0.03a.cfg.bin --out work/extracted
```
