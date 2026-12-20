# Contribuer / Contributing

Merci de vouloir contribuer à **Yo-kai-Watch-2-Psychic-Specters-data-map**.  
Toute contribution doit respecter les règles ci-dessous (voir aussi [LEGAL.md](LEGAL.md)).

## 1. Discipline de preuve (zéro invention)

- Chaque affirmation technique doit citer son **offset fichier** (hex) ou son **adresse `.code`/RAM** exacte et la preuve qui l'établit (Rizin, Ghidra headless, vérification dynamique Azahar / diff de sauvegarde).
- Toute table binaire doit être vérifiée arithmétiquement (`nombre × pas == taille`) et ajoutée à [`data/tables.json`](data/tables.json).
- Toute hypothèse non encore démontrée doit porter explicitement la balise **`[à confirmer]`**.
- Toute hypothèse testée et réfutée doit être consignée dans [`docs/99-impasses.md`](docs/99-impasses.md) avec le test qui l'a invalidée.

## 2. Hygiène légale ([LEGAL.md](LEGAL.md))

Ne commitez **jamais** :
- de ROM (`.3ds`, `.cia`, `.cxi`, `.ncch`, `.ncsd`) ou binaire `.code` ;
- d'archives extraites (`.fa`), de tables (`.cfg.bin`), de scripts (`.xq`) ou d'assets du jeu ;
- de sauvegardes (`.yw`, `.sav`) ni de dumps RAM ;
- de clés de chiffrement ou de code décompilé recopié tel quel.

## 3. Outils Python & Tests

- Les scripts de [`tools/`](tools/) doivent utiliser **exclusivement la bibliothèque standard Python** (aucune dépendance externe).
- Chaque nouveau script doit être couvert par des tests `unittest` autonomes dans [`tests/`](tests/) à l'aide de données binaires synthétiques en mémoire (les tests sur fichiers réels sont optionnels via les variables d'environnement `YKW2_ROM`, `YKW2_WORK`, `YKW2_DIR`, `YKW2_HEAD_YW`).
- Avant toute Pull Request, lancez :

```powershell
# Tests autonomes + intégrité du dépôt (0 warning)
python -W error::ResourceWarning -m unittest discover -s tests -v

# Validation des 34 tables sur votre propre dump extrait
python tools/validate.py --dir C:\chemin\vers\ykw2_work\extracted
```

---

*English summary: Cite exact file offsets or `.code`/RAM addresses for every claim, mark unproven notes as `[à confirmer]`, never commit proprietary game assets/saves/keys ([LEGAL.md](LEGAL.md)), keep `tools/` Python stdlib-only, and add synthetic `unittest` coverage passing with `-W error::ResourceWarning`.*
