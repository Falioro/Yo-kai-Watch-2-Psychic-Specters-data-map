//! Side-activities analyzer (Gym, Lottery, Scratch, Trains, Wanted, Trophy, QR, Password).
//!
//! Mirrors `tools/activities.py`.

use std::collections::HashMap;
use std::path::Path;

use crate::cfgbin;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct GymEntry {
    pub name: String,
    pub cost_gp: i32,
    pub reward_gp: i32,
    pub offset: usize,
}

pub const ACTIVITY_FILES: [(&str, &str, &[&str]); 8] = [
    (
        "Gym / Club de Sport",
        "gym_config_0.03d.cfg.bin",
        &[
            "GYM_BOSS_SINGLE_INFO",
            "GYM_BOSS_RUSH_INFO",
            "GYM_TOURNAMENT_INFO",
            "GYM_TRAINING_COURSE_INFO",
        ],
    ),
    (
        "Loterie",
        "lottery_config_0.02.cfg.bin",
        &[
            "LOTTERY_INFO",
            "LOTTERY_INFO_RANK",
            "LOTTERY_INFO_RANK_PRIZE",
        ],
    ),
    (
        "Tickets à gratter",
        "scratch_config_0.03.cfg.bin",
        &[
            "SCRATCH_INFO",
            "SCRATCH_RATE_DATA",
            "SCRATCH_INFO_RANK_PRIZE",
        ],
    ),
    (
        "Trains",
        "train_config_0.03c.cfg.bin",
        &["TRAIN_STATION", "TRAIN_DATA", "TRAIN_EVENT_DATA"],
    ),
    (
        "Yo-kai Criminels (EU)",
        "wanted_config_EU_0.03a.cfg.bin",
        &["WANTED_INFO", "WANTED_BONUS_ITEM", "WANTED_MAP_ACT"],
    ),
    ("Trophées", "trophy_config_0.03g.cfg.bin", &["TROPHY_INFO"]),
    (
        "QR Codes",
        "qr_config_0.04b.cfg.bin",
        &["QR2_INFO", "QR1_INFO"],
    ),
    (
        "Mots de passe",
        "password_config_0.01b.cfg.bin",
        &["PASSWORD_INFO"],
    ),
];

pub fn count_tags(buf: &[u8]) -> Result<HashMap<String, usize>, String> {
    let keys = cfgbin::read_key_table(buf)?;
    let mut counts = HashMap::new();
    for (_, crc, _) in cfgbin::walk_nodes(buf, 0x10)? {
        let tag = keys
            .get(&crc)
            .cloned()
            .unwrap_or_else(|| format!("0x{crc:08X}"));
        *counts.entry(tag).or_insert(0) += 1;
    }
    Ok(counts)
}

pub fn parse_gym(buf: &[u8]) -> Result<(Vec<GymEntry>, Vec<GymEntry>), String> {
    let keys = cfgbin::read_key_table(buf)?;
    let strs = cfgbin::read_string_table(buf)?;
    let mut rushes = Vec::new();
    let mut tournaments = Vec::new();
    for (off, crc, nf) in cfgbin::walk_nodes(buf, 0x10)? {
        let tag = keys.get(&crc).map(String::as_str).unwrap_or("");
        if tag == "GYM_BOSS_RUSH_INFO" && nf >= 5 {
            let v = cfgbin::node_values(buf, off, nf, Some(&strs))?;
            rushes.push(GymEntry {
                name: v[1].as_str().to_string(),
                cost_gp: v[3].as_i64() as i32,
                reward_gp: v[4].as_i64() as i32,
                offset: off,
            });
        } else if tag == "GYM_TOURNAMENT_INFO" && nf >= 6 {
            let v = cfgbin::node_values(buf, off, nf, Some(&strs))?;
            tournaments.push(GymEntry {
                name: v[2].as_str().to_string(),
                cost_gp: v[4].as_i64() as i32,
                reward_gp: v[5].as_i64() as i32,
                offset: off,
            });
        }
    }
    Ok((rushes, tournaments))
}

pub fn run_cli(dir: &Path, summary: bool, gym: bool) -> i32 {
    let do_summary = summary || !gym;
    if do_summary {
        for (label, fname, tags) in ACTIVITY_FILES {
            let path = dir.join(fname);
            let Ok(buf) = std::fs::read(&path) else {
                println!("[absent] {label} ({fname})");
                continue;
            };
            let counts = match count_tags(&buf) {
                Ok(c) => c,
                Err(e) => {
                    eprintln!("Erreur : {e}");
                    return 1;
                }
            };
            let parts = tags
                .iter()
                .map(|t| format!("{t}={}", counts.get(*t).copied().unwrap_or(0)))
                .collect::<Vec<_>>()
                .join(", ");
            println!("{label:<24} ({fname}): {parts}");
        }
    }
    if gym {
        let gpath = dir.join("gym_config_0.03d.cfg.bin");
        let Ok(buf) = std::fs::read(&gpath) else {
            eprintln!("Erreur : {} introuvable", gpath.display());
            return 1;
        };
        let (rushes, tournaments) = match parse_gym(&buf) {
            Ok(v) => v,
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 1;
            }
        };
        println!("\nBoss Rush ({}) :", rushes.len());
        for r in rushes {
            println!(
                "  @0x{:04X}  {:<12}  coût={:>3} GP  récompense={:>5} GP",
                r.offset, r.name, r.cost_gp, r.reward_gp
            );
        }
        println!("\nTournois ({}) :", tournaments.len());
        for t in tournaments {
            println!(
                "  @0x{:04X}  {:<14}  coût={:>3} GP  récompense={:>5} GP",
                t.offset, t.name, t.cost_gp, t.reward_gp
            );
        }
    }
    0
}
