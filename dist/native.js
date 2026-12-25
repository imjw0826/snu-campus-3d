// Heavy load-time geometry runs in Rust (see placement/), compiled to WebAssembly.
import { lite } from './device.js?v=20261225-a';
import init, { Regions, Relief, Solids } from './assets/placement.js?v=20261225-a';

export { Relief, Routes, Solids, place_trees as placeTrees, shape_ground as shapeGround, Approaches } from './assets/placement.js?v=20261225-a';
export const loadNative = () => init({ module_or_path: new URL('./assets/placement_bg.wasm?v=20261225-a', import.meta.url) });
export const flat = points => Float64Array.from(points.flat());
// Finds the first outline around a point.
export const regions = outlines => new Regions(Float64Array.from(outlines.flatMap(p => [p.length, ...p.flat()])));
const NONE = new Float32Array(0);
// Walls and entrance steps come from the building models themselves: whatever a
// model has between knee and head height blocks the way, so passages and pilotis
// stay open, and treads that can be reached from the ground become floor.
export function solidJob(b, doors = []) {
  const radius = b.reach + 6, parts = (b.meshes || []).map(mesh => {
    mesh.updateWorldMatrix(true, false); const index = mesh.geometry.index?.array, all = mesh.isInstancedMesh ? mesh.instanceMatrix.array : NONE;
    return [mesh.geometry.attributes.position.array, !index ? new Uint32Array(0) : index instanceof Uint32Array ? index : Uint32Array.from(index), Float64Array.from(mesh.matrixWorld.elements), mesh.count * 16 < all.length ? all.slice(0, mesh.count * 16) : all];
  });
  return { parts, ring: flat(b.ring), x: b.center[0], z: b.center[1], radius, doors: flat(doors) };
}
export function solve(solids, job) {
  for (const part of job.parts) solids.add(...part);
  const n = solids.build(job.ring, job.x, job.z, job.radius, job.doors);
  return { mask: { S: .35, n, x0: job.x - job.radius, z0: job.z - job.radius, bits: solids.bits() }, floor: solids.floor() };
}
// Solves the jobs on worker threads while the page builds something else.
// Without workers the same code runs here.
export function solveAll(jobs, relief) {
  const here = () => { const solids = new Solids(new Relief(...relief)); return jobs.map(job => solve(solids, job)); };
  const count = Math.min(lite ? 2 : 3, (navigator.hardwareConcurrency || 2) - 1); if (count < 1 || !window.Worker) return Promise.resolve().then(here);
  const order = jobs.map((_, i) => i), results = new Array(jobs.length), workers = [];
  return Promise.all(Array.from({ length: count }, (_, k) => new Promise((done, fail) => {
    const worker = new Worker(new URL('./solids-worker.js?v=20261225-a', import.meta.url), { type: 'module' }); workers.push(worker);
    worker.onerror = worker.onmessageerror = fail; worker.onmessage = e => { if (e.data.error) return fail(e.data.error); e.data.results.forEach(([i, r]) => { results[i] = r; }); done(); };
    worker.postMessage({ relief, jobs: order.filter(i => i % count === k).map(i => [i, jobs[i]]) });
  }))).then(() => results, error => { console.warn('Solving building walls on the main thread', error); return here(); }).finally(() => workers.forEach(w => w.terminate()));
}
