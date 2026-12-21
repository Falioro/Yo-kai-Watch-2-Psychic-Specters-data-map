# Migration Map — `Yo-kai-Watch-2-Psychic-Specters-data-map` → `ykw2`

| Wave | Python Tool | Rust Module | Subcommand | Status | Parity & Tests |
|---|---|---|---|---|---|
| 1 | `tools/l5cc.py` | `src/l5cc.rs` | `ykw2 l5cc` | done | 1 unit + used by `parity_cfgbin_arc0_xq` |
| 1 | `tools/lzss.py` | `src/lzss.rs` | `ykw2 lzss` | done | `parity_save_and_lzss` (bit-identical) |
| 1 | `tools/cfgbin.py` | `src/cfgbin.rs` | `ykw2 cfgbin` | done | `parity_cfgbin_arc0_xq` (exact stdout + exit) |
| 1 | `tools/rng.py` | `src/rng.rs` | `ykw2 rng` | done | 1 unit + used by `crank_predict` |
| 1 | `tools/yw_save.py` | `src/yw_save.rs` | `ykw2 save` | done | 1 unit (>64K) + `parity_save_and_lzss` (bit-identical) |
| 1 | `tools/arc0_extract.py` | `src/arc0.rs` | `ykw2 arc0` | done | `parity_cfgbin_arc0_xq` (exact stdout + exit) |
| 1 | `tools/xq.py` | `src/xq.rs` | `ykw2 xq` | done | `parity_cfgbin_arc0_xq` (exact stdout + exit) |
| 2 | `tools/capsule.py` | `src/capsule.rs` | `ykw2 capsule` | done | `parity_capsule_crank_quests_activities_ai_validate` |
| 2 | `tools/crank_predict.py` | `src/crank_predict.rs` | `ykw2 crank-predict` | done | `parity_capsule_crank_quests_activities_ai_validate` |
| 2 | `tools/yokai.py` | `src/yokai.rs` | `ykw2 yokai` | done | compiled, clippy clean |
| 2 | `tools/items.py` | `src/items.rs` | `ykw2 items` | done | `parity_capsule_crank_quests_activities_ai_validate` |
| 2 | `tools/encounters.py` | `src/encounters.rs` | `ykw2 encounters` | done | `parity_capsule_crank_quests_activities_ai_validate` |
| 2 | `tools/quests.py` | `src/quests.rs` | `ykw2 quests` | done | `parity_capsule_crank_quests_activities_ai_validate` |
| 2 | `tools/activities.py` | `src/activities.rs` | `ykw2 activities` | done | `parity_capsule_crank_quests_activities_ai_validate` |
| 2 | `tools/ai_rewards.py` | `src/ai_rewards.rs` | `ykw2 ai-rewards` | done | `parity_capsule_crank_quests_activities_ai_validate` |
| 2 | `tools/validate.py` | `src/validate.rs` | `ykw2 validate` | done | `parity_capsule_crank_quests_activities_ai_validate` |
| 3 | `tools/azahar_crank.py` | `src/azahar_crank.rs` | `ykw2 azahar-crank` | done | 1 mock TCP RSP loopback unit test |
| 3 | `tools/azahar_inventory.py` | `src/azahar_inventory.rs` | `ykw2 azahar-inventory` | done | 1 unit test (handle/bitmap) |

**Verification summary:**
- `cargo fmt --check` — pass
- `cargo clippy --all-targets -- -D warnings` — pass (0 warnings)
- `cargo test` — `5` unit tests + `3` multi-tool differential parity suites passed (`0` failed)
- `python -W error::ResourceWarning -m unittest discover -s tests` — `64` tests OK (`13` skipped, `tools/` and `tests/` untouched)
