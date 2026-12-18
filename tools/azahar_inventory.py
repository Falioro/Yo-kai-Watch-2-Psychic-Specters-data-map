"""Lecture et édition (« give ») de l'inventaire en direct via le stub GDB d'Azahar.

AVERTISSEMENT : L'écriture en RAM (`--give`) modifie directement la mémoire du jeu
en cours d'exécution. À utiliser à vos risques et périls : faites toujours une
copie de sauvegarde de votre partie avant toute modification, et vérifiez d'abord
avec `--dry-run`.

Architecture prouvée dans `.code` (Yo-kai Watch 2 : Spectres Psychiques EU) :
- Pointeur singleton inventaire : `0x00815204` (`@0x004BEC90`, `@0x004BEDE0`)
- Gestionnaire d'inventaire     : `item_mgr = *(u32 *)(*(u32 *)0x00815204 + 0x10)`
- 4 conteneurs (`bucket`) de `0x2C` octets dans `item_mgr` (`@0x004A8388..0x004A8428`) :
  - Bucket 0 (`item_mgr + 0x04`, vtable `0x007FD398`, cap `430`) : Consommables + Créatures (insectes & poissons)
  - Bucket 1 (`item_mgr + 0x30`, vtable `0x007FD838`, cap  `90`) : Équipements (objets à porter)
  - Bucket 2 (`item_mgr + 0x5C`, vtable `0x007FD860`, cap `180`) : Objets importants / clés
  - Bucket 3 (`item_mgr + 0x88`, vtable `0x007FC65C`, cap `100`) : Gemmes d'âme

Layout d'un conteneur `bucket` (`0x2C` octets) :
- `+0x04` (`u32`) : `slots_base` (tableau dynamique des slots en RAM)
- `+0x0C` (`u32`) : `used_count` (nombre de slots occupés, `@0x004F9E1C`)
- `+0x10` (`u32`) : `next_uid` (compteur monotone pour `handle[16..31]`, `@0x004F9E18`)
- `+0x14` (`u16`) : `capacity` (`@0x004F9C30`)
- `+0x16` (`u16`) : `stride` en octets d'un slot (`@0x004F9C50`)
- `+0x18` (`u32`) : `bitmap_ptr` (mots `u32`, bit `i & 31` du mot `i >> 5`, `@0x005B9A88`)
- `+0x1C` (`u32`) : `bitmap_nbits` (`@0x005B9A98`)
- `+0x28` (`s8`)  : `bucket_type` (bits `12..15` du `handle`, `@0x004F9F4C`)

Usage :
    python tools/azahar_inventory.py --dir C:\\chemin\\extracted --list
    python tools/azahar_inventory.py --dir C:\\chemin\\extracted --search "EXPorbe"
    python tools/azahar_inventory.py --dir C:\\chemin\\extracted --give "Méga EXPorbe" --qty 10 --dry-run
    python tools/azahar_inventory.py --dir C:\\chemin\\extracted --give "Méga EXPorbe" --qty 10
    python tools/azahar_inventory.py --give 0x580F5E48 --bucket 0 --qty 5 --set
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

from tools.azahar_crank import GdbRspClient, GdbRspError  # noqa: E402
from tools.capsule import build_name_resolver  # noqa: E402
from tools.items import ItemRecord, parse_items  # noqa: E402

INVENTORY_MGR_PTR = 0x00815204
BUCKET_STRIDE = 0x2C
BUCKET_COUNT = 4

VTABLE_CONSUME = 0x007FD398
VTABLE_EQUIPMENT = 0x007FD838
VTABLE_IMPORTANT = 0x007FD860
VTABLE_SOUL = 0x007FC65C

BUCKET_SPECS: tuple[tuple[str, int, int], ...] = (
    ("Consommables / Insectes & Poissons", VTABLE_CONSUME, 430),
    ("Équipements (objets à porter)", VTABLE_EQUIPMENT, 90),
    ("Objets importants", VTABLE_IMPORTANT, 180),
    ("Gemmes d'âme", VTABLE_SOUL, 100),
)

CATEGORY_TO_BUCKET: dict[str, int] = {
    "ITEM_CONSUME": 0,
    "ITEM_CREATURE": 0,
    "ITEM_EQUIPMENT": 1,
    "ITEM_IMPORTANT": 2,
    "ITEM_SOUL": 3,
}


@dataclass(frozen=True)
class BucketHeader:
    index: int
    addr: int
    slots_base: int
    used_count: int
    next_uid: int
    capacity: int
    stride: int
    bitmap_ptr: int
    bitmap_nbits: int
    bucket_type: int


@dataclass(frozen=True)
class InventorySlot:
    bucket: int
    index: int
    addr: int
    vtable: int
    handle: int
    item_id: int
    qty: int
    extra: int = 0  # equipped_count (Equipment) ou (level, exp) encodé (Soul)
    level: int = 0
    exp: int = 0


class GdbRwClient(GdbRspClient):
    """Extension lecture/écriture de `GdbRspClient` (paquet GDB RSP `M`)."""

    def write_memory(self, addr: int, data: bytes) -> None:
        if not data:
            return
        reply = self.command(f"M{addr:x},{len(data):x}:{data.hex()}")
        if reply != "OK":
            raise GdbRspError(
                f"Écriture mémoire refusée à 0x{addr:08X} ({len(data)} o) : {reply!r}"
            )

    def write_u8(self, addr: int, val: int) -> None:
        self.write_memory(addr, struct.pack("<B", val & 0xFF))

    def write_u16(self, addr: int, val: int) -> None:
        self.write_memory(addr, struct.pack("<H", val & 0xFFFF))

    def write_u32(self, addr: int, val: int) -> None:
        self.write_memory(addr, struct.pack("<I", val & 0xFFFFFFFF))


def read_item_mgr(client: GdbRspClient) -> int:
    """Suit `*(u32 *)(*(u32 *)0x00815204 + 0x10)` -> adresse de `item_mgr`."""
    singleton = client.read_u32(INVENTORY_MGR_PTR)
    if singleton == 0:
        raise GdbRspError(
            f"Singleton inventaire nul à 0x{INVENTORY_MGR_PTR:08X} "
            "(charge une partie en jeu avant de lire/modifier l'inventaire)."
        )
    item_mgr = client.read_u32(singleton + 0x10)
    if item_mgr == 0:
        raise GdbRspError(
            f"item_mgr nul à 0x{singleton + 0x10:08X} (partie non chargée ?)."
        )
    return item_mgr


def read_bucket_header(client: GdbRspClient, item_mgr: int, bucket_idx: int) -> BucketHeader:
    if not (0 <= bucket_idx < BUCKET_COUNT):
        raise ValueError(f"Index de bucket invalide : {bucket_idx} (attendu 0..3)")
    addr = item_mgr + 4 + bucket_idx * BUCKET_STRIDE
    raw = client.read_memory(addr, BUCKET_STRIDE)
    slots_base = struct.unpack_from("<I", raw, 0x04)[0]
    used_count = struct.unpack_from("<I", raw, 0x0C)[0]
    next_uid = struct.unpack_from("<I", raw, 0x10)[0]
    capacity, stride = struct.unpack_from("<HH", raw, 0x14)
    bitmap_ptr, bitmap_nbits = struct.unpack_from("<II", raw, 0x18)
    bucket_type = struct.unpack_from("<b", raw, 0x28)[0]
    return BucketHeader(
        index=bucket_idx,
        addr=addr,
        slots_base=slots_base,
        used_count=used_count,
        next_uid=next_uid,
        capacity=capacity,
        stride=stride,
        bitmap_ptr=bitmap_ptr,
        bitmap_nbits=bitmap_nbits,
        bucket_type=bucket_type,
    )


def read_bitmap_words(client: GdbRspClient, hdr: BucketHeader) -> list[int]:
    if hdr.bitmap_ptr == 0 or hdr.bitmap_nbits == 0:
        return []
    nwords = (hdr.bitmap_nbits + 31) // 32
    raw = client.read_memory(hdr.bitmap_ptr, nwords * 4)
    return list(struct.unpack(f"<{nwords}I", raw))


def find_free_slot(words: list[int], capacity: int) -> int:
    """Reproduit `0x006699EC` : renvoie le premier index de slot dont le bit vaut 0."""
    for idx in range(capacity):
        w = idx >> 5
        if w >= len(words):
            break
        if (words[w] & (1 << (idx & 31))) == 0:
            return idx
    return -1


def read_bucket_slots(client: GdbRspClient, hdr: BucketHeader) -> list[InventorySlot]:
    """Lit tous les slots occupés d'un bucket via son bitmap d'occupation."""
    if hdr.slots_base == 0 or hdr.capacity == 0 or hdr.stride < 12:
        return []
    words = read_bitmap_words(client, hdr)
    out: list[InventorySlot] = []
    for idx in range(hdr.capacity):
        w = idx >> 5
        if w >= len(words) or (words[w] & (1 << (idx & 31))) == 0:
            continue
        saddr = hdr.slots_base + idx * hdr.stride
        raw = client.read_memory(saddr, hdr.stride)
        vtable, handle, item_id = struct.unpack_from("<III", raw, 0)
        if hdr.index == 0:
            qty = raw[0x0C] if hdr.stride > 0x0C else 1
            out.append(InventorySlot(hdr.index, idx, saddr, vtable, handle, item_id, qty))
        elif hdr.index == 1:
            qty = raw[0x0C] if hdr.stride > 0x0C else 1
            eq = raw[0x10] if hdr.stride > 0x10 else 0
            out.append(InventorySlot(hdr.index, idx, saddr, vtable, handle, item_id, qty, extra=eq))
        elif hdr.index == 2:
            out.append(InventorySlot(hdr.index, idx, saddr, vtable, handle, item_id, 1))
        else:
            exp = struct.unpack_from("<H", raw, 0x0C)[0] if hdr.stride >= 0x0E else 0
            lvl = raw[0x0E] if hdr.stride > 0x0E else 1
            eq = raw[0x0F] if hdr.stride > 0x0F else 0
            out.append(
                InventorySlot(
                    hdr.index, idx, saddr, vtable, handle, item_id, 1,
                    extra=eq, level=lvl, exp=exp,
                )
            )
    return out


def make_slot_handle(next_uid: int, bucket_type: int, slot_idx: int) -> int:
    """Construit le handle `slot + 0x04` exactement comme `@0x004F9F54..0x004F9F78`."""
    return (
        ((next_uid & 0xFFFF) << 16)
        | (((bucket_type & 0xF) << 12) & 0xF000)
        | (slot_idx & 0xFFF)
    )


def give_item(
    client: GdbRwClient,
    item_mgr: int,
    bucket_idx: int,
    item_id: int,
    qty: int = 1,
    *,
    max_stack: int = 99,
    set_exact: bool = False,
    soul_level: int = 1,
    dry_run: bool = False,
) -> list[str]:
    """Ajoute ou met à jour un objet dans la RAM d'Azahar.

    Retourne un journal lisible des opérations effectuées (ou simulées si `dry_run`).
    """
    if qty < 1:
        raise ValueError("La quantité doit être >= 1.")
    if bucket_idx == 3 and not (1 <= soul_level <= 10):
        raise ValueError("Le niveau d'une gemme d'âme doit être entre 1 et 10.")

    hdr = read_bucket_header(client, item_mgr, bucket_idx)
    if hdr.slots_base == 0 or hdr.bitmap_ptr == 0:
        raise GdbRspError(f"Bucket {bucket_idx} non initialisé en RAM.")

    expected_vtable = BUCKET_SPECS[bucket_idx][1]
    slots = read_bucket_slots(client, hdr)
    actions: list[str] = []
    tag = "[DRY-RUN] " if dry_run else ""

    # Cas 1 : Empilables (Bucket 0 Consume/Creature, Bucket 1 Equipment)
    if bucket_idx in (0, 1):
        cap_qty = max(1, min(max_stack, 99))
        existing = next((s for s in slots if s.item_id == item_id), None)
        if existing is not None:
            new_qty = min(cap_qty, qty) if set_exact else min(cap_qty, existing.qty + qty)
            actions.append(
                f"{tag}Bucket {bucket_idx} slot #{existing.index} @0x{existing.addr:08X} : "
                f"quantité {existing.qty} -> {new_qty} (écriture u8 @0x{existing.addr + 0x0C:08X})"
            )
            if not dry_run:
                client.write_u8(existing.addr + 0x0C, new_qty)
            return actions

        words = read_bitmap_words(client, hdr)
        free_idx = find_free_slot(words, hdr.capacity)
        if free_idx < 0:
            raise GdbRspError(f"Bucket {bucket_idx} plein ({hdr.used_count}/{hdr.capacity}).")
        saddr = hdr.slots_base + free_idx * hdr.stride
        new_qty = min(cap_qty, qty)
        handle = make_slot_handle(hdr.next_uid, hdr.bucket_type, free_idx)
        slot_buf = bytearray(hdr.stride)
        struct.pack_into("<III", slot_buf, 0x00, expected_vtable, handle, item_id)
        if hdr.stride > 0x0C:
            slot_buf[0x0C] = new_qty
        w_idx = free_idx >> 5
        new_word = words[w_idx] | (1 << (free_idx & 31))
        actions.append(
            f"{tag}Allocation Bucket {bucket_idx} slot #{free_idx} @0x{saddr:08X} : "
            f"vtable=0x{expected_vtable:08X}, handle=0x{handle:08X}, "
            f"item_id=0x{item_id:08X}, qty={new_qty}"
        )
        actions.append(
            f"{tag}Bitmap @0x{hdr.bitmap_ptr + w_idx * 4:08X} : "
            f"0x{words[w_idx]:08X} -> 0x{new_word:08X} ; "
            f"used_count {hdr.used_count}->{hdr.used_count + 1}, "
            f"next_uid {hdr.next_uid}->{hdr.next_uid + 1}"
        )
        if not dry_run:
            client.write_memory(saddr, bytes(slot_buf))
            client.write_u32(hdr.bitmap_ptr + w_idx * 4, new_word)
            client.write_u32(hdr.addr + 0x0C, hdr.used_count + 1)
            client.write_u32(hdr.addr + 0x10, hdr.next_uid + 1)
        return actions

    # Cas 2 : Objets importants (Bucket 2, non empilable, pas de doublon)
    if bucket_idx == 2:
        existing = next((s for s in slots if s.item_id == item_id), None)
        if existing is not None:
            actions.append(
                f"{tag}Objet important 0x{item_id:08X} déjà possédé au slot #{existing.index} "
                f"@0x{existing.addr:08X} (aucune modification)."
            )
            return actions
        words = read_bitmap_words(client, hdr)
        free_idx = find_free_slot(words, hdr.capacity)
        if free_idx < 0:
            raise GdbRspError(f"Bucket 2 plein ({hdr.used_count}/{hdr.capacity}).")
        saddr = hdr.slots_base + free_idx * hdr.stride
        handle = make_slot_handle(hdr.next_uid, hdr.bucket_type, free_idx)
        slot_buf = bytearray(hdr.stride)
        struct.pack_into("<III", slot_buf, 0x00, expected_vtable, handle, item_id)
        w_idx = free_idx >> 5
        new_word = words[w_idx] | (1 << (free_idx & 31))
        actions.append(
            f"{tag}Allocation Bucket 2 slot #{free_idx} @0x{saddr:08X} : "
            f"vtable=0x{expected_vtable:08X}, handle=0x{handle:08X}, item_id=0x{item_id:08X}"
        )
        if not dry_run:
            client.write_memory(saddr, bytes(slot_buf))
            client.write_u32(hdr.bitmap_ptr + w_idx * 4, new_word)
            client.write_u32(hdr.addr + 0x0C, hdr.used_count + 1)
            client.write_u32(hdr.addr + 0x10, hdr.next_uid + 1)
        return actions

    # Cas 3 : Gemmes d'âme (Bucket 3, 1 slot par exemplaire)
    words = read_bitmap_words(client, hdr)
    used = hdr.used_count
    uid = hdr.next_uid
    for _ in range(qty):
        free_idx = find_free_slot(words, hdr.capacity)
        if free_idx < 0:
            raise GdbRspError(f"Bucket 3 (Âmes) plein ({used}/{hdr.capacity}).")
        saddr = hdr.slots_base + free_idx * hdr.stride
        handle = make_slot_handle(uid, hdr.bucket_type, free_idx)
        slot_buf = bytearray(hdr.stride)
        struct.pack_into("<III", slot_buf, 0x00, expected_vtable, handle, item_id)
        if hdr.stride >= 0x10:
            struct.pack_into("<HBB", slot_buf, 0x0C, 0, soul_level, 0)
        w_idx = free_idx >> 5
        words[w_idx] |= 1 << (free_idx & 31)
        used += 1
        uid += 1
        actions.append(
            f"{tag}Allocation Bucket 3 (Âme) slot #{free_idx} @0x{saddr:08X} : "
            f"item_id=0x{item_id:08X}, niv={soul_level}, handle=0x{handle:08X}"
        )
        if not dry_run:
            client.write_memory(saddr, bytes(slot_buf))
            client.write_u32(hdr.bitmap_ptr + w_idx * 4, words[w_idx])
            client.write_u32(hdr.addr + 0x0C, used)
            client.write_u32(hdr.addr + 0x10, uid)
    return actions


def load_catalog(ext_dir: Path) -> tuple[dict[int, ItemRecord], dict[int, str]]:
    """Charge `item_config_0.04b.cfg.bin` et le résolveur de noms français."""
    cfg_path = ext_dir / "item_config_0.04b.cfg.bin"
    if not cfg_path.is_file():
        matches = list(ext_dir.rglob("item_config_0.04b.cfg.bin"))
        if not matches:
            raise FileNotFoundError(f"Introuvable : {cfg_path}")
        cfg_path = matches[0]
    items = parse_items(cfg_path.read_bytes())
    by_id = {it.item_id: it for it in items}
    resolver = build_name_resolver(ext_dir)
    names = {it.item_id: resolver.get(it.item_id, f"0x{it.item_id:08X}") for it in items}
    return by_id, names


def resolve_item_arg(
    query: str,
    by_id: dict[int, ItemRecord],
    names: dict[int, str],
) -> tuple[int, ItemRecord | None, str]:
    """Résout un argument `--give` (ID hex `0x...` ou nom français exact/partiel)."""
    q = query.strip()
    if q.lower().startswith("0x"):
        item_id = int(q, 16)
        rec = by_id.get(item_id)
        return item_id, rec, names.get(item_id, f"0x{item_id:08X}")
    if not by_id:
        raise ValueError("Spécifie `--dir <dossier_extracted>` pour rechercher un objet par nom.")
    ql = q.lower()
    exact = [(iid, nm) for iid, nm in names.items() if nm.lower() == ql]
    if len(exact) == 1:
        iid, nm = exact[0]
        return iid, by_id[iid], nm
    partial = [(iid, nm) for iid, nm in names.items() if ql in nm.lower()]
    if len(partial) == 1:
        iid, nm = partial[0]
        return iid, by_id[iid], nm
    if not partial:
        raise ValueError(f"Aucun objet ne correspond à {query!r}.")
    preview = ", ".join(f"{nm} (0x{iid:08X})" for iid, nm in partial[:8])
    raise ValueError(
        f"Plusieurs objets correspondent à {query!r} ({len(partial)} résultats) : {preview}. "
        "Utilise un nom exact ou son ID hex (0x...)."
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Lecture et édition (« give ») de l'inventaire YKW2 via le stub GDB d'Azahar."
    )
    ap.add_argument("--host", default="127.0.0.1", help="Hôte GDB Azahar (défaut : 127.0.0.1)")
    ap.add_argument("--port", type=int, default=24689, help="Port GDB Azahar (défaut : 24689)")
    ap.add_argument("--dir", type=Path, help="Dossier extracted (pour noms FR et résolution par nom)")
    ap.add_argument("--list", action="store_true", help="Affiche l'inventaire actuel en RAM")
    ap.add_argument("--bucket", type=int, choices=range(BUCKET_COUNT), help="Filtrer / forcer un bucket (0..3)")
    ap.add_argument("--search", help="Recherche un objet par nom dans item_config_0.04b (sans Azahar)")
    ap.add_argument("--give", help="Nom FR ou ID hex (0x...) de l'objet à donner")
    ap.add_argument("--qty", type=int, default=1, help="Quantité à ajouter (défaut : 1)")
    ap.add_argument("--set", action="store_true", help="Fixe la quantité exacte au lieu d'additionner")
    ap.add_argument("--level", type=int, default=1, help="Niveau (1..10) pour les gemmes d'âme")
    ap.add_argument("--dry-run", action="store_true", help="Simule les écritures sans modifier la RAM")
    args = ap.parse_args(argv)

    by_id: dict[int, ItemRecord] = {}
    names: dict[int, str] = {}
    if args.dir is not None:
        try:
            by_id, names = load_catalog(args.dir)
        except FileNotFoundError as exc:
            print(f"Erreur : {exc}", file=sys.stderr)
            return 2

    if args.search:
        if not by_id:
            print("Erreur : --search nécessite --dir <dossier_extracted>.", file=sys.stderr)
            return 2
        ql = args.search.lower()
        hits = [
            (iid, names[iid], by_id[iid])
            for iid in by_id
            if ql in names[iid].lower()
        ]
        hits.sort(key=lambda t: (CATEGORY_TO_BUCKET[t[2].category], t[1]))
        print(f"Résultats pour {args.search!r} ({len(hits)}) :")
        for iid, nm, rec in hits:
            b = CATEGORY_TO_BUCKET[rec.category]
            print(f"  0x{iid:08X} | bucket={b} | {rec.category:<14} | max={rec.max_stack:>2} | {nm}")
        return 0

    if not args.list and not args.give:
        ap.print_help()
        return 0

    try:
        with GdbRwClient(args.host, args.port) as client:
            item_mgr = read_item_mgr(client)
            if args.list:
                buckets = [args.bucket] if args.bucket is not None else list(range(BUCKET_COUNT))
                print(f"item_mgr @ 0x{item_mgr:08X}")
                for bi in buckets:
                    hdr = read_bucket_header(client, item_mgr, bi)
                    slots = read_bucket_slots(client, hdr)
                    label = BUCKET_SPECS[bi][0]
                    print(
                        f"\n=== Bucket {bi} : {label} "
                        f"({len(slots)}/{hdr.capacity}, base=0x{hdr.slots_base:08X}, stride=0x{hdr.stride:X}) ==="
                    )
                    for s in slots:
                        nm = names.get(s.item_id, f"0x{s.item_id:08X}")
                        extra = f" niv={s.level} exp={s.exp}" if bi == 3 else (
                            f" eq={s.extra}" if bi == 1 and s.extra else ""
                        )
                        print(
                            f"  #{s.index:>3} @0x{s.addr:08X} | 0x{s.item_id:08X} | "
                            f"x{s.qty:<2}{extra} | {nm}"
                        )

            if args.give:
                item_id, rec, nm = resolve_item_arg(args.give, by_id, names)
                if rec is not None:
                    b_idx = CATEGORY_TO_BUCKET[rec.category]
                    max_stack = rec.max_stack or 99
                elif args.bucket is not None:
                    b_idx = args.bucket
                    max_stack = 99
                else:
                    raise ValueError(
                        "Sans --dir, précise --bucket (0=conso/créature, 1=équip, 2=important, 3=âme)."
                    )
                if not args.dry_run:
                    print(
                        "ATTENTION : écriture directe en RAM Azahar (à vos risques et périls).",
                        file=sys.stderr,
                    )
                print(f"Cible : {nm} (0x{item_id:08X}, bucket {b_idx})")
                for line in give_item(
                    client,
                    item_mgr,
                    b_idx,
                    item_id,
                    args.qty,
                    max_stack=max_stack,
                    set_exact=args.set,
                    soul_level=args.level,
                    dry_run=args.dry_run,
                ):
                    print(" ", line)
    except (GdbRspError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
