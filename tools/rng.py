"""Implémentation de référence des PRNG de Yo-kai Watch 2 (prouvés dans `.code`).

- `Xorshift128` : exact bit-à-bit avec `0x0011FD60` (état `.bss` `0x00867700`)
  et la variante objet `0x0061DF98` / seeder `0x0061DF60`.
- `LCG` : exact bit-à-bit avec `0x001751A4` (état `.data` `0x0082C6A4`,
  `state = state * 0x19660D + 0x3C6EF35F`, retour `state >> 16`).

Aucune dépendance (stdlib Python uniquement).
"""

from __future__ import annotations

import struct

MASK32 = 0xFFFFFFFF


class Xorshift128:
    """PRNG Xorshift128 identique à `0x0011FD60` et `0x0061DF98`."""

    def __init__(self, x: int, y: int, z: int, w: int) -> None:
        self.state = [x & MASK32, y & MASK32, z & MASK32, w & MASK32]

    @classmethod
    def from_seed(cls, seed: int) -> "Xorshift128":
        """Initialisation Knuth/MT (`0x6C078965`) observée à `0x0061DF60`."""
        s = [seed & MASK32]
        for i in range(1, 4):
            prev = s[-1]
            nxt = (0x6C078965 * (prev ^ (prev >> 30)) + i) & MASK32
            s.append(nxt)
        return cls(s[0], s[1], s[2], s[3])

    def next_u32(self) -> int:
        x, y, z, w = self.state
        t = (x ^ ((x << 11) & MASK32)) & MASK32
        t ^= t >> 8
        new_w = ((w ^ (w >> 19)) ^ t) & MASK32
        self.state = [y, z, w, new_w]
        return new_w

    def next_mod(self, bound: int) -> int:
        """Exactement `0x0011FD60(bound)` : retourne `next_u32() % bound` si `bound != 0`."""
        val = self.next_u32()
        if bound == 0:
            return val
        return val % bound

    def next_float(self, scale: float = 1.0) -> float:
        """Exactement `0x0061DF98(state, scale)` (masque 24 bits × 0x33800001 × scale)."""
        raw24 = self.next_u32() & 0x00FFFFFF
        factor = struct.unpack("<f", struct.pack("<I", 0x33800001))[0]
        return float(raw24) * factor * scale


class LCG:
    """PRNG LCG identique à `0x001751A4` (état global `0x0082C6A4`)."""

    MULT = 0x0019660D
    INC = 0x3C6EF35F

    def __init__(self, state: int = 0) -> None:
        self.state = state & MASK32

    def next_u16(self) -> int:
        self.state = (self.state * self.MULT + self.INC) & MASK32
        return (self.state >> 16) & 0xFFFF
