// «Політ зорі» — гра Небозводу. Куля світла летить від Нептуна до Землі.
// Гравець стоїть у z = 0, світ їде назустріч: предмет із координатою s видно в точці z = -(s - пройдено).
"use strict";
{
const $ = id => document.getElementById(id), T3 = THREE, rnd = (a, b) => a + Math.random() * (b - a);
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k, smooth = x => (x = clamp(x, 0, 1), x * x * (3 - 2 * x));
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const LEG = 360, FX = 5, FY = 6.4;            // відстань між планетами; межі польоту
// Факти: NASA Planetary Fact Sheet. Розміри, відстані й густота каміння — умовні, для гри.
const PL = [
  { id: "neptune", tint: 0xc4dcff, n: "Нептун", r: 40, side: 1, tilt: .49, atm: 0x5b8cff, col: "#4f7dff", f: "Один рік тут триває майже 165 земних" },
  { id: "uranus", tint: 0x9fb9bd, n: "Уран", r: 40, side: -1, tilt: 1.71, atm: 0x9fe6ea, col: "#9fe0e6", f: "Обертається, лежачи на боці" },
  { id: "saturn", n: "Сатурн", r: 40, side: 1, tilt: .47, atm: 0xe8cf9a, col: "#e6cd98", f: "Кільця величезні, але завтовшки місцями лише близько 10 метрів" },
  { id: "jupiter", tint: 0xd2c8bc, n: "Юпітер", r: 54, side: -1, tilt: .05, atm: 0xe0b890, col: "#d8a878", f: "Усередину вмістилося б понад 1300 Земель" },
  { id: "mars", n: "Марс", r: 36, side: 1, tilt: .44, atm: 0xff9a6a, col: "#e0683c", f: "Тут найвищий вулкан Сонячної системи — Олімп, близько 22 км" },
  { id: "moon", n: "Місяць", r: 32, side: -1, tilt: .03, atm: 0, col: "#c9c9c9", f: "Звідси світло летить до Землі лише 1,3 секунди" },
  { id: "earth", n: "Земля", r: 70, side: 0, tilt: .41, atm: 0x6fb0ff, col: "#6fb0ff", f: "Майже вдома!" } ];
PL.forEach((p, i) => p.s = 170 + i * LEG); const END = PL[6].s - 60;

/* ---------- сцена ---------- */
const R = new T3.WebGLRenderer({ canvas: $("c"), antialias: true, powerPreference: "high-performance" });
R.outputEncoding = T3.sRGBEncoding; R.toneMapping = T3.ACESFilmicToneMapping; R.toneMappingExposure = 1.12;
const S = new T3.Scene(), cam = new T3.PerspectiveCamera(62, 1, .1, 1600); S.background = new T3.Color(0x03050b);
const sun = new T3.DirectionalLight(0xfff1dc, 2.3); sun.position.set(.75, .75, .8); S.add(sun, new T3.AmbientLight(0x35425f, .42));
const lamp = new T3.PointLight(0xffc070, 2.2, 26, 1.6); S.add(lamp);
function size() {
  const w = innerWidth, h = innerHeight; R.setPixelRatio(Math.min(devicePixelRatio || 1, q)); R.setSize(w, h, false); cam.aspect = w / h;
  cam.fov = w < h ? 64 : 52; cam.updateProjectionMatrix();
}
let q = 2;                                     // якість: знижуємо, якщо телефон не встигає
addEventListener("resize", size);

const mgr = new T3.LoadingManager(), L = new T3.TextureLoader(mgr);
const tex = (n, col = true) => { const t = L.load("tex/" + n); if (col) t.encoding = T3.sRGBEncoding; t.anisotropy = 4; return t; };
function canvasTex(w, h, draw) { const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h); const t = new T3.CanvasTexture(c); t.encoding = T3.sRGBEncoding; return t; }
const glowT = canvasTex(128, 128, (g, w) => { const a = g.createRadialGradient(64, 64, 0, 64, 64, 64); a.addColorStop(0, "rgba(255,255,255,1)"); a.addColorStop(.18, "rgba(255,255,255,.55)"); a.addColorStop(.45, "rgba(255,255,255,.14)"); a.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = a; g.fillRect(0, 0, w, w); });

// зорі й смуга Чумацького Шляху
{
  const n = 3200, P = new Float32Array(n * 3), C = new Float32Array(n * 3), k = new T3.Color();
  for (let i = 0; i < n; i++) {
    const band = i % 5 < 3, a = rnd(0, 6.283), z = band ? (Math.random() + Math.random() + Math.random() - 1.5) * .22 : rnd(-1, 1), r = Math.sqrt(1 - Math.min(.99, z * z));
    const v = new T3.Vector3(r * Math.cos(a), r * Math.sin(a), z).applyEuler(new T3.Euler(.4, 1.15, 0)).multiplyScalar(900); P.set([v.x, v.y, v.z], i * 3);
    k.setHSL(Math.random() < .6 ? .6 : .09, .5, .8).multiplyScalar(Math.pow(Math.random(), 2.4) * 1.6 + .16); C.set([k.r, k.g, k.b], i * 3);
  }
  const g = new T3.BufferGeometry(); g.setAttribute("position", new T3.BufferAttribute(P, 3)); g.setAttribute("color", new T3.BufferAttribute(C, 3));
  S.add(new T3.Points(g, new T3.PointsMaterial({ size: 5.5, sizeAttenuation: false, vertexColors: true, map: glowT, transparent: true, blending: T3.AdditiveBlending, depthWrite: false })));
  for (let i = 0; i < 26; i++) {
    const a = rnd(0, 6.283), v = new T3.Vector3(Math.cos(a), Math.sin(a), rnd(-.1, .1)).applyEuler(new T3.Euler(.4, 1.15, 0)).multiplyScalar(880);
    const s = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: [0x5a4a78, 0x7a5a50, 0x35507e][i % 3], opacity: .3, transparent: true, blending: T3.AdditiveBlending, depthWrite: false })); s.position.copy(v); s.scale.setScalar(rnd(260, 480)); S.add(s);
  }
}

// планети
const rim = (col, r) => new T3.Mesh(new T3.SphereGeometry(r * 1.045, 64, 48), new T3.ShaderMaterial({
  uniforms: { c: { value: new T3.Color(col) }, l: { value: sun.position.clone().normalize() } }, transparent: true, depthWrite: false, blending: T3.AdditiveBlending, side: T3.BackSide,
  vertexShader: "varying vec3 n,v,w;void main(){vec4 p=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);w=normalize(mat3(modelMatrix)*normal);v=normalize(-p.xyz);gl_Position=projectionMatrix*p;}",
  fragmentShader: "uniform vec3 c,l;varying vec3 n,v,w;void main(){float e=clamp(-dot(n,v),0.,1.);float a=pow(smoothstep(0.,.42,e),1.6);float d=smoothstep(-.35,.6,dot(w,l));gl_FragColor=vec4(c*a*d*1.1,1.);}" }));
for (const p of PL) {
  const g = p.g = new T3.Group(), t = tex(p.id + ".jpg"), mat = new T3.MeshStandardMaterial({ map: t, roughness: p.id === "earth" ? .75 : 1, metalness: 0, color: p.tint || 0xffffff });
  if (p.id === "moon" || p.id === "mars") { mat.bumpMap = t; mat.bumpScale = p.id === "moon" ? .5 : .3; }
  p.m = new T3.Mesh(new T3.SphereGeometry(p.r, 96, 64), mat); const ax = new T3.Group(); ax.rotation.set(.25, 0, p.tilt * (p.side || 1)); ax.add(p.m); g.add(ax);
  if (p.id === "earth") { p.m.rotation.y = -(31.2 + 90) * Math.PI / 180; ax.rotation.set(48.5 * Math.PI / 180, 0, 0);      // Україна — просто перед нами
    p.cl = new T3.Mesh(new T3.SphereGeometry(p.r * 1.008, 96, 64), new T3.MeshStandardMaterial({ color: 0xffffff, alphaMap: tex("clouds.jpg", false), transparent: true, depthWrite: false, roughness: 1 })); ax.add(p.cl); }
  if (p.id === "saturn") {
    const a = p.r * 1.24, b = p.r * 2.27, rg = new T3.RingGeometry(a, b, 180, 1), P = rg.attributes.position, U = rg.attributes.uv;
    for (let i = 0; i < P.count; i++) U.setXY(i, (Math.hypot(P.getX(i), P.getY(i)) - a) / (b - a), .5);
    const r = new T3.Mesh(rg, new T3.MeshBasicMaterial({ map: tex("ring.png"), side: T3.DoubleSide, transparent: true, depthWrite: false, color: 0xd8cbb4 })); r.rotation.x = Math.PI / 2; ax.add(r); ax.rotation.x = .42;
  }
  if (p.atm) g.add(rim(p.atm, p.r));
  g.position.set(p.side * (p.r + 12), p.side ? 12 : 0, 0); g.visible = false; S.add(g);
}

// куля з душею — кадри з відео «Твій політ до народження»
const orbT = tex("orb.webp"); orbT.generateMipmaps = false; orbT.minFilter = T3.LinearFilter;
const orb = new T3.Mesh(new T3.PlaneGeometry(2.5, 2.5), new T3.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: { value: orbT }, f: { value: 0 }, k: { value: 1 } },
  vertexShader: "varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
  fragmentShader: "uniform sampler2D t;uniform float f,k;varying vec2 u;vec4 s(float i){vec2 c=vec2(mod(i,4.),3.-floor(i/4.));return texture2D(t,(c+clamp(u,.004,.996))/4.);}void main(){vec4 a=mix(s(floor(f)),s(min(15.,floor(f)+1.)),fract(f));gl_FragColor=vec4(a.rgb*k*1.12,a.a);\n#include <encodings_fragment>\n}" })); orb.renderOrder = 5; S.add(orb);
const spr = (col, o) => { const s = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: col, opacity: o, transparent: true, blending: T3.AdditiveBlending, depthWrite: false })); S.add(s); return s; };
const halo = spr(0xff9a3c, .6);

// хвіст із золотих ниток: тягнеться слідом за рухом
const TN = 130, TS = 16, tp = new Float32Array(TN * (TS - 1) * 6), tc = new Float32Array(TN * (TS - 1) * 6), th = [], hist = Array.from({ length: TS }, () => [0, 0]);
for (let i = 0; i < TN; i++) { const c = new T3.Color(i % 7 === 0 ? 0x9cc2ff : i % 3 ? 0xffb45a : 0xffe2a8); th.push({ a: rnd(0, 6.283), r: Math.sqrt(rnd(.12, 1)) * 1.02, w: rnd(-.5, .5), l: rnd(.55, 1.15), h: rnd(0, 6.283), c }); }
const tg = new T3.BufferGeometry(); tg.setAttribute("position", new T3.BufferAttribute(tp, 3)); tg.setAttribute("color", new T3.BufferAttribute(tc, 3));
const tail = new T3.LineSegments(tg, new T3.LineBasicMaterial({ vertexColors: true, transparent: true, blending: T3.AdditiveBlending, depthWrite: false })); tail.frustumCulled = false; S.add(tail);
function drawTail(t, boost) {
  let o = 0; const len = .55 + boost * .25;
  for (const h of th) for (let j = 0; j < TS - 1; j++) for (const e of [j, j + 1]) {
    const k = e / (TS - 1), H = hist[e], a = h.a + k * h.w + t * .25, r = h.r * (1 - .3 * k) + .05 * Math.sin(h.h + k * 5 - t * 5) * k, b = Math.pow(1 - k, 1.7) * .5 * smooth(k * 9 + .25);
    tp[o] = H[0] + r * Math.cos(a); tp[o + 1] = H[1] + r * Math.sin(a) - k * k * .9 * h.l; tp[o + 2] = -.6 + e * len * .95 * h.l; tc[o] = h.c.r * b; tc[o + 1] = h.c.g * b; tc[o + 2] = h.c.b * b; o += 3;
  }
  tg.attributes.position.needsUpdate = tg.attributes.color.needsUpdate = true;
}

// каміння: чотири форми з нерівною поверхнею
const RK = 4, RC = 44, rocks = [], moonT = PL[5].m.material.map;
for (let k = 0; k < RK; k++) {
  const g = new T3.IcosahedronGeometry(1, 5), P = g.attributes.position, v = new T3.Vector3(), W = Array.from({ length: 9 }, () => [new T3.Vector3(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)).normalize(), rnd(.35, .8), rnd(.08, .3)]), B = Array.from({ length: 6 }, () => [rnd(1.5, 6), rnd(1.5, 6), rnd(1.5, 6), rnd(0, 6)]);
  for (let i = 0; i < P.count; i++) {
    v.fromBufferAttribute(P, i).normalize(); let r = 1; B.forEach((b, j) => r += .085 / (1 + j * .35) * Math.sin(v.x * b[0] * (1 + j * .5) + b[3]) * Math.cos(v.y * b[1] * (1 + j * .5) + v.z * b[2]));
    for (const [c, w, d] of W) { const a = v.angleTo(c) / w; if (a < 1.25) r += a < 1 ? -d * (1 - a * a) : d * .25 * (1 - Math.abs(a - 1.1) / .15) * (a < 1.25 ? 1 : 0); }
    v.multiplyScalar(r); P.setXYZ(i, v.x, v.y * .82, v.z);
  }
  g.computeVertexNormals();
  // спільні вершини мають спільну нормаль — без граней
  { const N = g.attributes.normal, m = new Map(); for (let i = 0; i < P.count; i++) { const key = [P.getX(i), P.getY(i), P.getZ(i)].map(x => x.toFixed(3)).join(); const a = m.get(key) || [0, 0, 0]; a[0] += N.getX(i); a[1] += N.getY(i); a[2] += N.getZ(i); m.set(key, a); } for (let i = 0; i < P.count; i++) { const a = m.get([P.getX(i), P.getY(i), P.getZ(i)].map(x => x.toFixed(3)).join()), l = Math.hypot(...a) || 1; N.setXYZ(i, a[0] / l, a[1] / l, a[2] / l); } }
  const im = new T3.InstancedMesh(g, new T3.MeshStandardMaterial({ map: moonT, bumpMap: moonT, bumpScale: .018, roughness: 1, color: 0xffffff }), RC); im.frustumCulled = false; im.count = 0; S.add(im); rocks.push(im);
}

// пил, іскри, смужки швидкості
function cloud(n, sz) { const g = new T3.BufferGeometry(), p = new T3.BufferAttribute(new Float32Array(n * 3), 3), c = new T3.BufferAttribute(new Float32Array(n * 3), 3); g.setAttribute("position", p); g.setAttribute("color", c); const m = new T3.Points(g, new T3.PointsMaterial({ size: sz, map: glowT, vertexColors: true, transparent: true, blending: T3.AdditiveBlending, depthWrite: false })); m.frustumCulled = false; S.add(m); return { p, c, n, m }; }
const dustC = cloud(260, 2.6), dustK = cloud(260, .8), spark = cloud(160, .5), SP = Array.from({ length: 160 }, () => ({ l: 0 })); let spi = 0;
function burst(x, y, n, col, v) { for (let i = 0; i < n; i++) { const a = rnd(0, 6.283), b = rnd(.3, 1) * v; Object.assign(SP[spi++ % 160], { x, y, z: 0, vx: Math.cos(a) * b, vy: Math.sin(a) * b, vz: rnd(-3, 8), l: 1, c: col }); } }
const SN = 90, sp = new Float32Array(SN * 6), st = Array.from({ length: SN }, () => ({ x: 0, y: 0, z: 9 })), sg = new T3.BufferGeometry(); sg.setAttribute("position", new T3.BufferAttribute(sp, 3));
const streak = new T3.LineSegments(sg, new T3.LineBasicMaterial({ color: 0xb8c8ee, transparent: true, opacity: .3, blending: T3.AdditiveBlending, depthWrite: false })); streak.frustumCulled = false; S.add(streak);
const gates = Array.from({ length: 8 }, () => { const g = new T3.Group(), m = c => new T3.MeshBasicMaterial({ color: c, transparent: true, blending: T3.AdditiveBlending, depthWrite: false }); g.add(new T3.Mesh(new T3.TorusGeometry(2.3, .1, 10, 90), m(0xb4d2ff))); for (let i = 0; i < 3; i++) { const t = new T3.Mesh(new T3.TorusGeometry(2.3 + rnd(-.14, .14), .025, 6, 90), m(i % 2 ? 0x6fa4ff : 0xffc46a)); t.rotation.set(rnd(-.14, .14), rnd(-.14, .14), 0); g.add(t); } const h = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: 0x5b8cff, opacity: .5, transparent: true, blending: T3.AdditiveBlending, depthWrite: false })); h.scale.setScalar(9); g.add(h); g.visible = false; S.add(g); return g; });

/* ---------- траса ---------- */
let W, G;                                      // W — предмети траси, G — стан польоту
function track() {
  const dust = [], rock = [], gate = []; let ph = rnd(0, 9);
  const path = s => [Math.sin(s * .021 + ph) * 3.4 + Math.sin(s * .047 + ph * 2) * 1.1, Math.cos(s * .017 + ph * 1.7) * 4.2 + Math.sin(s * .038) * 1.2];
  for (let s = 70; s < END - 25;) { const n = 7 + (Math.random() * 6 | 0); for (let i = 0; i < n; i++, s += 4.6) { const p = path(s); dust.push({ s, x: p[0], y: p[1] }); } s += rnd(16, 34); }
  // кільця розгону — біля кожної планети, на шляху пилу
  PL.slice(0, 6).forEach(p => { const s = p.s + 22, q = path(s); gate.push({ s, x: clamp(q[0] + p.side * .8, -4, 4), y: q[1] }); });
  for (let s = 120; s < END - 40;) {
    const k = s / END, leg = (s - 170) / LEG, belt = leg > 3.25 && leg < 3.8, ring = Math.abs(leg - 2) < .2;       // пояс між Юпітером і Марсом; крижинки біля Сатурна
    const p = path(s), r = rnd(.6, 1.25) * (Math.random() < .12 ? 1.7 : 1); let x, y, j = 0;
    do { x = rnd(-FX - 1, FX + 1); y = rnd(-FY, FY); } while (Math.hypot(x - p[0], y - p[1]) < r + 1.9 && ++j < 30);
    if (j < 30 && !gate.some(g => Math.abs(g.s - s) < 9)) rock.push({ s, x, y, r, k: Math.random() * RK | 0, ice: ring, ax: new T3.Vector3(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)).normalize(), w: rnd(-1.2, 1.2), d: k > .3 ? rnd(-1, 1) * k * 1.1 : 0 });
    s += belt ? rnd(3, 6) : mix(13, 7.5, k) * rnd(.6, 1.4);
  }
  // каміння далеко збоку — лише для краси
  for (let s = 60; s < END; s += rnd(9, 22)) { const a = rnd(0, 6.283), d = rnd(18, 36); rock.push({ s, x: Math.cos(a) * d, y: Math.sin(a) * d, r: rnd(.5, 1.8), k: Math.random() * RK | 0, far: true, ax: new T3.Vector3(rnd(-1, 1), 1, rnd(-1, 1)).normalize(), w: rnd(-.7, .7), d: 0 }); }
  rock.sort((a, b) => a.s - b.s); W = { dust, rock, gate, total: dust.length };
}
function reset() { track(); G = { s: 0, x: 0, y: 0, tx: 0, ty: 0, v: 24, boost: 0, light: 100, dust: 0, hits: 0, t: 0, inv: 0, shake: 0, seen: -1, over: 0, pulse: 0 }; for (const h of hist) h[0] = h[1] = 0; SP.forEach(s => s.l = 0); }

/* ---------- звук: тихий, лише на події ---------- */
let AC, out, muted = false; try { muted = localStorage.getItem("gra-mute") === "1"; } catch {}
function audio() {
  if (AC) { AC.resume(); return; } const C = window.AudioContext || window.webkitAudioContext; if (!C) return; AC = new C(); out = AC.createGain(); out.gain.value = muted ? 0 : .5; out.connect(AC.destination);
  [55, 82.4, 110, 164.8].forEach((f, i) => { const o = AC.createOscillator(), g = AC.createGain(), l = AC.createOscillator(), d = AC.createGain(); o.type = "sine"; o.frequency.value = f; g.gain.value = .045 / (1 + i * .6); l.frequency.value = .05 + i * .03; d.gain.value = .018 / (1 + i); l.connect(d).connect(g.gain); o.connect(g).connect(out); o.start(); l.start(); });
}
function tone(f, d, a, type = "sine", f2 = f) { if (!AC || muted) return; const t = AC.currentTime, o = AC.createOscillator(), g = AC.createGain(); o.type = type; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(f2, t + d); g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(a, t + .012); g.gain.exponentialRampToValueAtTime(.0001, t + d); o.connect(g).connect(out); o.start(t); o.stop(t + d + .05); }
const NOTE = [523.3, 587.3, 659.3, 784, 880, 1046.5]; let ni = 0;
function setMute() { $("mute").classList.toggle("off", muted); if (out) out.gain.value = muted ? 0 : .5; }
$("mute").onclick = () => { muted = !muted; try { localStorage.setItem("gra-mute", muted ? "1" : "0"); } catch {} setMute(); }; setMute();

/* ---------- керування ---------- */
const keys = {}, ptr = {}; let mode = "start", paused = false;
$("c").addEventListener("pointerdown", e => { ptr.on = true; ptr.x = e.clientX; ptr.y = e.clientY; try { $("c").setPointerCapture(e.pointerId); } catch {} });
$("c").addEventListener("pointermove", e => {
  if (mode !== "fly") return; const u = 21 / innerHeight;
  if (e.pointerType === "mouse") { G.tx = (e.clientX - innerWidth / 2) * u; G.ty = -(e.clientY - innerHeight * .52) * u; }
  else if (ptr.on) { G.tx += (e.clientX - ptr.x) * u * 1.15; G.ty -= (e.clientY - ptr.y) * u * 1.15; ptr.x = e.clientX; ptr.y = e.clientY; }
  G.tx = clamp(G.tx, -FX, FX); G.ty = clamp(G.ty, -FY, FY);
});
for (const n of ["pointerup", "pointercancel"]) addEventListener(n, () => ptr.on = false);
const KEY = { ArrowLeft: "l", KeyA: "l", ArrowRight: "r", KeyD: "r", ArrowUp: "u", KeyW: "u", ArrowDown: "d", KeyS: "d" };
addEventListener("keydown", e => { if (KEY[e.code]) { keys[KEY[e.code]] = 1; if (mode === "fly") e.preventDefault(); } }); addEventListener("keyup", e => { if (KEY[e.code]) keys[KEY[e.code]] = 0; });
document.addEventListener("visibilitychange", () => { paused = document.hidden; if (AC) paused ? AC.suspend() : AC.resume(); });

/* ---------- екрани ---------- */
PL.forEach(p => { const i = document.createElement("i"); i.style.left = Math.min(100, p.s / END * 100) + "%"; $("route").insertBefore(i, $("me")); p.dot = i; });
let cardT; function card(n, f) { const c = $("card"); c.children[0].textContent = n; c.children[1].textContent = f; c.classList.add("on"); clearTimeout(cardT); cardT = setTimeout(() => c.classList.remove("on"), 4300); }
function hud() { const k = clamp(G.s / END, 0, 1) * 100 + "%"; $("done").style.width = $("me").style.left = k; $("bar").firstElementChild.style.width = clamp(G.light, 0, 100) + "%"; $("dust").textContent = "Пил " + G.dust; }
function begin() { audio(); reset(); PL.forEach(p => p.dot.style.background = ""); mode = "fly"; $("start").classList.remove("on"); $("end").classList.remove("on"); $("hud").classList.add("on"); $("card").classList.remove("on"); $("flash").style.cssText = ""; hud(); }
const mmss = t => Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0"); let shareText = "";
function finish(win) {
  mode = "end"; const k = G.dust / W.total, st = win ? 1 + (k > .5) + (k > .8 && G.hits < 3) : 0; let best = 0; try { best = +localStorage.getItem("gra-best") || 0; } catch {} const rec = G.dust > best; if (rec) { best = G.dust; try { localStorage.setItem("gra-best", best); } catch {} }
  const last = PL[Math.max(0, G.seen)];
  $("stars").innerHTML = win ? [0, 1, 2].map(i => `<svg viewBox="0 0 24 24" class="${i < st ? "on" : ""}"><path d="M12 1.5l2.6 7.9 7.900 2.600-7.900 2.600L12 22.500l-2.600-7.900L1.500 12l7.900-2.600z"/></svg>`).join("") : "";
  $("title").textContent = win ? "Ти на Землі!" : "Світло згасло"; $("text").textContent = win ? (st === 3 ? "Бездоганний політ: світло сяє на повну." : st === 2 ? "Гарний політ! Спробуй зібрати ще більше пилу." : "Світло дісталося Землі. Наступного разу лови більше пилу.") : (G.seen < 0 ? "До Нептуна лишалося зовсім трохи." : `Остання зупинка — ${last.n}. Лови пил: він повертає світло.`);
  $("nT").textContent = mmss(G.t); $("nD").textContent = G.dust; $("nB").textContent = best; $("msg").textContent = rec && G.dust ? "Новий рекорд!" : "";
  shareText = (win ? `Моє світло долетіло від Нептуна до Землі за ${mmss(G.t)}, зоряного пилу — ${G.dust}!` : `Моє світло згасло. Остання зупинка — ${last.n}, зоряного пилу — ${G.dust}.`) + " А ти долетиш? Гра «Політ зорі» — https://nebozvid.com.ua/gra/";
  $("hud").classList.remove("on"); setTimeout(() => { $("end").classList.add("on"); $("flash").style.cssText = "opacity:0;transition:opacity 1.2s;background:" + (win ? "#ffe9c4" : "#04060c"); }, win ? 250 : 500);
}
$("go").onclick = begin; $("again").onclick = begin;
$("share").onclick = async () => { try { if (navigator.share) { await navigator.share({ text: shareText }); return; } } catch (e) { if (e.name === "AbortError") return; } try { await navigator.clipboard.writeText(shareText); $("msg").textContent = "Скопійовано — встав у повідомлення друзям"; } catch { $("msg").textContent = shareText; } };
mgr.onProgress = (u, a, b) => { $("go").textContent = `Завантаження ${Math.round(a / b * 100)}%`; }; mgr.onLoad = () => { $("go").textContent = "Летіти"; $("go").disabled = false; }; mgr.onError = u => { console.warn("не завантажилось", u); };

/* ---------- крок гри ---------- */
const M = new T3.Matrix4(), Q = new T3.Quaternion(), V = new T3.Vector3(), Z = new T3.Vector3(), col = new T3.Color(); let clock = 0, yaw = 0;
function step(dt) {
  const fly = mode === "fly"; clock += dt; G.t += fly ? dt : 0;
  if (fly) {
    const kx = (keys.r || 0) - (keys.l || 0), ky = (keys.u || 0) - (keys.d || 0); if (kx || ky) { G.tx = clamp(G.tx + kx * 13 * dt, -FX, FX); G.ty = clamp(G.ty + ky * 13 * dt, -FY, FY); }
    G.boost = Math.max(0, G.boost - dt); G.inv = Math.max(0, G.inv - dt); G.light -= dt * .55; G.v = mix(G.v, 24 + 9 * G.s / END + (G.boost > 0 ? 17 : 0), 1 - Math.exp(-dt * 2.6));
  } else if (mode === "start") { G.v = 13; G.tx = Math.sin(clock * .5) * 1.1; G.ty = 1.6 + Math.sin(clock * .8) * .5; if (G.s > 330) G.s = 40; } else G.v = mix(G.v, 5, 1 - Math.exp(-dt));
  const s0 = G.s; G.s += G.v * dt; const e = 1 - Math.exp(-dt * 11); G.x = mix(G.x, G.tx, e); G.y = mix(G.y, G.ty, e); G.shake = Math.max(0, G.shake - dt * 2.2); G.pulse = Math.max(0, G.pulse - dt * 3);
  hist[0][0] = G.x; hist[0][1] = G.y; const hk = 1 - Math.exp(-dt * 34); for (let i = 1; i < TS; i++) { hist[i][0] = mix(hist[i][0], hist[i - 1][0], hk); hist[i][1] = mix(hist[i][1], hist[i - 1][1], hk); }
  if (fly) {
    const near = o => o.s > s0 - .9 && o.s <= G.s + .9;
    for (const d of W.dust) { if (d.s > G.s + 9) break; if (!d.got && d.s > s0 - 1 && Math.abs(d.s - G.s) < 9) { const a = Math.hypot(d.x - G.x, d.y - G.y); if (a < 2.3 && d.s < G.s + 6) { d.x = mix(d.x, G.x, 1 - Math.exp(-dt * 9)); d.y = mix(d.y, G.y, 1 - Math.exp(-dt * 9)); } if (near(d) && a < 1.75) { d.got = true; G.dust++; G.light = Math.min(100, G.light + 1.6); G.pulse = 1; burst(d.x, d.y, 3, 0xffd68c, 5); tone(NOTE[ni++ % 6], .28, .07); } } }
    for (const r of W.rock) { if (r.s > G.s + 3) break; if (!r.far && !r.hit && near(r) && Math.hypot(r.x + r.d * 0 - G.x, r.y - G.y) < r.r * .85 + .8 && !G.inv) { r.hit = true; G.hits++; G.light -= 22; G.inv = 1.3; G.shake = 1; G.boost = 0; G.v *= .6; burst(G.x, G.y, 34, 0xffa04a, 13); tone(130, .5, .3, "triangle", 45); if (navigator.vibrate) try { navigator.vibrate(60); } catch {} } }
    for (const g of W.gate) if (!g.got && g.s > s0 && g.s <= G.s) { g.got = true; if (Math.hypot(g.x - G.x, g.y - G.y) < 2.5) { G.boost = 2.4; G.light = Math.min(100, G.light + 8); burst(g.x, g.y, 30, 0x9cc2ff, 12); tone(196, .9, .12, "sine", 784); } }
    PL.forEach((p, i) => { if (i > G.seen && G.s > p.s - 95) { G.seen = i; p.dot.style.background = p.col; card(p.n, p.f); } });
    if (G.light <= 0) finish(false); else { const k = smooth((G.s - END + 62) / 62); if (k > 0) { G.tx = mix(G.tx, 0, dt * 3 * k); G.ty = mix(G.ty, 0, dt * 3 * k); $("flash").style.cssText = `background:#ffe9c4;opacity:${smooth((G.s - END + 22) / 22)}`; } if (G.s >= END) finish(true); }
    hud();
  }
  draw(dt);
}
function draw(dt) {
  const t = clock, z = s => G.s - s, dim = .45 + .55 * clamp(G.light / 60, 0, 1), dead = mode === "end" && G.light <= 0;
  // планети; камера трохи повертається до тієї, що поруч
  let ty = 0; for (const p of PL) { const pz = z(p.s); p.g.visible = pz > -640 && pz < 90 && !(mode === "end" && !dead && p.id !== "earth"); if (!p.g.visible) continue; p.g.position.z = pz - (p.side ? 0 : 12); if (p.side) p.m.rotation.y += dt * .035; if (p.cl) p.cl.rotation.y += dt * .012; const d = -pz; if (p.side) ty -= p.side * .2 * smooth((150 - d) / 90) * smooth((d + 12) / 40); }
  yaw = mix(yaw, ty, 1 - Math.exp(-dt * 2));
  // куля
  orb.position.set(G.x, G.y, 0); orb.quaternion.copy(cam.quaternion); const ff = (t * 9) % 30; orb.material.uniforms.f.value = ff < 15 ? ff : 30 - ff; orb.material.uniforms.k.value = dim * (G.inv > 0 ? .6 + .4 * Math.sin(t * 30) : 1) * (1 + G.pulse * .25); orb.visible = tail.visible = halo.visible = !dead && !(mode === "end");
  halo.position.set(G.x, G.y, -.5); halo.scale.setScalar(7.2 + G.pulse * 1.2 + (G.boost > 0 ? 2 : 0)); halo.material.opacity = .5 * dim; lamp.position.set(G.x, G.y, 1); lamp.intensity = 2.2 * dim; tail.material.opacity = dim; drawTail(t, clamp(G.boost, 0, 1));
  // каміння
  const cnt = [0, 0, 0, 0]; for (const r of W.rock) { const rz = z(r.s); if (rz > 14) continue; if (rz < -230) break; if (r.hit || cnt[r.k] >= RC) continue; Q.setFromAxisAngle(r.ax, r.w * t); const a = smooth((rz + 230) / 50) * r.r; M.compose(V.set(r.x, r.y, rz), Q, Z.setScalar(Math.max(.001, a))); const im = rocks[r.k], i = cnt[r.k]++; im.setMatrixAt(i, M); im.setColorAt(i, col.set(r.ice ? 0xdcebff : r.far ? 0x9a8f84 : 0xb9a48e)); }
  rocks.forEach((im, k) => { im.count = cnt[k]; im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; });
  // пил
  let i = 0; for (const d of W.dust) { const dz = z(d.s); if (dz > 12 || d.got) continue; if (dz < -200 || i >= 260) break; const b = smooth((dz + 200) / 60) * (.8 + .2 * Math.sin(t * 5 + d.s)); dustC.p.setXYZ(i, d.x, d.y, dz); dustC.c.setXYZ(i, b, b * .62, b * .22); dustK.p.setXYZ(i, d.x, d.y, dz); dustK.c.setXYZ(i, b, b, b * .9); i++; }
  for (const c of [dustC, dustK]) { c.m.geometry.setDrawRange(0, i); c.p.needsUpdate = c.c.needsUpdate = true; }
  SP.forEach((s, j) => { if (s.l > 0) { s.l -= dt * 1.5; s.x += s.vx * dt; s.y += s.vy * dt; s.z += (s.vz + G.v * .3) * dt; } const b = Math.max(0, s.l); col.set(s.c || 0); spark.p.setXYZ(j, s.x || 0, s.y || 0, b ? s.z : 99); spark.c.setXYZ(j, col.r * b, col.g * b, col.b * b); }); spark.p.needsUpdate = spark.c.needsUpdate = true;
  gates.forEach((g, j) => { const o = W.gate[j]; g.visible = !!o && !o.got && z(o.s) > -260; if (g.visible) { g.position.set(o.x, o.y, z(o.s)); g.rotation.z = t * .7; g.scale.setScalar(1 + .04 * Math.sin(t * 4)); } });
  st.forEach((s, j) => { s.z += G.v * dt; if (s.z > 12) { const a = rnd(0, 6.283), r = rnd(5, 26); s.x = Math.cos(a) * r; s.y = Math.sin(a) * r; s.z = -rnd(60, 180); } const l = G.v * .055; sp.set([s.x, s.y, s.z, s.x, s.y, s.z - l], j * 6); }); sg.attributes.position.needsUpdate = true; streak.material.opacity = .16 + clamp((G.v - 24) / 26, 0, 1) * .4;
  // камера
  const sh = calm ? 0 : G.shake * G.shake * .5, wide = innerWidth > innerHeight, d = wide ? 15 : 16.5; cam.position.set(G.x * .62 + Math.sin(yaw) * d + rnd(-sh, sh), G.y * .5 + 1.1 + rnd(-sh, sh), Math.cos(yaw) * d); cam.rotation.set(-.035 - G.y * .004, yaw - (G.tx - G.x) * .006, calm ? 0 : -(G.tx - G.x) * .02);
  const fv = (wide ? 52 : 64) + (calm ? 0 : clamp((G.v - 30) / 20, 0, 1) * 9); if (Math.abs(cam.fov - fv) > .05) { cam.fov = mix(cam.fov, fv, 1 - Math.exp(-dt * 3)); cam.updateProjectionMatrix(); }
  R.render(S, cam);
}
let last = 0, slow = 0, frames = 0;
function loop(now) { requestAnimationFrame(loop); const raw = (now - last) / 1000; last = now; if (paused || raw <= 0) return; if (raw < .3) { frames++; slow += raw; if (frames === 60) { if (slow / 60 > .026 && q > 1) { q = Math.max(1, q - .5); size(); } frames = slow = 0; } } let dt = Math.min(raw, .1); while (dt > 1e-4) { const h = Math.min(dt, .034); dt -= h; dt > 1e-4 ? stepQuiet(h) : step(h); } }
const realRender = R.render.bind(R); function stepQuiet(h) { R.render = () => {}; step(h); R.render = realRender; }
size(); reset(); G.s = 40; requestAnimationFrame(loop);
window.gra = { quiet: stepQuiet, get G() { return G; }, get W() { return W; }, step, PL, END, begin, get mode() { return mode; }, stop() { paused = true; } };   // для перевірок
}
