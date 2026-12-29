import { campus as data, profiles, photos } from './data/map-data.js?v=20261229-a';
import { CampusRenderer } from './renderer.js?v=20261229-a';
import { WalkHud } from './walk-hud.js?v=20261229-a';
import { lite } from './device.js?v=20261229-a';
import { quality } from './look.js?v=20261229-a';
import { loadNative } from './native.js?v=20261229-a';
import { loadGame, Game } from './game/main.js?v=20261229-a';
import { estimatedModels, modelKey } from './building-structures.js?v=20261229-a';

const $ = s => document.querySelector(s);
const $$ = s => document.querySelectorAll(s);
const escapeHtml = value => String(value).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

let game = null, starting = false;
let viewer, hud, selected, scope = 'all', photoIndex = 0;
let renderedId = null, closing = null, enterTimer = 0;

/* ---------- motion helpers ---------- */
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');
const mobile = matchMedia('(max-width: 760px)');
const EASE_OUT = 'cubic-bezier(0.22, 1, 0.36, 1)';
const icon = path => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${path}"/></svg>`;
const ICON = { close: 'M6 6l12 12M18 6 6 18', prev: 'M14.5 6l-6 6 6 6', next: 'M9.5 6l6 6-6 6', out: 'M8 16 16 8M9 8h7v7', walk: 'M13 4.5a1.6 1.6 0 1 0 0-.01M10 21l2-6-2.5-2.5L11 8l3 2 3 1M12 15l3 2 1 4M8 12l1-3 2-1', focus: 'M9 4H4v5m11-5h5v5M4 15v5h5m11-5v5h-5' };

function animate(el, keyframes, options) {
  if (!el || reduceMotion.matches || !el.animate) return null;
  return el.animate(keyframes, { easing: EASE_OUT, ...options });
}
function replay(el, className) {
  el.classList.remove(className); void el.offsetWidth; el.classList.add(className);
}

/* ---------- segmented controls: sliding pill ---------- */
function syncPill(seg, animated = true) {
  const pill = seg.querySelector('.seg-pill'), active = seg.querySelector('button.active');
  if (!pill || !active || !seg.clientWidth) return;
  const left = active.offsetLeft, right = seg.clientWidth - left - active.offsetWidth;
  const previous = parseFloat(pill.style.left);
  if (!animated || Number.isNaN(previous)) pill.classList.add('no-anim');
  else pill.dataset.dir = left > previous ? 'right' : 'left';
  pill.style.left = `${left}px`; pill.style.right = `${right}px`;
  if (pill.classList.contains('no-anim')) { void pill.offsetWidth; pill.classList.remove('no-anim'); }
}
function initSegments() {
  const observer = new ResizeObserver(entries => entries.forEach(entry => syncPill(entry.target, false)));
  $$('.segments').forEach(seg => {
    const pill = document.createElement('span');
    pill.className = 'seg-pill'; pill.setAttribute('aria-hidden', 'true');
    seg.prepend(pill); seg.classList.add('has-pill'); syncPill(seg, false); observer.observe(seg);
  });
}
function setSegment(attribute, value) {
  $$(`[data-${attribute}]`).forEach(el => {
    const on = el.dataset[attribute] === value;
    el.classList.toggle('active', on); el.setAttribute('aria-pressed', on);
  });
  const seg = $(`[data-${attribute}]`).closest('.segments');
  syncPill(seg);
}

/* ---------- building list ---------- */
function displayNumber(b) { return b.number ? b.number.padStart(2, '0') : '—'; }
const photoBased = b => b.modelled && !estimatedModels.has(modelKey(b));
/* 강의실 번호(301-118, 301동 118호, 43-1-101)를 건물 번호와 호수로 나눈다. 건물 번호가 실제로 있을 때만 강의실로 본다. */
function parseRoom(q) {
  const parts = q.replace(/호$/, '').replace(/\s*동\s*/g, '-').replace(/[\s.]+/g, '-').replace(/-+/g, '-').replace(/^-|-$/g, '').split('-');
  if (parts.length < 2 || !parts.every(p => /^b?\d+[a-z]?$/.test(p))) return null;
  const numbers = new Set(data.buildings.map(b => b.number).filter(Boolean));
  for (let k = parts.length - 1; k >= 1; k--) {
    const building = parts.slice(0, k).join('-'), room = parts.slice(k).join('-');
    if (numbers.has(building) && /^b?\d{2,4}[a-z]?$/.test(room)) return { building, room: room.toUpperCase() };
  }
  return null;
}
/* 호수의 앞자리로 층을 짐작한다: 118 → 1층, 1203 → 12층, B101 → 지하 1층 */
function roomFloor(room) {
  const m = /^(B)?(\d{3,4})/.exec(room);
  if (!m) return '';
  const floor = Number(m[2].slice(0, m[2].length - 2));
  if (!floor) return '';
  return m[1] ? `지하 ${floor}층` : `${floor}층`;
}
let roomQuery = null;
function filteredBuildings() {
  const q = $('#search').value.trim().toLowerCase().replace(/동$/, '');
  const exactNumber = /^\d+(?:-\d+)?$/.test(q) && data.buildings.some(b => b.number === q);
  roomQuery = q && !exactNumber ? parseRoom(q) : null;
  const matches = b => !q || (roomQuery ? b.number === roomQuery.building : /^\d+(?:-\d+)?$/.test(q) ? b.number === q : `${b.number} ${b.name}`.toLowerCase().includes(q));
  return data.buildings.filter(b => !b.context && (b.number || b.name !== '이름 미등록 건물') && (scope === 'all' || b.review || photoBased(b)) && matches(b));
}
function roomLabel() {
  if (!roomQuery) return '';
  const floor = roomFloor(roomQuery.room);
  return `${roomQuery.room}호${floor ? ' · ' + floor : ''}`;
}
function listBuildings(entering = false) {
  const filtered = filteredBuildings(), list = $('#building-list'), count = `${filtered.length}개`;
  if ($('#result-count').textContent !== count) { $('#result-count').textContent = count; replay($('#result-count'), 'is-changed'); }
  $('#clear-search').hidden = !$('#search').value;
  list.innerHTML = filtered.length ? filtered.map((b, i) => `<button class="building-row${b.id === selected ? ' active' : ''}" style="--i:${Math.min(i, 14)}" data-id="${escapeHtml(b.id)}" aria-label="${escapeHtml(b.number ? b.number + '동 ' : '')}${escapeHtml(b.name)}${roomQuery ? ' ' + escapeHtml(roomQuery.room) + '호' : ''}" ${b.id === selected ? 'aria-current="true"' : ''}><span class="num">${escapeHtml(displayNumber(b))}</span><span class="row-name">${escapeHtml(b.name)}</span>${roomQuery ? `<span class="row-room" title="층은 호수 앞자리로 짐작한 값입니다">${escapeHtml(roomLabel())}</span>` : ''}${b.review ? '<span class="dot" title="외관 추정 대상"></span>' : b.geometryStatus === 'schematic' ? '<span class="dot schematic" title="위치만 확인 · 윤곽 미확인"></span>' : ''}</button>`).join('') : '<p class="empty"><strong>검색한 건물이 없습니다.</strong><span>건물 번호나 이름을 다시 확인해 주세요. 강의실은 301-118처럼 건물 번호와 호수로 찾을 수 있어요.</span></p>';
  clearTimeout(enterTimer);
  list.classList.toggle('is-entering', entering);
  if (entering) { list.scrollTop = 0; enterTimer = setTimeout(() => list.classList.remove('is-entering'), 1200); }
}
function markActive(reveal = false) {
  for (const row of $$('#building-list .building-row')) {
    const on = row.dataset.id === selected;
    row.classList.toggle('active', on);
    if (on) { row.setAttribute('aria-current', 'true'); if (reveal) row.scrollIntoView({ block: 'nearest' }); }
    else row.removeAttribute('aria-current');
  }
}

/* ---------- inspector ---------- */
function closeInspector() {
  const panel = $('#inspector');
  renderedId = null;
  if (panel.hidden || closing) return;
  const done = () => { closing = null; panel.hidden = true; panel.removeAttribute('data-closing'); };
  const exit = animate(panel, mobile.matches
    ? [{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'translateY(40px)' }]
    : [{ opacity: 1, transform: 'none', filter: 'blur(0)' }, { opacity: 0, transform: 'translateX(16px) scale(.99)', filter: 'blur(2px)' }],
    { duration: 220, easing: 'cubic-bezier(0.4, 0, 1, 1)', fill: 'forwards' });
  if (!exit) return done();
  closing = exit; panel.setAttribute('data-closing', '');
  exit.onfinish = () => { exit.cancel(); done(); };
}
function deselect() {
  selected = null; viewer.select(null); closeInspector(); markActive();
}
function renderInspector() {
  const panel = $('#inspector');
  const b = data.buildings.find(b => b.id === selected);
  if (!b) { closeInspector(); return; }
  const record = photos.buildings.find(p => String(p.number) === (b.number || b.name));
  const images = record?.images || [];
  photoIndex = Math.min(photoIndex, Math.max(0, images.length - 1));
  const photo = images[photoIndex], profile = profiles[b.number];
  const detailed = (b.review || b.modelled) && $('#detail-toggle').checked;
  const estimated = b.modelled && estimatedModels.has(modelKey(b));
  const height = detailed ? b.detailHeight : b.height;
  const flat = viewer.view === '2d';
  const heightSource = { 'OSM 높이': '지도 값', 'OSM 층수 × 3.6m': '지도 층수' }[b.heightBasis];
  const basis = detailed ? '' : heightSource || (b.heightBasis?.startsWith('나무위키') ? '위키 층수' : '');
  const floorNote = b.heightBasis?.includes('지도 ') ? b.heightBasis + '. ' : '';
  const parent = b.parent ? data.buildings.find(p => p.id === b.parent) : null;
  const focusedId = panel.contains(document.activeElement) ? document.activeElement.id : '';
  const scroller = panel.querySelector('.inspector-scroll');
  const keepScroll = renderedId === b.id && scroller ? scroller.scrollTop : 0;
  const wasHidden = panel.hidden || !!closing;
  if (closing) { closing.onfinish = null; closing.cancel(); closing = null; panel.removeAttribute('data-closing'); }

  panel.hidden = false;
  panel.innerHTML = `<div class="inspector-heading"><span class="inspector-number">${escapeHtml(displayNumber(b))}</span><h2>${escapeHtml(b.name)}</h2><button class="icon-button" id="close-inspector" aria-label="건물 정보 닫기">${icon(ICON.close)}</button></div>
<div class="inspector-scroll"><div class="inspector-body">
<div class="inspector-summary${photo ? ' has-photo' : ''}">${photo ? `<div class="photo"><div class="photo-frame"><img src="${escapeHtml(photo.path)}" alt="${escapeHtml(b.number + '동 ' + b.name)} 실제 외관 참고 사진" decoding="async"><span class="photo-count">${photoIndex + 1} / ${images.length}</span></div><div class="photo-nav">${photo.sourcePage ? `<a href="${escapeHtml(photo.sourcePage)}" target="_blank" rel="noreferrer"><span>${escapeHtml(photo.sourceName || '서울대학교 공식 자료')}</span>${icon(ICON.out)}</a>` : `<span class="photo-source">${escapeHtml(photo.sourceName || '보관 사진')}</span>`}${images.length > 1 ? `<div class="photo-buttons"><button id="prev-photo" aria-label="이전 사진">${icon(ICON.prev)}</button><button id="next-photo" aria-label="다음 사진">${icon(ICON.next)}</button></div>` : ''}</div></div>` : ''}<dl class="data-grid"><div><dt>지도 윤곽 면적</dt><dd>${b.area === null ? (parent ? '따로 없음' : '윤곽 미확인') : '약 ' + b.area.toLocaleString('ko-KR') + ' m²'}</dd></div><div><dt>모형 높이</dt><dd>${height.toFixed(1)} m <span class="status${basis && !b.review ? ' is-map' : ''}">${b.review ? '추정' : basis || '추정'}</span></dd></div><div><dt>지반 고도</dt><dd>해발 약 ${Math.round(b.base)} m</dd></div><div><dt>모형</dt><dd>${detailed ? (b.modelled ? (estimated ? '추정 상세 모형' : '사진 참고 상세 모형') : '사진 참고 초안') : b.geometryStatus === 'schematic' ? '임시 상자' : b.parent ? '포함된 건물 윤곽' : b.context ? `캠퍼스 밖 주변 건물입니다. OpenStreetMap 윤곽을 세웠고, 높이는 ${b.heightBasis}입니다.` : b.footprintSource === 'link' ? '연결동 추정 모형' : '지도 윤곽 기본 모형'}</dd></div></dl></div>
<p class="model-note">${escapeHtml(floorNote)}${escapeHtml(b.geometryStatus === 'schematic' ? '공식 지도에서 위치만 확인했습니다. 윤곽 자료가 없어 16 × 12m 임시 상자로 표시하며, 실제 면적·형태를 뜻하지 않습니다.' : parent ? `공식 지도 위치가 ${parent.number ? parent.number + '동 ' : ''}${parent.name}의 지도 윤곽 안에 있어, 그 윤곽을 함께 표시합니다. 따로 나뉜 윤곽 자료는 없습니다.` : b.review ? profile?.note || '외관을 추정한 모형입니다.' : b.modelled ? (estimated ? '건물 윤곽과 주변 건물을 참고해 외관을 추정했습니다. 층수와 치수는 실측값이 아닙니다.' : '사진과 지도를 참고했습니다. 가려진 면과 옥상 설비의 용도·치수는 추정입니다.') : b.footprintSource === 'link' ? `두 건물을 잇는 연결동입니다. 지도에 따로 윤곽이 없어 공식 지도 위치를 지나는 폭 8m 통로로 만들었고, 높이는 ${b.heightBasis}입니다.` : `${b.footprintSource === 'ml' ? '위성사진 기계학습' : 'OpenStreetMap'} 건물 윤곽을 그대로 세운 모형입니다. 높이는 ${b.heightBasis}입니다. 경사지에서는 윤곽을 따라 잰 지반 높이의 중간값에 건물을 세웠습니다. 창·지붕·입구는 건물 종류에 맞춘 일반 외관이라 실제 모습과 다를 수 있습니다.`)}${b.number === '7' && b.review ? '<strong class="notice">증축 공사 중 · 기존 외관 기준</strong>' : ''}</p>
${profile?.structureFeatures ? `<ul class="structure-features">${profile.structureFeatures.map(item => `<li>${escapeHtml(item)}</li>`).join('')}</ul><div class="facade-actions"><button class="button outline" id="front-building" ${flat ? 'disabled' : ''}>정면 구조 보기</button><button class="button outline" id="side-building" ${flat ? 'disabled' : ''}>측면 구조 보기</button></div>` : ''}
<div class="model-actions"><button class="button primary" id="walk-here">${icon(ICON.walk)}여기서 걷기</button><button class="button outline" id="focus-building">${icon(ICON.focus)}가까이 보기</button><a class="button outline" href="${escapeHtml(record?.sourcePage || b.officialSource || b.source)}" target="_blank" rel="noreferrer">건물 자료${icon(ICON.out)}</a></div>
</div></div>`;

  /* photo: skeleton sheen until the image has decoded, then cross-fade in */
  const img = panel.querySelector('.photo-frame img');
  if (img) {
    const frame = img.parentElement;
    const reveal = () => requestAnimationFrame(() => frame.classList.add('is-loaded'));
    img.addEventListener('error', () => frame.classList.add('is-error'));
    if (img.complete && img.naturalWidth) reveal(); else img.addEventListener('load', reveal);
  }

  /* motion: panel reveal on open, content swap when another building is picked */
  if (wasHidden) {
    animate(panel, mobile.matches
      ? [{ opacity: 0, transform: 'translateY(100px)' }, { opacity: 1, transform: 'none' }]
      : [{ opacity: 0, transform: 'translateX(30px)', filter: 'blur(2px)' }, { opacity: 1, transform: 'none', filter: 'blur(0)' }],
      { duration: 400 });
  } else if (renderedId !== b.id) {
    animate(panel.querySelector('.inspector-body'), [{ opacity: 0, transform: 'translateX(8px)', filter: 'blur(3px)' }, { opacity: 1, transform: 'none', filter: 'blur(0)' }], { duration: 250 });
    animate(panel.querySelector('.inspector-heading'), [{ opacity: 0 }, { opacity: 1 }], { duration: 250 });
  }
  if (keepScroll) panel.querySelector('.inspector-scroll').scrollTop = keepScroll;
  renderedId = b.id;

  $('#close-inspector').onclick = deselect;
  $('#focus-building').onclick = () => viewer.focus(b, true);
  $('#walk-here').onclick = () => startWalk(b);
  $('#walk-here').hidden = !viewer.ground.inFine(...b.center, 30);
  const showFacade = side => { $('#detail-toggle').checked = true; viewer.setDetail(true); viewer.facade(b, side); renderInspector(); };
  if ($('#front-building')) $('#front-building').onclick = () => showFacade(false);
  if ($('#side-building')) $('#side-building').onclick = () => showFacade(true);
  if ($('#prev-photo')) $('#prev-photo').onclick = () => { photoIndex = (photoIndex + images.length - 1) % images.length; renderInspector(); };
  if ($('#next-photo')) $('#next-photo').onclick = () => { photoIndex = (photoIndex + 1) % images.length; renderInspector(); };
  if (focusedId) document.getElementById(focusedId)?.focus({ preventScroll: true });
}

/* ---------- selection, scope, view ---------- */
function selectBuilding(id) {
  selected = id; photoIndex = 0; viewer.select(id); markActive(true); renderInspector();
  const b = data.buildings.find(b => b.id === id);
  viewer.focus(b, true); closeSidebar(false);
}
function setScope(value) {
  const changed = scope !== value || !!$('#search').value;
  scope = value; setSegment('scope', value);
  $('#search').value = ''; selected = null; listBuildings(changed);
  viewer.reset(value);
  viewer.select(null); closeInspector(); closeSidebar(false);
}
function setView(view) {
  setSegment('view', view);
  viewer.setView(view); viewer.select(selected);
  $('.map-legend').hidden = view !== '2d';
  $('#detail-toggle').disabled = view === '2d';
  renderInspector();
}

/* ---------- loading progress ---------- */
const STEPS = { '건물을 세우는 중': 30, '지형을 만드는 중': 58, '길과 보도를 까는 중': 68, '나무와 벤치를 놓는 중': 82, '하늘과 사람을 부르는 중': 92, '준비 완료': 100 };
function progress(text) {
  const value = STEPS[text]; $('#loading-step').textContent = text; if (value === undefined) return;
  $('#loading-percent').textContent = `${value}%`; const bar = $('#loading-bar'); bar.setAttribute('aria-valuenow', value); bar.classList.add('is-known'); bar.style.setProperty('--at', value / 100);
}

/* ---------- game ---------- */
// The start screen: a slow look at the main gate behind the buttons.
function showIntro() { document.body.classList.remove('is-walking'); document.body.classList.add('is-intro'); hud.hide(); viewer.startWalk(null, null, true); }
async function startGame() {
  if (game || starting) return; starting = true; const button = $('#intro-play'); button.disabled = true;
  try { await loadGame(); document.body.classList.remove('is-intro'); game = await Game.start(viewer, $('#game-hud'), () => { game = null; showIntro(); }); }
  catch (error) { console.error(error); document.body.classList.remove('is-playing'); showIntro(); $('.intro-note').textContent = '게임을 시작하지 못했습니다. 인터넷 연결을 확인하고 다시 눌러 주세요.'; }
  finally { starting = false; button.disabled = false; }
}

/* ---------- on-foot mode ---------- */
function startWalk(b) {
  document.body.classList.remove('is-intro');
  selected = null; closeInspector(); markActive(); closeSidebar(false);
  setSegment('view', '3d'); $('#detail-toggle').checked = true; $('#detail-toggle').disabled = false;
  document.body.classList.add('is-walking');
  viewer.startWalk(b, walker => hud.update(walker)); hud.show();
}
function stopWalk() {
  if (!viewer.walking) return;
  document.body.classList.remove('is-walking', 'is-intro'); hud.hide(); viewer.stopWalk();
}

/* ---------- mobile sidebar (sheet) ---------- */
function openSidebar() {
  $('#sidebar').classList.add('open'); $('#open-list').setAttribute('aria-expanded', 'true');
  if (mobile.matches) $('#close-list').focus({ preventScroll: true });
}
function closeSidebar(restoreFocus = true) {
  const sidebar = $('#sidebar'), wasOpen = sidebar.classList.contains('open');
  sidebar.classList.remove('open'); $('#open-list').setAttribute('aria-expanded', 'false');
  if (wasOpen && restoreFocus && mobile.matches) $('#open-list').focus({ preventScroll: true });
}

/* ---------- loading and error states ---------- */
function hideLoading() {
  $('#intro-actions').hidden = false;
  const loading = $('#loading');
  const fade = animate(loading, [{ opacity: 1 }, { opacity: 0 }], { duration: 250, easing: 'ease-in-out', fill: 'forwards' });
  if (!fade) { loading.hidden = true; return; }
  fade.onfinish = () => { loading.hidden = true; fade.cancel(); };
}
function showError(text = '인터넷 연결과 브라우저의 WebGL 지원 여부를 확인한 뒤 새로고침해 주세요.') {
  $('#loading').hidden = true; document.body.classList.remove('is-intro');
  $('#building-list').innerHTML = '';
  const box = $('#map-error');
  box.hidden = false;
  box.innerHTML = '<div class="error-card"><span class="error-icon" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="M12 8v5M12 16.4v.2M10.3 3.9 2.6 17.2A2 2 0 0 0 4.3 20.2h15.4a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/></svg></span><strong>지도를 불러오지 못했습니다.</strong><p>' + text + '</p><button class="button primary" id="retry">다시 시도</button></div>';
  $('#retry').onclick = () => location.reload();
  animate(box.firstElementChild, [{ opacity: 0, transform: 'translateY(8px) scale(.97)' }, { opacity: 1, transform: 'none' }], { duration: 260 });
}

async function init() {
  for (const rec of photos.buildings) { const b = data.buildings.find(b => b.review && b.number === String(rec.number)); if (b && rec.officialName) b.name = rec.officialName; }
  await loadNative();
  viewer = new CampusRenderer($('#map'), $('#labels'), data, profiles, selectBuilding);
  // A phone may take the graphics back when memory runs short; the page has to start again then.
  viewer.renderer.domElement.addEventListener('webglcontextlost', () => { game?.exit(); document.body.classList.remove('is-walking', 'is-intro'); hud?.hide(); showError('기기의 그래픽 메모리가 부족해 화면이 멈췄습니다. 다른 앱이나 탭을 닫고 다시 시도해 주세요.'); });
  loadGame().catch(() => {}); // the button tries again
  await viewer.build(progress);
  hud = new WalkHud($('#walk-hud'), viewer, viewer.site, stopWalk); listBuildings(true);
  // The start screen is the campus itself: a slow look at the main gate.
  $('#intro-play').onclick = startGame; $('#intro-walk').onclick = () => startWalk(null); $('#intro-map').onclick = () => { stopWalk(); setScope('all'); };
  progress('하늘과 사람을 부르는 중'); viewer.startWalk(null, null, true); await Promise.race([Promise.all([viewer.prepare(), loadGame().catch(() => {})]), new Promise(r => setTimeout(r, 4000))]); progress('준비 완료'); hideLoading(); document.body.classList.add('is-ready');
  $('#walk').disabled = false; $('#walk').onclick = () => startWalk(null);
  $('#building-list').addEventListener('click', e => { const row = e.target.closest('[data-id]'); if (row) selectBuilding(row.dataset.id); });
  $('#search').addEventListener('input', () => listBuildings());
  // 결과가 하나뿐이면 Enter로 바로 그 건물을 연다(강의실 번호 검색에 편하다).
  $('#search').addEventListener('keydown', e => {
    if (e.key !== 'Enter' || e.isComposing) return;
    const found = filteredBuildings();
    if (found.length === 1) { e.preventDefault(); selectBuilding(found[0].id); }
  });
  $('#clear-search').onclick = () => { $('#search').value = ''; listBuildings(); $('#search').focus(); };
  $$('[data-scope]').forEach(el => el.onclick = () => setScope(el.dataset.scope));
  $$('[data-view]').forEach(el => el.onclick = () => setView(el.dataset.view));
  $('#detail-toggle').onchange = e => { viewer.setDetail(e.target.checked); viewer.select(selected); renderInspector(); };
  $('#quality-toggle').checked = quality.high;
  $('#quality-toggle').onchange = e => viewer.setQuality(e.target.checked);
  $('#zoom-in').onclick = () => viewer.zoom(1.35);
  $('#zoom-out').onclick = () => viewer.zoom(1 / 1.35);
  $('#north').onclick = () => viewer.north();
  $('#reset-view').onclick = () => setScope('all');
  document.addEventListener('keydown', e => {
    if (game || starting) return;
    if (viewer.walking) { if (e.key === 'Escape') stopWalk(); else if (e.key === 'Enter' && document.body.classList.contains('is-intro') && document.activeElement === document.body) startGame(); return; }
    if (e.key === 'Escape') { closeSidebar(); deselect(); }
    else if (e.key === '/' && !e.metaKey && !e.ctrlKey && !e.altKey && !/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName || '')) {
      e.preventDefault(); if (mobile.matches) openSidebar(); $('#search').focus(); $('#search').select();
    }
  });
}

initSegments();
$('.map-legend').hidden = true;
$('#open-list').onclick = openSidebar;
$('#close-list').onclick = () => closeSidebar();
$('#scrim').onclick = () => closeSidebar();
init().catch(error => { console.error(error); showError(); });
