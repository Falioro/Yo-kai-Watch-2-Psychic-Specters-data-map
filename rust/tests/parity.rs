//! Differential parity tests comparing pure-Rust `ykw2` against `tools/*.py`
//! on synthetic temporary fixtures (no ROMs or game assets required).

use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Output};
use std::sync::atomic::{AtomicUsize, Ordering};

static COUNTER: AtomicUsize = AtomicUsize::new(0);

struct TempDir(PathBuf);

impl TempDir {
    fn new(prefix: &str) -> Self {
        let id = COUNTER.fetch_add(1, Ordering::Relaxed);
        let dir =
            std::env::temp_dir().join(format!("ykw2_parity_{prefix}_{}_{id}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        Self(dir)
    }
    fn path(&self) -> &Path {
        &self.0
    }
}

impl Drop for TempDir {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

fn repo_root() -> PathBuf {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .unwrap()
        .to_path_buf()
}

fn python_exe() -> &'static str {
    for cand in ["python", "python3"] {
        if Command::new(cand).arg("--version").output().is_ok() {
            return cand;
        }
    }
    panic!("python not found in PATH");
}

fn run_rs(args: &[&str]) -> Output {
    Command::new(env!("CARGO_BIN_EXE_ykw2"))
        .args(args)
        .output()
        .unwrap()
}

fn run_py(script: &str, args: &[&str]) -> Output {
    Command::new(python_exe())
        .env("PYTHONUTF8", "1")
        .env("PYTHONIOENCODING", "utf-8")
        .arg(repo_root().join("tools").join(script))
        .args(args)
        .output()
        .unwrap()
}

fn norm(b: &[u8]) -> String {
    String::from_utf8_lossy(b).replace("\r\n", "\n")
}

fn assert_parity(name: &str, py: &Output, rs: &Output) {
    assert_eq!(
        rs.status.code(),
        py.status.code(),
        "[{name}] exit code mismatch\npy stderr: {}\nrs stderr: {}",
        norm(&py.stderr),
        norm(&rs.stderr)
    );
    assert_eq!(
        norm(&rs.stdout),
        norm(&py.stdout),
        "[{name}] stdout mismatch\n--- PY ---\n{}\n--- RS ---\n{}",
        norm(&py.stdout),
        norm(&rs.stdout)
    );
}

fn l5_raw(data: &[u8]) -> Vec<u8> {
    let mut out = ((data.len() as u32) << 3).to_le_bytes().to_vec();
    out.extend_from_slice(data);
    out
}

/// Builds a valid T2b CfgBin with string table, key table, and footer.
fn build_t2b(nodes: &[(&str, Vec<(u8, u32)>)], strings: &[u8], utf8: bool) -> Vec<u8> {
    let mut body = Vec::new();
    let mut unique_names: Vec<&str> = Vec::new();
    for (name, fields) in nodes {
        if !unique_names.contains(name) {
            unique_names.push(name);
        }
        body.extend_from_slice(&crc32fast::hash(name.as_bytes()).to_le_bytes());
        let n = fields.len();
        let type_bytes = (1 + n.div_ceil(4)).div_ceil(4) * 4;
        let mut desc = vec![0xFFu8; type_bytes];
        desc[0] = n as u8;
        for (i, &(ft, _)) in fields.iter().enumerate() {
            let bi = 1 + i / 4;
            let sh = (i % 4) * 2;
            desc[bi] &= !(3 << sh);
            desc[bi] |= (ft & 3) << sh;
        }
        body.extend_from_slice(&desc);
        for &(_, v) in fields {
            body.extend_from_slice(&v.to_le_bytes());
        }
    }
    let mut buf = Vec::new();
    let str_off = 0x10 + body.len();
    buf.extend_from_slice(&(nodes.len() as u32).to_le_bytes());
    buf.extend_from_slice(&(str_off as u32).to_le_bytes());
    buf.extend_from_slice(&(strings.len() as u32).to_le_bytes());
    let str_cnt = strings.iter().filter(|&&b| b == 0).count() as u32;
    buf.extend_from_slice(&str_cnt.to_le_bytes());
    buf.extend_from_slice(&body);
    buf.extend_from_slice(strings);
    while !buf.len().is_multiple_of(16) {
        buf.push(0);
    }
    // Key table
    let mut key_strs = Vec::new();
    let mut key_recs = Vec::new();
    for name in &unique_names {
        let rel = key_strs.len() as u32;
        key_strs.extend_from_slice(name.as_bytes());
        key_strs.push(0);
        key_recs.extend_from_slice(&crc32fast::hash(name.as_bytes()).to_le_bytes());
        key_recs.extend_from_slice(&rel.to_le_bytes());
    }
    let k_str_off = 0x10 + key_recs.len();
    let mut key_tbl = Vec::new();
    let k_len = k_str_off + key_strs.len();
    key_tbl.extend_from_slice(&(k_len as u32).to_le_bytes());
    key_tbl.extend_from_slice(&(unique_names.len() as u32).to_le_bytes());
    key_tbl.extend_from_slice(&(k_str_off as u32).to_le_bytes());
    key_tbl.extend_from_slice(&(key_strs.len() as u32).to_le_bytes());
    key_tbl.extend_from_slice(&key_recs);
    key_tbl.extend_from_slice(&key_strs);
    buf.extend_from_slice(&key_tbl);
    while buf.len() < 0x10 {
        buf.push(0);
    }
    let mut footer = [0u8; 0x10];
    footer[0..4].copy_from_slice(&ykw2::cfgbin::FOOTER_MAGIC.to_le_bytes());
    if utf8 {
        footer[5] = 1; // buf[len - 0x0B]
    }
    buf.extend_from_slice(&footer);
    buf
}

#[test]
fn parity_save_and_lzss() {
    let td = TempDir::new("save_lzss");
    let plain = td.path().join("plain.bin");
    let py_enc = td.path().join("py.yw");
    let rs_enc = td.path().join("rs.yw");
    let py_dec = td.path().join("py_dec.bin");
    let rs_dec = td.path().join("rs_dec.bin");
    let data: Vec<u8> = (0..1024).map(|i| (i * 29) as u8).collect();
    fs::write(&plain, &data).unwrap();

    let py = run_py(
        "yw_save.py",
        &[
            "encrypt",
            plain.to_str().unwrap(),
            py_enc.to_str().unwrap(),
            "--seed",
            "0x2468ACE0",
        ],
    );
    let rs = run_rs(&[
        "save",
        "encrypt",
        plain.to_str().unwrap(),
        rs_enc.to_str().unwrap(),
        "--seed",
        "0x2468ACE0",
    ]);
    assert_eq!(rs.status.code(), Some(0));
    assert_eq!(py.status.code(), Some(0));
    assert_eq!(fs::read(&rs_enc).unwrap(), fs::read(&py_enc).unwrap());

    let py_d = run_py(
        "yw_save.py",
        &[
            "decrypt",
            py_enc.to_str().unwrap(),
            py_dec.to_str().unwrap(),
        ],
    );
    let rs_d = run_rs(&[
        "save",
        "decrypt",
        rs_enc.to_str().unwrap(),
        rs_dec.to_str().unwrap(),
    ]);
    assert_eq!(rs_d.status.code(), Some(0));
    assert_eq!(py_d.status.code(), Some(0));
    assert_eq!(fs::read(&rs_dec).unwrap(), fs::read(&py_dec).unwrap());

    // Synthetic .3ds ROM for lzss
    let mut payload = vec![0x03, 0x30, b'A', b'B', b'C', b'D', b'E', b'F', 0x02];
    let total_len = payload.len() + 8;
    payload.extend_from_slice(&((8u32 << 24) | total_len as u32).to_le_bytes());
    payload.extend_from_slice(&3u32.to_le_bytes());
    let mut rom = vec![0u8; 0x2C00 + payload.len() + 0x100];
    rom[0x100..0x104].copy_from_slice(b"NCSD");
    rom[0x120..0x124].copy_from_slice(&0x10u32.to_le_bytes());
    rom[0x2100..0x2104].copy_from_slice(b"NCCH");
    rom[0x21A0..0x21A4].copy_from_slice(&5u32.to_le_bytes());
    rom[0x2A00..0x2A05].copy_from_slice(b".code");
    rom[0x2A0C..0x2A10].copy_from_slice(&(payload.len() as u32).to_le_bytes());
    rom[0x2C00..0x2C00 + payload.len()].copy_from_slice(&payload);
    let rom_path = td.path().join("synth.3ds");
    let py_code = td.path().join("py_code.bin");
    let rs_code = td.path().join("rs_code.bin");
    fs::write(&rom_path, &rom).unwrap();
    let py_l = run_py(
        "lzss.py",
        &[rom_path.to_str().unwrap(), "-o", py_code.to_str().unwrap()],
    );
    let rs_l = run_rs(&[
        "lzss",
        rom_path.to_str().unwrap(),
        "-o",
        rs_code.to_str().unwrap(),
    ]);
    assert_eq!(rs_l.status.code(), Some(0));
    assert_eq!(py_l.status.code(), Some(0));
    assert_eq!(fs::read(&rs_code).unwrap(), fs::read(&py_code).unwrap());
}

#[test]
fn parity_cfgbin_arc0_xq() {
    let td = TempDir::new("core");
    let cfg = build_t2b(&[("SAMPLE_NODE", vec![(1, 42), (0, 0)])], b"hello\0", true);
    let cfg_path = td.path().join("sample.cfg.bin");
    fs::write(&cfg_path, &cfg).unwrap();
    let py = run_py("cfgbin.py", &[cfg_path.to_str().unwrap(), "--dump", "5"]);
    let rs = run_rs(&["cfgbin", cfg_path.to_str().unwrap(), "--dump", "5"]);
    assert_parity("cfgbin", &py, &rs);

    // ARC0
    let dname = b"data/";
    let fname = b"a.bin";
    let mut names = Vec::new();
    names.extend_from_slice(dname);
    names.push(0);
    let f_off = names.len();
    names.extend_from_slice(fname);
    names.push(0);
    let mut dirs = Vec::new();
    dirs.extend_from_slice(&crc32fast::hash(dname).to_le_bytes());
    dirs.extend_from_slice(&0u16.to_le_bytes());
    dirs.extend_from_slice(&0u16.to_le_bytes());
    dirs.extend_from_slice(&0u16.to_le_bytes());
    dirs.extend_from_slice(&1u16.to_le_bytes());
    dirs.extend_from_slice(&0u32.to_le_bytes());
    dirs.extend_from_slice(&0u32.to_le_bytes());
    let mut entries = Vec::new();
    entries.extend_from_slice(&crc32fast::hash(fname).to_le_bytes());
    entries.extend_from_slice(&(f_off as u32).to_le_bytes());
    entries.extend_from_slice(&0u32.to_le_bytes());
    entries.extend_from_slice(&(cfg.len() as u32).to_le_bytes());
    let ld = l5_raw(&dirs);
    let le = l5_raw(&entries);
    let ln = l5_raw(&names);
    let d_off = 0x48usize;
    let e_off = d_off + ld.len();
    let n_off = e_off + le.len();
    let data_off = n_off + ln.len();
    let mut arc = vec![0u8; 0x48];
    arc[0..4].copy_from_slice(b"ARC0");
    for (i, v) in [d_off, e_off, e_off, n_off, data_off, 0, 1]
        .iter()
        .enumerate()
    {
        arc[4 + i * 4..8 + i * 4].copy_from_slice(&(*v as u32).to_le_bytes());
    }
    arc.extend_from_slice(&ld);
    arc.extend_from_slice(&le);
    arc.extend_from_slice(&ln);
    arc.extend_from_slice(&cfg);
    let arc_path = td.path().join("test.fa");
    fs::write(&arc_path, &arc).unwrap();
    let py = run_py(
        "arc0_extract.py",
        &["--archive", arc_path.to_str().unwrap(), "--list"],
    );
    let rs = run_rs(&["arc0", "--archive", arc_path.to_str().unwrap(), "--list"]);
    assert_parity("arc0_list", &py, &rs);

    // XQ32
    let strs = b"main\0ok\0".to_vec();
    let mut funcs = vec![0u8; 24];
    funcs[4..8].copy_from_slice(&0x1234_5678u32.to_le_bytes());
    funcs[10..12].copy_from_slice(&1u16.to_le_bytes());
    let mut insts = vec![0u8; 12];
    insts[2..4].copy_from_slice(&1u16.to_le_bytes());
    insts[6..8].copy_from_slice(&10u16.to_le_bytes());
    let mut args = vec![0u8; 8];
    args[0..4].copy_from_slice(&24u32.to_le_bytes());
    args[4..8].copy_from_slice(&5u32.to_le_bytes());
    let mut xq = vec![0u8; 32];
    let push = |b: &mut Vec<u8>, raw: &[u8]| -> u16 {
        while !b.len().is_multiple_of(4) {
            b.push(0);
        }
        let w = (b.len() / 4) as u16;
        b.extend_from_slice(&l5_raw(raw));
        w
    };
    let fo = push(&mut xq, &funcs);
    let so = push(&mut xq, &[]);
    let io = push(&mut xq, &insts);
    let ao = push(&mut xq, &args);
    let sto = push(&mut xq, &strs);
    xq[0..4].copy_from_slice(b"XQ32");
    for (i, v) in [1u16, fo, so, 0, io, 1, ao, 1, 0, sto].iter().enumerate() {
        xq[4 + i * 2..6 + i * 2].copy_from_slice(&v.to_le_bytes());
    }
    let xq_path = td.path().join("test.xq");
    fs::write(&xq_path, &xq).unwrap();
    let py = run_py("xq.py", &[xq_path.to_str().unwrap()]);
    let rs = run_rs(&["xq", xq_path.to_str().unwrap()]);
    assert_parity("xq", &py, &rs);
}

#[test]
fn parity_capsule_crank_quests_activities_ai_validate() {
    let td = TempDir::new("systems");
    let cap_cfg = build_t2b(
        &[
            (
                "CAPSULE_ITEM_INFO",
                vec![
                    (1, 1),
                    (1, 0),
                    (1, 0xAAAA),
                    (1, 0),
                    (1, 0),
                    (1, 0),
                    (1, 20),
                    (1, 20),
                    (1, 20),
                    (1, 20),
                    (1, 20),
                ],
            ),
            ("CAPSULE_RATE_INFO", vec![(1, 0x4742_B5C2), (1, 1)]),
            (
                "CAPSULE_RATE_INFO_DATA",
                vec![(1, 1), (1, 100), (1, 0), (1, 0)],
            ),
        ],
        b"",
        true,
    );
    let mac_cfg = build_t2b(
        &[
            ("CAPSULE_MACHINE_CONFIG_INFO", vec![(1, 0x63CB_0BBA)]),
            (
                "CAPSULE_MACHINE_CONFIG_INFO_DATA",
                vec![(1, 0), (1, 10), (1, 0x4742_B5C2), (1, 0)],
            ),
        ],
        b"",
        true,
    );
    let q_cfg = build_t2b(
        &[
            (
                "QUEST_CONFIG",
                vec![
                    (1, 0x111),
                    (1, 1),
                    (1, 5),
                    (1, 0),
                    (1, 0),
                    (1, 0x222),
                    (1, 0),
                    (1, 2),
                    (1, 0),
                    (1, 0),
                    (1, 0),
                    (1, 0),
                    (1, 0),
                    (1, 0),
                    (1, 0),
                    (1, 0),
                    (1, 0),
                ],
            ),
            ("QUEST_PHASE", vec![(1, 0)]),
            ("QUEST_RSLT_ITEM", vec![(1, 0)]),
        ],
        b"",
        true,
    );
    let spot_cfg = build_t2b(
        &[("YS_DATA", vec![(1, 1)]), ("YS_YOKAI", vec![(1, 2)])],
        b"",
        true,
    );
    let ai_cfg = build_t2b(
        &[
            ("BTL_AI_GAMBIT_INFO", vec![(1, 0)]),
            (
                "BTL_AI_GAMBIT_DATA",
                vec![(1, 0x1234), (1, 100), (1, 150), (1, 50), (1, 25), (1, 0)],
            ),
        ],
        b"",
        true,
    );
    let gym_cfg = build_t2b(
        &[
            (
                "GYM_BOSS_RUSH_INFO",
                vec![(1, 1), (0, 0), (1, 0), (1, 10), (1, 100)],
            ),
            (
                "GYM_TOURNAMENT_INFO",
                vec![(1, 1), (1, 0), (0, 5), (1, 0), (1, 20), (1, 200)],
            ),
        ],
        b"Rush\0Tour\0",
        true,
    );
    let item_cfg = build_t2b(
        &[(
            "ITEM_CONSUME",
            vec![
                (1, 0x5555),
                (1, 1),
                (1, 0),
                (1, 0),
                (1, 0),
                (1, 0),
                (1, 99),
                (1, 0),
                (1, 0),
                (1, 0),
                (1, 10),
                (1, 20),
            ],
        )],
        b"",
        true,
    );
    let comb_cfg = build_t2b(
        &[(
            "COMBINE_INFO",
            vec![
                (1, 0),
                (1, 1),
                (1, 1),
                (1, 2),
                (1, 0),
                (1, 3),
                (1, 4),
                (1, 0),
            ],
        )],
        b"",
        true,
    );

    fs::write(td.path().join("capsule_config_0.03.cfg.bin"), &cap_cfg).unwrap();
    fs::write(
        td.path().join("capsule_machine_config_0.03.cfg.bin"),
        &mac_cfg,
    )
    .unwrap();
    fs::write(td.path().join("quest_config_0.06b.cfg.bin"), &q_cfg).unwrap();
    fs::write(td.path().join("yokaispot_common_0.03c.cfg.bin"), &spot_cfg).unwrap();
    fs::write(td.path().join("battle_ai_0.01.cfg.bin"), &ai_cfg).unwrap();
    fs::write(td.path().join("gym_config_0.03d.cfg.bin"), &gym_cfg).unwrap();
    fs::write(td.path().join("item_config_0.04b.cfg.bin"), &item_cfg).unwrap();
    fs::write(td.path().join("combine_config.cfg.bin"), &comb_cfg).unwrap();

    let d = td.path().to_str().unwrap();
    assert_parity(
        "capsule_machines",
        &run_py("capsule.py", &["--dir", d, "--machines"]),
        &run_rs(&["capsule", "--dir", d, "--machines"]),
    );
    assert_parity(
        "capsule_pool",
        &run_py("capsule.py", &["--dir", d, "--pool", "0x4742B5C2"]),
        &run_rs(&["capsule", "--dir", d, "--pool", "0x4742B5C2"]),
    );
    assert_parity(
        "crank_predict",
        &run_py(
            "crank_predict.py",
            &[
                "--dir",
                d,
                "--pool",
                "0x4742B5C2",
                "--state",
                "0x6C078966",
                "0xDD5254A5",
                "0xB9523B81",
                "0x03DF95B3",
                "--count",
                "3",
            ],
        ),
        &run_rs(&[
            "crank-predict",
            "--dir",
            d,
            "--pool",
            "0x4742B5C2",
            "--state",
            "0x6C078966",
            "0xDD5254A5",
            "0xB9523B81",
            "0x03DF95B3",
            "--count",
            "3",
        ]),
    );
    assert_parity(
        "quests",
        &run_py("quests.py", &["--dir", d]),
        &run_rs(&["quests", "--dir", d]),
    );
    assert_parity(
        "encounters_spots",
        &run_py("encounters.py", &["--dir", d, "--spots"]),
        &run_rs(&["encounters", "--dir", d, "--spots"]),
    );
    assert_parity(
        "ai_rewards",
        &run_py(
            "ai_rewards.py",
            &[
                "--dir",
                d,
                "--base-exp",
                "50",
                "--base-money",
                "90",
                "--level",
                "40",
            ],
        ),
        &run_rs(&[
            "ai-rewards",
            "--dir",
            d,
            "--base-exp",
            "50",
            "--base-money",
            "90",
            "--level",
            "40",
        ]),
    );
    assert_parity(
        "activities_gym",
        &run_py("activities.py", &["--dir", d, "--gym"]),
        &run_rs(&["activities", "--dir", d, "--gym"]),
    );
    assert_parity(
        "items_summary",
        &run_py("items.py", &["--dir", d, "--summary"]),
        &run_rs(&["items", "--dir", d, "--summary"]),
    );
    assert_parity(
        "items_fusions",
        &run_py("items.py", &["--dir", d, "--fusions"]),
        &run_rs(&["items", "--dir", d, "--fusions"]),
    );

    // validate
    let spec_path = td.path().join("tables.json");
    let spec = format!(
        r#"{{"tables":[{{"file":"yokaispot_common_0.03c.cfg.bin","size":{},"nodes":2,"string_table_offset":{},"encoding":"utf-8","tags":{{"YS_DATA":{{"count":1,"fields":1,"stride":12}}}}}}]}}"#,
        spot_cfg.len(),
        u32::from_le_bytes(spot_cfg[4..8].try_into().unwrap())
    );
    fs::write(&spec_path, spec).unwrap();
    assert_parity(
        "validate",
        &run_py(
            "validate.py",
            &["--dir", d, "--spec", spec_path.to_str().unwrap()],
        ),
        &run_rs(&[
            "validate",
            "--dir",
            d,
            "--spec",
            spec_path.to_str().unwrap(),
        ]),
    );
}
