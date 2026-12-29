// The campus drawn flat: relief, land, ways and buildings from the same map data as the 3D world.
export const AREA = { x0: -1000, z0: -1500, x1: 1000, z1: 1500 };
const LAND = { water: '#a9cfd9', forest: '#c9dabd', wood: '#c9dabd', scrub: '#d0dfc2', grass: '#d6e4c8', park: '#d3e2c5', garden: '#d3e2c5', pitch: '#bcd8a6', track: '#dcb8a0', stadium: '#d9e2cf', parking: '#dcdcd6', residential: '#e8e7e2', industrial: '#e3e2de', construction: '#e6e0d4', rock: '#d6d3cb', sand: '#e6dcc2' };
const ORDER = ['residential', 'industrial', 'construction', 'forest', 'wood', 'scrub', 'park', 'garden', 'grass', 'rock', 'sand', 'parking', 'stadium', 'track', 'pitch', 'water'];
const WALK = new Set(['footway', 'path', 'steps', 'pedestrian', 'cycleway', 'track']);
const width = r => r.half ? r.half * 2 : { primary: 13, secondary: 10, primary_link: 7, secondary_link: 7, path: 1.8, steps: 3, footway: 2.8, pedestrian: 5, cycleway: 2.5 }[r.type] || 6;

export class Chart {
  constructor(world, land) {
    this.world = world; const ring = (path, pts) => { pts.forEach((p, i) => i ? path.lineTo(p[0], p[1]) : path.moveTo(p[0], p[1])); path.closePath(); };
    this.land = ORDER.map(type => { const list = land.filter(l => l.type === type); if (!list.length) return null; const path = new Path2D(); for (const l of list) ring(path, l.points); return { color: LAND[type], path }; }).filter(Boolean);
    const groups = new Map();
    for (const r of world.roads) { if (r.area || !r.points) continue; const w = Math.round(width(r) * 2) / 2, kind = r.type === 'steps' ? 'steps' : r.type === 'path' || r.type === 'track' ? 'trail' : WALK.has(r.type) ? 'walk' : 'road', k = kind + w; const g = groups.get(k) || groups.set(k, { kind, w, path: new Path2D() }).get(k); r.points.forEach((p, i) => i ? g.path.lineTo(p[0], p[1]) : g.path.moveTo(p[0], p[1])); }
    const rank = ['trail', 'walk', 'steps', 'road']; this.roads = [...groups.values()].sort((a, b) => rank.indexOf(a.kind) - rank.indexOf(b.kind) || a.w - b.w);
    this.buildings = new Path2D(); this.around = new Path2D(); for (const b of world.buildings) if (!b.parent) { const p = b.context ? this.around : this.buildings; ring(p, b.footprint); for (const h of b.holes || []) ring(p, h); }
    this.numbers = world.buildings.filter(b => b.number && !b.parent);
    this.row = 0; this.step = 20; this.cols = (AREA.x1 - AREA.x0) / this.step + 1; this.rows = (AREA.z1 - AREA.z0) / this.step + 1; this.high = new Float32Array(this.cols * this.rows);
  }
  // Heights are read a few rows at a time, then lit from the north-west. True once the picture is ready.
  shade(rows = 1) {
    if (this.relief) return true; const { cols, high, step } = this;
    for (; rows-- && this.row < this.rows; this.row++) for (let i = 0; i < cols; i++) high[this.row * cols + i] = this.world.heightAt(AREA.x0 + i * step, AREA.z0 + this.row * step);
    if (this.row < this.rows) return false;
    const c = document.createElement('canvas'); c.width = cols; c.height = this.rows; const g = c.getContext('2d'), img = g.createImageData(cols, this.rows);
    for (let j = 0; j < this.rows; j++) for (let i = 0; i < cols; i++) { const at = (a, b) => high[Math.max(0, Math.min(this.rows - 1, b)) * cols + Math.max(0, Math.min(cols - 1, a))], dx = (at(i + 1, j) - at(i - 1, j)) / (2 * step), dz = (at(i, j + 1) - at(i, j - 1)) / (2 * step), light = (dx + dz) * .7 / Math.sqrt(1 + dx * dx + dz * dz), o = (j * cols + i) * 4; const dark = light < 0; img.data[o] = img.data[o + 1] = img.data[o + 2] = dark ? 40 : 255; if (dark) img.data[o + 1] = 56; img.data[o + 3] = Math.min(105, Math.abs(light) * 260) * Math.min(1, i / 12, j / 12, (cols - 1 - i) / 12, (this.rows - 1 - j) / 12); }
    g.putImageData(img, 0, 0); this.relief = c; return true;
  }
  // The context is already set to world metres; `scale` is pixels per metre.
  draw(g, scale) {
    g.fillStyle = '#e4e9dd'; g.fillRect(AREA.x0 - 3000, AREA.z0 - 3000, 8000, 9000);
    for (const l of this.land) { g.fillStyle = l.color; g.fill(l.path); }
    if (this.relief) { g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'; const s = this.step; g.drawImage(this.relief, AREA.x0 - s / 2, AREA.z0 - s / 2, this.cols * s, this.rows * s); }
    g.lineCap = g.lineJoin = 'round';
    for (const r of this.roads) if (r.kind === 'road') { g.strokeStyle = 'rgb(88 98 84/.28)'; g.lineWidth = r.w + 2 / scale; g.stroke(r.path); }
    for (const r of this.roads) { if (r.kind === 'trail' && scale < .35) continue; g.strokeStyle = r.kind === 'road' ? '#ffffff' : r.kind === 'trail' ? '#c9b99a' : r.kind === 'steps' ? '#d9c3a2' : '#f6f2e8'; g.lineWidth = Math.max(r.w, (r.kind === 'road' ? 1.6 : .8) / scale); if (r.kind === 'steps') g.setLineDash([1.6, 1]); if (r.kind === 'steps') g.lineCap = 'butt'; g.stroke(r.path); g.setLineDash([]); g.lineCap = 'round'; }
    g.fillStyle = '#cdd1cb'; g.fill(this.around, 'evenodd');
    g.save(); g.translate(1.6, 2.2); g.fillStyle = 'rgb(40 52 38/.2)'; g.fill(this.buildings, 'evenodd'); g.restore();
    g.fillStyle = '#8f9a94'; g.fill(this.buildings, 'evenodd'); g.strokeStyle = '#737e78'; g.lineWidth = .9 / scale; g.stroke(this.buildings);
  }
}
export function trace(g, line, from = 0) {
  g.beginPath(); let begun = false; line.points.forEach((p, i) => { if (line.at[i] < from) return; if (!begun) { const q = line.point(from, {}); g.moveTo(q.x, q.z); begun = true; } g.lineTo(p[0], p[1]); });
}
