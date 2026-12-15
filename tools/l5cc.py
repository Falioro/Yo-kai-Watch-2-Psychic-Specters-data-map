"""Décompression L5CC (Level-5 Compression Container, méthodes 0 à 4).

Utilisée dans les tables d'en-tête des archives `ARC0` (`yw2_a.fa`,
`yw2_lg_*.fa`) ainsi que dans les sections des scripts `.xq` (`XQ32`/`XSEQ`).

En-tête de 4 octets little-endian :
- bits 0..2 : méthode (`0` brut, `1` LZ10, `2` Huffman 4 bits,
  `3` Huffman 8 bits, `4` RLE) ;
- bits 3..31 : taille décompressée en octets.

Aucune dépendance (stdlib Python uniquement).
"""

from __future__ import annotations

import struct


class L5CCError(ValueError):
    """Flux L5CC tronqué, méthode inconnue ou incohérence interne."""


def decompress_l5(data: bytes) -> bytes:
    """Décompresse un bloc L5CC (méthodes 0 à 4) depuis `data`."""
    if len(data) < 4:
        raise L5CCError(f"en-tête L5CC trop court : {len(data)} octets")
    header = struct.unpack_from("<I", data, 0)[0]
    method, size = header & 7, header >> 3
    if size == 0:
        return b""

    if method == 0:
        if len(data) < 4 + size:
            raise L5CCError(f"bloc brut tronqué : {len(data) - 4} < {size}")
        return data[4 : 4 + size]

    if method == 1:
        out = bytearray()
        i = 4
        while len(out) < size:
            if i >= len(data):
                raise L5CCError("flux LZ10 tronqué")
            flags = data[i]
            i += 1
            for bit in range(7, -1, -1):
                if len(out) >= size:
                    break
                if (flags >> bit) & 1:
                    if i + 1 >= len(data):
                        raise L5CCError("paire LZ10 tronquée")
                    pair = (data[i] << 8) | data[i + 1]
                    i += 2
                    length = (pair >> 12) + 3
                    disp = (pair & 0x0FFF) + 1
                    if disp > len(out):
                        raise L5CCError(f"déplacement LZ10 invalide : {disp} > {len(out)}")
                    for _ in range(length):
                        out.append(out[-disp])
                else:
                    if i >= len(data):
                        raise L5CCError("littéral LZ10 tronqué")
                    out.append(data[i])
                    i += 1
        return bytes(out)

    if method in (2, 3):
        if len(data) < 5:
            raise L5CCError("arbre Huffman absent")
        tree_size = (data[4] + 1) * 2
        if len(data) < 4 + tree_size:
            raise L5CCError("arbre Huffman tronqué")
        tree = data[4 : 4 + tree_size]
        pos = 4 + tree_size
        out = bytearray()
        nibbles: list[int] = []
        node = 1
        target = size if method == 3 else size * 2
        while (len(out) if method == 3 else len(nibbles)) < target:
            if pos + 4 > len(data):
                raise L5CCError("flux Huffman tronqué")
            bits = struct.unpack_from("<I", data, pos)[0]
            pos += 4
            for bit in range(31, -1, -1):
                if (len(out) if method == 3 else len(nibbles)) >= target:
                    break
                bt = (bits >> bit) & 1
                val = tree[node]
                is_leaf = (val & (0x40 if bt else 0x80)) != 0
                nxt = (node & ~1) + ((val & 0x3F) + 1) * 2 + bt
                if nxt >= len(tree):
                    raise L5CCError("nœud Huffman hors table")
                if is_leaf:
                    if method == 3:
                        out.append(tree[nxt])
                    else:
                        nibbles.append(tree[nxt])
                    node = 1
                else:
                    node = nxt
        if method == 2:
            for j in range(0, len(nibbles), 2):
                out.append(nibbles[j] | (nibbles[j + 1] << 4))
        return bytes(out)

    if method == 4:
        out = bytearray()
        i = 4
        while len(out) < size:
            if i >= len(data):
                raise L5CCError("flux RLE tronqué")
            flag = data[i]
            i += 1
            if flag & 0x80:
                if i >= len(data):
                    raise L5CCError("répétition RLE tronquée")
                count = (flag & 0x7F) + 3
                val = data[i]
                i += 1
                out.extend([val] * min(count, size - len(out)))
            else:
                count = (flag & 0x7F) + 1
                if i + count > len(data):
                    raise L5CCError("littéraux RLE tronqués")
                take = min(count, size - len(out))
                out.extend(data[i : i + take])
                i += count
        return bytes(out)

    raise L5CCError(f"méthode L5CC inconnue : {method}")
