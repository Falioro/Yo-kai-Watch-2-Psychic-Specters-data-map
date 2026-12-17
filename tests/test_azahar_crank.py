"""Tests unitaires pour `tools/azahar_crank.py` (serveur mock GDB RSP local en mémoire)."""

from __future__ import annotations

import socket
import struct
import threading
import unittest

from tools import azahar_crank
from tools.capsule import CapsuleItem, RateEntry, RatePool
from tools.crank_predict import predict_pool


class _MockGdbServer:
    """Serveur TCP GDB RSP minimal répondant aux commandes `m<addr>,<len>` et `D`."""

    def __init__(self, memory: dict[int, bytes]) -> None:
        self.memory = memory
        self._srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._srv.bind(("127.0.0.1", 0))
        self.port = self._srv.getsockname()[1]
        self._srv.listen(1)
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _read_slice(self, addr: int, size: int) -> bytes | None:
        for base, blob in self.memory.items():
            if base <= addr and addr + size <= base + len(blob):
                off = addr - base
                return blob[off : off + size]
        return None

    def _serve(self) -> None:
        try:
            conn, _ = self._srv.accept()
        except OSError:
            return
        with conn:
            buf = b""
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                buf += chunk
                while b"$" in buf and b"#" in buf:
                    s = buf.index(b"$")
                    e = buf.index(b"#", s)
                    if e + 3 > len(buf):
                        break
                    payload = buf[s + 1 : e].decode("ascii")
                    buf = buf[e + 3 :]
                    conn.sendall(b"+")
                    if payload == "?":
                        conn.sendall(azahar_crank._encode_packet("T05"))
                    elif payload.startswith("m"):
                        addr_s, size_s = payload[1:].split(",")
                        raw = self._read_slice(int(addr_s, 16), int(size_s, 16))
                        rep = raw.hex() if raw is not None else "E01"
                        conn.sendall(azahar_crank._encode_packet(rep))
                    elif payload in ("c", "D"):
                        try:
                            conn.sendall(azahar_crank._encode_packet("OK"))
                        except OSError:
                            pass
                        return

    def close(self) -> None:
        try:
            self._srv.close()
        except OSError:
            pass
        self._thread.join(timeout=1.0)


class TestAzaharCrank(unittest.TestCase):
    def test_read_capsule_slots_and_predict_via_mock_rsp(self) -> None:
        mgr_addr = 0x08001000
        save_obj_addr = 0x08002000
        slot0 = (0x6C078966, 0xDD5254A5, 0xB9523B81, 0x03DF95B3)
        slot_oni = (0x11223344, 0x55667788, 0x99AABBCC, 0xDDEEFF00)

        save_blob = bytearray(4 + azahar_crank.CAPSULE_SLOT_COUNT * 16)
        struct.pack_into("<4I", save_blob, 4 + 0 * 16, *slot0)
        struct.pack_into("<4I", save_blob, 4 + azahar_crank.ONI_SLOT_INDEX * 16, *slot_oni)

        mem = {
            azahar_crank.CAPSULE_SAVE_MGR_PTR: struct.pack("<I", mgr_addr),
            mgr_addr: b"\x00" * 0x10 + struct.pack("<I", save_obj_addr),
            save_obj_addr: bytes(save_blob),
        }
        srv = _MockGdbServer(mem)
        try:
            with azahar_crank.GdbRspClient("127.0.0.1", srv.port) as client:
                got_obj, slots = azahar_crank.read_capsule_slots(client)
        finally:
            srv.close()

        self.assertEqual(got_obj, save_obj_addr)
        self.assertEqual(len(slots), 64)
        self.assertEqual(slots[0], slot0)
        self.assertEqual(slots[azahar_crank.ONI_SLOT_INDEX], slot_oni)

        # Vérifie la prédiction sur slot 0 et sur le slot Oni 0x3C
        pool = RatePool(
            offset=0x80,
            pool_id=0x4742B5C2,
            pool_index=1,
            entries=(RateEntry(0xAAA, 50, 0, 0), RateEntry(0xBBB, 50, 0, 0)),
        )
        items = {
            0xAAA: CapsuleItem(0x20, 0xAAA, 1, 0x111, (100, 0, 0, 0, 0)),
            0xBBB: CapsuleItem(0x54, 0xBBB, 1, 0x222, (0, 0, 0, 0, 100)),
        }
        draws = predict_pool(pool, items, slots[0], count=3)
        self.assertEqual(len(draws), 3)
        self.assertEqual(draws[0].roll, (slot0[3] % 100) + 1)

        oni_rolls = azahar_crank.predict_oni_rolls(slots[azahar_crank.ONI_SLOT_INDEX], count=3)
        self.assertEqual(len(oni_rolls), 3)
        self.assertEqual(oni_rolls[0][1], (slot_oni[3] % 10000) + 1)


if __name__ == "__main__":
    unittest.main()
