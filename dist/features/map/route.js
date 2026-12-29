// The mapped ways as a graph, and the cheapest line over it.
const WALKWAY = new Set(['footway', 'path', 'steps', 'pedestrian', 'cycleway', 'track']);
const COST = { path: 1.5, track: 1.4, steps: 1.12, primary: 1.35, primary_link: 1.35, secondary: 1.2, secondary_link: 1.2 };
const CELL = 24;

export class RouteGraph {
  constructor(roads, world = null) {
    this.world = world; this.x = []; this.z = []; this.links = []; this.segments = []; this.cells = new Map(); const ids = new Map();
    const at = p => { const k = Math.round(p[0] * 2) + ',' + Math.round(p[1] * 2); let i = ids.get(k); if (i === undefined) { i = this.x.length; ids.set(k, i); this.x.push(p[0]); this.z.push(p[1]); this.links.push([]); } return i; };
    const loose = [];
    for (const r of roads) {
      if (!r.points || r.points.length < 2) continue; const walk = WALKWAY.has(r.type), cost = COST[r.type] || 1; let last = -1;
      r.points.forEach((p, i) => { const n = at(p); if (i === 0 || i === r.points.length - 1) loose.push([n, r]); if (last >= 0 && last !== n) this.join(last, n, cost, walk, r); last = n; });
    }
    // Ways that stop just short of another one are joined to it.
    for (const [n, r] of loose) { if (this.links[n].length > 1) continue; const s = this.nearest(this.x[n], this.z[n], 8, q => q.road !== r && q.a !== n && q.b !== n); if (s) for (const end of [s.seg.a, s.seg.b]) this.link(n, end, 1.1, s.seg.walk); }
    // Only the largest connected part can be offered as a way.
    const part = this.part = new Int32Array(this.x.length).fill(-1), size = [];
    for (let i = 0; i < part.length; i++) { if (part[i] >= 0) continue; const k = size.length; let n = 0; const todo = [i]; part[i] = k; while (todo.length) { const v = todo.pop(); n++; for (const l of this.links[v]) if (part[l.to] < 0) { part[l.to] = k; todo.push(l.to); } } size.push(n); }
    this.main = size.indexOf(Math.max(...size));
    const n = this.x.length; this.score = new Float64Array(n); this.from = new Int32Array(n); this.done = new Uint8Array(n);
  }
  link(a, b, cost, walk) { const l = Math.hypot(this.x[a] - this.x[b], this.z[a] - this.z[b]); const way = { cost, walk, l, a, b, clear: undefined }; this.links[a].push({ to: b, l, way }); this.links[b].push({ to: a, l, way }); }
  // A mapped way may run along a wall or a row of trees; that is looked at only when a search gets there.
  price(way, riding) {
    if (riding) return way.cost * (way.walk ? 7 : 1); if (way.clear === undefined) { way.clear = true; if (this.world) { const { x, z } = this, n = Math.max(1, Math.round(way.l)); for (let i = 0; i < n && way.clear; i++) { const t = (i + .5) / n; if (this.world.collides(x[way.a] + (x[way.b] - x[way.a]) * t, z[way.a] + (z[way.b] - z[way.a]) * t, .3)) way.clear = false; } } }
    return way.cost + (way.shut ? 800 : way.clear ? 0 : 60 / Math.max(.5, way.l));
  }
  join(a, b, cost, walk, road) {
    this.link(a, b, cost, walk); const s = { a, b, cost, walk, road, seen: 0 }; this.segments.push(s);
    const x0 = Math.floor(Math.min(this.x[a], this.x[b]) / CELL), x1 = Math.floor(Math.max(this.x[a], this.x[b]) / CELL), z0 = Math.floor(Math.min(this.z[a], this.z[b]) / CELL), z1 = Math.floor(Math.max(this.z[a], this.z[b]) / CELL);
    for (let i = x0; i <= x1; i++) for (let j = z0; j <= z1; j++) { const k = i * 4096 + j; (this.cells.get(k) || this.cells.set(k, []).get(k)).push(s); }
  }
  nearest(x, z, reach = 160, ok = s => this.part[s.a] === this.main) {
    let best = null, near = reach; const ci = Math.floor(x / CELL), cj = Math.floor(z / CELL), rings = Math.ceil(reach / CELL);
    for (let r = 0; r <= rings && (r - 1) * CELL < near; r++) for (let i = ci - r; i <= ci + r; i++) for (let j = cj - r; j <= cj + r; j++) {
      if (Math.max(Math.abs(i - ci), Math.abs(j - cj)) !== r) continue;
      for (const s of this.cells.get(i * 4096 + j) || []) { const ax = this.x[s.a], az = this.z[s.a], dx = this.x[s.b] - ax, dz = this.z[s.b] - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz || 1))), px = ax + dx * t, pz = az + dz * t, d = Math.hypot(px - x, pz - z); if (d < near && ok(s)) { near = d; best = { seg: s, x: px, z: pz, d }; } }
    }
    return best;
  }
  // The shortest walk on a 1.2 m grid round walls, trees, water and ledges, until `done` names an end.
  // Cells sit at fixed places and are looked at once, so later searches are quick.
  grid(world, x, z, done, budget = 7000, S = 1.2, room = .45, R = 60) {
    const N = R * 2 + 1, cost = new Float32Array(N * N).fill(Infinity), from = new Int32Array(N * N).fill(-1), heap = new Heap(), mid = R * N + R, ci = Math.round(x / S) - R, cj = Math.round(z / S) - R, [known, tight] = (this.looked ||= {})[S] ||= [new Map(), new Map()];
    // Squeezing along a wall costs more than the middle of a passage.
    const squeeze = (i, j) => { const k = (ci + i + 4096) * 16384 + cj + j + 4096; let t = tight.get(k); if (t === undefined) tight.set(k, t = world.collides((ci + i) * S, (cj + j) * S, 1) ? 2.5 : 0); return t; };
    const high = (i, j) => { const k = (ci + i + 4096) * 16384 + cj + j + 4096; let h = known.get(k); if (h === undefined) { const px = (ci + i) * S, pz = (cj + j) * S; known.set(k, h = world.collides(px, pz, room) ? NaN : world.heightAt(px, pz)); } return h; };
    cost[mid] = 0; heap.push(mid, 0);
    while (heap.size && budget--) { const c = heap.pop(), i = c % N, j = (c - i) / N, px = (ci + i) * S, pz = (cj + j) * S; if (c !== mid) { const end = done(px, pz); if (end) { const line = [end]; for (let q = c; q !== mid; q = from[q]) line.push([(ci + q % N) * S, (cj + Math.floor(q / N)) * S]); line.push([x, z]); return straighten(world, line); } }
      const here = c === mid ? world.heightAt(x, z) : high(i, j); for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) { if (!a && !b || i + a < 0 || j + b < 0 || i + a >= N || j + b >= N) continue; const n = (j + b) * N + i + a, l = a && b ? 1.4142 : 1; if (cost[c] + l >= cost[n]) continue; const h = high(i + a, j + b); if (!(Math.abs(h - here) <= .9)) continue; const wall = squeeze(i + a, j + b), v = cost[c] + l + wall; if (v >= cost[n] || wall && world.collides((ci + i + a / 2) * S, (cj + j + b / 2) * S, .36)) continue; cost[n] = v; from[n] = c; heap.push(n, v); } }
    return null;
  }
  // From a door or a lawn to the first way.
  approach(world, x, z) {
    const near = this.nearest(x, z, 160); if (!near || near.d < 6 && clearLine(world, [x, z], [near.x, near.z], .36)) return null; const there = (px, pz) => { const way = this.nearest(px, pz, 1.4); return way && [way.x, way.z]; };
    return this.grid(world, x, z, there) || this.grid(world, x, z, there, 5000, .6, .36) || this.grid(world, x, z, there, 26000, 1.2, .45, 110);
  }
  // Where a mapped way is built over, only that stretch is walked round.
  mend(world, points, shut) {
    const line = new Line(points), bad = [], o = {}; for (let s = 1; s < line.length - 1; s++) { line.point(s, o); if (world.collides(o.x, o.z, .36)) { const last = bad.at(-1); if (last && s - last[1] < 6) last[1] = s; else bad.push([s, s]); } }
    if (!bad.length) return points; const out = []; let at = 0;
    const copy = (a, b) => { const p = line.point(a, {}); out.push([p.x, p.z]); line.points.forEach((q, i) => { if (line.at[i] > a && line.at[i] < b) out.push(q); }); const e = line.point(b, {}); out.push([e.x, e.z]); };
    const firm = (s, step) => { for (let k = 0; k < 8 && s > at && s < line.length; k++, s += step) { line.point(s, o); if (!world.collides(o.x, o.z, .45)) return s; } return null; };
    for (const [a, b] of bad.slice(0, 8)) { const s = firm(a - 2, -1), e = firm(b + 2, 1); if (s === null || e === null) { line.point((a + b) / 2, o); shut.push([o.x, o.z]); continue; } const p = line.point(s, {}), q = line.point(e, {}), there = (x, z) => Math.hypot(x - q.x, z - q.z) < 1.3 && [q.x, q.z], way = this.grid(world, p.x, p.z, there, 3500) || this.grid(world, p.x, p.z, there, 6000, .5, .36); if (!way) { line.point((a + b) / 2, o); shut.push([o.x, o.z]); continue; } copy(at, s); out.push(...way.reverse()); at = e; }
    copy(at, line.length); return tidy(out);
  }
  // The whole way for someone on foot, doors and lawns included.
  walk(world, sx, sz, gx, gz) {
    if (Math.hypot(sx - gx, sz - gz) < 30 && clearLine(world, [sx, sz], [gx, gz])) return [[sx, sz], [gx, gz]];
    const a = this.approach(world, sx, sz)?.reverse() || [[sx, sz]], key = gx + ',' + gz; if (this.door?.key !== key) { let line = this.approach(world, gx, gz); const way = !line && this.nearest(gx, gz, 160);
      // A door on a closed terrace cannot be walked to: the way ends on the street nearest to it.
      if (!line) line = way && way.d > 1 && !clearLine(world, [way.x, way.z], [gx, gz], .36) ? [[way.x, way.z]] : [[gx, gz]]; this.door = { key, line }; } const b = this.door.line;
    // A stretch with no way round it is closed, and the search looks elsewhere.
    for (let go = 0; ; go++) { const shut = [], line = this.mend(world, tidy([...a, ...this.find(...a.at(-1), ...b[0]), ...b]), shut); let closed = 0; for (const [x, z] of shut) { const s = this.nearest(x, z, 1.5)?.seg, way = s && this.links[s.a].find(l => l.to === s.b)?.way; if (way && !way.shut) { way.shut = true; closed++; } } if (!closed || go > 2) return line; }
  }
  // [[x, z] …] from start to goal over the ways; a straight line when none is near.
  find(sx, sz, gx, gz, riding = false) {
    const drive = s => this.part[s.a] === this.main && !s.walk, a = this.nearest(sx, sz, 160, riding ? drive : undefined) || this.nearest(sx, sz), b = this.nearest(gx, gz, 160, riding ? drive : undefined) || this.nearest(gx, gz);
    if (!a || !b) return [[sx, sz], [gx, gz]];
    if (a.seg === b.seg) return tidy([[sx, sz], [a.x, a.z], [b.x, b.z], [gx, gz]]);
    const { score, from, done, x, z } = this; score.fill(Infinity); done.fill(0); from.fill(-1); const heap = new Heap(), h = n => Math.hypot(x[n] - b.x, z[n] - b.z);
    for (const n of [a.seg.a, a.seg.b]) { score[n] = Math.hypot(x[n] - a.x, z[n] - a.z) * a.seg.cost; heap.push(n, score[n] + h(n)); }
    let best = Infinity, end = -1;
    while (heap.size) { const n = heap.pop(); if (done[n]) continue; done[n] = 1; if (score[n] >= best) break;
      if (n === b.seg.a || n === b.seg.b) { const s = score[n] + h(n) * b.seg.cost; if (s < best) { best = s; end = n; } }
      for (const l of this.links[n]) { const s = score[n] + l.l * this.price(l.way, riding); if (s < score[l.to]) { score[l.to] = s; from[l.to] = n; heap.push(l.to, s + h(l.to)); } } }
    if (end < 0) return [[sx, sz], [gx, gz]];
    const line = [[gx, gz], [b.x, b.z]]; for (let n = end; n >= 0; n = from[n]) line.push([x[n], z[n]]); line.push([a.x, a.z], [sx, sz]); return tidy(line.reverse());
  }
}
function clearLine(world, a, b, room = .45) { const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / .8); let y = world.heightAt(a[0], a[1]); for (let i = 1; i <= n; i++) { const x = a[0] + (b[0] - a[0]) * i / n, z = a[1] + (b[1] - a[1]) * i / n, h = world.heightAt(x, z); if (i < n && world.collides(x, z, room) || Math.abs(h - y) > .7) return false; y = h; } return true; }
function straighten(world, line) { const out = [line[0]]; let i = 0; while (i < line.length - 1) { let j = Math.min(line.length - 1, i + 24); while (j > i + 1 && !clearLine(world, line[i], line[j], .8)) j--; out.push(line[j]); i = j; } return out; }
function tidy(line) { return line.filter((p, i) => !i || Math.hypot(p[0] - line[i - 1][0], p[1] - line[i - 1][1]) > .05); }
class Heap {
  constructor() { this.n = []; this.p = []; }
  get size() { return this.n.length; }
  push(n, p) { const N = this.n, P = this.p; let i = N.length; N.push(n); P.push(p); while (i) { const u = (i - 1) >> 1; if (P[u] <= p) break; N[i] = N[u]; P[i] = P[u]; i = u; } N[i] = n; P[i] = p; }
  pop() { const N = this.n, P = this.p, top = N[0], n = N.pop(), p = P.pop(); if (N.length) { let i = 0; for (;;) { let c = i * 2 + 1; if (c >= N.length) break; if (c + 1 < N.length && P[c + 1] < P[c]) c++; if (P[c] >= p) break; N[i] = N[c]; P[i] = P[c]; i = c; } N[i] = n; P[i] = p; } return top; }
}

// A line with running distances, so a point on it can be asked for by metres.
export class Line {
  constructor(points) { this.points = points; this.at = [0]; for (let i = 1; i < points.length; i++) this.at.push(this.at[i - 1] + Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1])); this.length = this.at.at(-1); }
  // How far along the line a walker is, looking near where they were before.
  project(x, z, before = 0) {
    let best = { s: before, d: Infinity }; const p = this.points;
    for (let i = 1; i < p.length; i++) { if (this.at[i] < before - 30 || this.at[i - 1] > before + 90) continue; const dx = p[i][0] - p[i - 1][0], dz = p[i][1] - p[i - 1][1], l = this.at[i] - this.at[i - 1] || 1, t = Math.max(0, Math.min(1, ((x - p[i - 1][0]) * dx + (z - p[i - 1][1]) * dz) / (l * l))), d = Math.hypot(p[i - 1][0] + dx * t - x, p[i - 1][1] + dz * t - z); if (d < best.d) best = { s: this.at[i - 1] + l * t, d }; }
    return best;
  }
  point(s, out) { let i = 1; while (i < this.at.length - 1 && this.at[i] < s) i++; const a = this.points[i - 1], b = this.points[i] || a, l = this.at[i] - this.at[i - 1] || 1, t = Math.max(0, Math.min(1, (s - this.at[i - 1]) / l)); out.x = a[0] + (b[0] - a[0]) * t; out.z = a[1] + (b[1] - a[1]) * t; out.dx = (b[0] - a[0]) / l; out.dz = (b[1] - a[1]) / l; return out; }
}
