import { inside, ringDistance } from './mesh-kit.js?v=20261225-c';
import { isWalk, roadWidth } from './ground.js?v=20261225-c';

import { lite } from './device.js?v=20261225-c';

const SCALE = lite ? 1 : 1.6, X0 = -800, Z0 = -1400, W = 1600, H = 2800;
// Overlay for on-foot mode: where am I, a round map, key hints and touch controls.
export class WalkHud {
  constructor(root, viewer, data, onExit) {
    this.root = root; this.viewer = viewer; this.data = data;
    this.touch = matchMedia('(pointer: coarse)').matches;
    const icon = d => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
    root.innerHTML = `<div class="walk-place" aria-live="polite"><strong></strong><span></span></div>
<div class="walk-tools"><div class="walk-times" role="group" aria-label="시간대">
<button type="button" data-time="day" aria-pressed="true">${icon('M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9ZM12 2.5v2M12 19.5v2M4.2 4.2l1.5 1.5M18.3 18.3l1.5 1.5M2.5 12h2M19.5 12h2M4.2 19.8l1.5-1.5M18.3 5.7l1.5-1.5')}<span>낮</span></button>
<button type="button" data-time="sunset" aria-pressed="false">${icon('M3 18h18M6 21.5h12M7 18a5 5 0 0 1 10 0M12 7v3M5 10.5l1.6 1.6M19 10.5l-1.6 1.6')}<span>노을</span></button>
<button type="button" data-time="night" aria-pressed="false">${icon('M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z')}<span>밤</span></button></div>
<button class="walk-round" data-act="photo" type="button" aria-label="지금 장면을 사진으로 저장" title="사진 저장">${icon('M4 8h3l1.6-2.5h6.8L17 8h3v11H4zM12 10.2a3.2 3.2 0 1 0 0 6.4 3.2 3.2 0 0 0 0-6.4Z')}</button>
<button class="walk-pill" data-act="exit" type="button">지도${this.touch ? '' : '<kbd>Esc</kbd>'}</button></div>
<div class="walk-map"><canvas width="360" height="360" aria-label="현재 위치 지도"></canvas><b>N</b></div>
${this.touch ? '<div class="walk-stick" aria-label="이동"><i></i></div><button class="walk-jump" type="button">점프</button>' : `<div class="walk-keys"><span><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd>이동</span><span>드래그 둘러보기</span><span><kbd>Shift</kbd>달리기</span><span><kbd>Space</kbd>점프</span><span><kbd>V</kbd>1인칭</span></div>`}`;
    for (const el of root.querySelectorAll('[data-time]')) el.onclick = () => this.setTime(el.dataset.time);
    root.querySelector('[data-act=photo]').onclick = () => viewer.snapshot(blob => { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `서울대_${this.title.textContent || '관악캠퍼스'}.jpg`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); });
    this.title = root.querySelector('.walk-place strong'); this.sub = root.querySelector('.walk-place span');
    this.canvas = root.querySelector('canvas'); this.north = root.querySelector('.walk-map b');
    root.querySelector('[data-act=exit]').onclick = onExit; this.base = this.drawBase(); if (this.touch) this.bindTouch();
  }
  drawBase() {
    const c = document.createElement('canvas'); c.width = W * SCALE; c.height = H * SCALE;
    const g = c.getContext('2d'); g.scale(SCALE, SCALE); g.translate(-X0, -Z0);
    g.fillStyle = '#dfe6d8'; g.fillRect(X0, Z0, W, H);
    const path = (p, close) => { g.beginPath(); p.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); if (close) g.closePath(); };
    for (const l of this.data.land) { g.fillStyle = l.type === 'water' ? '#9cc3c9' : l.type === 'pitch' ? '#b9d3a4' : /wood|forest/.test(l.type) ? '#c6d8ba' : '#d3e0c6'; path(l.points, true); g.fill(); }
    g.lineCap = g.lineJoin = 'round';
    for (const walk of [true, false]) for (const r of this.data.roads) { if (isWalk(r.type) !== walk) continue; g.strokeStyle = r.type === 'steps' ? '#c3a98a' : walk ? '#f4efe4' : '#ffffff'; g.lineWidth = roadWidth(r); path(r.points); g.stroke(); }
    for (const b of this.data.buildings) { g.fillStyle = '#aeb6b1'; path(b.footprint, true); g.fill(); }
    g.fillStyle = '#3a423b'; g.font = '600 9px system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    for (const b of this.data.buildings) if (b.number) g.fillText(b.number, b.center[0], b.center[1]);
    return c;
  }
  bindTouch() {
    const stick = this.root.querySelector('.walk-stick'), knob = stick.firstElementChild, w = this.viewer.walker; let id = null;
    const move = e => { const r = stick.getBoundingClientRect(); let x = (e.clientX - r.left - r.width / 2) / (r.width / 2), y = (e.clientY - r.top - r.height / 2) / (r.height / 2); const m = Math.max(1, Math.hypot(x, y)); w.touchRun = true; w.move = [x / m, y / m]; knob.style.transform = `translate(${x / m * 34}px,${y / m * 34}px)`; };
    stick.addEventListener('pointerdown', e => { id = e.pointerId; stick.setPointerCapture(id); move(e); });
    stick.addEventListener('pointermove', e => { if (e.pointerId === id) move(e); });
    for (const t of ['pointerup', 'pointercancel']) stick.addEventListener(t, () => { id = null; w.move = [0, 0]; knob.style.transform = ''; });
    this.root.querySelector('.walk-jump').addEventListener('pointerdown', () => w.jump());
  }
  setTime(time) { for (const el of this.root.querySelectorAll('[data-time]')) el.setAttribute('aria-pressed', el.dataset.time === time); this.viewer.setTime(time); }
  // The key hints step aside once the visitor has had time to read them.
  show() { this.root.hidden = false; this.tick = 0; const k = this.root.querySelector('.walk-keys'); if (k) { k.classList.remove('is-read'); clearTimeout(this.hint); this.hint = setTimeout(() => k.classList.add('is-read'), 12000); } }
  hide() { this.root.hidden = true; }
  update(w) {
    if (this.tick++ % 3) return;
    const { x, z } = w.pos, g = this.canvas.getContext('2d'), S = 360, zoom = 1.25;
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, S, S); g.fillStyle = '#dfe6d8'; g.fillRect(0, 0, S, S);
    g.translate(S / 2, S / 2); g.rotate(w.yaw); g.scale(zoom, zoom); g.drawImage(this.base, -(x - X0) * SCALE, -(z - Z0) * SCALE);
    g.setTransform(1, 0, 0, 1, S / 2, S / 2); g.rotate(w.yaw - w.heading + Math.PI); g.fillStyle = '#1f6fd0'; g.strokeStyle = '#fff'; g.lineWidth = 5;
    g.beginPath(); g.moveTo(0, -17); g.lineTo(12, 13); g.lineTo(0, 6); g.lineTo(-12, 13); g.closePath(); g.stroke(); g.fill();
    this.north.style.transform = `translate(-50%,-50%) translate(${square(Math.sin(w.yaw) * -1, -Math.cos(w.yaw))})`;
    const far = !this.at || Math.hypot(this.at.x - x, this.at.z - z) > 8; if (this.tick % 12 !== 1 && !far) return; this.at = { x, z };
    let best = null, near = 45;
    for (const b of this.data.buildings) { if (!b.ring) continue; if (Math.abs(b.center[0] - x) > 140 || Math.abs(b.center[1] - z) > 140) continue; const d = inside(x, z, b.ring) ? 0 : ringDistance(x, z, b.ring); if (d < near) { near = d; best = b; } }
    const road = this.data.roads.find(r => r.name && !/둘레길/.test(r.name) && r.points.some((p, i) => i && segment(x, z, r.points[i - 1], p) < 14));
    const title = best ? (best.number ? `${best.number}동 ${best.name.replace(/^관악 \S+동/, '').replace(/[\[\]]/g, '')}` : best.name) : road?.name || '관악캠퍼스';
    if (this.title.textContent !== title) this.title.textContent = title;
    const sub = `해발 약 ${Math.round(w.pos.y)} m`; if (this.sub.textContent !== sub) this.sub.textContent = sub;
  }
}
function segment(x, z, a, b) { const dx = b[0] - a[0], dz = b[1] - a[1], l = dx * dx + dz * dz || 1, t = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / l)); return Math.hypot(x - a[0] - dx * t, z - a[1] - dz * t); }
// The N mark slides along the edge of the square map.
function square(x, y) { const m = 41 / Math.max(Math.abs(x), Math.abs(y), .01); return `${(x * m).toFixed(1)}cqw,${(y * m).toFixed(1)}cqw`; }
