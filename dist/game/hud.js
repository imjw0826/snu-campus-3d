import { NAME, CREDITS } from './config.js?v=20261229-a';

const svg = d => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
const ICON = { pause: 'M9 5v14M15 5v14', jump: 'M12 20V6M6 11.5 12 5.5l6 6', brake: 'M7 7h10v10H7z', day: 'M12 7.5a4.5 4.5 0 1 0 0 9 4.5 4.5 0 0 0 0-9ZM12 2.5v2M12 19.5v2M4.2 4.2l1.5 1.5M18.3 18.3l1.5 1.5M2.5 12h2M19.5 12h2M4.2 19.8l1.5-1.5M18.3 5.7l1.5-1.5' };
const el = (tag, name, html = '') => { const e = document.createElement(tag); if (name) e.className = name; e.innerHTML = html; return e; };
const text = (node, value) => { if (node.textContent !== value) node.textContent = value; };
const TIMES = [['day', '낮'], ['sunset', '노을'], ['night', '밤']];

// Everything drawn over the game: quiet by default, and with room for features.
export class Hud {
  constructor(root, game) {
    this.root = root; this.game = game; this.tabs = []; this.prompts = new Set(); this.toasts = 0; this.open = false;
    root.innerHTML = `<div class="g-top"><div class="g-place"><strong></strong></div><div class="g-slot" data-slot="objective"></div></div>
<div class="g-slot" data-slot="map"></div>
<div class="g-foot"><div class="g-toasts" role="status" aria-live="polite"></div><div class="g-slot" data-slot="status"></div><button class="g-prompt" type="button" hidden><kbd>E</kbd><span></span></button><div class="g-hint"></div></div>
<div class="g-stick" aria-hidden="true"><i></i></div>
<div class="g-pads"><button class="g-pad is-main" type="button" data-pad="jump" aria-label="점프">${svg(ICON.jump)}</button></div>
<button class="g-pause" type="button" aria-label="일시정지">${svg(ICON.pause)}</button>
<div class="g-fps" hidden></div>
<div class="g-menu" role="dialog" aria-modal="true" aria-label="일시정지" hidden><div class="g-sheet"><header><strong>${NAME}</strong><button class="g-resume" type="button">계속하기<kbd>Esc</kbd></button></header><nav role="tablist" aria-label="메뉴"></nav><section role="tabpanel" tabindex="-1"></section></div></div>`;
    const $ = s => root.querySelector(s); this.place = $('.g-place strong'); this.menu = $('.g-menu'); this.nav = $('nav'); this.panel = $('section'); this.stick = $('.g-stick'); this.button_ = $('.g-prompt'); this.hint = $('.g-hint'); this.fps = $('.g-fps'); this.box = $('.g-toasts');
    $('.g-pause').onclick = () => game.pause(); $('.g-resume').onclick = () => game.resume(); this.button_.onclick = () => game.input.press('use');
    this.menu.addEventListener('keydown', e => this.keys(e));
    this.tab({ id: 'controls', label: '조작법', order: 80, render: e => this.controls(e) }); this.tab({ id: 'settings', label: '설정', order: 85, render: e => this.settings(e) }); this.tab({ id: 'about', label: '정보', order: 90, render: e => this.about(e) });
  }
  // The part features may use.
  get api() {
    return this.shared ||= { toast: (t, o) => this.toast(t, o), prompt: o => this.prompt(o), slot: n => this.root.querySelector(`[data-slot="${n}"]`), button: o => this.pad(o), tab: o => this.tab(o), openMenu: id => this.game.pause(id), closeMenu: () => this.game.resume() };
  }
  setTouch(on) { this.root.classList.toggle('is-touch', on); if (this.hinting) this.welcome(); if (this.open && this.current?.id === 'controls') this.select('controls'); }
  toast(value, { seconds = 3 } = {}) {
    const t = el('p', 'g-toast'); t.textContent = value; this.box.append(t); while (this.box.children.length > 3) this.box.firstChild.remove();
    setTimeout(() => { t.classList.add('is-leaving'); setTimeout(() => t.remove(), 260); }, seconds * 1000);
  }
  prompt({ text = '', distance = 0, visible = true, run }) { const p = { text, distance, visible, run, set: o => Object.assign(p, o), remove: () => this.prompts.delete(p) }; this.prompts.add(p); return p; }
  pad({ id, label, icon, action }) {
    const b = el('button', 'g-pad', icon ? (icon.trim().startsWith('<') ? icon : svg(icon)) : ''); b.type = 'button'; if (id) b.dataset.pad = id; b.setAttribute('aria-label', label); if (!icon) b.textContent = label;
    this.root.querySelector('.g-pads').prepend(b); this.game.input.pad(b, action); return { element: b, remove: () => b.remove() };
  }
  tab(o) { const t = { order: 50, ...o }; this.tabs.push(t); this.tabs.sort((a, b) => a.order - b.order); if (this.open) this.rail(); return { remove: () => { this.tabs = this.tabs.filter(x => x !== t); if (this.current === t) this.select(this.tabs[0].id); else if (this.open) this.rail(); } }; }
  // On a vehicle the jump button is the brake.
  riding(on) { const b = this.root.querySelector('[data-pad=jump]'); b.innerHTML = svg(on ? ICON.brake : ICON.jump); b.setAttribute('aria-label', on ? '브레이크' : '점프'); if (on || this.hinting) this.welcome(on); }
  welcome(ride = !!this.game.player.seat) {
    clearTimeout(this.hinting); const touch = this.game.input.touch;
    if (ride) this.hint.innerHTML = touch ? '<span>왼쪽을 끌어 운전</span><span>네모 버튼 브레이크</span>' : '<span><kbd>W</kbd><kbd>S</kbd>앞뒤</span><span><kbd>A</kbd><kbd>D</kbd>방향</span><span><kbd>Space</kbd>브레이크</span><span><kbd>E</kbd>내리기</span>';
    else this.hint.innerHTML = touch ? '<span>왼쪽을 끌어 이동</span><span>끝까지 밀면 달리기</span><span>오른쪽을 끌어 둘러보기</span>' : '<span><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd>이동</span><span>마우스 둘러보기</span><span><kbd>Shift</kbd>달리기</span><span><kbd>Space</kbd>점프</span><span><kbd>Esc</kbd>메뉴</span>';
    this.hint.classList.add('is-on'); this.hinting = setTimeout(() => { this.hint.classList.remove('is-on'); this.hinting = 0; }, ride ? 6000 : 11000);
  }
  update(input) {
    let best = null; for (const p of this.prompts) if (p.visible && (!best || p.distance < best.distance)) best = p;
    if (best) text(this.button_.lastElementChild, best.text); if (this.button_.hidden === !!best) this.button_.hidden = !best;
    if (input.pressed('use')) { input.take('use'); if (best) try { best.run?.(); } catch (e) { console.error(e); } }
  }
  /* ---------- pause menu ---------- */
  show(id) { this.open = true; this.menu.hidden = false; this.before = document.activeElement; this.select(id && this.tabs.some(t => t.id === id) ? id : this.tabs[0].id); this.menu.querySelector('.g-resume').focus({ preventScroll: true }); }
  hide() { this.open = false; this.close?.(); this.close = null; this.current = null; this.panel.replaceChildren(); this.menu.hidden = true; if (this.menu.contains(document.activeElement)) document.activeElement.blur(); }
  rail() { this.nav.replaceChildren(...this.tabs.map(t => { const b = el('button'); b.type = 'button'; b.textContent = t.label; b.setAttribute('role', 'tab'); b.setAttribute('aria-selected', t === this.current); b.tabIndex = t === this.current ? 0 : -1; b.onclick = () => this.select(t.id, true); return b; })); }
  select(id, focus) {
    this.close?.(); this.close = null; this.current = this.tabs.find(t => t.id === id); this.panel.replaceChildren(); this.panel.scrollTop = 0; this.panel.dataset.tab = id; this.panel.setAttribute('aria-label', this.current.label); this.rail();
    try { const done = this.current.render(this.panel); if (typeof done === 'function') this.close = done; } catch (e) { console.error(e); this.panel.textContent = '이 화면을 열지 못했습니다.'; }
    if (focus) this.nav.querySelector('[aria-selected=true]').focus({ preventScroll: true });
  }
  keys(e) {
    if (e.target.closest('nav') && /^Arrow/.test(e.key)) { const i = this.tabs.indexOf(this.current), n = this.tabs.length; e.preventDefault(); this.select(this.tabs[(i + (/Down|Right/.test(e.key) ? 1 : n - 1)) % n].id, true); return; }
    if (e.key !== 'Tab') return; const all = [...this.menu.querySelectorAll('button,a[href],input,select,[tabindex="0"]')].filter(x => x.tabIndex >= 0 && x.offsetParent), first = all[0], last = all.at(-1);
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); } else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }
  controls(root) {
    const rows = this.game.input.touch ? [['왼쪽 화면 끌기', '이동. 끝까지 밀면 달리기'], ['오른쪽 화면 끌기', '둘러보기'], ['화살표 버튼', '점프. 탈것에서는 브레이크'], ['가운데 아래 버튼', '타기, 말 걸기']] : [['W A S D', '이동'], ['Shift', '달리기'], ['Space', '점프. 탈것에서는 브레이크'], ['E', '타기, 말 걸기'], ['마우스', '둘러보기'], ['휠', '가까이, 멀리'], ['V', '시점 바꾸기'], ['Esc', '메뉴']];
    root.append(el('h2', '', '조작법'), el('dl', 'g-rows', rows.map(([k, v]) => `<div><dt>${this.game.input.touch ? k : k.split(' ').map(x => `<kbd>${x}</kbd>`).join('')}</dt><dd>${v}</dd></div>`).join('')));
  }
  settings(root) {
    const g = this.game, s = g.settings, box = el('div', 'g-rows', `<div><span id="g-t">시간대</span><div class="g-choice" role="group" aria-labelledby="g-t">${TIMES.map(([id, l]) => `<button type="button" data-time="${id}" aria-pressed="${g.world.time === id}">${l}</button>`).join('')}</div></div>
<div><span id="g-v">시점 거리</span><div class="g-choice" role="group" aria-labelledby="g-v">${['가까이', '멀리', '1인칭'].map((l, i) => `<button type="button" data-view="${i}" aria-pressed="${g.camera.view === i}">${l}</button>`).join('')}</div></div>
<label><span>시점 감도</span><input type="range" min="0.4" max="2" step="0.1" value="${s.sensitivity}" data-set="sensitivity"></label>
<label><span>시점 상하 반전</span><input class="switch" type="checkbox" role="switch" data-set="invert" ${s.invert ? 'checked' : ''}></label>
<label><span>고화질<small>느리면 꺼 주세요</small></span><input class="switch" type="checkbox" role="switch" data-set="quality" ${g.viewer.hq ? 'checked' : ''}></label>`);
    const press = (kind, value) => box.querySelectorAll(`[data-${kind}]`).forEach(b => b.setAttribute('aria-pressed', b.dataset[kind] === String(value)));
    box.onclick = e => { const b = e.target.closest('[data-time],[data-view]'); if (!b) return; if (b.dataset.time) { g.setTime(b.dataset.time); press('time', b.dataset.time); } else { g.camera.view = +b.dataset.view; g.camera.zoom = 1; press('view', b.dataset.view); } };
    box.oninput = e => { const k = e.target.dataset.set; if (k === 'quality') g.viewer.setQuality(e.target.checked); else if (k) { s[k] = k === 'invert' ? e.target.checked : +e.target.value; g.save(); } };
    const acts = el('div', 'g-acts', '<button type="button">정문으로 가기</button><button type="button">첫 화면으로</button>'); acts.children[0].onclick = () => { g.home(); g.resume(); }; acts.children[1].onclick = () => g.exit();
    root.append(el('h2', '', '설정'), box, acts);
  }
  about(root) {
    root.append(el('h2', '', '정보'), el('p', '', '학생이 만든 비공식 게임입니다. 서울대학교 공식 서비스가 아닙니다.'), el('p', '', '건물과 지형은 공개 지도와 사진을 참고해 만들었고, 보이지 않는 면과 치수, 사람과 차의 위치는 추정입니다. 진행 상황과 설정은 이 기기에만 저장합니다.'),
      el('h3', '', '출처'), el('dl', 'g-rows', CREDITS.map(([what, who, license, url]) => `<div><dt>${what}</dt><dd><a href="${url}" target="_blank" rel="noreferrer">${who}</a><small>${license}</small></dd></div>`).join('')));
  }
}
