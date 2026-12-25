import * as THREE from 'three';
import { lite } from './device.js?v=20261225-d';
import { random } from './mesh-kit.js?v=20261225-d';
import { isWalk } from './ground.js?v=20261225-d';

// What years of use leave on the ground: manhole covers, storm drains, patched
// asphalt, tyre marks and fallen leaves. Positions are estimated.
const T = 256;
function sheet() {
  const cv = document.createElement('canvas'); cv.width = T * 4; cv.height = T; const x = cv.getContext('2d'), rnd = random(9), R = Math.PI * 2;
  const grime = (ox, n, a) => { for (let i = 0; i < n; i++) { x.fillStyle = `rgba(${rnd() < .55 ? '0,0,0' : '190,170,140'},${rnd() * a})`; x.fillRect(ox + rnd() * T, rnd() * T, 1 + rnd() * 4, 1 + rnd() * 3); } };
  // manhole cover
  x.save(); x.translate(128, 128); x.beginPath(); x.arc(0, 0, 124, 0, R); x.fillStyle = '#5b5a56'; x.fill(); x.beginPath(); x.arc(0, 0, 108, 0, R); x.fillStyle = '#23211f'; x.fill(); x.beginPath(); x.arc(0, 0, 103, 0, R); x.fillStyle = '#4e4742'; x.fill(); x.clip(); x.strokeStyle = '#2f2a27'; x.lineWidth = 6;
  for (const r of [34, 66, 92]) { x.beginPath(); x.arc(0, 0, r, 0, R); x.stroke(); } for (let i = 0; i < 24; i++) { x.save(); x.rotate(i / 24 * R); x.beginPath(); x.moveTo(36, 0); x.lineTo(i % 2 ? 66 : 92, 0); x.stroke(); x.restore(); } x.strokeStyle = '#7a716a'; x.lineWidth = 1.5; for (const r of [31, 63, 89]) { x.beginPath(); x.arc(0, -1, r, 0, R); x.stroke(); }
  x.fillStyle = '#6b625c'; x.font = '700 26px system-ui,sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.beginPath(); x.arc(0, 0, 30, 0, R); x.fillStyle = '#3a3431'; x.fill(); x.fillStyle = '#8a8078'; x.fillText('오수', 0, 1); for (const a of [.6, 3.74]) { x.beginPath(); x.arc(Math.cos(a) * 80, Math.sin(a) * 80, 6, 0, R); x.fillStyle = '#12100f'; x.fill(); } grime(-128, 900, .22); x.restore();
  // storm drain: a grate in its frame
  x.save(); x.translate(256, 0); x.fillStyle = '#87857f'; x.fillRect(4, 60, 248, 136); x.fillStyle = '#3f3c39'; x.fillRect(14, 70, 228, 116); for (let i = 0; i < 15; i++) { x.fillStyle = '#0c0c0c'; x.fillRect(20 + i * 14.6, 76, 8.5, 48); x.fillRect(20 + i * 14.6, 132, 8.5, 48); x.fillStyle = '#6d6761'; x.fillRect(28.5 + i * 14.6, 76, 1.5, 104); } x.beginPath(); x.rect(4, 60, 248, 136); x.clip(); grime(0, 700, .25); x.restore();
  // patched and stained asphalt
  const g = x.createRadialGradient(640, 128, 10, 640, 128, 122); g.addColorStop(0, 'rgba(16,15,14,.62)'); g.addColorStop(.6, 'rgba(22,21,20,.34)'); g.addColorStop(1, 'rgba(22,21,20,0)'); x.fillStyle = g; x.fillRect(512, 0, T, T); for (let i = 0; i < 26; i++) { const a = rnd() * R, r = 20 + rnd() * 80, e = x.createRadialGradient(640 + Math.cos(a) * r, 128 + Math.sin(a) * r, 0, 640 + Math.cos(a) * r, 128 + Math.sin(a) * r, 8 + rnd() * 22); e.addColorStop(0, `rgba(10,10,10,${.12 + rnd() * .3})`); e.addColorStop(1, 'rgba(10,10,10,0)'); x.fillStyle = e; x.fillRect(512, 0, T, T); }
  // fallen leaves
  for (let i = 0; i < 46; i++) { const px = 790 + rnd() * 212, py = 22 + rnd() * 212, s = 5 + rnd() * 7; x.save(); x.translate(px, py); x.rotate(rnd() * R); x.fillStyle = 'rgba(0,0,0,.35)'; x.beginPath(); x.ellipse(1.5, 2, s * .52, s, 0, 0, R); x.fill(); x.fillStyle = ['#9a6a2f', '#b98a3a', '#7d5426', '#c9a24d', '#6f7a35', '#8c4f2a'][i % 6]; x.beginPath(); x.moveTo(0, -s); x.quadraticCurveTo(s * .75, 0, 0, s); x.quadraticCurveTo(-s * .75, 0, 0, -s); x.fill(); x.strokeStyle = 'rgba(60,35,15,.6)'; x.lineWidth = .8; x.beginPath(); x.moveTo(0, -s); x.lineTo(0, s * 1.3); x.stroke(); x.restore(); }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
export function buildWear(streets, ground, trees) {
  const items = [[], [], [], []], rnd = random(64), S = streets, H = (x, z) => ground.height(x, z), put = (cell, x, z, w, a, lift) => { if (ground.inFine(x, z, 4) && !S.insideBuilding(x, z)) items[cell].push([x, H(x, z) + lift, z, w, a]); };
  const along = (r, step, visit) => { let carry = step * (.3 + rnd() * .5); for (let i = 1; i < r.points.length; i++) { const a = r.points[i - 1], b = r.points[i], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; while (carry < l) { visit(a[0] + (b[0] - a[0]) * carry / l, a[1] + (b[1] - a[1]) * carry / l, (b[0] - a[0]) / l, (b[1] - a[1]) / l); carry += step * (.7 + rnd() * .6); } carry -= l; } };
  for (const r of S.roads) { if (r.bridge || r.tunnel || r.area || ['steps', 'path'].includes(r.type) || r.footway === 'crossing') continue;
    if (isWalk(r.type)) { along(r, 34, (x, z, ux, uz) => { const o = (rnd() - .5) * r.half; if (!S.carriage.hit(x, z, 0) && !S.stairs.hit(x, z, 0)) { const hole = rnd() < .3; put(hole ? 0 : 3, x - uz * o, z + ux * o, hole ? .62 : 1.6, rnd() * 6.28, .137); }; }); continue; }
    along(r, 27, (x, z, ux, uz) => { const o = (rnd() - .5) * r.half * 1.1; put(0, x - uz * o, z + ux * o, .74, rnd() * 6.28, .058); }); along(r, 15, (x, z, ux, uz) => { const o = (rnd() - .5) * r.half * 1.4; put(2, x - uz * o, z + ux * o, 1.4 + rnd() * 2.6, rnd() * 6.28, .054); });
    if (r.half > 2.4) along(r, 30, (x, z, ux, uz) => { const s = rnd() < .5 ? 1 : -1, o = (r.half - .28) * s; if (!S.carriage.hit(x - uz * o, z + ux * o, -.1, r)) put(1, x - uz * o, z + ux * o, .82, Math.atan2(-uz, ux), .06); }); }
  for (const [x, z, s] of trees) for (let k = 0; k < 2; k++) { const a = rnd() * 6.28, d = .8 + rnd() * 2.6 * (s || 1), px = x + Math.cos(a) * d, pz = z + Math.sin(a) * d; put(3, px, pz, 1.1 + rnd() * 1.3, rnd() * 6.28, S.carriage.hit(px, pz, 0) ? .062 : S.walks.hit(px, pz, 0) ? .142 : .06); }
  for (const [x, z] of streets.data.features.manhole || []) put(0, x, z, .74, 0, S.carriage.hit(x, z, 0) ? .06 : S.walks.hit(x, z, 0) ? .142 : .06);
  const map = sheet(), group = new THREE.Group(), cell = 90;
  items.forEach((list, c) => { const cells = new Map(); for (const q of list) { const k = Math.floor(q[0] / cell) + '|' + Math.floor(q[2] / cell); (cells.get(k) || cells.set(k, []).get(k)).push(q); }
    const mat = new THREE.MeshStandardMaterial({ map, transparent: true, depthWrite: false, roughness: c === 0 || c === 1 ? .62 : .95, metalness: 0, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }), geo = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2); const uv = geo.attributes.uv; for (let i = 0; i < 4; i++) uv.setX(i, (c + .004 + uv.getX(i) * .992) / 4);
    for (const q of cells.values()) { const m = new THREE.InstancedMesh(geo, mat, q.length), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), n = new THREE.Vector3(), up = new THREE.Vector3(0, 1, 0), spin = new THREE.Quaternion();
      q.forEach(([x, y, z, w, a], i) => { const e = w * .5; n.set(H(x - e, z) - H(x + e, z), 2 * e, H(x, z - e) - H(x, z + e)).normalize(); Q.setFromUnitVectors(up, n).multiply(spin.setFromAxisAngle(up, a)); m.setMatrixAt(i, M.compose(new THREE.Vector3(x, y, z), Q, new THREE.Vector3(w, 1, w))); });
      m.computeBoundingSphere(); m.receiveShadow = true; m.renderOrder = 1; m.userData.at = m.boundingSphere.center; group.add(m); } });
  group.visible = false;
  return { group, update(p) { for (const m of group.children) m.visible = Math.hypot(m.userData.at.x - p.x, m.userData.at.z - p.z) < (lite ? 110 : 190); } };
}
