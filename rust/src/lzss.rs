//! 3DS reverse-LZSS decompressor for NCCH ExeFS `.code`.
//!
//! Mirrors `tools/lzss.py`.

use std::fs::File;
use std::io::{Read, Seek, SeekFrom};
use std::path::Path;

pub const FOOTER_SIZE: usize = 8;

pub fn decompressed_size(data: &[u8]) -> Result<usize, String> {
    if data.len() < FOOTER_SIZE {
        return Err(format!(
            "flux trop court : {} octets, il en faut {FOOTER_SIZE}",
            data.len()
        ));
    }
    let len = data.len();
    let delta = u32::from_le_bytes(data[len - 4..len].try_into().unwrap()) as usize;
    Ok(delta + len)
}

pub fn decompress(data: &[u8]) -> Result<Vec<u8>, String> {
    if data.len() < FOOTER_SIZE {
        return Err(format!("flux trop court : {} octets", data.len()));
    }
    let len = data.len();
    let dec_size = decompressed_size(data)?;
    let top_bottom = u32::from_le_bytes(data[len - 8..len - 4].try_into().unwrap());
    let top = ((top_bottom >> 24) & 0xFF) as usize;
    let bottom = (top_bottom & 0x00FF_FFFF) as usize;
    if top > len || bottom > len {
        return Err(format!(
            "pied incohérent : top={top}, bottom={bottom}, taille={len}"
        ));
    }
    let mut out = vec![0u8; dec_size];
    out[..len].copy_from_slice(data);
    let mut o = dec_size;
    let mut index = len - top;
    let stop = len - bottom;
    while index > stop {
        index -= 1;
        let mut control = data[index];
        for _ in 0..8 {
            if index <= stop || index == 0 || o == 0 {
                break;
            }
            if (control & 0x80) != 0 {
                if index < 2 {
                    return Err(format!("recopie incomplète à l'index {index}"));
                }
                index -= 2;
                let segment = (data[index] as usize) | ((data[index + 1] as usize) << 8);
                let length = ((segment >> 12) & 0xF) + 3;
                let offset = (segment & 0x0FFF) + 2;
                if o < length {
                    return Err(format!("recopie de {length} octets pour {o} restants"));
                }
                for _ in 0..length {
                    if o + offset >= dec_size {
                        return Err(format!(
                            "recopie hors tampon : {} >= {dec_size}",
                            o + offset
                        ));
                    }
                    let b = out[o + offset];
                    o -= 1;
                    out[o] = b;
                }
            } else {
                if o < 1 {
                    return Err("littéral hors tampon".to_string());
                }
                index -= 1;
                o -= 1;
                out[o] = data[index];
            }
            control <<= 1;
        }
    }
    Ok(out)
}

pub fn read_code(rom_path: &Path) -> Result<Vec<u8>, String> {
    let mut file = File::open(rom_path).map_err(|e| format!("{}: {e}", rom_path.display()))?;
    let mut magic = [0u8; 4];
    file.seek(SeekFrom::Start(0x100))
        .and_then(|_| file.read_exact(&mut magic))
        .map_err(|e| format!("lecture NCSD: {e}"))?;
    if &magic != b"NCSD" {
        return Err("ce fichier n'est pas un NCSD (.3ds)".to_string());
    }
    let mut part_buf = [0u8; 8];
    file.seek(SeekFrom::Start(0x120))
        .and_then(|_| file.read_exact(&mut part_buf))
        .map_err(|e| format!("lecture partition 0: {e}"))?;
    let partition = u32::from_le_bytes(part_buf[0..4].try_into().unwrap()) as u64 * 0x200;

    file.seek(SeekFrom::Start(partition + 0x100))
        .and_then(|_| file.read_exact(&mut magic))
        .map_err(|e| format!("lecture NCCH: {e}"))?;
    if &magic != b"NCCH" {
        return Err("pas de NCCH dans la partition 0".to_string());
    }
    let mut u32_buf = [0u8; 4];
    file.seek(SeekFrom::Start(partition + 0x1A0))
        .and_then(|_| file.read_exact(&mut u32_buf))
        .map_err(|e| format!("lecture offset ExeFS: {e}"))?;
    let exefs = partition + u32::from_le_bytes(u32_buf) as u64 * 0x200;

    file.seek(SeekFrom::Start(exefs))
        .map_err(|e| format!("seek ExeFS: {e}"))?;
    for _ in 0..10 {
        let mut entry = [0u8; 16];
        file.read_exact(&mut entry)
            .map_err(|e| format!("lecture entrée ExeFS: {e}"))?;
        let name_end = entry[..8]
            .iter()
            .rposition(|&b| b != 0)
            .map_or(0, |i| i + 1);
        if &entry[..name_end] == b".code" {
            let off = u32::from_le_bytes(entry[8..12].try_into().unwrap()) as u64;
            let size = u32::from_le_bytes(entry[12..16].try_into().unwrap()) as usize;
            let mut out = vec![0u8; size];
            file.seek(SeekFrom::Start(exefs + 0x200 + off))
                .and_then(|_| file.read_exact(&mut out))
                .map_err(|e| format!("lecture .code: {e}"))?;
            return Ok(out);
        }
    }
    Err("section .code introuvable dans ExeFS".to_string())
}

pub fn run_cli(rom: &Path, output: Option<&Path>) -> i32 {
    let compressed = match read_code(rom) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let raw = match decompress(&compressed) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    println!(
        ".code compressé : {} octets ({:#x})",
        compressed.len(),
        compressed.len()
    );
    println!("décompressé     : {} octets ({:#x})", raw.len(), raw.len());
    if let Some(out) = output {
        if let Err(e) = std::fs::write(out, &raw) {
            eprintln!("Erreur : {e}");
            return 1;
        }
        println!("écrit dans {}", out.display());
    }
    0
}
