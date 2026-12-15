"""Déchiffrement / chiffrement `YWCipher` (`head.yw` et couche interne `game1.yw`).

Prouvé dans `.code` de Yo-kai Watch 2 : Spectres Psychiques (EU) :
- table des 256 premiers nombres premiers impairs (`u16[256]`) : `.ro @ 0x0070865A` ;
- Xorshift128 seeder (`0x6C078965`, état défaut `0x6C078966..0x03DF95B3`) : `0x0061DF24` ;
- boucle XOR `table[(step * ((i & 0xFF) + 1)) & 0xFF]` : `0x0040EB88` / `0x0040EC34` ;
- CRC32 du corps chiffré : `0x001677B0`.

Vérifié sur un vrai `head.yw` (21 844 o) généré sous Azahar : CRC32 valide,
99,7 % de zéros, section racine `0xFFFE` (`0x5540` o) terminée par `FF FE`.
Note : `game1.yw` (71 084 o) ajoute une couche externe AES-128-CCM (en-tête 16 o)
dont aucune clé propriétaire n'est incluse dans ce dépôt.

Aucune dépendance (stdlib Python uniquement).
"""

from __future__ import annotations

import argparse
import binascii
import struct
import sys

ODD_PRIMES = [
       3,    5,    7,   11,   13,   17,   19,   23,   29,   31,   37,   41,   43,   47,   53,   59,
      61,   67,   71,   73,   79,   83,   89,   97,  101,  103,  107,  109,  113,  127,  131,  137,
     139,  149,  151,  157,  163,  167,  173,  179,  181,  191,  193,  197,  199,  211,  223,  227,
     229,  233,  239,  241,  251,  257,  263,  269,  271,  277,  281,  283,  293,  307,  311,  313,
     317,  331,  337,  347,  349,  353,  359,  367,  373,  379,  383,  389,  397,  401,  409,  419,
     421,  431,  433,  439,  443,  449,  457,  461,  463,  467,  479,  487,  491,  499,  503,  509,
     521,  523,  541,  547,  557,  563,  569,  571,  577,  587,  593,  599,  601,  607,  613,  617,
     619,  631,  641,  643,  647,  653,  659,  661,  673,  677,  683,  691,  701,  709,  719,  727,
     733,  739,  743,  751,  757,  761,  769,  773,  787,  797,  809,  811,  821,  823,  827,  829,
     839,  853,  857,  859,  863,  877,  881,  883,  887,  907,  911,  919,  929,  937,  941,  947,
     953,  967,  971,  977,  983,  991,  997, 1009, 1013, 1019, 1021, 1031, 1033, 1039, 1049, 1051,
    1061, 1063, 1069, 1087, 1091, 1093, 1097, 1103, 1109, 1117, 1123, 1129, 1151, 1153, 1163, 1171,
    1181, 1187, 1193, 1201, 1213, 1217, 1223, 1229, 1231, 1237, 1249, 1259, 1277, 1279, 1283, 1289,
    1291, 1297, 1301, 1303, 1307, 1319, 1321, 1327, 1361, 1367, 1373, 1381, 1399, 1409, 1423, 1427,
    1429, 1433, 1439, 1447, 1451, 1453, 1459, 1471, 1481, 1483, 1487, 1489, 1493, 1499, 1511, 1523,
    1531, 1543, 1549, 1553, 1559, 1567, 1571, 1579, 1583, 1597, 1601, 1607, 1609, 1613, 1619, 1621,
]

M32 = 0xFFFFFFFF
FOOTER = 8
TABLE_ROUNDS = 0x1000


class YWSaveError(ValueError):
    """Fichier sauvegarde trop court ou format invalide."""


class Xorshift:
    """PRNG Xorshift128 identique à `0x0061DF24` / `0x0061E028`."""

    def __init__(self, seed: int) -> None:
        self.state = [0x6C078966, 0xDD5254A5, 0xB9523B81, 0x03DF95B3]
        if seed == 0:
            return
        for i in range(3):
            seed ^= seed >> 30
            seed = (seed * 0x6C078965) & M32
            seed = (seed + 1 + i) & M32
            self.state[i] = seed

    def next(self, modulus: int) -> int:
        x, y = self.state[0], self.state[3]
        self.state[0], self.state[1], self.state[2] = self.state[1], self.state[2], self.state[3]
        x ^= (x << 11) & M32
        x ^= x >> 8
        y ^= y >> 19
        self.state[3] = x ^ y
        return self.state[3] if modulus == 0 else self.state[3] % modulus


class YWCipher:
    """Flux XOR YWCipher (`0x0040EB88`), compatible > 64 Kio via `(i >> 8) & 0xFF`."""

    def __init__(self, seed: int, rounds: int = TABLE_ROUNDS) -> None:
        self.table = list(range(0x100))
        rng = Xorshift(seed)
        for _ in range(rounds):
            r = rng.next(0x10000)
            i, j = r & 0xFF, (r >> 8) & 0xFF
            if i != j:
                a, b = self.table[i], self.table[j]
                self.table[a], self.table[b] = self.table[b], self.table[a]

    def apply(self, data: bytes) -> bytes:
        out = bytearray(len(data))
        step = 0
        for i, byte in enumerate(data):
            if (i & 0xFF) == 0:
                step = ODD_PRIMES[self.table[(i >> 8) & 0xFF]]
            out[i] = byte ^ self.table[(step * ((i & 0xFF) + 1)) & 0xFF]
        return bytes(out)


def decrypt(data: bytes) -> tuple[bytes, bool]:
    """Déchiffre un flux YWCipher + pied 8 octets (`CRC32` sur le chiffré + `seed`)."""
    if len(data) < FOOTER:
        raise YWSaveError(f"fichier trop court : {len(data)} octets")
    crc, seed = struct.unpack_from("<II", data, len(data) - FOOTER)
    body = YWCipher(seed).apply(data[:-FOOTER])
    ok = (binascii.crc32(data[:-FOOTER]) & M32) == crc
    return body, ok


def encrypt(plain: bytes, seed: int) -> bytes:
    """Chiffre `plain` avec `YWCipher(seed)` et ajoute le pied (`CRC32` + `seed`)."""
    body = YWCipher(seed).apply(plain)
    crc = binascii.crc32(body) & M32
    return body + struct.pack("<II", crc, seed & M32)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Déchiffre/chiffre un fichier YWCipher (ex. head.yw)")
    parser.add_argument("action", choices=("decrypt", "encrypt"))
    parser.add_argument("source")
    parser.add_argument("destination")
    parser.add_argument("--seed", type=lambda s: int(s, 0), default=0)
    args = parser.parse_args(argv)

    raw = open(args.source, "rb").read()
    if args.action == "decrypt":
        plain, ok = decrypt(raw)
        print(f"{args.source} : {len(raw)} o, CRC32 {'OK' if ok else 'INVALIDE'}")
        if not ok:
            return 1
        open(args.destination, "wb").write(plain)
        return 0

    enc = encrypt(raw, args.seed)
    open(args.destination, "wb").write(enc)
    print(f"{args.destination} : {len(enc)} o écrits (seed=0x{args.seed:08X})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
