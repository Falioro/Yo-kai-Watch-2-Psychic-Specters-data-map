# Architecture Decisions — `ykw2` (Pure Rust Mirror)

- **ADR-001 (Binary shape):** Single unified CLI binary `ykw2` inside `rust/` with one subcommand per Python tool.
- **ADR-002 (Python coexistence):** `tools/*.py` and `tests/*.py` remain 100% untouched. Zero Python runtime dependency.
- **ADR-003 (Full scope):** All 18 Python modules ported, including native Rust TCP GDB RSP clients for `azahar-crank` and `azahar-inventory` (with mock `TcpListener` loopback tests).
- **ADR-004 (Parity):** Exact byte, stdout, and exit-code parity verified via automated Rust-vs-Python differential tests on synthetic fixtures (no ROMs required).
- **ADR-005 (Dependencies & CI):** Minimal crates only (`clap`, `crc32fast`, `encoding_rs`, `serde_json`). CI job `rust` runs on Ubuntu + Windows (`cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test`).
- **ADR-006 / ADR-007 (Hygiene):** `.gitignore` ignores `rust/target/`. Zero ROMs, `.code` binaries, saves, or keys ever stored (`LEGAL.md`).
- **ADR-008 (Duplication & future `ykw-core` crate):** The three data maps (`ykw1-re-data-map`, `ykw2-re-data-map`, `ykw3-re-data-map`) keep independent Rust crates and Python `tools/` so each repository stays self-contained with zero cross-repo coupling. Core Level-5/3DS format parsers (`lzss`, `l5cc`, `arc0`, `cfgbin`, `xq`, `rng`, `yw_save`, and the TCP GDB RSP client) intentionally overlap for now and must be ported across all three repos when fixed. If cross-game fixes become frequent or a fourth Level-5 title is added, extract those shared layers into a common `ykw-core` crate (or a Cargo workspace monorepo) while keeping per-game schemas and offsets in each data map.
