// «Політ зорі»: історія. Вступ перед першим рівнем, кінцева сцена після кожного рівня першого світу й велика сцена наприкінці світу.
// Ти — іскра, що ще не стала зорею. Зорі справді народжуються з пилу й газу; іскра, її політ і лист «Вояджера» — вигадка гри (facts.md).
"use strict";
const INTRO = ["Зорі народжуються з пилу й газу", "Цій забракло зовсім трохи", "Лишилася іскра", "Це ти"];
const WEND = ["Велетень розсипався над Землею зорепадом", "Люди підняли голови — й побачили тебе", "А ще дістали листа:\n«Я досі лечу. Вояджер-2»", "Тепер на тебе дивляться.\nТа ти ще іскра, а не зоря", "Найближча зоря — Сонце.\nЛетімо вчитися світити"];
const CN = { k: "", t: 0, off: 0, i: -1, lit: 1, L: [] };      // k: in — вступ, out — кінець рівня, w1 — кінець світу

/* ---------- рядки на екрані ---------- */
function cineLine(s, low) { const e = $("cineT"); e.className = ""; void e.offsetWidth; e.textContent = s; $("cine").classList.toggle("low", !!low); if (s) e.className = "on"; }
function cineOn(k, L, skip) { Object.assign(CN, { k, t: 0, off: 0, i: -1, lit: 1, L, sh: [], done: false, w1: false, ship: null, b: 0, b2: 0, me: 0, heat: 0, spark: 0 }); $("cine").classList.add("on"); $("cineX").style.display = skip ? "" : "none"; cineLine(""); $("hud").classList.remove("on"); $("fl").classList.remove("on"); $("pz").classList.remove("on"); $("pw").classList.remove("on"); $("tut").className = ""; $("toast").classList.remove("on"); $("dockT").style.display = "none"; }
function cineOff() { CN.k = ""; $("cine").classList.remove("on"); cineLine(""); nebC.m.visible = false; nightG.visible = false; for (const m of [bornR, bornS, ...bornP, ...loopsM]) m.visible = false; metM.forEach(m => m.visible = false); $("end").classList.remove("mini"); }

/* ---------- вступ ---------- */
const IT = [0, 4.2, 8.2, 11.4, 14.2];      // коли починається кожен рядок і коли вступ закінчується
function introStart() { mode = "pick"; G.hold = 5; cineOn("in", INTRO, true); show(""); $("pz").classList.remove("on"); SND.play("breath"); }
function introEnd() { sv.story = 1; save(); cineOff(); G.hold = 0; mode = "fly"; G.v = 12; for (const q of [dustC, dustK, goldC, spkC, gemGlow]) q.m.visible = true; for (const q of rocks) q.visible = true; $("hud").classList.add("on"); $("fl").classList.add("on"); $("pz").classList.add("on"); G.pulse = 1.8; }
// хмара пилу, що стискається довкола іскри
const nebN = 420, nebC = cloud(nebN, 1.5), NB = Array.from({ length: nebN }, (_, i) => ({ a: (i % 3) * 2.094 + rnd(-.55, .55), r: Math.sqrt(Math.random()) * 15 + 1.2, y: rnd(-1, 1) * rnd(0, 1), v: rnd(.7, 1.3), c: new T3.Color(i % 4 ? 0xff9a4a : 0x7f9cff).lerp(new T3.Color(0xffe2b0), Math.random() * .5) })); nebC.m.visible = false;
function introDraw(dt) {
  const t = CN.t, grow = smooth(t / 2.5), fall = smooth((t - 1) / 3.6), out = smooth((t - 4.9) / 2.4), R0 = mix(1, .26, fall) + out * 1.9, heat = smooth((t - 3.2) / 1.3) * (1 - smooth((t - 4.9) / 1.2)); nebC.m.visible = out < 1;
  NB.forEach((p, i) => { p.a += dt * p.v * (.3 + 1.7 * fall * (1 - out)) * 4 / (2 + p.r * R0); const r = p.r * R0, w = p.a - p.r * .28 * (1 + fall), b = grow * (1 - out) * mix(.75, .42, fall) * (.55 + .45 * Math.sin(t * 2 + i)); nebC.p.setXYZ(i, G.x + Math.cos(w) * r, G.y + p.y * r * .16 + Math.sin(w) * r * .42, Math.sin(w) * r * .7); nebC.c.setXYZ(i, p.c.r * b, p.c.g * b, p.c.b * b); }); nebC.p.needsUpdate = nebC.c.needsUpdate = true;
  CN.lit = .12 + .1 * heat; if (heat > .5 && !CN.b) { CN.b = 1; glare("#ffd9a0", .28, 1); SND.play("gate", { semi: 3 }); } CN.heat = heat; CN.spark = smooth((t - 7.4) / 1.6); CN.me = smooth((t - 11.2) / 1.6); if (CN.me > .02 && !CN.b2) { CN.b2 = 1; burst(G.x, G.y, 40, 0xffd48a, 7); SND.play("bonus", { step: 1 }); }
}

/* ---------- кінець рівня: герой відлітає до наступного світу ---------- */
function outro(win) {
  const l = lvNow(), o = one(); $("end").classList.add("mini"); $("toHome").textContent = "Меню"; SND.play(win ? "win" : "lose"); if (!win) { $("hud").classList.remove("on"); $("fl").classList.remove("on"); setTimeout(() => { if (mode === "end") endShow(); }, 900); return; }
  cineOn("out", o.o || [], false); G.inv = 0; G.boost = 0; if (o.w === "ship") { G.ride = null; TL = HR.tl; CN.ship = "ray"; setShip("ray"); } if (o.w === "ships") { G.ride = null; TL = HR.tl; CN.ship = "ram"; setShip("ram"); } if (o.w === "race") { CN.ship = l.rv; setShip(l.rv); } if (o.w === "giant") CN.w1 = true;
}
function endShow() { $("cine").classList.remove("on"); label(); show("end"); $("end").scrollTop = 0; }
function outEnd() { if (CN.w1) { CN.w1 = false; return w1Start(); } CN.done = true; endShow(); }
const lineT = () => 2.9;

/* ---------- кінець світу: нічна Земля ---------- */
const nightG = new T3.Group(); nightG.visible = false; S.add(nightG); let nightM = null;
function nightMake() {
  const t = new T3.TextureLoader().load("tex/night.webp"); t.encoding = T3.sRGBEncoding; t.anisotropy = 4; const d = ZONES.earth.m.material.map; nightM = new T3.Mesh(new T3.SphereGeometry(70, 128, 96), new T3.ShaderMaterial({ uniforms: { n: { value: t }, d: { value: d }, k: { value: 0 } }, vertexShader: "varying vec2 u;varying vec3 w,v;void main(){u=uv;vec4 p=modelViewMatrix*vec4(position,1.);w=normalize(mat3(modelMatrix)*normal);v=normalize(-p.xyz);gl_Position=projectionMatrix*p;}",
    fragmentShader: "uniform sampler2D n,d;uniform float k;varying vec2 u;varying vec3 w,v;void main(){vec3 L=texture2D(n,u).rgb;vec3 D=texture2D(d,u).rgb;float l=dot(L,vec3(.33));float s=smoothstep(.03,.34,dot(w,normalize(vec3(-.72,-.22,-.62))));vec3 c=D*vec3(.02,.034,.07)+vec3(1.,.72,.36)*(smoothstep(.012,.2,l)*.5+smoothstep(.1,.5,l)*1.25)*(1.-s)+D*s*.9*vec3(1.,.86,.7);gl_FragColor=vec4(c*k,1.);\n#include <encodings_fragment>\n}" }));
  nightM.rotation.y = -(31.2 + 90) * Math.PI / 180; const a = new T3.Group(); a.rotation.x = (48.5 - 74) * Math.PI / 180; a.add(nightM); nightG.add(a, rim(0x5f9cff, 70)); nightG.userData.a = a;
}
// вогняні риси зорепаду
const metM = Array.from({ length: 22 }, () => { const m = new T3.Mesh(new T3.PlaneGeometry(1, 1), shader({}, "void main(){float y=(u.y-.5)*2.,w=mix(.06,.5,pow(u.x,2.4));float e=exp(-y*y/(w*w))*pow(u.x,1.7)*smoothstep(1.,.97,u.x);gl_FragColor=vec4(mix(vec3(1.,.42,.12),vec3(1.,.95,.8),pow(u.x,3.))*e*k*1.5,1.);}", { blending: T3.AdditiveBlending })); m.visible = false; S.add(m); return m; });
function w1Start() { const wd = (one() && one().w2 ? LEVELS[G.lvl].w : 0) + 1, E = WENDS[wd]; if (!E && !nightM) nightMake(); cineOn("w1", E ? E.L : WEND, true); CN.wd = wd; CN.E = E || null; CN.WT = E ? E.T : WT; CN.hk = 1; if (wd === 1) sv.w1 = 1; save(); for (const p of PL) p.s = null; for (const q in W) if (Array.isArray(W[q])) W[q] = []; $("flash").style.cssText = "opacity:1;background:#fff3da"; requestAnimationFrame(() => $("flash").style.cssText = "opacity:0;transition:opacity 1.6s;background:#fff3da"); SND.play("bossdie", { vol: .6 }); }
const WT = [0, 4.4, 8.6, 13.8, 18.4, 23.2];
function w1Draw(dt, t) {
  const k = smooth(CN.t / 1.2); nightG.visible = true; nightG.position.set(0, -84, -58); nightG.userData.a.rotation.z = .02 * Math.sin(CN.t * .1); nightG.rotation.y = -.05 + CN.t * .006; nightM.material.uniforms.k.value = k;
  // зорепад: уламки велетня згоряють над краєм планети
  if (CN.t < 8 && Math.random() < dt * mix(26, 3, CN.t / 8)) { const x = rnd(-34, 30), y = rnd(10, 26); CN.sh.push({ x, y, z: rnd(-52, -24), vx: rnd(14, 26), vy: -rnd(11, 20), l: 1 }); }
  for (const m of CN.sh) { m.l -= dt * .75; m.x += m.vx * dt; m.y += m.vy * dt; if (Math.random() < dt * 20) Object.assign(SP[spi++ % 320], { x: m.x, y: m.y, z: m.z, vx: m.vx * .2, vy: m.vy * .2, vz: 0, l: rnd(.4, .8) * m.l, c: 0xff9a50 }); } CN.sh = CN.sh.filter(m => m.l > 0);
  metM.forEach((g, i) => { const m = CN.sh[i]; g.visible = !!m; if (!m) return; const L = 7 + 5 * (1 - m.l), a = Math.atan2(m.vy, m.vx); g.position.set(m.x - Math.cos(a) * L / 2, m.y - Math.sin(a) * L / 2, m.z); g.rotation.set(0, 0, a); g.scale.set(L, .8, 1); g.material.uniforms.k.value = Math.sin(Math.min(1, m.l) * 3.14) * 1.3; });
}

/* ---------- крок і камера ---------- */
function cineNext() { const L = CN.L, T = CN.k === "in" ? IT : CN.WT || WT; if (CN.k === "in") { if (CN.t < .8) return; const j = T.findIndex(v => v > CN.t); if (j < 0 || j >= L.length) return introEnd(); CN.t = T[j]; } else if (CN.k === "w1") { if (CN.t < 1) return; const j = T.findIndex(v => v > CN.t); if (j < 0 || j >= L.length) return w1End(); CN.t = T[j]; } else if (CN.k === "out" && !CN.done && CN.t > .9) { if (CN.i < CN.L.length - 1) CN.t = .7 + (CN.i + 1) * lineT(); else outEnd(); } }
function w1End() { CN.done = true; $("cine").classList.remove("on"); CN.hold = true; endShow(); }
function cineStep(dt) {
  if (!CN.k) return; CN.t += dt; const L = CN.L, T = CN.k === "in" ? IT : CN.k === "w1" ? CN.WT : null; if (CN.done) return; const i = T ? T.reduce((a, v, j) => CN.t >= v + .5 && j < L.length ? j : a, -1) : Math.min(L.length - 1, Math.floor((CN.t - .7) / lineT())); if (i !== CN.i && i >= 0) { CN.i = i; cineLine(L[i], CN.k !== "in"); if (CN.k === "w1" && i) SND.play("zone", { semi: i * 2, vol: .7 }); }
  if (CN.k === "in" && CN.t > IT[IT.length - 1]) introEnd(); else if (CN.k === "w1" && CN.t > CN.WT[CN.WT.length - 1]) w1End(); else if (CN.k === "out" && CN.t > .7 + Math.max(1, L.length) * lineT() + .2) outEnd();
}
// камера сцен: рахується після звичайної
function cineCam(dt, t) {
  if (!CN.k) return; const wide = innerWidth > innerHeight, c = cam.position;
  if (CN.k === "in") { introDraw(mode === "pick" ? dt : 0); const q = smooth((CN.t - 7) / 6.6), d = mix(mix(44, 30, smooth(CN.t / 6)), wide ? 15 : 17.5, q); c.set(mix(Math.sin(CN.t * .12) * 9, c.x, q), mix(G.y + 5, c.y, q), d); cam.lookAt(mix(G.x, c.x, q), mix(G.y + (wide ? 0 : -1.5), c.y - .055 * d, q), 0); }
  if (CN.k === "out") { const e = smooth(CN.t / 1.6); CN.off += G.v * dt * e; c.z += CN.off; c.y += 2.4 * e; const p = PL.find(p => p.set && p.set.d !== undefined && p.g.visible); if (p) { const y = Math.atan2(c.x - p.g.position.x, c.z - p.g.position.z) * .42, x = Math.atan2(p.g.position.y - c.y, c.z - p.g.position.z) * .3; cam.rotation.set(mix(cam.rotation.x, x - .05, e), mix(cam.rotation.y, y, e), cam.rotation.z * (1 - e), "YXZ"); } }
  if (CN.k === "w1" && CN.E) { c.set(0, 6, 17.5); cam.rotation.set(CN.wd === 4 ? -.02 : .02, 0, 0, "YXZ"); cam.updateMatrixWorld(); CN.E.draw(dt, t); } else if (CN.k === "w1") { w1Draw(dt, t); c.set(0, 6, 17.5); cam.rotation.set(-.20, 0, 0, "YXZ"); const q = smooth((CN.t - 1.5) / 6), x = mix(-9, 1.5, q) + .4 * Math.sin(t * .5), y = mix(8, 10.5, q) + .3 * Math.sin(t * .7); CN.hx = x; CN.hy = y; }
  cam.updateMatrixWorld();
}
// герой у сценах: іскра у вступі, далека зоря в кінці; на першому рівні росте з кожною пилинкою
const heroStar = new T3.Mesh(new T3.PlaneGeometry(1, 1), farSun.material.clone()); heroStar.visible = false; heroStar.renderOrder = 6; S.add(heroStar);
function oneHero(t) {
  const o = one(), body = HR.plane ? orb : hero; heroStar.visible = false; if (o && o.w === "light" && CN.k !== "in" && mode !== "start") { const k = mix(.62, 1, clamp((G1.lit - .2) / .6, 0, 1)); body.scale.multiplyScalar(k); halo.scale.multiplyScalar(k); halo.material.opacity *= k; if (HR.plane) orb.material.uniforms.k.value *= mix(.72, 1, k); } if (!CN.k) return;
  const put1 = (x, y, z, s, k) => { heroStar.visible = true; heroStar.position.set(x, y, z); heroStar.quaternion.copy(cam.quaternion); heroStar.scale.setScalar(s); heroStar.material.uniforms.k.value = k; };
  if (CN.k === "in") { const m = CN.me || 0; body.visible = m > .01; body.scale.multiplyScalar(.5 + .5 * m); if (HR.plane) orb.material.uniforms.k.value = m * .8; for (const q of [dustC, dustK, goldC, spkC, gemGlow]) q.m.visible = m > .6; for (const q of rocks) q.visible = m > .6; for (const q of starM) if (m <= .6) q.visible = false; for (const p of PL) if (p.set) p.g.visible = p.g.visible && m > .05; tail.visible = m > .5; tail.material.opacity = (m - .5) * 2; halo.visible = true; halo.scale.setScalar(5.2); halo.material.opacity = .42 * m + .5 * (CN.heat || 0); disc.visible = false; put1(G.x, G.y, .2, mix(5, 9, CN.spark || 0) * (1 + .06 * Math.sin(t * 9)) + 26 * (CN.heat || 0), Math.max(CN.heat || 0, (CN.spark || 0) * (1 - m))); }
  if (CN.k === "out") { const k = smooth((CN.off - 8) / 50); if (k) put1(G.x, G.y, .3, 8 + CN.off * .5, k); tail.material.opacity *= 1 - .6 * k; if (CN.ship) { const u = CN.t, e = smooth(u / 3); shipG.visible = true; shipG.position.set(G.x + mix(CN.ship === "ray" && one().w === "ship" ? 0 : -3.4, 7, e), G.y + mix(0, 4.5, e), mix(0, -26, e)); shipG.rotation.set(.12 * e, -.25 * e, -6.283 * smooth((u - .5) / 1.6), "YXZ"); shipG.scale.setScalar(1); const b = shipB[shipNow]; b.j.forEach((q, i) => q.scale.setScalar(q.userData.s * (1.5 + .2 * Math.sin(t * 31 + i)))); } }
  if (CN.k === "w1") put1(CN.hx, CN.hy, -18, 30 * (1 + .05 * Math.sin(t * 3)), smooth((CN.t - .6) / 1.2) * (CN.wd === 4 ? CN.hk : 1));
}
$("cine").addEventListener("pointerdown", e => { if (e.target === $("cineX")) return; e.preventDefault(); cineNext(); }); $("cineX").onclick = () => CN.k === "in" ? introEnd() : CN.k === "w1" ? w1End() : 0; addEventListener("keydown", e => { if (CN.k && !CN.done && !e.repeat && ["Enter", "Space", "Escape"].includes(e.code)) { e.preventDefault(); e.code === "Escape" && $("cineX").style.display !== "none" ? $("cineX").onclick() : cineNext(); } });
