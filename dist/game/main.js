import { lite } from '../device.js?v=20261229-a';
import { FEATURES } from './config.js?v=20261229-a';
import { createEvents } from './events.js?v=20261229-a';
import { createInput } from './input.js?v=20261229-a';
import { createWorld } from './world.js?v=20261229-a';
import { FollowCamera } from './camera.js?v=20261229-a';
import { Player } from './player.js?v=20261229-a';
import { Character, loadCharacter } from './character.js?v=20261229-a';
import { Hud } from './hud.js?v=20261229-a';

const KEY = 'gwanak:settings', query = new URLSearchParams(location.search);
const read = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };
// ?features=vehicles,map tries features that are not on the list yet.
const wanted = () => [...new Set([...FEATURES, ...(query.get('features') || '').split(',')])].filter(n => /^[a-z][a-z-]*$/.test(n));
const factory = name => 'create' + name.split('-').map(s => s[0].toUpperCase() + s.slice(1)).join('');

let parts;
// Fetched while the campus is being built, so the start button answers at once.
export const loadGame = () => parts ||= (async () => {
  const [character, ...modules] = await Promise.all([loadCharacter(), ...wanted().map(name => import(`../features/${name}/index.js?v=20261229-a`).then(m => ({ name, make: m[factory(name)] }), e => { console.warn(`기능 ${name}을(를) 불러오지 못했습니다.`, e); return null; }))]);
  return { character, modules: modules.filter(m => m && (m.make || console.warn(`기능 ${m.name}에 ${factory(m.name)}이(가) 없습니다.`))) };
})().catch(e => { parts = null; throw e; });

export class Game {
  static async start(viewer, root, onExit) { const loaded = await loadGame(), g = new Game(viewer, root, onExit, loaded.character); parts = null; await g.join(loaded.modules); return g; }
  constructor(viewer, root, onExit, character) {
    this.viewer = viewer; this.root = root; this.onExit = onExit; this.settings = { sensitivity: 1, invert: false, ...read() }; this.events = createEvents(); this.features = []; this.off = new AbortController();
    document.body.classList.add('is-playing'); root.hidden = false; viewer.startWalk(null, null); const walker = viewer.walker; walker.driver = dt => this.frame(dt);
    this.world = createWorld(viewer); this.camera = new FollowCamera(walker, this.settings);
    this.hud = new Hud(root, this); this.input = createInput(viewer.renderer.domElement, this.hud.stick, touch => this.hud.setTouch(touch)); this.input.pad(root.querySelector('[data-pad=jump]'), 'jump');
    this.player = new Player(walker, new Character(character), this.events); this.player.moved = h => this.camera.behind(h); viewer.scene.add(this.player.object); this.camera.behind(this.player.heading); this.events.on('player:ride', () => this.hud.riding(true)); this.events.on('player:leave', () => this.hud.riding(false));
    this.ctx = { scene: viewer.scene, camera: walker.camera, renderer: viewer.renderer, lite, player: this.player, world: this.world, input: this.input, hud: this.hud.api, events: this.events };
    const on = (t, type, fn) => t.addEventListener(type, fn, { signal: this.off.signal });
    on(window, 'keydown', e => { if (e.key === 'Escape' && !e.repeat && !e.isComposing) { e.preventDefault(); this.paused ? this.resume() : this.pause(); } });
    // Esc under a locked pointer only frees the pointer, so that is a pause too.
    let locked = false; on(document, 'pointerlockchange', () => { const now = !!document.pointerLockElement; if (locked && !now && !this.paused) this.pause(); locked = now; });
    on(document, 'visibilitychange', () => { if (document.hidden && !this.paused) this.pause(); });
    this.hud.setTouch(this.input.touch); this.input.active = true; this.input.lock(); if (query.has('debug')) { this.meter = { at: performance.now(), n: 0, slow: 0 }; this.hud.fps.hidden = false; window.game = this; }
  }
  async join(modules) {
    for (const { name, make } of modules) try { const part = await make(this.ctx); if (this.gone) { part?.dispose?.(); continue; } this.features.push({ name, part, faults: 0 }); if (name === 'vehicles') this.viewer.traffic.group.visible = false; } catch (e) { console.error(`기능 ${name}을(를) 시작하지 못했습니다.`, e); }
    this.hud.welcome(); this.events.emit('game:start');
  }
  frame(dt) {
    if (this.paused) dt = 0; const { input, player, camera, hud } = this; input.begin();
    if (dt) {
      if (input.pressed('camera')) camera.next(); if (!player.seat) player.walk(dt, input, camera.yaw); hud.update(input);
      // A feature that keeps failing is switched off; the game goes on without it.
      for (const f of this.features) if (f.part?.update) try { f.part.update(dt); f.faults = 0; } catch (e) { if (!f.faults++) console.error(`기능 ${f.name}`, e); if (f.faults > 30) { this.features = this.features.filter(x => x !== f); try { f.part.dispose?.(); } catch { /* already broken */ } hud.toast('일부 기능을 잠시 껐습니다.'); } }
      if (player.seat) player.carry(dt);
    }
    camera.update(dt, player, input.look, input.touch); player.draw(dt, camera.first || camera.reach < .7); input.end(); if (dt) { this.where(dt); if (this.meter) this.measure(); }
  }
  // The name of the place, once it is worth telling.
  where(dt) {
    this.look = (this.look || 0) - dt; if (this.look > 0) return; this.look = .6; const p = this.player.position; let best = null, near = 38;
    for (const q of this.world.places) { if (q.kind === 'bus') continue; const d = Math.hypot(q.x - p.x, q.z - p.z) - (q.kind === 'building' ? 0 : 18); if (d < near) { near = d; best = q; } }
    const name = best?.name || '관악캠퍼스'; if (this.hud.place.textContent !== name) this.hud.place.textContent = name;
  }
  measure() { const q = this.meter, now = performance.now(), ms = now - (q.last || now); q.last = now; q.slow = Math.max(q.slow, ms); if (++q.n < 30) return; const i = this.viewer.renderer.info, r = this.viewer.renderer.getPixelRatio(); this.hud.fps.textContent = `${Math.round(q.n * 1000 / (now - q.at))}fps · 최대 ${Math.round(q.slow)}ms · x${r.toFixed(2)} · ${Math.round(this.player.position.x)}, ${Math.round(this.player.position.z)}`; q.at = now; q.n = 0; q.slow = 0; }
  pause(tab) { if (this.paused) { if (tab) this.hud.select(tab); return; } this.paused = true; this.input.active = false; this.viewer.paused = true; this.root.classList.add('is-paused'); this.hud.show(tab); this.events.emit('game:pause'); }
  resume() { if (!this.paused || this.gone) return; this.paused = false; this.hud.hide(); this.root.classList.remove('is-paused'); this.viewer.paused = false; this.input.active = true; this.input.lock(); this.events.emit('game:resume'); }
  setTime(time) { this.viewer.setTime(time); this.viewer.needsRender = true; this.events.emit('time:change', { time }); }
  home() { const [x, z, yaw] = this.viewer.gateFront(); this.player.teleport(x, z, yaw + Math.PI); }
  save() { try { localStorage.setItem(KEY, JSON.stringify(this.settings)); } catch { /* private mode */ } }
  exit() {
    if (this.gone) return; this.events.emit('game:exit'); this.gone = true; for (const f of this.features.reverse()) try { f.part?.dispose?.(); } catch (e) { console.error(e); }
    if (this.player.seat) this.player.leave(); this.hud.hide(); clearTimeout(this.hud.hinting); this.off.abort(); this.input.dispose(); this.player.character.dispose(); this.events.clear(); this.viewer.walker.driver = null; this.viewer.paused = false;
    this.root.hidden = true; this.root.className = 'g-hud'; this.root.replaceChildren(); document.body.classList.remove('is-playing'); this.onExit();
  }
}
