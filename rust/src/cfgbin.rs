//! Level-5 CfgBin (T2b) reader, key/string tables, and CLI inspector.
//!
//! Mirrors `tools/cfgbin.py`.

use std::collections::HashMap;
use std::path::Path;

use encoding_rs::SHIFT_JIS;

pub const HEADER_SIZE: usize = 0x1C;
pub const DATA_BASE: usize = 0x30;
pub const FIRST_ENTRY: usize = 0x1C;
pub const COUNT_OFFSET: usize = 0x18;
pub const TREE_SEPARATOR: u32 = 0xFFFF_FF00;
pub const SEPARATOR_GAP: usize = 4;
pub const DESCRIPTOR_AT: usize = 4;
pub const MAGIC_FLAGS: u32 = 0xFFFF_0101;
pub const FOOTER_MAGIC: u32 = 0x6232_7401;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Header {
    pub nodes: u32,
    pub string_table_offset: usize,
    pub string_table_size: usize,
    pub string_count: u32,
    pub format_hash: u32,
    pub flags: u32,
    pub first_tree_count: u32,
}

#[derive(Debug, Clone, PartialEq)]
pub enum CfgValue {
    Str(String),
    StrOff(i32),
    Int(i32),
    Float(f32),
}

impl CfgValue {
    pub fn as_i64(&self) -> i64 {
        match self {
            CfgValue::Int(v) => *v as i64,
            CfgValue::StrOff(v) => *v as i64,
            CfgValue::Float(v) => *v as i64,
            CfgValue::Str(_) => 0,
        }
    }

    pub fn as_u32(&self) -> u32 {
        self.as_i64() as u32
    }

    pub fn as_f32(&self) -> f32 {
        match self {
            CfgValue::Float(v) => *v,
            CfgValue::Int(v) => *v as f32,
            CfgValue::StrOff(v) => *v as f32,
            CfgValue::Str(_) => 0.0,
        }
    }

    pub fn as_str(&self) -> &str {
        match self {
            CfgValue::Str(s) => s.as_str(),
            _ => "",
        }
    }
}

pub fn decode_cp932(bytes: &[u8]) -> String {
    SHIFT_JIS.decode(bytes).0.into_owned()
}

pub fn decode_text(bytes: &[u8], enc: &str) -> String {
    if enc == "utf-8" {
        String::from_utf8_lossy(bytes).into_owned()
    } else {
        decode_cp932(bytes)
    }
}

pub fn u32_le(buf: &[u8], offset: usize) -> Result<u32, String> {
    if offset + 4 > buf.len() {
        return Err(format!(
            "lecture de 4 octets à 0x{offset:X} hors d'un tampon de 0x{:X}",
            buf.len()
        ));
    }
    Ok(u32::from_le_bytes(
        buf[offset..offset + 4].try_into().unwrap(),
    ))
}

pub fn i32_le(buf: &[u8], offset: usize) -> Result<i32, String> {
    u32_le(buf, offset).map(|v| v as i32)
}

pub fn f32_le(buf: &[u8], offset: usize) -> Result<f32, String> {
    u32_le(buf, offset).map(f32::from_bits)
}

pub fn parse_header(buf: &[u8]) -> Result<Header, String> {
    if buf.len() < HEADER_SIZE {
        return Err(format!(
            "en-tête tronqué : 0x{:X} octets, il en faut 0x{HEADER_SIZE:X}",
            buf.len()
        ));
    }
    let header = Header {
        nodes: u32_le(buf, 0x00)?,
        string_table_offset: u32_le(buf, 0x04)? as usize,
        string_table_size: u32_le(buf, 0x08)? as usize,
        string_count: u32_le(buf, 0x0C)?,
        format_hash: u32_le(buf, 0x10)?,
        flags: u32_le(buf, 0x14)?,
        first_tree_count: u32_le(buf, COUNT_OFFSET)?,
    };
    if header.string_table_offset == 0 || header.string_table_offset > buf.len() {
        return Err(format!(
            "table de chaînes annoncée à 0x{:X}, hors fichier (0x{:X})",
            header.string_table_offset,
            buf.len()
        ));
    }
    Ok(header)
}

pub fn has_footer(buf: &[u8]) -> bool {
    if buf.len() < 0x20 {
        return false;
    }
    u32_le(buf, buf.len() - 0x10).ok() == Some(FOOTER_MAGIC)
}

pub fn footer_encoding(buf: &[u8]) -> &'static str {
    if !has_footer(buf) {
        return "cp932";
    }
    if buf[buf.len() - 0x0B] == 1 {
        "utf-8"
    } else {
        "cp932"
    }
}

pub fn node_size(fields: usize) -> usize {
    let type_bytes = (1 + fields.div_ceil(4)).div_ceil(4) * 4;
    DESCRIPTOR_AT + type_bytes + 4 * fields
}

pub fn node_field_types(buf: &[u8], offset: usize, fields: usize) -> Vec<u8> {
    (0..fields)
        .map(|idx| {
            let byte_val = buf[offset + 5 + (idx / 4)];
            let shift = (idx % 4) * 2;
            (byte_val >> shift) & 0x3
        })
        .collect()
}

pub fn node_values_offset(offset: usize, fields: usize) -> usize {
    let type_bytes = (1 + fields.div_ceil(4)).div_ceil(4) * 4;
    offset + DESCRIPTOR_AT + type_bytes
}

pub fn walk_nodes(buf: &[u8], start: usize) -> Result<Vec<(usize, u32, usize)>, String> {
    if buf.len() < HEADER_SIZE {
        return Err(format!("en-tête tronqué : 0x{:X} octets", buf.len()));
    }
    let total = u32_le(buf, 0x00)? as usize;
    let limit = u32_le(buf, 0x04)? as usize;
    if limit > buf.len() {
        return Err(format!(
            "table de chaînes annoncée à 0x{limit:X}, au-delà du fichier (0x{:X})",
            buf.len()
        ));
    }
    let mut out = Vec::with_capacity(total.min(buf.len() / 8));
    let mut offset = start;
    for i in 0..total {
        if offset + DESCRIPTOR_AT >= limit {
            return Err(format!(
                "nœud {}/{total} à 0x{offset:X} : au-delà de la zone de données (0x{limit:X})",
                i + 1
            ));
        }
        let tag = u32_le(buf, offset)?;
        let fields = buf[offset + 4] as usize;
        let size = node_size(fields);
        if offset + size > limit {
            return Err(format!(
                "nœud à 0x{offset:X} ({fields} champs, {size} octets) déborde (0x{limit:X})"
            ));
        }
        out.push((offset, tag, fields));
        offset += size;
    }
    Ok(out)
}

pub fn read_string_table(buf: &[u8]) -> Result<HashMap<i32, String>, String> {
    let hdr = parse_header(buf)?;
    let enc = footer_encoding(buf);
    let start = hdr.string_table_offset;
    let end = buf.len().min(start + hdr.string_table_size);
    let table = &buf[start..end];
    let mut out = HashMap::new();
    let mut pos = 0usize;
    while pos < table.len() {
        let Some(rel) = table[pos..].iter().position(|&b| b == 0) else {
            break;
        };
        let nul = pos + rel;
        if nul > pos {
            out.insert(pos as i32, decode_text(&table[pos..nul], enc));
        }
        pos = nul + 1;
    }
    Ok(out)
}

pub fn read_key_table(buf: &[u8]) -> Result<HashMap<u32, String>, String> {
    let hdr = parse_header(buf)?;
    let key_off = (hdr.string_table_offset + hdr.string_table_size + 0xF) & !0xF;
    if key_off + 0x10 > buf.len() {
        return Ok(HashMap::new());
    }
    let key_len = u32_le(buf, key_off)? as usize;
    let key_count = u32_le(buf, key_off + 4)? as usize;
    let str_off = u32_le(buf, key_off + 8)? as usize;
    let str_len = u32_le(buf, key_off + 12)? as usize;
    if key_off + key_len > buf.len() {
        return Ok(HashMap::new());
    }
    let str_base = key_off + str_off;
    let mut out = HashMap::new();
    for i in 0..key_count {
        let rec_off = key_off + 0x10 + i * 8;
        if rec_off + 8 > str_base {
            break;
        }
        let crc = u32_le(buf, rec_off)?;
        let rel = u32_le(buf, rec_off + 4)? as usize;
        let spos = str_base + rel;
        let limit = buf.len().min(str_base + str_len);
        if spos >= limit {
            continue;
        }
        if let Some(d) = buf[spos..limit].iter().position(|&b| b == 0) {
            let raw_name = &buf[spos..spos + d];
            if crc32fast::hash(raw_name) == crc {
                out.insert(crc, String::from_utf8_lossy(raw_name).into_owned());
            }
        }
    }
    Ok(out)
}

pub fn node_values(
    buf: &[u8],
    offset: usize,
    fields: usize,
    strings: Option<&HashMap<i32, String>>,
) -> Result<Vec<CfgValue>, String> {
    let types = node_field_types(buf, offset, fields);
    let voff = node_values_offset(offset, fields);
    let mut out = Vec::with_capacity(fields);
    for (idx, ftype) in types.into_iter().enumerate() {
        let pos = voff + 4 * idx;
        match ftype {
            0 => {
                let so = i32_le(buf, pos)?;
                if let Some(map) = strings {
                    out.push(CfgValue::Str(
                        map.get(&so).cloned().unwrap_or_else(|| format!("str@{so}")),
                    ));
                } else {
                    out.push(CfgValue::StrOff(so));
                }
            }
            2 => out.push(CfgValue::Float(f32_le(buf, pos)?)),
            _ => out.push(CfgValue::Int(i32_le(buf, pos)?)),
        }
    }
    Ok(out)
}

pub fn format_py_repr_values(vals: &[CfgValue]) -> String {
    let parts: Vec<String> = vals
        .iter()
        .map(|v| match v {
            CfgValue::Str(s) => format!("'{}'", s.replace('\\', "\\\\").replace('\'', "\\'")),
            CfgValue::StrOff(n) | CfgValue::Int(n) => n.to_string(),
            CfgValue::Float(f) => {
                if *f == f.trunc() {
                    format!("{f:.1}")
                } else {
                    format!("{f}")
                }
            }
        })
        .collect();
    format!("[{}]", parts.join(", "))
}

pub fn run_cli(path: &Path, tags: bool, dump: usize) -> i32 {
    let buf = match std::fs::read(path) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let (hdr, keys, strings) = match (
        parse_header(&buf),
        read_key_table(&buf),
        read_string_table(&buf),
    ) {
        (Ok(h), Ok(k), Ok(s)) => (h, k, s),
        (Err(e), _, _) | (_, Err(e), _) | (_, _, Err(e)) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let nodes = match walk_nodes(&buf, 0x10) {
        Ok(n) => n,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    println!(
        "{} : {} o, {} nœuds, strings@0x{:X} ({}), enc={}, t2b={}",
        path.display(),
        buf.len(),
        hdr.nodes,
        hdr.string_table_offset,
        strings.len(),
        footer_encoding(&buf),
        if has_footer(&buf) { "True" } else { "False" }
    );
    if tags || dump == 0 {
        let mut counts: HashMap<String, usize> = HashMap::new();
        for &(_, crc, _) in &nodes {
            let tag = keys
                .get(&crc)
                .cloned()
                .unwrap_or_else(|| format!("0x{crc:08X}"));
            *counts.entry(tag).or_insert(0) += 1;
        }
        let mut sorted: Vec<(String, usize)> = counts.into_iter().collect();
        sorted.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
        for (tag, cnt) in sorted.into_iter().take(25) {
            println!("  {tag}: {cnt}");
        }
    }
    if dump > 0 {
        for (idx, &(off, crc, nf)) in nodes.iter().take(dump).enumerate() {
            let tag = keys
                .get(&crc)
                .cloned()
                .unwrap_or_else(|| format!("0x{crc:08X}"));
            let vals = node_values(&buf, off, nf, Some(&strings)).unwrap_or_default();
            println!(
                "  [{idx:4}] @0x{off:04X} {tag} {}",
                format_py_repr_values(&vals)
            );
        }
    }
    0
}
