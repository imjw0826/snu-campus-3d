import { campus as data, profiles } from '../../data/map-data.js?v=20261225-d';
import { CampusRenderer } from '../../renderer.js?v=20261225-d';
import { loadNative } from '../../native.js?v=20261225-d';
import { lite } from '../../device.js?v=20261225-d';
import { node, escapeHtml, standAt } from './kit.js';

// Runs features on the real campus without the game: a stand-in for `ctx` as
// docs/GAME.md describes it, on top of the existing walk. Open features/demo.html,
// or features/demo.html?only=map,animals&at=62 to start at a building.
const $ = s => document.querySelector(s), query = new URLSearchParams(location.search), touch = query.has('touch') || matchMedia('(pointer: coarse)').matches;
function emitter() { const all = new Map(); return { on(n, f) { (all.get(n) || all.set(n, new Set()).get(n)).add(f); return () => all.get(n).delete(f); }, emit(n, d) { for (const f of [...all.get(n) || []]) try { f(d); } catch (e) { console.error(n, e); } } }; }

async function start() {
  await loadNative(); const viewer = new CampusRenderer($('#map'), $('#labels'), data, profiles, () => {}); await viewer.build(t => { $('#step').textContent = t; });
  const w = viewer.walker, events = emitter(), keys = new Set(), fresh = new Set(), BIND = { use: ['KeyE'], map: ['KeyM'], jump: ['Space'], run: ['ShiftLeft', 'ShiftRight'], camera: ['KeyV'] }; let paused = false;
  const places = [...viewer.doors].filter(([, d]) => d).map(([b, d]) => ({ id: 'b' + b.id, name: b.name, kind: 'building', x: d.x + d.nx * 3, z: d.z + d.nz * 3, heading: Math.atan2(d.nx, d.nz), building: b.number }));
  const world = { heightAt: (x, z, y) => w.ground(x, z, y ?? viewer.ground.height(x, z)), collides: (x, z, r, y) => !!w.hitsWall(x, z, r + .1) || w.blocked(x, z, y ?? viewer.ground.height(x, z)) || r > 1 && w.trunk(x, z), inside: (x, z) => viewer.ground.inFine(x, z, 14), roads: data.streets, buildings: data.buildings, places, land: data.land, time: 'day' };
  const player = { position: w.pos, get heading() { return w.heading; }, get speed() { return w.speed || 0; }, get grounded() { return w.grounded; }, mode: 'foot', teleport: (x, z, h) => w.enter(x, z, h === undefined ? undefined : h + Math.PI), play() {}, push(vx, vz) { for (let i = 0; i < 6; i++) { const x = w.pos.x + vx * .05, z = w.pos.z + vz * .05; if (!w.blocked(x, z, w.pos.y)) { w.pos.x = x; w.pos.z = z; } } } };
  const input = { held: a => BIND[a]?.some(k => keys.has(k)), pressed: a => BIND[a]?.some(k => fresh.has(k)), bind: (a, k) => { BIND[a] = k; }, touch, move: { x: 0, y: 0 } };
  addEventListener('keydown', e => { if (/^(INPUT|TEXTAREA)$/.test(e.target.tagName)) return; if (e.code === 'Escape') { paused ? closeMenu() : openMenu('map'); return; } if (paused && e.code === 'KeyM') { closeMenu(); return; } if (!e.repeat && !paused) fresh.add(e.code); keys.add(e.code); }); addEventListener('keyup', e => keys.delete(e.code));

  /* HUD stand-in */
  const prompts = new Set(), tabs = new Map(), hint = $('#prompt'); let close = null, current = null;
  const hud = {
    toast(text, { seconds = 3 } = {}) { const t = node(`<div>${escapeHtml(text)}</div>`); $('#toasts').append(t); setTimeout(() => t.remove(), seconds * 1000); while ($('#toasts').children.length > 2) $('#toasts').firstChild.remove(); },
    prompt(o) { const p = { visible: true, ...o, set(v) { Object.assign(p, v); }, remove() { prompts.delete(p); } }; prompts.add(p); return p; },
    slot: n => $('#slot-' + n), button: () => ({ remove() {} }), tab(t) { tabs.set(t.id, t); return { remove() { tabs.delete(t.id); } }; }, openMenu, closeMenu,
  };
  function openMenu(id) { close?.(); close = null; paused = true; w.keys.clear(); w.move = [0, 0]; w.active = false; document.exitPointerLock?.(); current = tabs.has(id) ? id : [...tabs.keys()][0]; $('#menu').hidden = false; $('#menu').dataset.tab = current;
    $('#menu nav').innerHTML = [...tabs.values()].sort((a, b) => a.order - b.order).map(t => `<button data-tab="${t.id}" ${t.id === current ? 'aria-current="page"' : ''}>${t.label}</button>`).join('') + '<button data-tab="" class="back">계속하기</button>'; $('#panel').innerHTML = ''; close = tabs.get(current)?.render($('#panel')); events.emit('game:pause', {}); }
  function closeMenu() { close?.(); close = null; paused = false; w.active = true; $('#menu').hidden = true; events.emit('game:resume', {}); }
  $('#menu nav').onclick = e => { const t = e.target.closest('button')?.dataset.tab; if (t === undefined) return; t ? openMenu(t) : closeMenu(); }; hint.onclick = () => nearest()?.run();
  const nearest = () => [...prompts].filter(p => p.visible).sort((a, b) => a.distance - b.distance)[0];

  viewer.startWalk(null); const at = query.get('at'); if (at) { const n = at.split(',').map(Number), p = standAt(world, n.length === 2 ? n : at); if (p) w.enter(p.x, p.z); } if (query.has('time')) { world.time = query.get('time'); viewer.setTime(world.time); } viewer.prepare();
  const ctx = { scene: viewer.scene, camera: w.camera, renderer: viewer.renderer, lite, player, world, input, hud, events }, only = (query.get('only') || 'map,missions,animals').split(','), features = {}, cost = {};
  for (const name of only) { const t = performance.now(), m = await import(`../${name}/index.js`); features[name] = await m['create' + name[0].toUpperCase() + name.slice(1)](ctx); cost[name] = { create: Math.round(performance.now() - t), sum: 0, n: 0, max: 0 }; }
  let last = performance.now(), frames = 0, since = last;
  viewer.onTick = () => { const now = performance.now(), dt = Math.min(.05, (now - last) / 1000); last = now; frames++; if (now - since > 1000) { $('#fps').textContent = `${Math.round(frames * 1000 / (now - since))} fps · 드로콜 ${viewer.renderer.info.render.calls}`; frames = 0; since = now; }
    if (!paused) for (const name in features) { const t = performance.now(); features[name].update(dt); const c = performance.now() - t; cost[name].sum += c; cost[name].n++; cost[name].max = Math.max(cost[name].max, c); }
    const p = nearest(); if (p && !paused) { if (hint.dataset.text !== p.text) { hint.dataset.text = p.text; hint.innerHTML = `${touch ? '' : '<kbd>E</kbd>'}${escapeHtml(p.text)}`; } hint.hidden = false; if (input.pressed('use')) p.run(); } else hint.hidden = true; fresh.clear(); };
  if (touch) { const stick = $('#stick'), knob = stick.firstElementChild; stick.hidden = false; let id = null; const move = e => { const r = stick.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 2 - 1, y = (e.clientY - r.top) / r.height * 2 - 1, m = Math.max(1, Math.hypot(x, y)); w.touchRun = true; w.move = [x / m, y / m]; knob.style.transform = `translate(${x / m * 34}px,${y / m * 34}px)`; };
    stick.onpointerdown = e => { id = e.pointerId; stick.setPointerCapture(id); move(e); }; stick.onpointermove = e => { if (e.pointerId === id) move(e); }; stick.onpointerup = stick.onpointercancel = () => { id = null; w.move = [0, 0]; knob.style.transform = ''; }; }
  $('#boot').remove(); document.body.classList.toggle('touch', touch); globalThis.demo = { viewer, ctx, features, cost };
}
start().catch(e => { console.error(e); $('#step').textContent = '불러오지 못했습니다: ' + e.message; });
