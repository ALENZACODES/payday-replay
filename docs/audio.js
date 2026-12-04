// Payday Replay sound. Original chiptune, synthesized here with Web Audio (square, triangle and noise).
// No audio files are loaded. Everything is safe to call when Web Audio is missing or blocked.
const KEY = "payday-replay-sound";
const AC = typeof window !== "undefined" ? (window.AudioContext || window.webkitAudioContext) : null;

// One loop of the background tune: 4 bars at 96 BPM, chords C Am F G, written after scripts/make_music.py.
const BEAT = 60 / 96;
const CHORDS = [[48, 52, 55], [45, 48, 52], [41, 45, 48], [43, 47, 50]];
const MOTIF = [[0, 2], [2, 1], [4, 1], [7, 2], [4, 2], [5, 1], [4, 1], [2, 2], [0, 4]];
const SCALE = [0, 2, 4, 5, 7, 9, 11, 12, 14, 16];
const midi = (n) => 440 * 2 ** ((n - 69) / 12);

export function createAudio() {
  let ctx = null, master = null, musicBus = null, loopTimer = null;
  let enabled = true, wantMusic = false, lastGhost = -1;
  const stats = { tones: 0, unlocked: false, musicLoops: 0 };
  const listeners = new Set();
  try { if (localStorage.getItem(KEY) === "off") enabled = false; } catch { /* storage blocked */ }

  const supported = () => !!AC;
  function ensure() {
    if (!AC) return null;
    try {
      if (!ctx) {
        ctx = new AC();
        master = ctx.createGain();
        master.gain.value = 0.5;       // modest overall level
        master.connect(ctx.destination);
      }
      if (ctx.state === "suspended") ctx.resume().catch(() => {});
      return ctx;
    } catch { return null; }
  }
  // Browsers only allow sound after a click or key press, so build and resume the context on the first one.
  function unlock() {
    if (stats.unlocked) return;
    if (ensure()) {
      stats.unlocked = true;
      if (wantMusic && enabled) startMusic();
    }
  }
  if (typeof document !== "undefined") {
    for (const ev of ["pointerdown", "keydown"]) document.addEventListener(ev, unlock, { capture: true });
    document.addEventListener("visibilitychange", () => {
      if (!ctx) return;
      if (document.hidden) ctx.suspend().catch(() => {}); else if (enabled) ctx.resume().catch(() => {});
    });
  }

  function tone(freq, at, dur, type = "square", vol = 0.06, dest = null, slideTo = null) {
    if (!enabled) return;
    const c = ensure(); if (!c) return;
    try {
      const t0 = c.currentTime + at + 0.01;
      const o = c.createOscillator(), g = c.createGain();
      o.type = type; o.frequency.setValueAtTime(freq, t0);
      if (slideTo) o.frequency.exponentialRampToValueAtTime(slideTo, t0 + dur);
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(vol, t0 + 0.008);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      o.connect(g).connect(dest || master);
      o.start(t0); o.stop(t0 + dur + 0.03);
      stats.tones++;
    } catch { /* never let sound break the game */ }
  }
  function noise(at, dur, vol = 0.04) {
    if (!enabled) return;
    const c = ensure(); if (!c) return;
    try {
      const n = Math.max(1, Math.floor(c.sampleRate * dur));
      const buf = c.createBuffer(1, n, c.sampleRate), d = buf.getChannelData(0);
      let seed = 12345;
      for (let i = 0; i < n; i++) { seed = (seed * 1664525 + 1013904223) >>> 0; d[i] = (seed / 4294967296) * 2 - 1; }
      const s = c.createBufferSource(), g = c.createGain(), t0 = c.currentTime + at + 0.01;
      s.buffer = buf; g.gain.setValueAtTime(vol, t0); g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      s.connect(g).connect(master); s.start(t0);
    } catch { /* ignore */ }
  }

  const fx = {
    blip: () => tone(880, 0, 0.06),
    start: () => [523, 659, 784, 1047].forEach((f, i) => tone(f, i * 0.07, 0.12)),
    // falling ghost tone, only one every half second so Ghost +N and the reveal never stack
    ghost: () => {
      const now = performance.now();
      if (now - lastGhost < 500) return;
      lastGhost = now;
      [523, 494, 440, 392, 370].forEach((f, i) => tone(f, i * 0.09, 0.12, "triangle", 0.08));
    },
    clear: () => [523, 659, 784, 1047, 1319].forEach((f, i) => tone(f, i * 0.08, 0.14)),
    bad: () => { tone(110, 0, 0.32, "sawtooth", 0.07, null, 82); tone(98, 0.18, 0.34, "square", 0.05, null, 65); noise(0, 0.08, 0.03); },
    rewind: () => [1047, 880, 698, 523].forEach((f, i) => tone(f, i * 0.05, 0.06)),
    save: () => { tone(659, 0, 0.07); tone(988, 0.07, 0.09); },
    load: () => { tone(988, 0, 0.07); tone(659, 0.07, 0.09); },
  };

  // ---- quiet looping tune ----
  function scheduleLoop(t0) {
    const c = ctx; if (!c || !musicBus) return;
    const bus = musicBus;
    for (let b = 0; b < 4; b++) {
      const ch = CHORDS[b], bar = t0 + b * 4 * BEAT;
      for (let i = 0; i < 8; i++) tone(midi(ch[0] - 12 + (i % 2 ? 12 : 0)), bar + i * BEAT / 2 - c.currentTime - 0.01, BEAT / 2 * 0.9, "triangle", 0.09, bus);
      for (let i = 0; i < 16; i++) tone(midi(ch[i % 3] + 24), bar + i * BEAT / 4 - c.currentTime - 0.01, BEAT / 4 * 0.8, "square", 0.012, bus);
      if (b % 2 === 0) {
        let tt = bar;
        for (const [deg, len] of MOTIF) {
          const d = len * BEAT / 2;
          if (tt + d <= bar + 8 * BEAT + 0.01) tone(midi(ch[0] + 24 + SCALE[deg]), tt - c.currentTime - 0.01, d * 0.92, "triangle", 0.035, bus);
          tt += d;
        }
      }
    }
    stats.musicLoops++;
  }
  function startMusic() {
    wantMusic = true;
    if (!enabled || !ctx || loopTimer) return;
    ensure();
    musicBus = ctx.createGain(); musicBus.gain.value = 1; musicBus.connect(master);
    const loopLen = 16 * BEAT;
    let next = ctx.currentTime + 0.1;
    scheduleLoop(next);
    loopTimer = setInterval(() => {
      if (!ctx || !enabled) return;
      if (next + loopLen - ctx.currentTime < 3) { next += loopLen; scheduleLoop(next); }
    }, 1000);
  }
  function stopMusic() {
    if (loopTimer) { clearInterval(loopTimer); loopTimer = null; }
    if (musicBus && ctx) {
      const bus = musicBus; musicBus = null;
      try { bus.gain.cancelScheduledValues(ctx.currentTime); bus.gain.setTargetAtTime(0, ctx.currentTime, 0.05); } catch { /* ignore */ }
      setTimeout(() => { try { bus.disconnect(); } catch { /* ignore */ } }, 400);
    }
  }

  function setEnabled(on) {
    enabled = !!on;
    try { localStorage.setItem(KEY, enabled ? "on" : "off"); } catch { /* storage blocked */ }
    if (enabled) { ensure(); if (wantMusic) startMusic(); } else stopMusic();
    listeners.forEach((fn) => fn(enabled));
  }

  return {
    fx, supported, unlock, stats,
    music: { start: () => { wantMusic = true; if (stats.unlocked) startMusic(); }, stop: () => { wantMusic = false; stopMusic(); } },
    isEnabled: () => enabled,
    setEnabled,
    toggle: () => { setEnabled(!enabled); return enabled; },
    onChange: (fn) => listeners.add(fn),
  };
}
