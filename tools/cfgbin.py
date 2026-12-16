"""Lecture des fichiers CfgBin (format Level-5 T2b) de Yo-kai Watch 2.

Le module ne lit que les octets qu'on lui donne : aucune dépendance (stdlib
Python uniquement), aucun accès disque. Les erreurs de format lèvent
`CfgBinError`.
"""

from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from typing import Iterator

HEADER_SIZE = 0x1C
DATA_BASE = 0x30
FIRST_ENTRY = 0x1C
COUNT_OFFSET = 0x18
TREE_SEPARATOR = 0xFFFFFF00
SEPARATOR_GAP = 4
DESCRIPTOR_AT = 4
MAGIC_FLAGS = 0xFFFF0101
FOOTER_MAGIC = 0x62327401  # 01 74 32 62 ("t2b")


class CfgBinError(ValueError):
    """Le tampon ne respecte pas le format CfgBin / T2b."""


@dataclass(frozen=True)
class Header:
    nodes: int
    string_table_offset: int
    string_table_size: int
    string_count: int
    format_hash: int
    flags: int
    first_tree_count: int

    @property
    def data_end(self) -> int:
        """Offset de début de la table des chaînes (`u32 @0x04`)."""
        return self.string_table_offset


def u32(buf: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(buf):
        raise CfgBinError(
            f"lecture de 4 octets à 0x{offset:X} hors d'un tampon de 0x{len(buf):X}"
        )
    return struct.unpack_from("<I", buf, offset)[0]


def i32(buf: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(buf):
        raise CfgBinError(
            f"lecture de 4 octets à 0x{offset:X} hors d'un tampon de 0x{len(buf):X}"
        )
    return struct.unpack_from("<i", buf, offset)[0]


def f32(buf: bytes, offset: int) -> float:
    if offset < 0 or offset + 4 > len(buf):
        raise CfgBinError(
            f"lecture de 4 octets à 0x{offset:X} hors d'un tampon de 0x{len(buf):X}"
        )
    return struct.unpack_from("<f", buf, offset)[0]


def parse_header(buf: bytes) -> Header:
    if len(buf) < HEADER_SIZE:
        raise CfgBinError(
            f"en-tête tronqué : 0x{len(buf):X} octets, il en faut 0x{HEADER_SIZE:X}"
        )
    header = Header(
        nodes=u32(buf, 0x00),
        string_table_offset=u32(buf, 0x04),
        string_table_size=u32(buf, 0x08),
        string_count=u32(buf, 0x0C),
        format_hash=u32(buf, 0x10),
        flags=u32(buf, 0x14),
        first_tree_count=u32(buf, COUNT_OFFSET),
    )
    if header.string_table_offset == 0 or header.string_table_offset > len(buf):
        raise CfgBinError(
            f"table de chaînes annoncée à 0x{header.string_table_offset:X}, "
            f"hors fichier (0x{len(buf):X})"
        )
    return header


def has_footer(buf: bytes) -> bool:
    """Vrai si le tampon se termine par un pied T2b (`01 74 32 62` à `-0x10`)."""
    if len(buf) < 0x20:
        return False
    return u32(buf, len(buf) - 0x10) == FOOTER_MAGIC


def footer_encoding(buf: bytes) -> str:
    """Retourne l'encodage déclaré par le pied T2b (`utf-8` ou `cp932`)."""
    if not has_footer(buf):
        return "cp932"
    enc_flag = buf[len(buf) - 0x0B]
    return "utf-8" if enc_flag == 1 else "cp932"


def node_size(fields: int) -> int:
    """Taille en octets d'un nœud CfgBin de `fields` champs."""
    if fields < 0:
        raise CfgBinError(f"nombre de champs négatif : {fields}")
    type_bytes = (1 + (fields + 3) // 4 + 3) // 4 * 4
    return DESCRIPTOR_AT + type_bytes + 4 * fields


def node_field_types(buf: bytes, offset: int, fields: int) -> list[int]:
    """Décode les types 2 bits de chaque champ (0=String, 1=Int, 2=Float)."""
    types: list[int] = []
    for idx in range(fields):
        byte_val = buf[offset + 5 + (idx // 4)]
        shift = (idx % 4) * 2
        types.append((byte_val >> shift) & 0x3)
    return types


def node_values_offset(offset: int, fields: int) -> int:
    """Offset du premier champ de valeur (4 octets par champ) dans le nœud."""
    type_bytes = (1 + (fields + 3) // 4 + 3) // 4 * 4
    return offset + DESCRIPTOR_AT + type_bytes


def walk_nodes(buf: bytes, start: int = 0x10) -> Iterator[tuple[int, int, int]]:
    """Énumère `(offset, tag_crc32, fields)` de tous les nœuds annoncés en `+0x00`."""
    if len(buf) < HEADER_SIZE:
        raise CfgBinError(f"en-tête tronqué : 0x{len(buf):X} octets")
    total = u32(buf, 0x00)
    limit = u32(buf, 0x04)
    if limit > len(buf):
        raise CfgBinError(
            f"table de chaînes annoncée à 0x{limit:X}, au-delà du fichier (0x{len(buf):X})"
        )

    offset = start
    for i in range(total):
        if offset + DESCRIPTOR_AT >= limit:
            raise CfgBinError(
                f"nœud {i + 1}/{total} à 0x{offset:X} : au-delà de la zone de données (0x{limit:X})"
            )
        tag = u32(buf, offset)
        fields = buf[offset + 4]
        size = node_size(fields)
        if offset + size > limit:
            raise CfgBinError(
                f"nœud à 0x{offset:X} ({fields} champs, {size} octets) déborde (0x{limit:X})"
            )
        yield offset, tag, fields
        offset += size


def read_string_table(buf: bytes) -> dict[int, str]:
    """Lit la table de chaînes principale (`@0x04`, taille `@0x08`) -> `{rel_off: str}`."""
    hdr = parse_header(buf)
    enc = footer_encoding(buf)
    start = hdr.string_table_offset
    end = min(len(buf), start + hdr.string_table_size)
    table = buf[start:end]
    out: dict[int, str] = {}
    pos = 0
    while pos < len(table):
        nul = table.find(b"\x00", pos)
        if nul == -1:
            break
        if nul > pos:
            out[pos] = table[pos:nul].decode(enc, errors="replace")
        pos = nul + 1
    return out


def read_key_table(buf: bytes) -> dict[int, str]:
    """Lit la table des noms de balises (après la table de chaînes, avant le pied T2b).

    Retourne `{crc32: nom_balise}` en vérifiant chaque CRC32 IEEE.
    """
    hdr = parse_header(buf)
    # La table de clés suit la table de chaînes (alignée sur 16 octets).
    key_off = (hdr.string_table_offset + hdr.string_table_size + 0xF) & ~0xF
    if key_off + 0x10 > len(buf):
        return {}
    key_len = u32(buf, key_off)
    key_count = u32(buf, key_off + 4)
    str_off = u32(buf, key_off + 8)
    str_len = u32(buf, key_off + 12)
    if key_off + key_len > len(buf):
        return {}
    str_base = key_off + str_off
    out: dict[int, str] = {}
    for i in range(key_count):
        rec_off = key_off + 0x10 + i * 8
        if rec_off + 8 > str_base:
            break
        crc, rel = struct.unpack_from("<II", buf, rec_off)
        spos = str_base + rel
        if spos >= len(buf) or spos >= str_base + str_len:
            continue
        nul = buf.find(b"\x00", spos, min(len(buf), str_base + str_len))
        if nul == -1:
            continue
        raw_name = buf[spos:nul]
        if (zlib.crc32(raw_name) & 0xFFFFFFFF) == crc:
            out[crc] = raw_name.decode("ascii", errors="replace")
    return out


def check_tree(buf: bytes, count: int, stride: int, base: int = FIRST_ENTRY) -> None:
    """Vérifie que `base + count * stride` aboutit au marqueur `0xFFFFFF00` (+4)."""
    if count <= 0 or stride <= 0:
        raise CfgBinError(f"paramètres d'arbre invalides : count={count}, stride={stride}")
    end = base + count * stride
    marker_at = end + SEPARATOR_GAP
    if marker_at + 4 > len(buf):
        raise CfgBinError(
            f"frontière d'arbre attendue à 0x{marker_at:X}, au-delà du fichier (0x{len(buf):X})"
        )
    marker = u32(buf, marker_at)
    if marker != TREE_SEPARATOR:
        raise CfgBinError(
            f"marqueur 0x{TREE_SEPARATOR:08X} attendu à 0x{marker_at:X}, lu 0x{marker:08X}"
        )


def node_values(
    buf: bytes, offset: int, fields: int, strings: dict[int, str] | None = None
) -> list[int | float | str]:
    """Décode les valeurs typées (`String`, `Int`, `Float`) d'un nœud CfgBin."""
    types = node_field_types(buf, offset, fields)
    voff = node_values_offset(offset, fields)
    out: list[int | float | str] = []
    for idx, ftype in enumerate(types):
        pos = voff + 4 * idx
        if ftype == 0:
            so = i32(buf, pos)
            out.append(strings.get(so, f"str@{so}") if strings is not None else so)
        elif ftype == 2:
            out.append(f32(buf, pos))
        else:
            out.append(i32(buf, pos))
    return out


def main(argv: list[str] | None = None) -> int:
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        description="Inspecte un fichier CfgBin T2b (en-tête, balises et nœuds)."
    )
    parser.add_argument("path", help="fichier .cfg.bin à inspecter")
    parser.add_argument("--tags", action="store_true", help="lister les balises et leurs effectifs")
    parser.add_argument("--dump", type=int, default=0, metavar="N", help="afficher les N premiers nœuds")
    args = parser.parse_args(argv)

    try:
        with open(args.path, "rb") as fh:
            buf = fh.read()
    except OSError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1

    hdr = parse_header(buf)
    keys = read_key_table(buf)
    strings = read_string_table(buf)
    print(
        f"{args.path} : {len(buf)} o, {hdr.nodes} nœuds, "
        f"strings@0x{hdr.string_table_offset:X} ({len(strings)}), "
        f"enc={footer_encoding(buf)}, t2b={has_footer(buf)}"
    )
    if args.tags or args.dump == 0:
        counts: dict[str, int] = {}
        for _, crc, _ in walk_nodes(buf):
            tag = keys.get(crc, f"0x{crc:08X}")
            counts[tag] = counts.get(tag, 0) + 1
        for tag, cnt in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:25]:
            print(f"  {tag}: {cnt}")
    if args.dump > 0:
        for idx, (off, crc, nf) in enumerate(walk_nodes(buf)):
            if idx >= args.dump:
                break
            tag = keys.get(crc, f"0x{crc:08X}")
            print(f"  [{idx:4d}] @0x{off:04X} {tag} {node_values(buf, off, nf, strings)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
