//! Live Azahar GDB RSP Crank-a-kai reader (64 Xorshift128 slots + Oni slot `0x3C`).
//!
//! Mirrors `tools/azahar_crank.py`.

use std::collections::HashSet;
use std::io::{Read, Write};
use std::net::TcpStream;
use std::path::Path;
use std::time::Duration;

use crate::capsule::{build_name_resolver, parse_capsule_config, parse_machine_config};
use crate::crank_predict::{predict_pool, slot_for_pool, CAPSULE_COLORS};
use crate::rng::Xorshift128;
use crate::yw_save::parse_u32_auto;

pub const CAPSULE_SAVE_MGR_PTR: u32 = 0x0081_524C;
pub const CAPSULE_SLOT_COUNT: usize = 64;
pub const ONI_SLOT_INDEX: usize = 0x3C;
pub const ONI_ROLL_BOUND: u32 = 10_000;

pub const ONI_MACHINE_NAMES: [&str; 19] = [
    "Après Heure de la Terreur",
    "Blasters — Parcours 1",
    "Blasters — Parcours 2",
    "Blasters — Parcours 3",
    "Blasters — Parcours 4",
    "Gourmet (nourriture)",
    "Savvy (EXPorbes)",
    "Shinies (poupées/équipements)",
    "Vitality (insectes/poissons)",
    "Enigma (Ogralos)",
    "Tentacle (McKraken)",
    "Pound (Demuncher)",
    "Iron (Orqanos)",
    "Gloom (Lady Perpétua)",
    "Tragedy (Potofeu)",
    "Flame (Rubeus J)",
    "Swirl (Hardy Hound)",
    "Ultimate (Hinozall)",
    "Destiny Dispenser (Triple Boss Rush)",
];

pub fn machine_label(id: u32) -> Option<&'static str> {
    match id {
        0x63CB_0BBA => Some("Mont Sylvestre — Présent"),
        0x752F_5D3C => Some("Mont Sylvestre — Passé"),
        0x1176_EE41 => Some("Voie du mystère — Mystère"),
        0x887F_BFFB => Some("Voie du mystère — Sanglier"),
        0xFF78_8F6D => Some("Voie du mystère — Cerf"),
        0x611C_1ACE => Some("Voie du mystère — Papillon"),
        0x725F_372A => Some("Machine Pile ou passe"),
        0x69A7_A7A9 => Some("Bingo-kai gagnant (Gera Gera)"),
        _ => None,
    }
}

pub fn rsp_checksum(payload: &str) -> String {
    let sum = payload.bytes().fold(0u8, |acc, b| acc.wrapping_add(b));
    format!("{sum:02x}")
}

pub fn encode_packet(payload: &str) -> Vec<u8> {
    format!("${payload}#{}", rsp_checksum(payload)).into_bytes()
}

pub fn decode_hex(hex: &str) -> Result<Vec<u8>, String> {
    if !hex.len().is_multiple_of(2) {
        return Err(format!("longueur hex impaire : {}", hex.len()));
    }
    let mut out = Vec::with_capacity(hex.len() / 2);
    for pair in hex.as_bytes().as_chunks::<2>().0 {
        let s = std::str::from_utf8(pair).map_err(|e| format!("hex UTF-8: {e}"))?;
        let b = u8::from_str_radix(s, 16).map_err(|e| format!("hex invalide: {e}"))?;
        out.push(b);
    }
    Ok(out)
}

pub fn encode_hex(data: &[u8]) -> String {
    use std::fmt::Write;
    let mut s = String::with_capacity(data.len() * 2);
    for b in data {
        let _ = write!(s, "{b:02x}");
    }
    s
}

/// Minimal native TCP GDB Remote Serial Protocol client.
pub struct GdbRspClient {
    stream: TcpStream,
    buf: Vec<u8>,
    pos: usize,
}

impl GdbRspClient {
    pub fn connect(host: &str, port: u16) -> Result<Self, String> {
        let stream = TcpStream::connect((host, port)).map_err(|e| {
            format!("Impossible de se connecter au stub GDB d'Azahar ({host}:{port}) : {e}")
        })?;
        let _ = stream.set_read_timeout(Some(Duration::from_secs(5)));
        let _ = stream.set_write_timeout(Some(Duration::from_secs(5)));
        let mut client = Self {
            stream,
            buf: Vec::new(),
            pos: 0,
        };
        let _ = client.command("?")?;
        Ok(client)
    }

    fn recv_byte(&mut self) -> Result<u8, String> {
        if self.pos >= self.buf.len() {
            let mut tmp = [0u8; 4096];
            let n = self
                .stream
                .read(&mut tmp)
                .map_err(|e| format!("Lecture GDB échouée : {e}"))?;
            if n == 0 {
                return Err("Connexion GDB fermée par le serveur.".to_string());
            }
            self.buf.clear();
            self.buf.extend_from_slice(&tmp[..n]);
            self.pos = 0;
        }
        let b = self.buf[self.pos];
        self.pos += 1;
        Ok(b)
    }

    fn read_packet(&mut self) -> Result<String, String> {
        loop {
            if self.recv_byte()? == b'$' {
                break;
            }
        }
        let mut data = Vec::new();
        loop {
            let b = self.recv_byte()?;
            if b == b'#' {
                break;
            }
            data.push(b);
        }
        let c0 = self.recv_byte()?;
        let c1 = self.recv_byte()?;
        let cs = String::from_utf8_lossy(&[c0, c1]).to_lowercase();
        let payload = String::from_utf8_lossy(&data).into_owned();
        let exp = rsp_checksum(&payload);
        if cs != exp {
            let _ = self.stream.write_all(b"-");
            return Err(format!(
                "Somme de contrôle RSP invalide (reçu {cs}, attendu {exp})"
            ));
        }
        let _ = self.stream.write_all(b"+");
        Ok(payload)
    }

    pub fn command(&mut self, payload: &str) -> Result<String, String> {
        let pkt = encode_packet(payload);
        self.stream
            .write_all(&pkt)
            .and_then(|_| self.stream.flush())
            .map_err(|e| format!("Envoi RSP échoué : {e}"))?;
        self.read_packet()
    }

    pub fn read_memory(&mut self, address: u32, size: usize) -> Result<Vec<u8>, String> {
        let mut out = Vec::with_capacity(size);
        let mut remaining = size;
        let mut cur = address;
        while remaining > 0 {
            let n = remaining.min(256);
            let reply = self.command(&format!("m{cur:x},{n:x}"))?;
            if reply.is_empty() || reply.starts_with('E') {
                return Err(format!(
                    "Lecture mémoire refusée à 0x{cur:08X} ({n} o) : {reply}"
                ));
            }
            let raw = decode_hex(&reply)?;
            if raw.len() != n {
                return Err(format!(
                    "Lecture tronquée à 0x{cur:08X} : {}/{n} o",
                    raw.len()
                ));
            }
            out.extend_from_slice(&raw);
            cur = cur.wrapping_add(n as u32);
            remaining -= n;
        }
        Ok(out)
    }

    pub fn write_memory(&mut self, address: u32, data: &[u8]) -> Result<(), String> {
        if data.is_empty() {
            return Ok(());
        }
        let reply = self.command(&format!(
            "M{address:x},{:x}:{}",
            data.len(),
            encode_hex(data)
        ))?;
        if reply != "OK" {
            return Err(format!(
                "Écriture mémoire refusée à 0x{address:08X} ({} o) : {reply}",
                data.len()
            ));
        }
        Ok(())
    }

    pub fn read_u32(&mut self, address: u32) -> Result<u32, String> {
        let raw = self.read_memory(address, 4)?;
        Ok(u32::from_le_bytes(raw.try_into().unwrap()))
    }

    pub fn write_u8(&mut self, address: u32, val: u8) -> Result<(), String> {
        self.write_memory(address, &[val])
    }

    pub fn write_u32(&mut self, address: u32, val: u32) -> Result<(), String> {
        self.write_memory(address, &val.to_le_bytes())
    }
}

impl Drop for GdbRspClient {
    fn drop(&mut self) {
        let _ = self.stream.write_all(&encode_packet("c"));
    }
}

pub fn read_capsule_slots(client: &mut GdbRspClient) -> Result<(u32, Vec<[u32; 4]>), String> {
    let mgr = client.read_u32(CAPSULE_SAVE_MGR_PTR)?;
    if mgr == 0 {
        return Err(
            "Pointeur gestionnaire Bingo-kai (0x0081524C) nul : chargez une partie dans Azahar d'abord."
                .to_string(),
        );
    }
    let save_obj = client.read_u32(mgr + 0x10)?;
    if save_obj == 0 {
        return Err(format!(
            "Objet sauvegarde Bingo-kai nul (*(0x{:08X}) == 0) : chargez votre sauvegarde d'abord.",
            mgr + 0x10
        ));
    }
    let raw = client.read_memory(save_obj + 4, CAPSULE_SLOT_COUNT * 16)?;
    let mut slots = Vec::with_capacity(CAPSULE_SLOT_COUNT);
    for chunk in raw.as_chunks::<16>().0 {
        slots.push([
            u32::from_le_bytes(chunk[0..4].try_into().unwrap()),
            u32::from_le_bytes(chunk[4..8].try_into().unwrap()),
            u32::from_le_bytes(chunk[8..12].try_into().unwrap()),
            u32::from_le_bytes(chunk[12..16].try_into().unwrap()),
        ]);
    }
    Ok((save_obj, slots))
}

pub fn predict_oni_rolls(state: [u32; 4], count: usize, bound: u32) -> Vec<(usize, u32, [u32; 4])> {
    let mut rng = Xorshift128::new(state[0], state[1], state[2], state[3]);
    let mut out = Vec::with_capacity(count);
    for step in 1..=count {
        let roll = (rng.state[3] % bound) + 1;
        rng.next_u32();
        out.push((step, roll, rng.state));
    }
    out
}

#[allow(clippy::too_many_arguments)]
pub fn run_cli(
    host: &str,
    port: u16,
    dir: Option<&Path>,
    machine_idx: usize,
    all_machines: bool,
    coin: Option<&str>,
    pool_arg: Option<&str>,
    oni: bool,
    oni_machine: Option<usize>,
    dump_slots: bool,
    count: usize,
) -> i32 {
    let (save_obj, slots) =
        match GdbRspClient::connect(host, port).and_then(|mut c| read_capsule_slots(&mut c)) {
            Ok(v) => v,
            Err(e) => {
                eprintln!("Erreur GDB : {e}");
                return 1;
            }
        };

    println!(
        "Connecté à Azahar ({host}:{port}) — save_obj=0x{save_obj:08X} ({} slots lus)",
        slots.len()
    );

    if dump_slots {
        for (idx, st) in slots.iter().enumerate() {
            if st.iter().any(|&v| v != 0) {
                let tag = if idx == ONI_SLOT_INDEX { " [ONI]" } else { "" };
                println!(
                    "  slot {idx:>2} (0x{idx:02X}){tag}: 0x{:08X} 0x{:08X} 0x{:08X} 0x{:08X}",
                    st[0], st[1], st[2], st[3]
                );
            }
        }
    }

    if oni {
        let st = slots[ONI_SLOT_INDEX];
        println!(
            "\nBingo-kai Oni (slot 0x3C = 60, état=0x{:08X} 0x{:08X} 0x{:08X} 0x{:08X}, borne={ONI_ROLL_BOUND}) :",
            st[0], st[1], st[2], st[3]
        );
        for (step, roll, _) in predict_oni_rolls(st, count, ONI_ROLL_BOUND) {
            println!("  #{step:>2}  roll={roll:>5}/{ONI_ROLL_BOUND}");
        }
    }

    let Some(ext_dir) = dir else {
        if !dump_slots && !oni {
            println!("Astuce : passez --dir <dossier_extracted> pour résoudre les noms de lots, ou --dump-slots / --oni.");
        }
        return 0;
    };

    let (Ok(cap_buf), Ok(mac_buf)) = (
        std::fs::read(ext_dir.join("capsule_config_0.03.cfg.bin")),
        std::fs::read(ext_dir.join("capsule_machine_config_0.03.cfg.bin")),
    ) else {
        eprintln!(
            "Erreur : fichiers capsule introuvables dans {}",
            ext_dir.display()
        );
        return 1;
    };
    let (Ok((items, pools)), Ok(machines)) = (
        parse_capsule_config(&cap_buf),
        parse_machine_config(&mac_buf),
    ) else {
        eprintln!("Erreur : parsing capsule échoué");
        return 1;
    };
    let names = build_name_resolver(ext_dir);

    if let Some(oi) = oni_machine {
        if oi >= ONI_MACHINE_NAMES.len() {
            eprintln!("Erreur : --oni-machine invalide ({oi})");
            return 1;
        }
        let used: HashSet<u32> = machines
            .iter()
            .flat_map(|m| m.coins.iter().map(|c| c.pool_id))
            .collect();
        let mut oni_pools: Vec<_> = pools
            .values()
            .filter(|p| !used.contains(&p.pool_id))
            .collect();
        oni_pools.sort_by_key(|p| p.offset);
        let oni_st = slots[ONI_SLOT_INDEX];
        println!(
            "\n=== Machine Oni #{oi} : {} (slot 60 / 0x3C) ===",
            ONI_MACHINE_NAMES[oi]
        );
        for (tier_idx, pool) in oni_pools.iter().skip(oi * 5).take(5).enumerate() {
            let draws = predict_pool(pool, &items, oni_st, count);
            let summary = draws
                .iter()
                .map(|d| {
                    let col = if d.color_index >= 0 && (d.color_index as usize) < 5 {
                        CAPSULE_COLORS[d.color_index as usize]
                    } else {
                        "-"
                    };
                    let nm = names
                        .get(&d.reward_id)
                        .cloned()
                        .unwrap_or_else(|| format!("0x{:08X}", d.reward_id));
                    format!("#{} [{col}] {nm}", d.step)
                })
                .collect::<Vec<_>>()
                .join(" | ");
            println!(
                "  Rang {} (pool 0x{:08X}) -> {summary}",
                tier_idx + 1,
                pool.pool_id
            );
        }
        return 0;
    }

    if let Some(p_str) = pool_arg {
        let pid = match parse_u32_auto(p_str) {
            Ok(v) => v,
            Err(e) => {
                eprintln!("Erreur : {e}");
                return 1;
            }
        };
        let Some(pool) = pools.get(&pid) else {
            eprintln!("Erreur : pool 0x{pid:08X} introuvable");
            return 1;
        };
        let sidx = slot_for_pool(pool);
        let draws = predict_pool(pool, &items, slots[sidx], count);
        println!(
            "\nPool 0x{pid:08X} (slot {sidx}, somme={}) :",
            pool.total_weight()
        );
        for d in draws {
            let rname = names
                .get(&d.reward_id)
                .cloned()
                .unwrap_or_else(|| format!("0x{:08X}", d.reward_id));
            let col = if d.color_index >= 0 && (d.color_index as usize) < 5 {
                CAPSULE_COLORS[d.color_index as usize]
            } else {
                "-"
            };
            println!(
                "  #{:>2}  roll={:>3}/{}  [{col:<6}]  {rname}",
                d.step, d.roll, d.total_weight
            );
        }
        return 0;
    }

    let indices: Vec<usize> = if all_machines {
        (0..machines.len()).collect()
    } else if machine_idx < machines.len() {
        vec![machine_idx]
    } else {
        eprintln!("Erreur : index de machine invalide ({machine_idx})");
        return 1;
    };

    let coin_filter = coin.map(str::to_lowercase);
    for real_idx in indices {
        let machine = &machines[real_idx];
        let mlabel = machine_label(machine.machine_id)
            .map(str::to_string)
            .unwrap_or_else(|| format!("0x{:08X}", machine.machine_id));
        println!(
            "\n=== Machine #{real_idx} : {mlabel} (id=0x{:08X}, {} pièces) ===",
            machine.machine_id,
            machine.coins.len()
        );
        for c in &machine.coins {
            let cname = if c.coin_item_id == 0 {
                format!("Pièces de jeu ({})", c.play_coins)
            } else {
                names
                    .get(&c.coin_item_id)
                    .cloned()
                    .unwrap_or_else(|| format!("0x{:08X}", c.coin_item_id))
            };
            if let Some(f) = &coin_filter {
                if !cname.to_lowercase().contains(f) {
                    continue;
                }
            }
            let Some(pool) = pools.get(&c.pool_id) else {
                continue;
            };
            let sidx = slot_for_pool(pool);
            let draws = predict_pool(pool, &items, slots[sidx], count);
            let summary = draws
                .iter()
                .map(|d| {
                    let col = if d.color_index >= 0 && (d.color_index as usize) < 5 {
                        CAPSULE_COLORS[d.color_index as usize]
                    } else {
                        "-"
                    };
                    let nm = names
                        .get(&d.reward_id)
                        .cloned()
                        .unwrap_or_else(|| format!("0x{:08X}", d.reward_id));
                    format!("#{} [{col}] {nm}", d.step)
                })
                .collect::<Vec<_>>()
                .join(" | ");
            println!(
                "  {cname:<24} (slot {sidx:>2}, pool 0x{:08X}) -> {summary}",
                c.pool_id
            );
        }
    }
    0
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::net::TcpListener;
    use std::thread;

    #[test]
    fn mock_rsp_reads_capsule_slots() {
        let listener = TcpListener::bind("127.0.0.1:0").unwrap();
        let addr = listener.local_addr().unwrap();
        let server = thread::spawn(move || {
            let (mut sock, _) = listener.accept().unwrap();
            let mut buf = [0u8; 256];
            loop {
                let n = sock.read(&mut buf).unwrap_or(0);
                if n == 0 {
                    break;
                }
                let s = String::from_utf8_lossy(&buf[..n]);
                if s.contains("$?#") {
                    sock.write_all(&encode_packet("S05")).unwrap();
                } else if s.contains("$m81524c,4#") {
                    sock.write_all(&encode_packet(&encode_hex(&0x0800_0000u32.to_le_bytes())))
                        .unwrap();
                } else if s.contains("$m8000010,4#") {
                    sock.write_all(&encode_packet(&encode_hex(&0x0800_1000u32.to_le_bytes())))
                        .unwrap();
                } else if s.contains("$m8001004,100#") {
                    let mut chunk = vec![0u8; 256];
                    chunk[0..4].copy_from_slice(&0x1122_3344u32.to_le_bytes());
                    sock.write_all(&encode_packet(&encode_hex(&chunk))).unwrap();
                } else if s.contains("$m8001") {
                    let chunk = vec![0u8; 256];
                    sock.write_all(&encode_packet(&encode_hex(&chunk))).unwrap();
                } else if s.contains("$c#") {
                    break;
                }
            }
        });

        let mut client = GdbRspClient::connect("127.0.0.1", addr.port()).unwrap();
        let (save_obj, slots) = read_capsule_slots(&mut client).unwrap();
        assert_eq!(save_obj, 0x0800_1000);
        assert_eq!(slots.len(), 64);
        assert_eq!(slots[0][0], 0x1122_3344);
        drop(client);
        server.join().unwrap();
    }
}
