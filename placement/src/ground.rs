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

/// Shapes the walkable ground. Every building stands at its own floor and keeps
/// the hillside up to its walls (the downhill side shows the foundation, the
/// uphill side is retained by the wall), fields and ponds are level, every road
/// and stair gets one smooth long profile whose grade is capped, and the ground
/// between them follows the hill with banks no steeper than a cut slope.
/// Returns the heights followed by the level of every land record.
/// Lands: [is water, 0, …]; buildings: [floor, 0, …];
/// roads: [width, 0 carriageway | 1 on foot | 2 steps, …], without bridges and tunnels.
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
    let (nx, nz, n) = (g.nx, g.nz, g.nx * g.nz);
    let edge_gap = |x: f64, z: f64| {
        (x - g.x0).min(z - g.z0).min(g.x0 + (nx - 1) as f64 * g.step - x).min(g.z0 + (nz - 1) as f64 * g.step - z)
    };
    // Natural ground: the smooth hill, blending to the plain 10 m surface at the
    // border so the fine grid meets the wide model without a step.
    let mut natural = vec![0f32; n];
    for j in 0..nz {
        for i in 0..nx {
            let (x, z) = (g.x0 + i as f64 * g.step, g.z0 + j as f64 * g.step);
            let t = (edge_gap(x, z) / 30.0).clamp(0.0, 1.0);
            natural[j * nx + i] = (hill.linear(x, z) * (1.0 - t) + hill.smooth(x, z) * t) as f32;
        }
    }
    let nat = |x: f64, z: f64| {
        let t = (edge_gap(x, z) / 30.0).clamp(0.0, 1.0);
        hill.linear(x, z) * (1.0 - t) + hill.smooth(x, z) * t
    };
    let mut h = natural.clone();
    // 0 free, 1 road, 2 land pad, 3 building, 4 border.
    let mut owner = vec![0u8; n];
    for j in 0..nz {
        for i in 0..nx {
            if i == 0 || j == 0 || i == nx - 1 || j == nz - 1 {
                owner[j * nx + i] = 4;
            }
        }
    }
    let (lands, parking, buildings, roads) = (records(lands), records(parking), records(buildings), records(roads));

    // Buildings: deep inside, the floor; near the walls the ground is never
    // raised above the hill (no berms) nor cut below the floor.
    let homes: Vec<(f64, Shape)> = buildings.iter().map(|b| (b.0, Shape::new(&b.2))).collect();
    let mut floor_at = vec![f32::NAN; n];
    for (floor, s) in &homes {
        g.cells(s.bounds, 0.0, |id, x, z| {
            if !s.inside(x, z) {
                return;
            }
            let d = s.distance(x, z);
            let y = if d > 6.0 { *floor } else { floor.max(natural[id] as f64) } as f32;
            // Where two outlines overlap the lower floor wins, so no ground shows through it.
            if floor_at[id].is_nan() || y < h[id] || owner[id] != 3 {
                h[id] = if owner[id] == 3 { h[id].min(y) } else { y };
            }
            floor_at[id] = if floor_at[id].is_nan() { *floor as f32 } else { floor_at[id].min(*floor as f32) };
            owner[id] = 3;
        });
    }

    // Fields and ponds are level. A field inside a larger one (a pitch inside a
    // track) shares its level; a pond's water stands below the ring around it.
    let land: Vec<Shape> = lands.iter().map(|l| Shape::new(&l.2)).collect();
    let area = |q: &[[f64; 2]]| {
        let mut a = 0.0;
        for i in 0..q.len() {
            let (p, r) = (q[i], q[(i + 1) % q.len()]);
            a += p[0] * r[1] - r[0] * p[1];
        }
        a.abs() / 2.0
    };
    let mut order: Vec<usize> = (0..lands.len()).collect();
    order.sort_by(|&a, &b| area(&lands[b].2).partial_cmp(&area(&lands[a].2)).unwrap());
    let mut levels = vec![0f32; lands.len()];
    let mut done: Vec<usize> = Vec::new();
    for &k in &order {
        let (s, water) = (&land[k], lands[k].0 > 0.0);
        let mut ring: Vec<f64> = Vec::new();
        for (i, p) in s.points.iter().enumerate() {
            let q = s.points[(i + 1) % s.points.len()];
            let m = ((q[0] - p[0]).hypot(q[1] - p[1]) / 2.0).ceil().max(1.0) as usize;
            for t in 0..m {
                let (x, z) = (p[0] + (q[0] - p[0]) * t as f64 / m as f64, p[1] + (q[1] - p[1]) * t as f64 / m as f64);
                if water {
                    // a few metres out from the shore
                    let (cx, cz) = ((s.bounds[0] + s.bounds[2]) / 2.0, (s.bounds[1] + s.bounds[3]) / 2.0);
                    let l = (x - cx).hypot(z - cz).max(1.0);
                    ring.push(nat(x + (x - cx) / l * 4.0, z + (z - cz) / l * 4.0));
                } else {
                    ring.push(nat(x, z));
                }
            }
        }
        ring.sort_by(|a, b| a.partial_cmp(b).unwrap());
        let pick = |q: f64| ring[((ring.len() - 1) as f64 * q) as usize];
        let parent = done.iter().find(|&&d| lands[d].0 == lands[k].0 && land[d].inside(s.points[0][0], s.points[0][1]));
        let y = match parent {
            Some(&d) => levels[d] as f64,
            None if water => pick(0.1) - 0.5,
            None => pick(0.5),
        };
        levels[k] = y as f32;
        done.push(k);
        let margin = if water { 1.5 } else { 2.0 };
        g.cells(s.bounds, margin, |id, x, z| {
            if owner[id] >= 3 {
                return;
            }
            let inn = s.inside(x, z);
            if !inn && s.distance(x, z) >= margin {
                return;
            }
            h[id] = if water && inn { y - 1.2 } else if water { y + 0.6 } else { y } as f32;
            owner[id] = 2;
        });
    }
    // Car parks start level but may follow the slope a little.
    for p in &parking {
        let s = Shape::new(&p.2);
        let y = p.2.iter().map(|q| nat(q[0], q[1])).sum::<f64>() / p.2.len() as f64;
        g.cells(s.bounds, 0.0, |id, x, z| {
            if owner[id] == 0 && s.inside(x, z) {
                h[id] = ((h[id] as f64 + y) / 2.0) as f32;
            }
        });
    }

    // Road network: junctions share a node; nodes follow the hill, passages
    // through a building keep its floor, and near the border the wide model's surface.
    let (mut nodes, mut index, mut ways): (Vec<Node>, HashMap<(i64, i64), u32>, Vec<Vec<u32>>) = Default::default();
    let make = |x: f64, z: f64, nodes: &mut Vec<Node>| {
        let (mut base, mut pull) = (nat(x, z), 0.04);
        for (floor, s) in &homes {
            if s.near(x, z, 0.0) && s.inside(x, z) && s.distance(x, z) > 1.5 {
                (base, pull) = (*floor, 1.0);
            }
        }
        let e = edge_gap(x, z);
        if pull < 1.0 && e < 40.0 {
            (base, pull) = (hill.linear(x, z), if e < 5.0 { 1.0 } else { 0.04 + 0.96 * (1.0 - (e - 5.0) / 35.0) });
        }
        nodes.push(Node { x, z, y: base, base, pull, links: Vec::new() });
        nodes.len() as u32 - 1
    };
    let mut pairs: Vec<(u32, u32, f64, f64)> = Vec::new();
    for (_, kind, points) in &roads {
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
        // Grade caps: 14% for carriageways, 22% on foot, stairs up to 45°.
        let grade = if *kind >= 2.0 { 1.0 } else if *kind >= 1.0 { 0.22 } else { 0.14 };
        for w in list.windows(2) {
            if w[0] == w[1] {
                continue;
            }
            nodes[w[1] as usize].links.push(w[0]);
            nodes[w[0] as usize].links.push(w[1]);
            let (a, b) = (&nodes[w[0] as usize], &nodes[w[1] as usize]);
            pairs.push((w[0], w[1], (a.x - b.x).hypot(a.z - b.z).max(0.1), grade));
        }
        ways.push(list);
    }
    let (mut starts, mut links) = (vec![0usize], Vec::new());
    for node in &nodes {
        links.extend_from_slice(&node.links);
        starts.push(links.len());
    }
    let mut ys: Vec<f64> = nodes.iter().map(|n| n.y).collect();
    for round in 0..240 {
        for (k, node) in nodes.iter().enumerate() {
            let own = &links[starts[k]..starts[k + 1]];
            if own.is_empty() || node.pull == 1.0 {
                continue;
            }
            let sum: f64 = own.iter().map(|&m| ys[m as usize]).sum();
            ys[k] = sum / own.len() as f64 * (1.0 - node.pull) + node.base * node.pull;
        }
        // Grade limiter: steep links are evened out, fixed nodes don't move.
        if round % 2 == 1 {
            for _ in 0..4 {
                for &(a, b, l, grade) in &pairs {
                    let (a, b) = (a as usize, b as usize);
                    let over = (ys[a] - ys[b]).abs() - grade * l;
                    if over <= 0.0 {
                        continue;
                    }
                    let sign = if ys[a] > ys[b] { 1.0 } else { -1.0 };
                    let (fa, fb) = (nodes[a].pull == 1.0, nodes[b].pull == 1.0);
                    match (fa, fb) {
                        (true, true) => {}
                        (true, false) => ys[b] += sign * over,
                        (false, true) => ys[a] -= sign * over,
                        (false, false) => {
                            ys[a] -= sign * over / 2.0;
                            ys[b] += sign * over / 2.0;
                        }
                    }
                }
            }
        }
    }

    // Roads are flat across: cells under a road take the height of its nearest nodes.
    let (mut road, mut weight) = (vec![0f64; n], vec![0f64; n]);
    let mut core = vec![f32::INFINITY; n];
    for ((width, kind, _), list) in roads.iter().zip(&ways) {
        let half = width / 2.0 + if *kind >= 1.0 { 0.6 } else { 1.0 };
        for &k in list {
            let p = &nodes[k as usize];
            g.cells([p.x, p.z, p.x, p.z], half + 1.5, |id, x, z| {
                let d = (x - p.x).hypot(z - p.z);
                if d < half + 1.5 {
                    let w = 1.0 / (0.05 + d * d);
                    road[id] += ys[k as usize] * w;
                    weight[id] += w;
                    if d < half {
                        core[id] = core[id].min(d as f32);
                    }
                }
            });
        }
    }
    for id in 0..n {
        // A road keeps its own level, also where it runs along or through a building.
        if core[id].is_finite() && (owner[id] < 2 || owner[id] == 3) {
            h[id] = (road[id] / weight[id]) as f32;
            owner[id] = 1;
        }
    }

    // Free ground relaxes from the fixed cells back to the hill.
    let mut free = Vec::with_capacity(n);
    for j in 1..nz - 1 {
        for i in 1..nx - 1 {
            let id = j * nx + i;
            if owner[id] == 0 {
                free.push(id as u32);
            }
        }
    }
    // Building cells count as the hill here, so no berm leans on a wall.
    let mut rel: Vec<f32> = (0..n).map(|id| if owner[id] == 3 { natural[id] } else { h[id] }).collect();
    for _ in 0..40 {
        for &id in &free {
            let id = id as usize;
            let avg = (rel[id - 1] + rel[id + 1] + rel[id - nx] + rel[id + nx]) as f64 / 4.0;
            rel[id] = (avg * 0.82 + natural[id] as f64 * 0.18) as f32;
        }
    }
    for &id in &free {
        h[id as usize] = rel[id as usize];
    }

    // Slope limit: no free cell may stand steeper than a cut bank (37°) above
    // or below any fixed cell; the hill beyond is left as it is.
    let s = 0.75 * g.step;
    let (mut lo, mut hi) = (vec![f32::NEG_INFINITY; n], vec![f32::INFINITY; n]);
    for id in 0..n {
        if owner[id] != 0 {
            lo[id] = h[id];
            hi[id] = h[id];
        }
    }
    // Inside buildings the walls hold the hill: no bank spreads out of a footprint.
    for id in 0..n {
        if owner[id] == 3 {
            lo[id] = f32::NEG_INFINITY;
            hi[id] = f32::INFINITY;
        }
    }
    let d1 = s as f32;
    let d2 = (s * std::f64::consts::SQRT_2) as f32;
    for _ in 0..3 {
        for j in 1..nz - 1 {
            for i in 1..nx - 1 {
                let id = j * nx + i;
                for (o, c) in [(id - 1, d1), (id - nx, d1), (id - nx - 1, d2), (id - nx + 1, d2)] {
                    lo[id] = lo[id].max(lo[o] - c);
                    hi[id] = hi[id].min(hi[o] + c);
                }
            }
        }
        for j in (1..nz - 1).rev() {
            for i in (1..nx - 1).rev() {
                let id = j * nx + i;
                for (o, c) in [(id + 1, d1), (id + nx, d1), (id + nx + 1, d2), (id + nx - 1, d2)] {
                    lo[id] = lo[id].max(lo[o] - c);
                    hi[id] = hi[id].min(hi[o] + c);
                }
            }
        }
    }
    for &id in &free {
        let id = id as usize;
        let (a, b) = (lo[id], hi[id]);
        h[id] = if a > b { (a + b) / 2.0 } else { h[id].clamp(a, b) };
    }
    // The ring of cells just inside each wall takes the ground outside it, so the
    // surface meets the wall level: no trench on the uphill side, no berm downhill.
    let mut edge = Vec::new();
    for j in 1..nz - 1 {
        for i in 1..nx - 1 {
            let id = j * nx + i;
            if owner[id] != 3 {
                continue;
            }
            let (mut sum, mut k) = (0f32, 0f32);
            for o in [id - 1, id + 1, id - nx, id + nx] {
                if owner[o] != 3 {
                    sum += h[o];
                    k += 1.0;
                }
            }
            if k > 0.0 {
                edge.push((id, sum / k));
            }
        }
    }
    for (id, y) in edge {
        h[id] = y;
    }
    let _ = floor_at;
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
