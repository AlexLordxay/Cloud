// «Політ зорі» — гра Небозводу. Куля світла летить від Нептуна до Землі.
// Гравець стоїть у z = 0, світ їде назустріч: предмет із координатою s видно в точці z = -(s - пройдено).
"use strict";
{
const $ = id => document.getElementById(id), T3 = THREE, rnd = (a, b) => a + Math.random() * (b - a);
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k, smooth = x => (x = clamp(x, 0, 1), x * x * (3 - 2 * x));
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const LEG = 440, FX = 5, FY = 4.4;            // довжина однієї ділянки; межі польоту
// Факти: NASA (сторінки планет, місії Voyager, Juno). Розміри, відстані й густота каміння — умовні, для гри.
const ZN = [
  { id: "neptune", n: "Нептун", r: 40, side: 1, tilt: .49, atm: 0x5b8cff, tint: 0xc4dcff, col: "#4f7dff", do: "Вітер! Тримай курс", f: "Тут найшвидші вітри Сонячної системи: понад 2000 км/год" },
  { id: "uranus", n: "Уран", r: 40, side: -1, tilt: 1.71, atm: 0x9fe6ea, tint: 0x9fb9bd, col: "#9fe0e6", do: "Лови діаманти!", f: "Учені припускають, що в його надрах ідуть діамантові дощі" },
  { id: "saturn", n: "Сатурн", r: 40, side: 1, tilt: .47, atm: 0xe8cf9a, col: "#e6cd98", do: "Крижані стіни. Шукай просвіт!", f: "Його кільця — здебільшого водяний лід" },
  { id: "jupiter", n: "Юпітер", r: 54, side: -1, tilt: .05, atm: 0xe0b890, tint: 0xd2c8bc, col: "#d8a878", do: "Гроза! Тікай від світлих ліній", f: "Блискавки тут бувають потужніші за земні" },
  { id: "belt", n: "Пояс астероїдів", col: "#b9a48e", do: "Велетень! Бий його спалахом", f: "Насправді тут майже порожньо, але ж не в грі" },
  { id: "mars", n: "Марс", r: 36, side: 1, tilt: .44, atm: 0xff9a6a, col: "#e0683c", do: "Буря! Тримайся сліду з пилу", f: "Пилові бурі часом накривають тут усю планету" },
  { id: "moon", n: "Місяць", r: 32, side: -1, tilt: .03, atm: 0, col: "#c9c9c9", do: "Розгін! Пролети крізь усі кільця", f: "Звідси світло летить до Землі лише 1,3 секунди" },
  { id: "earth", n: "Земля", r: 70, side: 0, tilt: .41, atm: 0x6fb0ff, col: "#6fb0ff", do: "Останній ривок між супутниками!", f: "Навколо Землі кружляють тисячі уламків" } ];
ZN.forEach((z, i) => { z.i = i; z.a = 90 + i * LEG; z.s = z.a + (i ? LEG * .5 : 110); }); const END = 90 + 8 * LEG - 40; ZN[7].s = END + 62; const PL = ZN.filter(z => z.r);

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
    const s = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: [0x5a4a78, 0x7a5a50, 0x35507e][i % 3], opacity: .3, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); s.position.copy(v); s.scale.setScalar(rnd(260, 480)); S.add(s);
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
const orb = new T3.Mesh(new T3.PlaneGeometry(1.9, 1.9), new T3.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: { value: orbT }, f: { value: 0 }, k: { value: 1 } },
  vertexShader: "varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
  fragmentShader: "uniform sampler2D t;uniform float f,k;varying vec2 u;vec4 s(float i){vec2 c=vec2(mod(i,4.),3.-floor(i/4.));return texture2D(t,(c+clamp(u,.004,.996))/4.);}void main(){vec4 a=mix(s(floor(f)),s(min(15.,floor(f)+1.)),fract(f));gl_FragColor=vec4(a.rgb*k*1.12,a.a);\n#include <encodings_fragment>\n}" })); orb.renderOrder = 5; S.add(orb);
const spr = (col, o) => { const s = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: col, opacity: o, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); S.add(s); return s; };
const halo = spr(0xff9a3c, .6);

const SK = new T3.Color(1, 1, 1);                // колір хвоста з майстерні
// хвіст із золотих ниток: тягнеться слідом за рухом
const TN = 130, TS = 16, tp = new Float32Array(TN * (TS - 1) * 6), tc = new Float32Array(TN * (TS - 1) * 6), th = [], hist = Array.from({ length: TS }, () => [0, 0]);
for (let i = 0; i < TN; i++) { const c = new T3.Color(i % 7 === 0 ? 0x9cc2ff : i % 3 ? 0xffb45a : 0xffe2a8); th.push({ a: rnd(0, 6.283), r: Math.sqrt(rnd(.12, 1)) * .78, w: rnd(-.5, .5), l: rnd(.55, 1.15), h: rnd(0, 6.283), c }); }
const tg = new T3.BufferGeometry(); tg.setAttribute("position", new T3.BufferAttribute(tp, 3)); tg.setAttribute("color", new T3.BufferAttribute(tc, 3));
const tail = new T3.LineSegments(tg, new T3.LineBasicMaterial({ vertexColors: true, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); tail.frustumCulled = false; S.add(tail);
function drawTail(t, boost) {
  let o = 0; const len = .55 + boost * .25;
  for (const h of th) for (let j = 0; j < TS - 1; j++) for (const e of [j, j + 1]) {
    const k = e / (TS - 1), H = hist[e], a = h.a + k * h.w + t * .25, r = h.r * (1 - .3 * k) + .05 * Math.sin(h.h + k * 5 - t * 5) * k, b = Math.pow(1 - k, 1.7) * .5 * smooth(k * 9 + .25);
    tp[o] = H[0] + r * Math.cos(a); tp[o + 1] = H[1] + r * Math.sin(a) - k * k * .4 * h.l; tp[o + 2] = -.45 + e * len * .62 * h.l; tc[o] = h.c.r * b * SK.r; tc[o + 1] = h.c.g * b * SK.g; tc[o + 2] = h.c.b * b * SK.b; o += 3;
  }
  tg.attributes.position.needsUpdate = tg.attributes.color.needsUpdate = true;
}

// каміння: чотири форми з нерівною поверхнею
const RK = 4, RC = 100, rocks = [], geos = [], moonT = PL.find(p => p.id === "moon").m.material.map;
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
  geos.push(g); const im = new T3.InstancedMesh(g, new T3.MeshStandardMaterial({ map: moonT, bumpMap: moonT, bumpScale: .018, roughness: 1, color: 0xffffff }), RC); im.frustumCulled = false; im.count = 0; S.add(im); rocks.push(im);
}

// пил, іскри, смужки швидкості
function cloud(n, sz) { const g = new T3.BufferGeometry(), p = new T3.BufferAttribute(new Float32Array(n * 3), 3), c = new T3.BufferAttribute(new Float32Array(n * 3), 3); g.setAttribute("position", p); g.setAttribute("color", c); const m = new T3.Points(g, new T3.PointsMaterial({ size: sz, map: glowT, vertexColors: true, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); m.frustumCulled = false; S.add(m); return { p, c, n, m }; }
const dustC = cloud(260, 2.3), dustK = cloud(260, .75), spark = cloud(320, .6), SP = Array.from({ length: 320 }, () => ({ l: 0 })); let spi = 0;
function burst(x, y, n, col, v, z = 0) { for (let i = 0; i < n; i++) { const a = rnd(0, 6.283), b = rnd(.3, 1) * v; Object.assign(SP[spi++ % 320], { x, y, z, vx: Math.cos(a) * b, vy: Math.sin(a) * b, vz: rnd(-3, 8), l: 1, c: col }); } }
const SN = 90, sp = new Float32Array(SN * 6), st = Array.from({ length: SN }, () => ({ x: 0, y: 0, z: 9 })), sg = new T3.BufferGeometry(); sg.setAttribute("position", new T3.BufferAttribute(sp, 3));
const streak = new T3.LineSegments(sg, new T3.LineBasicMaterial({ color: 0xb8c8ee, transparent: true, opacity: .3, blending: T3.AdditiveBlending, depthWrite: false })); streak.frustumCulled = false; S.add(streak);
const gates = Array.from({ length: 6 }, () => { const g = new T3.Group(), m = c => new T3.MeshBasicMaterial({ color: c, transparent: true, blending: T3.AdditiveBlending, depthWrite: false }); g.add(new T3.Mesh(new T3.TorusGeometry(2.3, .1, 10, 90), m(0xb4d2ff))); for (let i = 0; i < 3; i++) { const t = new T3.Mesh(new T3.TorusGeometry(2.3 + rnd(-.14, .14), .025, 6, 90), m(i % 2 ? 0x6fa4ff : 0xffc46a)); t.rotation.set(rnd(-.14, .14), rnd(-.14, .14), 0); g.add(t); } const h = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: 0x5b8cff, opacity: .5, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); h.scale.setScalar(9); g.add(h); g.visible = false; S.add(g); return g; });

/* ---------- нові предмети ---------- */
for (const p of PL) p.g.traverse(o => { if (o.material) o.material.fog = false; });
S.fog = new T3.Fog(0x7a3818, 400, 900); const BG0 = new T3.Color(0x03050b), BG1 = new T3.Color(0x3a1a0c);
const add = (c, o = 1) => new T3.MeshBasicMaterial({ color: c, transparent: true, opacity: o, blending: T3.AdditiveBlending, depthWrite: false, side: T3.DoubleSide, fog: false });
// діаманти
const gemG = new T3.CylinderGeometry(.42, .75, .34, 8, 1).toNonIndexed(); { const low = new T3.ConeGeometry(.75, .95, 8, 1).toNonIndexed(); low.rotateX(Math.PI); low.translate(0, -.645, 0); const a = gemG.attributes.position.array, b = low.attributes.position.array, c = new Float32Array(a.length + b.length); c.set(a); c.set(b, a.length); gemG.deleteAttribute("uv"); gemG.deleteAttribute("normal"); gemG.setAttribute("position", new T3.BufferAttribute(c, 3)); gemG.clearGroups(); gemG.computeVertexNormals(); }
const gems = new T3.InstancedMesh(gemG, new T3.MeshStandardMaterial({ color: 0xcdf3ff, emissive: 0x3f9fd0, emissiveIntensity: .55, roughness: .08, metalness: .25, flatShading: true, fog: false }), 24); gems.frustumCulled = false; S.add(gems);
const gemGlow = cloud(24, 3.6);
// супутники: корпус у золотій фользі й дві сонячні панелі
const satG = (() => { const P = [], N = [], C = []; const box = (w, h, d, x, y, z, c) => { const g = new T3.BoxGeometry(w, h, d).toNonIndexed(); g.translate(x, y, z); const k = new T3.Color(c); P.push(...g.attributes.position.array); N.push(...g.attributes.normal.array); for (let i = 0; i < g.attributes.position.count; i++) C.push(k.r, k.g, k.b); };
  box(.8, 1.1, .8, 0, 0, 0, 0xd09a3a); box(.9, .12, .9, 0, .6, 0, 0xd8dce4); box(.5, .5, .1, 0, 0, .45, 0x8a93a5); for (const q of [-1, 1]) { box(.35, .08, .08, q * .55, 0, 0, 0xb0b6c2); for (let j = 0; j < 3; j++) { box(.56, .95, .05, q * (1.02 + j * .62), 0, 0, 0x16306e); box(.6, .03, .07, q * (1.02 + j * .62), 0, 0, 0xc8d2e6); } }
  const g = new T3.BufferGeometry(); g.setAttribute("position", new T3.Float32BufferAttribute(P, 3)); g.setAttribute("normal", new T3.Float32BufferAttribute(N, 3)); g.setAttribute("color", new T3.Float32BufferAttribute(C, 3)); return g; })();
const sats = new T3.InstancedMesh(satG, new T3.MeshStandardMaterial({ vertexColors: true, roughness: .4, metalness: .45 }), 30); sats.frustumCulled = false; S.add(sats);
// велетень
const boss = new T3.Mesh(geos[2], new T3.MeshStandardMaterial({ map: moonT, bumpMap: moonT, bumpScale: .12, roughness: 1, color: 0xa08a78, emissive: 0xff4a12, emissiveMap: moonT, emissiveIntensity: 0, fog: false })); boss.visible = false; S.add(boss);
// бонуси: кульки зі значками
const icon = draw => canvasTex(128, 128, g => { const a = g.createRadialGradient(64, 64, 20, 64, 64, 62); a.addColorStop(0, "rgba(16,26,54,.9)"); a.addColorStop(.78, "rgba(24,40,84,.85)"); a.addColorStop(.86, "rgba(190,215,255,1)"); a.addColorStop(1, "rgba(120,170,255,0)"); g.fillStyle = a; g.fillRect(0, 0, 128, 128); g.lineCap = "butt"; g.lineJoin = "round"; draw(g); });
const poly = (g, p, c) => { g.fillStyle = c; g.beginPath(); p.forEach(q => g.lineTo(...q)); g.closePath(); g.fill(); };
const BT = { magnet: icon(g => { g.lineWidth = 15; g.strokeStyle = "#ff6a5a"; g.beginPath(); g.arc(64, 60, 21, Math.PI, 0, true); g.stroke(); g.beginPath(); g.moveTo(43, 61); g.lineTo(43, 46); g.moveTo(85, 61); g.lineTo(85, 46); g.stroke(); g.strokeStyle = "#fff"; g.beginPath(); g.moveTo(43, 46); g.lineTo(43, 35); g.moveTo(85, 46); g.lineTo(85, 35); g.stroke(); }),
  shield: icon(g => poly(g, [[64, 30], [92, 40], [90, 66], [80, 84], [64, 97], [48, 84], [38, 66], [36, 40]], "#9cc2ff")),
  star: icon(g => poly(g, Array.from({ length: 10 }, (_, i) => { const a = i * Math.PI / 5 - Math.PI / 2, r = i % 2 ? 15 : 36; return [64 + r * Math.cos(a), 66 + r * Math.sin(a)]; }), "#ffd68c")),
  bolt: icon(g => poly(g, [[72, 28], [42, 70], [61, 70], [54, 100], [86, 56], [67, 56]], "#ffd68c")) };
const bubs = Array.from({ length: 6 }, () => { const s = new T3.Sprite(new T3.SpriteMaterial({ transparent: true, depthWrite: false, fog: false })); s.visible = false; S.add(s); return s; });
// щит, хвиля спалаху, блискавки
const shieldM = new T3.Mesh(new T3.RingGeometry(1.12, 1.19, 64), add(0x5f9cff, .8)); S.add(shieldM);
const waves = Array.from({ length: 3 }, () => { const g = new T3.Group(); g.add(new T3.Mesh(new T3.TorusGeometry(1, .06, 8, 72), add(0xfff0c8)), new T3.Mesh(new T3.CircleGeometry(1, 48), add(0xffa040, .16))); g.visible = false; S.add(g); return { g, on: false }; });
const bolts = Array.from({ length: 3 }, () => { const g = new T3.Group(), n = 26, b = new T3.PlaneGeometry(.22, 26, 1, n), w = new T3.Mesh(new T3.PlaneGeometry(3.4, 28), new T3.MeshBasicMaterial({ map: canvasTex(64, 4, c => { const a = c.createLinearGradient(0, 0, 64, 0); a.addColorStop(0, "rgba(255,255,255,0)"); a.addColorStop(.5, "rgba(255,255,255,1)"); a.addColorStop(1, "rgba(255,255,255,0)"); c.fillStyle = a; c.fillRect(0, 0, 64, 4); }), color: 0x7fa6ff, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })), l = new T3.Mesh(b, add(0xf2f6ff)); g.add(w, l); g.visible = false; S.add(g); return { g, w, l, n, on: false }; });
const storm = Array.from({ length: 22 }, () => { const s = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: 0xb0592c, transparent: true, opacity: 0, depthWrite: false, fog: false })); s.scale.setScalar(rnd(12, 26)); s.position.set(rnd(-24, 24), rnd(-18, 18), rnd(-120, 0)); s.renderOrder = 2; S.add(s); return s; });

/* ---------- майстерня й цілі: зберігаються в браузері гравця ---------- */
const UP = [
  { id: "light", n: "Більше світла", d: "Витримуєш більше ударів", c: [500, 1800, 4500] },
  { id: "magnet", n: "Притягання", d: "Пил сам летить до кулі", c: [400, 1500, 4000] },
  { id: "flash", n: "Спалах", d: "Заряджається швидше", c: [500, 2000, 5000] },
  { id: "shield", n: "Щит на старті", d: "Перший удар не страшний", c: [1200] } ];
const SKIN = [{ id: "gold", n: "Золото", c: 0, h: "#ffb45a", k: [1, 1, 1] }, { id: "ice", n: "Крига", c: 1500, h: "#7fb4ff", k: [.42, .9, 2.4] }, { id: "rose", n: "Захід сонця", c: 4000, h: "#ff7f9e", k: [1.1, .58, 1.5] }, { id: "aurora", n: "Полярне сяйво", c: 9000, h: "#66e8a4", k: [.35, 1.35, 1.35] }];
const GOAL = [
  { id: "d200", n: "Набрати 300 пилу за політ", w: 100, t: g => g.dust >= 300 }, { id: "rk10", n: "Розбити 10 каменів за політ", w: 120, t: g => g.broken >= 10 }, { id: "x3", n: "Дійти до множника ×3", w: 120, t: g => g.maxMul >= 3 },
  { id: "sat", n: "Пройти кільця Сатурна", w: 150, t: g => g.zone >= 3 }, { id: "gem8", n: "Зловити 8 діамантів за політ", w: 200, t: g => g.gems >= 8 }, { id: "boss", n: "Розбити велетня", w: 300, t: g => g.boss === 2 },
  { id: "home", n: "Долетіти до Землі", w: 300, t: g => g.win }, { id: "x5", n: "Дійти до множника ×5", w: 300, t: g => g.maxMul >= 5 }, { id: "near15", n: "15 разів пройти впритул", w: 350, t: g => g.near >= 15 },
  { id: "ring", n: "Зібрати всі кільця біля Місяця", w: 400, t: g => g.moonRings >= 10 }, { id: "d3000", n: "Набрати 3000 пилу за політ", w: 600, t: g => g.dust >= 3000 }, { id: "clean", n: "Долетіти без жодного удару", w: 1000, t: g => g.win && !g.hits } ];
let sv = { bank: 0, best: 0, up: {}, skin: "gold", own: ["gold"], done: [], told: 0, lv: 1 }; try { sv = Object.assign(sv, JSON.parse(localStorage.getItem("gra2") || "{}")); } catch {}
const save = () => { try { localStorage.setItem("gra2", JSON.stringify(sv)); } catch {} }, lvl = id => sv.up[id] || 0;
const applySkin = () => { const k = SKIN.find(s => s.id === sv.skin) || SKIN[0]; SK.setRGB(...k.k); halo.material.color.set(k.id === "gold" ? 0xff9a3c : k.h); };

/* ---------- траса ---------- */
let W, G; const pick = a => a[Math.random() * a.length | 0];
function track() {
  const dust = [], rock = [], gate = [], gem = [], bub = [], ph = rnd(0, 9);
  const path = s => [Math.sin(s * .021 + ph) * 3.2 + Math.sin(s * .047 + ph * 2) * 1.2, Math.cos(s * .019 + ph * 1.7) * 2.7 + Math.sin(s * .041) * 1.2];
  const run = (s, n, st = 4.6) => { for (let i = 0; i < n; i++) { const p = path(s + i * st); dust.push({ s: s + i * st, x: p[0], y: p[1] }); } return s + n * st; };
  const stone = (s, r, o = {}) => { const p = path(s); let x, y, j = 0; do { x = rnd(-FX - .6, FX + .6); y = rnd(-FY - .4, FY + .4); } while (Math.hypot(x - p[0], y - p[1]) < r + 1.7 && ++j < 30); if (j < 30) rock.push(Object.assign({ s, x, y, r, k: Math.random() * RK | 0, ax: new T3.Vector3(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)).normalize(), w: rnd(-1.2, 1.2), vx: 0, vy: 0 }, o)); };
  ZN.forEach((z, i) => {
    const a = z.a + (i ? 0 : 0), b = Math.min(END - 30, z.a + LEG), hard = i / 7;
    // пил
    if (z.id !== "moon") for (let s = a + 6; s < b - 30;) s = run(s, z.id === "mars" ? 14 : 7 + (Math.random() * 5 | 0)) + (z.id === "mars" ? 5 : rnd(12, 26));
    // каміння
    const gap = { neptune: 15, uranus: 12, saturn: 0, jupiter: 15, belt: 10, mars: 10.5, moon: 26, earth: 9 }[z.id];
    if (gap) for (let s = a + (i ? 12 : 60); s < b - 16; s += gap * rnd(.6, 1.4) / (1 + .1 * (sv.lv - 1))) { const r = rnd(.65, 1.2) * (Math.random() < .12 ? 1.6 : 1), side = Math.random() < .25 + hard * .35; stone(s, z.id === "earth" ? rnd(.8, 1.1) : r, { sat: z.id === "earth" && Math.random() < .7, vx: side ? rnd(-1, 1) * .16 : 0, vy: side ? rnd(-1, 1) * .1 : 0 }); }
    if (z.id === "uranus") for (let j = 0; j < 14; j++) { const s = a + 40 + j * 26 + rnd(-6, 6); gem.push({ s, x: rnd(-4.4, 4.4), y: rnd(-3.6, 3.6), v: rnd(.05, .13) }); }
    if (z.id === "saturn") for (let s = a + 60; s < b - 30; s += 74) { const p = path(s), hx = clamp(p[0], -3.9, 3.9), hy = clamp(p[1], -3.2, 3.2); gate.push({ s, x: hx, y: hy, ice: true }); for (let x = -7; x <= 7; x += 2) for (let y = -6; y <= 6.01; y += 2) { const u = x + rnd(-.35, .35) + (y % 4 ? .9 : 0), v = y + rnd(-.35, .35); if (Math.hypot(u - hx, v - hy) > 3.15) rock.push({ s: s + rnd(-1.5, 1.5), x: u, y: v, r: rnd(.85, 1.2), k: Math.random() * RK | 0, ice: true, ax: new T3.Vector3(rnd(-1, 1), 1, rnd(-1, 1)).normalize(), w: rnd(-.6, .6), vx: 0, vy: 0 }); } }
    if (z.id === "belt") for (let s = a + 30; s < b - 40; s += 42) { const p = path(s + 8); bub.push({ s: s + 8, x: p[0], y: p[1], t: "bolt" }); }
    if (z.id === "moon") for (let j = 0; j < 10; j++) { const s = a + 40 + j * 37, p = path(s); gate.push({ s, x: p[0], y: p[1], moon: true }); run(s + 7, 5, 5); }
    else if (i < 7 && z.id !== "belt" && z.id !== "saturn") { const s = z.a + LEG * .72, p = path(s); gate.push({ s, x: p[0], y: p[1] }); }
    // бонуси: трохи осторонь від сліду
    if (z.id !== "moon") for (const s of [a + LEG * rnd(.3, .4), a + LEG * rnd(.62, .7)]) { const p = path(s); let t = pick(["magnet", "shield", "star", "bolt"]); if (z.id === "belt") t = "shield"; bub.push({ s, x: clamp(p[0] + pick([-1, 1]) * 2.4, -4.6, 4.6), y: clamp(p[1] + rnd(-1.5, 1.5), -4, 4), t }); }
  });
  for (let s = 60; s < END; s += rnd(11, 24)) { const a = rnd(0, 6.283), d = rnd(27, 46); rock.push({ s, x: Math.cos(a) * d, y: Math.sin(a) * d, r: rnd(.5, 1.9), k: Math.random() * RK | 0, far: true, ax: new T3.Vector3(rnd(-1, 1), 1, rnd(-1, 1)).normalize(), w: rnd(-.7, .7), vx: 0, vy: 0 }); }
  for (const l of [dust, rock, gate, gem, bub]) l.sort((p, q) => p.s - q.s);
  // розчищаємо місце біля кілець і бонусів
  const free = rock.filter(r => r.far || r.ice || !gate.concat(bub).some(g => Math.abs(g.s - r.s) < 7 && Math.hypot(g.x - r.x, g.y - r.y) < r.r + 2.6));
  W = { dust, rock: free, gate, gem, bub, path };
}
function reset() {
  track(); const max = 100 + lvl("light") * 25;
  G = { lv: sv.lv, s: 0, x: 0, y: 0, tx: 0, ty: 0, v: 24, boost: 0, max, light: max, dust: 0, hits: 0, t: 0, inv: 0, shake: 0, zone: -1, pulse: 0, chain: 0, chainT: 0, mul: 1, maxMul: 1, ch: 1, chP: 0, need: 12 - lvl("flash") * 1.6, broken: 0, near: 0, gems: 0, moonRings: 0, boss: 0, win: false, mag: 0, star: 0, shield: lvl("shield"), boltT: 1.5, wind: 0, fog: 0, shots: [], B: null, stop: 0 };
  for (const h of hist) h[0] = h[1] = 0; SP.forEach(s => s.l = 0); waves.forEach(w => w.on = false); bolts.forEach(b => b.on = false); boss.visible = false; applySkin();
}

/* ---------- звук: тихий, лише на події ---------- */
let AC, out, muted = false; try { muted = localStorage.getItem("gra-mute") === "1"; } catch {}
function audio() {
  if (AC) { AC.resume(); return; } const C = window.AudioContext || window.webkitAudioContext; if (!C) return; AC = new C(); out = AC.createGain(); out.gain.value = muted ? 0 : .5; out.connect(AC.destination);
  [55, 82.4, 110, 164.8].forEach((f, i) => { const o = AC.createOscillator(), g = AC.createGain(), l = AC.createOscillator(), d = AC.createGain(); o.type = "sine"; o.frequency.value = f; g.gain.value = .045 / (1 + i * .6); l.frequency.value = .05 + i * .03; d.gain.value = .018 / (1 + i); l.connect(d).connect(g.gain); o.connect(g).connect(out); o.start(); l.start(); });
}
function tone(f, d, a, type = "sine", f2 = f) { if (!AC || muted) return; const t = AC.currentTime, o = AC.createOscillator(), g = AC.createGain(); o.type = type; o.frequency.setValueAtTime(f, t); o.frequency.exponentialRampToValueAtTime(f2, t + d); g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(a, t + .012); g.gain.exponentialRampToValueAtTime(.0001, t + d); o.connect(g).connect(out); o.start(t); o.stop(t + d + .05); }
let nb; function noise(d, a, f) { if (!AC || muted) return; if (!nb) { nb = AC.createBuffer(1, AC.sampleRate, AC.sampleRate); const q = nb.getChannelData(0); for (let i = 0; i < q.length; i++) q[i] = Math.random() * 2 - 1; } const t = AC.currentTime, s = AC.createBufferSource(), l = AC.createBiquadFilter(), g = AC.createGain(); s.buffer = nb; s.loop = true; l.type = "lowpass"; l.frequency.setValueAtTime(f, t); l.frequency.exponentialRampToValueAtTime(90, t + d); g.gain.setValueAtTime(a, t); g.gain.exponentialRampToValueAtTime(.0001, t + d); s.connect(l).connect(g).connect(out); s.start(t); s.stop(t + d); }
const NOTE = [523.3, 587.3, 659.3, 784, 880, 1046.5, 1174.7, 1318.5];
function setMute() { $("mute").classList.toggle("off", muted); if (out) out.gain.value = muted ? 0 : .5; }
$("mute").onclick = () => { muted = !muted; try { localStorage.setItem("gra-mute", muted ? "1" : "0"); } catch {} setMute(); }; setMute();

/* ---------- керування ---------- */
const keys = {}, ptr = { id: null }; let mode = "start", paused = false;
$("c").addEventListener("pointerdown", e => { if (e.pointerType === "mouse") { if (mode === "fly") flash(); return; } if (ptr.id !== null) return; ptr.id = e.pointerId; ptr.x = e.clientX; ptr.y = e.clientY; try { $("c").setPointerCapture(e.pointerId); } catch {} });
$("c").addEventListener("pointermove", e => {
  if (mode !== "fly") return; const u = 21 / innerHeight;
  if (e.pointerType === "mouse") { G.tx = (e.clientX - innerWidth / 2) * u; G.ty = -(e.clientY - innerHeight * .6) * u; }
  else if (ptr.id === e.pointerId) { G.tx += (e.clientX - ptr.x) * u * 1.15; G.ty -= (e.clientY - ptr.y) * u * 1.15; ptr.x = e.clientX; ptr.y = e.clientY; }
  G.tx = clamp(G.tx, -FX, FX); G.ty = clamp(G.ty, -FY, FY);
});
for (const n of ["pointerup", "pointercancel"]) addEventListener(n, e => { if (e.pointerId === ptr.id) ptr.id = null; });
$("fl").addEventListener("pointerdown", e => { e.preventDefault(); flash(); });
const KEY = { ArrowLeft: "l", KeyA: "l", ArrowRight: "r", KeyD: "r", ArrowUp: "u", KeyW: "u", ArrowDown: "d", KeyS: "d" };
addEventListener("keydown", e => { if (KEY[e.code]) { keys[KEY[e.code]] = 1; if (mode === "fly") e.preventDefault(); } if (e.code === "Space" && mode === "fly") { e.preventDefault(); if (!e.repeat) flash(); } }); addEventListener("keyup", e => { if (KEY[e.code]) keys[KEY[e.code]] = 0; });
document.addEventListener("visibilitychange", () => { paused = document.hidden; if (AC) paused ? AC.suspend() : AC.resume(); });

/* ---------- екрани ---------- */
ZN.forEach(p => { const i = document.createElement("i"); i.style.left = Math.min(100, p.a / END * 100) + "%"; $("route").insertBefore(i, $("me")); p.dot = i; });
let cardT; function card(n, a, f) { const c = $("card"); c.children[0].textContent = n; c.children[1].textContent = a; c.children[2].textContent = f; c.classList.add("on"); clearTimeout(cardT); cardT = setTimeout(() => c.classList.remove("on"), 4200); }
const pops = Array.from({ length: 7 }, () => { const e = document.createElement("div"); e.className = "pop"; $("hud").append(e); return e; }); let popi = 0; const PV = new T3.Vector3();
function pop(txt, x = G.x, y = G.y + 1.6, big) { const e = big ? pops[6] : pops[popi++ % 6]; PV.set(x, y, 0).project(cam); e.textContent = txt; e.className = "pop"; e.style.left = clamp((PV.x + 1) * 50, 14, 86) + "%"; e.style.top = clamp((1 - PV.y) * 50, 22, 88) + "%"; void e.offsetWidth; e.className = "pop go" + (big ? " big" : ""); }
const TX = {}; const put = (id, v) => { if (TX[id] !== v) { TX[id] = v; $(id).textContent = v; } };
function hud() {
  const k = clamp(G.s / END, 0, 1) * 100 + "%"; $("done").style.width = $("me").style.left = k; $("bar").firstElementChild.style.width = clamp(G.light / G.max * 100, 0, 100) + "%"; $("bar").classList.toggle("low", G.light < G.max * .3);
  put("dust", "✦ " + G.dust); put("mul", G.mul > 1 ? "×" + G.mul : ""); put("cn", String(G.ch)); $("fl").classList.toggle("rdy", G.ch > 0); $("fl").style.setProperty("--p", G.ch >= 3 ? 1 : G.chP / G.need);
  $("boss").style.display = G.B && G.boss === 1 ? "block" : "none"; if (G.B) $("boss").firstElementChild.style.width = G.B.hp / 5 * 100 + "%";
}
const show = id => { for (const e of ["start", "end", "shop"]) $(e).classList.toggle("on", e === id); };
function begin() { audio(); reset(); ZN.forEach(p => p.dot.style.background = ""); mode = "fly"; show(""); $("hud").classList.add("on"); $("fl").classList.add("on"); $("card").classList.remove("on"); $("flash").style.cssText = ""; hud(); setTimeout(() => { if (mode === "fly" && G.zone < 1) pop(sv.told ? "Летимо!" : "Збирай пил", 0, 2.6, true); }, 300); }
const mmss = t => Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0"); let shareText = "", back = "start";
function goals() { const l = GOAL.filter(g => !sv.done.includes(g.id)).slice(0, 2); $("goals").replaceChildren(...l.map(g => { const e = document.createElement("li"), b = document.createElement("b"); e.textContent = g.n; b.textContent = "+" + g.w + " ✦"; e.append(b); return e; })); $("goals").style.display = l.length ? "" : "none"; $("bank0").textContent = "✦ " + sv.bank; }
function finish(win) {
  mode = "end"; G.win = win; const z = ZN[Math.max(0, G.zone)], rec = G.dust > sv.best; if (rec) sv.best = G.dust; sv.bank += G.dust; sv.told = 1; const up = win && G.lv === sv.lv && sv.lv < 9; if (up) sv.lv++; const got = GOAL.filter(g => !sv.done.includes(g.id) && g.t(G)); for (const g of got) { sv.done.push(g.id); sv.bank += g.w; } save();
  const cr = [["Долетіти до Землі", win], ["Розбити велетня", G.boss === 2], ["Не більше 3 ударів", win && G.hits <= 3]];
  $("stars").replaceChildren(...cr.map(([n, ok]) => { const d = document.createElement("div"); d.className = ok ? "on" : ""; d.innerHTML = '<svg viewBox="0 0 24 24"><path d="M12 1.5l2.6 7.9 7.9 2.6-7.9 2.6L12 22.5l-2.6-7.9L1.5 12l7.9-2.6z"/></svg>'; const t = document.createElement("span"); t.textContent = n; d.append(t); return d; }));
  $("title").textContent = win ? "Ти на Землі!" : "Світло згасло"; $("text").textContent = win ? `Політ тривав ${mmss(G.t)}.` + (up ? ` Відкрито рівень ${sv.lv}: швидше, але й пилу більше.` : "") : `Остання ділянка: ${z.n}. ${G.ch ? "У тебе ще лишався спалах!" : "Лови пил, він повертає світло."}`;
  $("nD").textContent = "✦ " + G.dust; $("nK").textContent = "×" + G.maxMul; $("nR").textContent = G.broken; $("msg").textContent = got.length > 2 ? `Виконано цілей: ${got.length}. Нагорода +${got.reduce((a, g) => a + g.w, 0)} ✦` : got.length ? "Ціль виконано: " + got.map(g => `${g.n[0].toLowerCase() + g.n.slice(1)} (+${g.w} ✦)`).join(", ") : rec && G.dust ? "Новий рекорд!" : `Рекорд: ✦ ${sv.best}`;
  shareText = (win ? `Моє світло долетіло від Нептуна до Землі за ${mmss(G.t)}! Зоряного пилу: ${G.dust}.` : `Моє світло згасло, остання ділянка — ${z.n}. Зоряного пилу: ${G.dust}.`) + " А ти долетиш? Гра «Політ зорі» — https://nebozvid.com.ua/gra/";
  $("hud").classList.remove("on"); $("fl").classList.remove("on"); setTimeout(() => { label(); show("end"); $("flash").style.cssText = "opacity:0;transition:opacity 1.2s;background:" + (win ? "#ffe9c4" : "#04060c"); }, win ? 250 : 900);
}
function shop() {
  $("bank").textContent = "✦ " + sv.bank; const btn = (txt, on, cls, f) => { const b = document.createElement("button"); b.textContent = txt; b.className = cls; b.disabled = !on; b.onclick = f; return b; };
  $("ups").replaceChildren(...UP.map(u => { const l = lvl(u.id), full = l >= u.c.length, e = document.createElement("div"), t = document.createElement("div"), n = document.createElement("b"), d = document.createElement("span"); n.textContent = u.n; d.textContent = `${u.d} · ${l}/${u.c.length}`; t.append(n, d); e.append(t, btn(full ? "Готово" : "✦ " + u.c[l], !full && sv.bank >= u.c[l], "buy", () => { sv.bank -= u.c[l]; sv.up[u.id] = l + 1; save(); tone(659, .4, .1, "sine", 1318); shop(); })); return e; }));
  $("skins").replaceChildren(...SKIN.map(k => { const own = sv.own.includes(k.id), b = btn("", own || sv.bank >= k.c, "skin" + (sv.skin === k.id ? " cur" : ""), () => { if (!own) { sv.bank -= k.c; sv.own.push(k.id); } sv.skin = k.id; save(); applySkin(); tone(784, .3, .08); shop(); }), i = document.createElement("i"), n = document.createElement("span"); i.style.background = k.h; n.textContent = k.n + (own ? "" : ` ✦ ${k.c}`); b.append(i, n); return b; }));
}
$("go").onclick = begin; $("again").onclick = begin; const label = () => { $("go").textContent = "Летіти" + (sv.lv > 1 ? " · рівень " + sv.lv : ""); $("again").textContent = mode === "end" && G.win && sv.lv > G.lv ? "Рівень " + sv.lv : "Ще раз"; }; for (const b of ["toShop", "toShop2"]) $(b).onclick = () => { back = mode === "end" ? "end" : "start"; shop(); show("shop"); }; $("close").onclick = () => { goals(); show(back); };
$("share").onclick = async () => { try { if (navigator.share) { await navigator.share({ text: shareText }); return; } } catch (e) { if (e.name === "AbortError") return; } try { await navigator.clipboard.writeText(shareText); $("msg").textContent = "Скопійовано — встав у повідомлення друзям"; } catch { $("msg").textContent = shareText; } };
goals(); mgr.onProgress = (u, a, b) => { $("go").textContent = `Завантаження ${Math.round(a / b * 100)}%`; }; mgr.onLoad = () => { label(); $("go").disabled = false; }; mgr.onError = u => { console.warn("не завантажилось", u); };

/* ---------- правила ---------- */
function gain(n) { const v = Math.round(n * G.mul * (1 + .25 * (G.lv - 1))); G.dust += v; return v; }
function charge(n) { if (G.ch >= 3) return; G.chP += n; while (G.chP >= G.need && G.ch < 3) { G.chP -= G.need; G.ch++; tone(440, .35, .08, "sine", 880); } if (G.ch >= 3) G.chP = 0; }
function flash() { if (mode !== "fly") return; if (!G.ch) { pop("Збирай пил для спалаху"); return; } const w = waves.find(w => !w.on); if (!w) return; G.ch--; Object.assign(w, { on: true, z: -1, x: G.x, y: G.y, hit: 0 }); G.pulse = 1.6; burst(G.x, G.y, 22, 0xfff0c8, 10); tone(160, .5, .16, "sawtooth", 900); noise(.35, .1, 2400); }
function smash(x, y, z, r) { G.broken++; burst(x, y, 16 + r * 8 | 0, 0xffc080, 8 + r * 3, z); burst(x, y, 8, 0x9a8672, 6, z); const v = gain(4); pop("+" + v, x * (z < -20 ? .5 : 1), y + 1); charge(1); G.light = Math.min(G.max, G.light + 1); noise(.4, .22, 900); }
function hurt(d) {
  if (G.inv || G.star) return; if (G.shield) { G.shield = 0; G.inv = 1; pop("Щит урятував!", G.x, G.y + 1.6, true); burst(G.x, G.y, 26, 0x9cc2ff, 12); tone(300, .4, .15, "triangle", 90); return; }
  G.hits++; G.light -= d; G.inv = 1.4; G.shake = 1; G.boost = 0; G.v *= .6; if (G.mul > 1) pop("Серію втрачено"); G.chain = 0; G.mul = 1; burst(G.x, G.y, 34, 0xffa04a, 13); tone(130, .5, .3, "triangle", 45); noise(.3, .2, 700); if (navigator.vibrate) try { navigator.vibrate(60); } catch {}
}
function combo() { G.chain++; G.chainT = 2.6; const m = Math.min(5, 1 + Math.floor(G.chain / 20)); if (m > G.mul) { G.mul = m; G.maxMul = Math.max(G.maxMul, m); pop("Серія ×" + m + "!", G.x, G.y + 2, true); tone(523, .5, .1, "sine", 1046); } }
const BN = { magnet: "Магніт!", shield: "Щит!", star: "Супернова!", bolt: "+1 спалах" };

function rules(dt, s0) {
  const near = (o, w = .8) => o.s > s0 - w && o.s <= G.s + w, zi = clamp(Math.floor((G.s - 90) / LEG), 0, 7), z = G.s < 90 ? null : ZN[zi], u = z ? (G.s - z.a) / LEG : 0;
  if (z && zi > G.zone) { if (G.zone >= 0 && G.zone < 7) { const v = gain(20); pop("Ділянку пройдено +" + v, G.x, G.y + 2, true); } G.zone = zi; z.dot.style.background = z.col; card(z.n, z.do, z.f); }
  const id = z ? z.id : "";
  // пил
  const pull = 2.1 + lvl("magnet") * .9 + (G.mag > 0 ? 7 : 0) + (G.star > 0 ? 2 : 0);
  for (const d of W.dust) { if (d.s > G.s + 26) break; if (d.got || d.s < s0 - 1.5) continue; const a = Math.hypot(d.x - G.x, d.y - G.y), ah = d.s - G.s; if (a < pull && ah < 5 + pull * 2) { const e = 1 - Math.exp(-dt * (G.mag > 0 ? 7 : 9)); d.x = mix(d.x, G.x, e); d.y = mix(d.y, G.y, e); } if (near(d, 1) && a < 1.5) { d.got = true; gain(1); charge(1); combo(); G.light = Math.min(G.max, G.light + .7); G.pulse = Math.max(G.pulse, .8); burst(d.x, d.y, 3, 0xffd68c, 5); tone(NOTE[Math.min(7, G.chain % 20 / 2.5 | 0)], .24, .06); } }
  // каміння й супутники
  for (const r of W.rock) { if (r.s > G.s + 3) break; if (r.far || r.hit || !near(r)) continue; const d = Math.hypot(r.x - G.x, r.y - G.y), lim = (r.sat ? r.r * 1.15 : r.r * .85) + .55; if (d < lim) { r.hit = true; if (G.star > 0) smash(r.x, r.y, 0, r.r); else hurt(r.ice ? 16 : 22); } else if (d < lim + .75 && !r.seen && r.s <= G.s && !r.ice) { r.seen = true; G.near++; const v = gain(3); pop("Впритул! +" + v, r.x, r.y + 1); tone(990, .16, .05); } }
  for (const g of W.gem) { if (g.s > G.s + 3) break; if (!g.got && near(g, 1) && Math.hypot(g.x - G.x, g.y - G.y) < 1.7 + (G.mag > 0 ? 3 : 0)) { g.got = true; G.gems++; const v = gain(10); pop("Діамант +" + v, g.x, g.y + 1.2, true); burst(g.x, g.y, 18, 0xa8ecff, 9); tone(1318, .5, .08, "sine", 1760); charge(3); } }
  for (const b of W.bub) { if (b.s > G.s + 3) break; if (!b.got && near(b, 1) && Math.hypot(b.x - G.x, b.y - G.y) < 1.9) { b.got = true; pop(BN[b.t], G.x, G.y + 2, true); burst(b.x, b.y, 20, 0x9cc2ff, 9); tone(587, .5, .1, "sine", 1174); if (b.t === "magnet") G.mag = 8; if (b.t === "shield") G.shield = 1; if (b.t === "star") { G.star = 5; G.boost = 5; } if (b.t === "bolt") { if (G.ch < 3) G.ch++; else gain(10); } } }
  for (const g of W.gate) if (!g.got && g.s > s0 && g.s <= G.s) { g.got = true; if (Math.hypot(g.x - G.x, g.y - G.y) < 2.4) { if (!g.ice) G.boost = g.moon ? 1.9 : 2.4; G.light = Math.min(G.max, G.light + 6); burst(g.x, g.y, 30, 0x9cc2ff, 12); tone(196 + (g.moon ? G.moonRings * 30 : 0), .8, .11, "sine", 784 + (g.moon ? G.moonRings * 70 : 0)); if (g.ice) { const v = gain(10); pop("Є просвіт! +" + v, G.x, G.y + 2); } if (g.moon) { G.moonRings++; const v = gain(5 + G.moonRings); pop(`Кільце ${G.moonRings} з 10  +${v}`, G.x, G.y + 2, G.moonRings === 10); } } }
  // Нептун: пориви вітру
  const ws = id === "neptune" && u > .12 && u < .95 ? Math.sin((G.t) * 1.25) : 0; G.wind = mix(G.wind, Math.abs(ws) > .45 ? Math.sign(ws) : 0, 1 - Math.exp(-dt * 4)); G.tx = clamp(G.tx + G.wind * 4.2 * dt, -FX, FX);
  // Юпітер: притягання й блискавки, про які попереджає світла лінія
  if (id === "jupiter" && u > .1 && u < .93) { G.tx = clamp(G.tx - .9 * dt, -FX, FX); G.boltT -= dt; if (G.boltT <= 0) { G.boltT = rnd(1.15, 1.75) / (1 + .15 * (G.lv - 1)); const b = bolts.find(b => !b.on); if (b) Object.assign(b, { on: true, t: 0, x: clamp(G.x + rnd(-1.2, 1.2), -FX, FX), y: G.y, a: rnd(-.9, .9) }); } }
  for (const b of bolts) if (b.on) { const t0 = b.t; b.t += dt; if (t0 < 1.05 && b.t >= 1.05) { const d = Math.abs((G.x - b.x) * Math.cos(b.a) + (G.y - b.y) * Math.sin(b.a)); G.shake = Math.max(G.shake, .5); noise(.5, .3, 3200); if (d < 1.15) hurt(20); else if (d < 2.4) { G.near++; const v = gain(3); pop("Ухилився! +" + v); } } if (b.t > 1.4) b.on = false; }
  G.fog = mix(G.fog, id === "mars" && u > .06 && u < .9 ? 1 : 0, 1 - Math.exp(-dt * 1.4));
  // велетень
  if (id === "belt" && !G.boss && u > .08) { G.boss = 1; G.B = { hp: 5, x: 0, y: 0, z: -150, t: 0, sh: 2, red: 0 }; }
  const B = G.B; if (B && G.boss === 1) {
    B.t += dt; B.red = Math.max(0, B.red - dt * 2); const gone = u > .92 || id !== "belt"; B.z = mix(B.z, gone ? -320 : -58, 1 - Math.exp(-dt * (gone ? .9 : 1.5))); B.x = Math.sin(B.t * .8) * 3.4; B.y = 1 + Math.sin(B.t * 1.15) * 2;
    if (gone && B.z < -250) { G.boss = 3; pop("Велетень утік", G.x, G.y + 2); }
    B.sh -= dt; if (B.sh <= 0 && !gone && B.z > -80) { B.sh = mix(1.05, 1.7, B.hp / 5) / (1 + .15 * (G.lv - 1)); const T = 1.25; G.shots.push({ x: B.x, y: B.y, z: B.z + 6, vx: (G.x - B.x) / T, vy: (G.y - B.y) / T, vz: -(B.z + 6) / T, r: rnd(.8, 1.15), k: Math.random() * RK | 0, ax: new T3.Vector3(rnd(-1, 1), 1, rnd(-1, 1)).normalize() }); tone(90, .3, .12, "triangle", 50); }
  }
  for (const q of G.shots) { const z0 = q.z; q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt; if (z0 < 0 && q.z >= 0) { const d = Math.hypot(q.x - G.x, q.y - G.y); if (d < q.r * .85 + .55) { q.dead = true; if (G.star > 0) smash(q.x, q.y, 0, q.r); else hurt(18); } else if (d < q.r + 1.3) { G.near++; const v = gain(3); pop("Ухилився! +" + v, q.x, q.y + 1); } } } G.shots = G.shots.filter(q => !q.dead && q.z < 14);
  // хвиля спалаху летить уперед і трощить усе на шляху
  for (const w of waves) if (w.on) {
    const z0 = w.z; w.z -= (95 + G.v) * dt; const rr = 2.5 + Math.min(2.2, -w.z * .06);
    for (const r of W.rock) { const rz = G.s - r.s; if (rz < w.z - 2) break; if (r.far || r.hit || rz > z0 + 2 || rz > 2) continue; const [x, y] = at(r, rz); if (Math.hypot(x - w.x, y - w.y) < rr + r.r * .6) { r.hit = true; smash(x, y, rz, r.r); } }
    for (const q of G.shots) if (q.z < z0 + 5 && q.z > w.z - 5 && Math.hypot(q.x - w.x, q.y - w.y) < rr + q.r) { q.dead = true; smash(q.x, q.y, q.z, q.r); }
    if (B && G.boss === 1 && !w.hit && w.z < B.z + 7) { w.hit = 1; if (Math.hypot(B.x - w.x, B.y - w.y) < 5.6) { B.hp--; B.red = 1; w.on = false; G.shake = .5; burst(B.x, B.y, 40, 0xffa050, 16, B.z + 7); noise(.7, .35, 700); if (B.hp > 0) pop("Влучно! Ще " + B.hp, B.x * .4, 4.5, true); else { G.boss = 2; boss.visible = false; for (let j = 0; j < 5; j++) burst(B.x + rnd(-4, 4), B.y + rnd(-4, 4), 46, [0xffa050, 0xfff0c8, 0x9a8672][j % 3], 24, B.z + 6); const v = gain(60); pop("Велетня розбито! +" + v, 0, 4, true); G.shake = 1; noise(1.6, .5, 1200); tone(262, 1.2, .14, "sine", 1046); $("flash").style.cssText = "background:#ffe9c4;opacity:.5"; requestAnimationFrame(() => $("flash").style.cssText = "background:#ffe9c4;opacity:0;transition:opacity .7s"); } } else pop("Повз! Ціляй у велетня", G.x, G.y + 2); }
    if (w.z < -95) w.on = false;
  }
  if (!sv.told && G.hint === undefined && G.ch && W.rock.some(r => !r.far && r.s - G.s > 14 && r.s - G.s < 40 && Math.abs(r.x - G.x) < 3)) { G.hint = 1; pop("Тисни «Спалах» — розбивай каміння", 0, 1.5, true); }
}

/* ---------- крок гри ---------- */
const at = (r, z) => [r.x + r.vx * z, r.y + r.vy * z];      // рухомі камені прилітають збоку
const M = new T3.Matrix4(), Q = new T3.Quaternion(), V = new T3.Vector3(), Z = new T3.Vector3(), col = new T3.Color(), UY = new T3.Vector3(.2, 1, 0).normalize(); let clock = 0, yaw = 0, roll = 0;
function step(dt) {
  const fly = mode === "fly"; clock += dt; G.t += fly ? dt : 0;
  if (fly) {
    const kx = (keys.r || 0) - (keys.l || 0), ky = (keys.u || 0) - (keys.d || 0); if (kx || ky) { G.tx = clamp(G.tx + kx * 13 * dt, -FX, FX); G.ty = clamp(G.ty + ky * 13 * dt, -FY, FY); }
    for (const n of ["boost", "inv", "mag", "star", "chainT"]) G[n] = Math.max(0, G[n] - dt); if (!G.chainT && G.chain) { G.chain = 0; G.mul = 1; }
    G.light -= dt * .8; G.v = mix(G.v, (24 + 8 * G.s / END) * (1 + .13 * (G.lv - 1)) + (G.boost > 0 ? 18 : 0), 1 - Math.exp(-dt * 2.6));
  } else if (mode === "end") G.v = mix(G.v, 5, 1 - Math.exp(-dt)); else { G.v = 13; G.tx = Math.sin(clock * .5) * 1.1; G.ty = 2.6 + Math.sin(clock * .8) * .4; if (G.s > 300) G.s = 40; }
  const s0 = G.s; G.s += G.v * dt; const e = 1 - Math.exp(-dt * 12); G.x = mix(G.x, G.tx, e); G.y = mix(G.y, G.ty, e); G.shake = Math.max(0, G.shake - dt * 2.2); G.pulse = Math.max(0, G.pulse - dt * 3);
  hist[0][0] = G.x; hist[0][1] = G.y; const hk = 1 - Math.exp(-dt * 34); for (let i = 1; i < TS; i++) { hist[i][0] = mix(hist[i][0], hist[i - 1][0], hk); hist[i][1] = mix(hist[i][1], hist[i - 1][1], hk); }
  if (fly) {
    rules(dt, s0);
    if (G.light <= 0) { burst(G.x, G.y, 90, 0xffc070, 14); tone(220, 1.4, .2, "sine", 40); finish(false); }
    else { const k = smooth((G.s - END + 62) / 62); if (k > 0) { G.tx = mix(G.tx, 0, dt * 3 * k); G.ty = mix(G.ty, 0, dt * 3 * k); $("flash").style.cssText = `background:#ffe9c4;opacity:${smooth((G.s - END + 22) / 22)}`; } if (G.s >= END) finish(true); }
    if (mode === "fly") hud();
  }
  draw(dt);
}
function draw(dt) {
  const t = clock, z = s => G.s - s, dim = .5 + .5 * clamp(G.light / G.max / .6, 0, 1), dead = mode === "end" && !G.win, gone = mode === "end";
  // дорога вигинається: далекі предмети зміщені, біля кулі зсуву нема
  const bx = .00075 * Math.sin(G.s * .0085), by = .0004 * Math.sin(G.s * .006 + 1), X = (x, q) => x + bx * q * q, Y = (y, q) => y + by * q * q;
  let ty = 0; for (const p of PL) { const pz = z(p.s); p.g.visible = pz > -760 && pz < 90 && !(G.win && p.id !== "earth"); if (!p.g.visible) continue; p.g.position.z = pz - (p.side ? 0 : 12); if (p.side) p.m.rotation.y += dt * .035; if (p.cl) p.cl.rotation.y += dt * .012; const d = -pz; if (p.side) ty -= p.side * .17 * smooth((150 - d) / 90) * smooth((d + 12) / 40); }
  yaw = mix(yaw, ty, 1 - Math.exp(-dt * 2)); roll = mix(roll, calm ? 0 : clamp((G.tx - G.x) * .05, -.16, .16) + bx * 60, 1 - Math.exp(-dt * 5));
  // куля
  const big = G.star > 0 ? 1.35 + .08 * Math.sin(t * 16) : 1; orb.position.set(G.x, G.y, 0); orb.quaternion.copy(cam.quaternion); orb.scale.setScalar(big); const ff = (t * 9) % 30; orb.material.uniforms.f.value = ff < 15 ? ff : 30 - ff; orb.material.uniforms.k.value = dim * (G.inv > 0 ? .6 + .4 * Math.sin(t * 30) : 1) * (1 + G.pulse * .25) * (G.star > 0 ? 1.5 : 1); orb.visible = tail.visible = halo.visible = !gone;
  halo.position.set(G.x, G.y, -.5); halo.scale.setScalar((5.2 + G.pulse * 1.2 + (G.boost > 0 ? 1.6 : 0)) * big * (G.star > 0 ? 1.7 : 1)); halo.material.opacity = (G.star > 0 ? .9 : .42) * dim; lamp.position.set(G.x, G.y, 1); lamp.intensity = 2.2 * dim * big; tail.material.opacity = dim; drawTail(t, clamp(G.boost, 0, 1));
  shieldM.visible = !gone && G.shield > 0; shieldM.position.set(G.x, G.y, .1); shieldM.quaternion.copy(cam.quaternion); shieldM.scale.setScalar(1 + .03 * Math.sin(t * 5));
  // туман марсіанської бурі
  S.fog.near = mix(400, 14, G.fog); S.fog.far = mix(900, 62, G.fog); S.background.copy(BG0).lerp(BG1, G.fog * .9); for (const s of storm) { s.material.opacity = G.fog * .2; if (G.fog > .02) { s.position.z += G.v * 1.5 * dt; s.position.x += 9 * dt; if (s.position.z > 8) s.position.set(rnd(-34, 18), rnd(-18, 18), -130); } }
  // каміння, супутники
  const cnt = [0, 0, 0, 0]; let sn = 0; const lay = (r, x, y, rz, a, c, w) => { Q.setFromAxisAngle(r.ax, w); M.compose(V.set(x, y, rz), Q, Z.setScalar(Math.max(.001, a))); if (r.sat) { if (sn < 30) sats.setMatrixAt(sn++, M); return; } if (cnt[r.k] >= RC) return; const im = rocks[r.k], i = cnt[r.k]++; im.setMatrixAt(i, M); im.setColorAt(i, col.set(c)); };
  for (const r of W.rock) { const rz = z(r.s); if (rz > 14) continue; if (rz < -230) break; if (r.hit) continue; const [x, y] = at(r, rz); lay(r, X(x, rz), Y(y, rz), rz, smooth((rz + 230) / 50) * r.r, r.ice ? 0xdcf0ff : r.far ? 0x8a8078 : 0xb9a48e, r.w * t); }
  for (const q of G.shots) lay(q, q.x, q.y, q.z, q.r, 0xff9a62, t * 3);
  rocks.forEach((im, k) => { im.count = cnt[k]; im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; }); sats.count = sn; sats.instanceMatrix.needsUpdate = true;
  boss.visible = G.boss === 1; if (G.B) { const B = G.B; boss.position.set(B.x, B.y, B.z); boss.scale.setScalar(7.5 + B.red * .5); boss.rotation.set(t * .25, t * .35, 0); boss.material.emissiveIntensity = (5 - B.hp) * .16 + B.red * 1.6; }
  let gn = 0; for (const g of W.gem) { const gz = z(g.s); if (gz > 12 || g.got) continue; if (gz < -190 || gn >= 24) break; const x = X(g.x, gz), y = Y(g.y - g.v * gz, gz); Q.setFromAxisAngle(UY, t * 2 + g.s); gems.setMatrixAt(gn, M.compose(V.set(x, y, gz), Q, Z.setScalar(1.05))); const b = .55 + .35 * Math.sin(t * 6 + g.s); gemGlow.p.setXYZ(gn, x, y, gz); gemGlow.c.setXYZ(gn, .3 * b, .75 * b, b); gn++; } gems.count = gn; gems.instanceMatrix.needsUpdate = true; gemGlow.m.geometry.setDrawRange(0, gn); gemGlow.p.needsUpdate = gemGlow.c.needsUpdate = true;
  // пил
  let i = 0; for (const d of W.dust) { const dz = z(d.s); if (dz > 12 || d.got) continue; if (dz < -200 || i >= 260) break; const b = smooth((dz + 200) / 60) * (.8 + .2 * Math.sin(t * 5 + d.s)), x = X(d.x, dz), y = Y(d.y, dz); dustC.p.setXYZ(i, x, y, dz); dustC.c.setXYZ(i, b, b * .62, b * .22); dustK.p.setXYZ(i, x, y, dz); dustK.c.setXYZ(i, b, b, b * .9); i++; }
  for (const c of [dustC, dustK]) { c.m.geometry.setDrawRange(0, i); c.p.needsUpdate = c.c.needsUpdate = true; }
  SP.forEach((s, j) => { if (s.l > 0) { s.l -= dt * 1.5; s.x += s.vx * dt; s.y += s.vy * dt; s.z += (s.vz + G.v * .3) * dt; } const b = Math.max(0, s.l); col.set(s.c || 0); spark.p.setXYZ(j, s.x || 0, s.y || 0, b ? s.z : 99); spark.c.setXYZ(j, col.r * b, col.g * b, col.b * b); }); spark.p.needsUpdate = spark.c.needsUpdate = true;
  let gi = 0; for (const o of W.gate) { const gz = z(o.s); if (o.got || gz > 6) continue; if (gz < -240 || gi >= 6) break; const g = gates[gi++]; g.visible = true; g.position.set(X(o.x, gz), Y(o.y, gz), gz); g.rotation.z = t * .7; g.scale.setScalar((o.ice ? 1.22 : 1) + .04 * Math.sin(t * 4)); } while (gi < 6) gates[gi++].visible = false;
  let bi = 0; for (const o of W.bub) { const gz = z(o.s); if (o.got || gz > 6) continue; if (gz < -170 || bi >= 6) break; const g = bubs[bi++]; g.visible = true; if (g.material.map !== BT[o.t]) { g.material.map = BT[o.t]; g.material.needsUpdate = true; } g.position.set(X(o.x, gz), Y(o.y, gz) + .15 * Math.sin(t * 3 + o.s), gz); g.scale.setScalar(2.5); } while (bi < 6) bubs[bi++].visible = false;
  for (const w of waves) { w.g.visible = w.on; if (w.on) { w.g.position.set(w.x, w.y, w.z); w.g.scale.setScalar(2.5 + Math.min(2.2, -w.z * .06)); const o = clamp(1 + w.z / 110, 0, 1); w.g.children[0].material.opacity = o; w.g.children[1].material.opacity = o * .2; } }
  for (const b of bolts) { b.g.visible = b.on && !gone; if (!b.on) continue; const hit = b.t >= 1.05; b.g.position.set(b.x, b.y, 0); b.g.rotation.z = b.a; b.w.material.opacity = hit ? .6 * (1 - (b.t - 1.05) / .35) : (.45 + .5 * b.t) * (.7 + .3 * Math.sin(b.t * 30)); b.w.material.color.set(hit ? 0xa8c4ff : 0xff7a3a); b.w.scale.x = hit ? 1.5 : .8; b.l.visible = true; b.l.material.color.set(hit ? 0xf2f6ff : 0xffb07a); b.l.material.opacity = hit ? 1 : .35 + .5 * b.t; if (!hit) { const P = b.l.geometry.attributes.position; for (let k = 0; k <= b.n; k++) { P.setX(k * 2, -.05); P.setX(k * 2 + 1, .05); } P.needsUpdate = true; } if (hit) { const P = b.l.geometry.attributes.position; let q = 0; for (let k = 0; k <= b.n; k++) { q = q * .6 + rnd(-.55, .55); const w = rnd(.06, .16); P.setX(k * 2, q - w); P.setX(k * 2 + 1, q + w); } P.needsUpdate = true; } }
  st.forEach((s, j) => { s.z += G.v * dt; s.x += G.wind * 26 * dt; if (s.z > 12 || Math.abs(s.x) > 40) { const a = rnd(0, 6.283), r = rnd(5, 26); s.x = Math.cos(a) * r - G.wind * 14; s.y = Math.sin(a) * r; s.z = -rnd(60, 180) * (1 - Math.abs(G.wind) * .6); } const l = G.v * .055; sp.set([s.x, s.y, s.z, s.x - G.wind * 3.2, s.y, s.z - l], j * 6); }); sg.attributes.position.needsUpdate = true; streak.material.opacity = .16 + clamp((G.v - 24) / 26, 0, 1) * .4 + Math.abs(G.wind) * .5;
  // камера вища за кулю: куля внизу екрана, а дорога попереду відкрита
  const sh = calm ? 0 : G.shake * G.shake * .5, wide = innerWidth > innerHeight, d = wide ? 15 : 17.5, up = mode === "start" ? 1.2 : wide ? 4.4 : 5.6; cam.position.set(G.x * .66 + Math.sin(yaw) * d + rnd(-sh, sh), G.y * .62 + up + rnd(-sh, sh), Math.cos(yaw) * d); cam.rotation.set(-.085, yaw, -roll, "YXZ");
  const fv = (wide ? 52 : 64) + (calm ? 0 : clamp((G.v - 30) / 20, 0, 1) * 9); if (Math.abs(cam.fov - fv) > .05) { cam.fov = mix(cam.fov, fv, 1 - Math.exp(-dt * 3)); cam.updateProjectionMatrix(); }
  R.render(S, cam);
}
let last = 0, slow = 0, frames = 0;
function loop(now) { requestAnimationFrame(loop); const raw = (now - last) / 1000; last = now; if (paused || raw <= 0) return; if (raw < .3) { frames++; slow += raw; if (frames === 60) { if (slow / 60 > .026 && q > 1) { q = Math.max(1, q - .5); size(); } frames = slow = 0; } } let dt = Math.min(raw, .1); while (dt > 1e-4) { const h = Math.min(dt, .034); dt -= h; dt > 1e-4 ? stepQuiet(h) : step(h); } }
const realRender = R.render.bind(R); function stepQuiet(h) { R.render = () => {}; step(h); R.render = realRender; }
size(); reset(); G.s = 40; requestAnimationFrame(loop);
window.gra = { quiet: stepQuiet, get G() { return G; }, get W() { return W; }, get sv() { return sv; }, bolts, step, ZN, END, begin, flash, get mode() { return mode; }, stop() { paused = true; } };   // для перевірок
}
