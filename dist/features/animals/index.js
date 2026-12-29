import * as THREE from 'three';
import { freeSpot, insideRing, josa, sound, standAt, store } from '../shared/kit.js?v=20261229-a';
import { COATS, catShapes, dressCat, dressMagpie, dressSquirrel, magpieShapes, squirrelShapes } from './species.js?v=20261229-a';

// Cats who live at fixed places, magpies and red squirrels who turn up nearby.
// Walk up slowly and greet them; run at them and they leave (or, once too often, come back for you).
// Events out: animal:home { id, kind, name, x, z } (again on animal:ask), animal:greet { id, kind, name },
//             codex:entry on codex:ask. In: animal:call { kind, x, z } brings the birds to a place.
const CATS = [
  { id: 'cat-hotteok', name: '호떡', coat: 'cheese', at: [-184, -322], note: '자하연의 치즈 고양이. 햇볕이 드는 자리를 분 단위로 압니다.' },
  { id: 'cat-nurungji', name: '누룽지', coat: 'mackerel', at: '63', note: '학생회관 앞을 지키는 고등어 고양이. 점심시간에 가장 바쁩니다.' },
  { id: 'cat-ink', name: '잉크', coat: 'tuxedo', at: '62', note: '도서관 앞의 턱시도 고양이. 시험 기간마다 살이 찝니다.' },
  { id: 'cat-danpung', name: '단풍', coat: 'calico', at: [58, -38], note: '버들골의 삼색 고양이. 잔디 위에서만 배를 보여 줍니다.' },
  { id: 'cat-bolt', name: '볼트', coat: 'cheese', at: '301', note: '윗공대까지 올라온 고양이. 이 언덕을 매일 오르는 유일한 자원자입니다.' },
];
const ICON = { cat: 'M5 11V4l4.500 3h5L19 4v7c0 5-3 8.500-7 8.500S5 16 5 11Zm4 1v.5m6-.5v.5M11 15.500h2', magpie: 'M20 7l-3-1.500C15 3.5 11.500 4.500 11 8L3 19l8-3c5 0 7-3 6.500-7L20 7Zm-6.500 9v4M11 16v4', squirrel: 'M8 20c-4-2-5-8-2-12 2-2.500 5-1 4 2-1 2.500 0 4 1 5m-3 5h8c2-3 1-6-1-8 2 0 4-1 4-3l-3-3-1-2-1.500 2.500C12 7.500 11 9 11.500 11' };
for (const k in ICON) ICON[k] = `<svg class="gm-shape is-line" viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[k].replace(/(\d\.\d)00/g, '$1')}"/></svg>`;
const TAU = Math.PI * 2, wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), mix = THREE.MathUtils.lerp, rand = (a, b) => a + Math.random() * (b - a);

// All bodies of one kind and coat, drawn with one call per part.
class Herd {
  constructor(parts, counts, copies, group, lite) {
    this.mesh = {}; const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .82, metalness: 0 }), glossy = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .12, metalness: 0 }); this.materials = [material, glossy];
    for (const [name, geometry] of Object.entries(parts)) { const m = new THREE.InstancedMesh(geometry, name === 'eye' ? glossy : material, copies * (counts[name] || 1)); m.count = 0; m.frustumCulled = false; m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.castShadow = name === 'body' || name === 'head' || name === 'wing' || !lite && name !== 'eye'; m.receiveShadow = true; m.visible = false; group.add(m); this.mesh[name] = m; }
  }
  clear() { for (const k in this.mesh) this.mesh[k].count = 0; }
  put(name, matrix) { const m = this.mesh[name]; m.setMatrixAt(m.count++, matrix); }
  flush() { for (const k in this.mesh) { const m = this.mesh[k]; m.visible = m.count > 0; if (m.count) m.instanceMatrix.needsUpdate = true; } }
  dispose() { for (const k in this.mesh) { this.mesh[k].removeFromParent(); this.mesh[k].geometry.dispose(); this.mesh[k].dispose(); } for (const m of this.materials) m.dispose(); }
}
const ROOT = new THREE.Matrix4(), BODY = new THREE.Matrix4(), HEAD = new THREE.Matrix4(), T = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'YXZ'), P = new THREE.Vector3(), S = new THREE.Vector3(), J = new THREE.Vector3();
const place = (out, parent, x, y, z, rx = 0, ry = 0, rz = 0, sx = 1, sy = sx, sz = sx) => { out.compose(P.set(x, y, z), Q.setFromEuler(E.set(rx, ry, rz)), S.set(sx, sy, sz)); return parent ? out.premultiply(parent) : out; };

export async function createAnimals(ctx) {
  const { world, player, hud, events, scene } = ctx, lite = !!ctx.lite, off = [], saved = store('animals', { met: {} });
  const group = new THREE.Group(); group.name = 'animals'; scene.add(group);
  // Sculpting is spread over several frames, a part at a time.
  const grow = async list => { const out = {}; for (const [name, g] of list) { out[name] = g; await new Promise(r => setTimeout(r)); } return out; };
  const cat = await grow(catShapes()), pie = await grow(magpieShapes()), red = await grow(squirrelShapes()), herds = {};
  for (const [k, coat] of Object.entries(COATS)) herds[k] = new Herd(dressCat(cat, coat), { leg: 4, tail: 4, eye: 2 }, 2, group, lite);
  const BIRDS = lite ? 4 : 6, REDS = lite ? 2 : 3; herds.magpie = new Herd(dressMagpie(pie), { leg: 2, wing: 2, eye: 2 }, BIRDS, group, lite); herds.squirrel = new Herd(dressSquirrel(red), { leg: 4, eye: 2 }, REDS, group, lite);

  /* ---- ground sense ---- */
  const open = (x, z, r = .25) => (world.inside?.(x, z) ?? true) && !world.collides(x, z, r) && !world.buildings.some(b => Math.abs(b.center[0] - x) < 130 && Math.abs(b.center[1] - z) < 130 && insideRing(x, z, b.footprint));
  function around(x, z, a, b, r = .3, tries = 14) { for (let i = 0; i < tries; i++) { const t = Math.random() * TAU, d = rand(a, b), px = x + Math.sin(t) * d, pz = z + Math.cos(t) * d; if (open(px, pz, r) && Math.abs(world.heightAt(px, pz) - world.heightAt(x, z)) < d * .5 + 1) return { x: px, z: pz }; } return null; }
  const far = a => Math.hypot(a.x - player.position.x, a.z - player.position.z);
  // Turn and step towards a point; true once there, null when the way is blocked.
  function step(a, to, speed, dt) {
    const dx = to.x - a.x, dz = to.z - a.z, d = Math.hypot(dx, dz); if (d < .12) { a.v = 0; return true; } const q = wrap(Math.atan2(dx, dz) - a.turn); a.turn += q * Math.min(1, dt * 7); a.v = mix(a.v, speed * Math.max(.15, Math.cos(q)), Math.min(1, dt * 6));
    const m = Math.min(d, a.v * dt), x = a.x + Math.sin(a.turn) * m, z = a.z + Math.cos(a.turn) * m; a.probe = (a.probe || 0) + 1; if (a.probe % 4 === 0 && world.collides(x + Math.sin(a.turn) * .3, z + Math.cos(a.turn) * .3, .14)) { a.v = 0; return null; }
    a.x = x; a.z = z; a.gait = (a.gait || 0) + m; return false;
  }
  function settle(a, dt) { if (a.v > .02 || a.goalY === undefined) { a.n = (a.n || 0) + 1; if (a.goalY === undefined || a.n % 2) a.goalY = world.heightAt(a.x, a.z, a.y); } a.y = a.y === undefined || Math.abs(a.y - a.goalY) > 3 ? a.goalY : mix(a.y, a.goalY, Math.min(1, dt * 12)); }
  const away = (a, d) => { const t = Math.atan2(a.x - player.position.x, a.z - player.position.z); for (const o of [0, .6, -.6, 1.2, -1.2, 1.9, -1.9]) { const x = a.x + Math.sin(t + o) * d, z = a.z + Math.cos(t + o) * d; if (open(x, z)) return { x, z }; } return null; };
  const running = () => player.speed > 4.2 && player.mode !== 'ride', face = (a, dt, rate = 4) => { a.turn += wrap(Math.atan2(player.position.x - a.x, player.position.z - a.z) - a.turn) * Math.min(1, dt * rate); };
  function greet(id, kind, name) { saved.data.met[id] = (saved.data.met[id] || 0) + 1; saved.save(); entry(id); events.emit('animal:greet', { id, kind, name }); }

  /* ---- hearts ---- */
  const heart = heartTexture(), hearts = Array.from({ length: 6 }, () => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: heart, transparent: true, depthWrite: false, toneMapped: false })); s.visible = false; s.scale.setScalar(.12); group.add(s); return { s, t: 1 }; });
  function love(a, h) { hearts.forEach((q, i) => { q.t = -i * .22; q.x = a.x + rand(-.14, .14); q.z = a.z + rand(-.14, .14); q.y = a.y + h; }); }
  function drift(dt) { for (const q of hearts) { if (q.t >= 1) continue; q.t += dt / 1.3; q.s.visible = q.t > 0 && q.t < 1; if (!q.s.visible) continue; q.s.position.set(q.x + Math.sin(q.t * 6) * .04, q.y + q.t * .55, q.z); q.s.material.opacity = Math.min(1, (1 - q.t) * 2); } }

  /* ---- cats ---- */
  const cats = CATS.map(c => { const s = standAt(world, c.at); if (!s) return null; const p = around(s.x, s.z, 3, 7, .4, 30) || freeSpot(world, s.x, s.z); return { ...c, kind: 'cat', home: p, x: p.x, z: p.z, turn: rand(0, TAU), v: 0, state: 'sit', wait: rand(3, 9), sit: 1, lie: 0, up: 0, headYaw: 0, headPitch: 0, t: rand(0, 9), prompt: hud.prompt({ text: `${c.name} 쓰다듬기`, distance: 99, run: () => pet(cats.find(q => q.id === c.id)) }) }; }).filter(Boolean); for (const c of cats) c.prompt.set({ visible: false });
  function pet(c) {
    if (c.state === 'pet') return; const again = saved.data.met[c.id]; c.state = 'pet'; c.wait = 2.8; love(c, .32); player.play?.('wave'); greet(c.id, 'cat', c.name); sound([[0, 620, 900, .16], [.15, 900, 560, .3]], { type: 'triangle', gain: .06 }); sound(Array.from({ length: 22 }, (_, i) => [.6 + i * .09, 74, 62, .07, .8]), { type: 'triangle', gain: .07 });
    hud.toast(again ? `${josa(c.name, '이', '가')} 골골거립니다. 잠시 따라다닐 모양입니다.` : `${josa(c.name, '을', '를')} 도감에 담았습니다.`, { seconds: 3 });
  }
  function thinkCat(c, dt) {
    const d = far(c), hurry = running() && d < 5.5; c.t += dt; c.wait -= dt;
    if (d > 130) { if (c.state !== 'sit') { c.state = 'sit'; c.x = c.home.x; c.z = c.home.z; c.goalY = undefined; } c.prompt.set({ visible: false }); return; }
    if (hurry && !['flee', 'pet', 'follow'].includes(c.state)) { const to = away(c, 7); if (to) { c.to = to; c.state = 'flee'; c.wait = 4; } }
    switch (c.state) {
      case 'sit': case 'lie': c.v = 0; if (c.wait <= 0) { const p = around(c.home.x, c.home.z, .5, 8); if (d < 3.2) { c.wait = 3; } else if (p && Math.random() < .7) { c.to = p; c.state = 'walk'; c.wait = 14; } else { c.state = Math.random() < .5 ? 'lie' : 'sit'; c.wait = rand(7, 16); } } if (d < 6) face(c, dt, .8); break;
      case 'walk': if (step(c, c.to, .85, dt) !== false || c.wait <= 0) { c.state = Math.random() < .6 ? 'sit' : 'lie'; c.wait = rand(6, 14); } break;
      case 'flee': if (step(c, c.to, 5.2, dt) !== false || c.wait <= 0) { c.state = 'sit'; c.wait = 5; } break;
      case 'pet': c.v = 0; face(c, dt); if (c.wait <= 0) { c.state = 'follow'; c.wait = 45; } break;
      case 'follow': { const p = player.position, t = Math.atan2(c.x - p.x, c.z - p.z); if (d > 1.9) { c.to = { x: p.x + Math.sin(t) * 1.4, z: p.z + Math.cos(t) * 1.4 }; if (step(c, c.to, d > 6 ? 6.6 : d > 3.5 ? 3.6 : 1.7, dt) === null) c.turn += dt * 9; } else { c.v = 0; face(c, dt, 2); } if (c.wait <= 0 || d > 30) { c.state = 'home'; c.wait = 60; hud.toast(`${josa(c.name, '이', '가')} 제자리로 돌아갑니다.`, { seconds: 2.5 }); } break; }
      case 'home': if (step(c, c.home, 1.6, dt) === null) c.turn += dt * 9; if (c.wait <= 0 && d > 40) { c.x = c.home.x; c.z = c.home.z; c.goalY = undefined; } if (Math.hypot(c.x - c.home.x, c.z - c.home.z) < 2) { c.state = 'sit'; c.wait = 9; } break;
    }
    settle(c, dt); c.prompt.set({ distance: d, visible: d < 2.3 && c.state !== 'pet' && c.state !== 'flee' && player.mode !== 'ride' });
  }
  function drawCat(c, dt) {
    const still = c.v < .05, e = Math.min(1, dt * 5), herd = herds[c.coat], up = c.state === 'pet' || c.state === 'follow'; c.sit = mix(c.sit, still && (c.state === 'sit' || c.state === 'follow') ? 1 : 0, e); c.lie = mix(c.lie, still && c.state === 'lie' ? 1 : 0, e); c.up = mix(c.up, up ? 1 : 0, e);
    const d = far(c), look = d < 9 && c.v < 1, yaw = look ? Math.max(-1.1, Math.min(1.1, wrap(Math.atan2(player.position.x - c.x, player.position.z - c.z) - c.turn))) : Math.sin(c.t * .5) * .35 * (still ? 1 : 0), gaze = look ? -Math.min(.55, 1.1 / Math.max(1.4, d)) : .05; c.headYaw = mix(c.headYaw, yaw, e); c.headPitch = mix(c.headPitch, gaze + (c.state === 'pet' ? Math.sin(c.t * 5) * .12 : 0), e);
    const pitch = -.72 * c.sit + (c.state === 'pet' ? .1 : 0), h = .224 - .052 * c.sit - .138 * c.lie, gait = c.gait || 0, run = Math.min(1, Math.max(0, (c.v - 1.6) / 2.4)), swing = Math.min(1, c.v / .8) * mix(.5, .95, run), phase = gait * TAU / mix(.42, 1, run), breathe = 1 + Math.sin(c.t * 2.2) * .012;
    place(ROOT, null, c.x, c.y, c.z, 0, c.turn); place(BODY, ROOT, 0, h + Math.abs(Math.sin(phase)) * .012 * swing, 0, pitch + Math.sin(phase * (run > .5 ? 1 : 2)) * .05 * swing, 0, c.state === 'pet' ? Math.sin(c.t * 5) * .06 : 0, breathe, breathe, 1); herd.put('body', BODY);
    J.set(0, .083, .2).applyMatrix4(BODY); T.copy(ROOT).setPosition(J); place(HEAD, T, 0, 0, 0, c.headPitch, c.headYaw, c.state === 'pet' ? Math.sin(c.t * 2.4) * .22 : 0, 1.08); herd.put('head', HEAD);
    const blink = c.state === 'pet' || c.lie > .6 ? .18 : c.t % 4.3 < .13 ? .12 : 1; for (const s of [-1, 1]) herd.put('eye', place(T, HEAD, s * .0268, .037, .0825, -.12, s * .36, 0, 1, blink, 1));
    for (let i = 0; i < 4; i++) { const front = i < 2, s = i % 2 ? 1 : -1, off = run > .5 ? (front ? 0 : 2.4) + s * .25 : (front === (s > 0) ? 0 : Math.PI); leg(herd, s * .037, -.035, front ? .125 : -.145, Math.sin(phase + off) * swing - (front ? 0 : 1.42 * c.sit) - (front ? 1.35 : -1.2) * c.lie, .194, c.y); }
    J.set(0, .05, -.215).applyMatrix4(BODY); T.copy(ROOT).setPosition(J); const lift = mix(mix(.55, 1.1, c.up), -.1, Math.max(c.sit * (1 - c.up), c.lie)); BODY.copy(T); let bend = lift; for (let i = 0; i < 4; i++) { place(HEAD, BODY, 0, 0, i ? -.092 : 0, bend, Math.sin(c.t * 1.7 - i * .7) * .22 + (c.sit + c.lie) * .32, 0, 1 - i * .07); herd.put('tail', HEAD); BODY.copy(HEAD); bend = mix(.1, .16, c.up) - (c.sit + c.lie) * .04; }
  }
  // A leg hangs from its joint and stretches just enough to reach the ground.
  function leg(herd, x, y, z, angle, length, ground) { J.set(x, y, z).applyMatrix4(BODY); const drop = J.y - ground, reach = Math.max(.35, Math.min(1.25, drop / (length * Math.max(.35, Math.cos(angle))))); T.copy(ROOT).setPosition(J); herd.put('leg', place(HEAD, T, 0, 0, 0, angle, 0, 0, 1, reach, 1)); }

  /* ---- magpies ---- */
  const birds = [], flock = { x: 0, z: 0, set: false, scared: 0, until: 0, angry: 0 }; let now = 0;
  const birdPrompt = hud.prompt({ text: '까치에게 말 걸기', distance: 99, run: () => { const b = nearestBird(); if (!b) return; b.state = 'chat'; b.wait = 1.8; caw(); greet('magpie', 'magpie', '까치'); hud.toast(['"깍깍!" 반가운 손님이 온다는 뜻일지도 모릅니다.', '까치가 고개를 갸웃합니다. 반짝이는 것이 있는지 보는 눈치입니다.', '까치가 두 걸음 다가왔다가 한 걸음 물러섭니다.'][Math.floor(Math.random() * 3)], { seconds: 3 }); } }); birdPrompt.set({ visible: false });
  const caw = () => sound(Array.from({ length: 4 }, (_, i) => [i * .105, 1750 - i * 60, 1250, .06]), { type: 'sawtooth', gain: .03 }), nearestBird = () => birds.filter(b => b.state !== 'fly' && b.state !== 'swoop').sort((a, b) => far(a) - far(b))[0];
  function gather(x, z, a = 0, b = 6) { flock.x = x; flock.z = z; flock.set = true; for (let i = 0; i < BIRDS; i++) { const p = around(x, z, a, b) || { x, z }, q = birds[i] ||= { kind: 'magpie', v: 0, t: rand(0, 9), flap: 0 }; Object.assign(q, { x: p.x, z: p.z, turn: rand(0, TAU), state: 'peck', wait: rand(0, 3), goalY: undefined, y: undefined, air: 0 }); } }
  function flyTo(b, to, high, speed = 9) { b.state = 'fly'; b.from = { x: b.x, y: b.y, z: b.z }; b.to = { ...to, y: to.y ?? world.heightAt(to.x, to.z) }; b.high = high; b.time = 0; b.span = Math.max(.9, Math.hypot(to.x - b.x, to.z - b.z) / speed); }
  function startle() {
    const p = player.position; caw(); if (now > flock.until) flock.scared = 0; flock.until = now + 25; flock.scared++; let to = null; for (let i = 0; i < 6 && !to; i++) to = around(p.x, p.z, 16, 30); if (!to) to = { x: flock.x, z: flock.z }; flock.x = to.x; flock.z = to.z;
    for (const b of birds) { const q = around(to.x, to.z, 0, 5) || to; b.delay = rand(0, .35); b.next = q; b.state = 'alert'; } if (flock.scared >= 3 && player.mode !== 'ride') { flock.scared = 0; flock.angry = 3; birds[0].state = 'alert'; hud.toast('까치들이 화났습니다. 머리를 조심하세요!', { seconds: 3.5 }); }
  }
  function thinkBirds(dt) {
    const p = player.position; if (!flock.set || Math.hypot(flock.x - p.x, flock.z - p.z) > 95) { flock.angry = 0; const s = around(p.x, p.z, flock.set ? 30 : 14, 50, .5, 4); if (s) gather(s.x, s.z); return; }
    let near = null, nd = 99, scare = false; for (const b of birds) { b.t += dt; b.wait -= dt; const d = far(b), grounded = b.state !== 'fly' && b.state !== 'swoop'; if (grounded && d < nd) { nd = d; near = b; } if (grounded && b.state !== 'alert' && (running() ? d < 6 : player.mode === 'ride' ? d < 8 : d < 1.1)) scare = true;
      switch (b.state) {
        case 'peck': b.v = 0; if (b.wait <= 0) { const q = around(flock.x, flock.z, 0, 7, .25, 3); if (q && Math.hypot(q.x - b.x, q.z - b.z) < 7) { b.to = q; b.state = 'hop'; b.wait = 5; } else b.wait = 1; } break;
        case 'hop': if (step(b, b.to, 1.15, dt) !== false || b.wait <= 0) { b.state = 'peck'; b.wait = rand(1.5, 5); } break;
        case 'chat': b.v = 0; face(b, dt, 6); if (b.wait <= 0) { b.state = 'peck'; b.wait = 1; } break;
        case 'alert': b.v = 0; b.delay -= dt; if (b.delay <= 0) { if (flock.angry && b === birds[0]) { b.state = 'swoop'; b.time = 0; b.angle = Math.atan2(b.x - p.x, b.z - p.z); } else flyTo(b, b.next, rand(3, 6)); } break;
        case 'fly': { b.time += dt; const t = Math.min(1, b.time / b.span), k = t * t * (3 - 2 * t), ox = b.x, oz = b.z; b.x = mix(b.from.x, b.to.x, k); b.z = mix(b.from.z, b.to.z, k); b.y = mix(b.from.y, b.to.y, k) + Math.sin(Math.min(1, t * 1.06) * Math.PI) * b.high; if (Math.hypot(b.x - ox, b.z - oz) > .001) b.turn = Math.atan2(b.x - ox, b.z - oz); b.air = Math.min(1, t * 8, (1 - t) * 6 + .15); if (t === 1) { b.air = 0; b.state = 'peck'; b.wait = rand(.5, 3); b.goalY = b.y; } break; }
        // One bird circles and dives past the head; three passes settle the score.
        case 'swoop': { b.time += dt; const c = b.time / 3 % 1, dive = Math.pow(Math.max(0, Math.cos(c * TAU + Math.PI)), 3), a = b.angle + b.time * 2.1, r = mix(8, .5, dive), ox = b.x, oz = b.z, e = Math.min(1, dt * 7); b.x = mix(b.x, p.x + Math.sin(a) * r, e); b.z = mix(b.z, p.z + Math.cos(a) * r, e); b.y = mix(b.y, p.y + mix(5, 1.85, dive), e); b.turn = Math.atan2(b.x - ox, b.z - oz); b.air = 1; if (dive > .95 && !b.hit) { b.hit = true; caw(); if (far(b) < 2.8) player.push?.((p.x - b.x) * 2.2, (p.z - b.z) * 2.2); if (--flock.angry <= 0) { flyTo(b, { x: flock.x, z: flock.z }, 3); hud.toast('까치가 화를 풀었습니다. 다음에는 천천히 다가가세요.', { seconds: 3 }); } } if (dive < .2) b.hit = false; break; }
      }
      if (b.state !== 'fly' && b.state !== 'swoop') settle(b, dt); }
    if (scare) startle(); birdPrompt.set({ distance: nd, visible: !!near && nd < 3.1 && near.state !== 'alert' && player.mode !== 'ride' && !running() });
  }
  function drawBird(b, dt) {
    const herd = herds.magpie, air = b.air || 0, hop = b.state === 'hop' ? Math.abs(Math.sin((b.gait || 0) * TAU / .32)) * .045 : 0, peck = b.state === 'peck' ? Math.max(0, Math.sin(b.t * 1.7) * Math.sin(b.t * 7.3) - .35) * 1.5 : 0, chat = b.state === 'chat' ? Math.sin(b.t * 16) * .12 : 0;
    place(ROOT, null, b.x, b.y, b.z, 0, b.turn, 0, 1.15); place(BODY, ROOT, 0, .105 + hop + air * .03, 0, peck * .75 + air * .3 + chat, 0, b.state === 'swoop' ? .35 : 0); herd.put('body', BODY);
    place(HEAD, BODY, 0, .052, .078, peck * .5 - air * .25 - chat, b.state === 'peck' ? Math.sin(b.t * 2.1) * .5 * (1 - Math.min(1, peck * 3)) : 0, b.state === 'chat' ? .35 * Math.sin(b.t * 3) : 0); herd.put('head', HEAD); for (const s of [-1, 1]) herd.put('eye', place(T, HEAD, s * .0285, .03, .029, 0, s * 1.1));
    const tail = b.state === 'chat' ? Math.sin(b.t * 9) * .3 : Math.sin(b.t * 1.3) * .07; herd.put('tail', place(T, BODY, 0, .006, -.1, air * -.25 + .12 + tail));
    if (air > .02) { b.flap += dt * 17; const f = Math.sin(b.flap) * .85 + .15, w = Math.min(1, air * 1.6); for (const s of [-1, 1]) herd.put('wing', place(T, BODY, s * .035, .03, .012, 0, s * .12, s > 0 ? f : Math.PI - f, w)); }
    if (air < .5) for (const s of [-1, 1]) leg(herd, s * .02, -.045, -.004, 0, .076, b.y + hop);
  }

  /* ---- red squirrels ---- */
  const reds = [];
  const redPrompt = hud.prompt({ text: '도토리 건네기', distance: 99, run: () => { const r = reds.filter(r => r.state !== 'dash').sort((a, b) => far(a) - far(b))[0]; if (!r) return; r.state = 'eat'; r.wait = 5; sound([[0, 1500, 1900, .05], [.09, 1500, 1900, .05], [.2, 1700, 2100, .05]], { type: 'square', gain: .018 }); greet('squirrel', 'squirrel', '청설모'); hud.toast('청설모가 도토리를 받아 들었습니다. 묻은 곳은 곧 잊어버릴 겁니다.', { seconds: 3 }); } }); redPrompt.set({ visible: false });
  // Red squirrels keep close to something they could run behind.
  function shelter(a, b) { const p = player.position; for (let i = 0; i < 5; i++) { const s = around(p.x, p.z, a, b, .3, 2); if (s && world.collides(s.x, s.z, 1.7)) return s; } return null; }
  function thinkRed(r, dt) {
    const d = far(r); r.t += dt; r.wait -= dt; if (r.x === undefined || d > 75) { const s = shelter(r.x === undefined ? 10 : 22, 45); if (s) Object.assign(r, { x: s.x, z: s.z, y: undefined, goalY: undefined, state: 'look', wait: rand(1, 4) }); if (r.x === undefined) return; }
    if (r.state !== 'dash' && (running() ? d < 6.5 : d < 1.2 && r.state !== 'eat' || player.mode === 'ride' && d < 9)) { const to = away(r, 11); if (to) { r.to = to; r.state = 'dash'; r.wait = 3; } }
    switch (r.state) {
      case 'look': r.v = 0; if (d < 7) face(r, dt, 2); if (r.wait <= 0) { const q = around(r.x, r.z, 1, 5, .2, 3); if (q && d > 3.5) { r.to = q; r.state = 'trot'; r.wait = 4; } else r.wait = 2; } break;
      case 'trot': if (step(r, r.to, 2.3, dt) !== false || r.wait <= 0) { r.state = 'look'; r.wait = rand(2, 6); } break;
      case 'dash': if (step(r, r.to, 6.8, dt) !== false || r.wait <= 0) { r.state = 'look'; r.wait = 4; } break;
      case 'eat': r.v = 0; face(r, dt); if (r.wait <= 0) { r.to = away(r, 9) || { x: r.x + 1, z: r.z }; r.state = 'dash'; r.wait = 3; } break;
    }
    settle(r, dt);
  }
  function drawRed(r, dt) {
    const herd = herds.squirrel, sit = r.sit = mix(r.sit || 0, r.v < .05 ? 1 : 0, Math.min(1, dt * 9)), phase = (r.gait || 0) * TAU / .55, move = Math.min(1, r.v / 1.5), arc = Math.abs(Math.sin(phase / 2)) * .07 * move, nib = r.state === 'eat' ? Math.sin(r.t * 22) * .1 : 0;
    place(ROOT, null, r.x, r.y, r.z, 0, r.turn, 0, 1.25); place(BODY, ROOT, 0, .078 + arc - .008 * sit, 0, -.95 * sit + Math.cos(phase / 2) * Math.sign(Math.sin(phase / 2)) * .3 * move, 0); herd.put('body', BODY);
    J.set(0, .022, .082).applyMatrix4(BODY); T.copy(ROOT).setPosition(J); place(HEAD, T, 0, 0, 0, nib + .05, sit * Math.sin(r.t * 1.4) * .5 * (r.state === 'eat' ? 0 : 1), 0, 1.25); herd.put('head', HEAD); for (const s of [-1, 1]) herd.put('eye', place(T, HEAD, s * .0235, .021, .031, 0, s * .95));
    herd.put('tail', place(T, BODY, 0, .004, -.092, .95 * sit - move * .75 + Math.sin(r.t * 2.6) * .06, Math.sin(r.t * 1.9) * .08, 0)); const base = r.y;
    for (const s of [-1, 1]) { leg(herd, s * .03, -.03, -.05, -1.1 * sit + Math.sin(phase / 2) * .9 * move, .075, base); J.set(s * .022, -.012, .052).applyMatrix4(BODY); T.copy(ROOT).setPosition(J); herd.put('leg', place(HEAD, T, 0, 0, 0, sit * -1.25 + nib - Math.sin(phase / 2) * .9 * move, -s * .35 * sit, 0, 1.25 * .8)); }
    if (r.state === 'eat') herd.put('nut', place(T, ROOT, 0, .118 + nib * .02, .088, 0, 0, 0, 1));
  }
  for (let i = 0; i < REDS; i++) reds.push({ kind: 'squirrel', v: 0, turn: rand(0, TAU), t: rand(0, 9), state: 'look', wait: 2 });

  /* ---- what others hear about them ---- */
  const CARD = { magpie: ['까치', '낯선 사람을 알아보는 새입니다. 뛰어들면 달아나고, 세 번 놀라게 하면 화를 냅니다.', '잔디밭이나 길가에서 천천히 다가가 보세요.'], squirrel: ['청설모', '귀 끝에 털이 삐죽 난 나무 다람쥐입니다. 도토리를 좋아합니다.', '나무 근처에서 천천히 다가가 보세요.'] };
  function entry(id) { const c = CATS.find(c => c.id === id), k = c ? 'cat' : id; events.emit('codex:entry', { section: '동물 친구', id, name: c ? c.name : CARD[id][0], note: c ? c.note : CARD[id][1], hint: c ? '캠퍼스 어딘가에 사는 고양이입니다. 뛰지 말고 다가가세요.' : CARD[id][2], count: saved.data.met[id] || 0, icon: ICON[k] }); }
  const homes = () => { for (const c of cats) events.emit('animal:home', { id: c.id, kind: 'cat', name: c.name, x: c.home.x, z: c.home.z }); }, cards = () => { for (const c of cats) entry(c.id); entry('magpie'); entry('squirrel'); };
  off.push(events.on('animal:ask', homes), events.on('codex:ask', cards), events.on('animal:call', a => { if (a.kind === 'magpie') { const p = around(a.x, a.z, 5, 11); if (p) gather(p.x, p.z, 0, 4); } })); homes(); cards();

  return {
    animals: { cats, birds, reds },
    update(dt) {
      now += dt; for (const k in herds) herds[k].clear(); for (const c of cats) { thinkCat(c, dt); if (c.y !== undefined && far(c) < (lite ? 60 : 85)) drawCat(c, dt); }
      thinkBirds(dt); for (const b of birds) if (b.y !== undefined && far(b) < 90) drawBird(b, dt);
      let rd = 99; for (const r of reds) { thinkRed(r, dt); if (r.y === undefined) continue; const d = far(r); if (r.state !== 'dash' && r.state !== 'eat') rd = Math.min(rd, d); if (d < (lite ? 45 : 70)) drawRed(r, dt); } redPrompt.set({ distance: rd, visible: rd < 2.9 && player.mode !== 'ride' && !running() });
      for (const k in herds) herds[k].flush(); drift(dt);
    },
    dispose() { for (const f of off) f?.(); for (const c of cats) c.prompt.remove(); birdPrompt.remove(); redPrompt.remove(); for (const k in herds) herds[k].dispose(); for (const h of hearts) h.s.material.dispose(); heart.dispose(); group.removeFromParent(); },
  };
}
function heartTexture() { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); g.fillStyle = '#ff8f86'; g.strokeStyle = '#fff'; g.lineWidth = 5; g.lineJoin = 'round'; g.beginPath(); g.moveTo(32, 54); g.bezierCurveTo(4, 34, 8, 10, 22, 10); g.bezierCurveTo(28, 10, 32, 15, 32, 19); g.bezierCurveTo(32, 15, 36, 10, 42, 10); g.bezierCurveTo(56, 10, 60, 34, 32, 54); g.stroke(); g.fill(); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }
