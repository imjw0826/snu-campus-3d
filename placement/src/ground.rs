use std::collections::HashMap;
use wasm_bindgen::prelude::*;

struct Shape<'a> {
    points: &'a [[f64; 2]],
    bounds: [f64; 4],
}

impl<'a> Shape<'a> {
    fn new(points: &'a [[f64; 2]]) -> Self {
        let mut b = [f64::INFINITY, f64::INFINITY, f64::NEG_INFINITY, f64::NEG_INFINITY];
        for p in points {
            b = [b[0].min(p[0]), b[1].min(p[1]), b[2].max(p[0]), b[3].max(p[1])];
        }
        Shape { points, bounds: b }
    }
    fn near(&self, x: f64, z: f64, m: f64) -> bool {
        let b = &self.bounds;
        x >= b[0] - m && z >= b[1] - m && x <= b[2] + m && z <= b[3] + m
    }
    fn inside(&self, x: f64, z: f64) -> bool {
        let (q, mut hit) = (self.points, false);
        for i in 0..q.len() {
            let (a, b) = (q[i], q[if i == 0 { q.len() - 1 } else { i - 1 }]);
            if (a[1] > z) != (b[1] > z) && x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0] {
                hit = !hit;
            }
        }
        hit
    }
    fn distance(&self, x: f64, z: f64) -> f64 {
        let (q, mut best) = (self.points, f64::INFINITY);
        for i in 0..q.len() {
            let (a, b) = (q[i], q[(i + 1) % q.len()]);
            let (dx, dz) = (b[0] - a[0], b[1] - a[1]);
            let l = dx * dx + dz * dz;
            let t = if l > 0.0 { (((x - a[0]) * dx + (z - a[1]) * dz) / l).clamp(0.0, 1.0) } else { 0.0 };
            best = best.min((x - a[0] - t * dx).powi(2) + (z - a[1] - t * dz).powi(2));
        }
        best.sqrt()
    }
}

struct Node {
    x: f64,
    z: f64,
    y: f64,
    base: f64,
    pull: f64,
    links: Vec<u32>,
}

/// The fine height grid: x0, z0, step, columns, rows.
struct Grid {
    x0: f64,
    z0: f64,
    step: f64,
    nx: usize,
    nz: usize,
}

impl Grid {
    fn cells(&self, b: [f64; 4], m: f64, mut visit: impl FnMut(usize, f64, f64)) {
        let from = |v: f64, o: f64| ((v - m - o) / self.step).ceil().max(1.0) as usize;
        let to = |v: f64, o: f64, n: usize| ((v + m - o) / self.step).floor().min(n as f64 - 2.0);
        let (i1, j1) = (to(b[2], self.x0, self.nx), to(b[3], self.z0, self.nz));
        if i1 < 1.0 || j1 < 1.0 {
            return;
        }
        for j in from(b[1], self.z0)..=j1 as usize {
            for i in from(b[0], self.x0)..=i1 as usize {
                visit(j * self.nx + i, self.x0 + i as f64 * self.step, self.z0 + j as f64 * self.step);
            }
        }
    }
    fn contains(&self, x: f64, z: f64, m: f64) -> bool {
        x > self.x0 + m
            && z > self.z0 + m
            && x < self.x0 + (self.nx - 1) as f64 * self.step - m
            && z < self.z0 + (self.nz - 1) as f64 * self.step - m
    }
}

/// The mapped elevation model the fine grid is laid on.
struct Hill<'a> {
    x0: f64,
    z0: f64,
    step: f64,
    cols: usize,
    rows: usize,
    h: &'a [f32],
}

impl Hill<'_> {
    fn linear(&self, x: f64, z: f64) -> f64 {
        let gx = ((x - self.x0) / self.step).clamp(0.0, self.cols as f64 - 1.0001);
        let gz = ((z - self.z0) / self.step).clamp(0.0, self.rows as f64 - 1.0001);
        let (i, j) = (gx as usize, gz as usize);
        let (fx, fz, k) = (gx - i as f64, gz - j as f64, j * self.cols + i);
        let v = |k: usize| self.h[k] as f64;
        let (a, b, c, d) = (v(k), v(k + 1), v(k + self.cols), v(k + self.cols + 1));
        if fx >= fz { a + (b - a) * fx + (d - b) * fz } else { a + (c - a) * fz + (d - c) * fx }
    }
    fn smooth(&self, x: f64, z: f64) -> f64 {
        let (u, v) = ((x - self.x0) / self.step, (z - self.z0) / self.step);
        let (i, j) = (u.floor(), v.floor());
        let w = |s: f64| {
            [
                (-s * s * s + 3.0 * s * s - 3.0 * s + 1.0) / 6.0,
                (3.0 * s * s * s - 6.0 * s * s + 4.0) / 6.0,
                (-3.0 * s * s * s + 3.0 * s * s + 3.0 * s + 1.0) / 6.0,
                s * s * s / 6.0,
            ]
        };
        let (p, q, mut r) = (w(u - i), w(v - j), 0.0);
        for (m, qm) in q.iter().enumerate() {
            let row = (j as i64 + m as i64 - 1).clamp(0, self.rows as i64 - 1) as usize * self.cols;
            for (n, pn) in p.iter().enumerate() {
                let col = (i as i64 + n as i64 - 1).clamp(0, self.cols as i64 - 1) as usize;
                r += qm * pn * self.h[row + col] as f64;
            }
        }
        r
    }
}

// Records of [a, b, count, x, z, …].
fn records(data: &[f64]) -> Vec<(f64, f64, Vec<[f64; 2]>)> {
    let (mut k, mut out) = (0, Vec::new());
    while k + 3 <= data.len() {
        let n = data[k + 2] as usize;
        out.push((data[k], data[k + 1], data[k + 3..k + 3 + n * 2].chunks_exact(2).map(|p| [p[0], p[1]]).collect()));
        k += 3 + n * 2;
    }
    out
}

/// Levels pads for buildings, fields and ponds, gives the paths one smooth long
/// profile and relaxes the ground between them. Returns the heights followed by
/// the level of every land record. Lands: [is water, 0, …]; buildings: [floor, 0, …];
/// roads: [width, on foot, …], without bridges and steps.
#[wasm_bindgen]
pub fn shape_ground(
    grid: &[f64],
    source: &[f64],
    relief: &[f32],
    lands: &[f64],
    parking: &[f64],
    buildings: &[f64],
    roads: &[f64],
) -> Vec<f32> {
    let g = Grid { x0: grid[0], z0: grid[1], step: grid[2], nx: grid[3] as usize, nz: grid[4] as usize };
    let hill = Hill { x0: source[0], z0: source[1], step: source[2], cols: source[3] as usize, rows: source[4] as usize, h: relief };
    let (nx, n) = (g.nx, g.nx * g.nz);
    let mut natural = vec![0f32; n];
    for j in 0..g.nz {
        for i in 0..nx {
            let (x, z) = (g.x0 + i as f64 * g.step, g.z0 + j as f64 * g.step);
            let edge = i == 0 || j == 0 || i == nx - 1 || j == g.nz - 1;
            natural[j * nx + i] = if edge { hill.linear(x, z) } else { hill.smooth(x, z) } as f32;
        }
    }
    let mut h = natural.clone();
    let (mut fixed, mut level) = (vec![false; n], vec![false; n]);
    let (lands, parking, buildings, roads) = (records(lands), records(parking), records(buildings), records(roads));
    let mut pad = |s: &Shape, margin: f64, y: f64, fixed: &mut [bool]| {
        g.cells(s.bounds, margin, |id, x, z| {
            if s.inside(x, z) || s.distance(x, z) < margin {
                h[id] = if fixed[id] { (h[id] as f64 + y) / 2.0 } else { y } as f32;
                fixed[id] = true;
            }
        });
    };
    let mean = |q: &[[f64; 2]]| q.iter().map(|p| hill.smooth(p[0], p[1])).sum::<f64>() / q.len() as f64;
    let land: Vec<Shape> = lands.iter().map(|l| Shape::new(&l.2)).collect();
    let mut levels = Vec::new();
    for (s, l) in land.iter().zip(&lands) {
        let water = l.0 > 0.0;
        let y = if water { s.points.iter().map(|p| hill.smooth(p[0], p[1])).fold(f64::INFINITY, f64::min) - 0.7 } else { mean(s.points) };
        pad(s, if water { 1.5 } else { 5.2 }, y, &mut fixed);
        levels.push(y as f32);
    }
    for p in &parking {
        pad(&Shape::new(&p.2), 1.0, mean(&p.2), &mut fixed);
    }
    fixed.fill(false);
    for s in &land {
        g.cells(s.bounds, 6.0, |id, x, z| {
            if s.inside(x, z) || s.distance(x, z) < 5.2 {
                fixed[id] = true;
                level[id] = true;
            }
        });
    }
    let homes: Vec<(f64, Shape)> = buildings.iter().map(|b| (b.0, Shape::new(&b.2))).collect();
    for (floor, s) in &homes {
        pad(s, 3.0, *floor, &mut fixed);
        g.cells(s.bounds, 1.0, |id, x, z| {
            if s.inside(x, z) || s.distance(x, z) < 1.0 {
                level[id] = true;
            }
        });
    }

    // Junctions share a node, buildings draw nearby nodes to their floor and
    // everything else follows the hill.
    let (mut nodes, mut index, mut ways): (Vec<Node>, HashMap<(i64, i64), u32>, Vec<Vec<u32>>) = Default::default();
    let make = |x: f64, z: f64, nodes: &mut Vec<Node>| {
        let (mut base, mut pull) = (hill.smooth(x, z), 0.05);
        for (floor, s) in &homes {
            if !s.near(x, z, 9.0) {
                continue;
            }
            let d = if s.inside(x, z) { 0.0 } else { s.distance(x, z) };
            if d < 9.0 {
                let w = if d < 1.0 { 1.0 } else { 0.3 * (1.0 - d / 9.0) };
                if w > pull {
                    (pull, base) = (w, *floor);
                }
            }
        }
        nodes.push(Node { x, z, y: base, base, pull, links: Vec::new() });
        nodes.len() as u32 - 1
    };
    for (_, _, points) in &roads {
        let mut list: Vec<u32> = Vec::new();
        for (k, b) in points.iter().enumerate() {
            let key = ((b[0] * 10.0).round() as i64, (b[1] * 10.0).round() as i64);
            let end = *index.entry(key).or_insert_with(|| make(b[0], b[1], &mut nodes));
            if k > 0 {
                let a = points[k - 1];
                let m = ((b[0] - a[0]).hypot(b[1] - a[1]) / 3.0).round().max(1.0);
                for i in 1..m as usize {
                    let t = i as f64;
                    list.push(make(a[0] + (b[0] - a[0]) * t / m, a[1] + (b[1] - a[1]) * t / m, &mut nodes));
                }
            }
            list.push(end);
        }
        for w in list.windows(2) {
            nodes[w[1] as usize].links.push(w[0]);
            nodes[w[0] as usize].links.push(w[1]);
        }
        ways.push(list);
    }
    // One flat run of links keeps the sweeps in cache.
    let (mut starts, mut links) = (vec![0usize], Vec::new());
    for node in &nodes {
        links.extend_from_slice(&node.links);
        starts.push(links.len());
    }
    let mut ys: Vec<f64> = nodes.iter().map(|n| n.y).collect();
    for _ in 0..160 {
        for (k, node) in nodes.iter().enumerate() {
            let own = &links[starts[k]..starts[k + 1]];
            if own.is_empty() || node.pull == 1.0 {
                continue;
            }
            let sum: f64 = own.iter().map(|&m| ys[m as usize]).sum();
            ys[k] = sum / own.len() as f64 * (1.0 - node.pull) + node.base * node.pull;
        }
    }
    let (mut road, mut weight) = (vec![0f32; n], vec![0f32; n]);
    for ((width, foot, _), list) in roads.iter().zip(&ways) {
        let (reach, share) = if *foot > 0.0 { (width / 2.0 + 3.0, 1.0) } else { (width / 2.0 + 7.1, 8.0) };
        for &k in list {
            let p = &nodes[k as usize];
            if !g.contains(p.x, p.z, 20.0) {
                continue;
            }
            g.cells([p.x, p.z, p.x, p.z], reach, |id, x, z| {
                let d = (x - p.x).powi(2) + (z - p.z).powi(2);
                if d < reach * reach {
                    let w = share / (1.0 + d);
                    road[id] = (road[id] as f64 + ys[k as usize] * w) as f32;
                    weight[id] = (weight[id] as f64 + w) as f32;
                }
            });
        }
    }
    for id in 0..n {
        if weight[id] > 4.0 && fixed[id] && !level[id] {
            fixed[id] = false;
        }
    }
    // Every free cell: how much of each neighbour it takes, and the rest.
    let mut free = Vec::with_capacity(n);
    for j in 1..g.nz - 1 {
        for i in 1..nx - 1 {
            let id = j * nx + i;
            if !fixed[id] {
                let w = weight[id] as f64;
                free.push(if w > 0.0 { (id as u32, 0.05f32, (road[id] as f64 / w * 0.8) as f32) } else { (id as u32, 0.2325, (natural[id] as f64 * 0.07) as f32) });
            }
        }
    }
    for _ in 0..46 {
        for &(id, share, rest) in &free {
            // The left neighbour was just written, so it joins last and nothing waits for it.
            let id = id as usize;
            h[id] = ((h[id + 1] + h[id - nx] + h[id + nx]) * share + rest) + h[id - 1] * share;
        }
    }
    h.extend(levels);
    h
}

const TILE: f64 = 60.0;
const REACH: f64 = 60.0;

/// Which road a doorway most naturally leads to.
#[wasm_bindgen]
pub struct Approaches {
    pieces: Vec<([f64; 4], f64, u32)>,
    tiles: HashMap<(i32, i32), Vec<u32>>,
}

#[wasm_bindgen]
impl Approaches {
    /// Records of [half width, road index, point count, x, z, …].
    #[wasm_bindgen(constructor)]
    pub fn new(data: &[f64]) -> Approaches {
        let (mut pieces, mut tiles): (Vec<_>, HashMap<_, Vec<u32>>) = Default::default();
        for (half, road, points) in records(data) {
            for w in points.windows(2) {
                let (p, q) = (w[0], w[1]);
                let tile = |v: f64| (v / TILE).floor() as i32;
                for i in tile(p[0].min(q[0]) - REACH)..=tile(p[0].max(q[0]) + REACH) {
                    for j in tile(p[1].min(q[1]) - REACH)..=tile(p[1].max(q[1]) + REACH) {
                        tiles.entry((i, j)).or_default().push(pieces.len() as u32);
                    }
                }
                pieces.push(([p[0], p[1], q[0], q[1]], half, road as u32));
            }
        }
        Approaches { pieces, tiles }
    }
    /// Score, nearest point and road index for a door at x,z facing nx,nz; empty when none.
    pub fn nearest(&self, x: f64, z: f64, nx: f64, nz: f64) -> Vec<f64> {
        let mut best = Vec::new();
        let mut least = f64::INFINITY;
        for &k in self.tiles.get(&((x / TILE).floor() as i32, (z / TILE).floor() as i32)).map_or(&[][..], |t| t) {
            let ([px, pz, qx, qz], half, road) = self.pieces[k as usize];
            if px.min(qx) > x + REACH || px.max(qx) < x - REACH || pz.min(qz) > z + REACH || pz.max(qz) < z - REACH {
                continue;
            }
            let (dx, dz) = (qx - px, qz - pz);
            let l = dx * dx + dz * dz;
            let t = (((x - px) * dx + (z - pz) * dz) / if l > 0.0 { l } else { 1.0 }).clamp(0.0, 1.0);
            let (vx, vz) = (px + dx * t, pz + dz * t);
            let d = (vx - x).hypot(vz - z) - half;
            let front = (vx - x) * nx + (vz - z) * nz;
            if front < -4.0 {
                continue;
            }
            let score = d + if d > 1.0 && front < d * 0.3 { 12.0 } else { 0.0 };
            if score < least {
                least = score;
                best = vec![score, vx, vz, road as f64];
            }
        }
        best
    }
}
