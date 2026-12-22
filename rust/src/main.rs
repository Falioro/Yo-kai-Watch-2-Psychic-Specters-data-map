use std::path::PathBuf;
use std::process::ExitCode;

use clap::{Parser, Subcommand, ValueEnum};

#[derive(Parser)]
#[command(
    name = "ykw2",
    version,
    about = "Pure-Rust CLI mirror of ykw2-re-data-map tools (Yo-kai Watch 2, Nintendo 3DS)"
)]
struct Cli {
    #[command(subcommand)]
    command: Commands,
}

#[derive(ValueEnum, Clone, Copy)]
enum SaveAction {
    Decrypt,
    Encrypt,
}

#[derive(Subcommand)]
enum Commands {
    /// Decompress an L5CC chunk (methods 0-4)
    L5cc {
        input: PathBuf,
        #[arg(short, long)]
        output: Option<PathBuf>,
    },
    /// Decompress the ExeFS `.code` section from an unencrypted `.3ds` ROM
    Lzss {
        rom: PathBuf,
        #[arg(short, long)]
        output: Option<PathBuf>,
    },
    /// Inspect a Level-5 T2b `.cfg.bin` file
    Cfgbin {
        path: PathBuf,
        #[arg(long)]
        tags: bool,
        #[arg(long, default_value_t = 0)]
        dump: usize,
    },
    /// Run reference PRNG (`xorshift` or `lcg`)
    Rng {
        kind: String,
        #[arg(long, default_value = "0")]
        seed: String,
        #[arg(long, default_value_t = 10)]
        count: usize,
        #[arg(long, default_value_t = 0)]
        bound: u32,
    },
    /// Decrypt or encrypt a YWCipher file (e.g. `head.yw`)
    Save {
        #[arg(value_enum)]
        action: SaveAction,
        source: PathBuf,
        destination: PathBuf,
        #[arg(long, default_value = "0")]
        seed: String,
    },
    /// List or extract files from an ARC0 archive (`yw2_a.fa`, `yw2_lg_*.fa`)
    Arc0 {
        #[arg(long)]
        archive: PathBuf,
        #[arg(long)]
        name: Option<String>,
        #[arg(long, default_value = "extracted")]
        out: PathBuf,
        #[arg(long = "preserve-path")]
        preserve_path: bool,
        #[arg(long)]
        list: bool,
        #[arg(long)]
        grep: Option<String>,
    },
    /// Disassemble an `.xq` (`XQ32` / `XSEQ`) script
    Xq { path: PathBuf },
    /// Inspect Crank-a-kai machines and prize pools
    Capsule {
        #[arg(long)]
        dir: PathBuf,
        #[arg(long)]
        machines: bool,
        #[arg(long)]
        pool: Option<String>,
    },
    /// Predict upcoming Crank-a-kai draws for a pool and Xorshift128 state
    CrankPredict {
        #[arg(long)]
        dir: PathBuf,
        #[arg(long)]
        pool: String,
        #[arg(long, num_args = 4, required = true)]
        state: Vec<String>,
        #[arg(long, default_value_t = 10)]
        count: usize,
    },
    /// Inspect Yo-kai stats, resistances, moves, tribes, and evolutions
    Yokai {
        #[arg(long)]
        dir: PathBuf,
        #[arg(long)]
        name: Option<String>,
        #[arg(long)]
        tribe: Option<i32>,
        #[arg(long)]
        evolutions: bool,
    },
    /// Inspect items, fusions, and shops
    Items {
        #[arg(long)]
        dir: PathBuf,
        #[arg(long)]
        archive: Option<PathBuf>,
        #[arg(long)]
        summary: bool,
        #[arg(long)]
        fusions: bool,
        #[arg(long)]
        shops: bool,
    },
    /// Inspect Yo-kai Spots and XPCK `.pck` map archives
    Encounters {
        #[arg(long)]
        dir: Option<PathBuf>,
        #[arg(long)]
        spots: bool,
        #[arg(long)]
        archive: Option<PathBuf>,
        #[arg(long)]
        map: Option<String>,
    },
    /// Inspect quests and quest texts
    Quests {
        #[arg(long)]
        dir: PathBuf,
        #[arg(long)]
        grep: Option<String>,
    },
    /// Inspect side activities and Gym Boss Rush / tournaments
    Activities {
        #[arg(long)]
        dir: PathBuf,
        #[arg(long)]
        summary: bool,
        #[arg(long)]
        gym: bool,
    },
    /// Calculate battle EXP/Money and inspect `battle_ai_0.01.cfg.bin`
    AiRewards {
        #[arg(long)]
        dir: Option<PathBuf>,
        #[arg(long = "base-exp")]
        base_exp: Option<i32>,
        #[arg(long = "base-money")]
        base_money: Option<i32>,
        #[arg(long, default_value_t = 50)]
        level: i32,
    },
    /// Validate extracted `.cfg.bin` files against `data/tables.json`
    Validate {
        #[arg(long)]
        dir: PathBuf,
        #[arg(long)]
        spec: Option<PathBuf>,
    },
    /// Read Crank-a-kai Xorshift128 slots live from Azahar GDB stub (native TCP RSP)
    AzaharCrank {
        #[arg(long, default_value = "127.0.0.1")]
        host: String,
        #[arg(long, default_value_t = 24689)]
        port: u16,
        #[arg(long)]
        dir: Option<PathBuf>,
        #[arg(long, default_value_t = 0)]
        machine: usize,
        #[arg(long = "all-machines")]
        all_machines: bool,
        #[arg(long)]
        coin: Option<String>,
        #[arg(long)]
        pool: Option<String>,
        #[arg(long)]
        oni: bool,
        #[arg(long = "oni-machine")]
        oni_machine: Option<usize>,
        #[arg(long = "dump-slots")]
        dump_slots: bool,
        #[arg(long, default_value_t = 5)]
        count: usize,
    },
    /// Read or edit inventory live from Azahar GDB stub (native TCP RSP)
    AzaharInventory {
        #[arg(long, default_value = "127.0.0.1")]
        host: String,
        #[arg(long, default_value_t = 24689)]
        port: u16,
        #[arg(long)]
        dir: Option<PathBuf>,
        #[arg(long)]
        list: bool,
        #[arg(long)]
        bucket: Option<usize>,
        #[arg(long)]
        search: Option<String>,
        #[arg(long)]
        give: Option<String>,
        #[arg(long, default_value_t = 1)]
        qty: u32,
        #[arg(long)]
        set: bool,
        #[arg(long, default_value_t = 1)]
        level: u8,
        #[arg(long = "dry-run")]
        dry_run: bool,
    },
}

fn main() -> ExitCode {
    let cli = Cli::parse();
    let code = match cli.command {
        Commands::L5cc { input, output } => ykw2::l5cc::run_cli(&input, output.as_deref()),
        Commands::Lzss { rom, output } => ykw2::lzss::run_cli(&rom, output.as_deref()),
        Commands::Cfgbin { path, tags, dump } => ykw2::cfgbin::run_cli(&path, tags, dump),
        Commands::Rng {
            kind,
            seed,
            count,
            bound,
        } => match ykw2::yw_save::parse_u32_auto(&seed) {
            Ok(s) => ykw2::rng::run_cli(&kind, s, count, bound),
            Err(e) => {
                eprintln!("Erreur : {e}");
                2
            }
        },
        Commands::Save {
            action,
            source,
            destination,
            seed,
        } => {
            let s = match ykw2::yw_save::parse_u32_auto(&seed) {
                Ok(v) => v,
                Err(e) => {
                    eprintln!("Erreur : {e}");
                    return ExitCode::from(2);
                }
            };
            let act = match action {
                SaveAction::Decrypt => "decrypt",
                SaveAction::Encrypt => "encrypt",
            };
            ykw2::yw_save::run_cli(act, &source, &destination, s)
        }
        Commands::Arc0 {
            archive,
            name,
            out,
            preserve_path,
            list,
            grep,
        } => ykw2::arc0::run_cli(
            &archive,
            name.as_deref(),
            &out,
            preserve_path,
            list,
            grep.as_deref(),
        ),
        Commands::Xq { path } => ykw2::xq::run_cli(&path),
        Commands::Capsule {
            dir,
            machines,
            pool,
        } => ykw2::capsule::run_cli(&dir, machines, pool.as_deref()),
        Commands::CrankPredict {
            dir,
            pool,
            state,
            count,
        } => ykw2::crank_predict::run_cli(&dir, &pool, &state, count),
        Commands::Yokai {
            dir,
            name,
            tribe,
            evolutions,
        } => ykw2::yokai::run_cli(&dir, name.as_deref(), tribe, evolutions),
        Commands::Items {
            dir,
            archive,
            summary,
            fusions,
            shops,
        } => ykw2::items::run_cli(&dir, archive.as_deref(), summary, fusions, shops),
        Commands::Encounters {
            dir,
            spots,
            archive,
            map,
        } => ykw2::encounters::run_cli(dir.as_deref(), spots, archive.as_deref(), map.as_deref()),
        Commands::Quests { dir, grep } => ykw2::quests::run_cli(&dir, grep.as_deref()),
        Commands::Activities { dir, summary, gym } => ykw2::activities::run_cli(&dir, summary, gym),
        Commands::AiRewards {
            dir,
            base_exp,
            base_money,
            level,
        } => ykw2::ai_rewards::run_cli(dir.as_deref(), base_exp, base_money, level),
        Commands::Validate { dir, spec } => ykw2::validate::run_cli(&dir, spec.as_deref()),
        Commands::AzaharCrank {
            host,
            port,
            dir,
            machine,
            all_machines,
            coin,
            pool,
            oni,
            oni_machine,
            dump_slots,
            count,
        } => ykw2::azahar_crank::run_cli(
            &host,
            port,
            dir.as_deref(),
            machine,
            all_machines,
            coin.as_deref(),
            pool.as_deref(),
            oni,
            oni_machine,
            dump_slots,
            count,
        ),
        Commands::AzaharInventory {
            host,
            port,
            dir,
            list,
            bucket,
            search,
            give,
            qty,
            set,
            level,
            dry_run,
        } => ykw2::azahar_inventory::run_cli(
            &host,
            port,
            dir.as_deref(),
            list,
            bucket,
            search.as_deref(),
            give.as_deref(),
            qty,
            set,
            level,
            dry_run,
        ),
    };
    ExitCode::from(code as u8)
}
