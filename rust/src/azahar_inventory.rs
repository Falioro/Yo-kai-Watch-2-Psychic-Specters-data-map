//! Live Azahar GDB RSP inventory reader & `--give` editor for Yo-kai Watch 2.
//!
//! Mirrors `tools/azahar_inventory.py`.

use std::collections::HashMap;
use std::path::Path;

use crate::azahar_crank::GdbRspClient;
use crate::capsule::build_name_resolver;
use crate::items::{parse_items, ItemRecord};
use crate::yw_save::parse_u32_auto;

pub const INVENTORY_MGR_PTR: u32 = 0x0081_5204;
pub const BUCKET_STRIDE: u32 = 0x2C;
pub const BUCKET_COUNT: usize = 4;

pub const BUCKET_SPECS: [(&str, u32, u16); 4] = [
    ("Consommables / Insectes & Poissons", 0x007F_D398, 430),
    ("Équipements (objets à porter)", 0x007F_D838, 90),
    ("Objets importants", 0x007F_D860, 180),
    ("Gemmes d'âme", 0x007F_C65C, 100),
];

pub fn category_to_bucket(cat: &str) -> Option<usize> {
    match cat {
        "ITEM_CONSUME" | "ITEM_CREATURE" => Some(0),
        "ITEM_EQUIPMENT" => Some(1),
        "ITEM_IMPORTANT" => Some(2),
        "ITEM_SOUL" => Some(3),
        _ => None,
    }
}

#[derive(Debug, Clone, Copy)]
pub struct BucketHeader {
    pub index: usize,
    pub addr: u32,
    pub slots_base: u32,
    pub used_count: u32,
    pub next_uid: u32,
    pub capacity: u16,
    pub stride: u16,
    pub bitmap_ptr: u32,
    pub bitmap_nbits: u32,
    pub bucket_type: i8,
}

#[derive(Debug, Clone, Copy)]
pub struct InventorySlot {
    pub bucket: usize,
    pub index: usize,
    pub addr: u32,
    pub vtable: u32,
    pub handle: u32,
    pub item_id: u32,
    pub qty: u8,
    pub extra: u8,
    pub level: u8,
    pub exp: u16,
}

pub fn make_slot_handle(next_uid: u32, bucket_type: i8, slot_idx: usize) -> u32 {
    ((next_uid & 0xFFFF) << 16)
        | ((((bucket_type as u32) & 0xF) << 12) & 0xF000)
        | ((slot_idx as u32) & 0xFFF)
}

pub fn find_free_slot(words: &[u32], capacity: usize) -> Option<usize> {
    for idx in 0..capacity {
        let w = idx >> 5;
        if w >= words.len() {
            break;
        }
        if (words[w] & (1u32 << (idx & 31))) == 0 {
            return Some(idx);
        }
    }
    None
}

pub fn read_item_mgr(client: &mut GdbRspClient) -> Result<u32, String> {
    let singleton = client.read_u32(INVENTORY_MGR_PTR)?;
    if singleton == 0 {
        return Err(format!(
            "Singleton inventaire nul à 0x{INVENTORY_MGR_PTR:08X} (charge une partie en jeu)."
        ));
    }
    let item_mgr = client.read_u32(singleton + 0x10)?;
    if item_mgr == 0 {
        return Err(format!(
            "item_mgr nul à 0x{:08X} (partie non chargée ?).",
            singleton + 0x10
        ));
    }
    Ok(item_mgr)
}

pub fn read_bucket_header(
    client: &mut GdbRspClient,
    item_mgr: u32,
    bucket_idx: usize,
) -> Result<BucketHeader, String> {
    if bucket_idx >= BUCKET_COUNT {
        return Err(format!("Index de bucket invalide : {bucket_idx}"));
    }
    let addr = item_mgr + 4 + (bucket_idx as u32) * BUCKET_STRIDE;
    let raw = client.read_memory(addr, BUCKET_STRIDE as usize)?;
    Ok(BucketHeader {
        index: bucket_idx,
        addr,
        slots_base: u32::from_le_bytes(raw[0x04..0x08].try_into().unwrap()),
        used_count: u32::from_le_bytes(raw[0x0C..0x10].try_into().unwrap()),
        next_uid: u32::from_le_bytes(raw[0x10..0x14].try_into().unwrap()),
        capacity: u16::from_le_bytes(raw[0x14..0x16].try_into().unwrap()),
        stride: u16::from_le_bytes(raw[0x16..0x18].try_into().unwrap()),
        bitmap_ptr: u32::from_le_bytes(raw[0x18..0x1C].try_into().unwrap()),
        bitmap_nbits: u32::from_le_bytes(raw[0x1C..0x20].try_into().unwrap()),
        bucket_type: raw[0x28] as i8,
    })
}

pub fn read_bitmap_words(
    client: &mut GdbRspClient,
    hdr: &BucketHeader,
) -> Result<Vec<u32>, String> {
    if hdr.bitmap_ptr == 0 || hdr.bitmap_nbits == 0 {
        return Ok(Vec::new());
    }
    let nwords = (hdr.bitmap_nbits as usize).div_ceil(32);
    let raw = client.read_memory(hdr.bitmap_ptr, nwords * 4)?;
    Ok(raw
        .as_chunks::<4>()
        .0
        .iter()
        .copied()
        .map(u32::from_le_bytes)
        .collect())
}

pub fn read_bucket_slots(
    client: &mut GdbRspClient,
    hdr: &BucketHeader,
) -> Result<Vec<InventorySlot>, String> {
    if hdr.slots_base == 0 || hdr.capacity == 0 || hdr.stride < 12 {
        return Ok(Vec::new());
    }
    let words = read_bitmap_words(client, hdr)?;
    let mut out = Vec::new();
    for idx in 0..hdr.capacity as usize {
        let w = idx >> 5;
        if w >= words.len() || (words[w] & (1u32 << (idx & 31))) == 0 {
            continue;
        }
        let saddr = hdr.slots_base + (idx as u32) * (hdr.stride as u32);
        let raw = client.read_memory(saddr, hdr.stride as usize)?;
        let vtable = u32::from_le_bytes(raw[0..4].try_into().unwrap());
        let handle = u32::from_le_bytes(raw[4..8].try_into().unwrap());
        let item_id = u32::from_le_bytes(raw[8..12].try_into().unwrap());
        let slot = match hdr.index {
            0 => InventorySlot {
                bucket: 0,
                index: idx,
                addr: saddr,
                vtable,
                handle,
                item_id,
                qty: raw.get(0x0C).copied().unwrap_or(1),
                extra: 0,
                level: 0,
                exp: 0,
            },
            1 => InventorySlot {
                bucket: 1,
                index: idx,
                addr: saddr,
                vtable,
                handle,
                item_id,
                qty: raw.get(0x0C).copied().unwrap_or(1),
                extra: raw.get(0x10).copied().unwrap_or(0),
                level: 0,
                exp: 0,
            },
            2 => InventorySlot {
                bucket: 2,
                index: idx,
                addr: saddr,
                vtable,
                handle,
                item_id,
                qty: 1,
                extra: 0,
                level: 0,
                exp: 0,
            },
            _ => {
                let exp = if raw.len() >= 0x0E {
                    u16::from_le_bytes([raw[0x0C], raw[0x0D]])
                } else {
                    0
                };
                InventorySlot {
                    bucket: hdr.index,
                    index: idx,
                    addr: saddr,
                    vtable,
                    handle,
                    item_id,
                    qty: 1,
                    extra: raw.get(0x0F).copied().unwrap_or(0),
                    level: raw.get(0x0E).copied().unwrap_or(1),
                    exp,
                }
            }
        };
        out.push(slot);
    }
    Ok(out)
}

#[allow(clippy::too_many_arguments)]
pub fn give_item(
    client: &mut GdbRspClient,
    item_mgr: u32,
    bucket_idx: usize,
    item_id: u32,
    qty: u32,
    max_stack: u32,
    set_exact: bool,
    soul_level: u8,
    dry_run: bool,
) -> Result<Vec<String>, String> {
    if qty < 1 {
        return Err("La quantité doit être >= 1.".to_string());
    }
    if bucket_idx == 3 && !(1..=10).contains(&soul_level) {
        return Err("Le niveau d'une gemme d'âme doit être entre 1 et 10.".to_string());
    }
    let hdr = read_bucket_header(client, item_mgr, bucket_idx)?;
    if hdr.slots_base == 0 || hdr.bitmap_ptr == 0 {
        return Err(format!("Bucket {bucket_idx} non initialisé en RAM."));
    }
    let expected_vtable = BUCKET_SPECS[bucket_idx].1;
    let slots = read_bucket_slots(client, &hdr)?;
    let mut actions = Vec::new();
    let tag = if dry_run { "[DRY-RUN] " } else { "" };

    if bucket_idx <= 1 {
        let cap_qty = max_stack.clamp(1, 99);
        if let Some(existing) = slots.iter().find(|s| s.item_id == item_id) {
            let new_qty = if set_exact {
                cap_qty.min(qty)
            } else {
                cap_qty.min(existing.qty as u32 + qty)
            } as u8;
            actions.push(format!(
                "{tag}Bucket {bucket_idx} slot #{} @0x{:08X} : quantité {} -> {new_qty} (écriture u8 @0x{:08X})",
                existing.index,
                existing.addr,
                existing.qty,
                existing.addr + 0x0C
            ));
            if !dry_run {
                client.write_u8(existing.addr + 0x0C, new_qty)?;
            }
            return Ok(actions);
        }
        let words = read_bitmap_words(client, &hdr)?;
        let free_idx = find_free_slot(&words, hdr.capacity as usize).ok_or_else(|| {
            format!(
                "Bucket {bucket_idx} plein ({}/{}).",
                hdr.used_count, hdr.capacity
            )
        })?;
        let saddr = hdr.slots_base + (free_idx as u32) * (hdr.stride as u32);
        let new_qty = cap_qty.min(qty) as u8;
        let handle = make_slot_handle(hdr.next_uid, hdr.bucket_type, free_idx);
        let mut slot_buf = vec![0u8; hdr.stride as usize];
        slot_buf[0..4].copy_from_slice(&expected_vtable.to_le_bytes());
        slot_buf[4..8].copy_from_slice(&handle.to_le_bytes());
        slot_buf[8..12].copy_from_slice(&item_id.to_le_bytes());
        if slot_buf.len() > 0x0C {
            slot_buf[0x0C] = new_qty;
        }
        let w_idx = free_idx >> 5;
        let new_word = words[w_idx] | (1u32 << (free_idx & 31));
        actions.push(format!(
            "{tag}Allocation Bucket {bucket_idx} slot #{free_idx} @0x{saddr:08X} : vtable=0x{expected_vtable:08X}, handle=0x{handle:08X}, item_id=0x{item_id:08X}, qty={new_qty}"
        ));
        if !dry_run {
            client.write_memory(saddr, &slot_buf)?;
            client.write_u32(hdr.bitmap_ptr + (w_idx as u32) * 4, new_word)?;
            client.write_u32(hdr.addr + 0x0C, hdr.used_count + 1)?;
            client.write_u32(hdr.addr + 0x10, hdr.next_uid + 1)?;
        }
        return Ok(actions);
    }

    if bucket_idx == 2 {
        if let Some(existing) = slots.iter().find(|s| s.item_id == item_id) {
            actions.push(format!(
                "{tag}Objet important 0x{item_id:08X} déjà possédé au slot #{} @0x{:08X} (aucune modification).",
                existing.index, existing.addr
            ));
            return Ok(actions);
        }
        let words = read_bitmap_words(client, &hdr)?;
        let free_idx = find_free_slot(&words, hdr.capacity as usize)
            .ok_or_else(|| format!("Bucket 2 plein ({}/{}).", hdr.used_count, hdr.capacity))?;
        let saddr = hdr.slots_base + (free_idx as u32) * (hdr.stride as u32);
        let handle = make_slot_handle(hdr.next_uid, hdr.bucket_type, free_idx);
        let mut slot_buf = vec![0u8; hdr.stride as usize];
        slot_buf[0..4].copy_from_slice(&expected_vtable.to_le_bytes());
        slot_buf[4..8].copy_from_slice(&handle.to_le_bytes());
        slot_buf[8..12].copy_from_slice(&item_id.to_le_bytes());
        let w_idx = free_idx >> 5;
        let new_word = words[w_idx] | (1u32 << (free_idx & 31));
        actions.push(format!(
            "{tag}Allocation Bucket 2 slot #{free_idx} @0x{saddr:08X} : vtable=0x{expected_vtable:08X}, handle=0x{handle:08X}, item_id=0x{item_id:08X}"
        ));
        if !dry_run {
            client.write_memory(saddr, &slot_buf)?;
            client.write_u32(hdr.bitmap_ptr + (w_idx as u32) * 4, new_word)?;
            client.write_u32(hdr.addr + 0x0C, hdr.used_count + 1)?;
            client.write_u32(hdr.addr + 0x10, hdr.next_uid + 1)?;
        }
        return Ok(actions);
    }

    let mut words = read_bitmap_words(client, &hdr)?;
    let mut used = hdr.used_count;
    let mut uid = hdr.next_uid;
    for _ in 0..qty {
        let free_idx = find_free_slot(&words, hdr.capacity as usize)
            .ok_or_else(|| format!("Bucket 3 (Âmes) plein ({used}/{}).", hdr.capacity))?;
        let saddr = hdr.slots_base + (free_idx as u32) * (hdr.stride as u32);
        let handle = make_slot_handle(uid, hdr.bucket_type, free_idx);
        let mut slot_buf = vec![0u8; hdr.stride as usize];
        slot_buf[0..4].copy_from_slice(&expected_vtable.to_le_bytes());
        slot_buf[4..8].copy_from_slice(&handle.to_le_bytes());
        slot_buf[8..12].copy_from_slice(&item_id.to_le_bytes());
        if slot_buf.len() >= 0x10 {
            slot_buf[0x0E] = soul_level;
        }
        let w_idx = free_idx >> 5;
        words[w_idx] |= 1u32 << (free_idx & 31);
        used += 1;
        uid += 1;
        actions.push(format!(
            "{tag}Allocation Bucket 3 (Âme) slot #{free_idx} @0x{saddr:08X} : item_id=0x{item_id:08X}, niv={soul_level}, handle=0x{handle:08X}"
        ));
        if !dry_run {
            client.write_memory(saddr, &slot_buf)?;
            client.write_u32(hdr.bitmap_ptr + (w_idx as u32) * 4, words[w_idx])?;
            client.write_u32(hdr.addr + 0x0C, used)?;
            client.write_u32(hdr.addr + 0x10, uid)?;
        }
    }
    Ok(actions)
}

type ItemCatalog = (HashMap<u32, ItemRecord>, HashMap<u32, String>);

fn load_catalog(ext_dir: &Path) -> Result<ItemCatalog, String> {
    let cfg_path = ext_dir.join("item_config_0.04b.cfg.bin");
    let buf = std::fs::read(&cfg_path)
        .map_err(|e| format!("Introuvable : {} ({e})", cfg_path.display()))?;
    let items = parse_items(&buf)?;
    let resolver = build_name_resolver(ext_dir);
    let mut by_id = HashMap::new();
    let mut names = HashMap::new();
    for it in items {
        let nm = resolver
            .get(&it.item_id)
            .cloned()
            .unwrap_or_else(|| format!("0x{:08X}", it.item_id));
        names.insert(it.item_id, nm);
        by_id.insert(it.item_id, it);
    }
    Ok((by_id, names))
}

#[allow(clippy::too_many_arguments)]
pub fn run_cli(
    host: &str,
    port: u16,
    dir: Option<&Path>,
    list: bool,
    bucket: Option<usize>,
    search: Option<&str>,
    give: Option<&str>,
    qty: u32,
    set_exact: bool,
    level: u8,
    dry_run: bool,
) -> i32 {
    let (by_id, names) = match dir {
        Some(d) => match load_catalog(d) {
            Ok(v) => v,
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 2;
            }
        },
        None => (HashMap::new(), HashMap::new()),
    };

    if let Some(q) = search {
        if by_id.is_empty() {
            eprintln!("Erreur : --search nécessite --dir <dossier_extracted>.");
            return 2;
        }
        let ql = q.to_lowercase();
        let mut hits: Vec<_> = by_id
            .iter()
            .filter_map(|(&iid, rec)| {
                let nm = names.get(&iid)?;
                if nm.to_lowercase().contains(&ql) {
                    Some((iid, nm.as_str(), rec))
                } else {
                    None
                }
            })
            .collect();
        hits.sort_by_key(|&(_, nm, rec)| (category_to_bucket(&rec.category).unwrap_or(0), nm));
        println!("Résultats pour '{q}' ({}) :", hits.len());
        for (iid, nm, rec) in hits {
            let b = category_to_bucket(&rec.category).unwrap_or(0);
            println!(
                "  0x{iid:08X} | bucket={b} | {:<14} | max={:>2} | {nm}",
                rec.category, rec.max_stack
            );
        }
        return 0;
    }

    if !list && give.is_none() {
        eprintln!("Spécifie --list, --search ou --give.");
        return 0;
    }

    let mut client = match GdbRspClient::connect(host, port) {
        Ok(c) => c,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let item_mgr = match read_item_mgr(&mut client) {
        Ok(m) => m,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };

    if list {
        let buckets: Vec<usize> = match bucket {
            Some(b) => vec![b],
            None => (0..BUCKET_COUNT).collect(),
        };
        println!("item_mgr @ 0x{item_mgr:08X}");
        for bi in buckets {
            let Ok(hdr) = read_bucket_header(&mut client, item_mgr, bi) else {
                continue;
            };
            let slots = read_bucket_slots(&mut client, &hdr).unwrap_or_default();
            println!(
                "\n=== Bucket {bi} : {} ({}/{}, base=0x{:08X}, stride=0x{:X}) ===",
                BUCKET_SPECS[bi].0,
                slots.len(),
                hdr.capacity,
                hdr.slots_base,
                hdr.stride
            );
            for s in slots {
                let nm = names
                    .get(&s.item_id)
                    .cloned()
                    .unwrap_or_else(|| format!("0x{:08X}", s.item_id));
                let extra = if bi == 3 {
                    format!(" niv={} exp={}", s.level, s.exp)
                } else if bi == 1 && s.extra != 0 {
                    format!(" eq={}", s.extra)
                } else {
                    String::new()
                };
                println!(
                    "  #{:>3} @0x{:08X} | 0x{:08X} | x{:<2}{extra} | {nm}",
                    s.index, s.addr, s.item_id, s.qty
                );
            }
        }
    }

    if let Some(query) = give {
        let (item_id, rec, nm) = if query.trim().to_lowercase().starts_with("0x") {
            let iid = match parse_u32_auto(query) {
                Ok(v) => v,
                Err(e) => {
                    eprintln!("Erreur : {e}");
                    return 1;
                }
            };
            let nm = names
                .get(&iid)
                .cloned()
                .unwrap_or_else(|| format!("0x{iid:08X}"));
            (iid, by_id.get(&iid), nm)
        } else {
            let ql = query.trim().to_lowercase();
            let partial: Vec<_> = names
                .iter()
                .filter(|(_, nm)| nm.to_lowercase().contains(&ql))
                .collect();
            if partial.len() == 1 {
                let (&iid, nm) = partial[0];
                (iid, by_id.get(&iid), nm.clone())
            } else {
                eprintln!("Erreur : requête ambiguë ou introuvable '{query}'.");
                return 1;
            }
        };
        let (b_idx, max_stack) = if let Some(r) = rec {
            (
                category_to_bucket(&r.category).unwrap_or(0),
                if r.max_stack == 0 { 99 } else { r.max_stack },
            )
        } else if let Some(b) = bucket {
            (b, 99)
        } else {
            eprintln!("Erreur : sans --dir, précise --bucket (0..3).");
            return 1;
        };
        if !dry_run {
            eprintln!("ATTENTION : écriture directe en RAM Azahar (à vos risques et périls).");
        }
        println!("Cible : {nm} (0x{item_id:08X}, bucket {b_idx})");
        match give_item(
            &mut client,
            item_mgr,
            b_idx,
            item_id,
            qty,
            max_stack,
            set_exact,
            level,
            dry_run,
        ) {
            Ok(lines) => {
                for l in lines {
                    println!("  {l}");
                }
            }
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 1;
            }
        }
    }
    0
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn handle_and_free_slot() {
        let h = make_slot_handle(5, 2, 0x0A);
        assert_eq!(h, (5 << 16) | (2 << 12) | 0x0A);
        assert_eq!(find_free_slot(&[0b1111_0111], 8), Some(3));
        assert_eq!(find_free_slot(&[u32::MAX], 32), None);
    }
}
