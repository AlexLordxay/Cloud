// «Перша зоря Святвечора» — the video's own score: a Christmas Eve variation of the channel's usual cinematic piece
// (the same tempo, 72 bpm, and the same chords Dm – B♭ – F/A – C/G), but warm and light: soft strings, a music box,
// little bells, a hushed choir, a whisper of sleigh bells, a simple lullaby-like tune of our own, and at the end the
// chords come home to F major. Everything is synthesised; no samples, no quotations. Times in seconds of the video.
function createSceneMusic(ctx, dest) {
  const midi = m => 440 * Math.pow(2, (m - 69) / 12);
  const CHORDS = [[50, 53, 57, 62], [46, 50, 53, 58], [45, 48, 53, 57], [43, 48, 52, 55]];
  const BASS = [38, 34, 41, 36];
  const BEAT = 60 / 72 / 2, CHORD = BEAT * 16;            // an eighth; a chord lasts 16 eighths (6.67 s)
  const HOME = 11 * CHORD;                                // from here: F major, to the end
  const END = 84.0;

  const master = ctx.createDynamicsCompressor();
  master.threshold.value = -18; master.ratio.value = 2.5; master.attack.value = 0.03; master.release.value = 0.4;
  const out = ctx.createGain(); out.gain.value = 0.9; master.connect(out).connect(dest);
  const len = Math.floor(ctx.sampleRate * 5), ir = ctx.createBuffer(2, len, ctx.sampleRate);
  for (let c = 0; c < 2; c++) {
    const d = ir.getChannelData(c);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 2.3);
  }
  const verb = ctx.createConvolver(); verb.buffer = ir;
  const wet = ctx.createGain(); wet.gain.value = 0.65; verb.connect(wet).connect(master);
  const bus = (gain, send) => {
    const g = ctx.createGain(); g.gain.value = gain; g.connect(master);
    const s = ctx.createGain(); s.gain.value = send; g.connect(s).connect(verb);
    return g;
  };
  const strings = bus(0.030, 0.6), bass = bus(0.075, 0.2), box = bus(0.040, 0.7), bells = bus(0.028, 0.9),
    choir = bus(0.013, 1.0), sleigh = bus(0.010, 0.5), drum = bus(0.07, 0.4), tune = bus(0.040, 0.8);
  // the music box echoes a dotted quarter later
  const dl = ctx.createDelay(2); dl.delayTime.value = BEAT * 3; const fb = ctx.createGain(); fb.gain.value = 0.28;
  box.connect(dl); dl.connect(fb).connect(dl); dl.connect(verb);
  const noise = (() => {
    const b = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    return b;
  })();

  // strings: detuned saws, a warm low-pass breathing with the chord
  function string(m, t0, t1, bright) {
    const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.Q.value = 0.5;
    lp.frequency.setValueAtTime(300, t0); lp.frequency.linearRampToValueAtTime(550 + 650 * bright, (t0 + t1) / 2);
    lp.frequency.linearRampToValueAtTime(350, t1 + 2);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(1, t0 + 2.5);
    g.gain.setValueAtTime(1, t1); g.gain.linearRampToValueAtTime(0, t1 + 3);
    lp.connect(g).connect(strings);
    for (const c of [-9, 0, 8]) {
      const o = ctx.createOscillator(); o.type = 'sawtooth'; o.frequency.value = midi(m); o.detune.value = c;
      o.connect(lp); o.start(t0); o.stop(t1 + 3.1);
    }
  }
  function low(m, t0, t1) {
    const g = ctx.createGain();
    g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(1, t0 + 1.5);
    g.gain.setValueAtTime(1, t1); g.gain.linearRampToValueAtTime(0, t1 + 2.5);
    g.connect(bass);
    for (const [mul, type, amp] of [[1, 'sine', 1], [2, 'triangle', 0.2]]) {
      const o = ctx.createOscillator(), a = ctx.createGain(); o.type = type; o.frequency.value = midi(m) * mul; a.gain.value = amp;
      o.connect(a).connect(g); o.start(t0); o.stop(t1 + 2.6);
    }
  }
  // a music-box tine: a pure tone with a bright, quickly fading overtone
  function tine(m, t, vel, dest_ = box) {
    const g = ctx.createGain();
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vel, t + 0.004); g.gain.exponentialRampToValueAtTime(0.001, t + 1.6);
    g.connect(dest_);
    const o = ctx.createOscillator(); o.type = 'sine'; o.frequency.value = midi(m); o.connect(g); o.start(t); o.stop(t + 1.7);
    const h = ctx.createOscillator(), hg = ctx.createGain(); h.type = 'sine'; h.frequency.value = midi(m) * 4.0;
    hg.gain.setValueAtTime(0.35 * vel, t); hg.gain.exponentialRampToValueAtTime(0.001, t + 0.25);
    h.connect(hg).connect(dest_); h.start(t); h.stop(t + 0.3);
  }
  // a little bell (glockenspiel-like): inharmonic partials, a long ring
  function bell(m, t, vel) {
    for (const [r, a, d] of [[1, 1, 2.6], [2.76, 0.35, 1.2], [5.4, 0.15, 0.6]]) {
      const o = ctx.createOscillator(), g = ctx.createGain(); o.type = 'sine'; o.frequency.value = midi(m) * r;
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vel * a, t + 0.003); g.gain.exponentialRampToValueAtTime(0.001, t + d);
      o.connect(g).connect(bells); o.start(t); o.stop(t + d + 0.05);
    }
  }
  // sleigh bells, far away: a tiny burst of bright noise
  function jingle(t, vel) {
    const s = ctx.createBufferSource(); s.buffer = noise;
    const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 7200 + Math.random() * 1500; bp.Q.value = 6;
    const g = ctx.createGain(); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vel, t + 0.005); g.gain.exponentialRampToValueAtTime(0.001, t + 0.16);
    s.connect(bp).connect(g).connect(sleigh); s.start(t, Math.random() * 0.5); s.stop(t + 0.2);
  }
  // a hushed choir "ah": detuned voices through two formants
  function ah(m, t0, t1) {
    const f1 = ctx.createBiquadFilter(); f1.type = 'bandpass'; f1.frequency.value = 760; f1.Q.value = 3;
    const f2 = ctx.createBiquadFilter(); f2.type = 'bandpass'; f2.frequency.value = 1150; f2.Q.value = 4;
    const g = ctx.createGain(); g.gain.setValueAtTime(0, t0); g.gain.linearRampToValueAtTime(1, t0 + 3);
    g.gain.setValueAtTime(1, t1 - 1); g.gain.linearRampToValueAtTime(0, t1 + 2.5);
    f1.connect(g); f2.connect(g); g.connect(choir);
    for (const c of [-6, 0, 7]) {
      const o = ctx.createOscillator(), vib = ctx.createOscillator(), va = ctx.createGain();
      o.type = 'sawtooth'; o.frequency.value = midi(m); o.detune.value = c;
      vib.frequency.value = 4.8 + c * 0.03; va.gain.value = 3; vib.connect(va).connect(o.frequency);
      o.connect(f1); o.connect(f2); o.start(t0); vib.start(t0); o.stop(t1 + 2.6); vib.stop(t1 + 2.6);
    }
  }
  function boom(t, vel) {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.frequency.setValueAtTime(70, t); o.frequency.exponentialRampToValueAtTime(36, t + 1.0);
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vel, t + 0.05); g.gain.exponentialRampToValueAtTime(0.001, t + 2.6);
    o.connect(g).connect(drum); o.start(t); o.stop(t + 2.7);
  }

  // our own tune: a lullaby over the four chords (pitch, length in eighths)
  const TUNE = [
    [[69, 4], [65, 2], [67, 2], [69, 4], [74, 4]],
    [[74, 4], [72, 2], [70, 2], [69, 4], [65, 4]],
    [[72, 4], [69, 2], [70, 2], [72, 4], [77, 4]],
    [[76, 6], [74, 2], [72, 4], [67, 4]],
  ];
  const PAT = [0, 2, 1, 3, 2, 1, 3, 2];

  function schedule() {
    for (let c = 0; c * CHORD < END; c++) {
      const t0 = c * CHORD, t1 = Math.min(END, t0 + CHORD), k = c % 4;
      const home = t0 >= HOME - 0.01;
      const chord = home ? [53, 57, 60, 65] : CHORDS[k];
      const part = c < 2 ? 0 : c < 6 ? 1 : home ? 3 : 2;          // 0 opening, 1 bells, 2 full, 3 home
      const t1h = home ? END - 0.5 : t1;
      for (const m of chord) string(m, t0, t1h, part === 2 ? 1 : part === 0 ? 0.2 : 0.55);
      if (part >= 1) low(home ? 41 : BASS[k], t0, t1h);
      // the music box: sparse at first, then a gentle broken chord
      for (let i = 0; i < 16; i++) {
        const t = t0 + i * BEAT; if (t > END - 1.5) break;
        if (part === 0 && i % 4 !== 0) continue;
        if (part === 3 && i > 8) continue;
        tine(chord[PAT[i % 8]] + 24, t, (i % 4 === 0 ? 0.9 : 0.55) * (part === 0 ? 0.6 : 1));
      }
      // sleigh bells on the off-beats, very soft
      if (part === 1 || part === 2) for (let i = 1; i < 16; i += 2) jingle(t0 + i * BEAT, part === 2 ? 0.5 : 0.3);
      // the tune, then a soft choir and bells on the downbeats in the full part
      if (part === 2) {
        let t = t0;
        for (const [m, n] of TUNE[k]) { tine(m + 12, t, 1.0, tune); t += n * BEAT; }
        ah(chord[2] + 12, t0, t1);
        bell(chord[3] + 24, t0, 0.8); bell(chord[0] + 24, t0 + 8 * BEAT, 0.6);
        boom(t0, 0.6);
      }
      if (part === 3) {
        // coming home: the choir holds, a last bell, the tune's final F
        ah(chord[1] + 12, t0, END - 1);
        bell(77, t0 + 0.05, 0.9); bell(72, t0 + 4 * BEAT, 0.6); bell(81, t0 + 8 * BEAT, 0.5);
        tine(77, t0 + 2 * BEAT, 0.9, tune);
      }
    }
  }
  return {
    output: out,
    start() { schedule(); },
    scheduleUntil() {},
  };
}
