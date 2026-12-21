//! Items (`item_config_0.04b`), fusions (`combine_config`), and shops (`shop_shp*`).
//!
//! Mirrors `tools/items.py`.

use std::collections::HashMap;
use std::path::Path;

use crate::arc0::{read_arc0_index, read_entry};
use crate::capsule::build_name_resolver;
use crate::cfgbin::{node_values_offset, read_key_table, u32_le, walk_nodes};

pub const ITEM_CATEGORIES: [&str; 5] = [
    "ITEM_EQUIPMENT",
    "ITEM_SOUL",
    "ITEM_CONSUME",
    "ITEM_IMPORTANT",
    "ITEM_CREATURE",
];

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ItemRecord {
    pub offset: usize,
    pub category: String,
    pub item_id: u32,
    pub name_id: u32,
    pub max_stack: u32,
    pub sell_price: u32,
    pub buy_price: u32,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CombineRecipe {
    pub offset: usize,
    pub kind_a: u32,
    pub id_a: u32,
    pub kind_b: u32,
    pub id_b: u32,
    pub kind_result: u32,
    pub id_result: u32,
    pub combine_id: u32,
    pub flag: u32,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ShopEntry {
    pub offset: usize,
    pub item_id: u32,
    pub fields: Vec<u32>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ShopData {
    pub name: String,
    pub items: Vec<ShopEntry>,
    pub condition_count: usize,
}

pub fn parse_items(buf: &[u8]) -> Result<Vec<ItemRecord>, String> {
    let keys = read_key_table(buf)?;
    let mut out = Vec::new();
    for (off, tag, fcnt) in walk_nodes(buf, 0x10)? {
        let tname = keys.get(&tag).map(String::as_str).unwrap_or("");
        if ITEM_CATEGORIES.contains(&tname) && fcnt >= 12 {
            let voff = node_values_offset(off, fcnt);
            let mut vals = [0u32; 12];
            for (i, s) in vals.iter_mut().enumerate() {
                *s = u32_le(buf, voff + i * 4)?;
            }
            out.push(ItemRecord {
                offset: off,
                category: tname.to_string(),
                item_id: vals[0],
                name_id: vals[1],
                max_stack: vals[6],
                sell_price: vals[10],
                buy_price: vals[11],
            });
        }
    }
    Ok(out)
}

pub fn parse_combines(buf: &[u8]) -> Result<Vec<CombineRecipe>, String> {
    let keys = read_key_table(buf)?;
    let mut out = Vec::new();
    for (off, tag, fcnt) in walk_nodes(buf, 0x10)? {
        if keys.get(&tag).map(String::as_str) == Some("COMBINE_INFO") && fcnt >= 8 {
            let voff = node_values_offset(off, fcnt);
            let mut v = [0u32; 8];
            for (i, s) in v.iter_mut().enumerate() {
                *s = u32_le(buf, voff + i * 4)?;
            }
            out.push(CombineRecipe {
                offset: off,
                kind_a: v[0],
                id_a: v[1],
                kind_b: v[2],
                id_b: v[3],
                kind_result: v[4],
                id_result: v[5],
                combine_id: v[6],
                flag: v[7],
            });
        }
    }
    Ok(out)
}

pub fn parse_shop(buf: &[u8], name: &str) -> Result<ShopData, String> {
    let keys = read_key_table(buf)?;
    let mut items = Vec::new();
    let mut conds = 0usize;
    for (off, tag, fcnt) in walk_nodes(buf, 0x10)? {
        let tname = keys.get(&tag).map(String::as_str).unwrap_or("");
        if tname == "SHOP_CONFIG_INFO" && fcnt >= 1 {
            let voff = node_values_offset(off, fcnt);
            let mut vals = Vec::with_capacity(fcnt);
            for i in 0..fcnt {
                vals.push(u32_le(buf, voff + i * 4)?);
            }
            items.push(ShopEntry {
                offset: off,
                item_id: vals[0],
                fields: vals,
            });
        } else if tname == "SHOP_VALID_CONDITION" {
            conds += 1;
        }
    }
    Ok(ShopData {
        name: name.to_string(),
        items,
        condition_count: conds,
    })
}

pub fn parse_shops_from_archive(archive: &Path) -> Result<Vec<ShopData>, String> {
    let idx = read_arc0_index(archive, false)?;
    let mut shops = Vec::new();
    for (name, entry) in idx {
        if name.contains("shop/shop_shp") && name.ends_with(".cfg.bin") {
            let blob = read_entry(archive, &entry)?;
            let fname = Path::new(&name)
                .file_name()
                .and_then(|s| s.to_str())
                .unwrap_or(&name);
            shops.push(parse_shop(&blob, fname)?);
        }
    }
    Ok(shops)
}

pub fn run_cli(
    dir: &Path,
    archive: Option<&Path>,
    summary: bool,
    fusions: bool,
    shops_flag: bool,
) -> i32 {
    if !dir.is_dir() {
        eprintln!("Erreur : dossier introuvable : {}", dir.display());
        return 1;
    }
    let names = build_name_resolver(dir);
    let (Ok(ib), Ok(cb)) = (
        std::fs::read(dir.join("item_config_0.04b.cfg.bin")),
        std::fs::read(dir.join("combine_config.cfg.bin")),
    ) else {
        eprintln!("Erreur : fichier requis introuvable dans {}", dir.display());
        return 1;
    };
    let (Ok(items), Ok(combines)) = (parse_items(&ib), parse_combines(&cb)) else {
        eprintln!("Erreur : parsing item_config/combine_config échoué");
        return 1;
    };

    if summary || (!fusions && !shops_flag) {
        let mut cats: HashMap<&str, usize> = HashMap::new();
        for it in &items {
            *cats.entry(it.category.as_str()).or_insert(0) += 1;
        }
        let mut cat_parts: Vec<String> = Vec::new();
        for c in ITEM_CATEGORIES {
            if let Some(&cnt) = cats.get(c) {
                cat_parts.push(format!("'{c}': {cnt}"));
            }
        }
        println!(
            "Objets : {} au total -> {{{}}}",
            items.len(),
            cat_parts.join(", ")
        );
        let yo = combines
            .iter()
            .filter(|r| (r.kind_a, r.kind_b, r.kind_result) == (0, 1, 0))
            .count();
        let oo = combines
            .iter()
            .filter(|r| (r.kind_a, r.kind_b, r.kind_result) == (1, 1, 1))
            .count();
        let yy = combines
            .iter()
            .filter(|r| (r.kind_a, r.kind_b, r.kind_result) == (0, 0, 0))
            .count();
        println!(
            "Fusions : {} au total (Yo-kai+Objet={yo}, Objet+Objet={oo}, Yo-kai+Yo-kai={yy})",
            combines.len()
        );
    }

    if fusions {
        for r in &combines {
            let a = names
                .get(&r.id_a)
                .cloned()
                .unwrap_or_else(|| format!("0x{:08X}", r.id_a));
            let b = names
                .get(&r.id_b)
                .cloned()
                .unwrap_or_else(|| format!("0x{:08X}", r.id_b));
            let res = names
                .get(&r.id_result)
                .cloned()
                .unwrap_or_else(|| format!("0x{:08X}", r.id_result));
            println!("@0x{:04X}  {a} + {b} -> {res}", r.offset);
        }
    }

    if shops_flag {
        let Some(arc) = archive else {
            eprintln!("Erreur : --archive est requis avec --shops");
            return 2;
        };
        let shops = match parse_shops_from_archive(arc) {
            Ok(s) => s,
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 1;
            }
        };
        let tot_items: usize = shops.iter().map(|s| s.items.len()).sum();
        let tot_conds: usize = shops.iter().map(|s| s.condition_count).sum();
        println!(
            "Boutiques : {} fichiers, {tot_items} articles, {tot_conds} conditions",
            shops.len()
        );
        for s in shops.iter().take(15) {
            let sample = s
                .items
                .iter()
                .take(3)
                .map(|e| {
                    names
                        .get(&e.item_id)
                        .cloned()
                        .unwrap_or_else(|| format!("0x{:08X}", e.item_id))
                })
                .collect::<Vec<_>>()
                .join(", ");
            println!(
                "  {:<32} ({:>2} articles, {:>2} cond.) : {sample}",
                s.name,
                s.items.len(),
                s.condition_count
            );
        }
    }
    0
}
