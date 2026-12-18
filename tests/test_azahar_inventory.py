"""Tests unitaires pour `tools/azahar_inventory.py` (serveur GDB RSP synthétique en mémoire)."""

from __future__ import annotations

import os
import socket
import struct
import threading
import unittest
from pathlib import Path

from tools.azahar_inventory import (
    BUCKET_STRIDE,
    INVENTORY_MGR_PTR,
    VTABLE_CONSUME,
    VTABLE_EQUIPMENT,
    VTABLE_IMPORTANT,
    VTABLE_SOUL,
    GdbRwClient,
    give_item,
    load_catalog,
    make_slot_handle,
    read_bucket_header,
    read_bucket_slots,
    read_item_mgr,
    resolve_item_arg,
)


class _MockRwGdbServer:
    """Serveur TCP GDB RSP minimal supportant `?`, `m`, `M` et `c`."""

    def __init__(self, mem: dict[int, bytearray]) -> None:
        self.mem = mem
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(4)
        self.port = self._sock.getsockname()[1]
        self._stop = False
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _read_mem(self, addr: int, length: int) -> bytes | None:
        for base, buf in self.mem.items():
            if base <= addr and addr + length <= base + len(buf):
                off = addr - base
                return bytes(buf[off : off + length])
        return None

    def _write_mem(self, addr: int, data: bytes) -> bool:
        for base, buf in self.mem.items():
            if base <= addr and addr + len(data) <= base + len(buf):
                off = addr - base
                buf[off : off + len(data)] = data
                return True
        return False

    def _serve(self) -> None:
        self._sock.settimeout(0.2)
        while not self._stop:
            try:
                conn, _ = self._sock.accept()
            except OSError:
                continue
            with conn:
                conn.settimeout(1.0)
                buf = b""
                while not self._stop:
                    try:
                        chunk = conn.recv(4096)
                    except OSError:
                        break
                    if not chunk:
                        break
                    buf += chunk
                    while b"$" in buf and b"#" in buf:
                        s = buf.index(b"$")
                        e = buf.index(b"#", s)
                        if len(buf) < e + 3:
                            break
                        cmd = buf[s + 1 : e].decode("ascii")
                        buf = buf[e + 3 :]
                        if cmd == "?":
                            reply = "S05"
                        elif cmd == "c":
                            continue
                        elif cmd.startswith("m"):
                            a_s, l_s = cmd[1:].split(",")
                            data = self._read_mem(int(a_s, 16), int(l_s, 16))
                            reply = data.hex() if data is not None else "E01"
                        elif cmd.startswith("M"):
                            hdr, hexdata = cmd[1:].split(":")
                            a_s, l_s = hdr.split(",")
                            raw = bytes.fromhex(hexdata)
                            ok = len(raw) == int(l_s, 16) and self._write_mem(int(a_s, 16), raw)
                            reply = "OK" if ok else "E01"
                        else:
                            reply = ""
                        csum = f"{sum(reply.encode('ascii')) & 0xFF:02x}"
                        conn.sendall(f"+${reply}#{csum}".encode("ascii"))

    def close(self) -> None:
        self._stop = True
        try:
            self._sock.close()
        except OSError:
            pass
        self._thread.join(timeout=1.0)


def _build_synthetic_ram() -> dict[int, bytearray]:
    """Construit une RAM synthétique avec 4 buckets réalistes."""
    singleton = 0x08001000
    item_mgr = 0x08002000
    mem: dict[int, bytearray] = {
        INVENTORY_MGR_PTR: bytearray(struct.pack("<I", singleton)),
        singleton: bytearray(0x20),
        item_mgr: bytearray(0x100),
    }
    struct.pack_into("<I", mem[singleton], 0x10, item_mgr)

    configs = [
        (0, 0x08100000, 0x08110000, 16, 0x10, 1, VTABLE_CONSUME),
        (1, 0x08120000, 0x08130000, 16, 0x14, 2, VTABLE_EQUIPMENT),
        (2, 0x08140000, 0x08150000, 16, 0x0C, 3, VTABLE_IMPORTANT),
        (3, 0x08160000, 0x08170000, 16, 0x14, 4, VTABLE_SOUL),
    ]
    for bidx, slots_base, bmp_ptr, cap, stride, btype, vtable in configs:
        off = 4 + bidx * BUCKET_STRIDE
        struct.pack_into("<I", mem[item_mgr], off + 0x04, slots_base)
        struct.pack_into("<II", mem[item_mgr], off + 0x0C, 1 if bidx == 0 else 0, 10)
        struct.pack_into("<HH", mem[item_mgr], off + 0x14, cap, stride)
        struct.pack_into("<II", mem[item_mgr], off + 0x18, bmp_ptr, cap)
        struct.pack_into("<b", mem[item_mgr], off + 0x28, btype)
        mem[slots_base] = bytearray(cap * stride)
        mem[bmp_ptr] = bytearray(16)
        if bidx == 0:
            # Pré-remplit slot #0 avec un objet consommable 0x11223344 x3
            handle = make_slot_handle(9, btype, 0)
            struct.pack_into("<III", mem[slots_base], 0, vtable, handle, 0x11223344)
            mem[slots_base][0x0C] = 3
            struct.pack_into("<I", mem[bmp_ptr], 0, 1)
    return mem


class TestAzaharInventory(unittest.TestCase):
    def setUp(self) -> None:
        self.mem = _build_synthetic_ram()
        self.srv = _MockRwGdbServer(self.mem)

    def tearDown(self) -> None:
        self.srv.close()

    def test_read_and_give_existing_and_new(self) -> None:
        with GdbRwClient("127.0.0.1", self.srv.port) as cli:
            mgr = read_item_mgr(cli)
            self.assertEqual(mgr, 0x08002000)

            hdr0 = read_bucket_header(cli, mgr, 0)
            slots0 = read_bucket_slots(cli, hdr0)
            self.assertEqual(len(slots0), 1)
            self.assertEqual(slots0[0].item_id, 0x11223344)
            self.assertEqual(slots0[0].qty, 3)

            # Dry-run ne doit rien modifier
            give_item(cli, mgr, 0, 0x11223344, 5, dry_run=True)
            self.assertEqual(read_bucket_slots(cli, hdr0)[0].qty, 3)

            # Ajout sur objet existant : 3 + 5 = 8
            give_item(cli, mgr, 0, 0x11223344, 5)
            self.assertEqual(read_bucket_slots(cli, hdr0)[0].qty, 8)

            # --set exact
            give_item(cli, mgr, 0, 0x11223344, 50, set_exact=True)
            self.assertEqual(read_bucket_slots(cli, hdr0)[0].qty, 50)

            # Nouvel objet dans bucket 0 -> alloue slot #1
            give_item(cli, mgr, 0, 0xAABBCCDD, 12)
            hdr0 = read_bucket_header(cli, mgr, 0)
            self.assertEqual(hdr0.used_count, 2)
            self.assertEqual(hdr0.next_uid, 11)
            slots0 = read_bucket_slots(cli, hdr0)
            self.assertEqual(len(slots0), 2)
            self.assertEqual(slots0[1].index, 1)
            self.assertEqual(slots0[1].item_id, 0xAABBCCDD)
            self.assertEqual(slots0[1].qty, 12)

            # Objet important dans bucket 2 (pas de doublon au 2e appel)
            give_item(cli, mgr, 2, 0x55667788, 1)
            give_item(cli, mgr, 2, 0x55667788, 1)
            hdr2 = read_bucket_header(cli, mgr, 2)
            self.assertEqual(hdr2.used_count, 1)
            self.assertEqual(len(read_bucket_slots(cli, hdr2)), 1)

            # Gemme d'âme dans bucket 3 niveau 10 (2 exemplaires = 2 slots)
            give_item(cli, mgr, 3, 0xDEADBEEF, 2, soul_level=10)
            hdr3 = read_bucket_header(cli, mgr, 3)
            self.assertEqual(hdr3.used_count, 2)
            slots3 = read_bucket_slots(cli, hdr3)
            self.assertEqual(len(slots3), 2)
            self.assertEqual(slots3[0].level, 10)
            self.assertEqual(slots3[1].index, 1)

    def test_real_catalog_resolution(self) -> None:
        ext = os.environ.get("YKW2_DIR")
        if not ext:
            self.skipTest("YKW2_DIR non défini")
        by_id, names = load_catalog(Path(ext))
        self.assertEqual(len(by_id), 1054)
        iid, rec, nm = resolve_item_arg("Méga EXPorbe", by_id, names)
        self.assertIsNotNone(rec)
        self.assertEqual(rec.category, "ITEM_CONSUME")
        self.assertEqual(nm, "Méga EXPorbe")
        self.assertGreater(iid, 0)


if __name__ == "__main__":
    unittest.main()
