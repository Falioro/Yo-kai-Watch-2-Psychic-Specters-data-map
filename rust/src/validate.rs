//! Read-only validator for extracted `.cfg.bin` files against `data/tables.json`.
//!
//! Mirrors `tools/validate.py`.

use std::collections::{BTreeSet, HashMap};
use std::path::{Path, PathBuf};

use serde_json::Value;

use crate::cfgbin::{
    footer_encoding, has_footer, node_size, node_values_offset, parse_header, read_key_table,
    u32_le, walk_nodes,
};

pub fn default_spec_path() -> PathBuf {
    let cwd = PathBuf::from("data/tables.json");
    if cwd.is_file() {
        return cwd;
    }
    let manifest = Path::new(env!("CARGO_MANIFEST_DIR"));
    if let Some(parent) = manifest.parent() {
        let cand = parent.join("data").join("tables.json");
        if cand.is_file() {
            return cand;
        }
    }
    cwd
}

pub fn validate_table(buf: &[u8], spec: &Value) -> Vec<(bool, String)> {
    let mut results = Vec::new();
    let want_size = spec["size"].as_u64().unwrap_or(0) as usize;
    results.push((
        buf.len() == want_size,
        format!("taille = {} (attendu {want_size})", buf.len()),
    ));
    results.push((has_footer(buf), "pied T2b présent".to_string()));
    let enc = footer_encoding(buf);
    if let Some(want_enc) = spec.get("encoding").and_then(Value::as_str) {
        results.push((
            enc == want_enc,
            format!("encodage = {enc} (attendu {want_enc})"),
        ));
    }

    let hdr = match parse_header(buf) {
        Ok(h) => h,
        Err(e) => {
            results.push((false, format!("erreur parse : {e}")));
            return results;
        }
    };
    let nodes = match walk_nodes(buf, 0x10) {
        Ok(n) => n,
        Err(e) => {
            results.push((false, format!("erreur parse : {e}")));
            return results;
        }
    };

    let want_nodes = spec["nodes"].as_u64().unwrap_or(0) as u32;
    results.push((
        hdr.nodes == want_nodes,
        format!("nœuds @0x00 = {} (attendu {want_nodes})", hdr.nodes),
    ));
    let want_str_off = spec["string_table_offset"].as_u64().unwrap_or(0) as usize;
    results.push((
        hdr.string_table_offset == want_str_off,
        format!(
            "string_table_offset @0x04 = 0x{:X} (attendu 0x{want_str_off:X})",
            hdr.string_table_offset
        ),
    ));

    let keys = read_key_table(buf).unwrap_or_default();
    let mut by_tag: HashMap<String, Vec<(usize, usize, usize)>> = HashMap::new();
    for &(off, tag, fcnt) in &nodes {
        let tname = keys
            .get(&tag)
            .cloned()
            .unwrap_or_else(|| format!("0x{tag:08X}"));
        by_tag
            .entry(tname)
            .or_default()
            .push((off, fcnt, node_size(fcnt)));
    }

    if let Some(tags) = spec.get("tags").and_then(Value::as_object) {
        for (tname, tspec) in tags {
            let empty = Vec::new();
            let found = by_tag.get(tname).unwrap_or(&empty);
            let want_cnt = tspec["count"].as_u64().unwrap_or(0) as usize;
            results.push((
                found.len() == want_cnt,
                format!("{tname} : {} entrées (attendu {want_cnt})", found.len()),
            ));
            if !found.is_empty() {
                let want_fields = tspec["fields"].as_u64().unwrap_or(0) as usize;
                let want_stride = tspec["stride"].as_u64().unwrap_or(0) as usize;
                let ok_stride = found
                    .iter()
                    .all(|&(_, f, sz)| f == want_fields && sz == want_stride);
                results.push((
                    ok_stride,
                    format!(
                        "{tname} : {} × {want_stride} o ({want_fields} champs) == {} o",
                        found.len(),
                        found.len() * want_stride
                    ),
                ));
            }
        }
    }

    if let Some(invs) = spec.get("invariants").and_then(Value::as_array) {
        for inv in invs {
            let itype = inv["type"].as_str().unwrap_or("");
            if itype == "tag_count_sum" {
                let target = inv["target"].as_str().unwrap_or("");
                let target_n = by_tag.get(target).map_or(0, Vec::len);
                let parts: Vec<&str> = inv["parts"]
                    .as_array()
                    .map(|a| a.iter().filter_map(Value::as_str).collect())
                    .unwrap_or_default();
                let parts_n: usize = parts
                    .iter()
                    .map(|p| by_tag.get(*p).map_or(0, Vec::len))
                    .sum();
                results.push((
                    target_n == parts_n,
                    format!(
                        "invariant {target} ({target_n}) == somme({}) ({parts_n})",
                        parts.join(", ")
                    ),
                ));
            } else if itype == "field_sum_in" {
                let tname = inv["tag"].as_str().unwrap_or("");
                let idxs: Vec<usize> = inv["field_indices"]
                    .as_array()
                    .map(|a| {
                        a.iter()
                            .filter_map(|v| v.as_u64().map(|n| n as usize))
                            .collect()
                    })
                    .unwrap_or_default();
                let allowed: BTreeSet<u32> = inv["allowed"]
                    .as_array()
                    .map(|a| {
                        a.iter()
                            .filter_map(|v| v.as_u64().map(|n| n as u32))
                            .collect()
                    })
                    .unwrap_or_default();
                let empty = Vec::new();
                let entries = by_tag.get(tname).unwrap_or(&empty);
                let mut ok_cnt = 0usize;
                for &(off, fcnt, _) in entries {
                    let voff = node_values_offset(off, fcnt);
                    let total: u32 = idxs
                        .iter()
                        .map(|&i| u32_le(buf, voff + i * 4).unwrap_or(0))
                        .sum();
                    if allowed.contains(&total) {
                        ok_cnt += 1;
                    }
                }
                let allowed_str = allowed
                    .iter()
                    .map(u32::to_string)
                    .collect::<Vec<_>>()
                    .join(", ");
                let idxs_str = idxs
                    .iter()
                    .map(usize::to_string)
                    .collect::<Vec<_>>()
                    .join(", ");
                results.push((
                    ok_cnt == entries.len() && !entries.is_empty(),
                    format!(
                        "invariant {tname} somme(champs [{idxs_str}]) dans [{allowed_str}] : {ok_cnt}/{}",
                        entries.len()
                    ),
                ));
            }
        }
    }

    results
}

pub fn run_cli(dir: &Path, spec_path: Option<&Path>) -> i32 {
    let sp = spec_path
        .map(PathBuf::from)
        .unwrap_or_else(default_spec_path);
    let text = match std::fs::read_to_string(&sp) {
        Ok(t) => t,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let spec: Value = match serde_json::from_str(&text) {
        Ok(v) => v,
        Err(e) => {
            eprintln!("Erreur JSON : {e}");
            return 1;
        }
    };
    let mut passed = 0usize;
    let mut failed = 0usize;
    if let Some(tables) = spec.get("tables").and_then(Value::as_array) {
        for entry in tables {
            let fname = entry["file"].as_str().unwrap_or("");
            println!("{fname}");
            let fpath = dir.join(fname);
            let Ok(buf) = std::fs::read(&fpath) else {
                println!("  [skip] absent du dossier");
                continue;
            };
            for (ok, msg) in validate_table(&buf, entry) {
                let tag = if ok { "[ok]  " } else { "[FAIL]" };
                println!("  {tag} {msg}");
                if ok {
                    passed += 1;
                } else {
                    failed += 1;
                }
            }
        }
    }
    println!("\nBilan : {passed} vérifications OK, {failed} échec(s).");
    if failed == 0 {
        0
    } else {
        1
    }
}
