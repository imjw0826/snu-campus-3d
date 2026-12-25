use crate::solids::{inside, near_ring};
use wasm_bindgen::prelude::*;

/// Obstacles and ways on a 1 m grid, and the cheapest line between them.
#[wasm_bindgen]
pub struct Routes {
    x0: f64,
    z0: f64,
    w: usize,
    h: usize,
    block: Vec<u8>,
    owner: Vec<i32>,
    cost: Vec<f32>,
    from: Vec<i32>,
    stamp: Vec<u32>,
    run: u32,
}

#[wasm_bindgen]
impl Routes {
    #[wasm_bindgen(constructor)]
    pub fn new(x0: f64, z0: f64, w: usize, h: usize) -> Routes {
        let n = w * h;
        Routes { x0, z0, w, h, block: vec![0; n], owner: vec![0; n], cost: vec![0.0; n], from: vec![0; n], stamp: vec![0; n], run: 0 }
    }

    /// Cell of a point, or -1 outside the grid.
    pub fn id(&self, x: f64, z: f64) -> i32 {
        let (i, j) = ((x - self.x0).floor(), (z - self.z0).floor());
        if i < 1.0 || j < 1.0 || i >= self.w as f64 - 1.0 || j >= self.h as f64 - 1.0 {
            return -1;
        }
        (j as usize * self.w + i as usize) as i32
    }

    pub fn blocked(&self, id: usize) -> u8 {
        self.block[id]
    }

    pub fn owner(&self, id: usize) -> i32 {
        self.owner[id]
    }

    /// Mark the cells in or within `grow` metres of an open ring.
    pub fn fill(&mut self, ring: &[f64], grow: f64, value: u8) {
        let mut b = [f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY];
        for p in ring.chunks_exact(2) {
            b = [b[0].min(p[0]), b[1].min(p[1]), b[2].max(p[0]), b[3].max(p[1])];
        }
        let from = |v: f64| v.floor().max(0.0) as usize;
        let to = |v: f64, n: usize| v.min(n as f64 - 1.0);
        let (i1, j1) = (to(b[2] + grow - self.x0, self.w), to(b[3] + grow - self.z0, self.h));
        let mut j = from(b[1] - grow - self.z0);
        while j as f64 <= j1 {
            let mut i = from(b[0] - grow - self.x0);
            while i as f64 <= i1 {
                let (x, z) = (self.x0 + i as f64 + 0.5, self.z0 + j as f64 + 0.5);
                if inside(x, z, ring) || grow > 0.0 && near_ring(x, z, ring, grow) {
                    self.block[j * self.w + i] = value;
                }
                i += 1;
            }
            j += 1;
        }
    }

    /// Give the cells under a way to that way.
    pub fn own(&mut self, line: &[f64], half: f64, label: i32) {
        let r = (half - 0.4).floor().max(0.0) as i32;
        for k in 1..line.len() / 2 {
            let (ax, az) = (line[k * 2 - 2], line[k * 2 - 1]);
            let (dx, dz) = (line[k * 2] - ax, line[k * 2 + 1] - az);
            let n = (dx * dx + dz * dz).sqrt().ceil().max(1.0);
            for s in 0..=n as usize {
                let (x, z) = (ax + dx * s as f64 / n, az + dz * s as f64 / n);
                for u in -r..=r {
                    for v in -r..=r {
                        let id = self.id(x + u as f64, z + v as f64);
                        if id >= 0 {
                            self.owner[id as usize] = label;
                        }
                    }
                }
            }
        }
    }

    /// Steps, columns and canopies of a finished model are obstacles too.
    pub fn stamp(&mut self, bits: &[u8], n: usize, x0: f64, z0: f64, cell: f64) {
        for (k, _) in bits.iter().enumerate().filter(|(_, b)| **b != 0) {
            let id = self.id(x0 + ((k % n) as f64 + 0.5) * cell, z0 + ((k / n) as f64 + 0.5) * cell);
            if id >= 0 {
                self.block[id as usize] = 1;
            }
        }
    }

    /// Cheapest line to the cell `target`, or, when that is negative, to any
    /// way whose label is set in `accept`. Empty when there is none.
    pub fn find(&mut self, x: f64, z: f64, target: i32, accept: &[u8], limit: f64, within: f64) -> Vec<f64> {
        let first = self.id(x, z);
        if first < 0 {
            return Vec::new();
        }
        self.run += 1;
        let (run, w) = (self.run, self.w);
        let start = first as usize;
        self.stamp[start] = run;
        self.cost[start] = 0.0;
        self.from[start] = -1;
        let mut heap = vec![(0.0, start)];
        while let Some((d, id)) = pop(&mut heap) {
            if d > self.cost[id] as f64 {
                continue;
            }
            if d > limit {
                break;
            }
            let reached = if target >= 0 {
                id == target as usize
            } else {
                accept.get(self.owner[id] as usize).is_some_and(|a| *a != 0)
            };
            if id != start && reached {
                return self.pull(id, x, z);
            }
            for v in -1isize..=1 {
                for u in -1isize..=1 {
                    if u == 0 && v == 0 {
                        continue;
                    }
                    let n = (id as isize + v * w as isize + u) as usize;
                    let column = n % w;
                    if column < 1 || column > w - 2 || n < w || n >= w * (self.h - 1) {
                        continue;
                    }
                    if self.block[n] == 1 && !(self.block[id] == 1 && d < within) {
                        continue;
                    }
                    let step = if u != 0 && v != 0 { 1.414 } else { 1.0 };
                    // Rounded as it is stored, or equal costs would look cheaper for ever.
                    let c = (d + step * if self.block[n] != 0 { 4.0 } else { 1.0 }) as f32 as f64;
                    if self.stamp[n] != run || c < self.cost[n] as f64 {
                        self.stamp[n] = run;
                        self.cost[n] = c as f32;
                        self.from[n] = id as i32;
                        push(&mut heap, (c, n));
                    }
                }
            }
        }
        Vec::new()
    }
}

impl Routes {
    fn free(&self, a: [f64; 2], b: [f64; 2]) -> bool {
        let (dx, dz) = (b[0] - a[0], b[1] - a[1]);
        let n = ((dx * dx + dz * dz).sqrt() * 2.0).ceil();
        (0..=n as usize).all(|s| {
            let id = self.id(a[0] + dx * s as f64 / n, a[1] + dz * s as f64 / n);
            id >= 0 && self.block[id as usize] == 0
        })
    }

    // Straighten the chain of cells wherever the direct line is free.
    fn pull(&self, end: usize, x: f64, z: f64) -> Vec<f64> {
        let mut line = Vec::new();
        let mut k = end as i32;
        while k >= 0 {
            let id = k as usize;
            line.push([self.x0 + (id % self.w) as f64 + 0.5, self.z0 + (id / self.w) as f64 + 0.5]);
            k = self.from[id];
        }
        line.reverse();
        line[0] = [x, z];
        let mut out = vec![x, z];
        let mut i = 0;
        while i < line.len() - 1 {
            let far = (line.len() - 1).min(i + 60);
            i = (i + 2..=far).rev().find(|&j| self.free(line[i], line[j])).unwrap_or(i + 1);
            out.extend_from_slice(&line[i]);
        }
        out
    }
}

type Entry = (f64, usize);

fn push(heap: &mut Vec<Entry>, e: Entry) {
    let mut i = heap.len();
    heap.push(e);
    while i > 0 {
        let p = (i - 1) / 2;
        if heap[p].0 <= e.0 {
            break;
        }
        heap[i] = heap[p];
        i = p;
    }
    heap[i] = e;
}

fn pop(heap: &mut Vec<Entry>) -> Option<Entry> {
    let e = heap.pop()?;
    let Some(&top) = heap.first() else { return Some(e) };
    let mut i = 0;
    loop {
        let mut c = 2 * i + 1;
        if c >= heap.len() {
            break;
        }
        if c + 1 < heap.len() && heap[c + 1].0 < heap[c].0 {
            c += 1;
        }
        if heap[c].0 >= e.0 {
            break;
        }
        heap[i] = heap[c];
        i = c;
    }
    heap[i] = e;
    Some(top)
}
