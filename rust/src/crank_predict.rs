//! Exact Crank-a-kai draw predictor for Yo-kai Watch 2 (`FUN_0040b81c`).
//!
//! Mirrors `tools/crank_predict.py`.

use std::collections::HashMap;
use std::path::Path;

use crate::capsule::{build_name_resolver, parse_capsule_config, CapsuleItem, RatePool};
use crate::rng::Xorshift128;
use crate::yw_save::parse_u32_auto;

pub const CAPSULE_COLORS: [&str; 5] = ["Grise", "Bleue", "Rouge", "Dorée", "Noire"];

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CrankDraw {
    pub step: usize,
    pub roll: u32,
    pub total_weight: u32,
    pub capsule_hash: u32,
    pub reward_id: u32,
    pub color_index: isize,
    pub state_before: [u32; 4],
    pub state_after: [u32; 4],
}

pub fn slot_for_pool(pool: &RatePool) -> usize {
    if pool.pool_index < 1 {
        0x3C
    } else {
        (pool.pool_index - 1) as usize
    }
}

fn pick_color(weights: [u32; 5], w_val: u32) -> isize {
    let tot: u32 = weights.iter().sum();
    if tot == 0 {
        return -1;
    }
    let roll = (w_val % tot) + 1;
    let mut cumul = 0u32;
    for (idx, weight) in weights.into_iter().enumerate() {
        cumul += weight;
        if weight > 0 && roll <= cumul {
            return idx as isize;
        }
    }
    -1
}

pub fn predict_pool(
    pool: &RatePool,
    items: &HashMap<u32, CapsuleItem>,
    state: [u32; 4],
    count: usize,
) -> Vec<CrankDraw> {
    let mut rng = Xorshift128::new(state[0], state[1], state[2], state[3]);
    let tot = pool.total_weight();
    if tot == 0 || pool.entries.is_empty() {
        return Vec::new();
    }
    let mut draws = Vec::with_capacity(count);
    for step in 1..=count {
        let before = rng.state;
        let roll = (rng.state[3] % tot) + 1;
        let mut chosen_hash = pool.entries.last().unwrap().capsule_hash;
        let mut cumul = 0u32;
        for entry in &pool.entries {
            cumul += entry.weight;
            if entry.weight > 0 && roll <= cumul {
                chosen_hash = entry.capsule_hash;
                break;
            }
        }
        rng.next_u32();
        let after = rng.state;
        let (reward_id, color_index) = match items.get(&chosen_hash) {
            Some(item) => (item.reward_id, pick_color(item.weights, rng.state[3])),
            None => (chosen_hash, -1),
        };
        draws.push(CrankDraw {
            step,
            roll,
            total_weight: tot,
            capsule_hash: chosen_hash,
            reward_id,
            color_index,
            state_before: before,
            state_after: after,
        });
    }
    draws
}

pub fn run_cli(dir: &Path, pool_arg: &str, state_args: &[String], count: usize) -> i32 {
    if state_args.len() != 4 {
        eprintln!("Erreur : --state attend 4 mots u32");
        return 2;
    }
    let buf = match std::fs::read(dir.join("capsule_config_0.03.cfg.bin")) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let (items, pools) = match parse_capsule_config(&buf) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let names = build_name_resolver(dir);
    let pid = match parse_u32_auto(pool_arg) {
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
    let mut st = [0u32; 4];
    for (i, s) in state_args.iter().enumerate() {
        st[i] = match parse_u32_auto(s) {
            Ok(v) => v,
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 2;
            }
        };
    }
    let draws = predict_pool(pool, &items, st, count);
    println!(
        "Pool 0x{pid:08X} (slot sauvegarde {}, somme={}) :",
        slot_for_pool(pool),
        pool.total_weight()
    );
    for d in draws {
        let rname = names
            .get(&d.reward_id)
            .cloned()
            .unwrap_or_else(|| format!("0x{:08X}", d.reward_id));
        let col = if d.color_index >= 0 && (d.color_index as usize) < CAPSULE_COLORS.len() {
            CAPSULE_COLORS[d.color_index as usize]
        } else {
            "-"
        };
        println!(
            "  #{:>2}  roll={:>3}/{}  [{col:<6}]  {rname}",
            d.step, d.roll, d.total_weight
        );
    }
    0
}
