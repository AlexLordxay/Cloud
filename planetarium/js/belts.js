// The belts of small bodies, drawn from how the real ones are built (no files: the orbits are made up at start-up and
// each point flies its own Kepler orbit on the graphics card, so inner asteroids overtake outer ones).
//   Main belt   2.1–3.3 AU, densest at 2.2–3.0, gaps at the 3:1, 5:2, 7:3 resonances with Jupiter (in the orbits' sizes;
//               with their eccentricities the gaps blur in a snapshot, as in the real sky), Hungarias at 1.8–2.0 AU.
//   Hildas      3:2 with Jupiter (3.97 AU): together they make a slowly turning triangle with corners at L4, L5 and
//               opposite Jupiter.
//   Trojans     Jupiter's orbit, 60° ahead (L4, more of them) and behind (L5).
//   Kuiper belt the cold classical "kernel" at 42–47 AU (thin, red), the hot classicals (tilted), plutinos in 3:2 with
//               Neptune at 39.4 AU (their perihelia keep away from Neptune, like Pluto's), and a sparse scattered disk.
// Colours by type: S (tan stone, mostly inner), C (dark carbon, mostly outer), M (metal), D (dark red, Trojans/Hildas),
// red ice (cold Kuiper belt). Sizes follow a steep power law: many specks, a few bigger rocks; the points grow as the
// camera comes close, so flying through the belt shows single rocks, and from afar it is a soft haze.
// Positions: ecliptic J2000 as in orbits.js (scene x = X, y = Z, z = −Y), distances through sceneDist (a lookup here).
"use strict";

const BELT_LUT_N = 64, BELT_LUT_A = Math.log(1.4), BELT_LUT_B = Math.log(140);
const beltLUT = Array.from({ length: BELT_LUT_N }, (_, i) => sceneDist(Math.exp(BELT_LUT_A + (BELT_LUT_B - BELT_LUT_A) * i / (BELT_LUT_N - 1))));
// Mean longitudes (deg) and motions (deg/day) of Jupiter and Neptune at J2000 (JPL approximate elements).
const JUP_L0 = 34.39644, JUP_N = 3034.74612775 / 36525, NEP_L0 = 304.88003, NEP_N = 218.46515314 / 36525;

function makeBelt(spec) {
  let seed = spec.seed;
  const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const gauss = () => Math.sqrt(-2 * Math.log(rnd() + 1e-12)) * Math.cos(TAU * rnd());
  const rayleigh = s => s * Math.sqrt(-2 * Math.log(rnd() + 1e-12));
  const items = [];
  for (const grp of spec.groups) for (let k = 0; k < grp.n; k++) items.push(grp.make({ rnd, gauss, rayleigh }));
  const n = items.length;
  const orb = new Float32Array(n * 3), ang = new Float32Array(n * 3), mot = new Float32Array(n * 2), col = new Float32Array(n * 3);
  items.forEach((o, i) => {
    orb.set([o.a, Math.min(o.e, 0.9), o.i * DEG], i * 3);
    ang.set([o.node * DEG, o.peri * DEG, o.L0 * DEG], i * 3);
    mot.set([(o.n ?? 0.9856076686 / Math.pow(o.a, 1.5)) * DEG, o.size], i * 2);
    col.set(o.c, i * 3);
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(n * 3), 3));   // unused: the shader places the points
  g.setAttribute("aOrb", new THREE.BufferAttribute(orb, 3));
  g.setAttribute("aAng", new THREE.BufferAttribute(ang, 3));
  g.setAttribute("aMot", new THREE.BufferAttribute(mot, 2));
  g.setAttribute("aCol", new THREE.BufferAttribute(col, 3));
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), spec.radius);
  const m = new THREE.ShaderMaterial({
    uniforms: { uDays: { value: 0 }, uLut: { value: beltLUT }, uPx: { value: 1 }, uRef: { value: spec.ref }, uOp: { value: 1 }, uGain: { value: spec.gain } },
    vertexShader: `
      attribute vec3 aOrb; attribute vec3 aAng; attribute vec2 aMot; attribute vec3 aCol;
      uniform float uDays; uniform float uLut[${BELT_LUT_N}]; uniform float uPx; uniform float uRef; uniform float uGain;
      varying vec3 vCol; varying float vA;
      float lut(float r) {
        float u = clamp((log(r) - ${BELT_LUT_A.toFixed(6)}) / ${(BELT_LUT_B - BELT_LUT_A).toFixed(6)}, 0.0, 1.0) * ${(BELT_LUT_N - 1).toFixed(1)};
        int i = int(min(floor(u), ${(BELT_LUT_N - 2).toFixed(1)}));
        return mix(uLut[i], uLut[i + 1], u - float(i));
      }
      void main() {
        float a = aOrb.x, e = aOrb.y, inc = aOrb.z, node = aAng.x, peri = aAng.y;
        float M = mod(aAng.z + aMot.x * uDays - peri, 6.2831853);
        float E = M + e * sin(M);
        for (int k = 0; k < 4; k++) E = E - (E - e * sin(E) - M) / (1.0 - e * cos(E));
        float xp = a * (cos(E) - e), yp = a * sqrt(1.0 - e * e) * sin(E);
        float w = peri - node, cw = cos(w), sw = sin(w), cn = cos(node), sn = sin(node), ci = cos(inc), si = sin(inc);
        float x1 = xp * cw - yp * sw, y1 = xp * sw + yp * cw;
        vec3 ecl = vec3(x1 * cn - y1 * ci * sn, x1 * sn + y1 * ci * cn, y1 * si);
        float r = length(ecl);
        vec3 p = vec3(ecl.x, ecl.z, -ecl.y) * (lut(r) / r);
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * mv;
        float near = clamp(uRef / max(-mv.z, 0.001), 0.6, 4.0);
        float px = aMot.y * uPx * near;
        // a point smaller than ~1.6 px would flicker as it crosses pixels: keep it that size and dim it instead
        vA = uGain * clamp(px / (1.6 * uPx), 0.45, 1.0);
        gl_PointSize = max(px, 1.6 * uPx);
        vCol = aCol;
      }`,
    fragmentShader: `
      uniform float uOp; varying vec3 vCol; varying float vA;
      void main() {
        float d = length(gl_PointCoord - 0.5) * 2.0;
        if (d >= 1.0) discard;
        float f = smoothstep(0.5, 0.05, d) + 0.12 * (1.0 - d) * (1.0 - d) * (1.0 - d);   // a sharp core, a faint halo; added up, dense parts glow
        gl_FragColor = vec4(vCol * f * vA * uOp, 1.0);
      }`,
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  });
  const p = new THREE.Points(g, m);
  p.frustumCulled = false;
  scene.add(p);
  return p;
}

// colours (linear-ish, as the eye sees sunlit rock at this distance)
const BCOL = {
  S: [0.86, 0.74, 0.6], C: [0.52, 0.52, 0.53], M: [0.78, 0.79, 0.82], D: [0.82, 0.63, 0.52],
  redIce: [0.92, 0.62, 0.48], greyIce: [0.74, 0.72, 0.72], blueIce: [0.66, 0.74, 0.86],
};
const shade = (c, k) => c.map(v => v * k);
const speck = rnd => 1.0 + 2.6 * Math.pow(rnd(), 8);   // px at the reference distance: mostly specks, a few rocks
// the main belt's spread of orbit sizes: a hump from 2.1 to 3.3 AU, notched at the Kirkwood gaps
function mainBeltA(rnd) {
  for (;;) {
    const a = 2.1 + 1.2 * rnd();
    let w = Math.exp(-(((a - 2.62) / 0.42) ** 2)) + 0.35 * Math.exp(-(((a - 3.1) / 0.12) ** 2));
    for (const [g, h] of [[2.502, 0.022], [2.825, 0.016], [2.958, 0.009], [3.276, 0.03]]) w *= 1 - 0.95 * Math.exp(-(((a - g) / h) ** 2));
    if (a > 3.27) w *= 0.15;
    if (rnd() < w) return a;
  }
}
function rockColour(a, rnd) {
  const t = Math.min(1, Math.max(0, (a - 2.2) / 1.0)), u = rnd();      // S dominate inside, C outside
  const c = u < 0.06 ? BCOL.M : u < 0.06 + 0.7 * (1 - t) + 0.15 * t ? BCOL.S : BCOL.C;
  return shade(c, 0.75 + 0.35 * rnd());
}

const asteroidBelt = makeBelt({
  seed: 20261213, radius: 90, ref: 420, gain: 0.8,
  groups: [
    { n: 14000, make: ({ rnd, rayleigh }) => {
      const a = mainBeltA(rnd);
      let e = Math.min(0.32, rayleigh(0.11));
      if (a * (1 - e) < 1.75) e = 1 - 1.75 / a;                                 // Mars clears what comes closer
      return { a, e, i: Math.min(30, rayleigh(6.5)), node: 360 * rnd(), peri: 360 * rnd(), L0: 360 * rnd(), size: speck(rnd), c: rockColour(a, rnd) };
    } },
    { n: 280, make: ({ rnd, rayleigh }) => {                                   // Hungarias: inside the belt, steeply tilted
      const a = 1.8 + 0.2 * rnd();
      return { a, e: rayleigh(0.06), i: 16 + 18 * rnd(), node: 360 * rnd(), peri: 360 * rnd(), L0: 360 * rnd(), size: speck(rnd), c: shade(BCOL.S, 0.9 + 0.3 * rnd()) };
    } },
    { n: 1200, make: ({ rnd, rayleigh, gauss }) => {                           // Hildas: 3:2 with Jupiter, ϖ = 3λJ − 2λ
      const L0 = 360 * rnd();
      return { a: 3.97, n: JUP_N * 1.5, e: 0.12 + 0.14 * rnd(), i: Math.min(25, rayleigh(7)), node: 360 * rnd(),
        peri: 3 * JUP_L0 - 2 * L0 + gauss() * 12, L0, size: speck(rnd), c: shade(BCOL.D, 0.8 + 0.4 * rnd()) };
    } },
    { n: 3600, make: ({ rnd, rayleigh, gauss }) => {                           // Trojans: Jupiter's orbit, ±60°
      const lead = rnd() < 0.62, L0 = JUP_L0 + (lead ? 60 : -60) + gauss() * 13;
      return { a: 5.2026 + gauss() * 0.06, n: JUP_N, e: Math.min(0.2, rayleigh(0.06)), i: Math.min(35, rayleigh(11)), node: 360 * rnd(),
        peri: 360 * rnd(), L0, size: speck(rnd), c: shade(BCOL.D, 0.75 + 0.4 * rnd()) };
    } },
  ],
});
// mean motions: the shader takes the elements' own unless given (n); the Hildas' and Trojans' are tied to Jupiter's
const kuiperBelt = makeBelt({
  seed: 1992, radius: 260, ref: 700, gain: 1.7,
  groups: [
    { n: 4000, make: ({ rnd, rayleigh }) => {                                  // cold classicals: the kernel near 44 AU
      const a = rnd() < 0.45 ? 43.6 + rayleigh(0.35) * (rnd() < 0.5 ? 1 : -1) : 42.4 + 5.3 * rnd();
      return { a, e: rayleigh(0.035), i: rayleigh(2.2), node: 360 * rnd(), peri: 360 * rnd(), L0: 360 * rnd(), size: speck(rnd), c: shade(BCOL.redIce, 0.7 + 0.4 * rnd()) };
    } },
    { n: 2800, make: ({ rnd, rayleigh }) => {                                  // hot classicals: tilted, greyer
      const a = 40.5 + 7 * rnd();
      return { a, e: Math.min(0.24, rayleigh(0.08)), i: Math.min(40, rayleigh(13)), node: 360 * rnd(), peri: 360 * rnd(), L0: 360 * rnd(),
        size: speck(rnd), c: shade(rnd() < 0.3 ? BCOL.blueIce : BCOL.greyIce, 0.7 + 0.4 * rnd()) };
    } },
    { n: 2000, make: ({ rnd, rayleigh, gauss }) => {                           // plutinos: 3:2 with Neptune, ϖ = 3λ − 2λN − 180°
      const L0 = 360 * rnd();
      return { a: 39.45, n: NEP_N * 2 / 3, e: 0.1 + 0.18 * rnd(), i: Math.min(30, rayleigh(10)), node: 360 * rnd(),
        peri: 3 * L0 - 2 * NEP_L0 - 180 + gauss() * 25, L0, size: speck(rnd), c: shade(rnd() < 0.5 ? BCOL.greyIce : BCOL.redIce, 0.7 + 0.4 * rnd()) };
    } },
    { n: 1200, make: ({ rnd, rayleigh }) => {                                  // scattered disk: far, stretched, tilted
      const q = 32 + 8 * rnd(), a = 50 + 60 * Math.pow(rnd(), 1.5);
      return { a, e: 1 - q / a, i: Math.min(45, rayleigh(15)), node: 360 * rnd(), peri: 360 * rnd(), L0: 360 * rnd(), size: speck(rnd), c: shade(BCOL.greyIce, 0.6 + 0.4 * rnd()) };
    } },
  ],
});
function updateBelts(jd) {
  for (const b of [asteroidBelt, kuiperBelt]) {
    const u = b.material.uniforms;
    u.uDays.value = jd - J2000;
    u.uPx.value = renderer.getPixelRatio();
    u.uOp.value = b.material.opacity;
  }
}

/* ---------- The belts as places: a label in the overview, a tap flies there and opens their card ---------- */
// Sources: NASA Solar System Exploration (asteroids, Kuiper belt), Pitjeva & Pitjev 2018 (belt mass), MPC.
const BELT_INFO = {
  "asteroid-belt": {
    name: T("Пояс астероїдів"), kind: T("Область · між Марсом і Юпітером"), r: 2.7, cam: [0, 62, 88],
    stats: [[T("Де"), T("2,1–3,3 а. о."), T("між Марсом і Юпітером")], [T("Відомих астероїдів"), T("понад 1,3 млн")],
      [T("Загальна маса"), T("≈ 3 % маси Місяця"), T("майже 40 % — сама Церера")], [T("Між сусідами"), T("≈ 1 млн км"), T("апарати пролітають без пригод")]],
    desc: T("Кам'яні й металеві брили, які так і не злиплися в планету: заважав Юпітер. Його тяжіння вичистило «люки Кірквуда» — орбіти, на яких астероїд кружляв би в ритмі з Юпітером. Ближче до Сонця більше світлих кам'янистих астероїдів, далі — темних вуглистих. За поясом — трикутник групи Гільди і дві хмари Троянців на орбіті Юпітера, на 60° попереду й позаду нього; до Троянців летить зонд NASA Lucy. Цятки в моделі умовні, а будова поясу — як у справжнього."),
    fact: T("Якби зліпити всі астероїди поясу в одну кулю, вона мала б лише близько 1 300 км у поперечнику — менше за Плутон."),
  },
  "kuiper-belt": {
    name: T("Пояс Койпера"), kind: T("Область · за орбітою Нептуна"), r: 44, cam: [0, 210, 300],
    stats: [[T("Де"), T("≈ 30–50 а. о."), T("найщільніше — 42–47 а. о.")], [T("Тіл понад 100 км"), T("≈ 100 тис."), T("оцінка")],
      [T("Найбільші"), T("Плутон, Ерида, Хаумеа, Макемаке")], [T("Перше тіло після Плутона"), T("1992"), T("Девід Джуїтт і Джейн Лу")]],
    desc: T("Крижаний пояс за Нептуном — залишки будівельного матеріалу Сонячної системи. Щільне «ядро» на 42–47 а. о. — тіла на майже колових орбітах, червонуваті від опроміненого льоду. Плутон і тисячі «плутино» обертаються в ритмі 2:3 з Нептуном, тож ніколи до нього не наближаються. Далі тягнеться розсіяний диск із витягнутими орбітами — звідти походять комети на кшталт 67P. Цятки в моделі умовні, а будова поясу — як у справжнього."),
    fact: T("1 січня 2019 року зонд New Horizons пролетів повз Аррокот — найдальше тіло, яке люди бачили зблизька: за 6,6 млрд км від Землі."),
  },
};
const beltTags = {};
function setupBeltTags() {
  for (const [id, info] of Object.entries(BELT_INFO)) {
    const tag = document.createElement("button");
    tag.className = "tag belt"; tag.type = "button"; tag.textContent = info.name; tag.tabIndex = -1; tag.hidden = true;
    tag.addEventListener("click", () => showBelt(id));
    tagsEl.appendChild(tag);
    beltTags[id] = { tag, tr: "", R: sceneDist(info.r) };
  }
}
// In the overview only: each label sits on its belt, a little to the side of the point nearest the camera.
const beltTmp = new THREE.Vector3();
function placeBeltTags(show, w, h) {
  const az = Math.atan2(camera.position.z, camera.position.x) + 0.75;
  for (const t of Object.values(beltTags)) {
    let vis = false;
    if (show) {
      beltTmp.set(Math.cos(az) * t.R, 1.5, Math.sin(az) * t.R).project(camera);
      vis = beltTmp.z < 1 && Math.abs(beltTmp.x) < 0.95 && Math.abs(beltTmp.y) < 0.95;
      if (vis) {
        const tr = `translate(${Math.round((beltTmp.x * 0.5 + 0.5) * w)}px, ${Math.round((-beltTmp.y * 0.5 + 0.5) * h)}px) translate(-50%, -50%)`;
        if (tr !== t.tr) { t.tag.style.transform = tr; t.tr = tr; }
      }
    }
    if (t.tag.hidden !== !vis) t.tag.hidden = !vis;
  }
}
function showBelt(id) {
  const info = BELT_INFO[id];
  if (!info) return;
  state.mode = "overview"; state.index = -1;
  const k = Math.max(1, 1.5 / (innerWidth / innerHeight));
  startFlight(() => ORIGIN, new THREE.Vector3(info.cam[0] * k, info.cam[1] * k, info.cam[2] * k), 2000, null);
  renderInfo(null);
  $("kind").textContent = info.kind;
  $("name").textContent = info.name;
  $("stats").innerHTML = info.stats.map(r => `<div><dt>${r[0]}</dt><dd>${r[1]}${r[2] ? `<small>${r[2]}</small>` : ""}</dd></div>`).join("");
  $("desc").textContent = info.desc;
  $("fact").textContent = info.fact;
  setActive(null);
  setLinkHash(id);
  setInfoOpen(true, false);
}
