import { icon, node, sound } from '../shared/kit.js?v=20261229-a';

// The reading room, shown inside the pause menu: a seat opens for a moment; take it before the others do.
const SEAT = 'M8 4h8l-1 8H9L8 4ZM7 12h10v3H7zM8 15v5M16 15v5', PERSON = 'M12 4a3.2 3.2 0 1 0 0 6.4A3.2 3.2 0 0 0 12 4ZM5 20c0-4 3-6.5 7-6.5s7 2.5 7 6.5', NEED = 3;
export function readingRoom(root, text, done) {
  const ui = node(`<div class="mi-room"><h3>${text}</h3><p aria-live="polite">노란 자리는 곧 비고, 초록이 되면 앉을 수 있습니다.</p><div class="mi-seats">${Array.from({ length: 20 }, (_, i) => `<button type="button" data-i="${i}" aria-label="${i + 1}번 자리, 사용 중">${icon(PERSON, 'is-person')}${icon(SEAT, 'is-chair')}<small>${i + 1}</small></button>`).join('')}</div><footer><span class="mi-dots">${'<i></i>'.repeat(NEED)}</span></footer></div>`);
  root.append(ui); const seats = [...ui.querySelectorAll('.mi-seats button')], line = ui.querySelector('p'), dots = [...ui.querySelectorAll('.mi-dots i')]; let open = -1, got = 0, timer = 0, over = false, last = -1;
  const say = t => { line.textContent = t; }, close = () => { over = true; clearTimeout(timer); ui.remove(); };
  const name = (i, free) => seats[i].setAttribute('aria-label', `${i + 1}번 자리, ${free ? '비었음' : '사용 중'}`);
  function shut(i) { seats[i].classList.remove('is-free', 'is-leaving'); name(i, false); }
  function next() {
    if (over) return; let i; do i = Math.floor(Math.random() * seats.length); while (i === last); last = i; seats[i].classList.add('is-leaving');
    timer = setTimeout(() => { seats[i].classList.replace('is-leaving', 'is-free'); name(i, true); open = i; sound([[0, 900, 1100, .07]], { gain: .04 });
      timer = setTimeout(() => { open = -1; shut(i); say('다른 분이 먼저 앉았습니다. 다시 살펴보세요.'); timer = setTimeout(next, 500); }, 1700 - got * 250); }, 550 + Math.random() * 700);
  }
  ui.onclick = e => {
    const b = e.target.closest('[data-i]'); if (!b || over) return; const i = +b.dataset.i;
    if (i !== open) { b.animate?.([{ transform: 'translateX(-3px)' }, { transform: 'translateX(3px)' }, { transform: 'none' }], 160); say(b.classList.contains('is-leaving') ? '아직 짐을 싸고 있습니다. 조금만 기다리세요.' : '사용 중인 자리입니다.'); return; }
    clearTimeout(timer); open = -1; shut(i); dots[got].className = 'is-on'; got++; sound([[0, 700, 700, .09], [.08, 1050, 1050, .14]]);
    if (got === NEED) { b.classList.add('is-mine'); say('앉았습니다. 여기는 이제 내 자리입니다.'); over = true; timer = setTimeout(done, 900); }
    else { say(got === 1 ? '콘센트가 없네요. 더 좋은 자리를 찾아봅시다.' : '바로 옆이 출입문입니다. 한 자리만 더 볼까요?'); timer = setTimeout(next, 500); }
  };
  timer = setTimeout(next, 900); return close;
}
