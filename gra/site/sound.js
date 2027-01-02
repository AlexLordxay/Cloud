// «Політ зорі»: звук. Музика — сім шарів, що звучать разом і завжди в такт; гра додає й прибирає їх залежно від того, що діється:
// chords — акорди, figure — «годинник», run — розгін (швидкість і серія), melody — мелодія, crown — фінал рівня, danger — небезпечні місця, boss — велетень.
// Усе разом можна ще й підняти на півтону (key): фінал рівня світлішає, а поранений велетень лютішає. Зміна — лише на початку такту.
// Звуки подій — sfx.mp3 із таблицею в snd.json (робить gra/tools/sound.py): ноти трьох інструментів і фактури (повітря, каміння, лід).
// Ноти гра бере з акорду, який музика грає цієї миті, і ставить на її дрібні долі, тому звуки ніколи не фальшивлять.
"use strict";
const SND = (() => {
  let C, out, mus, low, duck, veil, rev, info, sfxB, sfxAt = 0, muted = false, rate = 1, dng = 0, bos = 0, live = 0, acc = 0, barN = -1, was = {}, ph = { p: 0, t: 0, r0: 1, r: 1, tau: .25 }; const lay = {}, last = {}; try { muted = localStorage.getItem("gra-mute") === "1"; } catch {}
  const get = async n => { const r = await fetch("snd/" + n); if (!r.ok) throw new Error(n); return r.arrayBuffer(); }, dec = b => new Promise((ok, no) => C.decodeAudioData(b, ok, no));
  // шари музики розкодовуємо з меншою частотою: вище 12 кГц там нічого нема, а пам'яті телефона йде на третину менше
  const small = async b => { const O = window.OfflineAudioContext || window.webkitOfflineAudioContext; if (C instanceof (O || Object) === false) try { const o = new O(2, 32, 32000); return await new Promise((ok, no) => o.decodeAudioData(b.slice(0), ok, no)); } catch {} return dec(b); };
  // новий шар вступає точно з того місця, де зараз решта
  function join1(n, b) { const s = C.createBufferSource(), g = C.createGain(), L = b.duration - 2 * info.pre > info.loop * .75 ? info.loop : info.loop / 2, t = C.currentTime + .08; if (!Object.keys(lay).length) ph = { p: 0, t, r0: rate, r: rate, tau: TAU }; s.buffer = b; s.loop = true; s.loopStart = info.pre; s.loopEnd = info.pre + L; s.playbackRate.value = ph.r + (ph.r0 - ph.r) * Math.exp(-Math.max(0, t - ph.t) / ph.tau); s.playbackRate.setTargetAtTime(ph.r, t, ph.tau); g.gain.value = 0; let to = mus; if (n === "boss") { to = C.createBiquadFilter(); to.type = "lowpass"; to.Q.value = .4; to.frequency.value = 1500; to.connect(mus); } s.connect(g).connect(to); s.start(t, info.pre + at(t) % L); lay[n] = { s, g, f: n === "boss" ? to : null }; }
  async function load() {
    try {
      info = await (await fetch("snd/snd.json")).json();
      sfxB = await dec(await get("sfx.mp3")); const d = sfxB.getChannelData(0); let i = 0; while (i < d.length && Math.abs(d[i]) < .3) i++; sfxAt = i < C.sampleRate ? i / C.sampleRate : .05;      // мітка на початку файлу
      for (const n of ["chords", "figure", "melody", "run", "danger", "crown", "boss"]) { const b = await small(await get(n + ".mp3")); join1(n, b); }
    } catch (e) { console.warn("звук не завантажився", e); }
  }
  /* ---------- де зараз музика і які ноти їй пасують ---------- */
  const TAU = .25, GRID = .075, at = t => { const u = Math.max(0, t - ph.t); return ph.p + ph.r * u + (ph.r0 - ph.r) * ph.tau * (1 - Math.exp(-u / ph.tau)); };      // скільки секунд петлі пройдено, зі сповільненням біля чорної діри
  const CALM = [[0, 4, 7, 9], [0, 4, 5, 9], [0, 2, 4, 7], [2, 4, 7, 11], [0, 2, 5, 9], [0, 5, 7, 9], [0, 4, 7, 9], [0, 2, 7, 9]], BOSS = [[0, 4, 7, 9], [2, 5, 9, 10], [0, 3, 6, 9], [2, 4, 8, 11]], FEAR = [[0, 4, 7, 9], [0, 5, 7, 9], [0, 2, 5, 9], [2, 4, 8, 11], [0, 4, 7, 9], [0, 2, 4, 7], [0, 5, 7, 9], [2, 4, 8, 11]];
  const ladder = new Map(), rungs = a => { let l = ladder.get(a); if (!l) { l = []; for (let m = 40; m < 112; m++) if (a.includes(m % 12)) l.push(m); l.z = l.findIndex(m => m >= 60); ladder.set(a, l); } return l; };
  const midi = (step, t) => { const A = bos ? BOSS : dng > .5 ? FEAR : CALM, l = rungs(A[Math.floor((at(t) + .1) / 4.8) % A.length || 0]); return l[Math.max(0, Math.min(l.length - 1, l.z + step))]; };
  const beat = t => { if (rate < .8) return t; const p = at(t), w = Math.ceil(p / GRID - .15) * GRID - p; return t + Math.max(0, w) / rate; };      // найближча дрібна доля, не далі 0,07 с
  function voice(n, t, rt, vol, pan, len, far = 0) {
    const m = info.sfx[n]; if (!m || live > 52) return; const s = C.createBufferSource(), g = C.createGain(); s.buffer = sfxB; s.playbackRate.value = rt; g.gain.value = vol; if (far > .2) { const f = C.createBiquadFilter(); f.type = "lowpass"; f.frequency.value = 9000 * (1 - far) ** 2 + 700; s.connect(f).connect(g); } else s.connect(g);      // далеке глухіше й більше лунає
    let to = g; if (C.createStereoPanner) { to = C.createStereoPanner(); to.pan.value = Math.max(-.9, Math.min(.9, pan)); g.connect(to); } to.connect(out); if (rev) { const w = C.createGain(); w.gain.value = .16 + .5 * far; to.connect(w).connect(rev); }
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
    flash: o => { o.f("bloom", 1.1); o.f("pass", .55, .72, .06); [[2, .34], [4, .30]].forEach(([s, v]) => o.n("o", s, 0, v)); [[6, .34], [8, .26], [9, .18]].forEach(([s, v], i) => o.n("b", s, i, v)); },
    smash: o => { o.f(any("smash", 3), .9); o.n("p", 2 + (Math.random() * 3 | 0), 0, .30); },
    hit: o => { o.f("hit", 1.15); o.f(any("smash", 3), .5, .7, .03); o.n("o", 1, 0, .34); o.n("o", -2, 4, .34); dip(.45, .5, true); },
    bonus: o => { [2, 3, 4, 6, 8].forEach((s, i) => o.n("p", s, i, .66 - i * .05)); o.n("b", 8, 5, .34); o.n("o", 0, 0, .30); o.n("o", 2, 0, .26); },
    gem: o => { [5, 7, 9].forEach((s, i) => o.n("b", s, i, .60 - i * .1)); o.f("shimmer", .7, 1, .1); },
    gate: o => { o.f("pass", .8); o.n("o", 0, 0, .30); o.n("o", 2, 0, .34); o.n("b", 4, 1, .46); o.n("b", 6, 3, .28); },
    shield: o => { [0, 2, 4].forEach(s => o.n("o", s, 0, .36)); o.n("b", 2, 0, .42); o.n("b", 6, 1, .34); o.f("pass", .4, .8); },
    warn: o => { o.f("crackle", 1); o.n("p", 4, 0, .42); o.n("p", 4, 4, .50); },
    thunder: o => { o.f("thunder", 1); dip(.6, .5); },
    // камінь пролетів повз: що ближче й більший, то гучніше; чути, з якого боку
    whiz: o => o.f(any("near", 2), .8, .72),
    // велетень з'явився: музика завмирає, далекий гуркіт, низький акорд труб — і вступає його тема
    bossin: o => { dip(.14, 1.2); o.f("thunder", .50, .7); o.f("hole", .28, .8, .15); o.f("bossdie", .16, .6, .9); [-4, -2, 0].forEach((s, i) => o.n("o", s, 2 + i * 3, .34)); [-4, 0, 1].forEach(s => o.n("o", s, 16, .30)); },
    // фінал рівня: вдих, сходинки дзвіночків угору — і орган розкривається
    rise: o => { dip(.22, 1.3); o.f("shimmer", 1.2, 1, .05); [0, 1, 2, 3, 4, 5, 6, 8].forEach((s, i) => o.n("b", s + 1, i * 2, .30 + i * .045)); [0, 2, 4].forEach(s => o.n("o", s, 16, .5)); o.f("bloom", .8, .8, 1.15); },
    bosshit: o => { o.f(any("smash", 3), .6, .6, .02); o.f("bosshit", 1); o.n("o", -2, 0, .30); },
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
    get state() { return { lay: Object.keys(lay), rate, bos, rev: !!rev, run: C && C.state }; },      // для перевірок
    start() {
      if (C) { if (C.state !== "running") C.resume(); return; } const A = window.AudioContext || window.webkitAudioContext; if (!A) return;
      C = new A(); out = C.createGain(); out.gain.value = muted ? 0 : .9; const k = C.createDynamicsCompressor(); k.threshold.value = -12; k.knee.value = 18; k.ratio.value = 3; k.attack.value = .012; k.release.value = .28; const up = C.createGain(), lim = C.createDynamicsCompressor(); up.gain.value = 1; lim.threshold.value = -6; lim.knee.value = 3; lim.ratio.value = 20; lim.attack.value = .002; lim.release.value = .12; out.connect(k).connect(up).connect(lim).connect(C.destination);      // м'яке вирівнювання, запас гучності й обмежувач, щоб нічого не хрипіло
      low = C.createBiquadFilter(); low.type = "lowpass"; low.frequency.value = 16000; veil = C.createBiquadFilter(); veil.type = "lowpass"; veil.Q.value = .3; veil.frequency.value = 18000; duck = C.createGain(); mus = C.createGain(); mus.gain.value = 1; mus.connect(low).connect(veil).connect(duck).connect(out);
      try { const n = C.sampleRate * 2.3 | 0, I = C.createBuffer(2, n, C.sampleRate); for (let c = 0; c < 2; c++) { const d = I.getChannelData(c); let y = 0; for (let i = 0; i < n; i++) { const u = i / C.sampleRate; y += (Math.random() * 2 - 1 - y) * (.55 * Math.exp(-u * 1.5) + .06); d[i] = y * Math.exp(-u * 3.1) * Math.min(1, u / .018); } } const cv = C.createConvolver(), g = C.createGain(); cv.buffer = I; g.gain.value = .9; rev = C.createGain(); rev.connect(cv).connect(g).connect(out); } catch { rev = null; } load();
    },
    pause(p) { if (C) p ? C.suspend() : C.resume(); },
    mute(m) { muted = m; if (out) out.gain.setTargetAtTime(m ? 0 : .9, C.currentTime, .05); try { localStorage.setItem("gra-mute", m ? "1" : "0"); } catch {} },
    // step — вище чи нижче на стільки щаблів акорду (або semi — приблизно в півтонах), pan — ліворуч/праворуч; той самий звук не частіше, ніж раз на gap секунд
    play(n, { vol = 1, semi = 0, step = Math.round(semi / 3), pan = 0, far = 0, gap = n === "ping" ? .07 : n === "whiz" ? .16 : .05 } = {}) {
      if (!C || !sfxB || muted) return; const t = C.currentTime; if (n === "win" && vol < .8) { n = "fan"; vol *= 1.5; } const e = EV[n]; if (!e || t - (last[n] || -1) < gap) return; last[n] = t; const t0 = beat(t), rs = rate;
      e({ n(k, s, d, v, len) { const at0 = t0 + d * GRID / rs, m = midi(s + step, at0), l = info.notes[k], q = l.reduce((a, b) => Math.abs(b - m) < Math.abs(a - m) ? b : a); voice(k + q, at0, 2 ** ((m - q) / 12) * rs, v * vol * (.92 + .16 * Math.random()), pan + (k === "b" ? (d % 4 - 1.5) * .34 : k === "o" ? ((s & 3) - 1.5) * .3 : 0), len, far); },
        f(k, v, r = 1, d = 0) { voice(k, t + d, r * 2 ** (Math.max(-6, Math.min(6, semi)) / 24) * (.97 + .06 * Math.random()) * (rs < .8 ? .75 : 1), v * vol, pan, 0, far); } });
    },
    // fly — летимо, h — серія 0…1, sp — швидкість 0…1, d — небезпека, cl — фінал рівня 0…1, boss — велетень, hp — скільки в нього сил 0…1, cave — кротовина, slowed — чорна діра, scene — сцена історії, key — тональність місця в півтонах
    music({ fly, h = 0, sp = 0, d = 0, cl = 0, boss = 0, hp = 1, cave = 0, slowed = 0, scene = 0, key = 0 }) {
      if (!C || !lay.chords) return; const t = C.currentTime, set = (n, v, k = 1) => { if (lay[n]) lay[n].g.gain.setTargetAtTime(v, t, k); }, B = fly && boss && lay.boss ? 1 : 0, w = cave || B ? 0 : d * (1 - .7 * cl), F = lay.crown ? cl : 0, q = B ? 0 : 1; dng = fly ? w : 0; bos = B;
      if (B && !was.B) this.play("bossin"); if (F > .05 && !was.F && fly && !B) this.play("rise"); was = { B, F: F > .05 || was.F && F > .01 };
      set("chords", cave ? .9 : scene ? .85 : fly ? (.58 * (1 - .8 * w) * (1 - .25 * F) + .04) * (q || .22) : .8); set("figure", fly && !cave ? (.56 * (1 - w)) * q : 0); set("run", fly && !cave ? Math.min(.62, .10 * h + .50 * sp + .30 * F) * (1 - .6 * w) * q : 0, .8);
      set("melody", cave ? .75 : scene ? .62 : fly ? (.12 + .58 * h) * (1 - .75 * w) * (1 - .3 * F) * q : .42); set("danger", fly ? .62 * w : 0); set("crown", fly ? .92 * F * q : scene === 2 ? .8 : 0, F || scene ? 1.1 : .7); set("boss", B ? .9 + .2 * (1 - hp) : 0, B ? 1.1 : .45);
      if (lay.boss) lay.boss.f.frequency.setTargetAtTime(1500 + 11000 * (1 - hp) ** 1.2 + 900 * B, t, .6);
      // тональність міняється на початку такту, сповільнення — одразу
      const sl = slowed ? .62 : 1, K = B ? Math.round((1 - hp) * 2.4) : F > .3 ? 1 : 0, want = sl * 2 ** ((key + K) / 12), bar = Math.floor(at(t) / 2.4), go = bar !== barN; barN = bar; if (Math.abs(want - rate) > .001 && (go || (want < .8) !== (rate < .8) || !fly)) { const u = t - ph.t, k = (want < .8) !== (rate < .8) ? TAU : fly ? .05 : .6; ph = { p: at(t), t, r0: ph.r + (ph.r0 - ph.r) * Math.exp(-u / ph.tau), r: want, tau: k }; rate = want; for (const n in lay) lay[n].s.playbackRate.setTargetAtTime(want, t, k); }
      low.frequency.setTargetAtTime(slowed ? 700 : cave ? 2600 : 16000, t, .3);
    } };
})();
