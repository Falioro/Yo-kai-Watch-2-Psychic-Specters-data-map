//! `.xq` (`XQ32` / `XSEQ`) bytecode disassembler for Yo-kai Watch 2.
//!
//! Mirrors `tools/xq.py`.

use std::path::Path;

use crate::cfgbin::decode_cp932;
use crate::l5cc::decompress_l5;

pub const HEADER_SIZE: usize = 32;
pub const ARG_INT: u32 = 1;
pub const ARG_HASH: u32 = 2;
pub const ARG_FLOAT: u32 = 3;
pub const ARG_REF: u32 = 4;
pub const ARG_STRING: u32 = 24;
pub const ARG_FUNC_NAME: u32 = 25;

pub fn core_op(cmd: u16) -> Option<&'static str> {
    match cmd {
        10 | 11 => Some("ret"),
        20 => Some("call"),
        30 => Some("jmp_if"),
        31 => Some("jmp"),
        33 => Some("jmp_if_not"),
        100 => Some("mov"),
        120 => Some("not"),
        121 => Some("and"),
        122 => Some("or"),
        152 => Some("fadd"),
        153 => Some("fsub"),
        500 => Some("log"),
        _ => None,
    }
}

#[derive(Debug, Clone)]
pub struct XQFunction {
    pub name: String,
    pub crc32: u32,
    pub inst_start: u16,
    pub inst_end: u16,
    pub sym_start: u16,
    pub sym_count: u16,
    pub nargs: u16,
}

#[derive(Debug, Clone)]
pub struct XQSymbol {
    pub name: String,
    pub crc32: u32,
    pub target_inst: u32,
}

#[derive(Debug, Clone, Copy)]
pub struct XQArg {
    pub kind: u32,
    pub value: u32,
}

#[derive(Debug, Clone, Copy)]
pub struct XQInst {
    pub arg_offset: u16,
    pub arg_count: u16,
    pub dst: u16,
    pub cmd: u16,
    pub extra: u32,
}

#[derive(Debug, Clone)]
pub struct XQScript {
    pub magic: [u8; 4],
    pub var_count: u16,
    pub functions: Vec<XQFunction>,
    pub symbols: Vec<XQSymbol>,
    pub instructions: Vec<XQInst>,
    pub args: Vec<XQArg>,
    pub strings_raw: Vec<u8>,
}

fn read_cstr(buf: &[u8], offset: usize) -> String {
    if offset >= buf.len() {
        return format!("<str@0x{offset:x}>");
    }
    let end = buf[offset..]
        .iter()
        .position(|&b| b == 0)
        .map_or(buf.len(), |r| offset + r);
    decode_cp932(&buf[offset..end])
}

fn u16_le(buf: &[u8], off: usize) -> u16 {
    u16::from_le_bytes(buf[off..off + 2].try_into().unwrap())
}

fn u32_le(buf: &[u8], off: usize) -> u32 {
    u32::from_le_bytes(buf[off..off + 4].try_into().unwrap())
}

pub fn parse(blob: &[u8]) -> Result<XQScript, String> {
    if blob.len() < HEADER_SIZE {
        return Err(format!("fichier trop court ({} octets)", blob.len()));
    }
    let magic: [u8; 4] = blob[0..4].try_into().unwrap();
    if &magic != b"XQ32" && &magic != b"XSEQ" {
        return Err(format!(
            "magie invalide : {:?}",
            String::from_utf8_lossy(&magic)
        ));
    }
    let nfunc = u16_le(blob, 4) as usize;
    let f_off = u16_le(blob, 6) as usize;
    let s_off = u16_le(blob, 8) as usize;
    let nsym = u16_le(blob, 10) as usize;
    let i_off = u16_le(blob, 12) as usize;
    let ninst = u16_le(blob, 14) as usize;
    let a_off = u16_le(blob, 16) as usize;
    let narg = u16_le(blob, 18) as usize;
    let nvar = u16_le(blob, 20);
    let str_off = u16_le(blob, 22) as usize;

    let section = |word_off: usize, expected: usize, label: &str| -> Result<Vec<u8>, String> {
        let byte_off = word_off * 4;
        if byte_off == 0 || byte_off >= blob.len() {
            if expected == 0 {
                return Ok(Vec::new());
            }
            return Err(format!("section {label} hors fichier (0x{byte_off:x})"));
        }
        let raw = decompress_l5(&blob[byte_off..]).map_err(|e| format!("section {label} : {e}"))?;
        if expected > 0 && raw.len() < expected {
            return Err(format!(
                "section {label} tronquée : {} < {expected}",
                raw.len()
            ));
        }
        Ok(raw)
    };

    let str_raw = section(str_off, 0, "strings")?;
    let func_raw = section(f_off, nfunc * 24, "functions")?;
    let sym_raw = section(s_off, nsym * 12, "symbols")?;
    let inst_raw = section(i_off, ninst * 12, "instructions")?;
    let arg_raw = section(a_off, narg * 8, "args")?;

    let mut functions = Vec::with_capacity(nfunc);
    for i in 0..nfunc {
        let b = i * 24;
        functions.push(XQFunction {
            name: read_cstr(&str_raw, u32_le(&func_raw, b) as usize),
            crc32: u32_le(&func_raw, b + 4),
            inst_start: u16_le(&func_raw, b + 8),
            inst_end: u16_le(&func_raw, b + 10),
            sym_start: u16_le(&func_raw, b + 12),
            sym_count: u16_le(&func_raw, b + 14),
            nargs: u16_le(&func_raw, b + 20),
        });
    }
    let mut symbols = Vec::with_capacity(nsym);
    for i in 0..nsym {
        let b = i * 12;
        symbols.push(XQSymbol {
            name: read_cstr(&str_raw, u32_le(&sym_raw, b) as usize),
            crc32: u32_le(&sym_raw, b + 4),
            target_inst: u32_le(&sym_raw, b + 8),
        });
    }
    let mut instructions = Vec::with_capacity(ninst);
    for i in 0..ninst {
        let b = i * 12;
        instructions.push(XQInst {
            arg_offset: u16_le(&inst_raw, b),
            arg_count: u16_le(&inst_raw, b + 2),
            dst: u16_le(&inst_raw, b + 4),
            cmd: u16_le(&inst_raw, b + 6),
            extra: u32_le(&inst_raw, b + 8),
        });
    }
    let mut args = Vec::with_capacity(narg);
    for i in 0..narg {
        let b = i * 8;
        args.push(XQArg {
            kind: u32_le(&arg_raw, b),
            value: u32_le(&arg_raw, b + 4),
        });
    }
    Ok(XQScript {
        magic,
        var_count: nvar,
        functions,
        symbols,
        instructions,
        args,
        strings_raw: str_raw,
    })
}

fn format_float_g(val: f32) -> String {
    if val == 0.0 {
        return if val.is_sign_negative() {
            "-0f".to_string()
        } else {
            "0f".to_string()
        };
    }
    let s = format!("{val:.6}");
    let trimmed = if s.contains('.') {
        s.trim_end_matches('0').trim_end_matches('.')
    } else {
        s.as_str()
    };
    format!("{trimmed}f")
}

pub fn format_arg(script: &XQScript, arg: XQArg) -> String {
    match arg.kind {
        ARG_INT => (arg.value as i32).to_string(),
        ARG_HASH => format!("0x{:08X}", arg.value),
        ARG_FLOAT => format_float_g(f32::from_bits(arg.value)),
        ARG_REF => format!("v{}", arg.value),
        ARG_STRING | ARG_FUNC_NAME => {
            let s = read_cstr(&script.strings_raw, arg.value as usize);
            format!("'{}'", s.replace('\\', "\\\\").replace('\'', "\\'"))
        }
        _ => format!("arg{}(0x{:X})", arg.kind, arg.value),
    }
}

pub fn disassemble(script: &XQScript) -> String {
    let mut lines = Vec::new();
    for fn_info in &script.functions {
        lines.push(format!(
            "func {} (crc=0x{:08X}, inst={}..{}):",
            fn_info.name, fn_info.crc32, fn_info.inst_start, fn_info.inst_end
        ));
        let start = fn_info.inst_start as usize;
        let end = (fn_info.inst_end as usize).min(script.instructions.len());
        for idx in start..end {
            let inst = script.instructions[idx];
            let op = core_op(inst.cmd)
                .map(str::to_string)
                .unwrap_or_else(|| format!("cmd_{:04}", inst.cmd));
            let a_end = (inst.arg_offset as usize + inst.arg_count as usize).min(script.args.len());
            let a_str: Vec<String> = (inst.arg_offset as usize..a_end)
                .map(|j| format_arg(script, script.args[j]))
                .collect();
            lines.push(format!("  [{idx:04}] {op}({})", a_str.join(", ")));
        }
    }
    lines.join("\n")
}

pub fn run_cli(path: &Path) -> i32 {
    let blob = match std::fs::read(path) {
        Ok(b) => b,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    let script = match parse(&blob) {
        Ok(s) => s,
        Err(e) => {
            eprintln!("Erreur : {e}");
            return 1;
        }
    };
    println!("{}", disassemble(&script));
    0
}
