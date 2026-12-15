"""Décompression du `.code` ExeFS des NCCH 3DS (LZSS « inverse »).

Format implémenté par le loader 3DS (et Azahar `LZSS_Decompress`) lorsque le
flag `CompressExefsCode` (bit 0 à +0x0D de l'ExHeader) est posé.

Le flux se lit **à rebours depuis la fin du fichier**, et les données sont
écrites à rebours depuis la fin du tampon de sortie :

    pied, 8 octets à la fin du fichier
    +0x0  u32  top     = (mot >> 24) & 0xFF
               bottom  = mot & 0xFFFFFF
    +0x4  u32  taille_décompressée - taille_compressée

    index = taille - top, décroissant jusqu'à taille - bottom
    à chaque octet de contrôle, 8 bits du plus fort au plus faible :
      bit = 1  recopie : 2 octets -> longueur ((seg >> 12) & 0xF) + 3,
                         déplacement (seg & 0xFFF) + 2
      bit = 0  littéral : l'octet précédent du flux

Vérifié sur Yo-kai Watch 2 : Spectres Psychiques (EU, CTR-P-BYSP,
00040000001B2900) : 4 633 388 octets (0x46B32C) -> 7 737 344 octets (0x761000),
0 octet d'écart contre l'extraction CTRTool.
Aucune dépendance (stdlib Python uniquement).
"""

from __future__ import annotations

import struct

FOOTER_SIZE = 8


class LZSSError(ValueError):
    """Flux qui ne respecte pas le format LZSS inverse 3DS."""


def decompressed_size(data: bytes) -> int:
    """Taille décompressée annoncée par le pied du flux."""
    if len(data) < FOOTER_SIZE:
        raise LZSSError(f"flux trop court : {len(data)} octets, il en faut {FOOTER_SIZE}")
    delta = struct.unpack_from("<I", data, len(data) - 4)[0]
    return delta + len(data)


def decompress(data: bytes) -> bytes:
    """Décompresse un flux LZSS inverse 3DS.

    Lève `LZSSError` si le pied est incohérent ou si une recopie sort du tampon.
    """
    if len(data) < FOOTER_SIZE:
        raise LZSSError(f"flux trop court : {len(data)} octets")

    dec_size = decompressed_size(data)
    top_bottom = struct.unpack_from("<I", data, len(data) - 8)[0]
    top = (top_bottom >> 24) & 0xFF
    bottom = top_bottom & 0xFFFFFF
    if top > len(data) or bottom > len(data):
        raise LZSSError(f"pied incohérent : top={top}, bottom={bottom}, taille={len(data)}")

    out = bytearray(dec_size)
    out[: len(data)] = data

    o = dec_size
    index = len(data) - top
    stop = len(data) - bottom

    while index > stop:
        index -= 1
        control = data[index]
        for _ in range(8):
            if index <= stop or index <= 0 or o <= 0:
                break
            if control & 0x80:
                if index < 2:
                    raise LZSSError(f"recopie incomplète à l'index {index}")
                index -= 2
                segment = data[index] | (data[index + 1] << 8)
                length = ((segment >> 12) & 15) + 3
                offset = (segment & 0x0FFF) + 2
                if o < length:
                    raise LZSSError(f"recopie de {length} octets pour {o} restants")
                for _ in range(length):
                    if o + offset >= dec_size:
                        raise LZSSError(f"recopie hors tampon : {o + offset} >= {dec_size}")
                    byte = out[o + offset]
                    o -= 1
                    out[o] = byte
            else:
                if o < 1:
                    raise LZSSError("littéral hors tampon")
                index -= 1
                o -= 1
                out[o] = data[index]
            control = (control << 1) & 0xFF

    return bytes(out)


def read_code(rom_path: str) -> bytes:
    """Extrait le `.code` compressé d'un `.3ds` non chiffré (NCSD -> NCCH 0 -> ExeFS)."""
    with open(rom_path, "rb") as f:
        f.seek(0x100)
        if f.read(4) != b"NCSD":
            raise LZSSError("ce fichier n'est pas un NCSD (.3ds)")
        f.seek(0x120)
        partition = struct.unpack("<II", f.read(8))[0] * 0x200

        f.seek(partition + 0x100)
        if f.read(4) != b"NCCH":
            raise LZSSError("pas de NCCH dans la partition 0")

        f.seek(partition + 0x1A0)
        exefs = partition + struct.unpack("<I", f.read(4))[0] * 0x200

        f.seek(exefs)
        for _ in range(10):
            entry = f.read(16)
            name = entry[:8].rstrip(b"\x00")
            offset, size = struct.unpack_from("<II", entry, 8)
            if name == b".code":
                f.seek(exefs + 0x200 + offset)
                return f.read(size)
        raise LZSSError("section .code introuvable dans ExeFS")


def main(argv: list[str]) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Décompresse le .code d'un .3ds")
    parser.add_argument("rom", help="dump .3ds non chiffré")
    parser.add_argument("-o", "--output", help="fichier de sortie (défaut : aucun)")
    args = parser.parse_args(argv)

    compressed = read_code(args.rom)
    raw = decompress(compressed)
    print(f".code compressé : {len(compressed)} octets ({len(compressed):#x})")
    print(f"décompressé     : {len(raw)} octets ({len(raw):#x})")

    if args.output:
        with open(args.output, "wb") as f:
            f.write(raw)
        print(f"écrit dans {args.output}")
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main(sys.argv[1:]))
