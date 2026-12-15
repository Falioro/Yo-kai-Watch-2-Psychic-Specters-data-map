"""Décodeur et désassembleur des scripts `.xq` (`XQ32` / `XSEQ`) de Yo-kai Watch 2.

Chaque fichier `.xq` contient un en-tête de 32 octets suivi de cinq sections
compressées individuellement en L5CC (`tools/l5cc.py`) :
- fonctions (`nfunc × 24` octets) ;
- étiquettes locales (`nsym × 12` octets) ;
- instructions (`ninst × 12` octets) ;
- arguments (`narg × 8` octets) ;
- table de chaînes (CP932 terminées par `0x00`).

Usage :
    python tools/xq.py script.xq

Aucune dépendance (stdlib Python uniquement).
"""

from __future__ import annotations

import argparse
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.l5cc import L5CCError, decompress_l5  # noqa: E402

MAGICS = (b"XQ32", b"XSEQ")
HEADER_SIZE = 32

ARG_INT = 1
ARG_HASH = 2
ARG_FLOAT = 3
ARG_REF = 4
ARG_STRING = 24
ARG_FUNC_NAME = 25

CORE_OPS = {
    10: "ret",
    11: "ret",
    20: "call",
    30: "jmp_if",
    31: "jmp",
    33: "jmp_if_not",
    100: "mov",
    120: "not",
    121: "and",
    122: "or",
    152: "fadd",
    153: "fsub",
    500: "log",
}


class XQError(ValueError):
    """Fichier `.xq` tronqué, magie inconnue ou section L5CC invalide."""


@dataclass(frozen=True)
class XQFunction:
    name: str
    crc32: int
    inst_start: int
    inst_end: int
    sym_start: int
    sym_count: int
    nargs: int


@dataclass(frozen=True)
class XQSymbol:
    name: str
    crc32: int
    target_inst: int


@dataclass(frozen=True)
class XQArg:
    kind: int
    value: int


@dataclass(frozen=True)
class XQInst:
    arg_offset: int
    arg_count: int
    dst: int
    cmd: int
    extra: int


@dataclass(frozen=True)
class XQScript:
    magic: bytes
    var_count: int
    functions: tuple[XQFunction, ...]
    symbols: tuple[XQSymbol, ...]
    instructions: tuple[XQInst, ...]
    args: tuple[XQArg, ...]
    strings_raw: bytes

    def read_string(self, offset: int) -> str:
        if offset >= len(self.strings_raw):
            return f"<str@0x{offset:x}>"
        end = self.strings_raw.find(b"\x00", offset)
        if end == -1:
            end = len(self.strings_raw)
        return self.strings_raw[offset:end].decode("cp932", errors="replace")


def _read_cstr(buf: bytes, offset: int) -> str:
    if offset >= len(buf):
        return f"<str@0x{offset:x}>"
    end = buf.find(b"\x00", offset)
    if end == -1:
        end = len(buf)
    return buf[offset:end].decode("cp932", errors="replace")


def parse(blob: bytes) -> XQScript:
    """Parse un fichier `.xq` (`XQ32` ou `XSEQ`)."""
    if len(blob) < HEADER_SIZE:
        raise XQError(f"fichier trop court ({len(blob)} octets)")
    (
        magic,
        nfunc,
        f_off,
        s_off,
        nsym,
        i_off,
        ninst,
        a_off,
        narg,
        nvar,
        str_off,
    ) = struct.unpack_from("<4s10H", blob, 0)
    if magic not in MAGICS:
        raise XQError(f"magie attendue {MAGICS!r}, lu {magic!r}")

    def section(word_off: int, expected_size: int, label: str) -> bytes:
        byte_off = word_off * 4
        if byte_off == 0 or byte_off >= len(blob):
            if expected_size == 0:
                return b""
            raise XQError(f"section {label} hors fichier (0x{byte_off:x})")
        try:
            raw = decompress_l5(blob[byte_off:])
        except L5CCError as exc:
            raise XQError(f"section {label} : {exc}") from exc
        if expected_size and len(raw) < expected_size:
            raise XQError(f"section {label} tronquée : {len(raw)} < {expected_size}")
        return raw

    str_raw = section(str_off, 0, "strings")
    func_raw = section(f_off, nfunc * 24, "functions")
    sym_raw = section(s_off, nsym * 12, "symbols")
    inst_raw = section(i_off, ninst * 12, "instructions")
    arg_raw = section(a_off, narg * 8, "args")

    functions: list[XQFunction] = []
    for i in range(nfunc):
        name_off, crc, istart, iend, sstart, scnt, _u3, _u4, fn_nargs = struct.unpack_from(
            "<II7H", func_raw, i * 24
        )
        functions.append(
            XQFunction(
                name=_read_cstr(str_raw, name_off),
                crc32=crc,
                inst_start=istart,
                inst_end=iend,
                sym_start=sstart,
                sym_count=scnt,
                nargs=fn_nargs,
            )
        )

    symbols: list[XQSymbol] = []
    for i in range(nsym):
        name_off, crc, target = struct.unpack_from("<III", sym_raw, i * 12)
        symbols.append(XQSymbol(name=_read_cstr(str_raw, name_off), crc32=crc, target_inst=target))

    instructions: list[XQInst] = []
    for i in range(ninst):
        aoff, acnt, dst, cmd, extra = struct.unpack_from("<4HI", inst_raw, i * 12)
        instructions.append(XQInst(arg_offset=aoff, arg_count=acnt, dst=dst, cmd=cmd, extra=extra))

    args: list[XQArg] = []
    for i in range(narg):
        kind, val = struct.unpack_from("<II", arg_raw, i * 8)
        args.append(XQArg(kind=kind, value=val))

    return XQScript(
        magic=magic,
        var_count=nvar,
        functions=tuple(functions),
        symbols=tuple(symbols),
        instructions=tuple(instructions),
        args=tuple(args),
        strings_raw=str_raw,
    )


def format_arg(script: XQScript, arg: XQArg) -> str:
    if arg.kind == ARG_INT:
        signed = struct.unpack("<i", struct.pack("<I", arg.value))[0]
        return str(signed)
    if arg.kind == ARG_HASH:
        return f"0x{arg.value:08X}"
    if arg.kind == ARG_FLOAT:
        val = struct.unpack("<f", struct.pack("<I", arg.value))[0]
        return f"{val:g}f"
    if arg.kind == ARG_REF:
        return f"v{arg.value}"
    if arg.kind in (ARG_STRING, ARG_FUNC_NAME):
        return repr(script.read_string(arg.value))
    return f"arg{arg.kind}(0x{arg.value:X})"


def disassemble(script: XQScript) -> str:
    lines: list[str] = []
    for fn in script.functions:
        lines.append(f"func {fn.name} (crc=0x{fn.crc32:08X}, inst={fn.inst_start}..{fn.inst_end}):")
        for idx in range(fn.inst_start, min(fn.inst_end, len(script.instructions))):
            inst = script.instructions[idx]
            op = CORE_OPS.get(inst.cmd, f"cmd_{inst.cmd:04d}")
            a_end = min(inst.arg_offset + inst.arg_count, len(script.args))
            a_str = ", ".join(format_arg(script, script.args[j]) for j in range(inst.arg_offset, a_end))
            lines.append(f"  [{idx:04d}] {op}({a_str})")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("path", type=Path, help="fichier .xq extrait")
    args = parser.parse_args(argv)
    script = parse(args.path.read_bytes())
    print(disassemble(script))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
