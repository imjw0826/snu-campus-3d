import * as THREE from 'three';
import { Kit, PAT, inside } from './mesh-kit.js?v=20261225-b';
import { isWalk } from './ground.js?v=20261225-b';

// Ways the map leads through a building get a real opening: the model is cut
// along the way and the cut is lined with walls and a ceiling.
const THROUGH = new Set(['10-1', '60', '302']); // driven or walked under, though not tagged so on the map
export function findPassages(site) {
  const out = new Map();
  for (const r of site.roads) {
    if (r.bridge || r.area || r.type === 'path') continue;
    const half = isWalk(r.type) ? 2.1 : 3.2;
    for (const b of site.buildings) {
      if (!r.tunnel && !THROUGH.has(b.number)) continue;
      if (!r.points.some(p => Math.hypot(p[0] - b.center[0], p[1] - b.center[1]) < 160)) continue;
      let run = null, prev = null, was = false;
      const end = p => { if (run && (p || r.tunnel)) { run.push(p || prev); if (run.length > 3) (out.get(b) || out.set(b, []).get(b)).push({ half, points: run }); } run = null; };
      for (let i = 1; i < r.points.length; i++) {
        const a = r.points[i - 1], c = r.points[i], n = Math.max(1, Math.ceil(Math.hypot(c[0] - a[0], c[1] - a[1]) / 1.5));
        for (let k = i > 1 ? 1 : 0; k <= n; k++) {
          const p = [a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n], now = inside(p[0], p[1], b.footprint);
          if (now && !was) run = [prev || p]; if (now) run?.push(p); if (!now && was) end(p);
          was = now; prev = p;
        }
      }
      if (was) end(null);
    }
  }
  return out;
}

const HEAD = 3.3;
function cells(passage, ground) { // one box per step along the way, each with its own floor
  const { points, half } = passage, out = [];
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1], b = points[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]); if (l < .05) continue;
    const ux = (b[0] - a[0]) / l, uz = (b[1] - a[1]) / l, more = i === 1 || i === points.length - 1 ? 3.4 : .05;
    const s0 = i === 1 ? -more : -.05, s1 = i === points.length - 1 ? l + more : l + .05, ya = ground.height(...a), yb = ground.height(...b);
    out.push({ a, b, ux, uz, half, s0, s1, lo: Math.min(ya, yb) - 1.5, hi: Math.max(ya, yb) + HEAD, first: i === 1, last: i === points.length - 1 });
  }
  return out;
}
export function carve(root, passages, ground, least = 25) {
  root.updateMatrixWorld(true);
  const boxes = passages.flatMap(p => cells(p, ground)), kit = new Kit(), v = new THREE.Vector3(); let removed = 0;
  // Each box as inward half-spaces nx*x + ny*y + nz*z >= d.
  const planes = boxes.map(c => { const s = c.a[0] * c.ux + c.a[1] * c.uz, t = c.a[0] * -c.uz + c.a[1] * c.ux; return [[c.ux, 0, c.uz, s + c.s0], [-c.ux, 0, -c.uz, -s - c.s1], [-c.uz, 0, c.ux, t - c.half], [c.uz, 0, -c.ux, -t - c.half], [0, 1, 0, c.lo], [0, -1, 0, -c.hi]]; });
  const bounds = boxes.map(c => new THREE.Box3().setFromPoints([-1, 1].flatMap(k => [c.s0, c.s1].flatMap(s => [c.lo, c.hi].map(y => new THREE.Vector3(c.a[0] + c.ux * s - c.uz * c.half * k, y, c.a[1] + c.uz * s + c.ux * c.half * k))))));
  const split = (poly, [nx, ny, nz, d]) => { const i = [], o = []; for (let k = 0; k < poly.length; k++) { const p = poly[k], q = poly[(k + 1) % poly.length], e = p.x * nx + p.y * ny + p.z * nz - d, f = q.x * nx + q.y * ny + q.z * nz - d; (e >= 0 ? i : o).push(p); if ((e >= 0) !== (f >= 0)) { const m = p.clone().lerp(q, e / (e - f)); i.push(m); o.push(m); } } return [i, o]; };
  const area = p => { let s = 0; for (let k = 2; k < p.length; k++) s += p[k - 1].clone().sub(p[0]).cross(p[k].clone().sub(p[0])).length() / 2; return s; };
  const cut = (geometry, matrix) => { // null when untouched
    const box = (geometry.boundingBox || (geometry.computeBoundingBox(), geometry.boundingBox)).clone().applyMatrix4(matrix), hit = boxes.map((_, i) => i).filter(i => bounds[i].intersectsBox(box)); if (!hit.length) return null;
    const pos = geometry.attributes.position, ix = geometry.index, n = ix ? ix.count : pos.count, out = [], normals = [], back = matrix.clone().invert(); let changed = false;
    for (let t = 0; t < n; t += 3) {
      let parts = [[0, 1, 2].map(k => new THREE.Vector3().fromBufferAttribute(pos, ix ? ix.getX(t + k) : t + k).applyMatrix4(matrix))];
      for (const h of hit) parts = parts.flatMap(poly => { let rest = poly; const keep = []; for (const plane of planes[h]) { const [i, o] = split(rest, plane); if (o.length > 2) keep.push(o); rest = i; if (rest.length < 3) return [poly]; } removed += area(rest); changed = true; return keep; });
      for (const poly of parts) for (let k = 2; k < poly.length; k++) { const tri = [poly[0], poly[k - 1], poly[k]].map(p => p.clone().applyMatrix4(back)), m = tri[1].clone().sub(tri[0]).cross(tri[2].clone().sub(tri[0])); if (m.lengthSq() < 1e-14) continue; m.normalize(); for (const p of tri) { out.push(p.x, p.y, p.z); normals.push(m.x, m.y, m.z); } }
    }
    if (!changed) return null; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(out, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(normals, 3)); return g;
  };
  const meshes = []; root.traverse(m => { if (m.isMesh && !Array.isArray(m.material)) meshes.push(m); });
  const swaps = [];
  for (const m of meshes) {
    if (!m.isInstancedMesh) { const g = cut(m.geometry, m.matrixWorld); if (g) swaps.push(() => { m.geometry = g; }); continue; }
    const one = new THREE.Matrix4(), hidden = new THREE.Matrix4().makeScale(0, 0, 0);
    for (let k = 0; k < m.count; k++) { m.getMatrixAt(k, one); const world = m.matrixWorld.clone().multiply(one), g = cut(m.geometry, world); if (!g) continue; const local = one.clone(), i = k; swaps.push(() => { const piece = new THREE.Mesh(g, m.material); piece.castShadow = m.castShadow; piece.receiveShadow = true; piece.applyMatrix4(local); m.add(piece); m.setMatrixAt(i, hidden); }); }
  }
  if (removed < least) return null; // the model already leaves the way open
  for (const s of swaps) s();
  for (const c of boxes) {
    const at = (s, k, y) => [c.a[0] + c.ux * s - c.uz * k, y, c.a[1] + c.uz * s + c.ux * k], s0 = c.first ? 1 : 0, l = Math.hypot(c.b[0] - c.a[0], c.b[1] - c.a[1]), s1 = c.last ? Math.max(s0, l - 1) : l, w = c.half - .02, top = c.hi - .02;
    // Where two ways meet or run side by side the walls leave the way open.
    const n = Math.max(1, Math.round((s1 - s0) / .5)), open = (s, k) => { const [x, , z] = at(s, k, 0); return boxes.some(o => { if (o === c) return false; const dx = x - o.a[0], dz = z - o.a[1], t = dx * o.ux + dz * o.uz; return t > o.s0 && t < o.s1 && Math.abs(dz * o.ux - dx * o.uz) < o.half - .15; }); };
    for (const k of [-w, w]) for (let e = 0; e < n; e++) for (const side of [1, -1]) { const p = s0 + (s1 - s0) * e / n, q = s0 + (s1 - s0) * (e + 1) / n; if (!open((p + q) / 2, k)) kit.face([at(p, k, c.lo), at(q, k, c.lo), at(q, k, top), at(p, k, top)], '#b8b4aa', PAT.concrete, [-c.uz * side, 0, c.ux * side]); }
    for (const side of [1, -1]) kit.face([at(s0, -w, top), at(s1, -w, top), at(s1, w, top), at(s0, w, top)], '#d8d6cf', 0, [0, side, 0]);
  }
  const lining = kit.mesh(true, true, true); lining.receiveShadow = true; return lining;
}
