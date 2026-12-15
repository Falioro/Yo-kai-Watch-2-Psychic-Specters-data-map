"""Listing et extraction des archives ARC0 de Yo-kai Watch 2 (`yw2_a.fa`, `yw2_lg_*.fa`).

Chaque archive porte un en-tête `ARC0` de 0x48 octets suivi de quatre tables
(dont trois compressées en L5CC) :
- dossiers (`dirs_off` .. `dir_hashes_off`, 20 octets/dossier),
- hachages des dossiers (`dir_hashes_off` .. `entries_off`),
- entrées de fichiers (`entries_off` .. `names_off`, 16 octets/entrée),
- table de chaînes CP932 (`names_off` .. `data_off`).

Chaque offset d'entrée est relatif à `data_off` (lu directement depuis l'en-tête
à `+0x14`, ex. `0x8DC08` pour `yw2_a.fa`, `0x1F0D8` pour `yw2_lg_fr.fa`).

Aucune dépendance (stdlib Python uniquement).
"""

from __future__ import annotations

import argparse
import struct
import sys
import zlib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.l5cc import L5CCError, decompress_l5  # noqa: E402

ARC0_MAGIC = b"ARC0"
ARC0_HEADER_SIZE = 0x48
ARC0_DIR_SIZE = 20
ARC0_ENTRY_SIZE = 16


class ArchiveError(ValueError):
    """L'archive ARC0 ou l'extraction demandée est invalide."""


@dataclass(frozen=True)
class Entry:
    """Une entrée d'archive ARC0 : chemin complet, taille, offset relatif et base."""

    name: str
    size: int
    offset: int
    data_base: int

    @property
    def absolute(self) -> int:
        """Offset absolu dans l'archive `.fa`."""
        return self.offset + self.data_base


@dataclass(frozen=True)
class Arc0Header:
    """En-tête décodé d'une archive ARC0 (0x48 octets)."""

    dirs_off: int
    dir_hashes_off: int
    entries_off: int
    names_off: int
    data_off: int
    dir_count: int
    file_count: int


def _read_cstr(names: bytes, off: int) -> bytes:
    if off < 0 or off >= len(names):
        raise ArchiveError(f"offset de nom hors table : 0x{off:X} >= 0x{len(names):X}")
    end = names.find(b"\x00", off)
    if end == -1:
        raise ArchiveError(f"chaîne non terminée à 0x{off:X}")
    return names[off:end]


def _read_l5_table(handle, start: int, end: int, label: str) -> bytes:
    if end <= start:
        raise ArchiveError(f"table ARC0 {label} vide : 0x{start:X}..0x{end:X}")
    handle.seek(start)
    blob = handle.read(end - start)
    if len(blob) != end - start:
        raise ArchiveError(f"table ARC0 {label} tronquée ({len(blob)} / {end - start} o)")
    try:
        return decompress_l5(blob)
    except L5CCError as exc:
        raise ArchiveError(f"décompression L5CC de la table {label} : {exc}") from exc


def read_arc0_header(archive: str | Path) -> Arc0Header:
    """Lit et valide l'en-tête ARC0 d'une archive `.fa`."""
    path = Path(archive)
    with path.open("rb") as handle:
        handle.seek(0, 2)
        total = handle.tell()
        if total < ARC0_HEADER_SIZE:
            raise ArchiveError(f"en-tête ARC0 tronqué : {total} octets")
        handle.seek(0)
        hdr = handle.read(ARC0_HEADER_SIZE)
    if hdr[:4] != ARC0_MAGIC:
        raise ArchiveError(f"magie ARC0 absente : {hdr[:4]!r}")

    dirs_off, dir_hashes_off, entries_off, names_off, data_off, dir_word, file_count = (
        struct.unpack_from("<7I", hdr, 4)
    )
    if not (
        ARC0_HEADER_SIZE <= dirs_off < dir_hashes_off <= entries_off < names_off < data_off <= total
    ):
        raise ArchiveError("offsets d'en-tête ARC0 incohérents")

    return Arc0Header(
        dirs_off=dirs_off,
        dir_hashes_off=dir_hashes_off,
        entries_off=entries_off,
        names_off=names_off,
        data_off=data_off,
        dir_count=dir_word & 0xFFFF,
        file_count=file_count,
    )


def read_arc0_index(archive: str | Path, *, verify_crc: bool = True) -> dict[str, Entry]:
    """Décode toutes les entrées d'une archive ARC0 et vérifie les CRC32."""
    hdr = read_arc0_header(archive)
    with Path(archive).open("rb") as handle:
        dirs = _read_l5_table(handle, hdr.dirs_off, hdr.dir_hashes_off, "dirs")
        entries_buf = _read_l5_table(handle, hdr.entries_off, hdr.names_off, "entries")
        names = _read_l5_table(handle, hdr.names_off, hdr.data_off, "names")

    if len(dirs) % ARC0_DIR_SIZE != 0:
        raise ArchiveError(f"table dirs de taille {len(dirs)} non multiple de {ARC0_DIR_SIZE}")
    if len(entries_buf) < hdr.file_count * ARC0_ENTRY_SIZE:
        raise ArchiveError(
            f"table entries trop courte : {len(entries_buf)} < {hdr.file_count * ARC0_ENTRY_SIZE}"
        )

    out: dict[str, Entry] = {}
    ndirs = len(dirs) // ARC0_DIR_SIZE
    for d in range(ndirs):
        dir_crc, _, _, first_file, fcnt, fnames_off, dname_off = struct.unpack_from(
            "<IHHHHII", dirs, d * ARC0_DIR_SIZE
        )
        dname_raw = _read_cstr(names, dname_off)
        if dir_crc == 0xFFFFFFFF:
            if dname_raw:
                continue
        elif verify_crc and (zlib.crc32(dname_raw) & 0xFFFFFFFF) != dir_crc:
            raise ArchiveError(
                f"CRC32 dossier invalide pour {dname_raw!r} : "
                f"0x{zlib.crc32(dname_raw) & 0xFFFFFFFF:08X} != 0x{dir_crc:08X}"
            )
        dname = dname_raw.decode("cp932", errors="replace")
        if first_file + fcnt > hdr.file_count:
            raise ArchiveError(
                f"dossier {dname} : plage fichiers {first_file}+{fcnt} > {hdr.file_count}"
            )
        for idx in range(first_file, first_file + fcnt):
            fcrc, name_off, rel_off, size = struct.unpack_from(
                "<4I", entries_buf, idx * ARC0_ENTRY_SIZE
            )
            fname_raw = _read_cstr(names, fnames_off + name_off)
            if verify_crc and (zlib.crc32(fname_raw) & 0xFFFFFFFF) != fcrc:
                raise ArchiveError(
                    f"CRC32 fichier invalide dans {dname} pour {fname_raw!r} : "
                    f"0x{zlib.crc32(fname_raw) & 0xFFFFFFFF:08X} != 0x{fcrc:08X}"
                )
            full_name = dname + fname_raw.decode("cp932", errors="replace")
            out[full_name] = Entry(
                name=full_name, size=size, offset=rel_off, data_base=hdr.data_off
            )

    if len(out) != hdr.file_count:
        raise ArchiveError(f"{len(out)} entrées reconstruites, {hdr.file_count} attendues")
    return out


def read_entry(archive: str | Path, entry: Entry) -> bytes:
    """Lit les octets bruts d'une entrée dans l'archive."""
    with Path(archive).open("rb") as handle:
        handle.seek(0, 2)
        total = handle.tell()
        if entry.absolute + entry.size > total:
            raise ArchiveError(
                f"{entry.name} : 0x{entry.absolute:X} + {entry.size} dépasse "
                f"l'archive (0x{total:X})"
            )
        handle.seek(entry.absolute)
        return handle.read(entry.size)


def extract(
    archive: str | Path,
    name: str,
    out_dir: str | Path,
    *,
    preserve_path: bool = False,
) -> tuple[Path, bytes]:
    """Extrait un fichier nommé de l'archive vers `out_dir`."""
    entries = read_arc0_index(archive)
    if name not in entries:
        raise ArchiveError(f"{name} absent de l'archive")
    entry = entries[name]
    blob = read_entry(archive, entry)
    out = Path(out_dir) / (Path(name) if preserve_path else Path(name).name)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob)
    return out, blob


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--name", help="chemin complet dans l'archive")
    parser.add_argument("--out", type=Path, default=Path("extracted"))
    parser.add_argument("--preserve-path", action="store_true", help="conserver l'arborescence")
    parser.add_argument("--list", action="store_true", help="lister les entrées et sortir")
    parser.add_argument("--grep", help="filtrer la liste sur une sous-chaîne")
    args = parser.parse_args(argv)

    try:
        entries = read_arc0_index(args.archive)
    except (OSError, ArchiveError) as exc:
        print(f"erreur : {exc}", file=sys.stderr)
        return 1

    if args.list:
        for entry in sorted(entries.values(), key=lambda e: e.name):
            if args.grep and args.grep not in entry.name:
                continue
            print(f"{entry.size:>9}  0x{entry.absolute:08X}  {entry.name}")
        return 0

    if not args.name:
        parser.error("--name est requis sans --list")

    try:
        out, blob = extract(args.archive, args.name, args.out, preserve_path=args.preserve_path)
    except (OSError, ArchiveError) as exc:
        print(f"erreur : {exc}", file=sys.stderr)
        return 1

    print(f"{out} : {len(blob)} octets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
