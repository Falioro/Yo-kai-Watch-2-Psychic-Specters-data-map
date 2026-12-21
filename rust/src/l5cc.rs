//! L5CC (Level-5 Compression Container) decompressor (methods 0–4).
//!
//! Mirrors `tools/l5cc.py`.

use std::path::Path;

pub fn decompress_l5(data: &[u8]) -> Result<Vec<u8>, String> {
    if data.len() < 4 {
        return Err(format!("en-tête L5CC trop court : {} octets", data.len()));
    }
    let header = u32::from_le_bytes(data[0..4].try_into().unwrap());
    let method = header & 7;
    let size = (header >> 3) as usize;
    if size == 0 {
        return Ok(Vec::new());
    }

    match method {
        0 => {
            if data.len() < 4 + size {
                return Err(format!("bloc brut tronqué : {} < {size}", data.len() - 4));
            }
            Ok(data[4..4 + size].to_vec())
        }
        1 => {
            let mut out = Vec::with_capacity(size);
            let mut i = 4usize;
            while out.len() < size {
                if i >= data.len() {
                    return Err("flux LZ10 tronqué".to_string());
                }
                let flags = data[i];
                i += 1;
                for bit in (0..8).rev() {
                    if out.len() >= size {
                        break;
                    }
                    if ((flags >> bit) & 1) != 0 {
                        if i + 1 >= data.len() {
                            return Err("paire LZ10 tronquée".to_string());
                        }
                        let pair = ((data[i] as usize) << 8) | (data[i + 1] as usize);
                        i += 2;
                        let length = (pair >> 12) + 3;
                        let disp = (pair & 0x0FFF) + 1;
                        if disp > out.len() {
                            return Err(format!(
                                "déplacement LZ10 invalide : {disp} > {}",
                                out.len()
                            ));
                        }
                        for _ in 0..length {
                            let b = out[out.len() - disp];
                            out.push(b);
                        }
                    } else {
                        if i >= data.len() {
                            return Err("littéral LZ10 tronqué".to_string());
                        }
                        out.push(data[i]);
                        i += 1;
                    }
                }
            }
            Ok(out)
        }
        2 | 3 => {
            if data.len() < 5 {
                return Err("arbre Huffman absent".to_string());
            }
            let tree_size = (data[4] as usize + 1) * 2;
            if data.len() < 4 + tree_size {
                return Err("arbre Huffman tronqué".to_string());
            }
            let tree = &data[4..4 + tree_size];
            let mut pos = 4 + tree_size;
            let mut out = Vec::with_capacity(size);
            let mut nibbles = if method == 2 {
                Vec::with_capacity(size * 2)
            } else {
                Vec::new()
            };
            let mut node = 1usize;
            let target = if method == 3 { size } else { size * 2 };

            while (if method == 3 {
                out.len()
            } else {
                nibbles.len()
            }) < target
            {
                if pos + 4 > data.len() {
                    return Err("flux Huffman tronqué".to_string());
                }
                let bits = u32::from_le_bytes(data[pos..pos + 4].try_into().unwrap());
                pos += 4;
                for bit in (0..32).rev() {
                    let cur = if method == 3 {
                        out.len()
                    } else {
                        nibbles.len()
                    };
                    if cur >= target {
                        break;
                    }
                    let bt = ((bits >> bit) & 1) as usize;
                    let val = tree[node];
                    let is_leaf = (val & if bt != 0 { 0x40 } else { 0x80 }) != 0;
                    let nxt = (node & !1) + ((val & 0x3F) as usize + 1) * 2 + bt;
                    if nxt >= tree.len() {
                        return Err("nœud Huffman hors table".to_string());
                    }
                    if is_leaf {
                        if method == 3 {
                            out.push(tree[nxt]);
                        } else {
                            nibbles.push(tree[nxt]);
                        }
                        node = 1;
                    } else {
                        node = nxt;
                    }
                }
            }
            if method == 2 {
                for pair in nibbles.as_chunks::<2>().0 {
                    out.push(pair[0] | (pair[1] << 4));
                }
            }
            Ok(out)
        }
        4 => {
            let mut out = Vec::with_capacity(size);
            let mut i = 4usize;
            while out.len() < size {
                if i >= data.len() {
                    return Err("flux RLE tronqué".to_string());
                }
                let flag = data[i];
                i += 1;
                if (flag & 0x80) != 0 {
                    if i >= data.len() {
                        return Err("répétition RLE tronquée".to_string());
                    }
                    let count = (flag & 0x7F) as usize + 3;
                    let val = data[i];
                    i += 1;
                    let take = count.min(size - out.len());
                    out.resize(out.len() + take, val);
                } else {
                    let count = (flag & 0x7F) as usize + 1;
                    if i + count > data.len() {
                        return Err("littéraux RLE tronqués".to_string());
                    }
                    let take = count.min(size - out.len());
                    out.extend_from_slice(&data[i..i + take]);
                    i += count;
                }
            }
            Ok(out)
        }
        _ => Err(format!("méthode L5CC inconnue : {method}")),
    }
}

pub fn run_cli(input: &Path, output: Option<&Path>) -> i32 {
    let data = match std::fs::read(input) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let dec = match decompress_l5(&data) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    println!("{} -> {} octets décompressés", data.len(), dec.len());
    if let Some(out) = output {
        if let Err(e) = std::fs::write(out, &dec) {
            eprintln!("Erreur : {e}");
            return 1;
        }
    }
    0
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn raw_lz10_rle() {
        let mut raw = (5u32 << 3).to_le_bytes().to_vec();
        raw.extend_from_slice(b"abcde");
        assert_eq!(decompress_l5(&raw).unwrap(), b"abcde");

        let mut lz = ((6u32 << 3) | 1).to_le_bytes().to_vec();
        lz.extend_from_slice(&[0x10, b'A', b'B', b'C', 0x00, 0x02]);
        assert_eq!(decompress_l5(&lz).unwrap(), b"ABCABC");

        let mut rle = ((5u32 << 3) | 4).to_le_bytes().to_vec();
        rle.extend_from_slice(&[0x80 | 5, b'X']);
        assert_eq!(decompress_l5(&rle).unwrap(), b"XXXXX");
    }
}
