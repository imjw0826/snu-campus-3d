use wasm_bindgen::prelude::*;

const CELL: f64 = 0.35;
type P = [f64; 3];

/// Ground heights: the fine grid around campus and the wider elevation model.
#[wasm_bindgen]
pub struct Relief {
    fine: Grid,
    wide: Grid,
}

struct Grid {
    h: Vec<f32>,
    x0: f64,
    z0: f64,
    step: f64,
    cols: usize,
    rows: usize,
}

impl Grid {
    // `place` holds x0, z0, step, columns, rows.
    fn new(h: Vec<f32>, place: &[f64]) -> Grid {
        Grid { h, x0: place[0], z0: place[1], step: place[2], cols: place[3] as usize, rows: place[4] as usize }
    }
}

#[wasm_bindgen]
impl Relief {
    #[wasm_bindgen(constructor)]
    pub fn new(fine: Vec<f32>, fine_place: &[f64], wide: Vec<f32>, wide_place: &[f64]) -> Relief {
        Relief { fine: Grid::new(fine, fine_place), wide: Grid::new(wide, wide_place) }
    }
}

impl Relief {
    // The same triangles as Ground.height and Terrain.heightAt in the page.
    fn height(&self, x: f64, z: f64) -> f64 {
        let g = &self.fine;
        let far_x = g.x0 + (g.cols - 1) as f64 * g.step;
        let far_z = g.z0 + (g.rows - 1) as f64 * g.step;
        if !(x > g.x0 && z > g.z0 && x < far_x && z < far_z) {
            return self.wide_height(x, z);
        }
        let (u, v) = ((x - g.x0) / g.step, (z - g.z0) / g.step);
        let (i, j) = (u.floor(), v.floor());
        let (a, b) = (u - i, v - j);
        let id = j as usize * g.cols + i as usize;
        let h = |k: usize| g.h[k] as f64;
        if a + b <= 1.0 {
            h(id) + (h(id + 1) - h(id)) * a + (h(id + g.cols) - h(id)) * b
        } else {
            let d = h(id + g.cols + 1);
            d + (h(id + g.cols) - d) * (1.0 - a) + (h(id + 1) - d) * (1.0 - b)
        }
    }

    fn wide_height(&self, x: f64, z: f64) -> f64 {
        let g = &self.wide;
        let u = ((x - g.x0) / g.step).clamp(0.0, g.cols as f64 - 1.0001);
        let v = ((z - g.z0) / g.step).clamp(0.0, g.rows as f64 - 1.0001);
        let (i, j) = (u.floor(), v.floor());
        let (fx, fz) = (u - i, v - j);
        let id = j as usize * g.cols + i as usize;
        let h = |k: usize| g.h[k] as f64;
        let (a, b, c, d) = (h(id), h(id + 1), h(id + g.cols), h(id + g.cols + 1));
        if fx >= fz {
            a + (b - a) * fx + (d - b) * fz
        } else {
            a + (c - a) * fz + (d - c) * fx
        }
    }
}

struct Piece {
    from: usize,
    to: usize,
    low: P,
    high: P,
}

/// Walls and walkable steps of one building, read from its finished meshes.
/// Fill it with `add`, then call `build`; the triangles are dropped afterwards.
#[wasm_bindgen]
pub struct Solids {
    relief: Relief,
    triangles: Vec<[P; 3]>,
    pieces: Vec<Piece>,
    bits: Vec<u8>,
    floor: Vec<f32>,
}

fn transform(m: &[f64; 16], p: P) -> P {
    [
        m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12],
        m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13],
        m[2] * p[0] + m[6] * p[1] + m[10] * p[2] + m[14],
    ]
}

fn multiply(a: &[f64], b: &[f32]) -> [f64; 16] {
    let mut out = [0.0; 16];
    for c in 0..4 {
        for r in 0..4 {
            out[c * 4 + r] = a[r] * b[c * 4] as f64
                + a[4 + r] * b[c * 4 + 1] as f64
                + a[8 + r] * b[c * 4 + 2] as f64
                + a[12 + r] * b[c * 4 + 3] as f64;
        }
    }
    out
}

fn length(x: f64, z: f64) -> f64 {
    (x * x + z * z).sqrt()
}

fn length3(p: P) -> f64 {
    (p[0] * p[0] + p[1] * p[1] + p[2] * p[2]).sqrt()
}

pub fn inside(x: f64, z: f64, ring: &[f64]) -> bool {
    let mut result = false;
    let mut b = &ring[ring.len() - 2..];
    for a in ring.chunks_exact(2) {
        if (a[1] > z) != (b[1] > z) && x < (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) + a[0] {
            result = !result;
        }
        b = a;
    }
    result
}

pub fn near_ring(x: f64, z: f64, ring: &[f64], limit: f64) -> bool {
    let n = ring.len() / 2;
    (0..n).any(|i| {
        let k = (i + 1) % n;
        let (ax, az) = (ring[i * 2], ring[i * 2 + 1]);
        let (dx, dz) = (ring[k * 2] - ax, ring[k * 2 + 1] - az);
        let l = dx * dx + dz * dz;
        let t = if l > 0.0 { (((x - ax) * dx + (z - az) * dz) / l).clamp(0.0, 1.0) } else { 0.0 };
        length(x - ax - t * dx, z - az - t * dz) < limit
    })
}

// A triangle cut by two level planes has at most five corners.
#[derive(Clone, Copy)]
struct Slice {
    p: [P; 6],
    n: usize,
}

fn cut(s: &Slice, y: f64, up: f64) -> Slice {
    let mut out = Slice { p: [[0.0; 3]; 6], n: 0 };
    let mut push = |p: P| {
        if out.n < 6 {
            out.p[out.n] = p;
            out.n += 1;
        }
    };
    for i in 0..s.n {
        let (a, c) = (s.p[i], s.p[(i + 1) % s.n]);
        let (da, dc) = ((a[1] - y) * up, (c[1] - y) * up);
        if da >= 0.0 {
            push(a);
        }
        if (da >= 0.0) != (dc >= 0.0) {
            let t = da / (da - dc);
            push([a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, a[2] + (c[2] - a[2]) * t]);
        }
    }
    out
}

#[wasm_bindgen]
impl Solids {
    #[wasm_bindgen(constructor)]
    pub fn new(relief: Relief) -> Solids {
        Solids { relief, triangles: Vec::new(), pieces: Vec::new(), bits: Vec::new(), floor: Vec::new() }
    }

    /// `index` and `instances` may be empty; `instances` holds 16 numbers each.
    pub fn add(&mut self, positions: &[f32], index: &[u32], world: &[f64], instances: &[f32]) {
        let count = positions.len() / 3;
        if count == 0 {
            return;
        }
        let at = |k: usize| [positions[k * 3] as f64, positions[k * 3 + 1] as f64, positions[k * 3 + 2] as f64];
        let (mut low, mut high) = ([f64::INFINITY; 3], [f64::NEG_INFINITY; 3]);
        for k in 0..count {
            let p = at(k);
            for q in 0..3 {
                low[q] = low[q].min(p[q]);
                high[q] = high[q].max(p[q]);
            }
        }
        let mut own = [0.0; 16];
        own.copy_from_slice(&world[..16]);
        let placed: Vec<[f64; 16]> = if instances.is_empty() {
            vec![own]
        } else {
            instances.chunks_exact(16).map(|i| multiply(world, i)).collect()
        };
        let mut points = Vec::with_capacity(count);
        for m in &placed {
            let from = self.triangles.len();
            points.clear();
            points.extend((0..count).map(|k| transform(m, at(k))));
            if index.is_empty() {
                self.triangles.extend(points.chunks_exact(3).map(|t| [t[0], t[1], t[2]]));
            } else {
                self.triangles.extend(
                    index.chunks_exact(3).map(|t| [points[t[0] as usize], points[t[1] as usize], points[t[2] as usize]]),
                );
            }
            let (mut a, mut b) = ([f64::INFINITY; 3], [f64::NEG_INFINITY; 3]);
            for corner in 0..8 {
                let pick = |q: usize| if corner >> q & 1 == 1 { high[q] } else { low[q] };
                let p = transform(m, [pick(0), pick(1), pick(2)]);
                for q in 0..3 {
                    a[q] = a[q].min(p[q]);
                    b[q] = b[q].max(p[q]);
                }
            }
            self.pieces.push(Piece { from, to: self.triangles.len(), low: a, high: b });
        }
    }

    /// Returns the grid size. `doors` lists the x,z of the modelled entrances
    /// whose steps should become floor.
    pub fn build(&mut self, ring: &[f64], cx: f64, cz: f64, radius: f64, doors: &[f64]) -> usize {
        let n = (radius * 2.0 / CELL).ceil() as usize;
        let (x0, z0) = (cx - radius, cz - radius);
        self.bits = vec![0; n * n];
        self.floor = Vec::new();
        self.walls(ring, n, x0, z0, radius);
        for d in doors.chunks_exact(2) {
            self.steps(d[0], d[1], n, x0, z0);
        }
        self.triangles.clear();
        self.pieces.clear();
        n
    }

    pub fn bits(&self) -> Vec<u8> {
        self.bits.clone()
    }

    /// Height of the walkable steps per cell, empty when there are none.
    pub fn floor(&self) -> Vec<f32> {
        self.floor.clone()
    }
}

impl Solids {
    // Whatever the model has between knee and head height blocks the way.
    fn walls(&mut self, ring: &[f64], n: usize, x0: f64, z0: f64, radius: f64) {
        let (mut lo, mut hi) = (1e9f64, -1e9f64);
        let mut x = x0;
        while x <= x0 + radius * 2.0 {
            let mut z = z0;
            while z <= z0 + radius * 2.0 {
                if near_ring(x, z, ring, 7.0) || inside(x, z, ring) {
                    let y = self.relief.height(x, z);
                    lo = lo.min(y);
                    hi = hi.max(y);
                }
                z += 3.0;
            }
            x += 3.0;
        }
        let mut levels = Vec::new();
        let mut y = lo;
        while y <= hi + 0.5 {
            levels.push(y);
            y += 0.7;
        }
        let mut heights = vec![f32::NAN; n * n];
        let Solids { relief, triangles, pieces, bits, .. } = self;
        let mut mark = |bits: &mut [u8], x: f64, z: f64, level: f64| {
            let (i, j) = (((x - x0) / CELL).floor(), ((z - z0) / CELL).floor());
            if i < 0.0 || j < 0.0 || i >= n as f64 || j >= n as f64 {
                return;
            }
            let k = j as usize * n + i as usize;
            if bits[k] != 0 {
                return;
            }
            if heights[k].is_nan() {
                heights[k] = relief.height(x0 + (i + 0.5) * CELL, z0 + (j + 0.5) * CELL) as f32;
            }
            if (heights[k] as f64 - level).abs() <= 0.4 {
                bits[k] = 1;
            }
        };
        for piece in pieces.iter() {
            if piece.low[1] > hi + 1.8 || piece.high[1] < lo + 0.45 {
                continue;
            }
            for t in &triangles[piece.from..piece.to] {
                let top = t[0][1].max(t[1][1]).max(t[2][1]);
                let low = t[0][1].min(t[1][1]).min(t[2][1]);
                // Most triangles are window frames on a wall that is marked already.
                let span = |q: usize, o: f64| {
                    let (a, b) = (t[0][q].min(t[1][q]).min(t[2][q]), t[0][q].max(t[1][q]).max(t[2][q]));
                    (((a - o) / CELL).max(0.0) as usize, (((b - o) / CELL).max(0.0) as usize).min(n - 1))
                };
                let ((i0, i1), (j0, j1)) = (span(0, x0), span(2, z0));
                if (i1 + 1).saturating_sub(i0) * (j1 + 1).saturating_sub(j0) <= 16
                    && (j0..=j1).all(|j| (i0..=i1).all(|i| bits[j * n + i] != 0))
                {
                    continue;
                }
                // Only the levels this triangle reaches; the exact test follows.
                let from = ((low - 1.7 - lo) / 0.7 - 1.0).max(0.0) as usize;
                let to = (((top - 0.45 - lo) / 0.7 + 2.0).max(0.0) as usize).min(levels.len());
                for &g in levels.get(from..to).unwrap_or(&[]) {
                    if top < g + 0.45 || low > g + 1.7 {
                        continue;
                    }
                    let whole = Slice { p: [t[0], t[1], t[2], [0.0; 3], [0.0; 3], [0.0; 3]], n: 3 };
                    let c = cut(&cut(&whole, g + 0.45, 1.0), g + 1.7, -1.0);
                    for q in 0..c.n {
                        let (a, d) = (c.p[q], c.p[(q + 1) % c.n]);
                        let l = length(d[0] - a[0], d[2] - a[2]);
                        let m = (l / (CELL * 0.8)).ceil().max(1.0);
                        for e in 0..=m as usize {
                            let e = e as f64;
                            mark(bits, a[0] + (d[0] - a[0]) * e / m, a[2] + (d[2] - a[2]) * e / m, g);
                        }
                    }
                }
            }
        }
    }

    // Steps, ramps and landings in front of a door: every tread that can be
    // reached from the ground in steps of at most 42 cm becomes floor.
    fn steps(&mut self, door_x: f64, door_z: f64, n: usize, x0: f64, z0: f64) {
        const LAYER: f64 = 0.2;
        const LAYERS: usize = 32;
        const TREAD: f64 = 0.42;
        const REACH: f64 = 11.0;
        let m = (REACH * 2.0 / CELL).ceil() as usize;
        let i0 = ((door_x - REACH - x0) / CELL).floor();
        let j0 = ((door_z - REACH - z0) / CELL).floor();
        let gx = |i: usize| x0 + (i0 + i as f64 + 0.5) * CELL;
        let gz = |j: usize| z0 + (j0 + j as f64 + 0.5) * CELL;
        let mut soil = vec![0f32; m * m];
        let mut base = 1e9f64;
        for j in 0..m {
            for i in 0..m {
                let h = self.relief.height(gx(i), gz(j));
                soil[j * m + i] = h as f32;
                if length(i as f64 - m as f64 / 2.0, j as f64 - m as f64 / 2.0) < 18.0 {
                    base = base.min(h);
                }
            }
        }
        base -= 0.2;
        let top = base + LAYER * LAYERS as f64;
        let mut solid = vec![0u32; m * m];
        let mut floor = vec![f32::NAN; m * m * LAYERS];
        let (xa, za, xb, zb) = (gx(0), gz(0), gx(m), gz(m));
        let mut found = false;
        for piece in &self.pieces {
            let (l, h) = (piece.low, piece.high);
            if l[0] > xb || h[0] < xa || l[2] > zb || h[2] < za || l[1] > top || h[1] < base {
                continue;
            }
            for &[a, c, d] in &self.triangles[piece.from..piece.to] {
                let low = |q: usize| a[q].min(c[q]).min(d[q]);
                let high = |q: usize| a[q].max(c[q]).max(d[q]);
                if low(1) > top || high(1) < base || high(0) < xa || low(0) > xb || high(2) < za || low(2) > zb {
                    continue;
                }
                let u = [c[0] - a[0], c[1] - a[1], c[2] - a[2]];
                let v = [d[0] - a[0], d[1] - a[1], d[2] - a[2]];
                let ny = u[2] * v[0] - u[0] * v[2];
                let l = length3([u[1] * v[2] - u[2] * v[1], ny, u[0] * v[1] - u[1] * v[0]]);
                if l < 1e-6 {
                    continue;
                }
                let flat = ny.abs() / l > 0.8;
                let longest = length3(u).max(length3(v)).max(length3([u[0] - v[0], u[1] - v[1], u[2] - v[2]]));
                let e = (longest / 0.17).ceil().clamp(1.0, 200.0);
                let parts = e as usize;
                for q in 0..=parts {
                    // Leave out the samples that fall outside the window anyway.
                    let (mut from, mut to) = (0.0f64, (parts - q) as f64);
                    for (k, lo, hi) in [(0, xa - 1.0, xb + 1.0), (1, base - 0.5, top + 0.5), (2, za - 1.0, zb + 1.0)] {
                        let start = a[k] + u[k] * q as f64 / e;
                        let step = v[k] / e;
                        if step.abs() < 1e-9 {
                            if start < lo || start > hi {
                                to = -1.0;
                            }
                        } else {
                            let (s, t) = ((lo - start) / step, (hi - start) / step);
                            from = from.max(s.min(t).floor());
                            to = to.min(s.max(t).ceil());
                        }
                    }
                    if to < from {
                        continue;
                    }
                    for w in from as usize..=to as usize {
                        let (q, w) = (q as f64, w as f64);
                        let i = ((a[0] + (u[0] * q + v[0] * w) / e - xa) / CELL + 0.5).floor();
                        let j = ((a[2] + (u[2] * q + v[2] * w) / e - za) / CELL + 0.5).floor();
                        let y = a[1] + (u[1] * q + v[1] * w) / e;
                        let s = ((y - base) / LAYER).floor();
                        if !(i >= 0.0 && j >= 0.0 && i < m as f64 && j < m as f64 && s >= 0.0 && s < LAYERS as f64) {
                            continue;
                        }
                        let (o, s) = (j as usize * m + i as usize, s as usize);
                        solid[o] |= 1 << s;
                        let f = &mut floor[o * LAYERS + s];
                        if flat && !(*f as f64 >= y) {
                            *f = y as f32;
                            found = true;
                        }
                    }
                }
            }
        }
        if !found {
            return;
        }
        let free = |o: usize, y: f64| {
            let from = ((y + 0.42 - base) / LAYER).ceil().max(0.0) as usize;
            let to = ((y + 1.7 - base) / LAYER).floor().min(LAYERS as f64 - 1.0);
            to < 0.0 || !(from..=to as usize).any(|s| solid[o] >> s & 1 == 1)
        };
        // Treads per cell with room to stand on them.
        let treads: Vec<u32> = (0..m * m)
            .map(|q| {
                (0..LAYERS).fold(0, |set, s| {
                    let y = floor[q * LAYERS + s] as f64;
                    if y > soil[q] as f64 + 0.04 && free(q, y) { set | 1 << s } else { set }
                })
            })
            .collect();
        let mut stand = vec![f32::NAN; m * m];
        let mut queue = Vec::new();
        for o in 0..m * m {
            if free(o, soil[o] as f64) {
                stand[o] = soil[o];
                queue.push(o);
            }
        }
        let mut head = 0;
        while head < queue.len() && head < 400_000 {
            let o = queue[head];
            head += 1;
            let (i, j) = ((o % m) as isize, (o / m) as isize);
            for (a, c) in [(1, 0), (-1, 0), (0, 1), (0, -1)] {
                let (x, z) = (i + a, j + c);
                if x < 0 || z < 0 || x >= m as isize || z >= m as isize {
                    continue;
                }
                let q = z as usize * m + x as usize;
                let mut best = f64::NAN;
                let mut left = treads[q];
                while left != 0 {
                    let y = floor[q * LAYERS + left.trailing_zeros() as usize] as f64;
                    left &= left - 1;
                    if (y - stand[o] as f64).abs() <= TREAD && !(best >= y) {
                        best = y;
                    }
                }
                let now = if stand[q].is_nan() { -1e9 } else { stand[q] as f64 + 0.01 };
                if best > now {
                    stand[q] = best as f32;
                    queue.push(q);
                }
            }
        }
        if self.floor.is_empty() {
            self.floor = vec![f32::NAN; n * n];
        }
        for j in 0..m {
            for i in 0..m {
                let y = stand[j * m + i];
                let (x, z) = (i0 + i as f64, j0 + j as f64);
                if !(y as f64 > soil[j * m + i] as f64 + 0.04) || x < 0.0 || z < 0.0 || x >= n as f64 || z >= n as f64 {
                    continue;
                }
                let k = z as usize * n + x as usize;
                if !(self.floor[k] >= y) {
                    self.floor[k] = y;
                }
                self.bits[k] = 0;
            }
        }
    }
}
