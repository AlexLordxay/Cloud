// «Політ зорі»: звук. Музика — чотири шари однакової довжини, що звучать разом: гра лише додає й прибирає їх.
// Звуки подій — sfx.mp3 із таблицею в snd.json (робить gra/tools/sound.py): ноти трьох інструментів і фактури (повітря, каміння, лід).
// Ноти гра бере з акорду, який музика грає цієї миті, і ставить на її дрібні долі, тому звуки ніколи не фальшивлять.
"use strict";
const SND = (() => {
  let C, out, mus, low, duck, veil, info, sfxB, sfxAt = 0, muted = false, slow = 1, dng = 0, live = 0, acc = 0, ph = { p: 0, t: 0, r0: 1, r: 1 }; const lay = {}, last = {}; try { muted = localStorage.getItem("gra-mute") === "1"; } catch {}
  const get = async n => { const r = await fetch("snd/" + n); if (!r.ok) throw new Error(n); return r.arrayBuffer(); }, dec = b => new Promise((ok, no) => C.decodeAudioData(b, ok, no));
  async function load() {
    try {
      info = await (await fetch("snd/snd.json")).json();
      sfxB = await dec(await get("sfx.mp3")); const d = sfxB.getChannelData(0); let i = 0; while (i < d.length && Math.abs(d[i]) < .3) i++; sfxAt = i < C.sampleRate ? i / C.sampleRate : .05;      // мітка на початку файлу
      const names = ["chords", "figure", "melody", "danger"], B = []; for (const n of names) B.push(await dec(await get(n + ".mp3")));
      const t = C.currentTime + .1; ph = { p: 0, t, r0: 1, r: 1 }; names.forEach((n, k) => { const s = C.createBufferSource(), g = C.createGain(); s.buffer = B[k]; s.loop = true; s.loopStart = info.pre; s.loopEnd = info.pre + info.loop; g.gain.value = 0; s.connect(g).connect(mus); s.start(t, info.pre); lay[n] = { s, g }; });
    } catch (e) { console.warn("звук не завантажився", e); }
  }
  /* ---------- де зараз музика і які ноти їй пасують ---------- */
  const TAU = .25, GRID = .075, at = t => { const u = Math.max(0, t - ph.t); return ph.p + ph.r * u + (ph.r0 - ph.r) * TAU * (1 - Math.exp(-u / TAU)); };      // скільки секунд петлі пройдено, зі сповільненням біля чорної діри
  const CALM = [[0, 4, 7, 9], [0, 4, 5, 9], [0, 2, 4, 7], [2, 4, 7, 11], [0, 2, 5, 9], [0, 5, 7, 9], [0, 4, 7, 9], [0, 2, 7, 9]], FEAR = [[0, 4, 7, 9], [0, 5, 7, 9], [0, 2, 5, 9], [2, 4, 8, 11], [0, 4, 7, 9], [0, 2, 4, 7], [0, 5, 7, 9], [2, 4, 8, 11]];
  const ladder = new Map(), rungs = a => { let l = ladder.get(a); if (!l) { l = []; for (let m = 40; m < 112; m++) if (a.includes(m % 12)) l.push(m); l.z = l.findIndex(m => m >= 60); ladder.set(a, l); } return l; };
  const midi = (step, t) => { const l = rungs((dng > .5 ? FEAR : CALM)[Math.floor((at(t) + .1) / 4.8) % 8 || 0]); return l[Math.max(0, Math.min(l.length - 1, l.z + step))]; };
  const beat = t => { if (slow < .9) return t; const p = at(t), w = Math.ceil(p / GRID - .15) * GRID - p; return t + Math.max(0, w); };      // найближча дрібна доля, не далі 0,07 с
  function voice(n, t, rate, vol, pan, len) {
    const m = info.sfx[n]; if (!m || live > 44) return; const s = C.createBufferSource(), g = C.createGain(); s.buffer = sfxB; s.playbackRate.value = rate; g.gain.value = vol; s.connect(g);
    if (C.createStereoPanner) { const p = C.createStereoPanner(); p.pan.value = Math.max(-.7, Math.min(.7, pan)); g.connect(p).connect(out); } else g.connect(out);
    if (len) { g.gain.setValueAtTime(vol, t + len); g.gain.setTargetAtTime(0, t + len, .05); } live++; s.onended = () => { live--; }; s.start(t, sfxAt + m[0], m[1]);
  }
  // музика на мить відступає; veil — ще й глухне, ніби вуха заклало
  function dip(k, back, dull) { const t = C.currentTime; duck.gain.cancelScheduledValues(t); duck.gain.setTargetAtTime(k, t, .02); duck.gain.setTargetAtTime(1, t + .12, back); if (dull) { veil.frequency.cancelScheduledValues(t); veil.frequency.setTargetAtTime(520, t, .02); veil.frequency.setTargetAtTime(18000, t + .3, back); } }

  /* ---------- з чого складено кожну подію ----------
     o.n(інструмент, щабель акорду, затримка в долях, гучність) — нота; o.f(фактура, гучність, швидкість, затримка в секундах) — шум без висоти.
     p — щипок, b — дзвіночок, o — орган; щабель 0 — перша нота акорду від «до» першої октави, чотири щаблі — октава */
  const any = (n, k) => n + (Math.random() * k | 0), EV = {
    ping: o => { acc++; o.n("p", 1, 0, acc % 4 === 1 ? .62 : .46); },
    click: o => o.n("p", 5, 0, .38, .10),
    near: o => o.f(any("near", 2), .95),
    shot: o => { acc++; o.n("p", acc % 2 ? 6 : 8, 0, .24, .09); },
    flash: o => { o.f("bloom", 1); [[2, .34], [4, .30]].forEach(([s, v]) => o.n("o", s, 0, v)); [[6, .34], [8, .26], [9, .18]].forEach(([s, v], i) => o.n("b", s, i, v)); },
    smash: o => { o.f(any("smash", 3), .9); o.n("p", 2 + (Math.random() * 3 | 0), 0, .30); },
    hit: o => { o.f("hit", 1); o.n("o", 1, 0, .34); o.n("o", -2, 4, .34); dip(.45, .5, true); },
    bonus: o => { [2, 3, 4, 6, 8].forEach((s, i) => o.n("p", s, i, .66 - i * .05)); o.n("b", 8, 5, .34); o.n("o", 0, 0, .30); o.n("o", 2, 0, .26); },
    gem: o => { [5, 7, 9].forEach((s, i) => o.n("b", s, i, .60 - i * .1)); o.f("shimmer", .7, 1, .1); },
    gate: o => { o.f("pass", .8); o.n("o", 0, 0, .30); o.n("o", 2, 0, .34); o.n("b", 4, 1, .46); o.n("b", 6, 3, .28); },
    shield: o => { [0, 2, 4].forEach(s => o.n("o", s, 0, .36)); o.n("b", 2, 0, .42); o.n("b", 6, 1, .34); o.f("pass", .4, .8); },
    warn: o => { o.f("crackle", 1); o.n("p", 4, 0, .42); o.n("p", 4, 4, .50); },
    thunder: o => { o.f("thunder", 1); dip(.6, .5); },
    bosshit: o => { o.f("bosshit", 1); o.n("o", -2, 0, .30); },
    bossdie: o => { o.f("bossdie", 1); dip(.5, .9); [0, 2, 4, 6].forEach((s, i) => o.n("o", s, 4 + i, .50)); [4, 5, 6, 8, 9, 10, 12].forEach((s, i) => o.n("b", s, 9 + i * 2, .50 - i * .03)); },
    hole: o => { o.f("hole", 1); dip(.6, 1.2); },
    worm: o => { o.f("worm", 1); [0, 2, 1, 3, 2, 4, 3, 5, 4, 6, 7, 8].forEach((s, i) => o.n("b", s + 1, 2 + i * 2, .22 + i * .02)); },
    gust: o => o.f("gust", 1), jet: o => o.f("jet", .9), frost: o => o.f("ice", 1),
    zone: o => { [0, 2, 4].forEach(s => o.n("o", s, 0, .40)); o.n("b", 4, 0, .50); o.n("b", 7, 4, .42); },
    mul: o => { [2, 4, 6, 8].forEach((s, i) => { o.n("p", s, i, .50); o.n("b", s, i, .22); }); o.n("o", 2, 0, .22); },
    buy: o => { [2, 4, 5, 6, 8].forEach((s, i) => o.n("b", s, i, .52 - i * .04)); o.n("p", 0, 0, .5); o.f("shimmer", .7, 1, .2); },
    // форсаж: поштовх, рев і акорд, що розганяється вгору
    nitro: o => { o.f("bloom", 1.1); o.f("jet", 1.2, .85, .04); o.f("pass", 1.1, 1.1, .12); o.f("jet", .8, .7, .9); [0, 2, 4].forEach(s => o.n("o", s, 0, .42)); [2, 4, 6, 8, 10].forEach((s, i) => o.n("p", s, i, .5)); o.n("b", 10, 5, .34); },
    // сила героя
    power: o => { o.f("bloom", .9); o.f("shimmer", 1, 1, .08); [0, 2, 4].forEach(s => o.n("o", s, 0, .5)); [3, 5, 7, 9].forEach((s, i) => o.n("b", s, i, .56 - i * .06)); },
    // капсули: 0 — поява, далі — відкриття; бронза скромна, срібло дзвінке, золото — на весь орган
    capB0: o => o.f("gust", 1.3), capB: o => { o.f("bloom", .55); [2, 4, 6].forEach((s, i) => o.n("p", s, i, .62)); o.n("b", 6, 4, .40); },
    capS0: o => { o.f("jet", 1.1, .75); o.f("thunder", .45); o.f("jet", .8, .9, .9); }, capS: o => { dip(.6, .9); o.f("bloom", 1.1); o.f("shimmer", 1.3, 1, .15); [0, 2, 4].forEach(s => o.n("o", s, 0, .52)); [2, 4, 6, 8, 10].forEach((s, i) => o.n("b", s, i * 2, .66 - i * .05)); },
    capG0: o => { dip(.6, 2.6); o.f("worm", .8); o.f("jet", .8, .7, 1.6); o.f("thunder", .7, 1, 2.5); [0, 4, 2, 6].forEach((s, i) => o.n("b", s + 2, 6 + i * 6, .30 + i * .05)); },
    crack: o => { o.f("ice", 1.1); o.f("smash1", .4); o.n("o", 0, 0, .46); o.n("o", 2, 0, .46); o.n("b", 5, 1, .56); },
    breath: o => { dip(.18, 1.1); [0, 1, 2, 3, 4, 5, 6, 7].forEach(s => o.n("b", s + 2, s, .22 + s * .03)); },
    capG: o => { o.f("bossdie", 1); o.f("shimmer", 1.7, 1, .25); o.f("shimmer", 1.4, .9, 1.9); [-4, 0, 2, 4].forEach(s => o.n("o", s, 0, .55)); [1, 3, 5].forEach(s => o.n("o", s, 10, .52)); [0, 2, 4, 6].forEach(s => o.n("o", s, 20, .60)); [2, 4, 5, 6, 8, 9, 10, 12, 13, 14].forEach((s, i) => o.n("b", s, 2 + i * 2, .70 - i * .035)); [12, 10, 14].forEach((s, i) => o.n("b", s, 26 + i * 3, .34)); },
    // мала радість: зоря, капсула, медаль
    fan: o => { [0, 2, 4].forEach(s => o.n("o", s, 0, .52)); [4, 6, 8, 10].forEach((s, i) => o.n("b", s, i * 2, .74 - i * .06)); o.f("shimmer", 1, 1, .35); },
    // рівень пройдено: орган розкривається, дзвіночки злітають угору
    win: o => { dip(.55, 1.6); [0, 2, 4].forEach(s => o.n("o", s, 0, .55)); [1, 3, 5].forEach(s => o.n("o", s, 8, .58)); [0, 2, 4, 6].forEach(s => o.n("o", s, 16, .62)); o.n("o", -4, 16, .5); [4, 5, 6, 8, 9, 10, 12].forEach((s, i) => o.n("b", s, 16 + i * 2, .72 - i * .04)); o.f("shimmer", 1.2, 1, 1.5); },
    lose: o => { dip(.5, 2); [6, 4, 3, 1].forEach((s, i) => { o.n("o", s, i * 6, .62); o.n("p", s, i * 6, .40); }); [-3, 0, 2].forEach(s => o.n("o", s, 25, .44)); } };

  return {
    get muted() { return muted; },
    start() {
      if (C) { if (C.state !== "running") C.resume(); return; } const A = window.AudioContext || window.webkitAudioContext; if (!A) return;
      C = new A(); out = C.createGain(); out.gain.value = muted ? 0 : .9; const k = C.createDynamicsCompressor(); k.threshold.value = -12; k.knee.value = 18; k.ratio.value = 3; k.attack.value = .012; k.release.value = .28; const up = C.createGain(), lim = C.createDynamicsCompressor(); up.gain.value = 1.2; lim.threshold.value = -6; lim.knee.value = 3; lim.ratio.value = 20; lim.attack.value = .002; lim.release.value = .12; out.connect(k).connect(up).connect(lim).connect(C.destination);      // м'яке вирівнювання, запас гучності й обмежувач, щоб нічого не хрипіло
      low = C.createBiquadFilter(); low.type = "lowpass"; low.frequency.value = 16000; veil = C.createBiquadFilter(); veil.type = "lowpass"; veil.Q.value = .3; veil.frequency.value = 18000; duck = C.createGain(); mus = C.createGain(); mus.gain.value = 1; mus.connect(low).connect(veil).connect(duck).connect(out); load();
    },
    pause(p) { if (C) p ? C.suspend() : C.resume(); },
    mute(m) { muted = m; if (out) out.gain.setTargetAtTime(m ? 0 : .9, C.currentTime, .05); try { localStorage.setItem("gra-mute", m ? "1" : "0"); } catch {} },
    // step — вище чи нижче на стільки щаблів акорду (або semi — приблизно в півтонах), pan — ліворуч/праворуч; той самий звук не частіше, ніж раз на gap секунд
    play(n, { vol = 1, semi = 0, step = Math.round(semi / 3), pan = 0, gap = n === "ping" ? .07 : .05 } = {}) {
      if (!C || !sfxB || muted) return; const t = C.currentTime; if (n === "win" && vol < .8) { n = "fan"; vol *= 1.5; } const e = EV[n]; if (!e || t - (last[n] || -1) < gap) return; last[n] = t; const t0 = beat(t), rs = slow < .9 ? .62 : 1;
      e({ n(k, s, d, v, len) { const at0 = t0 + d * GRID / rs, m = midi(s + step, at0), l = info.notes[k], q = l.reduce((a, b) => Math.abs(b - m) < Math.abs(a - m) ? b : a); voice(k + q, at0, 2 ** ((m - q) / 12) * rs, v * vol * (.92 + .16 * Math.random()), pan + (k === "b" ? (d % 4 - 1.5) * .22 : 0), len); },
        f(k, v, r = 1, d = 0) { voice(k, t + d, r * 2 ** (Math.max(-6, Math.min(6, semi)) / 24) * (.97 + .06 * Math.random()) * (rs < 1 ? .75 : 1), v * vol, pan); } });
    },
    // шари: h — серія 0…1, d — небезпека 0…1, fly — чи летимо, cave — усередині кротовини
    music({ fly, h = 0, d = 0, cave = 0, slowed = 0 }) {
      if (!C || !lay.chords) return; const t = C.currentTime, set = (n, v) => lay[n].g.gain.setTargetAtTime(v, t, 1.1), w = cave ? 0 : d; dng = fly ? w : 0;
      set("chords", cave ? .9 : (fly ? .62 : .8) * (1 - .8 * w)); set("figure", fly && !cave ? .60 * (1 - w) : 0); set("melody", cave ? .75 : fly ? (.12 + .60 * h) * (1 - .75 * w) : .42); set("danger", fly ? .62 * w : 0);
      const sl = slowed ? .62 : 1; if (sl !== slow) { const u = t - ph.t; ph = { p: at(t), t, r0: ph.r + (ph.r0 - ph.r) * Math.exp(-u / TAU), r: sl }; slow = sl; for (const n in lay) lay[n].s.playbackRate.setTargetAtTime(sl, t, TAU); } low.frequency.setTargetAtTime(slowed ? 700 : cave ? 2600 : 16000, t, .3);
    } };
})();
