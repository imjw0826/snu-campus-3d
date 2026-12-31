// raw.bin + head.json → dist/world2/world.bin (meshopt 정점·색인 압축 + gzip)
import fs from 'fs'; import os from 'os'; import { execFileSync } from 'child_process';
import { MeshoptEncoder as E } from 'meshoptimizer/encoder'; import { MeshoptSimplifier as S } from 'meshoptimizer/simplifier';
import { planes, runs, heights } from './src/squeeze.js';
await E.ready; await S.ready;
const W = process.env.W2_WORK || os.homedir() + '/snu-w2-work', R = W + '/out/', raw = fs.readFileSync(R + 'raw.bin'), H = JSON.parse(fs.readFileSync(R + 'head.json')), out = []; let at = 0;
const push = u8 => { const o = at; out.push(u8); at += u8.length; const p = (4 - at % 4) % 4; if (p) { out.push(new Uint8Array(p)); at += p; } return o; };
function weld(n, off, stride) { const m = new Map(), idx = new Uint32Array(n), keep = []; for (let i = 0; i < n; i++) { const k = raw.toString('latin1', off + i * stride, off + (i + 1) * stride); let j = m.get(k); if (j === undefined) { j = keep.length; m.set(k, j); keep.push(i); } idx[i] = j; } const v = new Uint8Array(keep.length * stride); keep.forEach((i, j) => v.set(raw.subarray(off + i * stride, off + (i + 1) * stride), j * stride)); return [v, idx, keep.length]; }
const enc = (v, n, s) => E.encodeVertexBufferLevel(v, n, s, 3, 1);
function mesh(v, idx, count, stride) { const [remap, unique] = E.reorderMesh(idx, true, true); const w = new Uint8Array(unique * stride); for (let i = 0; i < count; i++) if (remap[i] !== 0xffffffff) w.set(v.subarray(i * stride, (i + 1) * stride), remap[i] * stride); const a = enc(w, unique, stride), big = unique > 65535, b = E.encodeIndexBuffer(new Uint8Array((big ? idx : Uint16Array.from(idx)).buffer), idx.length, big ? 4 : 2); return { v: unique, i: idx.length, vo: push(a), vl: a.length, io: push(b), il: b.length, b: big ? 4 : 2 }; }
const SOFT = new Set([H.code.wood, H.code.grass]);
const HARD = ['road', 'side', 'ped', 'foot', 'paved', 'lot', 'park', 'granite', 'trail', 'sand', 'turf', 'tartan', 'court', 'sandcourt'].map(k => H.code[k]);
function calm(v, idx, count, s) { // 숲·잔디 바닥은 7cm, 포장은 2cm 안에서 삼각형을 줄인다. 다른 재질과 닿는 변은 그대로 둔다
  const u = new Uint16Array(v.buffer, v.byteOffset, count * 6), rest = [], bag = new Map(); for (let k = 0; k < idx.length; k += 3) { const c = u[idx[k] * 6 + 3], g = SOFT.has(c) ? -1 : HARD.includes(c) ? c : null; if (g === null) rest.push(idx[k], idx[k + 1], idx[k + 2]); else { if (!bag.has(g)) bag.set(g, []); bag.get(g).push(idx[k], idx[k + 1], idx[k + 2]); } }
  const P = new Float32Array(count * 3); for (let j = 0; j < count; j++) for (let k = 0; k < 3; k++) P[j * 3 + k] = u[j * 6 + k] * s; for (const [g, b] of bag) rest.push(...S.simplify(Uint32Array.from(b), P, 3, 0, g < 0 ? .11 : .024, ['LockBorder', 'ErrorAbsolute'])[0]); return Uint32Array.from(rest); }
let tris = 0, verts = 0;
for (const l of ['tiles', 'paint', 'temp']) H[l] = H[l].map(t => { const [v, i0, c] = weld(t.n, t.at, 12), idx = l === 'tiles' ? calm(v, i0, c, t.s) : i0, m = mesh(v, idx, c, 12); tris += m.i / 3; verts += m.v; return { o: t.o, s: t.s, min: t.min, max: t.max, ...m }; });
H.models = H.models.map(t => { const [v, idx, c] = weld(t.n, t.at, 12), m = mesh(v, idx, c, 12); return { ...t, n: undefined, at: undefined, ...m }; });
H.far = H.far.map(t => mesh(new Uint8Array(raw.subarray(t.at, t.at + t.n * 16)), new Uint32Array(raw.buffer.slice(raw.byteOffset + t.it, raw.byteOffset + t.it + t.t * 4)), t.n, 16));
H.beams = H.beams.map(t => { const a = enc(new Uint8Array(raw.subarray(t.at, t.at + t.n * 16)), t.n, 16); return { ...t, at: undefined, vo: push(a), vl: a.length }; });
// 나무와 걷기 격자는 값을 그대로 두고 적는 순서만 바꾼다(squeeze.js)
{ const N = H.trees.reduce((a, t) => a + t.n, 0), S = [0, 1, 2].map(() => new Int16Array(N)), W4 = new Uint8Array(N * 2); let g = 0;
  for (const t of H.trees) { const a = new Uint16Array(raw.buffer.slice(raw.byteOffset + t.at, raw.byteOffset + t.at + t.n * 8)), key = i => (i >= t.n - t.sh ? 2 ** 40 : 0) + (a[i * 4] / 250 | 0) * 65536 + ((a[i * 4] / 250 | 0) % 2 ? 65535 - a[i * 4 + 2] : a[i * 4 + 2]), o = [...Array(t.n).keys()].sort((p, q) => key(p) - key(q)), v = [0, 0, 0]; for (const i of o) { for (let c = 0; c < 3; c++) { S[c][g] = a[i * 4 + c] - v[c]; v[c] = a[i * 4 + c]; } W4[g] = a[i * 4 + 3]; W4[N + g] = a[i * 4 + 3] >> 8; g++; } }
  H.grove = [N, ...S.map(d => push(planes(d))), push(W4)]; H.trees = H.trees.map(t => ({ o: t.o, n: t.n, sh: t.sh, max: t.max })); }
{ const at = (k, T) => { const [o, n] = H.nav[k]; return new T(raw.buffer.slice(raw.byteOffset + o, raw.byteOffset + o + n * T.BYTES_PER_ELEMENT)); }, R = at('runs', Uint16Array), C = at('cnt', Uint8Array), h = at('h', Int16Array), m = R.length / 3, D = new Int32Array(R.length), E_ = new Int32Array(h.length); for (let i = 1; i < h.length; i++) h[i] += h[i - 1];
  runs(R, D, m, true); heights(R, m, C, h, E_, true); H.nav.runs = [push(planes(D)), R.length]; H.nav.cnt = [push(C), C.length]; H.nav.h = [push(planes(E_)), h.length]; }
H.town = [push(new Uint8Array(raw.subarray(H.town[0], H.town[0] + H.town[1] * 16))), H.town[1]];
const head = Buffer.from(JSON.stringify(H)), pad = (4 - (head.length + 4) % 4) % 4, len = Buffer.alloc(4); len.writeUInt32LE(head.length + pad);
const flat = Buffer.concat([len, head, Buffer.alloc(pad, 32), ...out.map(u => Buffer.from(u.buffer, u.byteOffset, u.length))]);
const PY = process.env.W2_PY || os.homedir() + '/snu-w2-work/v/bin/python', all = execFileSync(PY, ['-c', 'import sys, deflate; sys.stdout.buffer.write(deflate.gzip_compress(sys.stdin.buffer.read(), 12))'], { input: flat, maxBuffer: 1 << 28 }); // 같은 gzip 형식을 더 작게 누른다(파이썬 deflate)
fs.writeFileSync(new URL('../../dist/world2/world.bin', import.meta.url), all); console.log('tris', tris, 'verts', verts, 'raw KB', at >> 10, 'gz KB', all.length >> 10);
