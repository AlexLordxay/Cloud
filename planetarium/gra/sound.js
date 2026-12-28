// «Політ зорі»: звук. Музика — чотири шари однакової довжини, що звучать разом: гра лише додає й прибирає їх.
// Звуки подій — один файл sfx.mp3 із таблицею в snd.json (робить videos/tools/scenes/gra/sound.py).
"use strict";
const SND = (() => {
  let C, out, mus, low, info, sfxB, sfxAt = 0, muted = false, slow = 1; const lay = {}, last = {}; try { muted = localStorage.getItem("gra-mute") === "1"; } catch {}
  const get = async n => { const r = await fetch("snd/" + n); if (!r.ok) throw new Error(n); return r.arrayBuffer(); }, dec = b => new Promise((ok, no) => C.decodeAudioData(b, ok, no));
  async function load() {
    try {
      info = await (await fetch("snd/snd.json")).json();
      sfxB = await dec(await get("sfx.mp3")); const d = sfxB.getChannelData(0); let i = 0; while (i < d.length && Math.abs(d[i]) < .3) i++; sfxAt = i < C.sampleRate ? i / C.sampleRate : .05;      // мітка на початку файлу
      const names = ["chords", "figure", "melody", "danger"], B = []; for (const n of names) B.push(await dec(await get(n + ".mp3")));
      const t = C.currentTime + .1; names.forEach((n, k) => { const s = C.createBufferSource(), g = C.createGain(); s.buffer = B[k]; s.loop = true; s.loopStart = info.pre; s.loopEnd = info.pre + info.loop; g.gain.value = 0; s.connect(g).connect(mus); s.start(t, info.pre); lay[n] = { s, g }; });
    } catch (e) { console.warn("звук не завантажився", e); }
  }
  return {
    get muted() { return muted; },
    start() {
      if (C) { if (C.state !== "running") C.resume(); return; } const A = window.AudioContext || window.webkitAudioContext; if (!A) return;
      C = new A(); out = C.createGain(); out.gain.value = muted ? 0 : .9; const k = C.createDynamicsCompressor(); k.threshold.value = -14; k.ratio.value = 4; out.connect(k).connect(C.destination);
      low = C.createBiquadFilter(); low.type = "lowpass"; low.frequency.value = 16000; mus = C.createGain(); mus.gain.value = 1; mus.connect(low).connect(out); load();
    },
    pause(p) { if (C) p ? C.suspend() : C.resume(); },
    mute(m) { muted = m; if (out) out.gain.setTargetAtTime(m ? 0 : .9, C.currentTime, .05); try { localStorage.setItem("gra-mute", m ? "1" : "0"); } catch {} },
    // semi — зсув у півтонах, pan — ліворуч/праворуч; той самий звук не частіше, ніж раз на gap секунд
    play(n, { vol = 1, semi = 0, pan = 0, gap = .03, vary = .03 } = {}) {
      if (!C || !sfxB || muted) return; const m = info.sfx[n], t = C.currentTime; if (!m || t - (last[n] || -1) < gap) return; last[n] = t;
      const s = C.createBufferSource(), g = C.createGain(); s.buffer = sfxB; s.playbackRate.value = 2 ** (semi / 12) * (1 + (Math.random() - .5) * vary * 2) * (slow < .9 ? .7 : 1); g.gain.value = vol; s.connect(g);
      if (C.createStereoPanner) { const p = C.createStereoPanner(); p.pan.value = Math.max(-.8, Math.min(.8, pan)); g.connect(p).connect(out); } else g.connect(out); s.start(t, sfxAt + m[0], m[1]);
    },
    // шари: h — серія 0…1, d — небезпека 0…1, fly — чи летимо, cave — усередині кротовини
    music({ fly, h = 0, d = 0, cave = 0, slowed = 0 }) {
      if (!C || !lay.chords) return; const t = C.currentTime, set = (n, v) => lay[n].g.gain.setTargetAtTime(v, t, 1.1), w = cave ? 0 : d;
      set("chords", cave ? .9 : (fly ? .62 : .8) * (1 - .8 * w)); set("figure", fly && !cave ? .60 * (1 - w) : 0); set("melody", cave ? .75 : fly ? (.12 + .60 * h) * (1 - .75 * w) : .42); set("danger", fly ? .62 * w : 0);
      const sl = slowed ? .62 : 1; if (sl !== slow) { slow = sl; for (const n in lay) lay[n].s.playbackRate.setTargetAtTime(sl, t, .25); } low.frequency.setTargetAtTime(slowed ? 700 : cave ? 2600 : 16000, t, .3);
    } };
})();
