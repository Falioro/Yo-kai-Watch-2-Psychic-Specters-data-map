//! Reference PRNGs for Yo-kai Watch 2 (`Xorshift128` & `LCG`).
//!
//! Mirrors `tools/rng.py`.

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Xorshift128 {
    pub state: [u32; 4],
}

impl Xorshift128 {
    pub fn new(x: u32, y: u32, z: u32, w: u32) -> Self {
        Self {
            state: [x, y, z, w],
        }
    }

    pub fn from_seed(seed: u32) -> Self {
        let mut s = [0u32; 4];
        s[0] = seed;
        for i in 1..4 {
            let prev = s[i - 1];
            s[i] = 0x6C07_8965u32
                .wrapping_mul(prev ^ (prev >> 30))
                .wrapping_add(i as u32);
        }
        Self { state: s }
    }

    pub fn next_u32(&mut self) -> u32 {
        let [x, y, z, w] = self.state;
        let mut t = x ^ (x << 11);
        t ^= t >> 8;
        let new_w = (w ^ (w >> 19)) ^ t;
        self.state = [y, z, w, new_w];
        new_w
    }

    pub fn next_mod(&mut self, bound: u32) -> u32 {
        let val = self.next_u32();
        if bound == 0 {
            val
        } else {
            val % bound
        }
    }

    pub fn next_float(&mut self, scale: f32) -> f32 {
        let raw24 = self.next_u32() & 0x00FF_FFFF;
        let factor = f32::from_bits(0x3380_0001);
        (raw24 as f32) * factor * scale
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Lcg {
    pub state: u32,
}

impl Lcg {
    pub const MULT: u32 = 0x0019_660D;
    pub const INC: u32 = 0x3C6E_F35F;

    pub fn new(state: u32) -> Self {
        Self { state }
    }

    pub fn next_u16(&mut self) -> u16 {
        self.state = self.state.wrapping_mul(Self::MULT).wrapping_add(Self::INC);
        (self.state >> 16) as u16
    }
}

pub fn run_cli(kind: &str, seed: u32, count: usize, bound: u32) -> i32 {
    match kind {
        "xorshift" => {
            let mut rng = Xorshift128::from_seed(seed);
            for i in 0..count {
                println!("{i}: {}", rng.next_mod(bound));
            }
            0
        }
        "lcg" => {
            let mut rng = Lcg::new(seed);
            for i in 0..count {
                println!("{i}: {}", rng.next_u16());
            }
            0
        }
        other => {
            eprintln!("Erreur : PRNG inconnu '{other}' (xorshift|lcg)");
            2
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn xorshift_and_lcg_deterministic() {
        let mut x = Xorshift128::from_seed(1);
        let a = x.next_u32();
        let b = x.next_u32();
        assert_ne!(a, b);
        let mut l = Lcg::new(0);
        assert_eq!(l.next_u16(), (Lcg::INC >> 16) as u16);
    }
}
