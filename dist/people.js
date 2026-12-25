import * as THREE from 'three';
import { lite } from './device.js?v=20261225-c';
import { pictureTexture, lampLit } from './surface.js?v=20261225-c';
import { random } from './mesh-kit.js?v=20261225-c';
import { isWalk } from './ground.js?v=20261225-c';

// Students on foot. Bodies and motion come from Microsoft Rocketbox (MIT, see
// assets/people/LICENSE.txt), reduced to 23 joints. Every pose of every clip is
// worked out once into a small picture per body, so the graphics card bends
// all copies of one body in a single draw call.
const BONES = 23;
// name, frames, seconds, metres covered in one loop
const CLIPS = [['walkM', 24, 1.2, 1.214], ['walkF', 24, 1.2, 1.456], ['run', 18, .7333, 2.111], ['idleM', 70, 11.667, 0], ['idleF', 67, 11.233, 0], ['talkM', 285, 35.567, 0], ['talkF', 219, 27.333, 0]];
const FEMALE = [1, 3, 5, 7, 9, 11];
const CLIP = {}; { let at = 0; for (const [name, frames, time, travel] of CLIPS) { CLIP[name] = { at, frames, time, travel }; at += frames; } }
const TOTAL = CLIPS.reduce((n, c) => n + c[1], 0);

async function unpack(url) {
  const r = await fetch(url); if (!r.ok) throw new Error(url);
  // Some hosts already unzip a .gz file on the way; its first bytes tell.
  const raw = await r.arrayBuffer(), head = new Uint8Array(raw, 0, 2);
  return head[0] === 0x1f && head[1] === 0x8b ? new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : raw;
}
function readClips(buffer, at) {
  return CLIPS.map(([, frames]) => { const q = new Int16Array(buffer.slice(at, at += frames * BONES * 8)), p = new Float32Array(buffer.slice(at, at += frames * 12)); return { q, p, frames }; });
}
const SKIN = `
attribute vec4 skinIndex,skinWeight;attribute vec4 poseA,poseB;uniform highp sampler2D bones;
mat4 boneAt(float f,int b){int y=int(f+.5),x=b*3;vec4 r=texelFetch(bones,ivec2(x,y),0),s=texelFetch(bones,ivec2(x+1,y),0),t=texelFetch(bones,ivec2(x+2,y),0);return mat4(r.x,s.x,t.x,0.,r.y,s.y,t.y,0.,r.z,s.z,t.z,0.,r.w,s.w,t.w,1.);}
mat4 limb(int b){mat4 m=boneAt(poseA.x,b)*(1.-poseA.z)+boneAt(poseA.y,b)*poseA.z;if(poseA.w>.001)m=m*(1.-poseA.w)+(boneAt(poseB.x,b)*(1.-poseB.z)+boneAt(poseB.y,b)*poseB.z)*poseA.w;return m;}
mat4 body(){return limb(int(skinIndex.x))*skinWeight.x+limb(int(skinIndex.y))*skinWeight.y+limb(int(skinIndex.z))*skinWeight.z+limb(int(skinIndex.w))*skinWeight.w;}
`;
const bend = (material, bones) => {
  material.onBeforeCompile = s => {
    s.uniforms.bones = { value: bones };
    s.vertexShader = SKIN + s.vertexShader.replace('#include <beginnormal_vertex>', 'mat4 pose=body();vec3 objectNormal=mat3(pose)*normal;').replace('#include <begin_vertex>', `${material.isMeshDepthMaterial ? 'mat4 pose=body();' : ''}vec3 transformed=(pose*vec4(position,1.)).xyz;`);
    // Skin and cloth: a soft light edge, as thin cloth and hair scatter light.
    if (material.isMeshStandardMaterial) s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n{float e=pow(1.-max(dot(normal,normalize(vViewPosition)),0.),3.);reflectedLight.indirectDiffuse*=1.+e*.6;}');
  };
  material.customProgramCacheKey = () => 'person' + material.type; return material;
};
// One body: its shape, its picture and all its poses.
class Body {
  constructor(buffer, at, clips, index, copies) {
    const head = new Uint32Array(buffer, at, 2), nv = head[0], ni = head[1]; at += 8;
    const take = (Type, n) => { const a = new Type(buffer.slice(at, at + n * Type.BYTES_PER_ELEMENT)); at += n * Type.BYTES_PER_ELEMENT; at += (4 - at % 4) % 4; return a; };
    const local = take(Float32Array, BONES * 8), inverse = take(Float32Array, BONES * 16), g = new THREE.BufferGeometry(), pos = take(Int16Array, nv * 3), p = new Float32Array(nv * 3); for (let i = 0; i < p.length; i++) p[i] = pos[i] / 12000;
    g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(take(Int8Array, nv * 3), 3, true)); g.setAttribute('uv', new THREE.BufferAttribute(take(Uint16Array, nv * 2), 2, true));
    g.setAttribute('skinIndex', new THREE.BufferAttribute(take(Uint8Array, nv * 4), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(take(Uint8Array, nv * 4), 4, true)); g.setIndex(new THREE.BufferAttribute(take(Uint16Array, ni), 1));
    const bones = new THREE.DataTexture(this.poses(local, inverse, clips), BONES * 3, TOTAL, THREE.RGBAFormat, THREE.FloatType); bones.needsUpdate = true;
    this.a = new THREE.InstancedBufferAttribute(new Float32Array(copies * 4), 4); this.b = new THREE.InstancedBufferAttribute(new Float32Array(copies * 4), 4); for (const q of [this.a, this.b]) q.setUsage(THREE.DynamicDrawUsage); g.setAttribute('poseA', this.a); g.setAttribute('poseB', this.b);
    this.material = lampLit(bend(new THREE.MeshStandardMaterial({ map: null, color: '#8d8d8d', roughness: .78, alphaTest: .45, side: THREE.DoubleSide }), bones));
    const mesh = this.mesh = new THREE.InstancedMesh(g, this.material, copies); mesh.count = 0; mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage); mesh.frustumCulled = false; mesh.castShadow = mesh.receiveShadow = true;
    mesh.customDepthMaterial = bend(new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking }), bones);
    this.ready = pictureTexture(`./assets/people/${index}.webp`).then(t => { t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.wrapS = THREE.ClampToEdgeWrapping; this.material.map = t; this.material.color.set('#ffffff'); this.material.needsUpdate = true; });
  }
  poses(local, inverse, clips) {
    const out = new Float32Array(TOTAL * BONES * 12), world = Array.from({ length: BONES }, () => new THREE.Matrix4()), inv = Array.from({ length: BONES }, (_, i) => new THREE.Matrix4().fromArray(inverse, i * 16)), m = new THREE.Matrix4(), q = new THREE.Quaternion(), v = new THREE.Vector3(), one = new THREE.Vector3(1, 1, 1), cm = new THREE.Vector3(.01, .01, .01), hip = local[2]; let row = 0;
    const hips = clips.map(c => { let y = 0; for (let f = 0; f < c.frames; f++) y += c.p[f * 3 + 1]; return y / c.frames; }), stand = hips[3];
    clips.forEach((c, k) => { for (let f = 0; f < c.frames; f++, row++) {
      for (let b = 0; b < BONES; b++) { const n = (f * BONES + b) * 4; q.set(c.q[n], c.q[n + 1], c.q[n + 2], c.q[n + 3]).normalize();
        if (b) { v.fromArray(local, b * 8 + 1); world[b].multiplyMatrices(world[local[b * 8]], m.compose(v, q, one)); }
        else { const s = hip / stand; v.set(c.p[f * 3] * s, c.p[f * 3 + 1] * s * (FEMALE_CLIP[k] ? stand / hips[4] : 1), c.p[f * 3 + 2] * s).multiplyScalar(.01); world[0].compose(v, q, cm); }
        m.multiplyMatrices(world[b], inv[b]); const e = m.elements, o = (row * BONES + b) * 12; for (let r = 0; r < 3; r++) for (let t = 0; t < 4; t++) out[o + r * 4 + t] = e[t * 4 + r]; }
    } });
    return out;
  }
}
const FEMALE_CLIP = CLIPS.map(c => c[0].endsWith('F'));
// Frame pair and mix for a clip at a time in seconds, wrapping at the end.
function frame(clip, time, out, o) { const f = (time / clip.time % 1 + 1) % 1 * clip.frames, i = Math.floor(f) % clip.frames; out[o] = clip.at + i; out[o + 1] = clip.at + (i + 1) % clip.frames; out[o + 2] = f - Math.floor(f); }

const UP = new THREE.Vector3(0, 1, 0), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), V = new THREE.Vector3(), S = new THREE.Vector3();
export class People {
  constructor(walker, streets, ground, doors) {
    this.w = walker; this.streets = streets; this.ground = ground; this.group = new THREE.Group(); this.group.visible = false; this.rnd = random(1905); this.walkers = []; this.groups = []; this.max = lite ? 12 : 46;
    this.places = [...doors].filter(([, d]) => d).map(([b, d], i) => ({ x: d.x + d.nx * (6 + i % 3) - d.nz * (2.6 + i % 2), z: d.z + d.nz * (6 + i % 3) + d.nx * (2.6 + i % 2), seed: i }));
    // Where walkable ways meet: at the end of one, a student turns into another.
    this.ways = streets.roads.filter(r => isWalk(r.type) && !r.area && !r.bridge && r.type !== 'steps' && r.type !== 'path' && r.points.length > 1); this.joints = new Map();
    this.ways.forEach(r => r.points.forEach((p, i) => { const k = `${Math.round(p[0])},${Math.round(p[1])}`; (this.joints.get(k) || this.joints.set(k, []).get(k)).push([r, i]); }));
    this.spots = this.ways.flatMap(r => r.points.slice(1).map((p, i) => ({ r, i, x: (p[0] + r.points[i][0]) / 2, z: (p[1] + r.points[i][1]) / 2, l: Math.hypot(p[0] - r.points[i][0], p[1] - r.points[i][1]) })).filter(s => s.l > 2));
  }
  load() {
    return this.loading ||= (async () => {
      const buffer = await unpack('./assets/people/people.bin.gz'), view = new DataView(buffer), n = view.getUint32(0, true), len = Array.from({ length: n }, (_, i) => view.getUint32(4 + i * 4, true)); let at = 4 * (n + 1);
      const clips = readClips(buffer, at), bodies = []; at += len[0]; const many = lite ? 5 : n - 1;
      for (let i = 0; i < many; i++) { bodies.push(new Body(buffer, at, clips, i, i ? Math.ceil(this.max / 3) + 6 : 1)); at += len[i + 1]; await new Promise(r => setTimeout(r)); }
      await Promise.all(bodies.map(b => b.ready)); this.bodies = bodies; this.group.add(...bodies.map(b => b.mesh)); this.stand();
    })().catch(e => { this.loading = null; console.warn('사람 모형을 불러오지 못했습니다.', e); });
  }
  // Small groups talking by the entrances.
  stand() {
    const rnd = random(52); let n = 1;
    for (const p of this.places) { if (rnd() < .45) continue; const size = 2 + (rnd() < .4 ? 1 : 0), turn = rnd() * 6.28, list = [];
      for (let i = 0; i < size; i++) { const a = turn + i / size * 6.28, r = .52 + rnd() * .12, x = p.x + Math.cos(a) * r, z = p.z + Math.sin(a) * r; if (this.w.blocked(x, z, this.w.ground(x, z))) continue; const body = 1 + n++ * 5 % (this.bodies.length - 1); list.push({ x, z, y: this.w.ground(x, z), turn: Math.atan2(p.x - x, p.z - z), body, t: rnd() * 30, talk: i === 0 || rnd() < .5, tall: .96 + rnd() * .07 }); }
      if (list.length > 1) this.groups.push({ x: p.x, z: p.z, list }); }
  }
  spawn(p, first) {
    for (let k = 0; k < 12; k++) { const s = this.spots[Math.floor(this.rnd() * this.spots.length)], d = Math.hypot(s.x - p.x, s.z - p.z); if (d > 120 || d < (first ? 7 : 55)) continue;
      const body = 1 + Math.floor(this.rnd() * (this.bodies.length - 1)), dir = this.rnd() < .5 ? 1 : -1, pair = this.rnd() < .28, pace = (FEMALE.includes(body) ? 1.18 : 1.12) * (.9 + this.rnd() * .25), t = this.rnd();
      const one = o => ({ r: s.r, i: s.i, t: t * s.l, dir, side: (.35 + this.rnd() * .35) + o, body, pace, clock: this.rnd() * 9, x: s.x, z: s.z, y: null, turn: null, tall: .95 + this.rnd() * .08 });
      this.walkers.push(one(0)); if (pair && this.walkers.length < this.max) this.walkers.push({ ...one(.75), body: 1 + (body + 3) % (this.bodies.length - 1) }); return true; }
    return false;
  }
  step(n, dt, p) {
    n.t += n.pace * dt * n.dir; let a = n.r.points[n.i], b = n.r.points[n.i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || .01;
    if (n.t > l || n.t < 0) { const end = n.t > l ? n.i + 1 : n.i, at = n.r.points[end], last = end === 0 || end === n.r.points.length - 1, next = n.i + n.dir;
      const ways = last || this.rnd() < .25 ? (this.joints.get(`${Math.round(at[0])},${Math.round(at[1])}`) || []).filter(([r]) => r !== n.r) : [];
      if (ways.length) { const [r, i] = ways[Math.floor(this.rnd() * ways.length)]; n.r = r; n.dir = i === 0 ? 1 : i === r.points.length - 1 ? -1 : this.rnd() < .5 ? 1 : -1; n.i = n.dir > 0 ? i : i - 1; } else if (last) n.dir *= -1; else n.i = next;
      a = n.r.points[n.i]; b = n.r.points[n.i + 1]; l = Math.hypot(b[0] - a[0], b[1] - a[1]) || .01; n.t = n.dir > 0 ? 0 : l; }
    const ux = (b[0] - a[0]) / l * n.dir, uz = (b[1] - a[1]) / l * n.dir, side = Math.min(n.side, (n.r.half || 1.3) - .25); let x = a[0] + (b[0] - a[0]) * n.t / l - uz * side, z = a[1] + (b[1] - a[1]) * n.t / l + ux * side;
    // Step around the person being played.
    const dx = x - p.x, dz = z - p.z, d = Math.hypot(dx, dz); if (d < 1.1) { x += -uz * (1.1 - d); z += ux * (1.1 - d); }
    const e = Math.min(1, dt * 5), px = n.x, pz = n.z; if (n.turn === null) { n.x = x; n.z = z; n.turn = Math.atan2(ux, uz); } else { n.x += (x - n.x) * e; n.z += (z - n.z) * e; }
    let q = (n.turn === null ? 0 : Math.atan2(n.x - px || ux, n.z - pz || uz)) - n.turn; q = Math.atan2(Math.sin(q), Math.cos(q)); n.turn += q * Math.min(1, dt * 6); n.speed = n.pace;
    if (n.y === null || (n.k = (n.k || 0) + 1) % 5 === 0) n.goal = this.w.ground(n.x, n.z, n.y === null ? 1e9 : n.y); n.y = n.y === null ? n.goal : n.y + (n.goal - n.y) * Math.min(1, dt * 10); n.clock += dt;
  }
  place(body, x, y, z, turn, tall, write) { const m = this.bodies[body].mesh, i = m.count; if (i >= m.instanceMatrix.count) return; m.count++; m.setMatrixAt(i, M.compose(V.set(x, y, z), Q.setFromAxisAngle(UP, turn), S.setScalar(tall))); write(this.bodies[body].a.array, this.bodies[body].b.array, i * 4); }
  update(dt, eye) {
    if (!this.bodies) return; const w = this.w, p = w.pos; for (const b of this.bodies) b.mesh.count = 0;
    // Me: standing, walking and running melt into each other with the pace.
    if (w.figureShown) { const v = this.pace = (this.pace || 0) + ((w.speed || 0) - (this.pace || 0)) * Math.min(1, dt * 9); this.idle = (this.idle || 0) + dt;
      const run = THREE.MathUtils.smoothstep(v, 2.6, 4.4), move = Math.min(1, v / 1.1), stride = THREE.MathUtils.lerp(CLIP.walkM.travel, CLIP.run.travel * 1.45, run); this.cycle = ((this.cycle || 0) + v * dt / stride) % 1;
      this.place(0, p.x, p.y, p.z, w.heading, 1, (a, b, o) => { if (move < 1) { frame(CLIP.idleM, this.idle, a, o); frame(CLIP.walkM, this.cycle * CLIP.walkM.time, b, o); a[o + 3] = move; } else { frame(CLIP.walkM, this.cycle * CLIP.walkM.time, a, o); frame(CLIP.run, this.cycle * CLIP.run.time, b, o); a[o + 3] = run; } }); }
    this.walkers = this.walkers.filter(n => Math.hypot(n.x - p.x, n.z - p.z) < 135); const first = !this.filled; for (let k = first ? 900 : 5; k-- && this.walkers.length < this.max;) this.spawn(p, first); this.filled = true;
    for (const n of this.walkers) { this.step(n, dt, p); const c = FEMALE.includes(n.body) ? CLIP.walkF : CLIP.walkM; this.place(n.body, n.x, n.y, n.z, n.turn, n.tall, (a, b, o) => { frame(c, n.clock * n.pace / c.travel * c.time, a, o); a[o + 3] = 0; }); }
    for (const g of this.groups) { if (Math.hypot(g.x - p.x, g.z - p.z) > (lite ? 45 : 110)) continue; for (const n of g.list) { n.t += dt; const f = FEMALE.includes(n.body), c = CLIP[(n.talk ? 'talk' : 'idle') + (f ? 'F' : 'M')]; if (Math.hypot(n.x - p.x, n.z - p.z) < .5) continue; this.place(n.body, n.x, n.y, n.z, n.turn, n.tall, (a, b, o) => { frame(c, n.t, a, o); a[o + 3] = 0; }); } }
    for (const b of this.bodies) { b.mesh.instanceMatrix.needsUpdate = b.a.needsUpdate = b.b.needsUpdate = true; b.mesh.visible = b.mesh.count > 0; }
  }
}
