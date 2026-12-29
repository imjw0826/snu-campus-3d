const bindings = {
  KeyW: 'up',
  ArrowUp: 'up',
  KeyS: 'down',
  ArrowDown: 'down',
  KeyA: 'left',
  ArrowLeft: 'left',
  KeyD: 'right',
  ArrowRight: 'right',
  Space: 'brake',
};

export function controls(toggle, enabled, parent = document.body) {
  const root = document.createElement('div');
  root.className = 'campus-drive';
  root.innerHTML = `<style>
  .campus-drive{position:fixed;inset:0;pointer-events:none;z-index:12;font:500 14px "Pretendard Variable",system-ui,sans-serif;color:#19201e;user-select:none;-webkit-user-select:none}
  .campus-drive [hidden]{display:none!important}
  .campus-drive button{appearance:none;display:flex;align-items:center;justify-content:center;gap:8px;padding:0 18px;min-height:46px;border-radius:999px;border:1px solid #0001;background:#fffffff2;color:inherit;box-shadow:0 2px 10px #12251f1a;font:inherit;white-space:nowrap}
  .campus-drive button{cursor:pointer;pointer-events:auto;touch-action:none;-webkit-touch-callout:none}
  .campus-drive button:active,.campus-drive button[data-held]{transform:scale(.97);background:#ddefe6}
  .campus-drive .drive-bar,.campus-drive .drive-pad{position:absolute;display:flex;gap:8px;bottom:calc(24px + env(safe-area-inset-bottom))}
  .campus-drive .drive-bar{left:50%;transform:translateX(-50%);align-items:center}
  .campus-drive .drive-action{background:#126548;color:white}
  .campus-drive .drive-pad{left:max(16px,env(safe-area-inset-left))}
  .campus-drive .drive-pad:last-child{left:auto;right:max(16px,env(safe-area-inset-right))}
  .campus-drive .drive-pad button{height:68px;min-width:64px;font-size:17px}
  @media(max-width:800px){.campus-drive .drive-bar{bottom:calc(108px + env(safe-area-inset-bottom))}.campus-drive .drive-pad button{min-width:54px;padding:0 12px}}
  @media(max-width:380px){.campus-drive .drive-pad button{min-width:45px;padding:0 7px;font-size:15px}}
  @media(prefers-color-scheme:dark){.campus-drive{color:white}.campus-drive button{background:#18201fee}.campus-drive button[data-held]{background:#286952}}
  </style>
  <div class="drive-bar"><button class="drive-action" hidden></button></div>
  <div class="drive-pad" hidden><button data-key="left" aria-label="왼쪽">←</button><button data-key="right" aria-label="오른쪽">→</button></div>
  <div class="drive-pad" hidden><button data-key="down">후진</button><button data-key="brake">제동</button><button data-key="up">가속</button></div>`;
  parent.append(root);
  const action = root.querySelector('.drive-action');
  const brake = root.querySelector('[data-key=brake]'),
    pads = root.querySelectorAll('.drive-pad'),
    held = new Map(),
    keys = new Set();
  const touch = matchMedia('(any-pointer: coarse)').matches || navigator.maxTouchPoints > 0;
  const controller = new AbortController(),
    options = { signal: controller.signal };
  function interact() {
    if (enabled()) toggle();
  }
  action.onclick = interact;
  for (const b of root.querySelectorAll('[data-key]')) {
    b.onpointerdown = (e) => {
      e.preventDefault();
      b.setPointerCapture(e.pointerId);
      held.set(e.pointerId, b);
      b.dataset.held = '';
    };
    b.onlostpointercapture =
      b.onpointercancel =
      b.onpointerup =
        (e) => {
          held.delete(e.pointerId);
          delete b.dataset.held;
        };
  }
  function reset() {
    keys.clear();
    held.forEach((b) => delete b.dataset.held);
    held.clear();
  }
  window.addEventListener('blur', reset, options);
  document.addEventListener('visibilitychange', reset, options);
  window.addEventListener(
    'keydown',
    (e) => {
      if (
        !enabled() ||
        e.metaKey ||
        e.ctrlKey ||
        e.altKey ||
        e.target.closest?.('input,textarea,select,[contenteditable]')
      )
        return;
      if (e.code === 'KeyE' && !e.repeat) interact();
      if (bindings[e.code]) {
        e.preventDefault();
        keys.add(e.code);
      }
    },
    options,
  );
  window.addEventListener('keyup', (e) => keys.delete(e.code), options);
  function down(k) {
    for (const code of keys) if (bindings[code] === k) return true;
    for (const b of held.values()) if (b.dataset.key === k) return true;
    return false;
  }
  function update(ride, label) {
    root.hidden = !enabled();
    action.hidden = !label;
    if (action.textContent !== label) action.textContent = label;
    for (const pad of pads) pad.hidden = !touch;
    brake.hidden = !ride;
  }
  return {
    down,
    update,
    reset,
    dispose() {
      controller.abort();
      root.remove();
    },
  };
}
