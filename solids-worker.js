import { loadNative, Relief, Solids, solve } from './native.js?v=20261225-d';

onmessage = async ({ data }) => {
  try {
    await loadNative(); const solids = new Solids(new Relief(...data.relief));
    const results = data.jobs.map(([i, job]) => [i, solve(solids, job)]);
    postMessage({ results }, results.flatMap(([, r]) => [r.mask.bits.buffer, r.floor.buffer]));
  } catch (error) { postMessage({ error: String(error) }); }
};
