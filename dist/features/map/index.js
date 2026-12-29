import * as THREE from 'three';
import { Beacon, clock, escapeHtml, icon, insideRing, metres, node, reduced, standAt, store, stylesheet, sound } from '../shared/kit.js?v=20261229-a';
import { AREA, Chart, trace } from './draw.js?v=20261229-a';
import { Line, RouteGraph } from './route.js?v=20261229-a';
import { KINDS, SPOTS } from './spots.js?v=20261229-a';

// Minimap, full map with search and guidance, and the collection of visited places.
//
// Asked for by events, so other features never import this one:
//   route:request { x, z, name, radius?, quiet? }   route:cancel   (answers: route:set, route:clear, route:arrive)
//   map:mark { id, x, z, kind, label }              map:unmark { id }
//   codex:entry { section, id, name, note, count, icon }   (sent again whenever codex:ask is heard)
const ACCENT = '#3f9a2c', LINE = '#80d36c', WALK_PACE = 3.2;
const ARROW = 'M12 3 19 20l-7-4-7 4Z', TARGET = 'M12 4v3m0 10v3M4 12h3m10 0h3M12 8.5a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7Z';
const MARKS = { mission: '#e8912d', goal: '#e8912d', item: '#e8912d', animal: '#5b7f95', vehicle: '#4b5a55' };

export async function createMap(ctx) {
  const { world, player, hud, events, scene, input } = ctx, lite = !!ctx.lite, off = [];
  stylesheet(new URL('./map.css?v=20261229-a', import.meta.url));
  const land = world.land || (await import('../../data/map-data.js?v=20261229-a')).campus.land;
  const chart = new Chart(world, land), saved = store('places', { seen: {} }), marks = new Map(), codex = new Map();
  const spots = SPOTS.map(s => { const p = standAt(world, s.at); return p && { ...s, x: p.x, z: p.z, building: p.building }; }).filter(Boolean);
  let graph = null, route = null, along = 0, stray = 0, wait = 0, look = 0, mini = 0, tick = 0, open = null; const eye = new THREE.Vector3();

  /* ---- guidance: a line of chevrons on the ground and a light where it ends ---- */
  const group = new THREE.Group(); group.name = 'map-guidance'; scene.add(group);
  const COUNT = lite ? 16 : 26, GAP = 2.8, chevrons = new THREE.InstancedMesh(chevron(), new THREE.MeshBasicMaterial({ color: LINE, transparent: true, opacity: .92, depthWrite: false, toneMapped: false, fog: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 }), COUNT);
  chevrons.count = 0; chevrons.frustumCulled = false; chevrons.renderOrder = 5; const beacon = new Beacon(LINE); group.add(chevrons, beacon.group);
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'YXZ'), P = new THREE.Vector3(), S = new THREE.Vector3(), at = {}, heights = new Map();
  const riding = () => player.mode === 'ride';
  function plan() { graph ||= new RouteGraph(world.roads, world); const p = player.position; route.line = new Line(riding() ? graph.find(p.x, p.z, route.x, route.z, true) : graph.walk(world, p.x, p.z, route.x, route.z)); route.riding = riding(); if (!route.riding) { const [x, z] = route.line.points.at(-1); if (Math.hypot(x - route.x, z - route.z) > 3) { Object.assign(route, { x, z, name: `${route.name} 근처` }); beacon.put(world, x, z); } } along = stray = 0; heights.clear(); }
  function guide(goal) {
    route = { name: '고른 위치', radius: 9, ...goal }; plan(); beacon.put(world, route.x, route.z); events.emit('route:set', { x: route.x, z: route.z, name: route.name, length: route.line.length }); open?.refresh();
  }
  function stop(silent) { if (!route) return; route = null; chevrons.count = 0; beacon.hide(); if (!silent) events.emit('route:clear', {}); open?.refresh(); }
  function follow(dt) {
    beacon.update(dt, ctx.camera.position); if (!route) return; const p = player.position, d = Math.hypot(route.x - p.x, route.z - p.z);
    if (d < route.radius + (riding() ? 5 : 0)) { const done = route; stop(true); if (!done.quiet) { hud.toast(`${done.name}에 도착했습니다.`, { seconds: 3 }); sound([[0, 660, 660, .12], [.11, 880, 880, .2]]); } events.emit('route:arrive', { x: done.x, z: done.z, name: done.name }); return; }
    const on = route.line.project(p.x, p.z, along); along = on.s; wait -= dt;
    if (on.d > 22 || route.riding !== riding()) { stray += dt; if (stray > .8 && wait <= 0) { wait = 2.5; plan(); } } else stray = 0;
    look += dt; let n = 0; const first = Math.ceil((along + 2.2) / GAP), beat = reduced() ? 0 : look * 2.2;
    for (let i = 0; i < COUNT; i++) { const k = first + i, s = k * GAP; if (s > route.line.length - 1.5) break; route.line.point(s, at);
      let h = heights.get(k); if (!h) { const y = world.heightAt(at.x, at.z), y2 = world.heightAt(at.x + at.dx * .8, at.z + at.dz * .8), y1 = world.heightAt(at.x - at.dx * .8, at.z - at.dz * .8); heights.set(k, h = [Math.max(y, (y1 + y2) / 2) + .1, Math.max(-.7, Math.min(.7, Math.atan2(y1 - y2, 1.6)))]); }
      const near = Math.min(1, (s - along - 1.5) / 3), far = Math.min(1, (COUNT - i) / 6), wave = 1 + .16 * Math.max(0, Math.sin(i * .55 - beat * 2)), z = Math.max(.01, near * far * wave);
      E.set(h[1], Math.atan2(at.dx, at.dz), 0); M.compose(P.set(at.x, h[0], at.z), Q.setFromEuler(E), S.setScalar(z)); chevrons.setMatrixAt(n++, M); }
    chevrons.count = n; chevrons.instanceMatrix.needsUpdate = true; if (heights.size > 400) heights.clear();
  }

  /* ---- minimap ---- */
  const small = node(`<button type="button" class="gm-mini" aria-label="지도 열기"><canvas></canvas><b aria-hidden="true">N</b><span hidden></span></button>`), canvas = small.querySelector('canvas'), north = small.querySelector('b'), far = small.querySelector('span');
  hud.slot('map').append(small); small.onclick = () => hud.openMenu('map');
  const RATIO = Math.min(devicePixelRatio || 1, 2), tile = document.createElement('canvas'), SPAN = 700, DENSE = lite ? 1.25 : 1.6; tile.width = tile.height = SPAN * DENSE; let tileAt = null, zoom = .8;
  const size = () => { const r = small.getBoundingClientRect(); if (r.width && (canvas.width !== Math.round(r.width * RATIO) || canvas.height !== Math.round(r.height * RATIO))) { canvas.width = Math.round(r.width * RATIO); canvas.height = Math.round(r.height * RATIO); } }; const watch = new ResizeObserver(size); watch.observe(small);
  function paintTile(x, z) { tileAt = { x, z, relief: !!chart.relief }; const g = tile.getContext('2d'); g.setTransform(DENSE, 0, 0, DENSE, (SPAN / 2 - x) * DENSE, (SPAN / 2 - z) * DENSE); chart.draw(g, DENSE); }
  function drawMini() {
    if (!canvas.width) return; const { x, z } = player.position, g = canvas.getContext('2d'), w = canvas.width, h = canvas.height;
    if (!tileAt || Math.hypot(tileAt.x - x, tileAt.z - z) > 130 || chart.relief && !tileAt.relief) paintTile(x, z);
    zoom += ((riding() ? .55 : .8) - zoom) * .12; const k = zoom * RATIO; ctx.camera.getWorldDirection(eye); const turn = -Math.atan2(eye.x, -eye.z);
    g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = '#e4e9dd'; g.fillRect(0, 0, w, h); g.translate(w / 2, h / 2); g.rotate(turn); g.scale(k, k); g.translate(-x, -z); g.drawImage(tile, tileAt.x - SPAN / 2, tileAt.z - SPAN / 2, SPAN, SPAN);
    if (route) { g.lineCap = g.lineJoin = 'round'; trace(g, route.line, along); g.strokeStyle = '#fff'; g.lineWidth = 7.5 / zoom; g.stroke(); g.strokeStyle = ACCENT; g.lineWidth = 4.5 / zoom; g.stroke(); }
    g.setTransform(RATIO, 0, 0, RATIO, w / 2, h / 2); const c = Math.cos(turn), s = Math.sin(turn), hw = w / RATIO / 2 - 11, hh = h / RATIO / 2 - 11;
    const put = (mx, mz, edge) => { const dx = (mx - x) * zoom, dz = (mz - z) * zoom; let u = dx * c - dz * s, v = dx * s + dz * c; const q = Math.max(Math.abs(u) / hw, Math.abs(v) / hh); if (q > 1) { if (!edge) return null; u /= q; v /= q; } return [u, v]; };
    for (const p of spots) { const o = put(p.x, p.z); if (o) dot(g, o, 3.4, saved.data.seen[p.id] ? ACCENT : '#6f7a72', 1.6); }
    for (const m of marks.values()) { const o = put(m.x, m.z, m.kind === 'goal' || m.kind === 'item'); if (o) dot(g, o, m.kind === 'mission' || m.kind === 'goal' ? 5.5 : 4.2, MARKS[m.kind] || '#4b5a55', 2); }
    if (route) dot(g, put(route.x, route.z, true), 6, ACCENT, 2.4);
    g.save(); g.rotate(turn - player.heading + Math.PI); me(g, 1); g.restore();
    const nx = s, nz = -c, m = Math.max(Math.abs(nx) / hw, Math.abs(nz) / hh); north.style.transform = `translate(-50%,-50%) translate(${(nx / m).toFixed(1)}px,${(nz / m).toFixed(1)}px)`;
    const text = route ? metres(Math.max(0, route.line.length - along)) : ''; if (far.textContent !== text) { far.textContent = text; far.hidden = !text; }
  }

  /* ---- visited places ---- */
  function visit() {
    const p = player.position; for (const s of spots) { if (saved.data.seen[s.id]) continue; const d = Math.hypot(s.x - p.x, s.z - p.z); if (d > (s.r || 20) && !(s.building && d < 200 && insideRing(p.x, p.z, s.building.footprint))) continue;
      saved.data.seen[s.id] = Date.now(); saved.save(); const n = spots.filter(q => saved.data.seen[q.id]).length; hud.toast(`도감에 담았습니다: ${s.name} (${n}/${spots.length})`, { seconds: 4 }); events.emit('codex:found', { id: s.id, name: s.name, count: n, total: spots.length }); if (n === spots.length) hud.toast('관악의 장소를 모두 찾았습니다. 이제 길을 물어볼 사람은 당신입니다.', { seconds: 6 }); return; }
  }

  off.push(events.on('route:request', guide), events.on('route:cancel', () => stop()), events.on('map:mark', m => { marks.set(m.id, m); open?.redraw(); }), events.on('map:unmark', m => { marks.delete(m.id); open?.redraw(); }),
    events.on('codex:entry', e => { const list = codex.get(e.section) || codex.set(e.section, new Map()).get(e.section); list.set(e.id, e); }));
  const tabs = [hud.tab({ id: 'map', label: '지도', order: 1, render: el => fullMap(el) }), hud.tab({ id: 'codex', label: '도감', order: 3, render: el => album(el) })];
  events.emit('codex:ask', {}); events.emit('map:ask', {});

  /* ---- full map ---- */
  function fullMap(el) {
    const ui = node(`<div class="gm-map"><canvas tabindex="0" aria-label="캠퍼스 지도. 가고 싶은 곳을 누르면 길을 안내합니다."></canvas>
<div class="gm-find"><label>${icon('M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13Zm5 11.5L20 20')}<input type="search" placeholder="장소, 건물 번호, 강의실" aria-label="장소, 건물 번호 또는 강의실 찾기" autocomplete="off" spellcheck="false" enterkeyhint="go"></label><div class="gm-results" hidden></div></div>
<div class="gm-tools"><button type="button" data-do="in" aria-label="확대">${icon('M12 5v14M5 12h14')}</button><button type="button" data-do="out" aria-label="축소">${icon('M5 12h14')}</button><button type="button" data-do="me" aria-label="내 위치로">${icon(TARGET)}</button></div>
<div class="gm-card" aria-live="polite"></div><small class="gm-credit">© OpenStreetMap contributors</small></div>`);
    el.append(ui); const cv = ui.querySelector('canvas'), card = ui.querySelector('.gm-card'), field = ui.querySelector('input'), results = ui.querySelector('.gm-results'), g = cv.getContext('2d');
    const view = { x: player.position.x, z: player.position.z, k: 1 }, fingers = new Map(); let raf = 0, live = true, moved = 0, pinch = null, chosen = null, glide = null;
    const redraw = () => { if (live && !raf) raf = requestAnimationFrame(paint); }, limit = () => { view.k = Math.max(Math.min(cv.clientWidth / 1900, cv.clientHeight / 2900, .4), Math.min(5, view.k)); view.x = Math.max(AREA.x0, Math.min(AREA.x1, view.x)); view.z = Math.max(AREA.z0, Math.min(AREA.z1, view.z)); };
    const toWorld = (px, py) => [view.x + (px - cv.clientWidth / 2) / view.k, view.z + (py - cv.clientHeight / 2) / view.k];
    function fit() { const w = cv.clientWidth, h = cv.clientHeight; if (!w || !h) return; const r = Math.min(devicePixelRatio || 1, 2); cv.width = w * r; cv.height = h * r; if (!cv.dataset.set) { cv.dataset.set = '1'; view.k = Math.max(.55, Math.min(w, h) / 900); if (route) frameRoute(false); } limit(); redraw(); }
    function frameRoute(smooth = true) { const p = route.line.points, xs = p.map(q => q[0]), zs = p.map(q => q[1]), a = Math.min(...xs), b = Math.max(...xs), c = Math.min(...zs), d = Math.max(...zs); go((a + b) / 2, (c + d) / 2, Math.min(2, cv.clientWidth / (b - a + 220), cv.clientHeight / (d - c + 320)), smooth); }
    function go(x, z, k = view.k, smooth = true) { if (!smooth || reduced()) { Object.assign(view, { x, z, k }); limit(); redraw(); return; } glide = { x0: view.x, z0: view.z, k0: view.k, x, z, k, t0: performance.now() }; redraw(); }
    function paint(now) {
      raf = 0; if (!live) return; if (glide) { const t = Math.min(1, (now - glide.t0) / 380), e = 1 - (1 - t) ** 3; view.x = glide.x0 + (glide.x - glide.x0) * e; view.z = glide.z0 + (glide.z - glide.z0) * e; view.k = glide.k0 * (glide.k / glide.k0) ** e; limit(); if (t === 1) glide = null; else redraw(); }
      if (!chart.shade(6)) redraw(); const r = cv.width / cv.clientWidth, w = cv.clientWidth, h = cv.clientHeight, k = view.k;
      g.setTransform(r * k, 0, 0, r * k, (w / 2 - view.x * k) * r, (h / 2 - view.z * k) * r); chart.draw(g, k);
      if (route) { const l = route.line; g.lineCap = g.lineJoin = 'round'; trace(g, l, along); g.strokeStyle = '#fff'; g.lineWidth = 9 / k; g.stroke(); g.strokeStyle = ACCENT; g.lineWidth = 5.5 / k; g.stroke(); }
      g.setTransform(r, 0, 0, r, 0, 0); const px = (x, z) => [(x - view.x) * k + w / 2, (z - view.z) * k + h / 2], on = o => o[0] > -30 && o[1] > -30 && o[0] < w + 30 && o[1] < h + 30; g.textAlign = 'center'; g.textBaseline = 'middle';
      const taken = [], free = (x, y, hw, hh) => { if (taken.some(t => Math.abs(t[0] - x) < t[2] + hw && Math.abs(t[1] - y) < t[3] + hh)) return false; taken.push([x, y, hw, hh]); return true; };
      const pin = (o, fill, path, ink = '#fff', big = 1) => { const q = 12 * big; g.beginPath(); g.arc(o[0], o[1], q, 0, 7); g.fillStyle = fill; g.shadowColor = 'rgb(20 30 18/.35)'; g.shadowBlur = 5 * r; g.shadowOffsetY = 1.5 * r; g.fill(); g.shadowColor = 'transparent'; g.lineWidth = 2; g.strokeStyle = '#fff'; g.stroke(); g.save(); g.translate(o[0] - 8 * big, o[1] - 8 * big); g.scale(big * 16 / 24, big * 16 / 24); g.lineWidth = 2; g.lineCap = g.lineJoin = 'round'; g.strokeStyle = ink; g.stroke(path); g.restore(); };
      const label = (text, x, y, font, color) => { g.font = font; g.lineWidth = 3.5; g.lineJoin = 'round'; g.strokeStyle = 'rgb(255 255 255/.92)'; g.strokeText(text, x, y); g.fillStyle = color; g.fillText(text, x, y); };
      const mine = px(player.position.x, player.position.z); taken.push([...mine, 13, 13]);
      for (const s of spots) { const o = px(s.x, s.z), pick = chosen?.id === s.id; if (!on(o) || !(free(o[0], o[1], 12, 12) || pick)) continue; const seen = saved.data.seen[s.id]; pin(o, pick ? '#1f2a21' : seen ? ACCENT : '#fff', path(KINDS[s.kind][1]), pick || seen ? '#fff' : '#4d584f', pick ? 1.25 : 1); s.pinned = true; }
      for (const s of spots) { const o = px(s.x, s.z); if (!on(o) || k < .5 && chosen?.id !== s.id) continue; g.font = '600 12px Pretendard,system-ui,sans-serif'; if (free(o[0], o[1] + 22, g.measureText(s.name).width / 2 + 3, 7)) label(s.name, o[0], o[1] + 22, '600 12px Pretendard,system-ui,sans-serif', '#242b25'); }
      if (k > .95) for (const b of chart.numbers) { const o = px(...b.center); if (on(o) && free(o[0], o[1], b.number.length * 3.6 + 2, 6)) label(b.number, o[0], o[1], '600 11px Pretendard,system-ui,sans-serif', '#4b554d'); }
      for (const m of marks.values()) { const o = px(m.x, m.z); if (!on(o)) continue; dot(g, o, m.kind === 'animal' ? 6 : 8, MARKS[m.kind] || '#4b5a55', 2.5); if (m.label && k > .5) label(m.label, o[0], o[1] - 17, '600 12px Pretendard,system-ui,sans-serif', '#5a3a10'); }
      if (route) { const o = px(route.x, route.z); dot(g, o, 9, ACCENT, 3); }
      g.save(); g.translate(...mine); g.rotate(Math.PI - player.heading); me(g, 1.35); g.restore();
    }
    function show(goal) {
      chosen = goal; const l = route?.line, left = l ? Math.max(0, l.length - along) : 0;
      if (!route) { card.innerHTML = `<p class="gm-tip">가고 싶은 곳을 누르면 길을 안내합니다.</p>`; redraw(); return; }
      const spot = goal?.note ? goal : spots.find(s => Math.hypot(s.x - route.x, s.z - route.z) < 1), mins = left / WALK_PACE;
      card.innerHTML = `<div class="gm-goal"><strong>${escapeHtml(route.name)}</strong><span>${metres(left)} · ${riding() ? '탈것으로 약 ' + clock(left / 9) : '빠른 걸음으로 약 ' + clock(mins)}</span>${spot?.note ? `<p>${escapeHtml(spot.note)}</p>` : ''}<div><button type="button" class="gm-go">출발</button><button type="button" class="gm-stop">안내 끄기</button></div></div>`;
      card.querySelector('.gm-go').onclick = () => hud.closeMenu(); card.querySelector('.gm-stop').onclick = () => { chosen = null; stop(); }; redraw();
    }
    const choose = goal => { chosen = goal; guide({ x: goal.x, z: goal.z, name: goal.name, radius: goal.r ? Math.min(14, goal.r) : 10 }); show(goal); frameRoute(); };
    function byBuilding(b, extra = '') { const p = standAt(world, b.number) || { x: b.center[0], z: b.center[1] }; const spot = spots.find(s => s.building === b); return spot && !extra ? spot : { x: p.x, z: p.z, name: (b.number ? `${b.number}동 ${plain(b.name)}` : plain(b.name)) + extra }; }
    function tap(px, py) {
      let best = null, near = 26; for (const s of spots) { const d = Math.hypot((s.x - view.x) * view.k + cv.clientWidth / 2 - px, (s.z - view.z) * view.k + cv.clientHeight / 2 - py); if (d < near) { near = d; best = s; } }
      for (const m of marks.values()) { const d = Math.hypot((m.x - view.x) * view.k + cv.clientWidth / 2 - px, (m.z - view.z) * view.k + cv.clientHeight / 2 - py); if (d < near) { near = d; best = { x: m.x, z: m.z, name: m.label || '표시한 곳' }; } }
      if (best) return choose(best); const [x, z] = toWorld(px, py), b = world.buildings.find(b => !b.parent && !b.context && Math.abs(b.center[0] - x) < 150 && Math.abs(b.center[1] - z) < 150 && insideRing(x, z, b.footprint)); if (b && b.name !== '이름 미등록 건물') return choose(byBuilding(b));
      graph ||= new RouteGraph(world.roads, world); const w = graph.nearest(x, z, 60); if (!w || world.inside && !world.inside(w.x, w.z)) { hud.toast('그곳까지 가는 길이 없습니다.', { seconds: 2 }); return; } choose({ x: w.d < 25 && !world.collides(x, z, .5) ? x : w.x, z: w.d < 25 && !world.collides(x, z, .5) ? z : w.z, name: '고른 위치' });
    }
    const spread = () => { const [a, b] = [...fingers.values()]; return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, d: Math.hypot(a.x - b.x, a.y - b.y) || 1 }; }, local = e => { const r = cv.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top }; };
    function zoomAt(f, px = cv.clientWidth / 2, py = cv.clientHeight / 2) { const a = toWorld(px, py); view.k *= f; limit(); const b = toWorld(px, py); view.x += a[0] - b[0]; view.z += a[1] - b[1]; limit(); redraw(); }
    cv.addEventListener('pointerdown', e => { cv.setPointerCapture(e.pointerId); glide = null; fingers.set(e.pointerId, local(e)); if (fingers.size === 1) moved = 0; else { moved = 99; pinch = spread(); } results.hidden = true; });
    cv.addEventListener('pointermove', e => { const f = fingers.get(e.pointerId); if (!f) return; const p = local(e); if (fingers.size === 1) { moved += Math.hypot(p.x - f.x, p.y - f.y); if (moved > 6) { view.x -= (p.x - f.x) / view.k; view.z -= (p.y - f.y) / view.k; limit(); redraw(); } } fingers.set(e.pointerId, p); if (fingers.size === 2) { const q = spread(); view.x -= (q.x - pinch.x) / view.k; view.z -= (q.y - pinch.y) / view.k; zoomAt(q.d / pinch.d, q.x, q.y); pinch = q; } });
    const lift = e => { const p = fingers.get(e.pointerId); fingers.delete(e.pointerId); if (p && e.type === 'pointerup' && moved <= 6 && !fingers.size) tap(p.x, p.y); }; for (const t of ['pointerup', 'pointercancel']) cv.addEventListener(t, lift);
    cv.addEventListener('wheel', e => { e.preventDefault(); const p = local(e); zoomAt(Math.exp(-Math.max(-120, Math.min(120, e.deltaY)) * .0028), p.x, p.y); }, { passive: false });
    cv.addEventListener('keydown', e => { const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; if (d) { e.preventDefault(); view.x += d[0] * 70 / view.k; view.z += d[1] * 70 / view.k; limit(); redraw(); } else if (e.key === '+' || e.key === '=') zoomAt(1.3); else if (e.key === '-') zoomAt(1 / 1.3); });
    ui.querySelector('.gm-tools').onclick = e => { const d = e.target.closest('button')?.dataset.do; if (d === 'in') zoomAt(1.5); else if (d === 'out') zoomAt(1 / 1.5); else if (d === 'me') go(player.position.x, player.position.z, Math.max(1.2, view.k)); };
    let found = []; field.addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter' && !e.isComposing && found[0]) { choose(found[0].goal()); results.hidden = true; field.blur(); } }); field.addEventListener('keyup', e => e.stopPropagation());
    field.oninput = () => { found = search(field.value).slice(0, 8); results.hidden = !field.value.trim(); results.innerHTML = found.length ? found.map((f, i) => `<button type="button" data-i="${i}"><b>${escapeHtml(f.tag)}</b><span>${escapeHtml(f.name)}</span></button>`).join('') : '<p>찾는 곳이 없습니다. 건물 번호나 이름으로 찾아보세요.</p>'; };
    results.onclick = e => { const i = e.target.closest('button')?.dataset.i; if (i !== undefined) { choose(found[i].goal()); results.hidden = true; } };
    function search(text) {
      const q = text.trim().toLowerCase().replace(/호$/, ''); if (!q) return []; const bare = q.replace(/\s/g, ''), out = [], room = /^(\d+(?:-\d)?)(?:동|\s|-)+(b?\d{3,4}[a-z]?)$/.exec(q), num = q.replace(/동$/, '');
      if (room) { const b = world.buildings.find(b => b.number === room[1]); if (b) { const f = room[2].replace(/^b/, '').slice(0, -2).replace(/\D/g, ''), floor = f ? `${room[2][0] === 'b' ? '지하 ' : ''}${f}층` : ''; out.push({ tag: b.number, name: `${plain(b.name)} ${room[2].toUpperCase()}호${floor ? ` (${floor} 짐작)` : ''}`, goal: () => byBuilding(b, ` ${room[2].toUpperCase()}호`) }); } }
      for (const b of world.buildings) if (b.number === num) out.push({ tag: b.number, name: plain(b.name), goal: () => byBuilding(b) });
      if (!/^\d+(-\d+)?$/.test(num)) for (const s of spots) if (s.name.replace(/\s/g, '').toLowerCase().includes(bare)) out.push({ tag: KINDS[s.kind][0], name: s.name, goal: () => s });
      for (const b of world.buildings) if (b.number && b.number !== num && (`${b.number}${b.name}`.replace(/\s/g, '').toLowerCase().includes(bare)) && !out.some(o => o.name === plain(b.name))) out.push({ tag: b.number, name: plain(b.name), goal: () => byBuilding(b) });
      return out;
    }
    const seen = new ResizeObserver(fit); seen.observe(cv); fit(); open = { redraw, refresh: () => show(chosen) }; show(null);
    return () => { live = false; cancelAnimationFrame(raf); seen.disconnect(); open = null; ui.remove(); };
  }

  /* ---- collection ---- */
  function album(el) {
    codex.clear(); events.emit('codex:ask', {}); const n = spots.filter(s => saved.data.seen[s.id]).length;
    const ui = node(`<div class="gm-album"><section><header><h3>장소</h3><span>${n} / ${spots.length}</span></header><div class="gm-grid">${spots.map(s => { const got = saved.data.seen[s.id]; return `<button type="button" class="gm-place${got ? ' is-seen' : ''}" data-id="${s.id}">${shape(s)}<span class="gm-kind">${escapeHtml(KINDS[s.kind][0])}</span><strong>${escapeHtml(s.name)}</strong><p>${got ? escapeHtml(s.note) : '아직 가 보지 않았습니다. 누르면 길을 안내합니다.'}</p></button>`; }).join('')}</div></section>${[...codex].map(([name, list]) => `<section><header><h3>${escapeHtml(name)}</h3><span>${[...list.values()].filter(e => e.count).length} / ${list.size}</span></header><div class="gm-grid">${[...list.values()].map(e => `<div class="gm-place${e.count ? ' is-seen' : ''}">${e.icon || ''}<span class="gm-kind">${e.count ? `${e.count}번 만남` : '아직 못 만남'}</span><strong>${escapeHtml(e.name)}</strong><p>${escapeHtml(e.count ? e.note : e.hint || '가까이 다가가 인사해 보세요.')}</p></div>`).join('')}</div></section>`).join('')}</div>`);
    ui.onclick = e => { const s = spots.find(s => s.id === e.target.closest('[data-id]')?.dataset.id); if (s) { guide({ x: s.x, z: s.z, name: s.name, radius: 12 }); hud.openMenu('map'); } }; el.append(ui); return () => ui.remove();
  }

  return {
    update(dt) {
      follow(dt); if (input?.pressed?.('map')) hud.openMenu('map');
      tick += dt; if (tick > .4) { tick = 0; visit(); }
      mini += dt; if (mini > (lite ? .066 : .033)) { mini = 0; drawMini(); } if (!chart.relief) chart.shade(1);
    },
    dispose() { for (const f of off) f?.(); for (const t of tabs) t?.remove?.(); watch.disconnect(); small.remove(); group.removeFromParent(); chevrons.geometry.dispose(); chevrons.material.dispose(); chevrons.dispose(); beacon.dispose(); },
  };
}

const plain = name => String(name || '').replace(/^관악 \S+동/, '').replace(/[[\]]/g, '').trim() || '건물';
const paths = new Map(), path = d => paths.get(d) || paths.set(d, new Path2D(d)).get(d);
function dot(g, o, r, fill, edge) { g.beginPath(); g.arc(o[0], o[1], r, 0, 7); g.fillStyle = fill; g.fill(); g.lineWidth = edge; g.strokeStyle = '#fff'; g.stroke(); }
function me(g, s) { g.scale(s, s); g.beginPath(); g.moveTo(0, -10); g.lineTo(7, 8); g.lineTo(0, 4); g.lineTo(-7, 8); g.closePath(); g.lineJoin = 'round'; g.lineWidth = 4.5; g.strokeStyle = '#fff'; g.stroke(); g.fillStyle = '#1f2a21'; g.fill(); }
// A place is remembered by the outline of its building; open places by their symbol.
function shape(s) {
  if (!s.building) return icon(KINDS[s.kind][1], 'gm-shape is-line'); const p = s.building.footprint, xs = p.map(q => q[0]), zs = p.map(q => q[1]), a = Math.min(...xs), b = Math.max(...xs), c = Math.min(...zs), d = Math.max(...zs), m = Math.max(b - a, d - c) * .56;
  return `<svg class="gm-shape" viewBox="${((a + b) / 2 - m).toFixed(1)} ${((c + d) / 2 - m).toFixed(1)} ${(m * 2).toFixed(1)} ${(m * 2).toFixed(1)}" aria-hidden="true"><path d="M${p.map(q => q.map(v => v.toFixed(1)).join(' ')).join('L')}Z"/></svg>`;
}
function chevron() { const s = new THREE.Shape(), w = .62, l = .42, t = .36; s.moveTo(0, l); s.lineTo(w, -l + .1); s.lineTo(w, -l + .1 - t); s.lineTo(0, l - t); s.lineTo(-w, -l + .1 - t); s.lineTo(-w, -l + .1); s.closePath(); return new THREE.ShapeGeometry(s).rotateX(-Math.PI / 2).rotateY(Math.PI); }
