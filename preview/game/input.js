// Keyboard, mouse and touch end up as the same moves and named actions.
const KEYS = { run: ['ShiftLeft', 'ShiftRight'], jump: ['Space'], use: ['KeyE'], map: ['KeyM'], camera: ['KeyV'] };
const MOVE = { KeyW: [0, 1], ArrowUp: [0, 1], KeyS: [0, -1], ArrowDown: [0, -1], KeyA: [-1, 0], ArrowLeft: [-1, 0], KeyD: [1, 0], ArrowRight: [1, 0] };
const REACH = 52; // how far a thumb travels for full speed, in px

export function createInput(el, stick, onMode) {
  const down = new Set(), fresh = new Set(), pads = new Map(), actions = new Map(Object.entries(KEYS)), move = { x: 0, y: 0 }, look = { x: 0, y: 0, wheel: 0 }, off = new AbortController(), on = (t, type, fn, more) => t.addEventListener(type, fn, { signal: off.signal, ...more });
  const knob = stick.firstElementChild; let active = false, touch = matchMedia('(pointer: coarse)').matches, thumb = null, eye = null, tilt = [0, 0];
  const mode = value => { if (touch !== value) { touch = value; onMode(touch); } };
  const typing = e => /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.target.isContentEditable;
  const release = () => { down.clear(); fresh.clear(); pads.clear(); drop(); eye = null; look.x = look.y = look.wheel = 0; };
  function drop() { thumb = null; tilt = [0, 0]; stick.classList.remove('is-held'); stick.style.translate = knob.style.translate = ''; }

  on(window, 'keydown', e => {
    if (!active || typing(e) || e.metaKey || e.ctrlKey || e.altKey) return;
    const named = [...actions].filter(([, codes]) => codes.includes(e.code)); if (!named.length && !MOVE[e.code]) return;
    e.preventDefault(); mode(false); if (e.repeat) return; down.add(e.code); for (const [name] of named) fresh.add(name);
  });
  on(window, 'keyup', e => down.delete(e.code)); on(window, 'blur', release);

  on(el, 'pointerdown', e => {
    if (!active) return; const finger = e.pointerType === 'touch'; if (finger) mode(true);
    // Left thumb walks, wherever it lands; any other finger looks around.
    const r = el.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    if (finger && !thumb && x < r.width * .42 && y > r.height * .3) {
      const home = stick.getBoundingClientRect(); thumb = { id: e.pointerId, x: e.clientX, y: e.clientY }; stick.classList.add('is-held');
      stick.style.translate = `${e.clientX - home.left - home.width / 2}px ${e.clientY - home.top - home.height / 2}px`;
    } else if (!eye) eye = { id: e.pointerId, x: e.clientX, y: e.clientY };
    try { el.setPointerCapture(e.pointerId); } catch { /* the finger is already gone */ }
    if (e.pointerType === 'mouse') lock();
  });
  on(el, 'pointermove', e => {
    if (!active) return;
    if (document.pointerLockElement === el) { look.x += e.movementX * .0023; look.y += e.movementY * .0023; return; }
    if (thumb?.id === e.pointerId) {
      const dx = e.clientX - thumb.x, dy = e.clientY - thumb.y, far = Math.hypot(dx, dy), k = far > REACH ? REACH / far : 1;
      tilt = [dx * k / REACH, -dy * k / REACH]; knob.style.translate = `${dx * k}px ${dy * k}px`;
    } else if (eye?.id === e.pointerId) { const s = e.pointerType === 'touch' ? .0058 : .0046; look.x += (e.clientX - eye.x) * s; look.y += (e.clientY - eye.y) * s; eye.x = e.clientX; eye.y = e.clientY; }
  });
  for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) on(el, type, e => { if (thumb?.id === e.pointerId) drop(); if (eye?.id === e.pointerId) eye = null; });
  on(el, 'wheel', e => { if (active) { e.preventDefault(); look.wheel += Math.sign(e.deltaY); } }, { passive: false });
  // Safari would otherwise zoom the page under two thumbs.
  for (const type of ['gesturestart', 'gesturechange', 'dblclick']) on(document, type, e => { if (active) e.preventDefault(); }, { passive: false });

  function lock() { if (!touch && document.pointerLockElement !== el) el.requestPointerLock?.()?.catch?.(() => {}); }
  const held = name => pads.get(name) > 0 || (actions.get(name) || []).some(code => down.has(code));
  return {
    move, held, pressed: name => fresh.has(name), get touch() { return touch; },
    bind(name, codes) { actions.set(name, codes); return () => actions.delete(name); },
    // Everything below is for the game itself, not for features.
    look, lock, press(name) { fresh.add(name); }, take(name) { fresh.delete(name); },
    // An on-screen button that works like a key.
    pad(button, name) {
      const ids = new Set(), up = e => { if (ids.delete(e.pointerId)) { pads.set(name, Math.max(0, (pads.get(name) || 0) - 1)); button.classList.remove('is-held'); } };
      button.addEventListener('pointerdown', e => { if (!active) return; e.preventDefault(); ids.add(e.pointerId); pads.set(name, (pads.get(name) || 0) + 1); fresh.add(name); button.classList.add('is-held'); try { button.setPointerCapture(e.pointerId); } catch { /* gone */ } });
      for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) button.addEventListener(type, up);
    },
    begin() {
      let x = tilt[0], y = tilt[1]; for (const code of down) if (MOVE[code]) { x += MOVE[code][0]; y += MOVE[code][1]; }
      const l = Math.hypot(x, y); if (l < .12) x = y = 0; else if (l > 1) { x /= l; y /= l; } move.x = x; move.y = y;
      // On touch, pushing the stick to its rim runs.
      this.rim = !!thumb && l > .94;
    },
    end() { fresh.clear(); look.x = look.y = look.wheel = 0; },
    set active(value) { active = value; if (!value) { release(); move.x = move.y = 0; if (document.pointerLockElement === el) document.exitPointerLock(); } }, get active() { return active; },
    dispose() { this.active = false; off.abort(); },
  };
}
