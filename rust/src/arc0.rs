//! Level-5 `ARC0` archive reader and extractor (`yw2_a.fa`, `yw2_lg_*.fa`).
//!
//! Mirrors `tools/arc0_extract.py`.

use std::collections::BTreeMap;
use std::fs::File;
use std::io::{Read, Seek, SeekFrom};
use std::path::{Path, PathBuf};

use crate::cfgbin::decode_cp932;
use crate::l5cc::decompress_l5;

pub const ARC0_MAGIC: &[u8; 4] = b"ARC0";
pub const ARC0_HEADER_SIZE: usize = 0x48;
pub const ARC0_DIR_SIZE: usize = 20;
pub const ARC0_ENTRY_SIZE: usize = 16;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Entry {
    pub name: String,
    pub size: u64,
    pub offset: u64,
    pub data_base: u64,
}

impl Entry {
    pub fn absolute(&self) -> u64 {
        self.offset + self.data_base
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Arc0Header {
    pub dirs_off: u64,
    pub dir_hashes_off: u64,
    pub entries_off: u64,
    pub names_off: u64,
    pub data_off: u64,
    pub dir_count: usize,
    pub file_count: usize,
}

fn read_cstr(names: &[u8], off: usize) -> Result<&[u8], String> {
    if off >= names.len() {
        return Err(format!(
            "offset de nom hors table : 0x{off:X} >= 0x{:X}",
            names.len()
        ));
    }
    let end = names[off..]
        .iter()
        .position(|&b| b == 0)
        .map(|r| off + r)
        .ok_or_else(|| format!("chaîne non terminée à 0x{off:X}"))?;
    Ok(&names[off..end])
}

fn read_l5_table(file: &mut File, start: u64, end: u64, label: &str) -> Result<Vec<u8>, String> {
    if end <= start {
        return Err(format!("table ARC0 {label} vide : 0x{start:X}..0x{end:X}"));
    }
    let len = (end - start) as usize;
    let mut blob = vec![0u8; len];
    file.seek(SeekFrom::Start(start))
        .and_then(|_| file.read_exact(&mut blob))
        .map_err(|e| format!("table ARC0 {label} tronquée : {e}"))?;
    decompress_l5(&blob).map_err(|e| format!("décompression L5CC de la table {label} : {e}"))
}

pub fn read_arc0_header(archive: &Path) -> Result<Arc0Header, String> {
    let mut file = File::open(archive).map_err(|e| format!("{}: {e}", archive.display()))?;
    let total = file
        .seek(SeekFrom::End(0))
        .map_err(|e| format!("seek fin: {e}"))?;
    if total < ARC0_HEADER_SIZE as u64 {
        return Err(format!("en-tête ARC0 tronqué : {total} octets"));
    }
    file.seek(SeekFrom::Start(0))
        .map_err(|e| format!("seek début: {e}"))?;
    let mut hdr = [0u8; ARC0_HEADER_SIZE];
    file.read_exact(&mut hdr)
        .map_err(|e| format!("lecture en-tête: {e}"))?;
    if &hdr[0..4] != ARC0_MAGIC {
        return Err(format!(
            "magie ARC0 absente : {:?}",
            String::from_utf8_lossy(&hdr[0..4])
        ));
    }
    let u = |o: usize| u32::from_le_bytes(hdr[o..o + 4].try_into().unwrap()) as u64;
    let dirs_off = u(4);
    let dir_hashes_off = u(8);
    let entries_off = u(12);
    let names_off = u(16);
    let data_off = u(20);
    let dir_word = u(24);
    let file_count = u(28) as usize;
    if !(ARC0_HEADER_SIZE as u64 <= dirs_off
        && dirs_off < dir_hashes_off
        && dir_hashes_off <= entries_off
        && entries_off < names_off
        && names_off < data_off
        && data_off <= total)
    {
        return Err("offsets d'en-tête ARC0 incohérents".to_string());
    }
    Ok(Arc0Header {
        dirs_off,
        dir_hashes_off,
        entries_off,
        names_off,
        data_off,
        dir_count: (dir_word & 0xFFFF) as usize,
        file_count,
    })
}

pub fn read_arc0_index(
    archive: &Path,
    verify_crc: bool,
) -> Result<BTreeMap<String, Entry>, String> {
    let hdr = read_arc0_header(archive)?;
    let mut file = File::open(archive).map_err(|e| format!("{}: {e}", archive.display()))?;
    let dirs = read_l5_table(&mut file, hdr.dirs_off, hdr.dir_hashes_off, "dirs")?;
    let entries_buf = read_l5_table(&mut file, hdr.entries_off, hdr.names_off, "entries")?;
    let names = read_l5_table(&mut file, hdr.names_off, hdr.data_off, "names")?;

    if !dirs.len().is_multiple_of(ARC0_DIR_SIZE) {
        return Err(format!(
            "table dirs de taille {} non multiple de {ARC0_DIR_SIZE}",
            dirs.len()
        ));
    }
    if entries_buf.len() < hdr.file_count * ARC0_ENTRY_SIZE {
        return Err("table entries trop courte".to_string());
    }

    let mut out = BTreeMap::new();
    let ndirs = dirs.len() / ARC0_DIR_SIZE;
    for d in 0..ndirs {
        let base = d * ARC0_DIR_SIZE;
        let dir_crc = u32::from_le_bytes(dirs[base..base + 4].try_into().unwrap());
        let first_file = u16::from_le_bytes(dirs[base + 8..base + 10].try_into().unwrap()) as usize;
        let fcnt = u16::from_le_bytes(dirs[base + 10..base + 12].try_into().unwrap()) as usize;
        let fnames_off =
            u32::from_le_bytes(dirs[base + 12..base + 16].try_into().unwrap()) as usize;
        let dname_off = u32::from_le_bytes(dirs[base + 16..base + 20].try_into().unwrap()) as usize;

        let dname_raw = read_cstr(&names, dname_off)?;
        if dir_crc == 0xFFFF_FFFF {
            if !dname_raw.is_empty() {
                continue;
            }
        } else if verify_crc && crc32fast::hash(dname_raw) != dir_crc {
            return Err(format!(
                "CRC32 dossier invalide pour {:?}",
                String::from_utf8_lossy(dname_raw)
            ));
        }
        let dname = decode_cp932(dname_raw);
        if first_file + fcnt > hdr.file_count {
            return Err(format!("dossier {dname} : plage fichiers hors bornes"));
        }
        for idx in first_file..first_file + fcnt {
            let eb = idx * ARC0_ENTRY_SIZE;
            let fcrc = u32::from_le_bytes(entries_buf[eb..eb + 4].try_into().unwrap());
            let name_off =
                u32::from_le_bytes(entries_buf[eb + 4..eb + 8].try_into().unwrap()) as usize;
            let rel_off =
                u32::from_le_bytes(entries_buf[eb + 8..eb + 12].try_into().unwrap()) as u64;
            let size = u32::from_le_bytes(entries_buf[eb + 12..eb + 16].try_into().unwrap()) as u64;
            let fname_raw = read_cstr(&names, fnames_off + name_off)?;
            if verify_crc && crc32fast::hash(fname_raw) != fcrc {
                return Err(format!(
                    "CRC32 fichier invalide dans {dname} pour {:?}",
                    String::from_utf8_lossy(fname_raw)
                ));
            }
            let full_name = format!("{dname}{}", decode_cp932(fname_raw));
            out.insert(
                full_name.clone(),
                Entry {
                    name: full_name,
                    size,
                    offset: rel_off,
                    data_base: hdr.data_off,
                },
            );
        }
    }
    if out.len() != hdr.file_count {
        return Err(format!(
            "{} entrées reconstruites, {} attendues",
            out.len(),
            hdr.file_count
        ));
    }
    Ok(out)
}

pub fn read_entry(archive: &Path, entry: &Entry) -> Result<Vec<u8>, String> {
    let mut file = File::open(archive).map_err(|e| format!("{}: {e}", archive.display()))?;
    let total = file
        .seek(SeekFrom::End(0))
        .map_err(|e| format!("seek fin: {e}"))?;
    if entry.absolute() + entry.size > total {
        return Err(format!("{} dépasse l'archive", entry.name));
    }
    let mut buf = vec![0u8; entry.size as usize];
    file.seek(SeekFrom::Start(entry.absolute()))
        .and_then(|_| file.read_exact(&mut buf))
        .map_err(|e| format!("lecture entrée: {e}"))?;
    Ok(buf)
}

pub fn extract(
    archive: &Path,
    name: &str,
    out_dir: &Path,
    preserve_path: bool,
) -> Result<(PathBuf, Vec<u8>), String> {
    let entries = read_arc0_index(archive, true)?;
    let entry = entries
        .get(name)
        .ok_or_else(|| format!("{name} absent de l'archive"))?;
    let blob = read_entry(archive, entry)?;
    let out = if preserve_path {
        out_dir.join(name)
    } else {
        out_dir.join(Path::new(name).file_name().ok_or("nom invalide")?)
    };
    if let Some(parent) = out.parent() {
        std::fs::create_dir_all(parent).map_err(|e| format!("mkdir: {e}"))?;
    }
    std::fs::write(&out, &blob).map_err(|e| format!("write: {e}"))?;
    Ok((out, blob))
}

pub fn run_cli(
    archive: &Path,
    name: Option<&str>,
    out_dir: &Path,
    preserve_path: bool,
    list: bool,
    grep: Option<&str>,
) -> i32 {
    let entries = match read_arc0_index(archive, true) {
        Ok(e) => e,
        Err(e) => {
            eprintln!("erreur : {e}");
            return 1;
        }
    };
    if list {
        for entry in entries.values() {
            if let Some(pat) = grep {
                if !entry.name.contains(pat) {
                    continue;
                }
            }
            println!(
                "{:>9}  0x{:08X}  {}",
                entry.size,
                entry.absolute(),
                entry.name
            );
        }
        return 0;
    }
    let Some(name) = name else {
        eprintln!("erreur : --name est requis sans --list");
        return 2;
    };
    match extract(archive, name, out_dir, preserve_path) {
        Ok((out, blob)) => {
            println!("{} : {} octets", out.display(), blob.len());
            0
        }
        Err(e) => {
            eprintln!("erreur : {e}");
            1
        }
    }
}
