# Architecture Decisions — `ykw2` (Pure Rust Mirror)

- **ADR-001 (Binary shape):** Single unified CLI binary `ykw2` inside `rust/` with one subcommand per Python tool.
- **ADR-002 (Python coexistence):** `tools/*.py` and `tests/*.py` remain 100% untouched. Zero Python runtime dependency.
- **ADR-003 (Full scope):** All 18 Python modules ported, including native Rust TCP GDB RSP clients for `azahar-crank` and `azahar-inventory` (with mock `TcpListener` loopback tests).
- **ADR-004 (Parity):** Exact byte, stdout, and exit-code parity verified via automated Rust-vs-Python differential tests on synthetic fixtures (no ROMs required).
- **ADR-005 (Dependencies & CI):** Minimal crates only (`clap`, `crc32fast`, `encoding_rs`, `serde_json`). CI job `rust` runs on Ubuntu + Windows (`cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test`).
- **ADR-006 / ADR-007 (Hygiene):** `.gitignore` ignores `rust/target/`. Zero ROMs, `.code` binaries, saves, or keys ever stored (`LEGAL.md`).
