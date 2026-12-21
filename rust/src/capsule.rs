//! Crank-a-kai (`capsule_config_0.03` & `capsule_machine_config_0.03`) parser.
//!
//! Mirrors `tools/capsule.py`.

use std::collections::HashMap;
use std::path::Path;

use crate::cfgbin::{
    i32_le, node_field_types, node_values_offset, read_key_table, read_string_table, u32_le,
    walk_nodes,
};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CapsuleItem {
    pub offset: usize,
    pub item_hash: u32,
    pub kind: u32,
    pub reward_id: u32,
    pub weights: [u32; 5],
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RateEntry {
    pub capsule_hash: u32,
    pub weight: u32,
    pub extra1: u32,
    pub extra2: u32,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RatePool {
    pub offset: usize,
    pub pool_id: u32,
    pub pool_index: u32,
    pub entries: Vec<RateEntry>,
}

impl RatePool {
    pub fn total_weight(&self) -> u32 {
        self.entries.iter().map(|e| e.weight).sum()
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct MachineCoin {
    pub offset: usize,
    pub coin_item_id: u32,
    pub play_coins: u32,
    pub pool_id: u32,
    pub flags: u32,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CapsuleMachine {
    pub offset: usize,
    pub machine_id: u32,
    pub coins: Vec<MachineCoin>,
}

pub type CapsuleConfig = (HashMap<u32, CapsuleItem>, HashMap<u32, RatePool>);

pub fn parse_capsule_config(buf: &[u8]) -> Result<CapsuleConfig, String> {
    let keys = read_key_table(buf)?;
    let mut items = HashMap::new();
    let mut pools = HashMap::new();
    let mut cur_meta: Option<(usize, u32, u32)> = None;
    let mut cur_entries: Vec<RateEntry> = Vec::new();

    let flush = |meta: &mut Option<(usize, u32, u32)>,
                 entries: &mut Vec<RateEntry>,
                 out: &mut HashMap<u32, RatePool>| {
        if let Some((off, pid, pidx)) = meta.take() {
            out.insert(
                pid,
                RatePool {
                    offset: off,
                    pool_id: pid,
                    pool_index: pidx,
                    entries: std::mem::take(entries),
                },
            );
        }
    };

    for (off, tag, fcnt) in walk_nodes(buf, 0x10)? {
        let tname = keys.get(&tag).map(String::as_str).unwrap_or("");
        let voff = node_values_offset(off, fcnt);
        if tname == "CAPSULE_ITEM_INFO" && fcnt >= 11 {
            let mut vals = [0u32; 11];
            for (i, slot) in vals.iter_mut().enumerate() {
                *slot = u32_le(buf, voff + i * 4)?;
            }
            items.insert(
                vals[0],
                CapsuleItem {
                    offset: off,
                    item_hash: vals[0],
                    kind: vals[1],
                    reward_id: vals[2],
                    weights: [vals[6], vals[7], vals[8], vals[9], vals[10]],
                },
            );
        } else if tname == "CAPSULE_RATE_INFO" && fcnt >= 2 {
            flush(&mut cur_meta, &mut cur_entries, &mut pools);
            cur_meta = Some((off, u32_le(buf, voff)?, u32_le(buf, voff + 4)?));
        } else if tname == "CAPSULE_RATE_INFO_DATA" && fcnt >= 4 && cur_meta.is_some() {
            cur_entries.push(RateEntry {
                capsule_hash: u32_le(buf, voff)?,
                weight: u32_le(buf, voff + 4)?,
                extra1: u32_le(buf, voff + 8)?,
                extra2: u32_le(buf, voff + 12)?,
            });
        }
    }
    flush(&mut cur_meta, &mut cur_entries, &mut pools);
    Ok((items, pools))
}

pub fn parse_machine_config(buf: &[u8]) -> Result<Vec<CapsuleMachine>, String> {
    let keys = read_key_table(buf)?;
    let mut machines = Vec::new();
    let mut cur_meta: Option<(usize, u32)> = None;
    let mut cur_coins: Vec<MachineCoin> = Vec::new();

    let flush = |meta: &mut Option<(usize, u32)>,
                 coins: &mut Vec<MachineCoin>,
                 out: &mut Vec<CapsuleMachine>| {
        if let Some((off, mid)) = meta.take() {
            out.push(CapsuleMachine {
                offset: off,
                machine_id: mid,
                coins: std::mem::take(coins),
            });
        }
    };

    for (off, tag, fcnt) in walk_nodes(buf, 0x10)? {
        let tname = keys.get(&tag).map(String::as_str).unwrap_or("");
        let voff = node_values_offset(off, fcnt);
        if tname == "CAPSULE_MACHINE_CONFIG_INFO" && fcnt >= 1 {
            flush(&mut cur_meta, &mut cur_coins, &mut machines);
            cur_meta = Some((off, u32_le(buf, voff)?));
        } else if tname == "CAPSULE_MACHINE_CONFIG_INFO_DATA" && fcnt >= 4 && cur_meta.is_some() {
            cur_coins.push(MachineCoin {
                offset: off,
                coin_item_id: u32_le(buf, voff)?,
                play_coins: u32_le(buf, voff + 4)?,
                pool_id: u32_le(buf, voff + 8)?,
                flags: u32_le(buf, voff + 12)?,
            });
        }
    }
    flush(&mut cur_meta, &mut cur_coins, &mut machines);
    Ok(machines)
}

fn load_noun_map(path: &Path) -> HashMap<u32, String> {
    let Ok(buf) = std::fs::read(path) else {
        return HashMap::new();
    };
    let (Ok(keys), Ok(strs), Ok(nodes)) = (
        read_key_table(&buf),
        read_string_table(&buf),
        walk_nodes(&buf, 0x10),
    ) else {
        return HashMap::new();
    };
    let mut out = HashMap::new();
    for (off, tag, fcnt) in nodes {
        if keys.get(&tag).map(String::as_str) == Some("NOUN_INFO") && fcnt >= 1 {
            let voff = node_values_offset(off, fcnt);
            let Ok(tid) = u32_le(&buf, voff) else {
                continue;
            };
            for (idx, ft) in node_field_types(&buf, off, fcnt).into_iter().enumerate() {
                if ft == 0 {
                    if let Ok(soff) = i32_le(&buf, voff + idx * 4) {
                        if let Some(s) = strs.get(&soff) {
                            out.insert(tid, s.clone());
                            break;
                        }
                    }
                }
            }
        }
    }
    out
}

pub fn build_name_resolver(extracted_dir: &Path) -> HashMap<u32, String> {
    let ctext = load_noun_map(&extracted_dir.join("chara_text_fr.cfg.bin"));
    let itext = load_noun_map(&extracted_dir.join("item_text_fr.cfg.bin"));
    let mut resolved = HashMap::new();

    let cb_path = extracted_dir.join("chara_base_0.04c.cfg.bin");
    let cp_path = extracted_dir.join("chara_param_0.03a.cfg.bin");
    if let (Ok(cb), Ok(cp)) = (std::fs::read(&cb_path), std::fs::read(&cp_path)) {
        if let (Ok(cbk), Ok(cbn), Ok(cpk), Ok(cpn)) = (
            read_key_table(&cb),
            walk_nodes(&cb, 0x10),
            read_key_table(&cp),
            walk_nodes(&cp, 0x10),
        ) {
            let mut base_names = HashMap::new();
            for (off, tag, fcnt) in cbn {
                if cbk.get(&tag).map(String::as_str) == Some("CHARA_BASE_YOKAI_INFO") && fcnt >= 1 {
                    let voff = node_values_offset(off, fcnt);
                    if let Ok(bid) = u32_le(&cb, voff) {
                        for i in 0..fcnt {
                            if let Ok(v) = u32_le(&cb, voff + i * 4) {
                                if let Some(nm) = ctext.get(&v) {
                                    base_names.insert(bid, nm.clone());
                                    break;
                                }
                            }
                        }
                    }
                }
            }
            for (off, tag, fcnt) in cpn {
                if cpk.get(&tag).map(String::as_str) == Some("CHARA_PARAM_INFO") && fcnt >= 2 {
                    let voff = node_values_offset(off, fcnt);
                    if let (Ok(pid), Ok(bid)) = (u32_le(&cp, voff), u32_le(&cp, voff + 4)) {
                        if let Some(nm) = base_names.get(&bid) {
                            resolved.insert(pid, nm.clone());
                        }
                    }
                }
            }
        }
    }

    if let Ok(ic) = std::fs::read(extracted_dir.join("item_config_0.04b.cfg.bin")) {
        if let (Ok(ick), Ok(icn)) = (read_key_table(&ic), walk_nodes(&ic, 0x10)) {
            for (off, tag, fcnt) in icn {
                let tn = ick.get(&tag).map(String::as_str).unwrap_or("");
                if matches!(
                    tn,
                    "ITEM_CONSUME"
                        | "ITEM_EQUIPMENT"
                        | "ITEM_IMPORTANT"
                        | "ITEM_CREATURE"
                        | "ITEM_SOUL"
                ) && fcnt >= 2
                {
                    let voff = node_values_offset(off, fcnt);
                    if let Ok(id) = u32_le(&ic, voff) {
                        for i in 1..fcnt {
                            if let Ok(v) = u32_le(&ic, voff + i * 4) {
                                if let Some(nm) = itext.get(&v) {
                                    resolved.insert(id, nm.clone());
                                    break;
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    resolved
}

pub fn run_cli(dir: &Path, machines_flag: bool, pool_arg: Option<&str>) -> i32 {
    let cap_buf = match std::fs::read(dir.join("capsule_config_0.03.cfg.bin")) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let mac_buf = match std::fs::read(dir.join("capsule_machine_config_0.03.cfg.bin")) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let (items, pools) = match parse_capsule_config(&cap_buf) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let machines = match parse_machine_config(&mac_buf) {
        Ok(m) => m,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let names = build_name_resolver(dir);

    if machines_flag {
        for (idx, m) in machines.iter().enumerate() {
            println!(
                "Machine #{idx} @0x{:03X} id=0x{:08X} ({} pièces)",
                m.offset,
                m.machine_id,
                m.coins.len()
            );
            for c in &m.coins {
                let label = names.get(&c.coin_item_id).cloned().unwrap_or_else(|| {
                    if c.coin_item_id == 0 {
                        format!("PlayCoins({})", c.play_coins)
                    } else {
                        format!("0x{:08X}", c.coin_item_id)
                    }
                });
                let (n_items, tot) = pools
                    .get(&c.pool_id)
                    .map_or((0, 0), |p| (p.entries.len(), p.total_weight()));
                println!(
                    "  {label:<26} -> pool 0x{:08X} ({n_items:>2} lots, somme poids={tot})",
                    c.pool_id
                );
            }
        }
        return 0;
    }

    if let Some(p_str) = pool_arg {
        let pid = match crate::yw_save::parse_u32_auto(p_str) {
            Ok(v) => v,
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 2;
            }
        };
        let Some(pool) = pools.get(&pid) else {
            eprintln!("pool 0x{pid:08X} introuvable");
            return 1;
        };
        let tot = pool.total_weight().max(1);
        println!(
            "Pool 0x{pid:08X} @0x{:05X} ({} lots, somme={}):",
            pool.offset,
            pool.entries.len(),
            pool.total_weight()
        );
        for e in &pool.entries {
            let rname = if let Some(ci) = items.get(&e.capsule_hash) {
                names
                    .get(&ci.reward_id)
                    .cloned()
                    .unwrap_or_else(|| format!("0x{:08X}", ci.reward_id))
            } else {
                format!("0x{:08X}", e.capsule_hash)
            };
            let pct = 100.0 * (e.weight as f64) / (tot as f64);
            println!("  {pct:6.2}% (poids {:>3})  {rname}", e.weight);
        }
        return 0;
    }

    println!(
        "{} machines, {} lots CAPSULE_ITEM_INFO, {} tables CAPSULE_RATE_INFO",
        machines.len(),
        items.len(),
        pools.len()
    );
    0
}
