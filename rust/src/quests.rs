//! Quest config (`quest_config_0.06b.cfg.bin`) and text (`quest_text_fr.cfg.bin`) reader.
//!
//! Mirrors `tools/quests.py`.

use std::collections::HashMap;
use std::path::Path;

use crate::cfgbin::{
    i32_le, node_values_offset, read_key_table, read_string_table, u32_le, walk_nodes,
};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct QuestRecord {
    pub offset: usize,
    pub quest_id: u32,
    pub category: u32,
    pub quest_num: u32,
    pub title_hash: u32,
    pub phase_start: u32,
    pub phase_count: u32,
}

pub fn parse_quests(buf: &[u8]) -> Result<(Vec<QuestRecord>, usize, usize), String> {
    let keys = read_key_table(buf)?;
    let mut quests = Vec::new();
    let mut phases = 0usize;
    let mut rewards = 0usize;
    for (off, tag, fcnt) in walk_nodes(buf, 0x10)? {
        let tname = keys.get(&tag).map(String::as_str).unwrap_or("");
        if tname == "QUEST_CONFIG" && fcnt >= 17 {
            let voff = node_values_offset(off, fcnt);
            quests.push(QuestRecord {
                offset: off,
                quest_id: u32_le(buf, voff)?,
                category: u32_le(buf, voff + 4)?,
                quest_num: u32_le(buf, voff + 8)?,
                title_hash: u32_le(buf, voff + 20)?,
                phase_start: u32_le(buf, voff + 24)?,
                phase_count: u32_le(buf, voff + 28)?,
            });
        } else if tname == "QUEST_PHASE" {
            phases += 1;
        } else if tname == "QUEST_RSLT_ITEM" {
            rewards += 1;
        }
    }
    Ok((quests, phases, rewards))
}

pub fn parse_quest_texts(buf: &[u8]) -> Result<Vec<(u32, String)>, String> {
    let keys = read_key_table(buf)?;
    let strs = read_string_table(buf)?;
    let mut seen = HashMap::new();
    let mut out = Vec::new();
    for (off, tag, fcnt) in walk_nodes(buf, 0x10)? {
        if keys.get(&tag).map(String::as_str) == Some("TEXT_INFO") && fcnt >= 3 {
            let voff = node_values_offset(off, fcnt);
            let tid = u32_le(buf, voff)?;
            let soff = i32_le(buf, voff + 8)?;
            if let Some(txt) = strs.get(&soff) {
                if seen.insert(tid, ()).is_none() {
                    out.push((tid, txt.clone()));
                }
            }
        }
    }
    Ok(out)
}

pub fn run_cli(dir: &Path, grep: Option<&str>) -> i32 {
    let qbuf = match std::fs::read(dir.join("quest_config_0.06b.cfg.bin")) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let (quests, phases, rewards) = match parse_quests(&qbuf) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let texts = std::fs::read(dir.join("quest_text_fr.cfg.bin"))
        .ok()
        .and_then(|b| parse_quest_texts(&b).ok())
        .unwrap_or_default();

    println!(
        "Quêtes : {} QUEST_CONFIG, {phases} QUEST_PHASE, {rewards} QUEST_RSLT_ITEM, {} TEXT_INFO",
        quests.len(),
        texts.len()
    );
    if let Some(pat) = grep {
        let needle = pat.to_lowercase();
        for (tid, txt) in texts {
            if txt.to_lowercase().contains(&needle) {
                println!("  0x{tid:08X}  {txt}");
            }
        }
    } else {
        for q in quests.iter().take(10) {
            println!(
                "  @0x{:04X}  id=0x{:08X}  cat={}  num={:>3}  phases={:>2} (début {})",
                q.offset, q.quest_id, q.category, q.quest_num, q.phase_count, q.phase_start
            );
        }
    }
    0
}
