import * as THREE from 'three';
import { lite } from './device.js?v=20261225-d';
import { CARS, CAR_KINDS } from './cars.js?v=20261225-d';
import { kitMaterial, random } from './mesh-kit.js?v=20261225-d';
import { isWalk } from './ground.js?v=20261225-d';

// Cars and campus buses that follow the mapped roads near the walker, keep to
// the right and brake for whoever stands ahead. Which vehicle drives where is made up.
const PAINT = ['#eceeed', '#e4e6e5', '#cfd3d4', '#8f979b', '#5d6468', '#2f3437', '#1f2326', '#b8bec1', '#3f526c', '#7c2f2b'], UP = new THREE.Vector3(0, 1, 0);
const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), T = new THREE.Quaternion(), V = new THREE.Vector3(), S = new THREE.Vector3(1, 1, 1), X = new THREE.Vector3(1, 0, 0);
export class Traffic {
  constructor(streets, ground, shapes) {
    this.ground = ground; this.rnd = random(88); this.max = lite ? 5 : 13; this.list = []; this.group = new THREE.Group(); this.group.visible = false;
    const mesh = (g, n) => { const m = new THREE.InstancedMesh(g, kitMaterial, n); m.count = 0; m.frustumCulled = false; m.castShadow = m.receiveShadow = true; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.setColorAt(0, new THREE.Color('#fff')); this.group.add(m); return m; };
    this.cars = Object.fromEntries(Object.entries(CARS).map(([k, g]) => [k, mesh(g, this.max)])); this.buses = mesh(shapes.bus, 4);
    this.ways = streets.roads.filter(r => !isWalk(r.type) && !r.area && !r.bridge && !r.tunnel && r.half >= 2.9 && r.service !== 'parking_aisle' && r.points.length > 1); this.joints = new Map();
    this.ways.forEach(r => [0, r.points.length - 1].forEach(i => { const k = this.key(r.points[i]); (this.joints.get(k) || this.joints.set(k, []).get(k)).push([r, i]); }));
    this.spots = this.ways.flatMap(r => r.points.slice(1).map((p, i) => ({ r, i, x: p[0], z: p[1] })));
  }
  key(p) { return `${Math.round(p[0])},${Math.round(p[1])}`; }
  spawn(p, first) {
    const s = this.spots[Math.floor(this.rnd() * this.spots.length)]; if (!s) return; const d = Math.hypot(s.x - p.x, s.z - p.z); if (d > 230 || d < (first ? 30 : 130)) return;
    if (this.list.some(c => Math.hypot(c.x - s.x, c.z - s.z) < 16)) return; const bus = s.r.half >= 3.4 && this.list.filter(c => c.bus).length < (lite ? 1 : 3) && this.rnd() < .3;
    this.list.push({ kind: CAR_KINDS[Math.floor(this.rnd() * CAR_KINDS.length)], r: s.r, i: s.i, t: 0, dir: s.r.oneway || this.rnd() < .5 ? 1 : -1, bus, top: (bus ? 7 : 8.5) + this.rnd() * 2, v: 5, color: PAINT[Math.floor(this.rnd() * PAINT.length)], x: s.x, z: s.z, turn: null, pitch: 0 });
  }
  step(c, dt, p) {
    const pts = c.r.points; let a = pts[c.i], b = pts[c.i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || .01, s = c.dir > 0 ? c.t : l - c.t; const fx = Math.sin(c.turn || 0), fz = Math.cos(c.turn || 0);
    // Brake for the walker or the vehicle in front.
    let gap = 99; const ahead = (x, z, r) => { const dx = x - c.x, dz = z - c.z, f = dx * fx + dz * fz; if (f > 0 && f < 24 && Math.abs(dx * fz - dz * fx) < r) gap = Math.min(gap, f); }; ahead(p.x, p.z, 1.9); for (const o of this.list) if (o !== c && Math.cos((o.turn || 0) - (c.turn || 0)) > .2) ahead(o.x, o.z, 1.7);
    const want = Math.min(c.top, Math.max(0, (gap - (c.bus ? 9.5 : 5.5)) * .9)) * (1 - Math.min(.55, Math.abs(c.bend || 0) * 1.4)); c.v += THREE.MathUtils.clamp(want - c.v, -9 * dt, 2.2 * dt); c.t += c.v * dt;
    while (c.t > l) { c.t -= l; const next = c.i + c.dir; if (next >= 0 && next < c.r.points.length - 1) c.i = next; else { const end = c.dir > 0 ? c.r.points.length - 1 : 0, at = c.r.points[end], ways = (this.joints.get(this.key(at)) || []).filter(([r, i]) => r !== c.r && !(r.oneway && i !== 0)); if (!ways.length) return false; const [r, i] = ways[Math.floor(this.rnd() * ways.length)]; c.r = r; c.dir = i === 0 ? 1 : -1; c.i = i === 0 ? 0 : r.points.length - 2; }
      a = c.r.points[c.i]; b = c.r.points[c.i + 1]; l = Math.hypot(b[0] - a[0], b[1] - a[1]) || .01; }
    s = c.dir > 0 ? c.t / l : 1 - c.t / l; const ux = (b[0] - a[0]) / l * c.dir, uz = (b[1] - a[1]) / l * c.dir, o = c.r.oneway ? 0 : c.r.half * .46, x = a[0] + (b[0] - a[0]) * s - uz * o, z = a[1] + (b[1] - a[1]) * s + ux * o;
    if (c.turn === null) { c.turn = Math.atan2(ux, uz); c.x = x; c.z = z; } const e = Math.min(1, dt * 4); c.x += (x - c.x) * e + ux * c.v * dt * (1 - e) * .0; c.z += (z - c.z) * e; let d = Math.atan2(ux, uz) - c.turn; d = Math.atan2(Math.sin(d), Math.cos(d)); c.bend = d; c.turn += d * Math.min(1, dt * 3.2);
    const L = c.bus ? 4 : 1.4, h = k => this.ground.height(c.x + Math.sin(c.turn) * L * k, c.z + Math.cos(c.turn) * L * k), h0 = h(-1), h1 = h(1); c.y = (h0 + h1) / 2 + .055; c.pitch = Math.atan2(h1 - h0, 2 * L); return true;
  }
  update(dt, p) {
    this.list = this.list.filter(c => Math.hypot(c.x - p.x, c.z - p.z) < 260); for (let k = this.filled ? 4 : 1500; k-- && this.list.length < this.max;) this.spawn(p, !this.filled); this.filled = true;
    this.list = this.list.filter(c => this.step(c, dt, p)); const n = { sedan: 0, suv: 0, hatch: 0 }; let b = 0;
    // The car shape's nose points to -z, the bus's to +z.
    for (const c of this.list) { const m = c.bus ? this.buses : this.cars[c.kind], i = c.bus ? b++ : n[c.kind]++; if (i >= m.instanceMatrix.count) continue; Q.setFromAxisAngle(UP, c.turn + (c.bus ? 0 : Math.PI)).multiply(T.setFromAxisAngle(X, c.bus ? -c.pitch : c.pitch)); m.setMatrixAt(i, M.compose(V.set(c.x, c.y, c.z), Q, S)); if (!c.bus) m.setColorAt(i, COLOR.set(c.color)); }
    for (const k in n) this.cars[k].count = Math.min(n[k], this.max); this.buses.count = Math.min(b, 4); for (const m of [...Object.values(this.cars), this.buses]) { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; }
  }
}
const COLOR = new THREE.Color();
