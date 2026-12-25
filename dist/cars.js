import * as THREE from 'three';
import { Kit, PAT } from './mesh-kit.js?v=20261225-d';

// Car bodies as smooth skins over closely spaced cross-sections: wheel arches cut
// into the sides, a separate glasshouse, spoked wheels and lamps. The nose points
// to -z. Shapes are generic Korean-market sizes, not copies of a model.
const { carpaint: P, carglass: G, lamp: L } = PAT;
const DARK = '#15181a', TRIM = '#24282a', ALLOY = '#aeb4b7', WHITE = '#ffffff';
const spline = pts => { const at = pts.map(p => p[0]); return z => { let i = 1; while (i < at.length - 1 && z > at[i]) i++; const a = pts[Math.max(0, i - 2)], b = pts[i - 1], c = pts[i], d = pts[Math.min(pts.length - 1, i + 1)], t = Math.min(1, Math.max(0, (z - b[0]) / (c[0] - b[0]))), h = c[0] - b[0];
  return b.slice(1).map((v, k) => { const w = c[k + 1], m0 = i > 1 ? (w - a[k + 1]) / (c[0] - a[0]) * h : (w - v), m1 = i < at.length - 1 ? (d[k + 1] - v) / (d[0] - b[0]) * h : (w - v), s = t * t, u = s * t; return (2 * u - 3 * s + 1) * v + (u - 2 * s + t) * m0 + (3 * s - 2 * u) * w + (u - s) * m1; }); }; };
// Grid of points with shared smooth normals; `finish` names colour and pattern per cell.
function skin(k, rows, finish) {
  const m = rows[0].length, sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], N = rows.map((r, i) => r.map((p, j) => { const u = sub(rows[Math.min(i + 1, rows.length - 1)][j], rows[Math.max(i - 1, 0)][j]), v = sub(r[Math.min(j + 1, m - 1)], r[Math.max(j - 1, 0)]); let n = [v[1] * u[2] - v[2] * u[1], v[2] * u[0] - v[0] * u[2], v[0] * u[1] - v[1] * u[0]]; const l = Math.hypot(...n) || 1; if (n[0] * p[0] + n[1] * (p[1] - .5) < 0) n = n.map(e => -e); return n.map(e => e / l); })), tone = new Map();
  for (let i = 1; i < rows.length; i++) for (let j = 1; j < m; j++) { const f = finish(i, j); if (!f) continue; if (!tone.has(f[0])) tone.set(f[0], new THREE.Color(f[0]).toArray()); const c = tone.get(f[0]), s = [[i - 1, j - 1], [i, j - 1], [i, j], [i - 1, j]].map(([a, b]) => k.vertex(...rows[a][b], ...N[a][b], c, f[1])); k.i.push(s[0], s[1], s[2], s[0], s[2], s[3]); }
}
function car({ body, wheels: [w0, w1], r = .335, glass: [z1, z2, z3, z4], roof, belt, end, wide, crown, tail = [.7, .16], grille = .9 }) {
  const k = new Kit(), at = spline(body), z0 = body[0][0], zN = body.at(-1)[0], ra = r + .065, zs = new Set();
  for (let i = 0; i <= 34; i++) zs.add(+(z0 + (zN - z0) * i / 34).toFixed(3)); for (const w of [w0, w1]) for (let i = -7; i <= 7; i++) zs.add(+(w + ra * Math.sin(i / 7 * Math.PI / 2)).toFixed(3));
  const st = [...zs].sort((a, b) => a - b), arch = z => { let y = 0; for (const w of [w0, w1]) { const d = z - w; if (Math.abs(d) < ra) y = Math.max(y, r + Math.sqrt(ra * ra - d * d)); } return y; };
  const section = z => { const [a, h, b] = at(z), low = Math.max(b, arch(z)), y = q => Math.max(low, q), half = [[a * .9, y(b)], [a * .965, y(b + .09)], [a * .985, y(b + (h - b) * .3)], [a, y(b + (h - b) * .62)], [a * .985, y(h - .1)], [a * .94, h - .035], [a * .84, h], [a * .45, h + .022]]; return [...half.map(([x, v]) => [-x, v, z]), [0, h + .03, z], ...half.reverse().map(([x, v]) => [x, v, z])]; };
  const rows = st.map(section), m = rows[0].length; skin(k, rows, (i, j) => { const side = Math.min(j, m - j), z = (st[i - 1] + st[i]) / 2; if (side === 4 && z < z0 + .36) return ['#e9f1f4', L]; if (side === 4 && z > zN - .3) return ['#8d1d1a', 0]; return side < 2 ? [DARK, 0] : [WHITE, P]; });
  for (const [e, q] of [[rows[0], -1], [rows.at(-1), 1]]) k.face(e, WHITE, P, [0, 0, q]);
  const [aw] = at(0); k.box(0, .24, (z0 + zN) / 2, aw * 1.5, .42, (zN - z0) * .78, '#08090a');
  // glasshouse
  const top = spline([[z1, belt], [z1 + (z2 - z1) * .55, belt + (roof - belt) * .64], [z2, roof - .045], [(z2 + z3) / 2, roof], [z3, roof - .05], [z3 + (z4 - z3) * .5, (roof - .05 + end) / 2 + .03], [z4, end]]), gz = []; for (let i = 0; i <= 30; i++) gz.push(z1 + (z4 - z1) * i / 30);
  const mid = (w0 + w1) / 2 + .05, X = (y, z) => { const t = Math.max(0, (y - belt + .06) / (roof - belt)); return THREE.MathUtils.lerp(Math.min(wide, at(z)[0] * .93), crown, t); };
  const cabin = gz.map(z => { const [y] = top(z), low = Math.min(belt - .06, y - .01), half = [[X(low, z), low], [X((low + y) / 2, z), (low + y) / 2], [X(y - .05, z), Math.max(low, y - .05)], [X(y, z) - .05, y - .008], [X(y, z) * .5, y + .02]]; return [...half.map(([x, v]) => [-x, v, z]), [0, y + .028, z], ...half.reverse().map(([x, v]) => [x, v, z])]; }), cm = cabin[0].length;
  const front = z2 - .06, back = z3 + .06;
  skin(k, cabin, (i, j) => { const z = (gz[i - 1] + gz[i]) / 2, side = Math.min(j, cm - j); if (side >= 4) return z < front || z > back ? [TRIM, G] : [WHITE, P]; if (side === 3) return [WHITE, P]; if (Math.abs(z - mid) < .06 || (z > w1 + .02 && z < w1 + .12)) return [DARK, 0]; if (z < z1 + (z2 - z1) * .3) return [WHITE, P]; return z > z3 + (z4 - z3) * .35 && z4 < zN - .3 ? [WHITE, P] : [TRIM, G]; });
  // wheels: tyre, rim, five double spokes
  for (const s of [-1, 1]) for (const wz of [w0, w1]) { const o = aw * .985, ring = (R, x) => Array.from({ length: 24 }, (_, i) => [s * x, r + Math.sin(i * .2618) * R, wz + Math.cos(i * .2618) * R]), disc = (R, x, c) => k.face(ring(R, x), c, 0, [s, 0, 0]);
    const out = ring(r, o - .015), inn = ring(r, o - .23); for (let i = 0; i < 24; i++) { const j = (i + 1) % 24, a = (i + .5) * .2618; k.face([out[i], out[j], inn[j], inn[i]], '#1b1d1f', 0, [0, Math.sin(a), Math.cos(a)]); }
    disc(r, o - .015, '#1d1f21'); disc(r * .74, o - .008, ALLOY); disc(r * .68, o - .005, '#16181a'); for (let i = 0; i < 5; i++) for (const e of [-.16, .16]) { const a = i * 1.2566 + 1.57, p = (q, t, w) => [s * (o + .001), r + Math.sin(a + t) * q + Math.cos(a + t) * w, wz + Math.cos(a + t) * q - Math.sin(a + t) * w]; k.face([p(r * .1, e, -.018), p(r * .1, e, .018), p(r * .71, e * .8, .02), p(r * .71, e * .8, -.02)], ALLOY, 0, [s, 0, 0]); } disc(r * .16, o + .004, '#8a9194'); }
  // lamps, grille, plates, mirrors, handles and door gaps sit on the skin
  const [an, hn] = at(z0 + .1), [at1, ht] = at(zN - .06);
  for (const s of [-1, 1]) {
    const [, a0, h0, b0] = body[0], [, a9, h9, b9] = body.at(-1), band = (h, b) => [b + (h - b) * .62, h - .1], [f0, f1] = band(h0, b0), [r0, r1] = band(h9, b9);
    k.box(s * a0 * .74, f0, z0 - .002, a0 * .44, Math.max(.07, f1 - f0), .02, '#e9f1f4', L); k.box(s * a9 * .76, r0, zN - .002, a9 * .42, Math.max(tail[1], r1 - r0), .02, '#8d1d1a'); k.box(s * a9 * .76, r0 + .03, zN + .006, a9 * .34, .025, .02, '#d8463c');
    k.box(s * (aw + .035), belt + .01, z1 + (z2 - z1) * .5, .19, .13, .1, WHITE, P); k.box(s * (aw - .04), belt - .02, z1 + (z2 - z1) * .5, .12, .04, .06, DARK);
    for (const z of [z1 + (z2 - z1) * .62, mid, w1 - ra * .72]) { const q = section(z).slice(1, 6).map(p => [-s * p[0] * 1.002, p[1], p[2]]); for (let i = 1; i < q.length; i++) k.beam(q[i - 1], q[i], .011, '#0c0d0e'); } for (const z of [mid - .2, w1 - ra * .72 - .2]) { const p = section(z)[4]; k.box(-s * p[0], p[1] - .07, z, .035, .03, .19, '#c4c9cb'); }
    k.box(s * aw * .97, .25, (w0 + w1) / 2, .05, .07, w1 - w0 - ra * 2 - .06, DARK);
  }
  k.box(0, body[0][2] - .2, z0 + .01, an * grille * .8, .14, .04, '#101314'); for (let i = 0; i < 3; i++) k.box(0, body[0][2] - .185 + i * .045, z0 - .012, an * grille * .77, .01, .02, '#8f979a'); k.box(0, body[0][3], z0 + .01, body[0][1] * 1.6, .1, .04, '#131617');
  k.box(0, body[0][3] + .02, z0 - .014, .5, .105, .015, '#f4f4ef'); k.box(0, body.at(-1)[3] + .1, zN + .006, .5, .105, .015, '#f4f4ef'); k.box(0, body.at(-1)[3] - .02, zN - .02, body.at(-1)[1] * 1.6, .13, .06, '#1a1d1e');
  return k.geometry();
}
export const CARS = {
  sedan: car({ body: [[-2.38, .62, .6, .3], [-2.25, .8, .7, .22], [-1.9, .89, .8, .2], [-1.2, .92, .9, .2], [-.7, .925, .945, .2], [1.1, .925, .985, .2], [1.9, .89, 1.02, .22], [2.28, .81, 1.0, .28], [2.38, .7, .9, .38]], wheels: [-1.42, 1.4], glass: [-1.0, -.12, 1.02, 1.86], roof: 1.455, belt: .95, end: 1.0, wide: .83, crown: .6, tail: [.74, .14] }),
  suv: car({ body: [[-2.32, .66, .78, .36], [-2.2, .83, .9, .28], [-1.85, .92, 1.0, .26], [-1.2, .945, 1.06, .26], [1.2, .945, 1.1, .26], [2.0, .91, 1.12, .28], [2.28, .85, 1.08, .34], [2.34, .78, .98, .42]], wheels: [-1.38, 1.38], r: .37, glass: [-1.12, -.42, 1.6, 2.28], roof: 1.69, belt: 1.07, end: 1.12, wide: .85, crown: .66, tail: [.8, .24], grille: 1.05 }),
  hatch: car({ body: [[-1.78, .56, .66, .3], [-1.66, .72, .78, .22], [-1.3, .79, .9, .2], [-.8, .8, .97, .2], [1.0, .8, 1.0, .2], [1.6, .77, 1.01, .24], [1.78, .7, .95, .34]], wheels: [-1.18, 1.16], r: .29, glass: [-1.04, -.32, 1.16, 1.72], roof: 1.49, belt: .97, end: 1.02, wide: .72, crown: .57, tail: [.78, .26], grille: .7 }),
};
export const CAR_KINDS = ['sedan', 'suv', 'sedan', 'hatch', 'suv', 'sedan'];
