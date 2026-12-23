use wasm_bindgen::prelude::*;

const TILE: f64 = 32.0;
const BAND: f64 = 8.0;

struct Ring {
    z0: f64,
    // Edges by 8 m band, so long outlines test only the few edges at that height.
    bands: Vec<Vec<[f64; 4]>>,
}

/// Outlines on a tile grid: which one, if any, contains a point.
#[wasm_bindgen]
pub struct Regions {
    rings: Vec<Ring>,
    x0: f64,
    z0: f64,
    cols: usize,
    tiles: Vec<Vec<u32>>,
}

#[wasm_bindgen]
impl Regions {
    /// Records of point count followed by that many x,z pairs.
    #[wasm_bindgen(constructor)]
    pub fn new(mut data: &[f64]) -> Regions {
        let (mut rings, mut boxes) = (Vec::new(), Vec::new());
        while let Some((&count, rest)) = data.split_first() {
            let (points, rest) = rest.split_at(count as usize * 2);
            data = rest;
            let mut b = [f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY];
            for p in points.chunks_exact(2) {
                b = [b[0].min(p[0]), b[1].min(p[1]), b[2].max(p[0]), b[3].max(p[1])];
            }
            let mut bands = vec![Vec::new(); if points.is_empty() { 0 } else { ((b[3] - b[1]) / BAND) as usize + 1 }];
            for i in 0..points.len() / 2 {
                let k = if i == 0 { points.len() / 2 - 1 } else { i - 1 };
                let edge = [points[i * 2], points[i * 2 + 1], points[k * 2], points[k * 2 + 1]];
                let (from, to) = (edge[1].min(edge[3]) - b[1], edge[1].max(edge[3]) - b[1]);
                for band in &mut bands[(from / BAND) as usize..=(to / BAND) as usize] {
                    band.push(edge);
                }
            }
            rings.push(Ring { z0: b[1], bands });
            boxes.push(b);
        }
        let whole = boxes.iter().fold([f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY], |a, b| {
            [a[0].min(b[0]), a[1].min(b[1]), a[2].max(b[2]), a[3].max(b[3])]
        });
        let (x0, z0) = (whole[0], whole[1]);
        let span = |a: f64, b: f64| if b >= a { ((b - a) / TILE) as usize + 1 } else { 0 };
        let (cols, rows) = (span(x0, whole[2]), span(z0, whole[3]));
        let mut tiles = vec![Vec::new(); cols * rows];
        for (n, b) in boxes.iter().enumerate().filter(|(_, b)| b[2] >= b[0]) {
            for j in ((b[1] - z0) / TILE) as usize..=((b[3] - z0) / TILE) as usize {
                for i in ((b[0] - x0) / TILE) as usize..=((b[2] - x0) / TILE) as usize {
                    tiles[j * cols + i].push(n as u32);
                }
            }
        }
        Regions { rings, x0, z0, cols, tiles }
    }

    /// Number of the first outline around the point, or -1.
    pub fn at(&self, x: f64, z: f64) -> i32 {
        let (i, j) = ((x - self.x0) / TILE, (z - self.z0) / TILE);
        if !(i >= 0.0 && j >= 0.0) || i >= self.cols as f64 {
            return -1;
        }
        let Some(tile) = self.tiles.get(j as usize * self.cols + i as usize) else { return -1 };
        for &n in tile {
            let ring = &self.rings[n as usize];
            let v = (z - ring.z0) / BAND;
            if v < 0.0 {
                continue;
            }
            let Some(band) = ring.bands.get(v as usize) else { continue };
            let mut inside = false;
            for [ax, az, bx, bz] in band {
                if (*az > z) != (*bz > z) && x < (bx - ax) * (z - az) / (bz - az) + ax {
                    inside = !inside;
                }
            }
            if inside {
                return n as i32;
            }
        }
        -1
    }
}
