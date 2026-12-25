import * as THREE from 'three';
import { Kit, PAT, random } from './mesh-kit.js?v=20261225-b';

// Leaves are cut-out cards: one small texture sheet holds a spray of each leaf
// type, and crowns are built from many cards lit as one rounded mass.
const N = 512, HALF = N / 2;
function sheet() {
  const cv = document.createElement('canvas'); cv.width = cv.height = N; const x = cv.getContext('2d', { willReadFrequently: true }), rnd = random(5);
  const leaf = (px, py, a, l, w, shade) => { x.save(); x.translate(px, py); x.rotate(a); x.fillStyle = `rgb(${shade},${shade},${shade})`; x.beginPath(); x.moveTo(0, -l / 2); x.quadraticCurveTo(w, 0, 0, l / 2); x.quadraticCurveTo(-w, 0, 0, -l / 2); x.fill(); x.restore(); };
  const spray = (qx, qy, draw, n) => { x.save(); x.beginPath(); x.rect(qx * HALF + 3, qy * HALF + 3, HALF - 6, HALF - 6); x.clip(); for (let i = 0; i < n; i++) { const a = rnd() * 6.283, r = Math.sqrt(rnd()) * HALF * .44; draw(qx * HALF + HALF / 2 + Math.cos(a) * r, qy * HALF + HALF / 2 + Math.sin(a) * r, rnd() * 6.283, 120 + rnd() * 135 | 0, a); } x.restore(); };
  spray(0, 0, (px, py, a, s) => leaf(px, py, a, 27, 11, s), 210);                 // broad leaf
  spray(1, 0, (px, py, a, s) => { for (const d of [-.45, 0, .45]) leaf(px, py, a + d, 23, 9, s); }, 85); // ginkgo fan
  spray(0, 1, (px, py, a, s) => { for (let k = 0; k < 9; k++) { x.strokeStyle = `rgb(${s},${s},${s})`; x.lineWidth = 2.1; x.beginPath(); x.moveTo(px, py); const t = a + (k - 4) * .3; x.lineTo(px + Math.cos(t) * 23, py + Math.sin(t) * 23); x.stroke(); } }, 95); // needles
  spray(1, 1, (px, py, a, s) => leaf(px, py, a, 15, 7, s), 520);                 // small dense leaf
  x.fillStyle = '#fff'; x.fillRect(HALF - 10, HALF - 10, 20, 20);
  const src = x.getImageData(0, 0, N, N).data, d = new Uint8Array(src); for (let i = 0; i < d.length; i += 4) if (d[i + 3] < 40) d[i] = d[i + 1] = d[i + 2] = 165;
  const t = new THREE.DataTexture(d, N, N, THREE.RGBAFormat); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}
// Shared clock for the breeze in the leaves, advanced while walking.
export const LEAF_TIME = { value: 0 };
let material;
export function leafMaterial() {
  if (material) return material;
  material = new THREE.MeshStandardMaterial({ map: sheet(), alphaTest: .42, vertexColors: true, roughness: .82, side: THREE.DoubleSide, shadowSide: THREE.DoubleSide });
  material.onBeforeCompile = s => { // crowns shade as rounded masses, so both faces of a card share its normal
    s.uniforms.leafTime = LEAF_TIME;
    // Leaves stir in a light breeze, more at the top of the crown than near the trunk;
    // each tree keeps its own rhythm from where it stands.
    s.vertexShader = 'uniform float leafTime;\n' + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      {vec4 root=modelMatrix*vec4(0.,0.,0.,1.);
      #ifdef USE_INSTANCING
        root=modelMatrix*instanceMatrix*vec4(0.,0.,0.,1.);
      #endif
      float ph=root.x*.37+root.z*.23,lift=clamp(position.y*.18,0.,1.)*step(.001,abs(uv.x-.5));
      transformed+=vec3(sin(leafTime*1.6+ph+position.y*.4),sin(leafTime*2.3+ph*1.7+position.x)*.5,sin(leafTime*1.3+ph*.8+position.z))*.045*lift;}`);
    s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', 'float faceDirection=1.;vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;')
      .replace('#include <map_fragment>', '#include <map_fragment>\n float mip=max(0.,log2(length(fwidth(vMapUv))*512.));diffuseColor.a*=1.+mip*.28;diffuseColor.rgb*=1.45;')
      // Sunlight through the leaves: a crown seen against the sun glows yellow-green at its edges.
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      #if NUM_DIR_LIGHTS > 0
        {vec3 toEye=normalize(vViewPosition);float back=pow(max(dot(-toEye,directionalLights[0].direction),0.),4.);
         reflectedLight.directDiffuse+=diffuseColor.rgb*vec3(1.,1.05,.7)*directionalLights[0].color*back*.35;}
      #endif`);
  };
  material.customProgramCacheKey = () => 'leaf'; return material;
}
const CELL = { broad: [0, 0], ginkgo: [1, 0], needle: [0, 1], small: [1, 1] };
// crowns: [x,y,z,radius,flattening]; wood is drawn by `trunk` with the usual kit.
export function plant({ trunk, crowns, cell, color, count, size, seed = 1, box }) {
  const k = new Kit(), rnd = random(seed); trunk?.(k); const uv = new Array(k.p.length / 3 * 2).fill(.5), [cu, cv] = CELL[cell], base = new THREE.Color(color), c = new THREE.Color();
  const card = (p, n, s, shade) => { const a = new THREE.Vector3(rnd() - .5, rnd() - .5, rnd() - .5).normalize(), face = n.clone().multiplyScalar(.55).add(a.multiplyScalar(.75)).normalize(), u = new THREE.Vector3(0, 1, 0).cross(face); if (u.lengthSq() < .01) u.set(1, 0, 0); u.normalize(); const v = face.clone().cross(u), t = rnd() * 6.283, U = u.clone().multiplyScalar(Math.cos(t)).addScaledVector(v, Math.sin(t)), V = v.clone().multiplyScalar(Math.cos(t)).addScaledVector(u, -Math.sin(t)), i = k.p.length / 3;
    c.copy(base).multiplyScalar(shade * (.86 + rnd() * .3)); c.r *= .92 + rnd() * .2; const nn = n.clone().add(new THREE.Vector3(0, .35, 0)).normalize();
    for (const [e, f] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { k.vertex(p.x + (U.x * e + V.x * f) * s / 2, p.y + (U.y * e + V.y * f) * s / 2, p.z + (U.z * e + V.z * f) * s / 2, nn.x, nn.y, nn.z, [c.r, c.g, c.b], 0); uv.push((cu + .03 + (e + 1) * .47) / 2, (cv + .03 + (f + 1) * .47) / 2); } k.i.push(i, i + 1, i + 2, i, i + 2, i + 3); };
  if (box) { const [w, h, d] = box; for (let i = 0; i < count; i++) { const f = rnd() * (w * d + 2 * w * h + 2 * d * h * .4), top = f < w * d, side = !top && f < w * d + 2 * w * h, s = rnd() < .5 ? -1 : 1, n = top ? new THREE.Vector3(0, 1, 0) : side ? new THREE.Vector3(0, .1, s) : new THREE.Vector3(s, .1, 0), p = new THREE.Vector3(top || side ? (rnd() - .5) * w : s * w / 2, top ? h : rnd() * h, side ? s * d / 2 : (rnd() - .5) * d); card(p, n, size * (.8 + rnd() * .4), .62 + .5 * p.y / h); } }
  else { const total = crowns.reduce((s, q) => s + q[3] ** 2, 0), lo = Math.min(...crowns.map(q => q[1] - q[3])), hi = Math.max(...crowns.map(q => q[1] + q[3]));
    for (const [x, y, z, r, flat] of crowns) for (let i = 0, m = Math.round(count * r * r / total); i < m; i++) { const n = new THREE.Vector3(rnd() * 2 - 1, rnd() * 2 - 1, rnd() * 2 - 1).normalize(), q = r * Math.pow(rnd(), .3) * .92; card(new THREE.Vector3(x + n.x * q, y + n.y * q * flat, z + n.z * q), n, size * (.75 + rnd() * .5), (.5 + .5 * q / r) * (.68 + .42 * (y + n.y * q - lo) / (hi - lo))); } }
  const g = k.geometry(); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.deleteAttribute('pat'); g.userData.leaf = true; return g;
}
const bark = '#6a5b4c', wood = PAT.none;
const zelkova = [[0, 6.7, 0, 2.3, .8], [1.8, 5.6, .5, 1.8, .8], [-1.6, 5.8, .9, 1.9, .8], [.2, 5.5, -1.9, 1.8, .8], [-.8, 7.5, -.5, 1.6, .8], [1.1, 7.2, -.6, 1.6, .8], [.3, 5.2, 2, 1.5, .8]];
const zTrunk = k => { k.cylinder(0, -.4, 0, .25, .16, 3, bark, wood, 8, false); for (const [a, h] of [[.3, 5.6], [1.5, 6.2], [2.6, 5.9], [4.3, 5.5], [5.4, 6]]) { const m = [Math.cos(a) * .8, 3.7, Math.sin(a) * .8]; k.beam([0, 2.3, 0], m, .15, bark); k.beam(m, [Math.cos(a) * 1.8, h, Math.sin(a) * 1.8], .08, bark); } };
const ginkgo = [[0, 3.6, 0, 1.5, 1], [.3, 4.9, .2, 1.4, 1], [-.3, 5.9, -.2, 1.2, 1], [.1, 7, .1, .9, 1], [0, 8, 0, .55, 1.2]], gTrunk = k => k.cylinder(0, -.4, 0, .18, .04, 8.4, '#7b7064', wood, 8, false);
const pine = [[1.5, 4.4, .4, 1.4, .38], [-1.3, 5, -.5, 1.45, .38], [.2, 5.8, 1.2, 1.3, .38], [-.1, 6.6, 0, 1.5, .4], [.8, 5.7, -1.2, 1.15, .38]];
const pTrunk = k => { k.beam([0, -.4, 0], [.35, 3.2, .1], .3, '#5d4b42', wood); k.beam([.35, 3.2, .1], [-.1, 6.4, .2], .19, '#6e5445', wood); for (const [x, y, z] of pine) k.beam([.2, y - .6, .1], [x, y - .1, z], .09, '#5f4c42', wood); };
export const PLANTS = {
  zelkova: { near: plant({ trunk: zTrunk, crowns: zelkova, cell: 'broad', color: '#6f8f42', count: 150, size: 1.55, seed: 3 }), far: plant({ trunk: k => k.cylinder(0, -.4, 0, .24, .16, 4.6, bark, wood, 4, false), crowns: [[0, 6.2, 0, 3.1, .8]], cell: 'broad', color: '#66853e', count: 24, size: 3, seed: 4 }) },
  ginkgo: { near: plant({ trunk: gTrunk, crowns: ginkgo, cell: 'ginkgo', color: '#86a043', count: 120, size: 1.2, seed: 7 }), far: plant({ trunk: k => k.cylinder(0, -.4, 0, .17, .1, 4, '#7b7064', wood, 4, false), crowns: [[0, 4.4, 0, 1.7, 1], [0, 6.6, 0, 1.2, 1.2]], cell: 'ginkgo', color: '#7d9640', count: 20, size: 2.1, seed: 8 }) },
  pine: { near: plant({ trunk: pTrunk, crowns: pine, cell: 'needle', color: '#4c6d41', count: 130, size: 1.15, seed: 9 }), far: plant({ trunk: k => k.cylinder(0, -.4, 0, .2, .1, 5.4, '#5d4b42', wood, 4, false), crowns: [[0, 5.6, 0, 2.2, .5]], cell: 'needle', color: '#466440', count: 20, size: 2.2, seed: 10 }) },
  shrub: { near: plant({ crowns: [[0, .4, 0, .6, .8], [.45, .34, .2, .42, .8]], cell: 'small', color: '#58783a', count: 46, size: .55, seed: 11, trunk: k => k.sphere(.1, .32, 0, .45, .32, .42, '#2f4220', wood, 6, 4) }), far: plant({ crowns: [[.1, .4, 0, .62, .8]], cell: 'small', color: '#52703a', count: 9, size: .95, seed: 12 }) },
  hedge: { near: plant({ box: [1.34, .74, .7], cell: 'small', color: '#557a38', count: 84, size: .34, seed: 13, trunk: k => k.box(0, -.1, 0, 1.34, .82, .66, '#3b5424') }), far: plant({ box: [1.3, .78, .72], cell: 'small', color: '#4d6e34', count: 4, size: .8, seed: 14, trunk: k => k.box(0, -.1, 0, 1.3, .86, .72, '#496a32') }) },
};
export const TUFT = (() => { const k = new Kit(), rnd = random(21), c = new THREE.Color(); for (let i = 0; i < 9; i++) { const a = rnd() * 6.283, r = rnd() * .2, x = Math.cos(a) * r, z = Math.sin(a) * r, h = .1 + rnd() * .13, w = .012, lx = (rnd() - .5) * .12, lz = (rnd() - .5) * .12, s = k.p.length / 3; c.set('#7c9448').multiplyScalar(.7 + rnd() * .5); const u = [c.r * .5, c.g * .5, c.b * .5], t = [c.r, c.g, c.b]; k.vertex(x - w * Math.sin(a), 0, z + w * Math.cos(a), 0, 1, 0, u, 0); k.vertex(x + w * Math.sin(a), 0, z - w * Math.cos(a), 0, 1, 0, u, 0); k.vertex(x + lx, h, z + lz, 0, 1, 0, t, 0); k.i.push(s, s + 1, s + 2, s, s + 2, s + 1); } return k.geometry(); })();
