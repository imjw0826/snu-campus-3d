export function motor(events) {
  let audio,
    osc,
    gain,
    muted = false;
  function unlock() {
    const Context = window.AudioContext || window.webkitAudioContext;
    if (!Context || muted) return;
    if (!audio) {
      audio = new Context();
      gain = audio.createGain();
      gain.gain.value = 0;
      osc = audio.createOscillator();
      osc.type = 'triangle';
      osc.connect(gain).connect(audio.destination);
      osc.start();
    }
    if (audio.state === 'suspended') audio.resume().catch(() => {});
  }
  const controller = new AbortController();
  for (const type of ['keydown', 'pointerdown', 'touchend']) {
    document.addEventListener(type, unlock, { capture: true, signal: controller.signal });
  }
  function silence() {
    if (!gain) return;
    gain.gain.cancelScheduledValues(audio.currentTime);
    gain.gain.value = 0;
  }
  const off = events.on('game:pause', silence);
  document.addEventListener('visibilitychange', silence, { signal: controller.signal });
  return {
    toggle() {
      muted = !muted;
      return muted;
    },
    update(ride) {
      if (!ride || document.hidden) silence();
      else if (audio) {
        const v = Math.abs(ride.v),
          bike = ride.kind === 'bike';
        const hz = { car: 58, bus: 44, bike: 470, scooter: 185 }[ride.kind];
        osc.frequency.setTargetAtTime(hz + v * (bike ? 18 : 8), audio.currentTime, 0.06);
        const level = bike ? 0.026 * Math.pow(Math.max(0, Math.sin(ride.travel * 19)), 10) : 0.034;
        gain.gain.setTargetAtTime(muted ? 0 : level * Math.min(1, v * 0.5), audio.currentTime, 0.045);
      }
    },
    dispose() {
      controller.abort();
      off();
      audio?.close();
    },
  };
}
