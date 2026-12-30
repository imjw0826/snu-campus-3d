import * as THREE from 'three';
import { FIELD, GLSL } from './field.js';
// 가까이 보이는 사람: Microsoft Rocketbox(MIT, people/LICENSE.txt)의 몸 열둘과 걷기·서기·대화 동작. 첫 화면이 뜬 뒤에 받는다.
// 동작의 모든 자세를 몸마다 작은 그림 한 장에 미리 셈해 두고, 같은 몸은 한 번에 그린다.
const BONES = 23, CLIPS = [['walkM', 24, 1.2, 1.214], ['walkF', 24, 1.2, 1.456], ['run', 18, .7333, 2.111], ['idleM', 70, 11.667, 0], ['idleF', 67, 11.233, 0], ['talkM', 143, 35.567, 0], ['talkF', 110, 27.333, 0]], RAW = { talkM: 285, talkF: 219 }, CLIP = {}; let TOTAL = 0; for (const [n, frames, time, travel] of CLIPS) { CLIP[n] = { at: TOTAL, frames, time, travel }; TOTAL += frames; }
// 멀리서 쓰는 가벼운 몸이 같은 옷 색으로 보이게 하는 표: [윗옷, 바지, 머리] sRGB, 켤 옷차림
export const LOOK = [[[70, 90, 150], [40, 52, 60], [23, 23, 20], 2 | 16], [[205, 150, 145], [56, 83, 105], [18, 14, 11], 1 | 2 | 64], [[57, 46, 36], [41, 44, 47], [60, 37, 28], 16], [[45, 45, 45], [50, 62, 80], [37, 23, 16], 1 | 2 | 4 | 16], [[123, 45, 45], [36, 36, 36], [12, 8, 3], 2], [[120, 120, 118], [56, 78, 100], [40, 28, 20], 1 | 16 | 64], [[165, 38, 40], [36, 48, 52], [46, 34, 25], 16], [[125, 118, 104], [28, 38, 44], [55, 42, 30], 1 | 64], [[48, 47, 53], [97, 107, 109], [23, 20, 17], 0], [[185, 189, 181], [55, 47, 44], [33, 22, 16], 1 | 4], [[176, 156, 134], [33, 29, 24], [20, 14, 11], 2], [[70, 40, 35], [78, 84, 85], [57, 38, 26], 1 | 2 | 64]];
const SKIN = `
attribute vec4 skinIndex, skinWeight, pa, pb, pc; uniform highp sampler2D bones; varying float vS; varying float vY;
mat4 boneAt( float f, int b ) { int y = int( f + .5 ), x = b * 3; vec4 r = texelFetch( bones, ivec2( x, y ), 0 ), s = texelFetch( bones, ivec2( x + 1, y ), 0 ), t = texelFetch( bones, ivec2( x + 2, y ), 0 ); return mat4( r.x, s.x, t.x, 0., r.y, s.y, t.y, 0., r.z, s.z, t.z, 0., r.w, s.w, t.w, 1. ); }
mat4 limb( float b ) { return boneAt( pb.x, int( b + .5 ) ) * ( 1. - pb.z ) + boneAt( pb.y, int( b + .5 ) ) * pb.z; }`;
export class Folk {
  constructor(scene, tier) { this.scene = scene; this.ready = false; this.near = tier.folkNear; this.cap = tier.folkEach; this.size = tier.folkTex; this.bodies = []; }
  async load(renderer, camera) {
    const r = await fetch('people/people.bin.gz'), raw = await r.arrayBuffer(), h = new Uint8Array(raw, 0, 2), buf = h[0] === 31 && h[1] === 139 ? await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : raw;
    const dv = new DataView(buf), n = dv.getUint32(0, true), len = Array.from({ length: n }, (_, i) => dv.getUint32(4 + i * 4, true)); let at = 4 * (n + 1), a = at; at += len[0];
    const clips = CLIPS.map(([k, f]) => { const n = RAW[k] || f, q = new Int16Array(buf.slice(a, a += n * BONES * 8)), p = new Float32Array(buf.slice(a, a += n * 12)); if (n > f) for (let i = 1; i < f; i++) { q.copyWithin(i * BONES * 4, i * 2 * BONES * 4, (i * 2 + 1) * BONES * 4); p.copyWithin(i * 3, i * 6, i * 6 + 3); } return { q, p, f }; }); // 느린 대화 동작은 한 장씩 건너뛴다
    for (let i = 0; i < n - 1; i++) { const b = await this.body(buf, at, clips, i); renderer.initTexture(b.mesh.material.map); this.bodies.push(b); at += len[i + 1]; await new Promise(q => setTimeout(q, 30)); }
    await renderer.compileAsync?.(this.bodies[0].mesh, camera, this.scene); for (const b of this.bodies) this.scene.add(b.mesh); this.ready = true;
  }
  async body(buf, at, clips, id) {
    const [nv, ni] = new Uint32Array(buf, at, 2); at += 8; const take = (T, n) => { const a = new T(buf.slice(at, at + n * T.BYTES_PER_ELEMENT)); at += n * T.BYTES_PER_ELEMENT; at += (4 - at % 4) % 4; return a; };
    const local = take(Float32Array, BONES * 8), inv = take(Float32Array, BONES * 16), pos = take(Int16Array, nv * 3), p = new Float32Array(nv * 3); for (let i = 0; i < p.length; i++) p[i] = pos[i] / 12000;
    const g = new THREE.InstancedBufferGeometry(), set = (k, a, n, norm) => g.setAttribute(k, new THREE.BufferAttribute(a, n, norm)); set('position', p, 3); set('normal', take(Int8Array, nv * 3), 3, true); const uv = take(Uint16Array, nv * 2); set('uv', uv, 2, true); { const bag = []; let zf = -9; for (let i = 0; i < nv; i++) if (uv[i * 2 + 1] > 43700 && uv[i * 2] > 16300 && uv[i * 2] < 32850) { bag.push(i); zf = Math.max(zf, p[i * 3 + 2]); } if (bag.length < 400) for (const i of bag) p[i * 3 + 2] = zf + (p[i * 3 + 2] - zf) * .8 + (id === 3 ? .07 : .034); } // 가방을 등에 붙인다
     set('skinIndex', take(Uint8Array, nv * 4), 4); set('skinWeight', take(Uint8Array, nv * 4), 4, true); g.setIndex(new THREE.BufferAttribute(take(Uint16Array, ni), 1));
    const at3 = ['pa', 'pb', 'pc'].map(k => { const a = new THREE.InstancedBufferAttribute(new Float32Array(this.cap * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); return a; }); g.instanceCount = 0;
    const bones = new THREE.DataTexture(this.poses(local, inv, clips), BONES * 3, TOTAL, THREE.RGBAFormat, THREE.HalfFloatType); bones.needsUpdate = true;
    const blob = await (await fetch(`people/${id}.webp`)).blob(), img = await createImageBitmap(blob, { resizeWidth: this.size, resizeHeight: this.size * .75, resizeQuality: 'high', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }), map = new THREE.Texture(img); map.flipY = false; map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 4; map.needsUpdate = true; map.onUpdate = () => { img.close?.(); map.onUpdate = null; };
    const m = new THREE.MeshStandardMaterial({ map, roughness: .9, alphaTest: .4, side: THREE.DoubleSide }); m.onBeforeCompile = s => { Object.assign(s.uniforms, FIELD, { bones: { value: bones } });
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\n' + SKIN).replace('#include <beginnormal_vertex>', `mat4 J = limb( skinIndex.x ) * skinWeight.x + limb( skinIndex.y ) * skinWeight.y + limb( skinIndex.z ) * skinWeight.z + limb( skinIndex.w ) * skinWeight.w; float cy = cos( pa.w ), sy = sin( pa.w ); mat2 Y = mat2( cy, sy, -sy, cy ); vec3 objectNormal = mat3( J ) * normal; objectNormal.xz = Y * objectNormal.xz; vS = pc.x; vY = position.y;`)
        .replace('#include <begin_vertex>', 'vec3 transformed = ( J * vec4( position, 1. ) ).xyz * pb.w; transformed.xz = Y * transformed.xz; transformed += pa.xyz;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + GLSL + 'varying float vS; varying float vY; float lum;')
        .replace('#include <map_fragment>', `#include <map_fragment>
vec3 q_ = diffuseColor.rgb; lum = dot( q_, vec3( .3, .6, .1 ) ); float skin_ = smoothstep( 1.25, 1.5, q_.r / max( q_.g, .004 ) ) * smoothstep( 1.05, 1.25, q_.g / max( q_.b, .004 ) ) * smoothstep( .05, .12, q_.r ), cloth = vMapUv.x < .5 || vMapUv.y > .67 ? 1. - skin_ : 0.; // 같은 몸이라도 옷 밝기와 빛깔을 조금씩 달리한다
vec3 tint = mix( vec3( 1. ), .62 + .95 * fract( vS * vec3( 7.13, 7.31, 7.57 ) ) * vec3( 1. ), .55 ); diffuseColor.rgb = mix( q_, q_ * tint, cloth ); diffuseColor.rgb = mix( vec3( lum ), diffuseColor.rgb, .86 );`)
        .replace('#include <aomap_fragment>', 'vec4 fl = field( vFogW, ( vec4( normal, 0. ) * viewMatrix ).xyz ); reflectedLight.indirectDiffuse *= mix( .16, 1., fl.a ) * fCan; reflectedLight.indirectDiffuse += diffuseColor.rgb * fl.rgb; float e_ = pow( 1. - max( dot( normal, normalize( vViewPosition ) ), 0. ), 3. ), oc_ = mix( .66, 1., smoothstep( .05, .5, vY ) ); reflectedLight.indirectDiffuse *= ( 1. + .5 * e_ ) * oc_; reflectedLight.indirectSpecular *= .2; reflectedLight.directSpecular *= .22;'); };
    m.customProgramCacheKey = () => 'folk1'; const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.visible = false; return { mesh, at: at3, n: 0, fem: LOOK[id][3] & 1 };
  }
  poses(local, inverse, clips) {
    const H = THREE.DataUtils.toHalfFloat, out = new Uint16Array(TOTAL * BONES * 12), W = Array.from({ length: BONES }, () => new THREE.Matrix4()), I = W.map((_, i) => new THREE.Matrix4().fromArray(inverse, i * 16)), m = new THREE.Matrix4(), q = new THREE.Quaternion(), v = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1), cm = new THREE.Vector3(.01, .01, .01), hip = local[2]; let row = 0;
    const hips = clips.map(c => { let y = 0; for (let f = 0; f < c.f; f++) y += c.p[f * 3 + 1]; return y / c.f; }), stand = hips[3];
    clips.forEach((c, k) => { const fem = CLIPS[k][0].endsWith('F'); for (let f = 0; f < c.f; f++, row++) for (let b = 0; b < BONES; b++) { const n = (f * BONES + b) * 4; q.set(c.q[n], c.q[n + 1], c.q[n + 2], c.q[n + 3]).normalize(); if (b) W[b].multiplyMatrices(W[local[b * 8]], m.compose(v.fromArray(local, b * 8 + 1), q, one)); else { const s = hip / stand; v.set(c.p[f * 3] * s, c.p[f * 3 + 1] * s * (fem ? stand / hips[4] : 1), c.p[f * 3 + 2] * s).multiplyScalar(.01); W[0].compose(v, q, cm); } m.multiplyMatrices(W[b], I[b]); const e = m.elements, o = (row * BONES + b) * 12; for (let r = 0; r < 3; r++) for (let t = 0; t < 4; t++) out[o + r * 4 + t] = H(e[t * 4 + r]); } });
    return out;
  }
  begin() { for (const b of this.bodies) b.n = 0; }
  // 자리가 없으면 false: 가벼운 몸으로 그린다
  put(m, d, t) { if (!this.ready || d > this.near) return false; const b = this.bodies[m.body]; if (b.n >= this.cap) return false; const s = b.fem ? 'F' : 'M', c = CLIP[m.v ? 'walk' + s : (m.mate ? 'talk' : 'idle') + s], u = m.v ? m.seed * 9 + t * m.v / (c.travel * m.tall) : m.seed * 9 + t / c.time, f = (u % 1 + 1) % 1 * c.frames, i = Math.floor(f) % c.frames, o = b.n++ * 4, [A, B, C] = b.at.map(a => a.array); A[o] = m.x; A[o + 1] = m.y + .012; A[o + 2] = m.z; A[o + 3] = m.yaw; B[o] = c.at + i; B[o + 1] = c.at + (i + 1) % c.frames; B[o + 2] = f - Math.floor(f); B[o + 3] = m.tall; C[o] = m.seed; return true; }
  end() { for (const b of this.bodies) { b.mesh.visible = b.n > 0; b.mesh.geometry.instanceCount = b.n; if (b.n) for (const a of b.at) { a.clearUpdateRanges(); a.addUpdateRange(0, b.n * 4); a.needsUpdate = true; } } }
}
