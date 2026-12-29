// raw.bin + head.json → dist/world2/world.bin (meshopt 정점·색인 압축 + gzip)
import fs from 'fs'; import os from 'os'; import zlib from 'zlib';
import { MeshoptEncoder as E } from 'meshoptimizer/encoder'; import { MeshoptSimplifier as S } from 'meshoptimizer/simplifier';
await E.ready; await S.ready;
const W = process.env.W2_WORK || os.homedir() + '/snu-w2-work', R = W + '/out/', raw = fs.readFileSync(R + 'raw.bin'), H = JSON.parse(fs.readFileSync(R + 'head.json')), out = []; let at = 0;
const push = u8 => { const o = at; out.push(u8); at += u8.length; const p = (4 - at % 4) % 4; if (p) { out.push(new Uint8Array(p)); at += p; } return o; };
function weld(n, off, stride) { const m = new Map(), idx = new Uint32Array(n), keep = []; for (let i = 0; i < n; i++) { const k = raw.toString('latin1', off + i * stride, off + (i + 1) * stride); let j = m.get(k); if (j === undefined) { j = keep.length; m.set(k, j); keep.push(i); } idx[i] = j; } const v = new Uint8Array(keep.length * stride); keep.forEach((i, j) => v.set(raw.subarray(off + i * stride, off + (i + 1) * stride), j * stride)); return [v, idx, keep.length]; }
function mesh(v, idx, count, stride) { const [remap, unique] = E.reorderMesh(idx, true, true); const w = new Uint8Array(unique * stride); for (let i = 0; i < count; i++) if (remap[i] !== 0xffffffff) w.set(v.subarray(i * stride, (i + 1) * stride), remap[i] * stride); const a = E.encodeVertexBuffer(w, unique, stride), big = unique > 65535, b = E.encodeIndexBuffer(new Uint8Array((big ? idx : Uint16Array.from(idx)).buffer), idx.length, big ? 4 : 2); return { v: unique, i: idx.length, vo: push(a), vl: a.length, io: push(b), il: b.length, b: big ? 4 : 2 }; }
let tris = 0, verts = 0;
for (const l of ['tiles', 'paint', 'temp']) H[l] = H[l].map(t => { const [v, idx, c] = weld(t.n, t.at, 12), m = mesh(v, idx, c, 12); tris += m.i / 3; verts += m.v; return { o: t.o, s: t.s, min: t.min, max: t.max, ...m }; });
H.models = H.models.map(t => { const [v, idx, c] = weld(t.n, t.at, 12), m = mesh(v, idx, c, 12); return { ...t, n: undefined, at: undefined, ...m }; });
H.far = H.far.map(t => mesh(new Uint8Array(raw.subarray(t.at, t.at + t.n * 16)), new Uint32Array(raw.buffer.slice(raw.byteOffset + t.it, raw.byteOffset + t.it + t.t * 4)), t.n, 16));
H.trees = H.trees.map(t => { const a = E.encodeVertexBuffer(new Uint8Array(raw.subarray(t.at, t.at + t.n * 8)), t.n, 8); return { o: t.o, n: t.n, sh: t.sh, max: t.max, vo: push(a), vl: a.length }; });
for (const [k, b] of [['runs', 2], ['cnt', 1], ['h', 2]]) { const [o, n] = H.nav[k]; H.nav[k] = [push(new Uint8Array(raw.subarray(o, o + n * b))), n]; }
const head = Buffer.from(JSON.stringify(H)), pad = (4 - (head.length + 4) % 4) % 4, len = Buffer.alloc(4); len.writeUInt32LE(head.length + pad);
const all = zlib.gzipSync(Buffer.concat([len, head, Buffer.alloc(pad, 32), ...out.map(u => Buffer.from(u.buffer, u.byteOffset, u.length))]), { level: 9 });
fs.writeFileSync(new URL('../../dist/world2/world.bin', import.meta.url), all); console.log('tris', tris, 'verts', verts, 'raw KB', at >> 10, 'gz KB', all.length >> 10);
