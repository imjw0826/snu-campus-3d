import * as THREE from 'three';

// Small tools the map, mission and animal features share. No feature imports another one.
export const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
export const escapeHtml = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
export const icon = (d, cls = '') => `<svg class="${cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
export function node(html) { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; }
// A stylesheet that lives next to the feature using it.
export function stylesheet(url) {
  const href = String(url); let link = [...document.querySelectorAll('link[data-feature]')].find(l => l.href === href);
  if (!link) { link = document.createElement('link'); link.rel = 'stylesheet'; link.href = href; link.dataset.feature = ''; document.head.append(link); }
  return link;
}
// Progress stays in this browser. A damaged or missing record starts afresh.
export function store(name, blank) {
  const key = 'gwanak:' + name; let data = blank;
  try { const saved = JSON.parse(localStorage.getItem(key)); if (saved && typeof saved === 'object') data = { ...blank, ...saved }; } catch { /* private mode or damaged */ }
  return { data, save() { try { localStorage.setItem(key, JSON.stringify(data)); } catch { /* private mode or full */ } } };
}
export function metres(d) { return d < 1000 ? `${Math.max(0, Math.round(d / 5) * 5)} m` : `${(d / 1000).toFixed(1)} km`; }
export function clock(s) { s = Math.max(0, Math.ceil(s)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; }
export function josa(word, withFinal, without) { const c = String(word).trim().charCodeAt(String(word).trim().length - 1); return word + (c >= 0xac00 && c <= 0xd7a3 && (c - 0xac00) % 28 ? withFinal : without); }
export function insideRing(x, z, ring) { let r = false; for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) { const [ax, az] = ring[i], [bx, bz] = ring[j]; if ((az > z) !== (bz > z) && x < (bx - ax) * (z - az) / (bz - az) + ax) r = !r; } return r; }

// Where to stand for a building number or a fixed point: its door when the world knows one.
export function standAt(world, at) {
  if (Array.isArray(at)) return freeSpot(world, at[0], at[1]);
  const b = world.buildings.find(b => b.number === at && !b.parent) || world.buildings.find(b => b.number === at); if (!b) return null;
  const mine = v => v === b || v === b.id || v === b.number || v?.id === b.id;
  const door = world.places?.find(p => p.building !== undefined && mine(p.building));
  return door ? { ...(world.collides(door.x, door.z, .5) ? freeSpot(world, door.x, door.z) : { x: door.x, z: door.z }), building: b } : { ...freeSpot(world, b.center[0], b.center[1], b), building: b };
}
// The nearest open ground around a point, outside every building.
export function freeSpot(world, x, z, skip = null) {
  const open = (a, b) => (world.inside?.(a, b) ?? true) && !world.collides(a, b, .5) && !world.buildings.some(q => Math.abs(q.center[0] - a) < 140 && Math.abs(q.center[1] - b) < 140 && insideRing(a, b, q.footprint));
  if (!skip && open(x, z)) return { x, z };
  for (let r = 2; r < 90; r += 2) for (let a = 0, n = Math.max(8, r); a < n; a++) { const px = x + Math.cos(a / n * 6.283) * r, pz = z + Math.sin(a / n * 6.283) * r; if (open(px, pz)) return { x: px, z: pz }; }
  return { x, z };
}

// A soft column of light with a ring on the ground: "go here".
let fade;
function fadeTexture() {
  if (fade) return fade; const c = document.createElement('canvas'); c.width = 4; c.height = 64; const g = c.getContext('2d'), l = g.createLinearGradient(0, 0, 0, 64);
  l.addColorStop(0, '#000'); l.addColorStop(.55, '#2a2a2a'); l.addColorStop(1, '#c8c8c8'); g.fillStyle = l; g.fillRect(0, 0, 4, 64); return fade = new THREE.CanvasTexture(c);
}
export class Beacon {
  constructor(color = '#80d36c', { height = 34, radius = 1.5 } = {}) {
    this.group = new THREE.Group(); this.group.visible = false; const base = { color, transparent: true, depthWrite: false, toneMapped: false, fog: false, side: THREE.DoubleSide };
    this.column = new THREE.Mesh(new THREE.CylinderGeometry(radius * .8, radius * .8, height, 24, 1, true).translate(0, height / 2, 0), new THREE.MeshBasicMaterial({ ...base, alphaMap: fadeTexture(), opacity: .55 }));
    this.ring = new THREE.Mesh(new THREE.RingGeometry(radius * .86, radius, 40).rotateX(-Math.PI / 2).translate(0, .12, 0), new THREE.MeshBasicMaterial({ ...base, opacity: .95 }));
    this.pulse = new THREE.Mesh(new THREE.RingGeometry(radius * .93, radius, 40).rotateX(-Math.PI / 2).translate(0, .1, 0), new THREE.MeshBasicMaterial({ ...base, opacity: .5 }));
    this.group.add(this.column, this.ring, this.pulse); for (const m of this.group.children) { m.renderOrder = 6; m.castShadow = m.receiveShadow = false; } this.t = 0;
  }
  put(world, x, z) { this.group.position.set(x, world.heightAt(x, z), z); this.group.visible = true; }
  hide() { this.group.visible = false; }
  // The column thins out for an eye close to it, so it never fills the screen.
  update(dt, eye) { if (!this.group.visible) return; if (eye) { const p = this.group.position, k = Math.max(0, Math.min(1, (Math.hypot(eye.x - p.x, eye.z - p.z) - 5) / 12)); this.column.material.opacity = .55 * k; this.column.visible = k > .02; } this.t = (this.t + dt / 1.8) % 1; const s = 1 + this.t * .9; this.pulse.scale.set(s, 1, s); this.pulse.material.opacity = .5 * (1 - this.t); }
  dispose() { this.group.removeFromParent(); for (const m of this.group.children) { m.geometry.dispose(); m.material.dispose(); } }
}

// Short synthesised sounds; nothing is downloaded. `gwanak:sound` set to "off" keeps them quiet.
let audio;
export function sound(notes, { type = 'sine', gain = .07 } = {}) {
  try {
    if (localStorage.getItem('gwanak:sound') === 'off') return; audio ||= new (window.AudioContext || window.webkitAudioContext)(); if (audio.state === 'suspended') audio.resume().catch(() => {});
    for (const [at, from, to, length, loud = 1] of notes) { const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime + at; o.type = type; o.frequency.setValueAtTime(from, t); o.frequency.exponentialRampToValueAtTime(Math.max(20, to), t + length); g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(gain * loud, t + Math.min(.03, length / 3)); g.gain.exponentialRampToValueAtTime(.0001, t + length); o.connect(g).connect(audio.destination); o.start(t); o.stop(t + length + .02); }
  } catch { /* no audio here */ }
}
