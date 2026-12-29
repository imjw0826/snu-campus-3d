// Build a directed graph from the host street polylines. All distances are metres.
const clamp = (x) => Math.max(0, Math.min(1, x));
export function streets(roads) {
  const nodes = new Map(),
    edges = [],
    cells = new Map();
  function node([x, z]) {
    const key = Math.round(x * 10) + ',' + Math.round(z * 10);
    if (!nodes.has(key)) nodes.set(key, { x, z, out: [] });
    return nodes.get(key);
  }
  for (const r of roads) {
    if (
      r.area ||
      r.tunnel ||
      r.service === 'parking_aisle' ||
      /^(steps|footway|path|pedestrian|cycleway|trunk|motorway|track)/.test(r.type)
    )
      continue;
    const half = r.half ?? Math.max(3, (r.lanes || 0) * 1.6);
    const one = r.oneway && r.oneway !== 'no';
    for (let i = 1; i < r.points.length; i++) {
      const a = node(r.points[i - 1]),
        b = node(r.points[i]);
      if (a === b) continue;
      const dx = b.x - a.x,
        dz = b.z - a.z,
        len = Math.hypot(dx, dz);
      const edge = { a, b, dx, dz, len, half, yaw: Math.atan2(dx, dz), offset: one ? 0 : half * 0.48 };
      edges.push(edge);
      if (r.oneway !== '-1') a.out.push(edge);
      if (!one || r.oneway === '-1')
        b.out.push({ ...edge, a: b, b: a, dx: -dx, dz: -dz, yaw: edge.yaw + Math.PI });
      for (let j = 0; j <= Math.ceil(len / 10); j++) {
        const t = clamp((j * 10) / len),
          k = cell(a.x + t * dx, a.z + t * dz);
        if (!cells.has(k)) cells.set(k, new Set());
        cells.get(k).add(edge);
      }
    }
  }
  function cell(x, z) {
    return Math.floor(x / 24) * 4096 + Math.floor(z / 24);
  }
  function nearest(x, z, all = false, output = {}) {
    let best = Infinity,
      hit;
    function test(e) {
      const t = clamp(((x - e.a.x) * e.dx + (z - e.a.z) * e.dz) / (e.len * e.len));
      const px = e.a.x + t * e.dx,
        pz = e.a.z + t * e.dz,
        d = Math.hypot(x - px, z - pz);
      if (d < best) {
        best = d;
        hit = output;
        hit.x = px;
        hit.z = pz;
        hit.d = d;
        hit.e = e;
      }
    }
    if (all) edges.forEach(test);
    else
      for (let i = -1; i <= 1; i++)
        for (let j = -1; j <= 1; j++) cells.get(cell(x, z) + i * 4096 + j)?.forEach(test);
    return hit;
  }

  // Join landmarks on the campus ring. Prefer wider roads at forks.
  function path(start, end) {
    const open = new Set([start]),
      dist = new Map([[start, 0]]),
      prev = new Map();
    while (open.size) {
      let u;
      for (const v of open) if (!u || dist.get(v) < dist.get(u)) u = v;
      if (u === end) {
        const list = [];
        while (u !== start) {
          const e = prev.get(u);
          list.push(e);
          u = e.a;
        }
        return list.reverse();
      }
      open.delete(u);
      for (const e of u.out) {
        const cost = dist.get(u) + e.len * (e.half < 2.8 ? 3 : 1);
        if (cost >= (dist.get(e.b) ?? Infinity)) continue;
        dist.set(e.b, cost);
        prev.set(e.b, e);
        open.add(e.b);
      }
    }
  }
  function loop(origin) {
    const stops = [];
    for (const [x, z] of [
      [-530, -841],
      [-487, -37],
      [-377, 458],
      [-99, 513],
      [178, -337],
      [8, -416],
      [64, -792],
    ]) {
      const edge = nearest(x, z, true)?.e;
      const n =
        edge && [edge.a, edge.b].sort((a, b) => Math.hypot(x - a.x, z - a.z) - Math.hypot(x - b.x, z - b.z))[0];
      if (n && !stops.includes(n) && (!stops.length || (path(stops[0], n) && path(n, stops[0])))) stops.push(n);
    }
    if (stops.length < 2 || !stops.some((n) => Math.hypot(n.x + 530, n.z + 841) < 50)) {
      const e = nearest(origin.x, origin.z, true)?.e;
      if (!e || !path(e.b, e.a)) return;
      stops.splice(0, stops.length, e.a, e.b);
    }
    const legs = stops.flatMap((n, i) => path(n, stops[(i + 1) % stops.length]));
    let length = 0,
      spawn = 0,
      best = Infinity;
    const starts = legs.map((e) => {
      const s = length;
      length += e.len;
      const d = Math.hypot(origin.x - e.a.x, origin.z - e.a.z);
      if (d < best) {
        best = d;
        spawn = s;
      }
      return s;
    });
    const a = {},
      b = {},
      c = {};
    function sample(s, out) {
      s = ((s % length) + length) % length;
      let i = 0,
        hi = legs.length;
      while (hi - i > 1) {
        const m = (i + hi) >> 1;
        if (starts[m] <= s) i = m;
        else hi = m;
      }
      const e = legs[i],
        t = (s - starts[i]) / e.len;
      out.x = e.a.x + e.dx * t;
      out.z = e.a.z + e.dz * t;
      out.offset = e.offset;
    }
    function pose(s, out = {}) {
      sample(s - 3, a);
      sample(s + 3, b);
      sample(s, c);
      const yaw = Math.atan2(b.x - a.x, b.z - a.z),
        o = (a.offset + b.offset + 2 * c.offset) / 4;
      out.x = (a.x + b.x + 2 * c.x) / 4 - Math.cos(yaw) * o;
      out.z = (a.z + b.z + 2 * c.z) / 4 + Math.sin(yaw) * o;
      out.yaw = yaw;
      return out;
    }
    return { pose, length, spawn };
  }
  return { nearest, loop };
}
