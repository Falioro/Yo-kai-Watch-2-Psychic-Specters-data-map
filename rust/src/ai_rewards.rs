//! Exact battle EXP/Money formulas (`0x0055CA74`, `0x0055CEEC`) and AI rules (`battle_ai_0.01`).
//!
//! Mirrors `tools/ai_rewards.py`.

use std::path::Path;

use crate::cfgbin;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct GambitRule {
    pub offset: usize,
    pub condition_crc: u32,
    pub atk_mult: i32,
    pub tech_mult: i32,
    pub insp_mult: i32,
    pub guard_mult: i32,
    pub flag: i32,
}

pub fn calc_battle_exp(base_exp: i32, level: i32, fixed_flag: bool) -> i32 {
    if fixed_flag || base_exp > 100 {
        return base_exp;
    }
    let lv = level as f64;
    let b = base_exp as f64;
    if base_exp > 80 {
        (lv * lv * b / 10.0 + b / 10.0 + lv) as i32
    } else {
        (lv * lv * b / 500.0 + b / 20.0 + lv) as i32
    }
}

pub fn calc_battle_money(base_money: i32, level: i32, fixed_flag: bool) -> i32 {
    if fixed_flag || base_money > 100 {
        return base_money;
    }
    let lv = level as f64;
    let b = base_money as f64;
    if base_money > 80 {
        (lv * lv * b / 10.0 + b / 10.0 + lv) as i32
    } else {
        (lv * lv * b / 1000.0 + b / 1.5 + lv) as i32
    }
}

pub fn parse_battle_ai(buf: &[u8]) -> Result<(usize, Vec<GambitRule>), String> {
    let keys = cfgbin::read_key_table(buf)?;
    let strs = cfgbin::read_string_table(buf)?;
    let mut profiles = 0usize;
    let mut rules = Vec::new();
    for (off, crc, nf) in cfgbin::walk_nodes(buf, 0x10)? {
        let tag = keys.get(&crc).map(String::as_str).unwrap_or("");
        if tag == "BTL_AI_GAMBIT_INFO" {
            profiles += 1;
        } else if tag == "BTL_AI_GAMBIT_DATA" && nf >= 6 {
            let v = cfgbin::node_values(buf, off, nf, Some(&strs))?;
            rules.push(GambitRule {
                offset: off,
                condition_crc: v[0].as_u32(),
                atk_mult: v[1].as_i64() as i32,
                tech_mult: v[2].as_i64() as i32,
                insp_mult: v[3].as_i64() as i32,
                guard_mult: v[4].as_i64() as i32,
                flag: v[5].as_i64() as i32,
            });
        }
    }
    Ok((profiles, rules))
}

pub fn run_cli(
    dir: Option<&Path>,
    base_exp: Option<i32>,
    base_money: Option<i32>,
    level: i32,
) -> i32 {
    if let Some(be) = base_exp {
        println!(
            "EXP (B={be}, Lv={level}) = {}",
            calc_battle_exp(be, level, false)
        );
    }
    if let Some(bm) = base_money {
        println!(
            "Argent (B={bm}, Lv={level}) = {}",
            calc_battle_money(bm, level, false)
        );
    }
    if let Some(d) = dir {
        let p = d.join("battle_ai_0.01.cfg.bin");
        let Ok(buf) = std::fs::read(&p) else {
            eprintln!("Erreur : {} introuvable", p.display());
            return 1;
        };
        let (profiles, rules) = match parse_battle_ai(&buf) {
            Ok(v) => v,
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 1;
            }
        };
        println!(
            "battle_ai_0.01.cfg.bin : {profiles} profils BTL_AI_GAMBIT_INFO, {} règles BTL_AI_GAMBIT_DATA",
            rules.len()
        );
        for r in rules.iter().take(10) {
            println!(
                "  @0x{:04X} cond=0x{:08X}  Att=×{:.2} Tech=×{:.2} Env=×{:.2} Garde=×{:.2}",
                r.offset,
                r.condition_crc,
                r.atk_mult as f64 / 100.0,
                r.tech_mult as f64 / 100.0,
                r.insp_mult as f64 / 100.0,
                r.guard_mult as f64 / 100.0
            );
        }
    }
    0
}
