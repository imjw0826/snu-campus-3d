import { inside, openRing, ringDistance } from './mesh-kit.js?v=20261222-c';
import { roadWidth, isWalk } from './ground.js?v=20261222-c';

// Finds walkable lines round buildings on a 1 m grid. The map leaves many ways
// ending in the open, running into a building or stopping short of the next
// one; these are joined here (estimated lines) before the ground is graded.
const X0 = -798, Z0 = -1398, W = 1596, H = 2796, GROW = .9;
export class Router {
  constructor(data) {
    this.block = new Uint8Array(W * H); this.owner = new Int32Array(W * H);
    const fill = (ring, grow, value) => { const q = openRing(ring), xs = q.map(p => p[0]), zs = q.map(p => p[1]);
      for (let j = Math.max(0, Math.floor(Math.min(...zs) - grow - Z0)); j <= Math.min(H - 1, Math.max(...zs) + grow - Z0); j++) for (let i = Math.max(0, Math.floor(Math.min(...xs) - grow - X0)); i <= Math.min(W - 1, Math.max(...xs) + grow - X0); i++) { const x = X0 + i + .5, z = Z0 + j + .5; if (inside(x, z, q) || grow && ringDistance(x, z, q) < grow) this.block[j * W + i] = value; } };
    for (const l of data.land) if (l.type === 'pitch') fill(l.points, .5, 2); else if (l.type === 'water') fill(l.points, 1.5, 1);
    for (const b of data.buildings) if (!b.parent) fill(b.footprint, GROW, 1);
    this.cost = new Float32Array(W * H); this.from = new Int32Array(W * H); this.stamp = new Int32Array(W * H); this.run = 0;
  }
  id(x, z) { const i = Math.floor(x - X0), j = Math.floor(z - Z0); return i < 1 || j < 1 || i >= W - 1 || j >= H - 1 ? -1 : j * W + i; }
  at(id) { return [X0 + id % W + .5, Z0 + Math.floor(id / W) + .5]; }
  own(points, half, label) { for (let k = 1; k < points.length; k++) { const a = points[k - 1], b = points[k], l = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.ceil(l)); for (let s = 0; s <= n; s++) { const x = a[0] + (b[0] - a[0]) * s / n, z = a[1] + (b[1] - a[1]) * s / n, r = Math.max(0, Math.floor(half - .4)); for (let u = -r; u <= r; u++) for (let v = -r; v <= r; v++) { const id = this.id(x + u, z + v); if (id >= 0) this.owner[id] = label; } } } }
  // Steps, columns and canopies of the finished models are obstacles too.
  stamp3d(m) { for (let j = 0; j < m.n; j++) for (let i = 0; i < m.n; i++) if (m.bits[j * m.n + i]) { const id = this.id(m.x0 + (i + .5) * m.S, m.z0 + (j + .5) * m.S); if (id >= 0) this.block[id] = 1; } }
  // Cheapest line from a point to the first cell accepted by `goal`.
  find(start, goal, limit = 40, within = 7) {
    const first = this.id(...start); if (first < 0) return null; const run = ++this.run, heap = [[0, first]], { cost, from, stamp, block } = this; stamp[first] = run; cost[first] = 0; from[first] = -1;
    const push = e => { let i = heap.push(e) - 1; while (i) { const p = i - 1 >> 1; if (heap[p][0] <= e[0]) break; heap[i] = heap[p]; i = p; } heap[i] = e; };
    const pop = () => { const top = heap[0], e = heap.pop(); if (heap.length) { let i = 0; for (;;) { let c = 2 * i + 1; if (c >= heap.length) break; if (c + 1 < heap.length && heap[c + 1][0] < heap[c][0]) c++; if (heap[c][0] >= e[0]) break; heap[i] = heap[c]; i = c; } heap[i] = e; } return top; };
    while (heap.length) { const [d, id] = pop(); if (d > cost[id] + 1e-6) continue; if (d > limit) return null;
      if (id !== first && goal(id)) { const line = []; for (let k = id; k >= 0; k = from[k]) line.push(this.at(k)); line.reverse(); line[0] = start; return this.pull(line); }
      for (let v = -1; v <= 1; v++) for (let u = -1; u <= 1; u++) { if (!u && !v) continue; const n = id + v * W + u, x = n % W; if (x < 1 || x > W - 2 || n < W || n >= W * (H - 1)) continue; if (block[n] === 1 && !(block[id] === 1 && d < within)) continue;
        const c = d + (u && v ? 1.414 : 1) * (block[n] ? 4 : 1); if (stamp[n] !== run || c < cost[n] - 1e-6) { stamp[n] = run; cost[n] = c; from[n] = id; push([c, n]); } } }
    return null;
  }
  free(a, b) { const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) * 2); for (let s = 0; s <= n; s++) { const id = this.id(a[0] + (b[0] - a[0]) * s / n, a[1] + (b[1] - a[1]) * s / n); if (id < 0 || this.block[id]) return false; } return true; }
  pull(line) { const out = [line[0]]; let i = 0; while (i < line.length - 1) { let k = i + 1; for (let j = Math.min(line.length - 1, i + 60); j > i + 1; j--) if (this.free(line[i], line[j])) { k = j; break; } out.push(line[k]); i = k; } return out; }
}

export function linkStreets(data) {
  const router = new Router(data), fine = p => router.id(...p) >= 0, out = [], walk = r => isWalk(r.type) && !r.bridge && !r.tunnel && !r.area && !r.covered;
  const solid = p => { const id = router.id(...p); return id >= 0 && router.block[id] === 1; }, extra = [];
  const deep = p => data.buildings.some(b => !b.parent && Math.abs(b.center[0] - p[0]) < 110 && Math.abs(b.center[1] - p[1]) < 110 && inside(p[0], p[1], b.footprint) && ringDistance(p[0], p[1], b.footprint) > .8);
  // 1. A way that runs into a building goes round it instead.
  for (const r of data.streets) {
    if (!walk(r) || r.type === 'steps' || !r.points.some(fine)) { out.push(r); continue; }
    const pts = []; r.points.forEach((p, i) => { if (i) { const a = r.points[i - 1], n = Math.max(1, Math.ceil(Math.hypot(p[0] - a[0], p[1] - a[1]) / 1.5)); for (let k = 1; k <= n; k++) pts.push([a[0] + (p[0] - a[0]) * k / n, a[1] + (p[1] - a[1]) * k / n]); } else pts.push(p); });
    const bad = pts.map(deep); if (!bad.some(Boolean) || THROUGH.has(r.id)) { out.push(r); continue; }
    let run = []; const runs = []; pts.forEach((p, i) => { if (bad[i]) { if (run.length) runs.push(run); run = []; } else run.push(p); }); if (run.length) runs.push(run);
    let made = runs[0] || [];
    for (let k = 1; k < runs.length; k++) { const a = made.at(-1), b = runs[k][0], goal = router.id(...b), line = router.find(a, id => id === goal, Math.hypot(b[0] - a[0], b[1] - a[1]) * 2.2 + 25); if (line) made = [...made, ...line.slice(1), ...runs[k]]; else { if (made.length > 1) out.push({ ...r, points: made }); made = runs[k]; } }
    if (made.length > 1) out.push({ ...r, points: made });
  }
  // 2. Loose ends reach for the nearest other way.
  const all = out.filter(r => !r.area); all.forEach((r, i) => router.own(r.points, roadWidth(r) / 2, i + 1));
  const joined = (p, i) => { for (let u = -1; u <= 1; u++) for (let v = -1; v <= 1; v++) { const id = router.id(p[0] + u, p[1] + v); if (id >= 0 && router.owner[id] && router.owner[id] !== i) return true; } return false; };
  const ends = new Map(); for (const r of all) for (const p of [r.points[0], r.points.at(-1)]) { const k = p[0].toFixed(1) + ',' + p[1].toFixed(1); ends.set(k, (ends.get(k) || 0) + 1); }
  const touches = (p, r) => ends.get(p[0].toFixed(1) + ',' + p[1].toFixed(1)) > 1 || all.some(q => q !== r && !q.bridge && Math.abs(q.points[0][0] - p[0]) < 400 && q.points.some((b, k) => k && near(p, q.points[k - 1], b) < .6));
  all.forEach((r, i) => { if (r.bridge || r.type === 'path') return; for (const p of [r.points[0], r.points.at(-1)]) { if (!fine(p) || touches(p, r)) continue;
    const line = router.find(p, id => router.owner[id] && router.owner[id] !== i + 1, isWalk(r.type) ? 32 : 14); if (line && line.length > 1) extra.push({ id: 'link' + r.id, type: isWalk(r.type) ? 'footway' : 'service', name: '', surface: r.surface, points: line, estimated: true, ...(isWalk(r.type) ? {} : { service: 'driveway' }) }); } });
  // 3. Whatever is still an island is tied to the main network.
  const ways = [...all, ...extra], parent = ways.map((_, i) => i), root = i => { while (parent[i] !== i) i = parent[i] = parent[parent[i]]; return i; };
  extra.forEach((r, i) => router.own(r.points, 1.3, all.length + i + 1));
  const cell = new Map(); ways.forEach((r, i) => { const h = roadWidth(r) / 2; for (let k = 1; k < r.points.length; k++) { const a = r.points[k - 1], b = r.points[k], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 1.5)); for (let s = 0; s <= n; s++) { const x = a[0] + (b[0] - a[0]) * s / n, z = a[1] + (b[1] - a[1]) * s / n, key = Math.round(x / 2) * 5000 + Math.round(z / 2); for (const d of [0, 1, -1, 5000, -5000]) { const o = cell.get(key + d); if (o !== undefined && root(o) !== root(i)) parent[root(o)] = root(i); } cell.set(key, i); } } });
  const size = new Map(); ways.forEach((r, i) => size.set(root(i), (size.get(root(i)) || 0) + r.points.length)); const main = [...size].sort((a, b) => b[1] - a[1])[0][0];
  for (const [island] of [...size].sort((a, b) => b[1] - a[1]).slice(1)) { if (root(island) === root(main)) continue; const members = ways.map((r, i) => i).filter(i => root(i) === root(island)); let best = null;
    for (const i of members) for (const p of [ways[i].points[0], ways[i].points.at(-1)]) { if (!fine(p)) continue; const line = router.find(p, id => router.owner[id] && root(router.owner[id] - 1) === root(main), 70); if (line && (!best || line.length && len(line) < len(best))) best = line; }
    if (best) { extra.push({ id: 'tie' + island, type: 'footway', name: '', points: best, estimated: true }); parent[root(island)] = root(main); } }
  return { streets: [...out, ...extra], router, added: extra.length };
}
const THROUGH = new Set(), len = l => l.reduce((s, p, i) => i ? s + Math.hypot(p[0] - l[i - 1][0], p[1] - l[i - 1][1]) : 0, 0);
function near(p, a, b) { const dx = b[0] - a[0], dz = b[1] - a[1], t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz || 1))); return Math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dz * t); }
