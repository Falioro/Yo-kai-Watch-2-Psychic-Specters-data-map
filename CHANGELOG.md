# Changelog

Toutes les évolutions notables de **ykw2-re-data-map** sont consignées ici.  
Le format suit [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) et [Semantic Versioning](https://semver.org/lang/fr/).

## [1.1.0] - 2026-12-22

### Ajouté

- **Miroir CLI Rust pur `ykw2` (`rust/`)** : binaire autonome sans dépendance Python reproduisant les `18` outils Python (`l5cc`, `lzss`, `cfgbin`, `rng`, `save`, `arc0`, `xq`, `capsule`, `crank-predict`, `yokai`, `items`, `encounters`, `quests`, `activities`, `ai-rewards`, `validate`, ainsi que les clients TCP GDB RSP natifs `azahar-crank` et `azahar-inventory`).
- **Tests de parité différentielle Rust vs Python (`rust/tests/parity.rs`)** et job CI `rust` sur Ubuntu + Windows (`cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test`).
- **`.github/dependabot.yml`** : mises à jour hebdomadaires automatisées pour `github-actions` et `cargo` (`/rust`).
- **`LICENSE-docs.md`** : licence **CC BY-NC-SA 4.0** pour `docs/` et `data/` (alignée sur YKW1 et YKW3), ajoutée aux contrôles de `tests/test_repo_integrity.py`.
- **`ADR-008` (`rust/DECISIONS.md`)** : documentation de la duplication assumée des parseurs Level-5/3DS et de la trajectoire d'évolution vers un crate commun `ykw-core`.

### Modifié

- **Dépôt renommé** de `Yo-kai-Watch-2-Psychic-Specters-data-map` en **`ykw2-re-data-map`** ; badges, URLs, docs, `CONTRIBUTING.md` et métadonnées Cargo mis à jour (GitHub redirige l'ancienne URL).
- **Licences harmonisées** : ajout des sections `License` / `Licence` (double licence : `docs/` & `data/` en CC BY-NC-SA 4.0 ; `tools/`, `tests/` et `rust/` en MIT) et `Disclaimer` / `Avertissement` dans les deux README, ainsi que du badge `Docs: CC BY-NC-SA 4.0`.
- **Écosystème nettoyé** : liens cassés vers le dépôt privé `ykw-kaizo` retirés des README publics ; liens croisés mis à jour vers `ykw1-re-data-map`.
- Version de `rust/Cargo.toml` portée à `1.1.0`.

## [1.0.0] - 2026-12-20

Première release majeure complète de la cartographie technique de **Yo-kai Watch 2 : Spectres Psychiques (Europe, `CTR-P-BYSP`, Title ID `00040000001B2900`)**.

### Ajouté

- **Documentation technique complète (`21` guides `docs/00`..`docs/21` + `docs/99-impasses.md`)** — **`0` balise `[à confirmer]` restante** :
  - Conteneurs & extraction : NCSD/NCCH/ExHeader/ExeFS/LZSS `.code` (`docs/00`), `ARC0` (`yw2_a.fa` : `28 587` fichiers, `yw2_lg_*.fa`) & `L5CC` (`docs/01`), `.cfg.bin` T2b UTF-8 (`docs/02`), synthèse des tables (`docs/03`).
  - Sauvegarde & aléa : `head.yw` (`YWCipher`), `game1.yw` (AES-128-CCM + arbre `0xF1/F2/F3`, `15` sections & double mélange Fisher-Yates `0x003B0DBC`, `docs/05`), PRNGs `Xorshift128`, `LCG` et `MT19937` (`docs/06`).
  - Bingo-kai & Légendaires : `8` machines (`68` pièces), `600` lots, `142` tables (`2 759` taux), Bingo-kai Oni & Gagnant, RNG exact `0x0040B81C` (`docs/07`), `8` sceaux légendaires (`docs/09`).
  - Scripts événementiels : `2 789 / 2 789` scripts `XQ32` (`15 394` fonctions, `418 263` instructions, `94` API natives & tables de dispatch VM, `docs/10`).
  - Combat, stats & monde : formules C décompilées (dégâts `0x0056E330`, précision `0x0056DBBC`, critiques `0x00570500`, paliers `-8..+8` `0x0055D10C`, amitié `0x00659CD4`, `docs/11`), EXP/Âmes/5 stats `0x0040F7EC` (`docs/12`), horloge/météo/Heure de la Terreur `×4` pluie (`docs/13`), roue/lueurs/Âmultimes (`docs/14`).
  - Contenu & systèmes : activités annexes/QR/mots de passe (`docs/15`), `1 054` objets / `99` fusions / `91` boutiques + layout RAM inventaire `0x00815204` (`docs/16`), `147` quêtes (`docs/17`), fiches Yo-kai & évolutions & Perfides (`docs/18`), IA `battle_ai_0.01` & formules EXP/Argent (`docs/19`), `562` cartes `XPCK` & `170` Yo-kai Spots (`docs/20`), Gemmes d'âme / Blasters / Montre `E..S` / Mirapo / courses / rythme / en ligne (`docs/21`).
- **Invariants de données (`data/tables.json` + `tools/validate.py`)** : `34` tables vérifiées (`362` checks OK, `0` échec).
- **Carnet d'adresses vérifiées (`data/addresses.yml`)** : adresses `.code`/RAM (`CTR-P-BYSP`, base `0x00100000`) prouvées via Rizin, Ghidra headless et Azahar FCRAM, incluant les singletons et vtables d'inventaire (`0x00815204`, `0x004A8388`, `0x007FD398` / `0x007FD838` / `0x007FD860` / `0x007FC65C`, bitmap `0x006699EC` / `0x005B9A88`).
- **`18` outils Python autonomes (stdlib uniquement)** dans `tools/` : `lzss.py`, `l5cc.py`, `arc0_extract.py`, `cfgbin.py`, `xq.py`, `rng.py`, `yw_save.py`, `capsule.py`, `crank_predict.py`, `azahar_crank.py`, `azahar_inventory.py`, `items.py`, `quests.py`, `activities.py`, `yokai.py`, `ai_rewards.py`, `encounters.py`, `validate.py`.
- **Tests unitaires & intégrité (`tests/`)** : couverture complète hors-ligne (images binaires synthétiques + serveurs GDB RSP simulés), incluant `tests/test_l5cc.py` (méthodes `0`..`4` et cas d'erreur) et `tests/test_repo_integrity.py` (liens Markdown, absence de `[à confirmer]`, conformité `LEGAL.md`, schéma `data/tables.json`, bornes hex `data/addresses.yml`).
- **Gouvernance** : `LICENSE` (MIT), `CONTRIBUTING.md`, `CHANGELOG.md`.

### Note légale

Aucun fichier propriétaire du jeu, ROM, binaire `.code`, archive `.fa`, `.cfg.bin`, sauvegarde ou clé de chiffrement n'est distribué dans ce dépôt ou dans cette release (voir [LEGAL.md](LEGAL.md)).
