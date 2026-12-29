import * as THREE from 'three';
import { Kit, PAT, random } from './mesh-kit.js?v=20261225-d';
import { lite } from './device.js?v=20261225-d';
import { SURFACE_GLSL, attach, lampLit } from './surface.js?v=20261225-d';

// Leaves are cut-out cards: one sheet holds a spray of each leaf type, put
// together from photographed leaves and twigs (Poly Haven, CC0), and crowns are
// built from many cards lit as one rounded mass.
const blank = new THREE.DataTexture(new Uint8Array([160, 160, 160, 0]), 1, 1); blank.needsUpdate = true;
let loading;
export function loadLeaves() {
  return loading ||= (async () => {
    const r = await fetch('./assets/look/leaves.webp'), image = await createImageBitmap(await r.blob()), N = lite ? 512 : 1024, cv = document.createElement('canvas'); cv.width = N; cv.height = N * 2;
    const x = cv.getContext('2d', { willReadFrequently: true }); x.drawImage(image, 0, 0, N, N * 2); const d = new Uint8Array(x.getImageData(0, 0, N, N).data), m = x.getImageData(0, N, N, N).data; for (let i = 0; i < d.length; i += 4) d[i + 3] = m[i];
    const t = new THREE.DataTexture(d, N, N, THREE.RGBAFormat); t.colorSpace = THREE.SRGBColorSpace; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true;
    leafMaterial().map = t; cv.width = 0;
  })().catch(e => { loading = null; console.warn('나뭇잎 사진을 불러오지 못했습니다.', e); });
}
// Shared clock for the breeze in the leaves, advanced while walking.
export const LEAF_TIME = { value: 0 };
let material;
export function leafMaterial() {
  if (material) return material;
  material = new THREE.MeshStandardMaterial({ map: blank, alphaTest: .42, vertexColors: true, roughness: .96, side: THREE.DoubleSide, shadowSide: THREE.DoubleSide });
  material.onBeforeCompile = s => { // crowns shade as rounded masses, so both faces of a card share its normal
    s.uniforms.leafTime = LEAF_TIME; attach(s);
    // Leaves stir in a light breeze, more at the top of the crown than near the trunk;
    // each tree keeps its own rhythm from where it stands.
    s.vertexShader = 'uniform float leafTime;varying vec3 vBark;varying vec3 vBarkN;\n' + s.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      vBark=position;vBarkN=normal;
      {vec4 root=modelMatrix*vec4(0.,0.,0.,1.);
      #ifdef USE_INSTANCING
        root=modelMatrix*instanceMatrix*vec4(0.,0.,0.,1.);
      #endif
      float ph=root.x*.37+root.z*.23,lift=clamp(position.y*.18,0.,1.)*step(.001,abs(uv.x-.5));
      transformed+=vec3(sin(leafTime*1.6+ph+position.y*.4),sin(leafTime*2.3+ph*1.7+position.x)*.5,sin(leafTime*1.3+ph*.8+position.z))*.045*lift;}`);
    s.fragmentShader = 'varying vec3 vBark;varying vec3 vBarkN;\n' + s.fragmentShader.replace('#include <common>', '#include <common>\n' + SURFACE_GLSL).replace('#include <normal_fragment_begin>', 'float faceDirection=1.;vec3 normal=normalize(vNormal+(viewMatrix*vec4(kBark.x*abs(vBarkN.z),kBark.y*.4,kBark.x*abs(vBarkN.x),0.)).xyz);vec3 nonPerturbedNormal=normal;')
      .replace('#include <map_fragment>', `#include <map_fragment>
 float mip=max(0.,log2(length(fwidth(vMapUv))*1024.));diffuseColor.a*=1.+mip*.22;diffuseColor.rgb*=vec3(2.05,2.2,1.85);vec2 kBark=vec2(0.);
      // Trunks and limbs carry photographed bark: scaly on pines, flaking on the rest.
      if(length(vMapUv-.5)<.002){diffuseColor=vec4(vColor.rgb*1.15,1.);float rr=.8;vec2 bu=abs(vBarkN.x)>abs(vBarkN.z)?vBark.zy:vBark.xy;kDetail(vColor.r>vColor.b*2.2?11.:10.,bu,dFdx(bu),dFdy(bu),1.1,1.,1.3,diffuseColor.rgb,rr,kBark);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(dot(diffuseColor.rgb,vec3(.3,.59,.11)))*vec3(1.1,1.,.9),.55)*1.7;}`)
      // Sunlight through the leaves: a crown seen against the sun glows yellow-green at its edges.
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      #if NUM_DIR_LIGHTS > 0
        {vec3 toEye=normalize(vViewPosition);float back=pow(max(dot(-toEye,directionalLights[0].direction),0.),4.);
         reflectedLight.directDiffuse+=diffuseColor.rgb*vec3(1.,1.05,.7)*directionalLights[0].color*back*.35;}
      #endif
      if(length(vMapUv-.5)>.002)reflectedLight.indirectDiffuse*=1.35;`);
  };
  material.customProgramCacheKey = () => 'leaf'; return lampLit(material);
}
const CELL = { broad: [0, 0], ginkgo: [1, 0], needle: [0, 1], small: [1, 1] };
// crowns: [x,y,z,radius,flattening]; wood is drawn by `trunk` with the usual kit.
export function plant({ trunk, crowns, cell, color, count, size, seed = 1, box }) {
  const k = new Kit(), rnd = random(seed); trunk?.(k); const uv = new Array(k.p.length / 3 * 2).fill(.5), [cu, cv] = CELL[cell], base = new THREE.Color(color), c = new THREE.Color();
  const card = (p, n, s, shade) => { const a = new THREE.Vector3(rnd() - .5, rnd() - .5, rnd() - .5).normalize(), face = n.clone().multiplyScalar(.55).add(a.multiplyScalar(.75)).normalize(), u = new THREE.Vector3(0, 1, 0).cross(face); if (u.lengthSq() < .01) u.set(1, 0, 0); u.normalize(); const v = face.clone().cross(u), t = rnd() * 6.283, U = u.clone().multiplyScalar(Math.cos(t)).addScaledVector(v, Math.sin(t)), V = v.clone().multiplyScalar(Math.cos(t)).addScaledVector(u, -Math.sin(t)), i = k.p.length / 3;
    c.copy(base).multiplyScalar(shade * (.86 + rnd() * .3)); c.r *= .86 + rnd() * .31; c.g *= .94 + .17 * Math.max(0,n.y); c.b *= 1.16 - .24 * n.y; const nn = n.clone().add(new THREE.Vector3(0, .35, 0)).normalize();
    for (const [e, f] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { k.vertex(p.x + (U.x * e + V.x * f) * s / 2, p.y + (U.y * e + V.y * f) * s / 2, p.z + (U.z * e + V.z * f) * s / 2, nn.x, nn.y, nn.z, [c.r, c.g, c.b], 0); uv.push((cu + .03 + (e + 1) * .47) / 2, (cv + .03 + (f + 1) * .47) / 2); } k.i.push(i, i + 1, i + 2, i, i + 2, i + 3); };
  if (box) { const [w, h, d] = box; for (let i = 0; i < count; i++) { const f = rnd() * (w * d + 2 * w * h + 2 * d * h * .4), top = f < w * d, side = !top && f < w * d + 2 * w * h, s = rnd() < .5 ? -1 : 1, n = top ? new THREE.Vector3(0, 1, 0) : side ? new THREE.Vector3(0, .1, s) : new THREE.Vector3(s, .1, 0), p = new THREE.Vector3(top || side ? (rnd() - .5) * w : s * w / 2, top ? h : rnd() * h, side ? s * d / 2 : (rnd() - .5) * d); card(p, n, size * (.8 + rnd() * .4), .62 + .5 * p.y / h); } }
  else { const total = crowns.reduce((s, q) => s + q[3] ** 2, 0), lo = Math.min(...crowns.map(q => q[1] - q[3])), hi = Math.max(...crowns.map(q => q[1] + q[3]));
    for (const [x, y, z, r, flat] of crowns) for (let i = 0, m = Math.round(count * r * r / total); i < m; i++) { const n = new THREE.Vector3(rnd() * 2 - 1, rnd() * 2 - 1, rnd() * 2 - 1).normalize(), q = r * Math.pow(rnd(), .3) * .92; card(new THREE.Vector3(x + n.x * q, y + n.y * q * flat, z + n.z * q), n, size * (.75 + rnd() * .5), (.66 + .34 * q / r) * (.76 + .32 * (y + n.y * q - lo) / (hi - lo))); } }
  const g = k.geometry(); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.deleteAttribute('pat'); g.userData.leaf = true; return g;
}
const bark = '#80705f', wood = PAT.none;
const zelkova = [[0, 6.7, 0, 2.3, .8], [1.8, 5.6, .5, 1.8, .8], [-1.6, 5.8, .9, 1.9, .8], [.2, 5.5, -1.9, 1.8, .8], [-.8, 7.5, -.5, 1.6, .8], [1.1, 7.2, -.6, 1.6, .8], [.3, 5.2, 2, 1.5, .8]];
const flare = (k, r, h, color) => { k.tube([[0, -.4, 0, r * 1.75], [0, .04, 0, r * 1.45], [.01, .35, 0, r * 1.1], [.03, h * .55, .02, r * .95], [0, h, 0, r * .8]], color, 10); };
const zTrunk = k => { flare(k, .23, 2.5, bark); for (const [a, h] of [[.3, 5.9], [1.5, 6.6], [2.6, 6.2], [4.3, 5.7], [5.4, 6.5]]) { const c = Math.cos(a), s = Math.sin(a); k.tube([[0, 2.2, 0, .15], [c * .35, 3, s * .35, .12], [c * .95, 4.1, s * .95, .085], [c * 1.75, h, s * 1.75, .035]], bark, 7); for (const t of [-.5, .55]) k.tube([[c * .95, 4.1, s * .95, .05], [Math.cos(a + t) * 1.5, 4.9, Math.sin(a + t) * 1.5, .035], [Math.cos(a + t) * 2.3, 5.7, Math.sin(a + t) * 2.3, .015]], bark, 5); } };
const ginkgo = [[0, 3.6, 0, 1.5, 1], [.3, 4.9, .2, 1.4, 1], [-.3, 5.9, -.2, 1.2, 1], [.1, 7, .1, .9, 1], [0, 8, 0, .55, 1.2]], gTrunk = k => { flare(k, .16, 3, '#8a7d70'); k.tube([[0, 3, 0, .128], [.05, 5.4, .03, .08], [0, 8, 0, .025]], '#8a7d70', 8); for (let i = 0; i < 9; i++) { const a = i * 2.4, y = 2.6 + i * .55, l = 1.35 - i * .09; k.tube([[0, y, 0, .045], [Math.cos(a) * l, y + .7, Math.sin(a) * l, .014]], '#8a7d70', 5); } };
const pine = [[1.5, 4.4, .4, 1.4, .38], [-1.3, 5, -.5, 1.45, .38], [.2, 5.8, 1.2, 1.3, .38], [-.1, 6.6, 0, 1.5, .4], [.8, 5.7, -1.2, 1.15, .38]];
const pTrunk = k => { const c = '#7d5f4a'; k.tube([[0, -.4, 0, .28], [.02, .05, 0, .225], [.1, 1.2, .03, .175], [.36, 2.9, .1, .15], [.22, 4.4, .16, .12], [-.1, 6.5, .2, .05]], c, 10); for (const [x, y, z] of pine) k.tube([[.25, y - .75, .12, .07], [x * .5 + .1, y - .3, z * .5, .05], [x, y - .05, z, .02]], c, 6); };
export const PLANTS = {
  zelkova: { near: plant({ trunk: zTrunk, crowns: zelkova, cell: 'broad', color: '#6f8f42', count: lite ? 150 : 210, size: 1.6, seed: 3 }), far: plant({ trunk: k => k.cylinder(0, -.4, 0, .24, .16, 4.6, bark, wood, 4, false), crowns: [[0, 6.2, 0, 3.1, .8]], cell: 'broad', color: '#66853e', count: lite ? 24 : 44, size: 2.35, seed: 4 }) },
  ginkgo: { near: plant({ trunk: gTrunk, crowns: ginkgo, cell: 'ginkgo', color: '#86a043', count: 120, size: 1.2, seed: 7 }), far: plant({ trunk: k => k.cylinder(0, -.4, 0, .17, .1, 4, '#7b7064', wood, 4, false), crowns: [[0, 4.4, 0, 1.7, 1], [0, 6.6, 0, 1.2, 1.2]], cell: 'ginkgo', color: '#7d9640', count: lite ? 20 : 32, size: 1.7, seed: 8 }) },
  pine: { near: plant({ trunk: pTrunk, crowns: pine, cell: 'needle', color: '#55734a', count: 150, size: 1.25, seed: 9 }), far: plant({ trunk: k => k.cylinder(0, -.4, 0, .2, .1, 5.4, '#5d4b42', wood, 4, false), crowns: [[0, 5.6, 0, 2.2, .5]], cell: 'needle', color: '#466440', count: lite ? 20 : 34, size: 1.8, seed: 10 }) },
  shrub: { near: plant({ crowns: [[0, .4, 0, .6, .8], [.45, .34, .2, .42, .8]], cell: 'small', color: '#58783a', count: 46, size: .55, seed: 11, trunk: k => k.sphere(.1, .3, 0, .36, .26, .34, '#3d5529', wood, 6, 4) }), far: plant({ crowns: [[.1, .4, 0, .62, .8]], cell: 'small', color: '#52703a', count: 9, size: .95, seed: 12 }) },
  hedge: { near: plant({ box: [1.34, .74, .7], cell: 'small', color: '#557a38', count: lite ? 84 : 150, size: .34, seed: 13, trunk: k => k.box(0, -.1, 0, 1.24, .74, .56, '#3f5a28') }), far: plant({ box: [1.3, .78, .72], cell: 'small', color: '#4d6e34', count: 4, size: .8, seed: 14, trunk: k => k.box(0, -.1, 0, 1.3, .86, .72, '#496a32') }) },
};
export const TUFT = (() => { const k = new Kit(), rnd = random(21), c = new THREE.Color(); for (let i = 0; i < 9; i++) { const a = rnd() * 6.283, r = rnd() * .2, x = Math.cos(a) * r, z = Math.sin(a) * r, h = .085 + rnd() * .145, w = .016, lx = (rnd() - .5) * .12, lz = (rnd() - .5) * .12, s = k.p.length / 3; c.set(i%3 ? '#769047' : '#a3a959').multiplyScalar(.7 + rnd() * .5); const u = [c.r * .5, c.g * .5, c.b * .5], t = [c.r, c.g, c.b]; k.vertex(x - w * Math.sin(a), 0, z + w * Math.cos(a), 0, 1, 0, u, 0); k.vertex(x + w * Math.sin(a), 0, z - w * Math.cos(a), 0, 1, 0, u, 0); k.vertex(x + lx, h, z + lz, 0, 1, 0, t, 0); k.i.push(s, s + 1, s + 2, s, s + 2, s + 1); } return k.geometry(); })();
