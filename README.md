# Yo-kai-Watch-2-Psychic-Specters-data-map

[Français](README.fr.md) | [English](README.md)

Technical data map of **Yo-kai Watch 2: Psychic Specters** (Nintendo 3DS, EU,
`CTR-P-BYSP`, Title ID `00040000001B2900`): NCSD/NCCH/ExeFS/RomFS containers,
`ARC0` archives (`yw2_a.fa`, `yw2_lg_*.fa`), `.cfg.bin` T2b tables, `.xq`
scripts, PRNGs, and `.code` addresses — with standalone Python stdlib tools and
unit tests to independently re-verify every claim.

No ROMs, binaries, extracted game assets, saves, or keys are stored in this
repository (see [LEGAL.md](LEGAL.md)).

## Quick Start

```powershell
# Autonomous unit tests (no ROM required)
python -m unittest discover -s tests -v

# Read-only validation of extracted .cfg.bin tables against data/tables.json
python tools/validate.py --dir /path/to/extracted
```

See [README.fr.md](README.fr.md) for the full documentation map and FAQ.
