# 00 — Conteneur NCSD / NCCH / ExeFS / `.code`

Toutes les valeurs ci-dessous ont été mesurées sur le dump européen non chiffré
de **Yo-kai Watch 2 : Spectres Psychiques** (`CTR-P-BYSP`, Title ID
`00040000001B2900`) avec `ctrtool 1.3.0` et `tools/lzss.py`.

## Identité du dump mesuré

| Champ | Valeur mesurée | Preuve / Offset |
|---|---|---|
| Fichier source | `.3ds` (CCI / NCSD) | `4 294 967 296` o (`4 Gio`), utilisé `0xE8D38000` |
| Magie NCSD | `NCSD` | `0x00000100` |
| Title ID | `00040000001B2900` | NCSD `+0x108` / NCCH 0 `+0x108` |
| Product Code | `CTR-P-BYSP` | NCCH 0 `+0x150` |
| Chiffrement | Aucun (`Crypto Key: None`, flags `0000000001030004`) | NCCH 0 `+0x188` |
| Taille média utilisée | `0xE8D38000` (`3 906 174 976` o) | NCSD MasteringMetadata |
| Version titre | `0.1.0` (`v16`) | NCSD MasteringMetadata |
| CVer embarqué | `11.3.0` (`000400DB00017102`) | NCSD MasteringMetadata |
| Taille sauvegarde | `512 Kio` (`0x80000`), ExtData `0x000019AB` | ExHeader |

## Partitions NCSD

| Partition | ID | Plage dans le `.3ds` | Rôle |
|---|---|---|---|
| 0 | `00040000001B2900` | `0x00004000` – `0xE57A9000` (`0xE57A5000` o) | Jeu exécutable (`NCCH`) |
| 1 | `00050000001B2900` | `0xE57A9000` – `0xE5CD0000` | Manuel électronique |
| 6 | `2C300000201B2900` | `0xE5CD0000` – `0xE6659000` | Mise à jour New 3DS |
| 7 | `2C300000001B2900` | `0xE6659000` – `0xE8D38000` | Mise à jour Old 3DS |

## Partition 0 (NCCH) et ExHeader

Base de la partition 0 dans le `.3ds` : **`0x00004000`**.

| Région | Offset relatif NCCH | Offset absolu `.3ds` | Taille |
|---|---|---|---|
| ExHeader | `0x00000200` | `0x00004200` | `0x00000400` (+ descripteur `0x400`) |
| Logo | `0x00000A00` | `0x00004A00` | `0x00002000` |
| Plain region | `0x00002A00` | `0x00006A00` | `0x00000400` |
| **ExeFS** | `0x00002E00` | `0x00006E00` | `0x004B8A00` |
| **RomFS** | `0x004BC000` | `0x004C0000` | `0xE52E9000` |

### Cartographie mémoire déclarée par l'ExHeader (`Name: yw2`)

Flag ExHeader `+0x0D` = `0x01` (**`CompressExefsCode` actif**).

| Segment | Adresse virtuelle 3DS | Taille utile | Pages allouées (`× 0x1000`) |
|---|---|---|---|
| `.text` | `0x00100000` | `0x005F32AC` | `0x5F4` (`0x005F4000` o) |
| `.ro` | `0x006F4000` | `0x0011842C` | `0x119` (`0x00119000` o) |
| `.data` | `0x0080D000` | `0x00053934` | `0x054` (`0x00054000` o) |
| `.bss` | `0x00861000` | `0x000BB088` | *(zéro-initialisé en RAM)* |
| Pile (stack) | — | `0x00006000` | — |

Vérification arithmétique du binaire plat décompressé :

```text
0x005F4000 (.text) + 0x00119000 (.ro) + 0x00054000 (.data)
= 0x00761000 = 7 737 344 octets
```

## ExeFS et décompression LZSS de `.code`

| Section ExeFS | Offset dans ExeFS | Taille | SHA-256 (compressé) |
|---|---|---|---|
| `.code` | `0x00000200` | `0x0046B32C` (`4 633 388` o) | `E2B538B1DC09931B3BEE4EB5B11B09037B168FFD8AB469AD476C26F6671D39C3` |
| `banner` | `0x0046B600` | `0x00049AF0` (`301 808` o) | `FD55EBC2DCFCB953A6BBB0005A6AE4384ADACF56508C406A789B6F576E5A5110` |
| `icon` | `0x004B5200` | `0x000036C0` (`14 016` o) | `6C9024BDEAB14A62B4C2B8990168C60FD380C21105C0967AD10B76A04D6EECC3` |

### Preuve de décompression à 0 octet d'écart

```powershell
python tools/lzss.py "Yo-Kai Watch 2 - Psychic Specters (Europe) (En,Fr,De,Es,It,Nl,Ru).3ds" -o work/code.bin
```

- Taille compressée : **`4 633 388`** octets (`0x46B32C`)
- Taille décompressée : **`7 737 344`** octets (`0x761000`, correspond exactement à `text + ro + data` paginés de l'ExHeader)
- SHA-256 de `work/code.bin` produit par `tools/lzss.py` :
  `B536DFCE0A7138F2D5691532604D782B1EA3E20731120CC662BAEE118C370547`
- SHA-256 de `exefs/code.bin` décompressé par `ctrtool 1.3.0` :
  `B536DFCE0A7138F2D5691532604D782B1EA3E20731120CC662BAEE118C370547`
- **Vérification contre la FCRAM sous Azahar (`-g 24689`, `arm-none-eabi-gdb`) : `0` octet d'écart sur `7 386 840` octets :**
  - `.text` (`0x00100000`–`0x006F32AC`, `6 238 892` o) : **`0` écart**, SHA-256 `24CA4795DE0B5BB4D126A85A8FDC7C700388D66D329B1287D6CAD0D5EF35A7C4`
  - `.ro` (`0x006F4000`–`0x0080C42C`, `1 147 948` o) : **`0` écart**, SHA-256 `2732B43AA0577EBAB0C3ABB2489EA9DE324800C9D066035053C67FDB5007AD51`
