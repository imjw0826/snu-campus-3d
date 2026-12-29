import * as THREE from 'three';

// Animals are sculpted at load time: soft blobs and limbs melt into one another
// (a distance field), and the surface is read off a grid. Nothing is downloaded.
//
// parts: ['ball', [x,y,z], [rx,ry,rz], tilt?]   an ellipsoid, tilted about x
//        ['limb', [x,y,z], [x,y,z], r1, r2]      a tapered rod
const min = (a, b, k) => { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; };
function field(parts, k) {
  const list = parts.map(p => {
    if (p[0] === 'ball') { const [, c, r, t = 0] = p, co = Math.cos(t), si = Math.sin(t), m = Math.min(...r); return (x, y, z) => { x -= c[0]; y -= c[1]; z -= c[2]; const v = y * co + z * si, w = z * co - y * si, a = x / r[0], b = v / r[1], d = w / r[2], q = Math.sqrt(a * a + b * b + d * d); if (q < 1e-4) return -m; const e = x / (r[0] * r[0]), f = v / (r[1] * r[1]), g = w / (r[2] * r[2]); return q * (q - 1) / Math.sqrt(e * e + f * f + g * g); }; }
    const [, a, b, r1, r2] = p, dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2], l = dx * dx + dy * dy + dz * dz || 1e-9;
    return (x, y, z) => { x -= a[0]; y -= a[1]; z -= a[2]; const t = Math.max(0, Math.min(1, (x * dx + y * dy + z * dz) / l)); return Math.hypot(x - dx * t, y - dy * t, z - dz * t) - (r1 + (r2 - r1) * t); };
  });
  return (x, y, z) => { let d = list[0](x, y, z); for (let i = 1; i < list.length; i++) d = min(d, list[i](x, y, z), k); return d; };
}
export function sculpt(parts, { melt = .03, detail = 30 } = {}) {
  const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const p of parts) for (const [c, r] of p[0] === 'ball' ? [[p[1], p[3] ? Math.max(...p[2]) : p[2]]] : [[p[1], p[3]], [p[2], p[4]]]) for (let i = 0; i < 3; i++) { const q = typeof r === 'number' ? r : r[i]; lo[i] = Math.min(lo[i], c[i] - q); hi[i] = Math.max(hi[i], c[i] + q); }
  // Melting swells the surface a little past the blobs themselves.
  for (let i = 0; i < 3; i++) { lo[i] -= melt * .4; hi[i] += melt * .4; }
  const s = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / detail, n = lo.map((v, i) => Math.ceil((hi[i] - v) / s) + 4), o = lo.map(v => v - s * 1.5), f = field(parts, melt), [nx, ny, nz] = n, d = new Float32Array(nx * ny * nz), at = (i, j, k) => (k * ny + j) * nx + i;
  for (let k = 0; k < nz; k++) for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) d[at(i, j, k)] = f(o[0] + i * s, o[1] + j * s, o[2] + k * s);
  // Surface nets: one point per crossed cell, a quad per crossed edge.
  const cell = new Int32Array(nx * ny * nz).fill(-1), pos = [], index = [], E = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]], v = new Float32Array(8);
  for (let k = 0; k < nz - 1; k++) for (let j = 0; j < ny - 1; j++) for (let i = 0; i < nx - 1; i++) {
    let inside = 0; for (let c = 0; c < 8; c++) { v[c] = d[at(i + (c & 1), j + (c >> 1 & 1), k + (c >> 2))]; if (v[c] < 0) inside++; } if (!inside || inside === 8) continue;
    let x = 0, y = 0, z = 0, m = 0; for (const [a, b] of E) if ((v[a] < 0) !== (v[b] < 0)) { const t = v[a] / (v[a] - v[b]); x += (a & 1) + ((b & 1) - (a & 1)) * t; y += (a >> 1 & 1) + ((b >> 1 & 1) - (a >> 1 & 1)) * t; z += (a >> 2) + ((b >> 2) - (a >> 2)) * t; m++; }
    cell[at(i, j, k)] = pos.length / 3; pos.push(o[0] + (i + x / m) * s, o[1] + (j + y / m) * s, o[2] + (k + z / m) * s);
  }
  const quad = (a, b, c, e, flip) => { if (flip) index.push(a, c, b, a, e, c); else index.push(a, b, c, a, c, e); };
  for (let k = 1; k < nz - 1; k++) for (let j = 1; j < ny - 1; j++) for (let i = 1; i < nx - 1; i++) { const a = d[at(i, j, k)] < 0;
    if (a !== d[at(i + 1, j, k)] < 0) quad(cell[at(i, j - 1, k - 1)], cell[at(i, j, k - 1)], cell[at(i, j, k)], cell[at(i, j - 1, k)], !a);
    if (a !== d[at(i, j + 1, k)] < 0) quad(cell[at(i - 1, j, k - 1)], cell[at(i - 1, j, k)], cell[at(i, j, k)], cell[at(i, j, k - 1)], !a);
    if (a !== d[at(i, j, k + 1)] < 0) quad(cell[at(i - 1, j - 1, k)], cell[at(i, j - 1, k)], cell[at(i, j, k)], cell[at(i - 1, j, k)], !a); }
  const nor = new Float32Array(pos.length), e = s * .5; for (let i = 0; i < pos.length; i += 3) { const [x, y, z] = [pos[i], pos[i + 1], pos[i + 2]], a = f(x + e, y, z) - f(x - e, y, z), b = f(x, y + e, z) - f(x, y - e, z), c = f(x, y, z + e) - f(x, y, z - e), l = Math.hypot(a, b, c) || 1; nor[i] = a / l; nor[i + 1] = b / l; nor[i + 2] = c / l; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 3)); g.setIndex(index); return g;
}
// The same shape in another coat: `coat(x, y, z)` names the colour of a point.
// A few points around each corner are averaged, so patches end softly.
const C = new THREE.Color(), D = new THREE.Color(), AROUND = [[0, 0, 0], [1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
export function paint(shape, coat, grain = .1, soft = .004) {
  const g = new THREE.BufferGeometry(), p = shape.attributes.position, color = new Float32Array(p.count * 3); g.setAttribute('position', p); g.setAttribute('normal', shape.attributes.normal); g.setIndex(shape.index);
  for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), n = Math.sin(x * 311 + y * 97) * Math.sin(z * 283 + y * 151); C.setRGB(0, 0, 0); for (const [a, b, c] of AROUND) C.add(D.set(coat(x + a * soft, y + b * soft, z + c * soft))); C.multiplyScalar((1 + n * grain) / AROUND.length); C.toArray(color, i * 3); }
  g.setAttribute('color', new THREE.BufferAttribute(color, 3)); return g;
}
