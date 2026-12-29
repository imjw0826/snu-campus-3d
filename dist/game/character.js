import * as THREE from 'three';
import { pictureTexture, lampLit } from '../surface.js?v=20261229-a';

// The student you play. Body and walking come from Microsoft Rocketbox (MIT);
// the outfit (assets/hero.webp), the backpack and all other poses are our own.
const BONES = 23, CLIPS = { walk: [24, 1.2, 1.214], run: [18, .7333, 2.111], idle: [70, 11.667, 0] };
const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
const SPINE = 3, CHEST = 4, HEAD = 6, ARM_L = 8, FORE_L = 9, ARM_R = 12, FORE_R = 13, THIGH_L = 15, SHIN_L = 16, FOOT_L = 17, THIGH_R = 19, SHIN_R = 20, FOOT_R = 21;
// Poses turn joints in the body's own frame (+z ahead, +x to its left) on top of the clip underneath.
const POSES = {
  sit: { drop: .43, turns: [[THIGH_L, X, -1.48], [THIGH_L, Y, .16], [SHIN_L, X, 1.35], [THIGH_R, X, -1.48], [THIGH_R, Y, -.16], [SHIN_R, X, 1.35], [ARM_L, X, -.75], [FORE_L, X, -.55], [ARM_R, X, -.75], [FORE_R, X, -.55]] },
  ride: { drop: .06, turns: [[SPINE, X, .3], [HEAD, X, -.25], [THIGH_L, X, -1.05], [SHIN_L, X, 1.15], [THIGH_R, X, -.7], [SHIN_R, X, .95], [ARM_L, X, -.95], [ARM_R, X, -.95], [FORE_L, X, -.15], [FORE_R, X, -.15]] },
  stand: { drop: 0, turns: [[ARM_L, X, -.8], [FORE_L, X, -.6], [ARM_R, X, -.8], [FORE_R, X, -.6]] },
  air: { drop: 0, turns: [[THIGH_L, X, -.75], [SHIN_L, X, 1.0], [THIGH_R, X, .1], [SHIN_R, X, .55], [ARM_L, Z, .55], [ARM_R, Z, -.55], [FORE_L, X, -.6], [FORE_R, X, -.6]] },
  wave: { drop: 0, seconds: 2.2, turns: [[ARM_R, Z, -2.1], [FORE_R, Z, t => -.75 + Math.sin(t * 13) * .38], [HEAD, Z, -.08]] },
  cheer: { drop: 0, seconds: 1.8, turns: [[ARM_L, Z, t => 2.35 + Math.sin(t * 14) * .14], [ARM_R, Z, t => -2.35 - Math.sin(t * 14) * .14], [HEAD, X, -.18]] },
};

async function unpack(url) {
  const r = await fetch(url); if (!r.ok) throw new Error(url); const raw = await r.arrayBuffer(), head = new Uint8Array(raw, 0, 2);
  return head[0] === 0x1f && head[1] === 0x8b ? new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : raw;
}
let files;
export const loadCharacter = () => files ||= Promise.all([unpack(new URL('./assets/hero.bin.gz?v=20261229-a', import.meta.url)), pictureTexture(new URL('./assets/hero.webp?v=20261229-a', import.meta.url))]).catch(e => { files = null; throw e; });

export class Character {
  constructor([buffer, picture]) {
    let at = 0; const take = (Type, n) => { const a = new Type(buffer.slice(at, at + n * Type.BYTES_PER_ELEMENT)); at += n * Type.BYTES_PER_ELEMENT; at += (4 - at % 4) % 4; return a; };
    this.clips = {}; for (const [name, [frames, time, travel]] of Object.entries(CLIPS)) this.clips[name] = { frames, time, travel, q: Float32Array.from(take(Int16Array, frames * BONES * 4), v => v / 32767), p: take(Float32Array, frames * 3) };
    const [nv, ni] = take(Uint32Array, 2), local = take(Float32Array, BONES * 8), inverse = take(Float32Array, BONES * 16), g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(Float32Array.from(take(Int16Array, nv * 3), v => v / 12000), 3)); g.setAttribute('normal', new THREE.BufferAttribute(take(Int8Array, nv * 3), 3, true)); g.setAttribute('uv', new THREE.BufferAttribute(take(Uint16Array, nv * 2), 2, true));
    g.setAttribute('skinIndex', new THREE.BufferAttribute(take(Uint8Array, nv * 4), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(take(Uint8Array, nv * 4), 4, true)); g.setIndex(new THREE.BufferAttribute(take(Uint16Array, ni), 1));
    picture.generateMipmaps = true; picture.minFilter = THREE.LinearMipmapLinearFilter; picture.wrapS = THREE.ClampToEdgeWrapping; picture.needsUpdate = true;
    this.object = new THREE.Group(); this.object.name = 'player'; this.parents = Array.from({ length: BONES }, (_, i) => local[i * 8]);
    const bones = this.bones = this.parents.map((_, i) => { const b = new THREE.Bone(); b.position.fromArray(local, i * 8 + 1); return b; }); bones.forEach((b, i) => i ? bones[this.parents[i]].add(b) : this.object.add(b)); bones[0].scale.setScalar(.01);
    this.hip = local[2]; this.stand = 0; const idle = this.clips.idle; for (let f = 0; f < idle.frames; f++) this.stand += idle.p[f * 3 + 1] / idle.frames;
    const skeleton = new THREE.Skeleton(bones, bones.map((_, i) => new THREE.Matrix4().fromArray(inverse, i * 16)));
    const mesh = this.mesh = new THREE.SkinnedMesh(g, lampLit(new THREE.MeshStandardMaterial({ map: picture, roughness: .8, alphaTest: .45, side: THREE.DoubleSide }))); mesh.bind(skeleton, new THREE.Matrix4()); mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true; this.object.add(mesh);
    // The pack is modelled where it sits on the standing body, then tied to the chest.
    this.pack = backpack(); this.pack.matrixAutoUpdate = false; this.pack.matrix.fromArray(inverse, CHEST * 16); bones[CHEST].add(this.pack);
    this.q = Array.from({ length: BONES }, () => new THREE.Quaternion()); this.weight = {}; for (const name in POSES) this.weight[name] = 0;
    this.pace = 0; this.cycle = 0; this.clock = 0; this.since = 0;
  }
  play(name) { if (!POSES[name]?.seconds) return; this.emote = name; this.since = 0; }
  // state: speed (m/s), grounded, pose while riding, or null
  update(dt, speed, grounded, pose) {
    const M = THREE.MathUtils, C = this.clips, w = this.weight; this.clock += dt; this.since += dt; if (pose) speed = 0;
    if (this.emote && (this.since > POSES[this.emote].seconds || speed > .4 || pose)) this.emote = null;
    this.air = grounded || pose ? 0 : (this.air || 0) + dt;
    for (const name in w) w[name] = M.damp(w[name], name === pose || name === this.emote || name === 'air' && this.air > .09 ? 1 : 0, name === 'air' ? 11 : 9, dt);
    const v = this.pace = M.damp(this.pace, speed, 11, dt), run = M.smoothstep(v, 2.5, 4.4), move = Math.min(1, v / 1.1), stride = M.lerp(C.walk.travel * 1.12, C.run.travel * 1.42, run); this.cycle = (this.cycle + v * dt / stride) % 1;
    const idle = sample(C.idle, this.clock / C.idle.time), walk = sample(C.walk, this.cycle), fast = sample(C.run, this.cycle), hip = this.hip / this.stand * .01; let x = 0, y = 0, z = 0;
    for (const [s, k] of [[idle, 1 - move], [walk, move * (1 - run)], [fast, move * run]]) { x += s.at(0) * k; y += s.at(1) * k; z += s.at(2) * k; }
    let drop = 0; for (const name in w) drop += w[name] * POSES[name].drop;
    this.bones[0].position.set(x * hip, y * hip - drop, z * hip);
    for (let i = 0; i < BONES; i++) {
      const bone = this.bones[i], q = bone.quaternion; walk.turn(i, q); q.slerp(fast.turn(i, B), run); if (move < 1) q.copy(idle.turn(i, A).slerp(q, move));
      const world = this.q[i]; if (i) world.multiplyQuaternions(this.q[this.parents[i]], q); else world.copy(q);
      let bent = false; for (const name in w) if (w[name] > .004) for (const [joint, axis, angle] of POSES[name].turns) if (joint === i) { world.premultiply(A.setFromAxisAngle(axis, (typeof angle === 'function' ? angle(this.since) : angle) * w[name])); bent = true; }
      if (bent && i) q.copy(A.copy(this.q[this.parents[i]]).invert()).multiply(world);
    }
  }
  dispose() { this.object.removeFromParent(); this.object.traverse(o => { if (o.isMesh) { o.geometry.dispose(); o.material.map?.dispose(); o.material.dispose(); } }); this.mesh.skeleton.dispose(); files = null; }
}
const A = new THREE.Quaternion(), B = new THREE.Quaternion(), D = new THREE.Quaternion();
function sample(clip, t) {
  const f = (t % 1 + 1) % 1 * clip.frames, i = Math.floor(f) % clip.frames, j = (i + 1) % clip.frames, k = f - Math.floor(f);
  return { at: n => clip.p[i * 3 + n] * (1 - k) + clip.p[j * 3 + n] * k, turn: (b, out) => out.fromArray(clip.q, (i * BONES + b) * 4).slerp(D.fromArray(clip.q, (j * BONES + b) * 4), k).normalize() };
}

// A cream daypack with the same ridge line as the jacket.
function backpack() {
  const g = new THREE.Group(), cloth = (color, roughness = .86) => lampLit(new THREE.MeshStandardMaterial({ color, roughness })), cream = cloth('#e9dfc9'), apricot = cloth('#dd8f60'), pine = cloth('#2c5b49'), dark = cloth('#2b2f38');
  const box = (w, h, d, r, mat, x, y, z) => { const s = new THREE.Shape(), a = w / 2 - r, b = h / 2 - r; s.absarc(a, b, r, 0, Math.PI / 2); s.absarc(-a, b, r, Math.PI / 2, Math.PI); s.absarc(-a, -b, r, Math.PI, Math.PI * 1.5); s.absarc(a, -b, r, Math.PI * 1.5, Math.PI * 2); const e = Math.min(.03, d * .4), geo = new THREE.ExtrudeGeometry(s, { depth: d - e * 2, bevelEnabled: true, bevelSize: 0, bevelThickness: e, bevelOffset: -e * .55, bevelSegments: 3, curveSegments: 5 }); geo.translate(0, 0, -(d - e * 2) / 2); const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; g.add(m); return m; };
  box(.29, .43, .15, .09, cream, 0, 1.245, -.225); box(.235, .19, .06, .045, cream, 0, 1.135, -.315);
  const ridge = new THREE.Shape([[-.1175, -.05], [.1175, -.05], [.1175, .012], [.075, .038], [.04, .012], [-.004, .06], [-.045, .02], [-.075, .036], [-.1175, .004]].map(p => new THREE.Vector2(...p))), peak = new THREE.Mesh(new THREE.ShapeGeometry(ridge).rotateY(Math.PI), pine); peak.position.set(0, 1.115, -.3465); g.add(peak);
  box(.225, .012, .012, .005, dark, 0, 1.232, -.325); box(.05, .022, .02, .006, apricot, 0, 1.40, -.297);
  const loop = (pts, r, mat, flat = 1) => { const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))), 20, r, 6), mat); m.castShadow = true; g.add(m); return m; };
  loop([[-.035, 1.445, -.2], [-.025, 1.49, -.19], [.025, 1.49, -.19], [.035, 1.445, -.2]], .009, dark);
  for (const s of [-1, 1]) loop([[s * .085, 1.42, -.17], [s * .098, 1.5, -.1], [s * .108, 1.525, -.02], [s * .112, 1.47, .062], [s * .118, 1.34, .108], [s * .137, 1.2, .086], [s * .165, 1.1, -.01], [s * .13, 1.07, -.14]], .0125, apricot);
  return g;
}
