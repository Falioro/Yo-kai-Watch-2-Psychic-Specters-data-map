"""Prédicteur Bingo-kai en direct via le stub GDB d'Azahar (`-g 24689`).

Lit directement en RAM les 64 slots Xorshift128 de la section sauvegarde `0x0E`
via le protocole GDB Remote Serial Protocol (RSP) en TCP pur (stdlib Python
uniquement, sans `arm-none-eabi-gdb` externe) :

- Pointeur gestionnaire : `0x0081524C` (prouvé `@0x0040BC5C` dans `FUN_0040b81c`)
- Objet sauvegarde : `save_obj = *(u32 *)(*(u32 *)0x0081524C + 0x10)`
- Slots `0..63` (`0x006496A0`) : `save_obj + 4 + slot * 16` (`4 × u32` LE)
  - Pool normal : `slot = pool_index - 1`
  - Bingo-kai Oni : `slot = 0x3C` (`60`), borne `10 000` (`0x2710 @ 0x0040BC60`)

Usage :
    python tools/azahar_crank.py --dir C:\\chemin\\extracted --machine 0 --count 5
    python tools/azahar_crank.py --dir C:\\chemin\\extracted --coin "5 étoiles" --count 10
    python tools/azahar_crank.py --dir C:\\chemin\\extracted --oni --count 10
    python tools/azahar_crank.py --dump-slots
"""

from __future__ import annotations

import argparse
import socket
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.capsule import (  # noqa: E402
    build_name_resolver,
    parse_capsule_config,
    parse_machine_config,
)
from tools.crank_predict import (  # noqa: E402
    CAPSULE_COLORS,
    predict_pool,
    slot_for_pool,
)
from tools.rng import Xorshift128  # noqa: E402

CAPSULE_SAVE_MGR_PTR = 0x0081524C
CAPSULE_SLOT_COUNT = 64
ONI_SLOT_INDEX = 0x3C
ONI_ROLL_BOUND = 10000

MACHINE_LABELS: dict[int, str] = {
    0x63CB0BBA: "Mont Sylvestre — Présent",
    0x752F5D3C: "Mont Sylvestre — Passé",
    0x1176EE41: "Voie du mystère — Mystère",
    0x887FBFFB: "Voie du mystère — Sanglier",
    0xFF788F6D: "Voie du mystère — Cerf",
    0x611C1ACE: "Voie du mystère — Papillon",
    0x725F372A: "Machine Pile ou passe",
    0x69A7A7A9: "Bingo-kai gagnant (Gera Gera)",
}

ONI_MACHINE_NAMES: tuple[str, ...] = (
    "Après Heure de la Terreur",
    "Blasters — Parcours 1",
    "Blasters — Parcours 2",
    "Blasters — Parcours 3",
    "Blasters — Parcours 4",
    "Gourmet (nourriture)",
    "Savvy (EXPorbes)",
    "Shinies (poupées/équipements)",
    "Vitality (insectes/poissons)",
    "Enigma (Ogralos)",
    "Tentacle (McKraken)",
    "Pound (Demuncher)",
    "Iron (Orqanos)",
    "Gloom (Lady Perpétua)",
    "Tragedy (Potofeu)",
    "Flame (Rubeus J)",
    "Swirl (Hardy Hound)",
    "Ultimate (Hinozall)",
    "Destiny Dispenser (Triple Boss Rush)",
)


class GdbRspError(RuntimeError):
    """Erreur de communication ou de lecture mémoire GDB RSP."""


def _rsp_checksum(payload: str) -> str:
    return f"{sum(payload.encode('ascii')) & 0xFF:02x}"


def _encode_packet(payload: str) -> bytes:
    return f"${payload}#{_rsp_checksum(payload)}".encode("ascii")


class GdbRspClient:
    """Client minimal GDB Remote Serial Protocol (TCP, stdlib uniquement)."""

    def __init__(self, host: str = "127.0.0.1", port: int = 24689, timeout: float = 5.0) -> None:
        self.host = host
        self.port = port
        self.timeout = timeout
        self._sock: socket.socket | None = None
        self._buf = bytearray()

    def __enter__(self) -> GdbRspClient:
        self.connect()
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def connect(self) -> None:
        try:
            self._sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
            self._sock.settimeout(self.timeout)
        except OSError as exc:
            raise GdbRspError(
                f"Impossible de se connecter au stub GDB d'Azahar ({self.host}:{self.port}) : {exc}"
            ) from exc
        # Handshake '?' requis par Azahar pour lier le contexte mémoire du processus actif
        self.command("?")

    def _recv_byte(self) -> int:
        assert self._sock is not None
        while not self._buf:
            chunk = self._sock.recv(4096)
            if not chunk:
                raise GdbRspError("Connexion GDB fermée par le serveur.")
            self._buf.extend(chunk)
        b = self._buf[0]
        del self._buf[0]
        return b

    def _read_packet(self) -> str:
        while True:
            b = self._recv_byte()
            if b == ord("$"):
                break
        data = bytearray()
        while True:
            b = self._recv_byte()
            if b == ord("#"):
                break
            data.append(b)
        cs = bytes([self._recv_byte(), self._recv_byte()]).decode("ascii", errors="replace")
        payload = data.decode("ascii", errors="replace")
        if cs.lower() != _rsp_checksum(payload):
            assert self._sock is not None
            self._sock.sendall(b"-")
            raise GdbRspError(f"Somme de contrôle RSP invalide (reçu {cs}, attendu {_rsp_checksum(payload)})")
        assert self._sock is not None
        self._sock.sendall(b"+")
        return payload

    def command(self, payload: str) -> str:
        assert self._sock is not None
        self._sock.sendall(_encode_packet(payload))
        return self._read_packet()

    def read_memory(self, address: int, size: int, chunk_size: int = 256) -> bytes:
        out = bytearray()
        remaining = size
        cur = address
        while remaining > 0:
            n = min(remaining, chunk_size)
            reply = self.command(f"m{cur:x},{n:x}")
            if not reply or reply.startswith("E"):
                raise GdbRspError(f"Lecture mémoire refusée à 0x{cur:08X} ({n} o) : {reply!r}")
            try:
                raw = bytes.fromhex(reply)
            except ValueError as exc:
                raise GdbRspError(f"Réponse hexadécimale invalide à 0x{cur:08X} : {reply!r}") from exc
            if len(raw) != n:
                raise GdbRspError(f"Lecture tronquée à 0x{cur:08X} : {len(raw)}/{n} o")
            out.extend(raw)
            cur += n
            remaining -= n
        return bytes(out)

    def read_u32(self, address: int) -> int:
        return struct.unpack("<I", self.read_memory(address, 4))[0]

    def close(self) -> None:
        if self._sock is not None:
            try:
                # Reprend l'émulation puis détache proprement dans Azahar
                self._sock.sendall(_encode_packet("c"))
            except OSError:
                pass
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None


def read_capsule_slots(client: GdbRspClient) -> tuple[int, list[tuple[int, int, int, int]]]:
    """Lit les 64 slots Xorshift128 du Bingo-kai depuis la RAM d'Azahar.

    Retourne `(save_obj_addr, slots)` où `slots` contient 64 tuples `(x, y, z, w)`.
    """
    mgr = client.read_u32(CAPSULE_SAVE_MGR_PTR)
    if mgr == 0:
        raise GdbRspError(
            "Pointeur gestionnaire Bingo-kai (0x0081524C) nul : chargez une partie dans Azahar d'abord."
        )
    save_obj = client.read_u32(mgr + 0x10)
    if save_obj == 0:
        raise GdbRspError(
            f"Objet sauvegarde Bingo-kai nul (*(0x{mgr + 0x10:08X}) == 0) : chargez votre sauvegarde d'abord."
        )
    raw = client.read_memory(save_obj + 4, CAPSULE_SLOT_COUNT * 16)
    slots: list[tuple[int, int, int, int]] = []
    for i in range(CAPSULE_SLOT_COUNT):
        slots.append(struct.unpack_from("<4I", raw, i * 16))
    return save_obj, slots


def predict_oni_rolls(
    state: tuple[int, int, int, int], count: int = 10, bound: int = ONI_ROLL_BOUND
) -> list[tuple[int, int, tuple[int, int, int, int]]]:
    """Prédit les `count` prochains tirages bruts `1..bound` du Bingo-kai Oni (slot `0x3C`)."""
    rng = Xorshift128(*state)
    out: list[tuple[int, int, tuple[int, int, int, int]]] = []
    for step in range(1, count + 1):
        roll = (rng.state[3] % bound) + 1
        rng.next_u32()
        after = (rng.state[0], rng.state[1], rng.state[2], rng.state[3])
        out.append((step, roll, after))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Lit les slots Xorshift128 Bingo-kai en direct sur Azahar (GDB stub) et prédit les prochains tirages."
    )
    parser.add_argument("--host", default="127.0.0.1", help="hôte du stub GDB Azahar (défaut: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=24689, help="port du stub GDB Azahar (défaut: 24689)")
    parser.add_argument("--dir", type=Path, default=None, help="dossier contenant les .cfg.bin extraits")
    parser.add_argument("--machine", type=int, default=0, help="index de machine Bingo-kai à prédire (défaut: 0)")
    parser.add_argument("--all-machines", action="store_true", help="prédire toutes les machines (0..7)")
    parser.add_argument("--coin", default=None, help="filtrer les pièces par sous-chaîne de nom (ex. 'rouge', '5 étoiles')")
    parser.add_argument("--pool", default=None, help="prédire un pool précis par ID hex (ex. 0x4742B5C2)")
    parser.add_argument("--oni", action="store_true", help="afficher les tirages du Bingo-kai Oni (slot 60 / 0x3C)")
    parser.add_argument("--oni-machine", type=int, default=None, help="index de machine Oni/Blasters (0..18, ex. 0=Terror Time, 17=Ultimate)")
    parser.add_argument("--dump-slots", action="store_true", help="afficher les états bruts Xorshift128 des slots non nuls")
    parser.add_argument("--count", type=int, default=5, help="nombre de tirages à prédire par pièce (défaut: 5)")
    args = parser.parse_args(argv)

    try:
        with GdbRspClient(args.host, args.port) as client:
            save_obj, slots = read_capsule_slots(client)
    except GdbRspError as exc:
        print(f"Erreur GDB : {exc}", file=sys.stderr)
        return 1

    print(f"Connecté à Azahar ({args.host}:{args.port}) — save_obj=0x{save_obj:08X} ({len(slots)} slots lus)")

    if args.dump_slots:
        for idx, st in enumerate(slots):
            if any(st):
                tag = " [ONI]" if idx == ONI_SLOT_INDEX else ""
                print(
                    f"  slot {idx:2d} (0x{idx:02X}){tag}: "
                    f"0x{st[0]:08X} 0x{st[1]:08X} 0x{st[2]:08X} 0x{st[3]:08X}"
                )

    if args.oni:
        oni_st = slots[ONI_SLOT_INDEX]
        print(
            f"\nBingo-kai Oni (slot 0x3C = 60, état=0x{oni_st[0]:08X} 0x{oni_st[1]:08X} "
            f"0x{oni_st[2]:08X} 0x{oni_st[3]:08X}, borne={ONI_ROLL_BOUND}) :"
        )
        for step, roll, _ in predict_oni_rolls(oni_st, count=args.count):
            print(f"  #{step:>2}  roll={roll:>5}/{ONI_ROLL_BOUND}")

    if args.dir is None:
        if not args.dump_slots and not args.oni:
            print("Astuce : passez --dir <dossier_extracted> pour résoudre les noms de lots, ou --dump-slots / --oni.")
        return 0

    if not args.dir.is_dir():
        print(f"Erreur : dossier introuvable : {args.dir}", file=sys.stderr)
        return 1

    try:
        items, pools = parse_capsule_config((args.dir / "capsule_config_0.03.cfg.bin").read_bytes())
        machines = parse_machine_config((args.dir / "capsule_machine_config_0.03.cfg.bin").read_bytes())
        names = build_name_resolver(args.dir)
    except FileNotFoundError as exc:
        print(f"Erreur : fichier requis introuvable : {exc.filename}", file=sys.stderr)
        return 1

    if args.oni_machine is not None:
        if not (0 <= args.oni_machine < len(ONI_MACHINE_NAMES)):
            print(f"Erreur : --oni-machine invalide ({args.oni_machine}, 0..{len(ONI_MACHINE_NAMES) - 1})", file=sys.stderr)
            return 1
        used_ids = {c.pool_id for m in machines for c in m.coins}
        oni_pools = sorted((p for pid, p in pools.items() if pid not in used_ids), key=lambda p: p.offset)
        grp = oni_pools[args.oni_machine * 5 : args.oni_machine * 5 + 5]
        oni_st = slots[ONI_SLOT_INDEX]
        print(f"\n=== Machine Oni #{args.oni_machine} : {ONI_MACHINE_NAMES[args.oni_machine]} (slot 60 / 0x3C) ===")
        for tier_idx, pool in enumerate(grp, start=1):
            draws = predict_pool(pool, items, oni_st, count=args.count)
            summary = " | ".join(
                f"#{d.step} [{CAPSULE_COLORS[d.color_index] if 0 <= d.color_index < len(CAPSULE_COLORS) else '-'}] "
                f"{names.get(d.reward_id, f'0x{d.reward_id:08X}')}"
                for d in draws
            )
            print(f"  Rang {tier_idx} (pool 0x{pool.pool_id:08X}) -> {summary}")
        return 0

    if args.pool is not None:
        pid = int(args.pool, 0)
        pool = pools.get(pid)
        if pool is None:
            print(f"Erreur : pool 0x{pid:08X} introuvable", file=sys.stderr)
            return 1
        sidx = slot_for_pool(pool)
        draws = predict_pool(pool, items, slots[sidx], count=args.count)
        print(f"\nPool 0x{pid:08X} (slot {sidx}, somme={pool.total_weight}) :")
        for d in draws:
            rname = names.get(d.reward_id, f"0x{d.reward_id:08X}")
            col = CAPSULE_COLORS[d.color_index] if 0 <= d.color_index < len(CAPSULE_COLORS) else "-"
            print(f"  #{d.step:>2}  roll={d.roll:>3}/{d.total_weight}  [{col:<6}]  {rname}")
        return 0

    selected = machines if args.all_machines else (
        [machines[args.machine]] if 0 <= args.machine < len(machines) else []
    )
    if not selected:
        print(f"Erreur : index de machine invalide ({args.machine}, 0..{len(machines) - 1})", file=sys.stderr)
        return 1

    coin_filter = args.coin.lower() if args.coin else None
    for m_idx, machine in enumerate(selected):
        real_idx = m_idx if args.all_machines else args.machine
        mlabel = MACHINE_LABELS.get(machine.machine_id, f"0x{machine.machine_id:08X}")
        print(f"\n=== Machine #{real_idx} : {mlabel} (id=0x{machine.machine_id:08X}, {len(machine.coins)} pièces) ===")
        for coin in machine.coins:
            cname = (
                f"Pièces de jeu ({coin.play_coins})"
                if coin.coin_item_id == 0
                else names.get(coin.coin_item_id, f"0x{coin.coin_item_id:08X}")
            )
            if coin_filter and coin_filter not in cname.lower():
                continue
            pool = pools.get(coin.pool_id)
            if pool is None:
                continue
            sidx = slot_for_pool(pool)
            draws = predict_pool(pool, items, slots[sidx], count=args.count)
            summary = " | ".join(
                f"#{d.step} [{CAPSULE_COLORS[d.color_index] if 0 <= d.color_index < len(CAPSULE_COLORS) else '-'}] "
                f"{names.get(d.reward_id, f'0x{d.reward_id:08X}')}"
                for d in draws
            )
            print(f"  {cname:<24} (slot {sidx:2d}, pool 0x{coin.pool_id:08X}) -> {summary}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
