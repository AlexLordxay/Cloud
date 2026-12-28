// «Політ зорі»: сцена — камера, зорі, планети, куля, каміння, пил. Звичайні скрипти зі спільними іменами; порядок — в index.html.
"use strict";
const $ = id => document.getElementById(id), T3 = THREE, rnd = (a, b) => a + Math.random() * (b - a);
const clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mix = (a, b, k) => a + (b - a) * k, smooth = x => (x = clamp(x, 0, 1), x * x * (3 - 2 * x));
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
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

const SKYK = S.children.length;      // перші діти сцени — світло й зоряне тло (для картки польоту)
// планети
const rim = (col, r) => new T3.Mesh(new T3.SphereGeometry(r * 1.045, 64, 48), new T3.ShaderMaterial({
  uniforms: { c: { value: new T3.Color(col) }, l: { value: sun.position.clone().normalize() } }, transparent: true, depthWrite: false, blending: T3.AdditiveBlending, side: T3.BackSide,
  vertexShader: "varying vec3 n,v,w;void main(){vec4 p=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);w=normalize(mat3(modelMatrix)*normal);v=normalize(-p.xyz);gl_Position=projectionMatrix*p;}",
  fragmentShader: "uniform vec3 c,l;varying vec3 n,v,w;void main(){float e=clamp(-dot(n,v),0.,1.);float a=pow(smoothstep(0.,.42,e),1.6);float d=smoothstep(-.35,.6,dot(w,l));gl_FragColor=vec4(c*a*d*1.1,1.);}" }));
const PL = Object.values(ZONES).filter(z => z.r);
for (const p of PL) { if (p.rock) continue;
  const g = p.g = new T3.Group(), t = tex((p.map || p.id) + ".jpg"), mat = p.id === "sun" || p.basic ? new T3.MeshBasicMaterial({ map: t, color: p.tint || 0xffd9a8 }) : new T3.MeshStandardMaterial({ map: t, roughness: p.id === "earth" ? .75 : 1, metalness: 0, color: p.tint || 0xffffff });
  if (["moon", "mars", "mercury", "pluto"].includes(p.id)) { mat.bumpMap = t; mat.bumpScale = p.id === "mars" ? .3 : .5; }
  p.m = new T3.Mesh(new T3.SphereGeometry(p.r, 96, 64), mat); const ax = new T3.Group(); ax.rotation.set(.25, 0, p.tilt * (p.side || 1)); ax.add(p.m); g.add(ax);
  if (p.id === "earth") { p.m.rotation.y = -(31.2 + 90) * Math.PI / 180; ax.rotation.set(48.5 * Math.PI / 180, 0, 0);      // Україна — просто перед нами
    p.cl = new T3.Mesh(new T3.SphereGeometry(p.r * 1.008, 96, 64), new T3.MeshStandardMaterial({ color: 0xffffff, alphaMap: tex("clouds.jpg", false), transparent: true, depthWrite: false, roughness: 1 })); ax.add(p.cl); }
  if (p.id === "saturn") {
    const a = p.r * 1.24, b = p.r * 2.27, rg = new T3.RingGeometry(a, b, 180, 1), P = rg.attributes.position, U = rg.attributes.uv;
    for (let i = 0; i < P.count; i++) U.setXY(i, (Math.hypot(P.getX(i), P.getY(i)) - a) / (b - a), .5);
    const r = new T3.Mesh(rg, new T3.MeshBasicMaterial({ map: tex("ring.png"), side: T3.DoubleSide, transparent: true, depthWrite: false, color: 0xd8cbb4 })); r.rotation.x = Math.PI / 2; ax.add(r); ax.rotation.x = .42;
  }
  if (p.atm) g.add(rim(p.atm, p.r));
  if (p.glow) for (const [k, o] of [[2.9, .9], [5.2, .35]]) { const h = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: p.glow, opacity: o, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); h.scale.setScalar(p.r * k); g.add(h); }
  g.position.set(p.side * (p.r + (p.id === "sun" ? 26 : 12)), p.side ? 12 : 0, 0); g.visible = false; S.add(g);
}

// куля з душею — кадри з відео «Твій політ до народження»
const orbT = tex("orb.webp"); orbT.generateMipmaps = false; orbT.minFilter = T3.LinearFilter;
const orb = new T3.Mesh(new T3.PlaneGeometry(1.9, 1.9), new T3.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { t: { value: orbT }, f: { value: 0 }, k: { value: 1 } },
  vertexShader: "varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
  fragmentShader: "uniform sampler2D t;uniform float f,k;varying vec2 u;vec4 s(float i){vec2 c=vec2(mod(i,4.),3.-floor(i/4.));return texture2D(t,(c+clamp(u,.004,.996))/4.);}void main(){vec4 a=mix(s(floor(f)),s(min(15.,floor(f)+1.)),fract(f));gl_FragColor=vec4(a.rgb*k*1.12,a.a);\n#include <encodings_fragment>\n}" })); orb.renderOrder = 5; S.add(orb);
const spr = (col, o) => { const s = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: col, opacity: o, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); S.add(s); return s; };
const halo = spr(0xff9a3c, .6);

// хвіст: нитки світла, що тягнуться слідом за рухом; TL — форма й кольори хвоста героя
const TN = 130, TS = 16, tp = new Float32Array(TN * (TS - 1) * 6), tc = new Float32Array(TN * (TS - 1) * 6), th = [], hist = Array.from({ length: TS }, () => [0, 0]);
let TL = { c: [[1, .71, .35], [1, .89, .66], [.61, .76, 1]], r: 1, len: 1, wob: .05, tw: 1, drop: 1, k: .5 };
for (let i = 0; i < TN; i++) th.push({ i, a: rnd(0, 6.283), r: Math.sqrt(rnd(.12, 1)) * .78, w: rnd(-.5, .5), l: rnd(.55, 1.15), h: rnd(0, 6.283), p: i % 7 === 0 ? 2 : i % 3 ? 0 : 1 });
const tg = new T3.BufferGeometry(); tg.setAttribute("position", new T3.BufferAttribute(tp, 3)); tg.setAttribute("color", new T3.BufferAttribute(tc, 3));
const tail = new T3.LineSegments(tg, new T3.LineBasicMaterial({ vertexColors: true, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); tail.frustumCulled = false; S.add(tail);
function drawTail(t, boost) {
  let o = 0; const len = (.55 + boost * .25) * TL.len;
  for (const h of th) {
    // двійний хвіст комети: вузький блакитний іонний і широкий пиловий, що загинається; два струмені ранця космонавта
    const ion = TL.two && h.i % 3 === 0, jet = TL.jets ? (h.i % 2 ? .23 : -.23) : 0, R0 = TL.jets ? .10 : ion ? .3 : TL.r, L0 = ion ? 1.7 : 1, C = TL.c[ion ? 2 : h.p], side = TL.two && !ion ? 1.5 : 0;
    for (let j = 0; j < TS - 1; j++) for (const e of [j, j + 1]) {
      const k = e / (TS - 1), H = hist[e], Q = tailF && TL === HR.tl ? tailF(h, k, t) : C, a = h.a + k * h.w * TL.tw + t * .25 + (TL.spin || 0) * k, r = h.r * R0 * (1 - .3 * k + (TL.flare || 0) * k) + TL.wob * Math.sin(h.h + k * 5 - t * (TL.flick || 5)) * k, b = Math.pow(1 - k, 1.7) * TL.k * (TL.solid ? smooth(k * 4.5 - TL.solid) : smooth(k * 9 + .25));
      tp[o] = H[0] + jet + r * Math.cos(a) + side * k * k; tp[o + 1] = H[1] + r * Math.sin(a) - k * k * .4 * h.l * TL.drop - (TL.jets ? .12 : 0); tp[o + 2] = -.45 + e * len * .62 * h.l * L0; const g = TL.fire ? 1 - k * .75 : 1; tc[o] = Q[0] * b; tc[o + 1] = Q[1] * b * (Q === C ? g : 1); tc[o + 2] = Q[2] * b * (Q === C ? g * g : 1); o += 3;
    }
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

