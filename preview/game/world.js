// What features may ask about the campus, without knowing how it is built.
export function createWorld(viewer) {
  const walker = viewer.walker, site = viewer.site; let places;
  return {
    heightAt: (x, z, y) => walker.ground(x, z, y),
    collides: (x, z, radius = .3, y = walker.ground(x, z)) => !walker.world.terrain.inFine(x, z, 2) || !!walker.hitsWall(x, z, radius + .1, y) || walker.stuck(x, z, radius),
    inside: (x, z) => walker.world.terrain.inFine(x, z, 12),
    roads: site.roads, buildings: site.buildings, land: site.land,
    get places() { return places ||= findPlaces(viewer); },
    get time() { return viewer.mood; },
  };
}
const LANDMARKS = { 공대폭포: '공대폭포', 자하연: '자하연' };
function findPlaces(viewer) {
  const walker = viewer.walker, site = viewer.site, list = [], g = viewer.props.gateAt;
  const add = (id, name, kind, x, z, heading, building) => { if (!walker.world.terrain.inFine(x, z, 14)) return; [x, z] = walker.clear(x, z); list.push({ id, name, kind, x, z, heading, building }); };
  const [sx, sz, yaw] = viewer.gateFront(); add('gate', '정문', 'gate', sx, sz, yaw + Math.PI);
  for (const [b, d] of viewer.doors) if (d && !b.context && (b.number || b.name !== '이름 미등록 건물')) add(`building-${b.id}`, b.number ? `${b.number}동 ${b.name}` : b.name, 'building', d.x + d.nx * 4, d.z + d.nz * 4, Math.atan2(d.nx, d.nz), b);
  site.land.filter(l => l.type === 'water' && LANDMARKS[l.name]).forEach(l => { const n = l.points.length, cx = l.points.reduce((s, p) => s + p[0], 0) / n, cz = l.points.reduce((s, p) => s + p[1], 0) / n; add(`water-${l.name}`, LANDMARKS[l.name], 'landmark', cx, cz, 0); });
  (site.features.bus_stop || []).forEach((p, i) => add(`bus-${i}`, (p[2] || '버스 정류장').replaceAll('.', ' · '), 'bus', p[0], p[1], 0));
  return list;
}
