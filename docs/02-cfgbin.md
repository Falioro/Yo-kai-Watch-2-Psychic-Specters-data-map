# 02 — Format `.cfg.bin` (Level-5 T2b)

Tous les fichiers de configuration inspectés dans `yw2_a.fa` et `yw2_lg_fr.fa`
suivent le format **CfgBin T2b** en encodage **UTF-8** (`enc_flag = 1` dans le
pied).

## Structure globale d'un fichier `.cfg.bin`

```text
0x0000  En-tête (0x10 octets)
        +0x00  u32  nodes                (nombre total de nœuds dans le fichier)
        +0x04  u32  string_table_offset  (fin de la zone de nœuds / début des chaînes)
        +0x08  u32  string_table_size    (taille de la table de chaînes en octets)
        +0x0C  u32  string_count         (nombre de chaînes)

0x0010  Flux de nœuds (`nodes` nœuds consécutifs, alignés sur 4 octets)
        Pour chaque nœud :
        +0x00  u32  tag_crc32            (CRC32 IEEE du nom ASCII de la balise)
        +0x04  u8   fields               (nombre de champs du nœud)
        +0x05  ...  types                (2 bits par champ : 0=String, 1=Int, 2=Float,
                                          complété à un multiple de 4 octets avec +0x04)
        +...   u32[fields]  valeurs      (4 octets par champ : offset chaîne, i32 ou f32)

        Taille exacte d'un nœud :
          type_bytes = ((1 + ceil(fields / 4) + 3) // 4) * 4
          node_size(fields) = 4 + type_bytes + 4 * fields

@string_table_offset
        Table de chaînes principale (chaînes UTF-8 terminées par 0x00,
        référencées par offset relatif dans les champs de type 0).

@align16(string_table_offset + string_table_size)
        Table des noms de balises (Key Table) :
        +0x00  u32  key_len              (taille totale de la Key Table, en-tête inclus)
        +0x04  u32  key_count            (nombre de balises uniques)
        +0x08  u32  str_off              (offset relatif au début de la Key Table)
        +0x0C  u32  str_len              (taille des noms ASCII NUL-terminés)
        +0x10  (u32 crc32, u32 rel_off)[key_count]
        +str_off  chaînes ASCII des balises (ex. "LEGEND_DATA_CONFIG\0")

@(len - 0x10)
        Pied T2b (0x10 octets) :
        +0x00  u32  0x62327401  (octets `01 74 32 62` = "\x01t2b")
        +0x05  u8   encoding    (0x01 = UTF-8 sur toutes les tables YKW2 EU)
```

## Preuve sur `legend_config_0.01b.cfg.bin` (`928` o = `0x3A0`)

- En-tête `@0x0000` : `nodes = 10`, `string_table_offset = 0x310`, `string_table_size = 0`.
- Key Table `@0x0310` : `key_len = 0x80` (`0x310 + 0x80 = 0x390`), `key_count = 3`,
  `str_off = 0x30` (`0x310 + 0x30 = 0x340` → `LEGEND_DATA_CONFIG_LIST_BEG`,
  `LEGEND_DATA_CONFIG`, `LEGEND_DATA_CONFIG_LIST_END`), `str_len = 0x4B`.
- Pied T2b `@0x0390` : `01 74 32 62 FE 01 00 00 01 00 FF FF FF FF FF FF`.

## Implémentation & tests

- Parseur : [`tools/cfgbin.py`](../tools/cfgbin.py)
- Validateur : [`tools/validate.py`](../tools/validate.py) contre [`data/tables.json`](../data/tables.json)
- Tests : [`tests/test_cfgbin.py`](../tests/test_cfgbin.py), [`tests/test_validate.py`](../tests/test_validate.py)
