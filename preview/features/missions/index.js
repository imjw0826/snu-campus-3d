import * as THREE from 'three';
import { Beacon, clock, escapeHtml, freeSpot, icon, metres, node, sound, standAt, store, stylesheet } from '../shared/kit.js?v=20261229-a';
import { STORIES } from './story.js?v=20261229-a';
import { readingRoom } from './seats.js?v=20261229-a';

// Story missions. They speak to the map and the animals only through events:
// route:request / route:cancel, map:mark / map:unmark, animal:call, and they
// listen for animal:home and animal:greet. mission:request { id } starts one from outside. Records stay in this browser.
const CHECK = 'M5 12.5l4.5 4.5L19 7.5', FLAG = 'M6 21V4m0 1h11l-2.5 4L17 13H6', AMBER = '#ffb454';

export function createMissions(ctx) {
  const { world, player, hud, events, scene } = ctx, off = [], saved = store('missions', { done: {} });
  stylesheet(new URL('./missions.css?v=20261229-a', import.meta.url));
  const group = new THREE.Group(); group.name = 'missions'; scene.add(group);
  const missions = STORIES.map(s => ({ ...s, spot: standAt(world, s.at) })).filter(m => m.spot), animals = new Map();
  let run = null, talk = null, panel = null, soon = null;

  const box = node(`<div class="mi-now" hidden><div class="mi-now-top"><strong></strong><time hidden></time></div><p></p></div>`), title = box.querySelector('strong'), timer = box.querySelector('time'), task = box.querySelector('p'); hud.slot('objective').append(box);
  const stage = node('<div class="mi-stage"></div>'); hud.slot('status').append(stage);
  const text = (el, value) => { if (el.textContent !== value) el.textContent = value; };

  /* ---- places where a story starts ---- */
  const starts = missions.map(m => { const b = new Beacon(AMBER, { height: 16, radius: 1.3 }), prompt = hud.prompt({ text: `'${m.title}' 시작`, distance: 99, run: () => begin(m) }); prompt.set({ visible: false }); b.put(world, m.spot.x, m.spot.z); group.add(b.group); return { m, b, prompt }; });
  const ready = m => !m.needs || [...animals.values()].some(a => a.kind === m.needs), firstNew = () => missions.find(m => !saved.data.done[m.id] && ready(m));
  function marks() { const next = firstNew(); for (const { m } of starts) if (!run && ready(m) && (!saved.data.done[m.id] || m === next)) events.emit('map:mark', { id: 'mission-' + m.id, x: m.spot.x, z: m.spot.z, kind: 'mission', label: m.title }); else events.emit('map:unmark', { id: 'mission-' + m.id }); }

  /* ---- a run through one story ---- */
  function begin(m) {
    if (run) end(); closeStage(); run = { m, i: -1, time: 0, left: null, pick: {}, clean: [] }; box.hidden = false; text(title, m.title); text(task, ''); timer.hidden = true; marks(); events.emit('mission:start', { id: m.id }); sound([[0, 520, 520, .1], [.1, 780, 780, .18]]); next();
  }
  function tidy() { for (const f of run?.clean.splice(0) || []) f(); }
  function next() {
    if (!run) return; tidy(); run.i++; run.step = null; const s = run.m.steps[run.i]; if (!s) { finish(); return; }
    if (s.call) events.emit('animal:call', { kind: s.call, x: player.position.x, z: player.position.z });
    if (s.say) { if (run.left === null) timer.hidden = true; speak(s.say, next); }
    else if (s.go) go(s.go.pick ? { ...run.pick, text: s.go.text } : s.go);
    else if (s.choose) choose(s.choose);
    else if (s.collect) collect(s.collect);
    else if (s.greet) greet(s.greet);
    else if (s.seats) { text(task, s.seats.text); seats(s.seats); }
  }
  function goal(x, z, name, radius = 10) { events.emit('route:request', { x, z, name, radius: Math.max(4, radius - 3), quiet: true }); const b = new Beacon(AMBER); b.put(world, x, z); group.add(b.group); run.beacon = b; run.clean.push(() => { b.dispose(); if (run) run.beacon = null; events.emit('route:cancel', {}); events.emit('map:unmark', { id: 'mission-goal' }); }); events.emit('map:mark', { id: 'mission-goal', x, z, kind: 'goal', label: name }); }
  function go(g) {
    const p = standAt(world, g.at); if (!p) { next(); return; } const way = Math.hypot(p.x - player.position.x, p.z - player.position.z) * 1.35;
    text(task, g.text); run.step = { kind: 'go', x: p.x, z: p.z, name: g.name, radius: 10 };
    if (g.pace) { run.left = Math.round(way / g.pace + g.spare); timer.hidden = false; } else { run.left = null; timer.hidden = true; }
    goal(p.x, p.z, g.name);
  }
  function choose(c) {
    run.left = null; text(task, c.text); talk = null; const ui = node(`<div class="mi-ask" role="group" aria-label="${escapeHtml(c.text)}"><p><b>${escapeHtml(c.who)}</b>${escapeHtml(c.text)}</p>${c.options.map((o, i) => `<button type="button" data-i="${i}"><kbd>${i + 1}</kbd><span><strong>${escapeHtml(o.label)}</strong><small>${escapeHtml(o.note)}</small></span></button>`).join('')}</div>`); stage.replaceChildren(ui);
    const pick = i => { const o = c.options[i]; if (!o || !run) return; removeEventListener('keydown', key); stage.replaceChildren(); run.pick = o.set; next(); }, key = e => { if (/^[1-9]$/.test(e.key) && !/^(INPUT|TEXTAREA)$/.test(e.target.tagName)) pick(+e.key - 1); };
    addEventListener('keydown', key); run.clean.push(() => removeEventListener('keydown', key)); ui.onclick = e => { const i = e.target.closest('button')?.dataset.i; if (i !== undefined) pick(+i); };
  }
  function collect(c) {
    timer.hidden = true; run.left = null; const items = c.names.map((name, i) => { const a = i / c.names.length * 6.283 + Math.random() * .7, r = c.reach * (.4 + Math.random() * .6), p = freeSpot(world, c.around[0] + Math.cos(a) * r, c.around[1] + Math.sin(a) * r), g = trinket(i); g.position.set(p.x, world.heightAt(p.x, p.z) + .5, p.z); group.add(g); events.emit('map:mark', { id: 'mission-item' + i, x: p.x, z: p.z, kind: 'item' }); return { name, g, x: p.x, z: p.z, i }; });
    run.step = { kind: 'collect', items, total: items.length, text: c.text }; text(task, `${c.text} (0/${items.length})`);
    run.clean.push(() => { for (const q of items) drop(q); });
  }
  // Taking a seat needs a free pointer, which the game allows only in its menu; closing the menu just postpones it.
  function seats(c) {
    let tab = null; const open = () => { tab ||= hud.tab({ id: 'reading-room', label: '열람실', order: 0, render(el) { const close = readingRoom(el, c.text, () => { hud.closeMenu(); if (run) next(); }); return close; } }); hud.openMenu('reading-room'); }, prompt = hud.prompt({ text: '빈자리 찾기', distance: 0, run: open });
    run.clean.push(() => { prompt.remove(); tab?.remove(); });
  }
  function drop(q) { if (!q.g) return; q.g.removeFromParent(); q.g.traverse(o => { o.geometry?.dispose(); o.material?.dispose(); }); q.g = null; events.emit('map:unmark', { id: 'mission-item' + q.i }); }
  function greet(c) {
    timer.hidden = true; run.left = null; run.step = { kind: 'greet', want: c, met: new Set() }; text(task, `${c.text} (0/${c.count})`);
    for (const a of animals.values()) if (a.kind === c.kind) events.emit('map:mark', { id: 'mission-animal' + a.id, x: a.x, z: a.z, kind: 'item', label: a.name }); run.clean.push(() => { for (const a of animals.values()) events.emit('map:unmark', { id: 'mission-animal' + a.id }); }); nearestAnimal();
  }
  function nearestAnimal() { const s = run.step, left = [...animals.values()].filter(a => a.kind === s.want.kind && !s.met.has(a.id)).sort((a, b) => Math.hypot(a.x - player.position.x, a.z - player.position.z) - Math.hypot(b.x - player.position.x, b.z - player.position.z)); if (left[0]) events.emit('route:request', { x: left[0].x, z: left[0].z, name: left[0].name, radius: 6, quiet: true }); }
  function finish() {
    const { m, time, pick } = run, old = saved.data.done[m.id], best = !old || time < old.best; saved.data.done[m.id] = { best: Math.min(time, old?.best ?? Infinity), count: (old?.count || 0) + 1 }; saved.save(); close(); events.emit('mission:complete', { id: m.id }); player.play?.('cheer'); sound([[0, 523, 523, .14], [.12, 659, 659, .14], [.24, 784, 784, .3]]);
    const n = missions.filter(q => saved.data.done[q.id]).length, after = firstNew(); soon = after;
    result(m, true, pick.taste || m.done, `${clock(time)}${best && old ? ' · 새 기록' : old ? ` · 최고 ${clock(saved.data.done[m.id].best)}` : ''} · 미션 ${n}/${missions.length}`);
  }
  function fail() { const m = run.m; close(); events.emit('mission:fail', { id: m.id }); sound([[0, 330, 300, .2], [.2, 247, 200, .35]]); result(m, false, m.late || '다음에 다시 해 봅시다.', '한 번 더 하면 됩니다.'); }
  function close() { tidy(); talk = null; run = null; box.hidden = true; events.emit('route:cancel', {}); marks(); panel?.(); }
  function end() { const id = run?.m.id; close(); closeStage(); if (id) events.emit('mission:fail', { id, quit: true }); }
  function result(m, ok, line, meta) {
    const after = ok ? soon : null; const key = e => { if (e.key === 'Enter' && document.activeElement === document.body) ui.querySelector('.mi-main')?.click(); }, enter = matchMedia('(pointer: coarse)').matches ? '' : '<kbd>Enter</kbd>', ui = node(`<div class="mi-result${ok ? ' is-done' : ''}" role="status">${icon(ok ? CHECK : 'M12 7v6l4 2M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16Z')}<div><strong>${escapeHtml(m.title)} ${ok ? '완료' : '실패'}</strong><p>${escapeHtml(line)}</p><small>${escapeHtml(meta)}</small></div><footer>${ok ? (after ? `<button type="button" class="mi-main" data-do="next">다음: ${escapeHtml(after.title)}${enter}</button>` : '') : `<button type="button" class="mi-main" data-do="again">다시 하기${enter}</button>`}<button type="button" class="mi-quiet" data-do="close">닫기</button></footer></div>`); stage.replaceChildren(ui);
    let left = 14; result.tick = dt => { if (!ui.isConnected || (left -= dt) <= 0) { ui.remove(); removeEventListener('keydown', key); result.tick = null; } }; addEventListener('keydown', key); ui.onclick = e => { const d = e.target.closest('button')?.dataset.do; if (!d) return; ui.remove(); removeEventListener('keydown', key); if (d === 'again') begin(m); else if (d === 'next') lead(after); };
  }
  function closeStage() { stage.replaceChildren(); }
  function lead(m) { events.emit('route:request', { x: m.spot.x, z: m.spot.z, name: `${m.title} (${m.where})`, radius: 4 }); hud.toast(`${m.where}에서 시작합니다. 길을 따라가세요.`, { seconds: 4 }); }

  /* ---- subtitles: shown long enough to read, never in the way ---- */
  function speak(lines, after) { talk = { lines, i: -1, left: 0, after, el: node('<button type="button" class="mi-line" aria-live="polite" title="눌러서 넘기기"><b></b><span></span></button>') }; talk.el.onclick = () => { if (talk) talk.left = 0; }; stage.replaceChildren(talk.el); turn(); }
  function turn() { talk.i++; const l = talk.lines[talk.i]; if (!l) { const f = talk.after; talk = null; closeStage(); f(); return; } talk.left = 1.6 + l[1].length * .085; talk.el.children[0].textContent = l[0]; talk.el.children[1].textContent = l[1]; talk.el.animate?.([{ opacity: 0, transform: 'translateY(6px)' }, { opacity: 1, transform: 'none' }], { duration: matchMedia('(prefers-reduced-motion: reduce)').matches ? 1 : 250, easing: 'cubic-bezier(.22,1,.36,1)' }); }

  off.push(
    // The map knows the real length of the way; the time limit follows it.
    events.on('route:set', r => { const s = run?.step; if (s?.kind !== 'go' || !r.length || run.left === null || s.timed || Math.hypot(r.x - s.x, r.z - s.z) > 2) return; s.timed = true; const step = run.m.steps[run.i].go, g = step.pick ? run.pick : step; run.left = Math.round(r.length / g.pace + g.spare); }),
    // After a detour the visitor chose on the map, the way to the goal comes back.
    events.on('route:arrive', r => { const s = run?.step; if (s?.kind === 'go' && Math.hypot(r.x - s.x, r.z - s.z) > 2) events.emit('route:request', { x: s.x, z: s.z, name: s.name, radius: 7, quiet: true }); }),
    events.on('animal:home', a => { animals.set(a.id, a); marks(); }),
    events.on('animal:greet', a => { const s = run?.step; if (s?.kind !== 'greet' || a.kind !== s.want.kind || s.want.unique && s.met.has(a.id)) return; s.met.add(a.id); events.emit('map:unmark', { id: 'mission-animal' + a.id }); text(task, `${s.want.text} (${s.met.size}/${s.want.count})`); if (s.met.size >= s.want.count) next(); else nearestAnimal(); }),
    events.on('mission:request', r => { const m = missions.find(m => m.id === r?.id); if (m) begin(m); }),
    events.on('map:ask', marks));
  events.emit('animal:ask', {}); marks();

  /* ---- list in the pause menu ---- */
  const tab = hud.tab({ id: 'missions', label: '미션', order: 2, render(el) {
    const ui = node('<div class="mi-list"></div>'); el.append(ui); let sure = false;
    const fill = () => { ui.innerHTML = missions.map(m => { const d = saved.data.done[m.id], on = run?.m === m, ok = ready(m); return `<article class="${on ? 'is-on' : d ? 'is-done' : ''}">${icon(d && !on ? CHECK : FLAG)}<div><strong>${escapeHtml(m.title)}</strong><p>${escapeHtml(m.about)}</p><small>${escapeHtml(m.where)}에서 시작 · ${escapeHtml(m.length)}${d ? ` · 최고 ${clock(d.best)}` : ''}</small></div>${on ? '<button type="button" class="mi-quiet" data-do="quit">그만두기</button>' : ok ? `<button type="button" class="${d ? 'mi-quiet' : 'mi-main'}" data-id="${m.id}">${d ? '다시 하기' : '시작하러 가기'}</button>` : ''}</article>`; }).join('') + `<footer><span>기록은 이 기기의 브라우저에만 저장됩니다.</span><button type="button" class="mi-quiet" data-do="reset">${sure ? '정말 지우기' : '기록 지우기'}</button></footer>`; };
    ui.onclick = e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.do === 'quit') { end(); fill(); } else if (b.dataset.do === 'reset') { if (!sure) { sure = true; fill(); return; } sure = false; saved.data.done = {}; saved.save(); marks(); fill(); } else { const m = missions.find(m => m.id === b.dataset.id); if (run) end(); hud.closeMenu(); lead(m); } };
    fill(); panel = fill; return () => { panel = null; ui.remove(); };
  } });

  let spin = 0;
  return {
    update(dt) {
      const p = player.position; for (const s of starts) { const d = Math.hypot(s.m.spot.x - p.x, s.m.spot.z - p.z), on = !run && ready(s.m) && player.mode !== 'ride'; s.b.group.visible = !run && ready(s.m) && d < 170; s.b.update(dt, ctx.camera.position); s.prompt.set({ distance: d, visible: on && d < 3.5 }); }
      if (talk) { talk.left -= dt; if (talk.left <= 0) turn(); }
      result.tick?.(dt); if (!run) return; run.time += dt; run.beacon?.update(dt, ctx.camera.position); const s = run.step;
      if (s?.kind === 'go') { const d = Math.hypot(s.x - p.x, s.z - p.z); if (run.left !== null) { run.left -= dt; text(timer, clock(run.left)); timer.classList.toggle('is-short', run.left < 15); if (run.left <= 0) { fail(); return; } } if (d < s.radius + (player.mode === 'ride' ? 5 : 0)) { run.left = null; timer.hidden = true; next(); } }
      else if (s?.kind === 'collect') { spin += dt; for (const q of s.items) { if (!q.g) continue; q.g.rotation.y = spin * 1.6 + q.i; q.g.children[0].position.y = Math.sin(spin * 2 + q.i) * .08; if (Math.hypot(q.x - p.x, q.z - p.z) < 1.7) { drop(q); const n = s.items.filter(v => !v.g).length; hud.toast(`${q.name} 찾음`, { seconds: 2 }); sound([[0, 880, 1320, .12]]); text(task, `${s.text} (${n}/${s.total})`); if (n === s.total) { next(); break; } } } }
    },
    dispose() { if (run) close(); for (const f of off) f?.(); for (const s of starts) { s.prompt.remove(); s.b.dispose(); events.emit('map:unmark', { id: 'mission-' + s.m.id }); } tab?.remove?.(); box.remove(); stage.remove(); group.removeFromParent(); },
  };
}

// Small shiny things with a halo that can be seen from across the pond.
function trinket(i) {
  const g = new THREE.Group(), it = new THREE.Group(), paint = (c, metal = .6) => new THREE.MeshStandardMaterial({ color: c, metalness: metal, roughness: .3, emissive: c, emissiveIntensity: .25 }), add = (geo, c, m) => { const o = new THREE.Mesh(geo, paint(c, m)); o.castShadow = true; it.add(o); return o; };
  if (i === 0) add(new THREE.SphereGeometry(.13, 16, 12).scale(1, .75, .55), '#b5563c', .1); if (i === 0) add(new THREE.TorusGeometry(.07, .014, 8, 18).translate(0, .11, 0), '#e8c35a');
  if (i === 1) add(new THREE.CylinderGeometry(.018, .018, .34, 12).rotateZ(.9), '#cfd6da', .9); if (i === 1) add(new THREE.ConeGeometry(.018, .05, 12).rotateZ(.9 + Math.PI).translate(.152, -.121, 0), '#3b4147');
  if (i === 2) { add(new THREE.TorusGeometry(.1, .014, 8, 22), '#cfd6da', .9); add(new THREE.BoxGeometry(.045, .2, .014).translate(0, -.19, 0), '#e8c35a', .8); }
  if (i === 3) for (const s of [-1, 1]) { add(new THREE.SphereGeometry(.05, 14, 10).translate(s * .09, .05, 0), '#f2f3f0', .1); add(new THREE.CylinderGeometry(.017, .014, .13, 10).translate(s * .09, -.03, 0), '#f2f3f0', .1); }
  if (i === 4) { add(new THREE.BoxGeometry(.32, .2, .012), '#f4f5f0', .05); add(new THREE.BoxGeometry(.32, .05, .014).translate(0, .075, 0), '#4f9a3f', .05); add(new THREE.BoxGeometry(.075, .09, .014).translate(-.1, -.015, 0), '#c9b8a6', .05); }
  g.add(it); const halo = new THREE.Mesh(new THREE.RingGeometry(.42, .5, 32).rotateX(-Math.PI / 2).translate(0, -.42, 0), new THREE.MeshBasicMaterial({ color: AMBER, transparent: true, opacity: .9, depthWrite: false, toneMapped: false, side: THREE.DoubleSide })), ray = new THREE.Mesh(new THREE.CylinderGeometry(.05, .05, 9, 8, 1, true).translate(0, 4.1, 0), new THREE.MeshBasicMaterial({ color: AMBER, transparent: true, opacity: .3, depthWrite: false, toneMapped: false })); g.add(halo, ray); it.scale.setScalar(1.35); return g;
}
