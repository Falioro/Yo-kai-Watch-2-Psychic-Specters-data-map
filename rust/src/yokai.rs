//! Full Yo-kai datasheet inspector for Yo-kai Watch 2.
//!
//! Mirrors `tools/yokai.py`.

use std::collections::HashMap;
use std::path::Path;

use crate::cfgbin;

pub const RANKS: [&str; 6] = ["E", "D", "C", "B", "A", "S"];
pub const ELEM_NAMES: [&str; 6] = ["Feu", "Glace", "Terre", "Foudre", "Eau", "Vent"];

pub fn tribe_name(id: i32) -> &'static str {
    match id {
        0 => "Boss/PNJ",
        1 => "Vaillants",
        2 => "Mystérieux",
        3 => "Costauds",
        4 => "Mignons",
        5 => "Bienveillants",
        6 => "Sombres",
        7 => "Sinistres",
        8 => "Insaisissables",
        9 => "Perfides",
        _ => "?",
    }
}

pub fn befriend_pct(class: i32) -> &'static str {
    match class {
        0 => "0 % (non recrutable)",
        1 => "12,5 % (1/8)",
        2 => "6,25 % (1/16)",
        3 => "3,13 % (1/32)",
        4 => "1,56 % (1/64)",
        5 => "0,78 % (1/128)",
        6 => "0,39 % (1/256)",
        7 => "0,20 % (1/512)",
        8 => "0,10 % (1/1024)",
        _ => "?",
    }
}

#[derive(Debug, Clone)]
pub struct YokaiBase {
    pub offset: usize,
    pub base_id: u32,
    pub name_id: u32,
    pub rank: i32,
    pub is_rare: bool,
    pub is_legend: bool,
    pub fav_food: i32,
    pub hate_food: i32,
    pub tribe_id: i32,
}

#[derive(Debug, Clone)]
pub struct YokaiParam {
    pub offset: usize,
    pub param_id: u32,
    pub base_id: u32,
    pub stats_lv1: [i32; 5],
    pub stats_lv99: [i32; 5],
    pub cmd_ids: [u32; 5],
    pub weights: [i32; 4],
    pub loaf_rate: i32,
    pub elem_res: [f32; 6],
    pub ability_id: u32,
    pub base_money: i32,
    pub base_exp: i32,
    pub drop1: (u32, i32),
    pub drop2: (u32, i32),
    pub exp_curve: i32,
    pub befriend_class: i32,
    pub evolve_index: i32,
}

pub fn load_text_map(path: &Path) -> HashMap<u32, String> {
    let Ok(buf) = std::fs::read(path) else {
        return HashMap::new();
    };
    let (Ok(keys), Ok(strs), Ok(nodes)) = (
        cfgbin::read_key_table(&buf),
        cfgbin::read_string_table(&buf),
        cfgbin::walk_nodes(&buf, 0x10),
    ) else {
        return HashMap::new();
    };
    let mut out = HashMap::new();
    for (off, crc, nf) in nodes {
        let tag = keys.get(&crc).map(String::as_str).unwrap_or("");
        if tag == "NOUN_INFO" && nf >= 6 {
            if let Ok(v) = cfgbin::node_values(&buf, off, nf, Some(&strs)) {
                out.insert(v[0].as_u32(), v[5].as_str().to_string());
            }
        } else if tag == "TEXT_INFO" && nf >= 3 {
            if let Ok(v) = cfgbin::node_values(&buf, off, nf, Some(&strs)) {
                out.entry(v[0].as_u32())
                    .or_insert_with(|| v[2].as_str().to_string());
            }
        }
    }
    out
}

pub fn parse_chara_base(buf: &[u8]) -> Result<HashMap<u32, YokaiBase>, String> {
    let keys = cfgbin::read_key_table(buf)?;
    let strs = cfgbin::read_string_table(buf)?;
    let mut out = HashMap::new();
    for (off, crc, nf) in cfgbin::walk_nodes(buf, 0x10)? {
        if keys.get(&crc).map(String::as_str) == Some("CHARA_BASE_YOKAI_INFO") && nf >= 25 {
            let v = cfgbin::node_values(buf, off, nf, Some(&strs))?;
            let bid = v[0].as_u32();
            out.insert(
                bid,
                YokaiBase {
                    offset: off,
                    base_id: bid,
                    name_id: v[4].as_u32(),
                    rank: v[14].as_i64() as i32,
                    is_rare: v[15].as_i64() != 0,
                    is_legend: v[16].as_i64() != 0,
                    fav_food: v[17].as_i64() as i32,
                    hate_food: v[18].as_i64() as i32,
                    tribe_id: v[24].as_i64() as i32,
                },
            );
        }
    }
    Ok(out)
}

pub type CharaParams = (Vec<YokaiParam>, Vec<(i32, u32)>);

pub fn parse_chara_param(buf: &[u8]) -> Result<CharaParams, String> {
    let keys = cfgbin::read_key_table(buf)?;
    let strs = cfgbin::read_string_table(buf)?;
    let mut params = Vec::new();
    let mut evolves = Vec::new();
    for (off, crc, nf) in cfgbin::walk_nodes(buf, 0x10)? {
        let tag = keys.get(&crc).map(String::as_str).unwrap_or("");
        if tag == "CHARA_PARAM_INFO" && nf >= 49 {
            let v = cfgbin::node_values(buf, off, nf, Some(&strs))?;
            params.push(YokaiParam {
                offset: off,
                param_id: v[0].as_u32(),
                base_id: v[1].as_u32(),
                stats_lv1: [
                    v[2].as_i64() as i32,
                    v[3].as_i64() as i32,
                    v[4].as_i64() as i32,
                    v[5].as_i64() as i32,
                    v[6].as_i64() as i32,
                ],
                stats_lv99: [
                    v[7].as_i64() as i32,
                    v[8].as_i64() as i32,
                    v[9].as_i64() as i32,
                    v[10].as_i64() as i32,
                    v[11].as_i64() as i32,
                ],
                cmd_ids: [
                    v[13].as_u32(),
                    v[15].as_u32(),
                    v[17].as_u32(),
                    v[19].as_u32(),
                    v[28].as_u32(),
                ],
                weights: [
                    v[14].as_i64() as i32,
                    v[16].as_i64() as i32,
                    v[18].as_i64() as i32,
                    v[20].as_i64() as i32,
                ],
                loaf_rate: v[21].as_i64() as i32,
                elem_res: [
                    v[22].as_f32(),
                    v[23].as_f32(),
                    v[24].as_f32(),
                    v[25].as_f32(),
                    v[26].as_f32(),
                    v[27].as_f32(),
                ],
                ability_id: v[30].as_u32(),
                base_money: v[33].as_i64() as i32,
                base_exp: v[34].as_i64() as i32,
                drop1: (v[36].as_u32(), v[37].as_i64() as i32),
                drop2: (v[38].as_u32(), v[39].as_i64() as i32),
                exp_curve: v[40].as_i64() as i32,
                befriend_class: v[42].as_i64() as i32,
                evolve_index: v[48].as_i64() as i32,
            });
        } else if tag == "CHARA_EVOLVE_INFO" && nf >= 2 {
            let v = cfgbin::node_values(buf, off, nf, Some(&strs))?;
            evolves.push((v[0].as_i64() as i32, v[1].as_u32()));
        }
    }
    Ok((params, evolves))
}

pub fn parse_commands(
    cmd_buf: &[u8],
    skill_buf: &[u8],
) -> Result<HashMap<u32, (u32, i32, i32)>, String> {
    let sk_k = cfgbin::read_key_table(skill_buf)?;
    let sk_s = cfgbin::read_string_table(skill_buf)?;
    let mut skill_powers = Vec::new();
    for (off, crc, nf) in cfgbin::walk_nodes(skill_buf, 0x10)? {
        if sk_k.get(&crc).map(String::as_str) == Some("SKILL_CONFIG_INFO") && nf >= 6 {
            let v = cfgbin::node_values(skill_buf, off, nf, Some(&sk_s))?;
            skill_powers.push(v[5].as_i64() as i32);
        }
    }
    let ck = cfgbin::read_key_table(cmd_buf)?;
    let cs = cfgbin::read_string_table(cmd_buf)?;
    let mut out = HashMap::new();
    for (off, crc, nf) in cfgbin::walk_nodes(cmd_buf, 0x10)? {
        if ck.get(&crc).map(String::as_str) == Some("BATTLE_COMMAND_INFO") && nf >= 16 {
            let v = cfgbin::node_values(cmd_buf, off, nf, Some(&cs))?;
            let cid = v[0].as_u32();
            let sidx = v[15].as_i64() as isize;
            let pwr = if sidx >= 0 && (sidx as usize) < skill_powers.len() {
                skill_powers[sidx as usize]
            } else {
                0
            };
            out.insert(cid, (v[1].as_u32(), v[5].as_i64() as i32, pwr));
        }
    }
    Ok(out)
}

pub fn run_cli(dir: &Path, name: Option<&str>, tribe: Option<i32>, evolutions: bool) -> i32 {
    if !dir.is_dir() {
        eprintln!("Erreur : dossier introuvable : {}", dir.display());
        return 1;
    }
    let (Ok(cb), Ok(cp)) = (
        std::fs::read(dir.join("chara_base_0.04c.cfg.bin")),
        std::fs::read(dir.join("chara_param_0.03a.cfg.bin")),
    ) else {
        eprintln!("Erreur : fichier requis introuvable dans {}", dir.display());
        return 1;
    };
    let (Ok(bases), Ok((params, evolves))) = (parse_chara_base(&cb), parse_chara_param(&cp)) else {
        eprintln!("Erreur : parsing chara_base/chara_param échoué");
        return 1;
    };

    let chara_names = load_text_map(&dir.join("chara_text_fr.cfg.bin"));
    let skill_names = load_text_map(&dir.join("skill_text_fr.cfg.bin"));
    let ability_names = load_text_map(&dir.join("chara_ability_text_fr.cfg.bin"));
    let item_names = load_text_map(&dir.join("item_text_fr.cfg.bin"));

    let cmds = match (
        std::fs::read(dir.join("battle_command_0.04d.cfg.bin")),
        std::fs::read(dir.join("skill_config_0.03p.cfg.bin")),
    ) {
        (Ok(c), Ok(s)) => parse_commands(&c, &s).unwrap_or_default(),
        _ => HashMap::new(),
    };

    let param_by_id: HashMap<u32, &YokaiParam> = params.iter().map(|p| (p.param_id, p)).collect();

    if evolutions {
        println!("Évolutions par niveau ({}) :", evolves.len());
        for p in &params {
            if p.evolve_index >= 0 && (p.evolve_index as usize) < evolves.len() {
                let (lv, target_pid) = evolves[p.evolve_index as usize];
                let src_nm = bases
                    .get(&p.base_id)
                    .and_then(|b| chara_names.get(&b.name_id))
                    .cloned()
                    .unwrap_or_else(|| format!("0x{:08X}", p.param_id));
                let dst_nm = param_by_id
                    .get(&target_pid)
                    .and_then(|dp| bases.get(&dp.base_id))
                    .and_then(|db| chara_names.get(&db.name_id))
                    .cloned()
                    .unwrap_or_else(|| format!("0x{target_pid:08X}"));
                println!("  {src_nm:<20} --(Nv.{lv:2})--> {dst_nm}");
            }
        }
        return 0;
    }

    if let Some(tr_id) = tribe {
        let matched: Vec<&YokaiBase> = bases.values().filter(|b| b.tribe_id == tr_id).collect();
        println!(
            "Tribu {tr_id} ({}) : {} Yo-kai",
            tribe_name(tr_id),
            matched.len()
        );
        for b in matched {
            let nm = chara_names
                .get(&b.name_id)
                .cloned()
                .unwrap_or_else(|| format!("0x{:08X}", b.base_id));
            let rk = if b.rank >= 0 && (b.rank as usize) < RANKS.len() {
                RANKS[b.rank as usize]
            } else {
                "?"
            };
            println!("  @0x{:05X}  [{rk}] {nm}", b.offset);
        }
        return 0;
    }

    let needle = name.map(str::to_lowercase);
    let mut shown = 0usize;
    for p in &params {
        let Some(b) = bases.get(&p.base_id) else {
            continue;
        };
        let nm = chara_names
            .get(&b.name_id)
            .cloned()
            .unwrap_or_else(|| format!("0x{:08X}", b.base_id));
        if let Some(n) = &needle {
            if !nm.to_lowercase().contains(n) {
                continue;
            }
        }
        let rk = if b.rank >= 0 && (b.rank as usize) < RANKS.len() {
            RANKS[b.rank as usize]
        } else {
            "?"
        };
        println!(
            "=== {nm} [Rang {rk}, {}] (@0x{:05X}) ===",
            tribe_name(b.tribe_id),
            p.offset
        );
        println!(
            "  Stats Lv.1  : PV={} FOR={} ESP={} DÉF={} VIT={}",
            p.stats_lv1[0], p.stats_lv1[1], p.stats_lv1[2], p.stats_lv1[3], p.stats_lv1[4]
        );
        println!(
            "  Stats Lv.99 : PV={} FOR={} ESP={} DÉF={} VIT={}",
            p.stats_lv99[0], p.stats_lv99[1], p.stats_lv99[2], p.stats_lv99[3], p.stats_lv99[4]
        );
        let res_s = (0..6)
            .map(|i| format!("{}=×{:.1}", ELEM_NAMES[i], p.elem_res[i]))
            .collect::<Vec<_>>()
            .join(", ");
        println!("  Résistances : {res_s}");
        println!(
            "  Poids IA    : Att={} Tech={} Env={} Garde={} (flemme={})",
            p.weights[0], p.weights[1], p.weights[2], p.weights[3], p.loaf_rate
        );
        for (lbl, cid) in [
            ("Attaque", p.cmd_ids[0]),
            ("Technique", p.cmd_ids[1]),
            ("Envoûtement", p.cmd_ids[2]),
            ("Âmultime", p.cmd_ids[4]),
        ] {
            if let Some(&(nid, hits, pwr)) = cmds.get(&cid) {
                let snm = skill_names
                    .get(&nid)
                    .cloned()
                    .unwrap_or_else(|| format!("0x{cid:08X}"));
                println!("  {lbl:<11} : {snm} ({hits} coup(s), puiss={pwr})");
            }
        }
        let ab = ability_names
            .get(&p.ability_id)
            .cloned()
            .unwrap_or_else(|| format!("0x{:08X}", p.ability_id));
        println!("  Talent      : {ab}");
        println!(
            "  Amitié      : classe {} -> {} | Nourriture aimée={}, détestée={}",
            p.befriend_class,
            befriend_pct(p.befriend_class),
            b.fav_food,
            b.hate_food
        );
        let d1 = item_names
            .get(&p.drop1.0)
            .cloned()
            .unwrap_or_else(|| format!("0x{:08X}", p.drop1.0));
        let d2 = item_names
            .get(&p.drop2.0)
            .cloned()
            .unwrap_or_else(|| format!("0x{:08X}", p.drop2.0));
        println!(
            "  Drops / EXP : {d1} ({} %), {d2} ({} %) | Base EXP={}, Argent={}, Courbe={}",
            p.drop1.1, p.drop2.1, p.base_exp, p.base_money, p.exp_curve
        );
        shown += 1;
        if shown >= 5 && needle.is_none() {
            break;
        }
    }
    0
}
