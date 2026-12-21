//! Yo-kai Spots (`yokaispot_common_0.03c`) and `XPCK` (`.pck`) map archive reader.
//!
//! Mirrors `tools/encounters.py`.

use std::collections::HashMap;
use std::path::Path;

use crate::arc0::{read_arc0_index, read_entry};
use crate::cfgbin;
use crate::l5cc;

pub const XPCK_MAGIC: &[u8; 4] = b"XPCK";

pub fn list_xpck_names(buf: &[u8]) -> Result<Vec<String>, String> {
    if buf.len() < 0x14 || &buf[0..4] != XPCK_MAGIC {
        return Err(format!(
            "magic XPCK invalide : {:?}",
            String::from_utf8_lossy(&buf[..buf.len().min(4)])
        ));
    }
    let fn_off_w = u16::from_le_bytes(buf[8..10].try_into().unwrap()) as usize;
    let data_off_w = u16::from_le_bytes(buf[10..12].try_into().unwrap()) as usize;
    let fn_off = fn_off_w << 2;
    let data_off = data_off_w << 2;
    if fn_off >= buf.len() || data_off > buf.len() || fn_off >= data_off {
        return Err("offsets XPCK hors bornes".to_string());
    }
    let names_blob = l5cc::decompress_l5(&buf[fn_off..data_off])?;
    Ok(names_blob
        .split(|&b| b == 0)
        .filter(|part| !part.is_empty())
        .map(|part| String::from_utf8_lossy(part).into_owned())
        .collect())
}

pub fn count_yokai_spots(buf: &[u8]) -> Result<HashMap<&'static str, usize>, String> {
    let keys = cfgbin::read_key_table(buf)?;
    let mut counts = HashMap::from([
        ("YS_DATA", 0usize),
        ("YS_YOKAI", 0usize),
        ("YS_NPC", 0usize),
    ]);
    for (_, crc, _) in cfgbin::walk_nodes(buf, 0x10)? {
        if let Some(tag) = keys.get(&crc) {
            if let Some(c) = counts.get_mut(tag.as_str()) {
                *c += 1;
            }
        }
    }
    Ok(counts)
}

pub fn run_cli(
    dir: Option<&Path>,
    spots: bool,
    archive: Option<&Path>,
    map_id: Option<&str>,
) -> i32 {
    if spots || (dir.is_some() && map_id.is_none()) {
        let Some(d) = dir else {
            eprintln!("Erreur : --dir est requis avec --spots");
            return 2;
        };
        let p = d.join("yokaispot_common_0.03c.cfg.bin");
        let Ok(buf) = std::fs::read(&p) else {
            eprintln!("Erreur : {} introuvable", p.display());
            return 1;
        };
        let c = match count_yokai_spots(&buf) {
            Ok(m) => m,
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 1;
            }
        };
        println!(
            "yokaispot_common_0.03c.cfg.bin : {} YS_DATA, {} YS_YOKAI, {} YS_NPC",
            c["YS_DATA"], c["YS_YOKAI"], c["YS_NPC"]
        );
    }

    if let Some(mid) = map_id {
        let Some(arc) = archive else {
            eprintln!("Erreur : --archive est requis avec --map");
            return 2;
        };
        let idx = match read_arc0_index(arc, true) {
            Ok(i) => i,
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 1;
            }
        };
        let key = format!("data/res/map/{mid}/{mid}.pck");
        let Some(entry) = idx.get(&key) else {
            eprintln!("Erreur : {key} introuvable dans {}", arc.display());
            return 1;
        };
        let raw = match read_entry(arc, entry) {
            Ok(b) => b,
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 1;
            }
        };
        let names = match list_xpck_names(&raw) {
            Ok(n) => n,
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 1;
            }
        };
        println!("{key} ({} o, {} fichiers XPCK) :", raw.len(), names.len());
        for n in names {
            println!("  {n}");
        }
    }
    0
}
