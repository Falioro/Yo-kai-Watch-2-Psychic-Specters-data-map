# 13 — Horloge, Météo & Heure de la Terreur (Blasters)

## 1. Horloge interne & date (`.code`)

- **Constante journalière (`86 400` s = `0x15180`) :** utilisée à **`0x005F6EA8`**
  (pool `0x005F6EE8`, multiplication 64 bits `smull` pour convertir jours ↔ secondes).
- **Singleton horloge / date en `.data` :** **`0x0082C748`** (chargé à
  `0x005F6EF4`).
- **Accesseurs météo exposés aux scripts (`.ro`) :** `GetDetailWeatherNow`
  (`@0x00804344`) et `GetWeatherNow` (`@0x00804358`).
- **Accesseurs heure / tranche horaire prouvés (Ghidra C + Rizin) :**
  - **`0x0040E594(mode)`** (`FUN_0040e594`) : lit le temps de jeu interne (`0x003AF3BC`, avec surcharges `0x003AF68C` / `0x003AF6C0`) et retourne :
    - `mode == 0` : heure (`0..23`) ;
    - `mode == 1` : minute (`0..59`) ;
    - `mode == 2` : seconde (`0..59`) ;
    - `mode == 3` : drapeau jour/nuit — **`0` (Jour)** si `(hour - 6) < 12` (`06:00–17:59`), sinon **`3` (Nuit)** (`18:00–05:59`).
  - **`0x005E2E24(hour)`** (appelé par `GetTimeHour @ 0x004BE104`) : découpe les 24 h en **4 tranches** à partir de `06:00` : `0` (`06:00–07:59` matin), `1` (`08:00–15:59` jour), `2` (`16:00–17:59` soir), `3` (`18:00–05:59` nuit).
  - **`0x0040E254()`** (`GetDetailWeatherNow @ 0x004BE6C0`) : retourne l'octet météo courant à `+0x434` du gestionnaire météo.
  - **`0x005AAF78`** (`0x005ABE3C..0x005ABE60`) : boucle principale de mise à jour horloge / météo (appelle `0x0040E254`, `0x00410C48`, puis teste le changement de météo).

---

## 2. Tables Météo (`data/res/weather/` dans `yw2_a.fa`)

Référencées explicitement dans `.ro` (`0x00805F94`, `0x00806748`) et validées
par [`tools/validate.py`](../tools/validate.py) :

| Fichier | Taille | Nœuds | Balises principales (`nombre × pas`) |
|---|---:|---:|---|
| `data/res/weather/weather_schedule_0.01h.cfg.bin` | `3 024` o | `30` | `2` `WEATHER_SCHEDULE_INFO`, **`22 × 120` o** `WEATHER_SCHEDULE_INFO_DATA` (`27` champs) |
| `data/res/weather/weather_forecast.cfg.bin` | `2 272` o | `102` | `2` `WEATHER_FORECAST_INFO`, `10 × 16` o `WEATHER_FORECAST_INFO_DATA`, **`66 × 16` o** `WEATHER_FORECAST_INFO_DATA_RATE` |
| `data/res/map/weather_schedule_0.01h.cfg.bin` | `3 168` o | `32` | `2` `WEATHER_SCHEDULE_INFO`, `24 × 116` o `WEATHER_SCHEDULE_INFO_DATA` (`26` champs) |

---

## 3. Heure de la Terreur & Mode Blasters (`data/res/orge/` dans `yw2_a.fa`)

Classe de boucle principale : `N2yw15ywCLoopOrgeTimeE` (`.ro @ 0x007F1B0D`),
script menu `seq/orgetime_menu.xq` (`@0x00807554`).

### Tables de configuration globales

| Fichier (`yw2_a.fa`) | Réf. `.ro` | Taille | Nœuds | Contenu mesuré (`nombre × pas`) |
|---|---|---:|---:|---|
| `data/res/orge/orge_time_stage.cfg.bin` | `0x008056D4` | `4 816` o | `85` | **`14 × 68` o** `ORGE_STAGE` (14 niveaux Blasters), `68 × 40` o `ORGE_RANDOM` |
| `data/res/orge/orge_time_variable_config.cfg.bin` | `0x00805D20` | `928` o | `50` | **`48 × 16` o** `VALUE_INFO` (dont `60` `@0x03C`, `4.0` `@0x09C`, `30.0` `@0x22C`) |
| `data/res/orge/orge_time_chara_param.cfg.bin` | `0x00806324` | `41 536` o | `622` | `422 × 56` o `ORGE_CHARA_PARAM`, `127 × 124` o `ORGE_PARA_PARAM`, `39` `CMND_PARAM` |
| `data/res/orge/orge_time_def.cfg.bin` | `0x00805A88` | `106 400` o | `1 262` | `370 × 84` o `ORGE_ORGE_POP_PARAM`, `237 × 28` o `PLAYER_CMD`, `160 × 308` o `ITEM_PARAM` |

### Les 14 niveaux Blasters (`ORGE_STAGE` dans `orge_time_stage.cfg.bin`)

| Stage | Offset | ID CRC32 | Niveau / seuil (`field[2]`) | Plage slots (`fields[4..7]`) |
|---:|---|---|---:|---|
| `0` | `0x001C` | `0x4D89E9A0` | `0` | `0, 0, 0, 0` (tutoriel / Heure de la Terreur) |
| `1` | `0x0060` | `0x3A8ED936` | `15` | `85..88` |
| `2` | `0x00A4` | `0xA387888C` | `20` | `45..48` |
| `3` | `0x00E8` | `0xD480B81A` | `30` | `49..52` |
| `4` | `0x012C` | `0x4AE42DB9` | `30` | `53..56` |
| `5` | `0x0170` | `0x3DE31D2F` | `40` | `89..92` |
| `6` | `0x01B4` | `0xA4EA4C95` | `45` | `61..64` |
| `7` | `0x01F8` | `0xD3ED7C03` | `50` | `57..60` |
| `8` | `0x023C` | `0x43526192` | `55` | `93..96` |
| `9` | `0x0280` | `0x34555104` | `55` | `65..68` |
| `10` | `0x02C4` | `0x5492D8E1` | `60` | `69..72` |
| `11` | `0x0308` | `0x2395E877` | `60` | `73..76` |
| `12` | `0x034C` | `0xBA9CB9CD` | `60` | `77..80` |
| `13` | `0x0390` | `0xCD9B895B` | `90` | `81..84` |

### Cartes dotées de l'Heure de la Terreur (`7` zones)

`t101g00`, `t103g00`, `t104g00`, `t105g00`, `t106g00`, `t200d00`, `t201g00` —
chacune possède son couple `*_orge_time.cfg.bin` (`25` à `48` `ORGE_CONFIG` ×
`28` o) et `*_orge_item.cfg.bin` (`3 296` à `4 240` o).

### Compte à rebours caché de l'Heure de la Terreur & multiplicateur `×4` sous la pluie (prouvés)

- **Stockage en sauvegarde (`section 0x02`) :** `*(*(0x0081520C) + 0x10) + 0x10`, lu via **`0x003AF3EC`** et écrit via **`0x003AF44C`**.
- **Tirage aléatoire initial (`0x005B0A38 .. 0x005B0A58`) :**
  $$\text{frames} = \left\lfloor 2160.0 + \operatorname{rand\_float}(1.0) \times 321840.0 \right\rfloor \in [2\,160,\; 324\,000]$$
  (constantes IEEE-754 `@0x005B0C6C..0x005B0C74` : `1.0f`, `321840.0f`, `2160.0f`). À 60 images/s, `2 160 / 60 =` **`36 s`** et `324 000 / 60 = 5 400 s =` **`90 min`** exactement.
- **Décrément & multiplicateur `×4` sous la pluie (`0x005AC040 .. 0x005AC088`) :**
  si l'état météo vaut **`3` (pluie)** (`cmp r0, #3 @ 0x005AC044`), le jeu charge **`4.0f`** (`0x40800000` `@0x005AC148`), multiplie `dt * s16` (`vmul.f32 @ 0x005AC064`) et décrémente le compteur via **`0x00411D5C`** ; lorsque le compteur passe de `> 0` à `0` (`@0x005AC078..0x005AC088`), l'Heure de la Terreur se déclenche (`0x005AC0C4..0x005AC0D0`).
