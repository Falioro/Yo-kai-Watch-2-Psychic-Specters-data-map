# 05 — Sauvegarde (`head.yw` / `game1.yw`)

## Faits établis par analyse statique (ExHeader & `.code`)

| Élément | Valeur prouvée | Preuve |
|---|---|---|
| Taille de la partition sauvegarde | **`512 Kio`** (`0x80000`) | ExHeader (`Savedata size: 512K`) |
| ExtData ID | **`0x000019AB`** | ExHeader (`Ext savedata id`) |
| Fichiers manipulés | `head.yw` (`10` occurrences dans `.code`), `game%d.yw` (`0x005050DF`, `0x0060712C`) | Scan `.code` |
| Singleton racine sauvegarde | **`0x00815224`** | Chargé à `0x00605844` et `0x0060566C` |
| Chargement / ouverture slot | **`0x006055E0`** (appelé à `0x00605888`, `0x006093A4`) | Rizin `pd @ 0x006055E0` |
| Couche I/O sauvegarde | **`0x002033F4`** (appelée à `0x00605650`) | Rizin `pd @ 0x006055E0` |

## Points restant à prouver dynamiquement

- `[à confirmer]` Schéma exact de chiffrement / intégrité (CRC32 + flux XOR /
  AES) de `game1.yw` et `head.yw` sur Yo-kai Watch 2 (à valider en Phase 5 par
  diff avant/après action en jeu sur une sauvegarde Azahar).
- `[à confirmer]` Arbre des sections internes (`0x01`, `0x07`, `0x0E`, etc.) et
  offsets exacts d'argent, d'inventaire, d'équipe et d'état Bingo-kai.
