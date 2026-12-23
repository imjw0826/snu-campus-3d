import { inside, openRing, ringDistance } from './mesh-kit.js?v=20261223-a';
import { roadWidth, isWalk } from './ground.js?v=20261223-a';
import { Routes, flat, regions } from './native.js?v=20261223-a';

// Finds walkable lines round buildings on a 1 m grid. The map leaves many ways
// ending in the open, running into a building or stopping short of the next
// one; these are joined here (estimated lines) before the ground is graded.
const X0 = -798, Z0 = -1398, W = 1596, H = 2796, GROW = .9;
export class Router {
  constructor(data) {
    this.core = new Routes(X0, Z0, W, H); this.every = new Uint8Array(1); const fill = (ring, grow, value) => this.core.fill(flat(openRing(ring)), grow, value);
    for (const l of data.land) if (l.type === 'pitch') fill(l.points, .5, 2); else if (l.type === 'water') fill(l.points, 1.5, 1);
    for (const b of data.buildings) if (!b.parent) fill(b.footprint, GROW, 1);
  }
  id(x, z) { return this.core.id(x, z); }
  own(points, half, label) { this.core.own(flat(points), half, label); if (label >= this.every.length) this.every = new Uint8Array(label * 2).fill(1, 1); }
  // Steps, columns and canopies of the finished models are obstacles too.
  stamp3d(m) { this.core.stamp(m.bits, m.n, m.x0, m.z0, m.S); }
  // Cheapest line from a point to a cell (number) or to the ways with an accepted label.
  find(start, goal = this.every, limit = 40, within = 7) {
    const cell = typeof goal === 'number', line = this.core.find(start[0], start[1], cell ? goal : -1, cell ? new Uint8Array(0) : goal, limit, within), out = [];
    for (let i = 0; i < line.length; i += 2) out.push([line[i], line[i + 1]]); return out.length ? out : null;
  }
  except(label) { const a = this.every.slice(); a[label] = 0; return a; }
}

export function linkStreets(data) {
  const router = new Router(data), fine = p => router.id(...p) >= 0, out = [], walk = r => isWalk(r.type) && !r.bridge && !r.tunnel && !r.area && !r.covered;
  const extra = [], built = regions(data.buildings.filter(b => !b.parent).map(b => b.footprint));
  const deep = p => built.at(p[0], p[1]) >= 0 && data.buildings.some(b => !b.parent && Math.abs(b.center[0] - p[0]) < 110 && Math.abs(b.center[1] - p[1]) < 110 && inside(p[0], p[1], b.footprint) && ringDistance(p[0], p[1], b.footprint) > .8);
  // 1. A way that runs into a building goes round it instead.
  for (const r of data.streets) {
    if (!walk(r) || r.type === 'steps' || !r.points.some(fine)) { out.push(r); continue; }
    const pts = []; r.points.forEach((p, i) => { if (i) { const a = r.points[i - 1], n = Math.max(1, Math.ceil(Math.hypot(p[0] - a[0], p[1] - a[1]) / 1.5)); for (let k = 1; k <= n; k++) pts.push([a[0] + (p[0] - a[0]) * k / n, a[1] + (p[1] - a[1]) * k / n]); } else pts.push(p); });
    const bad = pts.map(deep); if (!bad.some(Boolean) || THROUGH.has(r.id)) { out.push(r); continue; }
    let run = []; const runs = []; pts.forEach((p, i) => { if (bad[i]) { if (run.length) runs.push(run); run = []; } else run.push(p); }); if (run.length) runs.push(run);
    let made = runs[0] || [];
    for (let k = 1; k < runs.length; k++) { const a = made.at(-1), b = runs[k][0], line = router.find(a, router.id(...b), Math.hypot(b[0] - a[0], b[1] - a[1]) * 2.2 + 25); if (line) made = [...made, ...line.slice(1), ...runs[k]]; else { if (made.length > 1) out.push({ ...r, points: made }); made = runs[k]; } }
    if (made.length > 1) out.push({ ...r, points: made });
  }
  // 2. Loose ends reach for the nearest other way.
  const all = out.filter(r => !r.area); all.forEach((r, i) => router.own(r.points, roadWidth(r) / 2, i + 1));
  const ends = new Map(); for (const r of all) for (const p of [r.points[0], r.points.at(-1)]) { const k = p[0].toFixed(1) + ',' + p[1].toFixed(1); ends.set(k, (ends.get(k) || 0) + 1); }
  const touches = (p, r) => ends.get(p[0].toFixed(1) + ',' + p[1].toFixed(1)) > 1 || all.some(q => q !== r && !q.bridge && Math.abs(q.points[0][0] - p[0]) < 400 && q.points.some((b, k) => k && near(p, q.points[k - 1], b) < .6));
  all.forEach((r, i) => { if (r.bridge || r.type === 'path') return; for (const p of [r.points[0], r.points.at(-1)]) { if (!fine(p) || touches(p, r)) continue;
    const line = router.find(p, router.except(i + 1), isWalk(r.type) ? 32 : 14); if (line && line.length > 1) extra.push({ id: 'link' + r.id, type: isWalk(r.type) ? 'footway' : 'service', name: '', surface: r.surface, points: line, estimated: true, ...(isWalk(r.type) ? {} : { service: 'driveway' }) }); } });
  // 3. Whatever is still an island is tied to the main network.
  const ways = [...all, ...extra], parent = ways.map((_, i) => i), root = i => { while (parent[i] !== i) i = parent[i] = parent[parent[i]]; return i; };
  extra.forEach((r, i) => router.own(r.points, 1.3, all.length + i + 1));
  const cell = new Map(); ways.forEach((r, i) => { const h = roadWidth(r) / 2; for (let k = 1; k < r.points.length; k++) { const a = r.points[k - 1], b = r.points[k], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 1.5)); for (let s = 0; s <= n; s++) { const x = a[0] + (b[0] - a[0]) * s / n, z = a[1] + (b[1] - a[1]) * s / n, key = Math.round(x / 2) * 5000 + Math.round(z / 2); for (const d of [0, 1, -1, 5000, -5000]) { const o = cell.get(key + d); if (o !== undefined && root(o) !== root(i)) parent[root(o)] = root(i); } cell.set(key, i); } } });
  const size = new Map(); ways.forEach((r, i) => size.set(root(i), (size.get(root(i)) || 0) + r.points.length)); const main = [...size].sort((a, b) => b[1] - a[1])[0][0];
  for (const [island] of [...size].sort((a, b) => b[1] - a[1]).slice(1)) { if (root(island) === root(main)) continue; const network = Uint8Array.from([0, ...ways.map((_, i) => root(i) === root(main) ? 1 : 0)]), members = ways.map((r, i) => i).filter(i => root(i) === root(island)); let best = null;
    for (const i of members) for (const p of [ways[i].points[0], ways[i].points.at(-1)]) { if (!fine(p)) continue; const line = router.find(p, network, 70); if (line && (!best || line.length && len(line) < len(best))) best = line; }
    if (best) { extra.push({ id: 'tie' + island, type: 'footway', name: '', points: best, estimated: true }); parent[root(island)] = root(main); } }
  built.free(); return { streets: [...out, ...extra], router, added: extra.length };
}
const THROUGH = new Set(), len = l => l.reduce((s, p, i) => i ? s + Math.hypot(p[0] - l[i - 1][0], p[1] - l[i - 1][1]) : 0, 0);
function near(p, a, b) { const dx = b[0] - a[0], dz = b[1] - a[1], t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / (dx * dx + dz * dz || 1))); return Math.hypot(p[0] - a[0] - dx * t, p[1] - a[1] - dz * t); }
