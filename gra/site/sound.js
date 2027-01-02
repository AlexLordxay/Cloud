// «Політ зорі»: звук. У кожного світу своя музика (t1…t4) зі своїм розміром, темпом, інструментами; у велетня — окрема (boss).
// Шари теми звучать у такт: bed — основа, move — рух, lead — мелодія, lead2 — другий голос, danger — тривога, crown — фінал. «Диригент» (plot) сам міняє склад кожні чотири такти,
// а гра підштовхує його: серія, швидкість, каміння попереду, небезпека, фінал. Робить усе це gra/tools/music.py, звуки подій і голоси місць — gra/tools/sfx.py.
// Ноти звуків беруться з акорду, який музика грає цієї миті, тому ніколи не фальшивлять.
"use strict";
const SND = (() => {
  let C, out, mus, low, duck, veil, rev, info, muted = false, rate = 1, dng = 0, bos = 0, live = 0, acc = 0, trail = 0, pingT = 0, was = {}, cur = null, want = "t1", pend = null, bossS = null, ambT = 3, now0 = 0, zoneN = "", poor = (navigator.deviceMemory || 8) <= 3; const bank = {}, last = {}, lastV = {}, files = new Map(); try { muted = localStorage.getItem("gra-mute") === "1"; } catch {}
  const get = n => { let p = files.get(n); if (!p) { p = fetch("snd/" + n).then(r => { if (!r.ok) throw new Error(n); return r.arrayBuffer(); }); files.set(n, p); p.catch(() => files.delete(n)); } return p; };
  // розкодовуємо з меншою частотою: угорі там майже нічого нема, а пам'яті телефона йде менше
  const dec = async (n, hz) => { const b = await get(n), O = window.OfflineAudioContext || window.webkitOfflineAudioContext, go = c => new Promise((ok, no) => c.decodeAudioData(b.slice(0), ok, no)); if (!(C instanceof O)) try { return await go(new O(2, 32, hz)); } catch {} return go(C); };
  const mark = b => { const d = b.getChannelData(0); let i = 0; while (i < d.length && Math.abs(d[i]) < .3) i++; return i < b.sampleRate ? i / b.sampleRate : .05; };      // мітка на початку файлу — за нею звіряємо зсув кодека
  async function sheet(k, f, hz) { const b = await dec(f, hz); bank[k] = { b, at: mark(b) }; }

  /* ---------- тема: кілька петель, що йдуть разом ---------- */
  const TAU = .25, at = (S, t) => { const p = S.ph, u = Math.max(0, t - p.t); return p.p + p.r * u + (p.r0 - p.r) * p.tau * (1 - Math.exp(-u / p.tau)); };      // скільки секунд петлі пройдено, зі сповільненням біля чорної діри
  function mkSet(k) { const g = C.createGain(); g.gain.value = 0; g.connect(mus); const i = info.th[k]; return { k, g, lay: {}, i, loop: i.bar * i.n, ph: null, bar: -1, n0: 0, plot: null, off: false }; }
  function joinL(S, n, b) { const s = C.createBufferSource(), g = C.createGain(), t = C.currentTime + .08; if (!S.ph) S.ph = { p: S.from || 0, t, r0: rate, r: rate, tau: TAU }; s.buffer = b; s.loop = true; s.loopStart = info.pre; s.loopEnd = info.pre + S.loop; const p = S.ph; s.playbackRate.value = p.r + (p.r0 - p.r) * Math.exp(-Math.max(0, t - p.t) / p.tau); s.playbackRate.setTargetAtTime(p.r, t, p.tau); g.gain.value = 0; let to = S.g; if (n === "a") { to = C.createBiquadFilter(); to.type = "lowpass"; to.Q.value = .4; to.frequency.value = 2200; to.connect(S.g); } s.connect(g).connect(to); s.start(t, info.pre + at(S, t) % S.loop); S.lay[n] = { s, g, b, f: n === "a" ? to : null }; }
  function kill(S, sec) { if (!S || S.off) return; S.off = true; S.g.gain.cancelScheduledValues(C.currentTime); S.g.gain.setTargetAtTime(0, C.currentTime, sec / 3); setTimeout(() => { for (const n in S.lay) try { S.lay[n].s.stop(); } catch {} S.g.disconnect(); }, sec * 1000 + 300); }
  const HZ = { bed: 24000, danger: 24000, crown: 28000, lead2: 28000 };
  let busy = Promise.resolve(), nxt = [0, 0];
  // зміна теми: нова тихо вантажиться, стара грає далі; щойно готова основа — одна перетікає в іншу
  function theme(k, from, seed = 0, again) {
    if (!info || !info.th[k]) return; if (pend === k) { nxt = [from, seed]; return; }
    if (!pend && cur && cur.k === k && !cur.part) { if (!again || !cur.lay.crown) return; const o = cur, S = mkSet(k); S.from = (from || 0) * S.i.bar % S.loop; S.seed = seed; for (const n in o.lay) joinL(S, n, o.lay[n].b); cur = S; S.g.gain.setTargetAtTime(1, C.currentTime, .35); kill(o, 2); return; }      // та сама тема, новий політ — починаємо спочатку
    nxt = [from, seed]; pend = k; busy = busy.then(async () => { if (pend !== k) return; const S = mkSet(k); S.from = (nxt[0] || 0) * S.i.bar % S.loop; S.seed = nxt[1]; try { await sheet("ins_" + k, `ins_${k}.mp3`, 32000); for (const n of ["bed", "lead", "move", "danger", "crown", "lead2"]) { if (poor && n === "lead2") continue; const b = await dec(`${k}_${n}.mp3`, HZ[n] || 32000); if (pend && pend !== k) { S.part = true; return; } joinL(S, n, b); if (n === "bed") { const o = cur; cur = S; pend = null; S.g.gain.setTargetAtTime(1, C.currentTime, o ? .9 : .5); if (o) { kill(o, 3.5); for (const q in bank) if (q.startsWith("ins_") && q !== "ins_" + k) delete bank[q]; } } } } catch (e) { if (pend === k) pend = null; console.warn("музика не завантажилась", k, e); } }); }
  async function load() {
    try {
      info = await (await fetch("snd/snd.json")).json(); await sheet("sfx", "sfx.mp3", 32000); theme(want, ...nxt); await busy;
      const S = mkSet("boss"); S.g.gain.value = 1; for (const n of ["a", "b"]) S.lay[n] = { b: await dec(`boss_${n}.mp3`, 28000) }; bossS = S; if (!poor) await sheet("amb", "amb.mp3", 24000);
    } catch (e) { console.warn("звук не завантажився", e); }
  }
  // тема велетня щоразу починається спочатку
  let bossL = null;
  function bossGo(on) { if (on && !bossL && bossS) { bossL = mkSet("boss"); bossL.g.gain.value = 1; for (const n of ["a", "b"]) joinL(bossL, n, bossS.lay[n].b); } if (!on && bossL) { kill(bossL, 2.2); bossL = null; } }

  /* ---------- де зараз музика і які ноти їй пасують ---------- */
  const main = () => bos && bossL || cur, ladder = new Map(), rungs = a => { const q = a.join(); let l = ladder.get(q); if (!l) { l = []; for (let m = 40; m < 112; m++) if (a.includes(m % 12)) l.push(m); l.z = l.findIndex(m => m >= 60); ladder.set(q, l); } return l; };
  const grid = () => { const S = main(); return S ? S.i.grid : .075; }, chordAt = t => { const S = main(); return S && S.ph ? S.i.ch[Math.floor((at(S, t) + .06) / S.i.bar) % S.i.n] : [0, 4, 7, 9]; }, midi = (step, t) => { const l = rungs(chordAt(t)); return l[Math.max(0, Math.min(l.length - 1, l.z + step))]; };
  const beat = t => { const S = main(); if (rate < .8 || !S || !S.ph) return t; const g = S.i.grid, p = at(S, t), w = Math.ceil(p / g - .15) * g - p; return t + Math.max(0, w) / rate; };      // найближча дрібна доля, не далі 0,1 с
  const spin = (k, n) => { const T = info[k]; if (T[n]) return n; let c = 0; while (T[n + c]) c++; if (!c) return null; let i = Math.random() * c | 0; if (c > 1 && i === lastV[n]) i = (i + 1) % c; lastV[n] = i; return n + i; };      // той самий варіант двічі поспіль не звучить
  function voice(k, tab, n, t, rt, vol, pan, len, far = 0, move = 0) {
    const B = bank[k], m = tab && tab[n]; if (!m || !B || live > 60) return; const s = C.createBufferSource(), g = C.createGain(); s.buffer = B.b; s.playbackRate.value = rt; g.gain.value = vol; if (far > .15) { const f = C.createBiquadFilter(); f.type = "lowpass"; f.frequency.value = 11000 * (1 - far) ** 2 + 650; s.connect(f).connect(g); } else s.connect(g);      // далеке глухіше й більше лунає
    let to = g; if (C.createStereoPanner) { to = C.createStereoPanner(); const c = v => Math.max(-.95, Math.min(.95, v)); to.pan.setValueAtTime(c(pan), t); if (move) to.pan.linearRampToValueAtTime(c(pan + move), t + m[1] / rt); g.connect(to); } to.connect(out); if (rev && (far > .05 || k === "sfx")) { const w = C.createGain(); w.gain.value = .07 + .6 * far; to.connect(w).connect(rev); }
    if (len) { g.gain.setValueAtTime(vol, t + len); g.gain.setTargetAtTime(0, t + len, .05); } live++; s.onended = () => { live--; }; s.start(t, B.at + m[0], m[1]);
  }
  // музика на мить відступає; veil — ще й глухне, ніби вуха заклало
  function dip(k, back, dull) { const t = C.currentTime; duck.gain.cancelScheduledValues(t); duck.gain.setTargetAtTime(k, t, .02); duck.gain.setTargetAtTime(1, t + .12, back); if (dull) { veil.frequency.cancelScheduledValues(t); veil.frequency.setTargetAtTime(480, t, .02); veil.frequency.setTargetAtTime(18000, t + .35, back); } }

  /* ---------- з чого складено кожну подію ----------
     o.n(інструмент, щабель акорду, затримка в долях, гучність) — нота; o.f(звук, гучність, швидкість, затримка в секундах, рух між вухами) — фактура.
     p — щипок цього світу (арфа, калімба, скринька, гітара), b — його дзвін, o — орган; щабель 0 — перша нота акорду від «до» першої октави, чотири щаблі — октава */
  const EV = {
    // кожен слід пилу — окрема фраза зі своїм голосом: щипок, дзвін, октави або луна з другого боку; до кінця сліду голос міцнішає
    ping: o => { const t = C.currentTime; if (t - pingT > .9) { trail++; acc = 0; } pingT = t; const v = (.32 + Math.min(.26, acc * .018)) * (acc % 4 ? .82 : 1.12), k = trail % 4; acc++; if (k === 1) { o.n("b", 1, 0, v * .8); return; } o.n("p", k === 2 ? -1 : 1, 0, v); if (k === 2) o.n("p", 3, 1, v * .5); if (k === 3 && acc % 2) o.n("p", 5, 3, v * .42, 0, 1); if (k === 0 && acc % 8 === 1) o.n("b", 5, 2, .15); },
    click: o => { o.f("tick", .9); o.n("p", 5, 0, .22, .12); },
    near: o => o.f("near", 1), whiz: o => o.f("fly", 1, 1, 0, .9),
    shot: o => { acc++; o.f("chip", .16, 2.2); o.n("p", acc % 2 ? 6 : 8, 0, .2, .08); },
    flash: o => { o.f("bloom", .88); [[2, .26], [4, .22]].forEach(([s, v]) => o.n("o", s, 0, v)); [5, 7, 9, 11].forEach((s, i) => o.n("b", s, 1 + i, .30 - i * .05)); },
    bolt: o => { o.f("zap", 1); o.n("p", 9, 0, .2, .1); },
    smash: o => { o.f("smash", .95); o.n("p", 2 + (Math.random() * 5 | 0), 1, .24); }, chip: o => o.f("chip", 1),
    hit: o => { o.f("hit", 1.15); o.n("o", -2, 1, .26); o.n("o", -1, 5, .20); dip(.4, .55, true); },
    bonus: o => { o.f("pop", .9); [2, 3, 4, 6, 8].forEach((s, i) => o.n("p", s, i, .58 - i * .05)); o.n("b", 8, 5, .34); o.n("o", 2, 0, .24); },
    pick: o => { o.f("pop", 1); o.f("field", .5, 1.2, .05); [1, 3, 5, 8].forEach((s, i) => o.n("b", s, i * 2, .42 - i * .05)); },
    gem: o => { o.f("ice", .35, 1.3); [5, 7, 9, 12].forEach((s, i) => o.n("b", s, i, .50 - i * .08)); o.f("shimmer", .7, 1, .1); },
    gate: o => { o.f("pass", .8); o.n("o", 0, 0, .28); o.n("o", 2, 0, .30); o.n("b", 4, 1, .44); o.n("b", 6, 3, .28); },
    shield: o => { o.f("field", 1.2); [0, 2, 4].forEach((s, i) => o.n("b", s + 2, i, .36)); o.n("o", 2, 0, .24); },
    warn: o => { o.f("spark", 1); o.n("p", 4, 0, .36); o.n("p", 4, 4, .44); },
    thunder: o => { o.f("thunder", 1, 1, 0, .5); dip(.55, .6); },
    // велетень з'явився: музика завмирає, земля гуде під його ходою, рев — і вступає його тема
    bossin: o => { dip(.1, 1.3); o.f("boss", .55, .62); o.f("boss", .75, .55, .75); o.f("roar", .9, .85, 1.0, .5); o.f("thunder", .4, .6, .2); [-4, -2, 0].forEach((s, i) => o.n("o", s, 3 + i * 4, .30)); },
    throw: o => { o.f("boss", .28, 1.5); o.f("fly", .7, .75, .05); },
    growl: o => o.f("roar", .8, .9 + Math.random() * .3, 0, .7),
    // музика міняє склад: хвиля повітря перед повним складом або розсип дзвону перед затишшям
    grow: o => { o.f("pass", .5, .55); [0, 2, 4, 6].forEach((s, i) => o.n("b", s + 3, i, .16 + i * .05)); }, calm: o => { o.f("shimmer", .8, .8); o.n("o", 2, 0, .16); },
    // фінал рівня: вдих, сходинки дзвону вгору — і орган розкривається
    rise: o => { dip(.2, 1.3); o.f("shimmer", 1.2, 1, .05); [0, 1, 2, 3, 4, 5, 6, 8].forEach((s, i) => o.n("b", s + 1, i * 2, .28 + i * .04)); [0, 2, 4].forEach(s => o.n("o", s, 16, .46)); o.f("bloom", .8, .8, 1.2); },
    bosshit: o => { o.f("boss", .72); o.f("chip", .5, .8, .05); o.n("o", -2, 0, .22); },
    bossdie: o => { o.f("bossdie", .62); dip(.4, 1.1); [0, 2, 4, 6].forEach((s, i) => o.n("o", s, 6 + i * 2, .46)); [4, 5, 6, 8, 9, 10, 12].forEach((s, i) => o.n("b", s, 12 + i * 2, .46 - i * .03)); },
    hole: o => { o.f("hole", 1, 1, 0, -.6); dip(.5, 1.4); }, worm: o => { o.f("worm", 1, 1, 0, .6); [0, 2, 1, 3, 2, 4, 3, 5, 4, 6, 7, 8].forEach((s, i) => o.n("b", s + 1, 2 + i * 2, .18 + i * .02)); },
    gust: o => o.f("gust", 1.1, 1, 0, .8), jet: o => o.f("jet", 1), frost: o => o.f("ice", 1),
    zone: o => { o.f("pass", .45, .7); [0, 2, 4].forEach(s => o.n("o", s, 0, .36)); o.n("b", 4, 0, .46); o.n("b", 7, 4, .40); },
    mul: o => { [2, 4, 6, 8].forEach((s, i) => { o.n("p", s, i, .48); o.n("b", s, i, .2); }); },
    buy: o => { [2, 4, 5, 6, 8].forEach((s, i) => o.n("b", s, i, .50 - i * .04)); o.n("p", 0, 0, .5); o.f("shimmer", .7, 1, .2); },
    nitro: o => { o.f("burn", 1.1); o.f("pass", .9, 1.1, .12); [0, 2, 4].forEach(s => o.n("o", s, 0, .36)); [2, 4, 6, 8, 10].forEach((s, i) => o.n("p", s, i, .46)); },
    power: o => { o.f("bloom", .8, .9); o.f("field", 1, .8, .05); [0, 2, 4].forEach(s => o.n("o", s, 0, .42)); [3, 5, 7, 9].forEach((s, i) => o.n("b", s, i, .50 - i * .06)); },
    // капсули: 0 — поява, далі — відкриття; бронза скромна, срібло дзвінке, золото — на весь орган
    capB0: o => o.f("gust", 1.2), capB: o => { o.f("bloom", .55); [2, 4, 6].forEach((s, i) => o.n("p", s, i, .58)); o.n("b", 6, 4, .40); },
    capS0: o => { o.f("jet", 1.1, .75); o.f("thunder", .45); o.f("jet", .8, .9, .9); }, capS: o => { dip(.6, .9); o.f("bloom", 1.1); o.f("shimmer", 1.3, 1, .15); [0, 2, 4].forEach(s => o.n("o", s, 0, .48)); [2, 4, 6, 8, 10].forEach((s, i) => o.n("b", s, i * 2, .62 - i * .05)); },
    capG0: o => { dip(.6, 2.6); o.f("worm", .8); o.f("jet", .8, .7, 1.6); o.f("thunder", .7, 1, 2.5); [0, 4, 2, 6].forEach((s, i) => o.n("b", s + 2, 6 + i * 6, .30 + i * .05)); },
    crack: o => { o.f("ice", 1); o.f("smash", .45); o.n("o", 2, 0, .36); o.n("b", 5, 1, .5); },
    breath: o => { dip(.18, 1.1); [0, 1, 2, 3, 4, 5, 6, 7].forEach(s => o.n("b", s + 2, s, .20 + s * .03)); },
    capG: o => { o.f("bossdie", .8); o.f("shimmer", 1.6, 1, .25); o.f("shimmer", 1.3, .9, 1.9); [-4, 0, 2, 4].forEach(s => o.n("o", s, 0, .5)); [1, 3, 5].forEach(s => o.n("o", s, 10, .48)); [0, 2, 4, 6].forEach(s => o.n("o", s, 20, .55)); [2, 4, 5, 6, 8, 9, 10, 12, 13, 14].forEach((s, i) => o.n("b", s, 2 + i * 2, .64 - i * .035)); },
    // мала радість: зоря, медаль
    fan: o => { [0, 2, 4].forEach(s => o.n("o", s, 0, .46)); [4, 6, 8, 10].forEach((s, i) => o.n("b", s, i * 2, .66 - i * .06)); o.f("shimmer", 1, 1, .35); },
    win: o => { dip(.55, 1.6); [0, 2, 4].forEach(s => o.n("o", s, 0, .5)); [1, 3, 5].forEach(s => o.n("o", s, 8, .52)); [0, 2, 4, 6].forEach(s => o.n("o", s, 16, .58)); [4, 5, 6, 8, 9, 10, 12].forEach((s, i) => { o.n("b", s, 16 + i * 2, .62 - i * .04); o.n("p", s, 17 + i * 2, .3); }); o.f("shimmer", 1.2, 1, 1.5); },
    lose: o => { dip(.45, 2.2); o.f("hole", .5, .8); [6, 4, 3, 1].forEach((s, i) => { o.n("o", s, i * 6, .5); o.n("p", s, i * 6, .36); }); [-3, 0, 2].forEach(s => o.n("o", s, 25, .40)); } };

  /* ---------- голос місця: кожні кілька секунд здалеку чути щось своє ---------- */
  const PL = { neptune: ["whis", "deep", "ring"], uranus: ["deep", "ring", "whis"], saturn: ["sat", "ring", "sat"], jupiter: ["jup", "whis", "jup"], belt: ["rock", "rock", "radio"], mars: ["mars"], moon: ["radio", "deep"], earth: ["radio", "whis"], sun: ["sun"], mercury: ["sun", "deep"], venus: ["mars", "deep", "rock"], comet: ["ring", "mars"], pluto: ["deep", "ring"], kuiper: ["ring", "deep", "rock"], helio: ["plas", "plas", "deep"], proxima: ["sun", "plas"], orion: ["deep", "plas"], rogue: ["deep", "rock"], pulsar: ["puls"], sgr: ["deep", "plas"] };
  function place(z, dt, calm) { if (!bank.amb || !z || !PL[z]) return; if (z !== zoneN) { zoneN = z; ambT = Math.min(ambT, 1.2); } if ((ambT -= dt) > 0) return; ambT = 4.5 + Math.random() * 5; const n = spin("amb", PL[z][Math.random() * PL[z].length | 0]), a = (Math.random() < .5 ? -1 : 1) * (.5 + .45 * Math.random()); if (n) voice("amb", info.amb, n, C.currentTime + .02, (.9 + .22 * Math.random()) * (rate < .8 ? .7 : 1), (.55 + .3 * Math.random()) * calm, a, 0, .25 + .3 * Math.random(), -a * 1.3); }

  /* ---------- диригент: хто грає в ці чотири такти ---------- */
  // [bed, move, lead, lead2]: мелодія здалеку — рух — повна пісня — другий голос сам — розгін — усі разом — самий ритм — мелодія й простір
  const PLOT = [[.75, 0, .85, 0], [.5, .9, 0, 0], [.9, .85, 1, 0], [.22, 0, 0, 1], [.45, 1, 0, .7], [1, .95, 1.05, .6], [0, .8, 0, 0], [1, 0, .95, .4]], FIRST = [0, 3, 6, 1, 7, 4, 3, 0, 6, 5];
  return {
    get muted() { return muted; },
    get state() { return { th: cur && cur.k, lay: cur ? Object.keys(cur.lay) : [], g: cur && Object.fromEntries(Object.entries(cur.lay).map(([k, l]) => [k, +l.g.gain.value.toFixed(2)])), bar: cur && cur.bar, rate, bos, boss: !!bossS, bank: Object.keys(bank), rev: !!rev, run: C && C.state }; },      // для перевірок
    start() {
      if (C) { if (C.state !== "running") C.resume(); return; } const A = window.AudioContext || window.webkitAudioContext; if (!A) return;
      C = new A(); out = C.createGain(); out.gain.value = muted ? 0 : .9; const k = C.createDynamicsCompressor(), lim = C.createDynamicsCompressor(); k.threshold.value = -9; k.knee.value = 14; k.ratio.value = 2; k.attack.value = .03; k.release.value = .3; lim.threshold.value = -3; lim.knee.value = 2; lim.ratio.value = 20; lim.attack.value = .002; lim.release.value = .1; out.connect(k).connect(lim).connect(C.destination);      // лише легке вирівнювання: удари лишаються ударами, обмежувач — щоб нічого не хрипіло
      low = C.createBiquadFilter(); low.type = "lowpass"; low.frequency.value = 18000; veil = C.createBiquadFilter(); veil.type = "lowpass"; veil.Q.value = .3; veil.frequency.value = 18000; duck = C.createGain(); mus = C.createGain(); mus.gain.value = 1; mus.connect(low).connect(veil).connect(duck).connect(out);
      try { const n = C.sampleRate * 2.6 | 0, I = C.createBuffer(2, n, C.sampleRate); for (let c = 0; c < 2; c++) { const d = I.getChannelData(c); let y = 0; for (let i = 0; i < n; i++) { const u = i / C.sampleRate; y += (Math.random() * 2 - 1 - y) * (.6 * Math.exp(-u * 1.5) + .07); d[i] = y * Math.exp(-u * 2.7) * Math.min(1, u / .018); } for (let j = 0; j < 9; j++) d[(.006 + .07 * Math.random() ** 1.3) * C.sampleRate | 0] += (Math.random() < .5 ? -1 : 1) * .8; } const cv = C.createConvolver(), g = C.createGain(); cv.buffer = I; g.gain.value = .85; rev = C.createGain(); rev.connect(cv).connect(g).connect(out); } catch { rev = null; } load();
    },
    pause(p) { if (C) p ? C.suspend() : C.resume(); },
    mute(m) { muted = m; if (out) out.gain.setTargetAtTime(m ? 0 : .9, C.currentTime, .05); try { localStorage.setItem("gra-mute", m ? "1" : "0"); } catch {} },
    // наперед: у якого світу зараз буде музика і з котрого такту її почати
    theme(k, from, seed, again) { want = k; nxt = [from, seed]; if (C && info) theme(k, from, seed, again); },
    // step — вище чи нижче на стільки щаблів акорду (або semi — приблизно в півтонах), pan — ліворуч/праворуч; той самий звук не частіше, ніж раз на gap секунд
    play(n, { vol = 1, semi = 0, step = Math.round(semi / 3), pan = 0, far = 0, gap = n === "ping" ? .07 : n === "whiz" ? .16 : .05 } = {}) {
      if (!C || !bank.sfx || muted) return; const t = C.currentTime; if (n === "win" && vol < .8) { n = "fan"; vol *= 1.5; } const e = EV[n]; if (!e || t - (last[n] || -1) < gap) return; last[n] = t; const t0 = beat(t), rs = rate, S = main(), ik = "ins_" + (cur ? cur.k : want);
      e({ n(k, s, d, v, len, flip) { const at0 = t0 + d * grid() / rs, m = midi(s + step, at0), l = info.notes[k], q = l.reduce((a, b) => Math.abs(b - m) < Math.abs(a - m) ? b : a), own = k !== "o"; voice(own ? ik : "sfx", own ? info.ins[cur ? cur.k : want] : info.sfx, k + q, at0 + Math.random() * .012, 2 ** ((m - q) / 12) * rs, v * vol * (.84 + .3 * Math.random()), (flip ? -1 : 1) * (pan || (flip ? .6 : 0)) + (k === "b" ? (d % 4 - 1.5) * .34 : k === "o" ? ((s & 3) - 1.5) * .3 : 0), len, far); },
        f(k, v, r = 1, d = 0, mv = 0) { const q = spin("sfx", k); if (q) voice("sfx", info.sfx, q, t + d, r * 2 ** (Math.max(-6, Math.min(6, semi)) / 24) * (.92 + .16 * Math.random()) * (rs < .8 ? .7 : 1), v * vol * (.88 + .24 * Math.random()), pan, 0, far, mv * (pan ? -Math.sign(pan) * .9 : Math.random() < .5 ? 1 : -1)); } });
    },
    // fly — летимо, h — серія 0…1, sp — швидкість і каміння попереду 0…1, d — небезпека, cl — фінал рівня 0…1, boss — велетень, hp — скільки в нього сил 0…1, cave — кротовина, slowed — чорна діра, scene — сцена історії, key — тональність у півтонах, zone — місце
    music({ fly, h = 0, sp = 0, d = 0, cl = 0, boss = 0, hp = 1, cave = 0, slowed = 0, scene = 0, key = 0, zone = "" }) {
      if (!C || !cur || !cur.lay.bed) return; const t = C.currentTime, dt = Math.min(.5, Math.max(0, t - now0)); now0 = t; const S = cur, set = (n, v, k = 1) => { if (S.lay[n]) S.lay[n].g.gain.setTargetAtTime(v, t, k); }, B = fly && boss && bossS ? 1 : 0, w = cave || B ? 0 : d * (1 - .7 * cl), F = S.lay.crown ? cl : 0, q = B ? 0 : 1; dng = fly ? w : 0;
      if (B && !was.B) { this.play("bossin"); bossGo(true); } else if (!B && was.B) bossGo(false); bos = B; if (F > .05 && !was.F && fly && !B) this.play("rise"); was = { B, F: F > .05 || was.F && F > .01 };
      // новий такт: раз на чотири диригент міняє склад
      const bar = Math.floor(at(S, t) / S.i.bar), newBar = bar !== S.bar; if (newBar) { S.bar = bar; const u = Math.floor((bar - (S.from || 0) / S.i.bar) / 4); if (!S.plot || u !== S.u) { S.u = u; const n = PLOT[(u + FIRST[(S.seed || 0) % 10] + PLOT.length * 9) % PLOT.length], o = S.plot; S.plot = n; if (o && fly && !B && !w && !F) this.play(n[0] + n[1] + n[2] + n[3] > o[0] + o[1] + o[2] + o[3] + .7 ? "grow" : "calm"); } } const P = S.plot || PLOT[0];
      const c = (i, lo) => Math.max(P[i], lo), x = 1 - .85 * F;
      set("bed", (cave ? .9 : scene ? .8 : fly ? P[0] * (1 - .6 * w) * (1 - .55 * F) : .9) * (q || .0), B ? .5 : 1.1);
      set("move", fly && !cave ? c(1, Math.min(1, Math.max(0, sp - .4) * 1.7)) * .92 * (1 - .75 * w) * x * q : cave ? .35 : 0, B ? .4 : .9);
      set("lead", cave ? 0 : scene ? .75 : fly ? c(2, h > .7 ? .9 * h : 0) * .9 * (1 - .65 * w) * x * q : .62, B ? .4 : .9); set("lead2", fly && !cave ? P[3] * .8 * (1 - .8 * w) * x * q : cave ? .8 : 0, B ? .4 : .9);
      set("danger", fly ? .95 * w * (1 - .6 * F) : 0, .7); set("crown", fly ? F * q : scene === 2 ? .8 : 0, F || scene ? 1.0 : .7);
      if (bossL) { const z = 1 - hp, b = (n, v, k) => bossL.lay[n].g.gain.setTargetAtTime(v, t, k); b("a", .95, .9); b("b", Math.min(1, Math.max(0, (z - .22) * 1.9)), .9); bossL.lay.a.f.frequency.setTargetAtTime(2200 + 12000 * Math.min(1, z * 1.6), t, .6); }
      if (fly && !scene) place(zone, dt, B ? .5 : 1);
      // тональність міняється на початку такту, сповільнення — одразу
      const sl = slowed ? .62 : 1, K = B ? Math.round((1 - hp) * 2.4) : F > .3 ? 1 : 0, wn = sl * 2 ** ((key + K) / 12); if (Math.abs(wn - rate) > .001 && (newBar || B || (wn < .8) !== (rate < .8) || !fly)) { const k = (wn < .8) !== (rate < .8) ? TAU : fly ? .05 : .6; for (const Z of [S, bossL]) { if (!Z || !Z.ph) continue; const u = t - Z.ph.t; Z.ph = { p: at(Z, t), t, r0: Z.ph.r + (Z.ph.r0 - Z.ph.r) * Math.exp(-u / Z.ph.tau), r: wn, tau: k }; for (const n in Z.lay) Z.lay[n].s.playbackRate.setTargetAtTime(wn, t, k); } rate = wn; }
      low.frequency.setTargetAtTime(slowed ? 700 : cave ? 3200 : 18000, t, .3);
    } };
})();
