// «Політ зорі» — гра Небозводу: траса, правила, екрани, крок гри.
// Гравець стоїть у z = 0, світ їде назустріч: предмет із координатою s видно в точці z = s0 - s (s0 — скільки пройдено).
"use strict";

/* ---------- збереження в браузері гравця ---------- */
let sv = { bank: 0, best: 0, up: {}, skin: "soul", own: ["soul"], done: [], told: 0, lv: 1, facts: [], route: "far", homes: 0 }; try { sv = Object.assign(sv, JSON.parse(localStorage.getItem("gra2") || "{}")); } catch {}
{ const old = { gold: "soul", ice: "comet", rose: "meteor", aurora: "pulsar" }; sv.own = [...new Set(["soul", ...sv.own.map(i => old[i] || i)])]; sv.skin = old[sv.skin] || sv.skin; if (!SKINS.some(s => s.id === sv.skin)) sv.skin = "soul"; if (sv.lv > 1) sv.homes = Math.max(1, sv.homes); if (!ROUTES[sv.route]) sv.route = "far"; }      // кольори хвоста з версії 2 стали героями
const save = () => { try { localStorage.setItem("gra2", JSON.stringify(sv)); } catch {} }, lvl = id => sv.up[id] || 0, perk = id => sv.skin === id;

/* ---------- траса ---------- */
let W, G, ZS, END; const pick = a => a[Math.random() * a.length | 0], mixed = a => a.map(v => [Math.random(), v]).sort((p, q) => p[0] - q[0]).map(v => v[1]);
const GAP = { neptune: 15, uranus: 13, saturn: 0, jupiter: 15, belt: 10, mars: 11, moon: 26, earth: 9, sun: 24, mercury: 12, venus: 15, comet: 12 };
function track() {
  const dust = [], rock = [], gate = [], gem = [], bub = [], hole = [], worm = [], col = [], loop = [], cloudy = [], ph = rnd(0, 9);
  const path = s => [Math.sin(s * .021 + ph) * 3.2 + Math.sin(s * .047 + ph * 2) * 1.2, Math.cos(s * .019 + ph * 1.7) * 2.7 + Math.sin(s * .041) * 1.2];
  const run = (s, n, st = 4.6) => { for (let i = 0; i < n; i++) { const p = path(s + i * st); dust.push({ s: s + i * st, x: p[0], y: p[1] }); } return s + n * st; }, ax = () => new T3.Vector3(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)).normalize();
  const stone = (s, r, o = {}) => { const p = path(s); let x, y, j = 0; do { x = rnd(-FX - .6, FX + .6); y = rnd(-FY - .4, FY + .4); } while (Math.hypot(x - p[0], y - p[1]) < r + 1.7 && ++j < 30); if (j < 30) rock.push(Object.assign({ s, x, y, r, k: Math.random() * RK | 0, ax: ax(), w: rnd(-1.2, 1.2), vx: 0, vy: 0 }, o)); };
  // чорні діри й кротовини: що вищий рівень, то більше; місця щоразу інші
  const spots = mixed(ROUTES[sv.route].holes), bhs = sv.lv >= 3 && Math.random() < .5 ? 2 : 1, kind = {}; spots.forEach((z, i) => kind[z] = i < bhs ? "bh" : i === bhs || sv.lv >= 3 ? "wh" : "");
  ZS.forEach((z, i) => {
    const a = z.a, b = Math.min(END - 30, a + LEG), hard = i / 7, id = z.id;
    if (id !== "moon") for (let s = a + 6; s < b - 30;) s = run(s, id === "mars" ? 14 : 7 + (Math.random() * 5 | 0)) + (id === "mars" ? 5 : rnd(12, 26));
    if (GAP[id]) for (let s = a + (i ? 12 : 60); s < b - 16; s += GAP[id] * rnd(.6, 1.4) / (1 + .1 * Math.min(8, sv.lv - 1))) { const r = rnd(.65, 1.2) * (Math.random() < .12 ? 1.6 : 1), side = Math.random() < .25 + hard * .35; stone(s, id === "earth" ? rnd(.8, 1.1) : r, { sat: id === "earth" && Math.random() < .7, ice: id === "comet", vx: side ? rnd(-1, 1) * .16 : 0, vy: side ? rnd(-1, 1) * .1 : 0 }); }
    if (id === "uranus") for (let j = 0; j < 14; j++) gem.push({ s: a + 40 + j * 26 + rnd(-6, 6), x: rnd(-4.4, 4.4), y: rnd(-3.6, 3.6), v: rnd(.05, .13) });
    if (id === "saturn") for (let s = a + 60; s < b - 30; s += 74) { const p = path(s), hx = clamp(p[0], -3.9, 3.9), hy = clamp(p[1], -3.2, 3.2); gate.push({ s, x: hx, y: hy, ice: true }); for (let x = -7; x <= 7; x += 2) for (let y = -6; y <= 6.01; y += 2) { const u = x + rnd(-.35, .35) + (y % 4 ? .9 : 0), v = y + rnd(-.35, .35); if (Math.hypot(u - hx, v - hy) > 3.15) rock.push({ s: s + rnd(-1.5, 1.5), x: u, y: v, r: rnd(.85, 1.2), k: Math.random() * RK | 0, ice: true, ax: ax(), w: rnd(-.6, .6), vx: 0, vy: 0 }); } }
    if (id === "belt") for (let s = a + 30; s < b - 40; s += 42) { const p = path(s + 8); bub.push({ s: s + 8, x: p[0], y: p[1], t: "bolt" }); }
    if (id === "moon") for (let j = 0; j < 10; j++) { const s = a + 40 + j * 37, p = path(s); gate.push({ s, x: p[0], y: p[1], moon: true }); run(s + 7, 5, 5); }
    if (id === "mars") for (const u of [.24, .42, .66, .8]) col.push({ s: a + LEG * u, x: rnd(-3, 3), w: rnd(.5, .9), h: rnd(0, 6), k: "devil" });
    if (id === "comet") for (let j = 0; j < 11; j++) col.push({ s: a + 50 + j * 33, x: j % 2 ? rnd(-4, 4) : path(a + 50 + j * 33)[0], h: rnd(0, 2), k: "jet" });
    if (id === "sun") for (let j = 0; j < 7; j++) { const s = a + 62 + j * 50, p = path(s); loop.push({ s, x: clamp(p[0], -3, 3), y: clamp(p[1], -2.4, 2.4), r: rnd(2.5, 3.3), h: rnd(0, 6), m: rnd(.3, 1) }); }
    if (id === "venus") for (let s = a + 36; s < b - 24; s += 27) { const p = path(s); let x, y, j = 0; do { x = rnd(-4, 4); y = rnd(-3.6, 3.6); } while (Math.hypot(x - p[0], y - p[1]) < 3.1 && ++j < 20); cloudy.push({ s, x, y, r: rnd(1.7, 2.5) }); }
    else if (["neptune", "uranus", "jupiter", "mars", "earth", "mercury", "comet"].includes(id) && z.i < ZS.length - 1) { const s = a + LEG * .74, p = path(s); gate.push({ s, x: p[0], y: p[1] }); }
    if (id !== "moon") for (const s of [a + LEG * rnd(.28, .36), a + LEG * rnd(.62, .7)]) { const p = path(s); let t = pick(["magnet", "shield", "star", "bolt"]); if (id === "belt") t = "shield"; bub.push({ s, x: clamp(p[0] + pick([-1, 1]) * 2.4, -4.6, 4.6), y: clamp(p[1] + rnd(-1.5, 1.5), -4, 4), t }); }
    if (kind[id]) { const s = a + LEG * .52, p = path(s), side = p[0] > 0 ? -1 : 1; if (kind[id] === "bh") { hole.push({ s, x: clamp(p[0] + side * 3.3, -3.6, 3.6), y: clamp(p[1] * .5, -2, 2) }); } else worm.push({ s, x: clamp(p[0] + side * 3, -3.8, 3.8), y: clamp(p[1] * .6, -2.4, 2.4) }); }
  });
  // біля чорної діри пил кружляє кільцем — там, де найкращий розгін
  for (const h of hole) for (let i = 0; i < 12; i++) dust.push({ s: h.s - 9 + i * 1.5, x: h.x + 2.9 * Math.cos(i * .52), y: h.y + 2.9 * Math.sin(i * .52) });
  for (let s = 60; s < END; s += rnd(11, 24)) { const a = rnd(0, 6.283), d = rnd(27, 46); rock.push({ s, x: Math.cos(a) * d, y: Math.sin(a) * d, r: rnd(.5, 1.9), k: Math.random() * RK | 0, far: true, ax: ax(), w: rnd(-.7, .7), vx: 0, vy: 0 }); }
  for (const l of [dust, rock, gate, gem, bub, hole, worm, col, loop, cloudy]) l.sort((p, q) => p.s - q.s);
  const big = hole.concat(worm), clear = o => !big.some(h => Math.abs(h.s - o.s) < 24);
  const free = rock.filter(r => r.far || r.ice && !col.length || clear(r) && !gate.concat(bub).some(g => Math.abs(g.s - r.s) < 7 && Math.hypot(g.x - r.x, g.y - r.y) < r.r + 2.6));
  W = { dust, rock: free, gate, gem, bub: bub.filter(clear), hole, worm, col: col.filter(clear), loop, cloud: cloudy.filter(clear), tdust: [], path };
}
function reset() {
  const ids = ROUTES[sv.route].z; ZS = ids.map((id, i) => Object.assign(Object.create(ZONES[id]), { i, a: 90 + i * LEG })); END = 90 + ids.length * LEG - 40;
  for (const p of PL) p.s = null; ZS.forEach(z => { const p = ZONES[z.id]; p.s = z.a + (z.id === "sun" ? 120 : z.i ? LEG * .5 : 110); }); ZONES.earth.s = END + 62;
  track(); const max = 100 + lvl("light") * 25;
  G = { route: sv.route, lv: sv.lv, s: 0, x: 0, y: 0, tx: 0, ty: 0, v: 24, boost: 0, max, light: max, dust: 0, hits: 0, t: 0, inv: 0, shake: 0, zone: -1, pulse: 0, chain: 0, chainT: 0, mul: 1, maxMul: 1, ch: 1, chP: 0, need: 12 - lvl("flash") * 1.6, broken: 0, near: 0, gems: 0, moonRings: 0, loops: 0, boss: 0, win: false, mag: 0, star: 0, shield: lvl("shield") || perk("astro") ? 1 : 0, half: false,
    boltT: 1.5, wind: 0, fog: 0, fogC: 0, shots: [], B: null, cold: 0, temp: 0, term: 0, press: 0, slow: 0, tun: 0, ts: 0, mirror: 0, spin: 0, worms: 0, slings: 0, fell: false, autoT: 9, eatT: 10, last: "", mus: 0 };
  for (const h of hist) h[0] = h[1] = 0; SP.forEach(s => s.l = 0); waves.forEach(w => w.on = false); bolts.forEach(b => b.on = false); boss.visible = false; setHero(sv.skin); dots();
}

/* ---------- керування ---------- */
const keys = {}, ptr = { id: null }; let mode = "start", paused = false; const flip = () => G.mirror > 0 ? -1 : 1;
$("c").addEventListener("pointerdown", e => { if (e.pointerType === "mouse") { if (mode === "fly") flash(); return; } if (ptr.id !== null) return; ptr.id = e.pointerId; ptr.x = e.clientX; ptr.y = e.clientY; try { $("c").setPointerCapture(e.pointerId); } catch {} });
$("c").addEventListener("pointermove", e => {
  if (mode !== "fly") return; const u = 21 / innerHeight, f = flip();
  if (e.pointerType === "mouse") { G.tx = (e.clientX - innerWidth / 2) * u * f; G.ty = -(e.clientY - innerHeight * .6) * u; }
  else if (ptr.id === e.pointerId) { G.tx += (e.clientX - ptr.x) * u * 1.15 * f; G.ty -= (e.clientY - ptr.y) * u * 1.15; ptr.x = e.clientX; ptr.y = e.clientY; }
  bound();
});
function bound() { const w = FX - G.press * 2, h = FY - G.press * 1.5; G.tx = clamp(G.tx, -w, w); G.ty = clamp(G.ty, -h, h); }
for (const n of ["pointerup", "pointercancel"]) addEventListener(n, e => { if (e.pointerId === ptr.id) ptr.id = null; });
$("fl").addEventListener("pointerdown", e => { e.preventDefault(); flash(); });
const KEY = { ArrowLeft: "l", KeyA: "l", ArrowRight: "r", KeyD: "r", ArrowUp: "u", KeyW: "u", ArrowDown: "d", KeyS: "d" };
addEventListener("keydown", e => { if (KEY[e.code]) { keys[KEY[e.code]] = 1; if (mode === "fly") e.preventDefault(); } if (e.code === "Space" && mode === "fly") { e.preventDefault(); if (!e.repeat) flash(); } }); addEventListener("keyup", e => { if (KEY[e.code]) keys[KEY[e.code]] = 0; });
document.addEventListener("visibilitychange", () => { paused = document.hidden; SND.pause(paused); });
$("mute").onclick = () => { SND.start(); SND.mute(!SND.muted); $("mute").classList.toggle("off", SND.muted); }; $("mute").classList.toggle("off", SND.muted);
document.addEventListener("click", e => { if (e.target.closest("button") && e.target.closest("button").id !== "fl") { SND.start(); SND.play("click"); } });

/* ---------- екрани ---------- */
function dots() { $("route").querySelectorAll("i").forEach(i => i.remove()); ZS.forEach(z => { const i = document.createElement("i"); i.style.left = Math.min(100, z.a / END * 100) + "%"; $("route").insertBefore(i, $("me")); z.dot = i; }); }
let cardT; function card(n, a, f) { const c = $("card"); c.children[0].textContent = n; c.children[1].textContent = a; c.children[2].textContent = f; c.classList.add("on"); clearTimeout(cardT); cardT = setTimeout(() => c.classList.remove("on"), 4400); }
const pops = Array.from({ length: 7 }, () => { const e = document.createElement("div"); e.className = "pop"; $("hud").append(e); return e; }); let popi = 0; const PV = new T3.Vector3();
function pop(txt, x = G.x, y = G.y + 1.6, big) { const e = big ? pops[6] : pops[popi++ % 6]; PV.set(x, y, 0).project(cam); e.textContent = txt; e.className = "pop"; e.style.left = clamp((PV.x + 1) * 50, 14, 86) + "%"; e.style.top = clamp((1 - PV.y) * 50, 24, 88) + "%"; void e.offsetWidth; e.className = "pop go" + (big ? " big" : ""); }
const TX = {}, put = (id, v) => { if (TX[id] !== v) { TX[id] = v; $(id).textContent = v; } }, css = (id, k, v) => { const n = id + k; if (TX[n] !== v) { TX[n] = v; $(id).style.setProperty(k, v); } };
{ // іній по краях екрана: гілочки кристалів
  const c = document.createElement("canvas"); c.width = 360; c.height = 640; const g = c.getContext("2d"), br = (x, y, a, l, w) => { if (l < 3) return; const x2 = x + Math.cos(a) * l, y2 = y + Math.sin(a) * l; g.lineWidth = w; g.strokeStyle = `rgba(226,242,255,${rnd(.35, .85)})`; g.beginPath(); g.moveTo(x, y); g.lineTo(x2, y2); g.stroke(); for (let i = 1; i < 5; i++) for (const q of [-1.05, 1.05]) br(x + (x2 - x) * i / 5, y + (y2 - y) * i / 5, a + q, l * .36 * (1 - i / 7), w * .6); };
  for (let i = 0; i < 74; i++) { const t = i / 74 * 4, u = t % 1, s = t | 0, [x, y, a] = s === 0 ? [u * 360, 0, 1.57] : s === 1 ? [360, u * 640, 3.14] : s === 2 ? [u * 360, 640, -1.57] : [0, u * 640, 0]; br(x, y, a + rnd(-.6, .6), rnd(28, 88), 1.6); }
  $("frost").style.backgroundImage = `url(${c.toDataURL()})`; }
function hud() {
  const k = clamp(G.s / END, 0, 1) * 100 + "%"; $("done").style.width = $("me").style.left = k; $("bar").firstElementChild.style.width = clamp(G.light / G.max * 100, 0, 100) + "%"; $("bar").classList.toggle("low", G.light < G.max * .3);
  put("dust", "✦ " + G.dust); put("mul", G.mul > 1 ? "×" + G.mul * (G.mirror > 0 ? 2 : 1) : ""); put("cn", String(G.ch)); $("fl").classList.toggle("rdy", G.ch > 0); css("fl", "--p", G.ch >= 3 ? 1 : (G.chP / G.need).toFixed(2));
  css("boss", "display", G.B && G.boss === 1 ? "block" : "none"); if (G.B) $("boss").firstElementChild.style.width = G.B.hp / 5 * 100 + "%";
  const id = G.zone >= 0 && !G.tun ? ZS[G.zone].id : "", th = id === "mercury", ic = id === "uranus" || id === "comet"; css("gauge", "display", th || ic ? "block" : "none"); if (th) { css("gauge", "--v", ((G.temp + 1) * 50).toFixed(0) + "%"); put("deg", `${Math.round(125 + G.temp * 305)} °C`.replace("-", "−")); } if (ic) { css("gauge", "--v", ((1 - G.cold) * 50).toFixed(0) + "%"); put("deg", G.cold > .75 ? "Замерзаєш!" : "Мороз"); }
  css("frost", "opacity", (Math.max(G.cold, th ? clamp(-G.temp * 1.4 - .4, 0, 1) : 0)).toFixed(2)); css("heat", "opacity", (th ? clamp(G.temp * 1.4 - .4, 0, 1) : id === "sun" ? .3 : 0).toFixed(2)); css("tint", "opacity", (G.slow > 0 ? .8 : G.press * .85).toFixed(2)); css("tint", "--c", G.slow > 0 ? "8,2,20" : "70,48,6");
}
const show = id => { for (const e of ["start", "end", "shop"]) $(e).classList.toggle("on", e === id); $("mute").style.display = id === "shop" ? "none" : ""; }, calmFx = () => { for (const i of ["frost", "heat", "tint"]) css(i, "opacity", "0"); css("gauge", "display", "none"); css("boss", "display", "none"); };
function begin() { SND.start(); reset(); mode = "fly"; show(""); $("hud").classList.add("on"); $("fl").classList.add("on"); $("card").classList.remove("on"); $("flash").style.cssText = ""; hud(); setTimeout(() => { if (mode === "fly" && G.zone < 1) pop(sv.told ? "Летимо!" : "Збирай пил", 0, 2.6, true); }, 300); }
const mmss = t => Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0"); let shareText = "", back = "start";
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x !== undefined) e.textContent = x; return e; };
function home() {
  const l = GOAL.filter(g => !sv.done.includes(g.id)).slice(0, 2); $("goals").replaceChildren(...l.map(g => { const e = el("li", "", g.n); e.append(el("b", "", "+" + g.w + " ✦")); return e; })); $("goals").style.display = l.length ? "" : "none"; $("bank0").textContent = "✦ " + sv.bank;
  $("ways").replaceChildren(...Object.keys(ROUTES).map(k => { const open = k === "far" || sv.homes > 0, b = el("button", sv.route === k ? "cur" : "", ROUTES[k].n + (open ? "" : " 🔒")); b.disabled = !open; b.setAttribute("aria-pressed", sv.route === k); b.onclick = () => { sv.route = k; save(); reset(); G.s = 40; home(); }; return b; }));
  $("lede").textContent = sv.homes ? `Рівень ${sv.lv}. Проведи світло від ${ROUTES[sv.route].from} до Землі.` : "Проведи світло від Нептуна до Землі. Веди пальцем по екрану і тисни «Спалах», щоб розбивати каміння. На комп'ютері: мишка й клік.";
}
function fact() { const seen = sv.facts, z = G.last || (G.zone >= 0 ? ZS[G.zone].id : ""), rest = FACTS.filter(f => !seen.includes(f.id)), f = rest.find(f => f.z === z) || rest.find(f => G.zone >= 0 && ZS.slice(0, G.zone + 1).some(q => q.id === f.z)) || rest[0] || pick(FACTS.filter(f => f.z === z).concat(FACTS[0])); if (!seen.includes(f.id)) seen.push(f.id); return f; }
function finish(win) {
  mode = "end"; G.win = win; calmFx(); const z = ZS[Math.max(0, G.zone)], rec = G.dust > sv.best; if (rec) sv.best = G.dust; sv.bank += G.dust; sv.told = 1; if (win) sv.homes++; const up = win && G.lv === sv.lv && sv.lv < 15; if (up) sv.lv++; const got = GOAL.filter(g => !sv.done.includes(g.id) && g.t(G)); for (const g of got) { sv.done.push(g.id); sv.bank += g.w; } const f = fact(); save();
  const cr = [["Долетіти до Землі", win], G.route === "far" ? ["Розбити велетня", G.boss === 2] : ["Влетіти в кротовину", G.worms > 0], ["Не більше 3 ударів", win && G.hits <= 3]];
  $("stars").replaceChildren(...cr.map(([n, ok]) => { const d = el("div", ok ? "on" : ""); d.innerHTML = '<svg viewBox="0 0 24 24"><path d="M12 1.5l2.6 7.9 7.9 2.6-7.9 2.6L12 22.5l-2.6-7.9L1.5 12l7.9-2.6z"/></svg>'; d.append(el("span", "", n)); return d; }));
  $("title").textContent = win ? "Ти на Землі!" : "Світло згасло"; $("text").textContent = win ? `Політ тривав ${mmss(G.t)}.` + (up ? ` Відкрито рівень ${sv.lv}.` : "") + (sv.homes === 1 ? " І новий маршрут — від Сонця!" : "") : `Остання ділянка: ${z.n}. ${G.ch ? "У тебе ще лишався спалах!" : "Лови пил, він повертає світло."}`;
  $("nD").textContent = "✦ " + G.dust; $("nK").textContent = "×" + G.maxMul; $("nR").textContent = G.broken; $("fact").textContent = f.t; $("factN").textContent = `${sv.facts.length} з ${FACTS.length}`;
  $("msg").textContent = got.length > 1 ? `Виконано цілей: ${got.length}. Нагорода +${got.reduce((a, g) => a + g.w, 0)} ✦` : got.length ? `Ціль виконано: ${got[0].n[0].toLowerCase() + got[0].n.slice(1)} (+${got[0].w} ✦)` : rec && G.dust ? "Новий рекорд!" : `Рекорд: ✦ ${sv.best}`;
  shareText = (win ? `Моє світло долетіло від ${ROUTES[G.route].from} до Землі за ${mmss(G.t)}! Зоряного пилу: ${G.dust}.` : `Моє світло згасло, остання ділянка — ${z.n}. Зоряного пилу: ${G.dust}.`) + " А ти долетиш? Гра «Політ зорі» — https://nebozvid.com.ua/gra/";
  SND.play(win ? "win" : "lose"); $("hud").classList.remove("on"); $("fl").classList.remove("on"); setTimeout(() => { label(); show("end"); $("flash").style.cssText = "opacity:0;transition:opacity 1.2s;background:" + (win ? "#ffe9c4" : "#04060c"); }, win ? 250 : 900);
}
const label = () => { $("go").textContent = "Летіти"; $("again").textContent = mode === "end" && G.win && sv.lv > G.lv ? "Рівень " + sv.lv : "Ще раз"; };
function shop() {
  $("bank").textContent = "✦ " + sv.bank; const btn = (txt, on, cls, f) => { const b = el("button", cls, txt); b.disabled = !on; b.onclick = f; return b; };
  $("skins").replaceChildren(...SKINS.map(k => { const own = sv.own.includes(k.id), cur = sv.skin === k.id, b = btn("", own || sv.bank >= k.c, "skin" + (cur ? " cur" : ""), () => { if (!own) { sv.bank -= k.c; sv.own.push(k.id); SND.play("buy"); } sv.skin = k.id; save(); setHero(k.id); shop(); }), i = el("img"); i.src = `tex/skin_${k.id}.webp`; i.alt = ""; i.width = i.height = 92; b.append(i, el("b", "", k.n), el("span", "", k.p), el("em", "", cur ? "Обрано" : own ? "Обрати" : "✦ " + k.c)); return b; }));
  $("ups").replaceChildren(...UP.map(u => { const l = lvl(u.id), full = l >= u.c.length, e = el("div"), t = el("div"); t.append(el("b", "", u.n), el("span", "", `${u.d} · ${l}/${u.c.length}`)); e.append(t, btn(full ? "Готово" : "✦ " + u.c[l], !full && sv.bank >= u.c[l], "buy", () => { sv.bank -= u.c[l]; sv.up[u.id] = l + 1; save(); SND.play("buy"); shop(); })); return e; }));
  $("album").textContent = `Зібрані факти: ${sv.facts.length} з ${FACTS.length}`; $("facts").replaceChildren(...FACTS.filter(f => sv.facts.includes(f.id)).map(f => el("li", "", f.t)));
}
$("go").onclick = begin; $("again").onclick = begin; for (const b of ["toShop", "toShop2"]) $(b).onclick = () => { back = mode === "end" ? "end" : "start"; shop(); show("shop"); $("shop").scrollTop = 0; }; $("close").onclick = () => { home(); show(back); }; $("toHome").onclick = () => { mode = "start"; reset(); G.s = 40; home(); show("start"); };
$("share").onclick = async () => { try { if (navigator.share) { await navigator.share({ text: shareText }); return; } } catch (e) { if (e.name === "AbortError") return; } try { await navigator.clipboard.writeText(shareText); $("msg").textContent = "Скопійовано — встав у повідомлення друзям"; } catch { $("msg").textContent = shareText; } };
mgr.onProgress = (u, a, b) => { $("go").textContent = `Завантаження ${Math.round(a / b * 100)}%`; }; mgr.onLoad = () => { label(); $("go").disabled = false; }; mgr.onError = u => { console.warn("не завантажилось", u); };

/* ---------- правила ---------- */
const lvK = () => 1 + .13 * Math.min(8, G.lv - 1) + .04 * Math.max(0, G.lv - 9), pan = x => x / 6;
function gain(n) { const v = Math.round(n * G.mul * (G.mirror > 0 ? 2 : 1) * (1 + .25 * (G.lv - 1))); G.dust += v; return v; }
function charge(n) { if (G.ch >= 3) return; G.chP += n; while (G.chP >= G.need && G.ch < 3) { G.chP -= G.need; G.ch++; SND.play("mul", { vol: .45, semi: -5 }); } if (G.ch >= 3) G.chP = 0; }
function shoot() { const w = waves.find(w => !w.on); if (!w) return false; Object.assign(w, { on: true, z: -1, x: G.x, y: G.y, hit: 0, w: perk("meteor") ? 1.45 : 1 }); G.pulse = 1.6; burst(G.x, G.y, 22, 0xfff0c8, 10); SND.play("flash"); return true; }
function flash() { if (mode !== "fly" || G.tun) return; if (!G.ch) { pop("Збирай пил для спалаху"); return; } if (shoot()) G.ch--; }
function smash(x, y, z, r) { G.broken++; burst(x, y, 16 + r * 8 | 0, 0xffc080, 8 + r * 3, z); burst(x, y, 8, 0x9a8672, 6, z); const v = gain(4); pop("+" + v, x * (z < -20 ? .5 : 1), y + 1); charge(1); G.light = Math.min(G.max, G.light + 1); SND.play("smash", { vol: clamp(1 + z / 90, .35, 1), pan: pan(x), vary: .1, semi: 2 - r * 3 }); }
function hurt(d, why) {
  if (G.inv || G.star) return; if (G.shield) { G.shield = 0; G.inv = 1; pop("Щит урятував!", G.x, G.y + 1.6, true); burst(G.x, G.y, 26, 0x9cc2ff, 12); SND.play("shield"); return; }
  G.hits++; G.light -= d; G.inv = 1.4; G.shake = 1; G.boost = 0; G.v *= .6; pop(why || (G.mul > 1 ? "Серію втрачено" : "Удар!")); G.chain = 0; G.mul = 1; burst(G.x, G.y, 34, 0xffa04a, 13); SND.play("hit"); if (navigator.vibrate) try { navigator.vibrate(60); } catch {}
}
function combo() { G.chain++; G.chainT = 2.6; const m = Math.min(5, 1 + Math.floor(G.chain / 20)); if (m > G.mul) { G.mul = m; G.maxMul = Math.max(G.maxMul, m); pop("Серія ×" + m + "!", G.x, G.y + 2, true); SND.play("mul", { semi: (m - 2) * 2 }); } }
const PENTA = [0, 3, 5, 7, 10, 12, 15, 17, 19, 22], BN = { magnet: "Магніт!", shield: "Щит!", star: "Супернова!", bolt: "+1 спалах" };
function eat(d) { d.got = true; gain(1); charge(1); combo(); G.light = Math.min(G.max, G.light + .7); G.cold = Math.max(0, G.cold - .035); G.pulse = Math.max(G.pulse, .8); burst(d.x, d.y, 3, HR.ice || HR.fire || 0xffd68c, 5); const c = G.chain % 20; SND.play("ping", { semi: PENTA[Math.min(9, c / 2 | 0)] - 12, pan: pan(d.x), vol: .75, gap: .04, vary: .004 }); }

// у кротовині: лише сяйво й пил; наприкінці — один із трьох виходів
function enter(w) {
  w.got = true; G.worms++; G.last = "wh"; G.tun = 5.2; G.ts = 0; G.exit = w.exit || pick(["gold", "gold", "mirror", "back"]); W.tdust = []; const ph = rnd(0, 6), two = G.exit === "gold"; for (let i = 0; i < 74; i++) for (let j = 0; j < (two ? 2 : 1); j++) { const a = ph + i * .16 + j * Math.PI, r = 2.5 + 1.1 * Math.sin(i * .19); W.tdust.push({ s: 26 + i * 3.1, x: r * Math.cos(a) * 1.15, y: r * Math.sin(a) }); }
  G.inv = 0; SND.play("worm"); card("Кротовина", "Лови пил — тут безпечно", "Справжніх ще не знайшли: поки це лише розв'язок рівнянь Ейнштейна"); $("flash").style.cssText = "background:#cfe2ff;opacity:.9"; requestAnimationFrame(() => $("flash").style.cssText = "background:#cfe2ff;opacity:0;transition:opacity .6s");
}
function leave() {
  $("flash").style.cssText = "background:#cfe2ff;opacity:.95"; requestAnimationFrame(() => $("flash").style.cssText = "background:#cfe2ff;opacity:0;transition:opacity .8s"); SND.play("gate"); G.inv = 1.6; G.boost = 1.6;
  if (G.exit === "gold") { G.light = G.max; const v = gain(40); pop("Скарбниця! Світло на повну +" + v, G.x, G.y + 2, true); }
  if (G.exit === "mirror") { G.mirror = 8; pop("Задзеркалля! Ліво — це право, пил ×2", G.x, G.y + 2, true); }
  if (G.exit === "back") { const a = G.s - 150; G.s = Math.max(ZS[G.zone].a + 5, a); for (const l of [W.dust, W.gem]) for (const o of l) if (o.s > G.s && o.got) { o.got = false; } pop("Назад у часі! Пил знову на місці", G.x, G.y + 2, true); }
  if (G.exit === "gold") G.s = Math.min(G.s + 60, ZS[G.zone].a + LEG - 40);
}

function rules(dt, s0) {
  if (G.tun > 0) {
    G.tun -= dt; const a0 = G.ts; G.ts += 46 * dt; for (const d of W.tdust) { if (d.s > G.ts + 20) break; if (d.got || d.s < a0 - 1.5) continue; const a = Math.hypot(d.x - G.x, d.y - G.y); if (a < 2.6 && d.s < G.ts + 12) { d.x = mix(d.x, G.x, 1 - Math.exp(-dt * 9)); d.y = mix(d.y, G.y, 1 - Math.exp(-dt * 9)); } if (d.s <= G.ts + 1 && a < 1.7) eat(d); }
    if (G.tun <= 0) { G.tun = 0; leave(); } return;
  }
  const near = (o, w = .8) => o.s > s0 - w && o.s <= G.s + w, zi = clamp(Math.floor((G.s - 90) / LEG), 0, ZS.length - 1), z = G.s < 90 ? null : ZS[zi], u = z ? (G.s - z.a) / LEG : 0, id = z ? z.id : "", inn = u > .06 && u < .94;
  if (z && zi > G.zone) { if (G.zone >= 0 && zi < ZS.length) { const v = gain(20); pop("Ділянку пройдено +" + v, G.x, G.y + 2, true); } G.zone = zi; z.dot.style.background = z.col; card(z.n, z.do, z.f); SND.play("zone"); if (perk("astro") && !G.half && zi >= ZS.length / 2) { G.half = true; G.shield = 1; } }
  // пил
  const pull = 2.1 + lvl("magnet") * .9 + (perk("saturn") ? 1.4 : 0) + (G.mag > 0 ? 7 : 0) + (G.star > 0 ? 2 : 0);
  for (const d of W.dust) { if (d.s > G.s + 26) break; if (d.got || d.s < s0 - 1.5) continue; const a = Math.hypot(d.x - G.x, d.y - G.y), ah = d.s - G.s; if (a < pull && ah < 5 + pull * 2) { const e = 1 - Math.exp(-dt * (G.mag > 0 ? 7 : 9)); d.x = mix(d.x, G.x, e); d.y = mix(d.y, G.y, e); } if (near(d, 1) && a < 1.5) eat(d); }
  // каміння й супутники
  if (perk("hole")) G.eatT -= dt;
  for (const r of W.rock) { if (r.s > G.s + 3) break; if (r.far || r.hit || !near(r)) continue; const d = Math.hypot(r.x - G.x, r.y - G.y), lim = (r.sat ? r.r * 1.15 : r.r * .85) + .55; if (d < lim) { r.hit = true; if (G.star > 0) smash(r.x, r.y, 0, r.r); else if (perk("hole") && G.eatT <= 0) { G.eatT = 10; const v = gain(12); pop("Поглинуто! +" + v, G.x, G.y + 1.6, true); SND.play("bosshit", { vol: .6, semi: 5 }); } else hurt(r.ice ? 16 : 22); } else if (d < lim + .75 && !r.seen && r.s <= G.s && !r.ice) { r.seen = true; G.near++; const v = gain(3); pop("Впритул! +" + v, r.x, r.y + 1); SND.play("near", { pan: pan(r.x) }); } }
  for (const g of W.gem) { if (g.s > G.s + 3) break; if (!g.got && near(g, 1) && Math.hypot(g.x - G.x, g.y - G.y) < 1.7 + (G.mag > 0 ? 3 : 0)) { g.got = true; G.gems++; G.cold = Math.max(0, G.cold - .35); const v = gain(10); pop("Діамант +" + v, g.x, g.y + 1.2, true); burst(g.x, g.y, 18, 0xa8ecff, 9); SND.play("gem", { pan: pan(g.x) }); charge(3); } }
  for (const b of W.bub) { if (b.s > G.s + 3) break; if (!b.got && near(b, 1) && Math.hypot(b.x - G.x, b.y - G.y) < 1.9) { b.got = true; pop(BN[b.t], G.x, G.y + 2, true); burst(b.x, b.y, 20, 0x9cc2ff, 9); SND.play(b.t === "shield" ? "shield" : "bonus"); if (b.t === "magnet") G.mag = 8; if (b.t === "shield") G.shield = 1; if (b.t === "star") { G.star = 5; G.boost = 5; } if (b.t === "bolt") { if (G.ch < 3) G.ch++; else gain(10); } } }
  for (const g of W.gate) if (!g.got && g.s > s0 && g.s <= G.s) { g.got = true; if (Math.hypot(g.x - G.x, g.y - G.y) < 2.4) { if (!g.ice) G.boost = g.moon ? 1.9 : 2.4; G.light = Math.min(G.max, G.light + 6); burst(g.x, g.y, 30, 0x9cc2ff, 12); SND.play("gate", { semi: g.moon ? PENTA[G.moonRings] - 5 : 0, vary: 0 }); if (g.ice) { const v = gain(10); pop("Є просвіт! +" + v, G.x, G.y + 2); } if (g.moon) { G.moonRings++; const v = gain(5 + G.moonRings); pop(`Кільце ${G.moonRings} з 10  +${v}`, G.x, G.y + 2, G.moonRings === 10); } } }
  // Нептун: пориви вітру
  const ws = id === "neptune" && u > .12 && u < .95 ? Math.sin(G.t * 1.25) : 0, w1 = Math.abs(ws) > .45 ? Math.sign(ws) : 0; if (w1 && Math.abs(G.wind) < .1 && w1 !== G.wl) { G.wl = w1; SND.play("gust", { pan: -w1 * .7 }); } if (!w1) G.wl = 0; G.wind = mix(G.wind, w1, 1 - Math.exp(-dt * 4)); G.tx += G.wind * 4.4 * dt;
  // Уран і комета: мороз сковує рухи; пил гріє
  const icy = (id === "uranus" || id === "comet") && inn && !perk("comet"), c0 = G.cold; G.cold = clamp(G.cold + (icy ? .085 : -.35) * dt, 0, 1); if (c0 < .6 && G.cold >= .6) { SND.play("frost"); pop("Мороз сковує! Лови пил", G.x, G.y + 1.8); } if (G.cold > .9) G.light -= 5 * dt;
  // Меркурій: межа дня й ночі пересувається; треба встигати і грітися, і холонути
  if (id === "mercury" && inn) { G.term = 2.7 * Math.sin(G.t * .62) + .8 * Math.sin(G.t * 1.31); const hot = G.x < G.term, r = perk("meteor") && hot ? .10 : perk("comet") && !hot ? .10 : .34; G.temp = clamp(G.temp + (hot ? r : -r) * dt * (G.temp * (hot ? 1 : -1) < 0 ? 1.7 : 1), -1, 1); if (Math.abs(G.temp) > .85) { G.light -= 13 * dt; if ((G.warnT = (G.warnT || 0) - dt) <= 0) { G.warnT = 1.6; pop(G.temp > 0 ? "Спека! Тікай у тінь" : "Мороз! Лети на сонце", G.x, G.y + 1.8, true); SND.play(G.temp > 0 ? "warn" : "frost"); } } } else G.temp = mix(G.temp, 0, 1 - Math.exp(-dt * 2));
  // Венера: тиск звужує простір, хмари роз'їдають світло
  G.press = mix(G.press, id === "venus" && inn ? .35 + .65 * u : 0, 1 - Math.exp(-dt * 1.2)); let burn = false; for (const c of W.cloud) { if (c.s > G.s + 4) break; if (Math.abs(c.s - G.s) < 3 && Math.hypot(c.x - G.x, c.y - G.y) < c.r + .3) burn = true; } if (burn && !G.star && !G.shield) { G.light -= 26 * dt; G.shake = Math.max(G.shake, .35); if ((G.warnT = (G.warnT || 0) - dt) <= 0) { G.warnT = .9; pop("Кислота!", G.x, G.y + 1.7); SND.play("jet", { vol: .7, semi: 4 }); } }
  // Сонце: сонячний вітер підганяє, петлі плазми треба проходити крізь середину
  for (const l of W.loop) { if (l.s > G.s + 3) break; if (!l.got && l.s > s0 && l.s <= G.s) { l.got = true; const [x, y] = loopAt(l), d = Math.hypot(x - G.x, y - G.y); if (Math.abs(d - l.r) < l.r * .13 + .45) hurt(20, "Обпекло плазмою!"); else if (d < l.r) { G.loops++; const v = gain(12); pop("Крізь петлю! +" + v, G.x, G.y + 2, true); SND.play("gate", { semi: PENTA[G.loops % 8] - 7, vary: 0 }); } } }
  // Марс: вихори закручують; комета: струмені б'ють угору
  for (const c of W.col) { if (c.s > G.s + 5) break; if (Math.abs(c.s - G.s) > 2.4) continue; const x = colX(c); if (c.k === "devil" ? !c.got && Math.abs(x - G.x) < 1.5 : jetOn(c) && Math.abs(x - G.x) < 1.25) { if (c.k === "devil") { c.got = true; if (!G.star) { G.spin = 1.7; G.light -= 7; pop("Закрутило!", G.x, G.y + 1.8, true); SND.play("gust", { semi: 5, vol: 1.3 }); } } else { G.ty += 21 * dt; G.cold = Math.min(1, G.cold + (perk("comet") ? 0 : .5 * dt)); G.shake = Math.max(G.shake, .3); SND.play("jet", { gap: .7 }); } } }
  if (G.spin > 0) { G.spin -= dt; G.tx += Math.cos(G.t * 9) * 15 * dt; G.ty += Math.sin(G.t * 9) * 13 * dt; }
  // Юпітер: притягання й блискавки, про які попереджає світла лінія
  if (id === "jupiter" && u > .1 && u < .93) { G.tx -= .9 * dt; G.boltT -= dt; if (G.boltT <= 0) { G.boltT = rnd(1.15, 1.75) / lvK(); const b = bolts.find(b => !b.on); if (b) { Object.assign(b, { on: true, t: 0, x: clamp(G.x + rnd(-1.2, 1.2), -FX, FX), y: G.y, a: rnd(-.9, .9) }); SND.play("warn", { pan: pan(b.x) }); } } }
  for (const b of bolts) if (b.on) { const t0 = b.t; b.t += dt; if (t0 < 1.05 && b.t >= 1.05) { const d = Math.abs((G.x - b.x) * Math.cos(b.a) + (G.y - b.y) * Math.sin(b.a)); G.shake = Math.max(G.shake, .5); SND.play("thunder", { pan: pan(b.x), vary: .12 }); if (d < 1.15) hurt(20, "Блискавка!"); else if (d < 2.4) { G.near++; const v = gain(3); pop("Ухилився! +" + v); } } if (b.t > 1.4) b.on = false; }
  G.fog = mix(G.fog, (id === "mars" || id === "venus") && u > .06 && u < .9 ? 1 : 0, 1 - Math.exp(-dt * 1.4)); if (id === "mars" || id === "venus") G.fogC = id === "venus" ? 1 : 0;
  // чорна діра: тягне; пройти зовсім поруч — розгін, упасти — час сповільниться
  for (const h of W.hole) { const ds = h.s - G.s; if (ds > 80 || h.got) continue; const dx = h.x - G.x, dy = h.y - G.y, d = Math.hypot(dx, dy) || 1; if (ds > 0) { if (!h.told && ds < 78) { h.told = true; G.last = "bh"; card("Чорна діра", "Пролети впритул — буде розгін. Не впади!", "У Сонячній системі їх немає, це фантазія гри"); SND.play("hole", { vol: .55, semi: -4 }); } const f = (1 - ds / 80) ** 2 * 6.4 * Math.min(1, d / 1.2); G.tx += dx / d * f * dt; G.ty += dy / d * f * dt; G.shake = Math.max(G.shake, .32 * (1 - ds / 80) ** 3); }
    else { h.got = true; if (d < 1.45 && !G.star) { G.fell = true; G.slow = 3.2; G.light -= 24; G.inv = 3.4; G.hits++; G.chain = 0; G.mul = 1; pop("Упав у чорну діру! Час сповільнився", G.x, G.y + 2, true); SND.play("hole", { vol: 1.1 }); G.shake = 1; } else if (d < 4.3) { G.slings++; G.boost = 3.4; G.light = Math.min(G.max, G.light + 18); const v = gain(35); pop("Гравітаційний розгін! +" + v, G.x, G.y + 2, true); SND.play("gate", { semi: 5, vol: 1.2 }); SND.play("flash", { semi: -5, vol: .5 }); } } }
  for (const w of W.worm) if (!w.got) { if (!w.told && w.s - G.s < 70 && w.s > G.s) { w.told = true; pop("Кротовина! Влітай", clamp(w.x, -2, 2), 4, true); } if (w.s > s0 && w.s <= G.s) { if (Math.hypot(w.x - G.x, w.y - G.y) < 2.5) { enter(w); return; } w.got = true; } else if (w.s > G.s && w.s - G.s < 40) { const dx = w.x - G.x, dy = w.y - G.y, d = Math.hypot(dx, dy); if (d < 3.4 && d > .1) { G.tx += dx / d * 2 * dt; G.ty += dy / d * 2 * dt; } } }
  // велетень
  if (id === "belt" && !G.boss && u > .08) { G.boss = 1; G.B = { hp: 5, x: 0, y: 0, z: -150, t: 0, sh: 2, red: 0 }; }
  const B = G.B; if (B && G.boss === 1) {
    B.t += dt; B.red = Math.max(0, B.red - dt * 2); const gone = u > .92 || id !== "belt"; B.z = mix(B.z, gone ? -320 : -58, 1 - Math.exp(-dt * (gone ? .9 : 1.5))); B.x = Math.sin(B.t * .8) * 3.4; B.y = 1 + Math.sin(B.t * 1.15) * 2;
    if (gone && B.z < -250) { G.boss = 3; pop("Велетень утік", G.x, G.y + 2); }
    B.sh -= dt; if (B.sh <= 0 && !gone && B.z > -80) { B.sh = mix(1.05, 1.7, B.hp / 5) / lvK(); const T = 1.25; G.shots.push({ x: B.x, y: B.y, z: B.z + 6, vx: (G.x - B.x) / T, vy: (G.y - B.y) / T, vz: -(B.z + 6) / T, r: rnd(.8, 1.15), k: Math.random() * RK | 0, ax: new T3.Vector3(rnd(-1, 1), 1, rnd(-1, 1)).normalize() }); SND.play("bosshit", { vol: .28, semi: 7 }); }
  }
  for (const q of G.shots) { const z0 = q.z; q.x += q.vx * dt; q.y += q.vy * dt; q.z += q.vz * dt; if (z0 < 0 && q.z >= 0) { const d = Math.hypot(q.x - G.x, q.y - G.y); if (d < q.r * .85 + .55) { q.dead = true; if (G.star > 0) smash(q.x, q.y, 0, q.r); else hurt(18); } else if (d < q.r + 1.3) { G.near++; const v = gain(3); pop("Ухилився! +" + v, q.x, q.y + 1); SND.play("near", { pan: pan(q.x) }); } } } G.shots = G.shots.filter(q => !q.dead && q.z < 14);
  // хвиля спалаху летить уперед і трощить усе на шляху; пульсар стріляє сам
  if (perk("pulsar") && (G.autoT -= dt) <= 0) { G.autoT = 9; shoot(); }
  for (const w of waves) if (w.on) {
    const z0 = w.z; w.z -= (95 + G.v) * dt; const rr = (2.5 + Math.min(2.2, -w.z * .06)) * w.w;
    for (const r of W.rock) { const rz = G.s - r.s; if (rz < w.z - 2) break; if (r.far || r.hit || rz > z0 + 2 || rz > 2) continue; const [x, y] = at(r, rz); if (Math.hypot(x - w.x, y - w.y) < rr + r.r * .6) { r.hit = true; smash(x, y, rz, r.r); } }
    for (const q of G.shots) if (q.z < z0 + 5 && q.z > w.z - 5 && Math.hypot(q.x - w.x, q.y - w.y) < rr + q.r) { q.dead = true; smash(q.x, q.y, q.z, q.r); }
    if (B && G.boss === 1 && !w.hit && w.z < B.z + 7) { w.hit = 1; if (Math.hypot(B.x - w.x, B.y - w.y) < 5.6 * w.w) { B.hp--; B.red = 1; w.on = false; G.shake = .5; burst(B.x, B.y, 40, 0xffa050, 16, B.z + 7); SND.play("bosshit"); if (B.hp > 0) pop("Влучно! Ще " + B.hp, B.x * .4, 4.5, true); else { G.boss = 2; boss.visible = false; for (let j = 0; j < 5; j++) burst(B.x + rnd(-4, 4), B.y + rnd(-4, 4), 46, [0xffa050, 0xfff0c8, 0x9a8672][j % 3], 24, B.z + 6); const v = gain(60); pop("Велетня розбито! +" + v, 0, 4, true); G.shake = 1; SND.play("bossdie"); $("flash").style.cssText = "background:#ffe9c4;opacity:.5"; requestAnimationFrame(() => $("flash").style.cssText = "background:#ffe9c4;opacity:0;transition:opacity .7s"); } } else pop("Повз! Ціляй у велетня", G.x, G.y + 2); }
    if (w.z < -95) w.on = false;
  }
  if (!sv.told && G.hint === undefined && G.ch && W.rock.some(r => !r.far && r.s - G.s > 14 && r.s - G.s < 40 && Math.abs(r.x - G.x) < 3)) { G.hint = 1; pop("Тисни «Спалах» — розбивай каміння", 0, 1.5, true); }
  bound();
}
const loopAt = l => [l.x + Math.sin(G.t * l.m + l.h) * .9, l.y + Math.cos(G.t * l.m * .8 + l.h) * .6], colX = c => c.k === "devil" ? c.x + Math.sin(G.t * c.w + c.h) * 2.4 : c.x, jetPh = c => (G.t * .62 + c.h) % 2, jetOn = c => jetPh(c) > .75 && jetPh(c) < 1.75;

/* ---------- крок гри ---------- */
const at = (r, z) => [r.x + r.vx * z, r.y + r.vy * z];      // рухомі камені прилітають збоку
const M = new T3.Matrix4(), Q = new T3.Quaternion(), V = new T3.Vector3(), Z = new T3.Vector3(), col = new T3.Color(), UY = new T3.Vector3(.2, 1, 0).normalize(), BG0 = new T3.Color(0x03050b), BGF = [new T3.Color(0x3a1a0c), new T3.Color(0x4a3a12)], FGF = [new T3.Color(0x7a3818), new T3.Color(0x8a7030)]; let clock = 0, yaw = 0, roll = 0;
function step(rdt) {
  const fly = mode === "fly"; let dt = rdt; if (fly && G.slow > 0) { G.slow = Math.max(0, G.slow - rdt); dt = rdt * .38; if (!G.slow) { G.boost = 1.2; SND.play("flash", { vol: .7, semi: -3 }); pop("Вирвався!", G.x, G.y + 2, true); } } clock += dt; G.t += fly ? dt : 0;
  if (fly) {
    const f = flip(), kx = ((keys.r || 0) - (keys.l || 0)) * f, ky = (keys.u || 0) - (keys.d || 0); if (kx || ky) { G.tx += kx * 13 * dt; G.ty += ky * 13 * dt; bound(); }
    for (const n of ["boost", "inv", "mag", "star", "chainT", "mirror"]) G[n] = Math.max(0, G[n] - dt); if (!G.chainT && G.chain) { G.chain = 0; G.mul = 1; }
    const sunny = G.zone >= 0 && ZS[G.zone].id === "sun"; if (!G.tun) G.light -= dt * .8 * (perk("voyager") ? .5 : 1); G.v = mix(G.v, (24 + 8 * G.s / END + (sunny ? 7 : 0)) * lvK() + (G.boost > 0 ? 18 : 0), 1 - Math.exp(-dt * 2.6));
  } else if (mode === "end") G.v = mix(G.v, 5, 1 - Math.exp(-dt)); else { G.v = 13; G.tx = Math.sin(clock * .5) * 1.1; G.ty = 2.6 + Math.sin(clock * .8) * .4; if (G.s > 300) G.s = 40; }
  const s0 = G.s; if (!G.tun) G.s += G.v * dt; const e = 1 - Math.exp(-dt * 12 * (1 - .78 * smooth(G.cold))); G.x = mix(G.x, G.tx, e); G.y = mix(G.y, G.ty, e); G.shake = Math.max(0, G.shake - dt * 2.2); G.pulse = Math.max(0, G.pulse - dt * 3);
  hist[0][0] = G.x; hist[0][1] = G.y; const hk = 1 - Math.exp(-dt * 34); for (let i = 1; i < TS; i++) { hist[i][0] = mix(hist[i][0], hist[i - 1][0], hk); hist[i][1] = mix(hist[i][1], hist[i - 1][1], hk); }
  if (fly) {
    rules(dt, s0);
    if (G.light <= 0) { burst(G.x, G.y, 90, 0xffc070, 14); finish(false); }
    else if (!G.tun) { const k = smooth((G.s - END + 62) / 62); if (k > 0) { G.tx = mix(G.tx, 0, dt * 3 * k); G.ty = mix(G.ty, 0, dt * 3 * k); $("flash").style.cssText = `background:#ffe9c4;opacity:${smooth((G.s - END + 22) / 22)}`; } if (G.s >= END) finish(true); }
    if (mode === "fly") hud();
  }
  if ((G.mus -= rdt) <= 0) { G.mus = .25; const z = fly && G.zone >= 0 ? ZS[G.zone] : null; SND.music({ fly, h: fly ? (G.mul - 1) / 4 : 0, d: z && z.danger ? 1 : 0, cave: G.tun > 0 ? 1 : 0, slowed: fly && G.slow > 0 }); }
  draw(dt);
}
function draw(dt) {
  const t = clock, z = s => G.s - s, dim = .5 + .5 * clamp(G.light / G.max / .6, 0, 1), dead = mode === "end" && !G.win, gone = mode === "end", tun = G.tun > 0 && !gone;
  // дорога вигинається: далекі предмети зміщені, біля героя зсуву нема
  const bx = .00075 * Math.sin(G.s * .0085), by = .0004 * Math.sin(G.s * .006 + 1), X = (x, q) => x + bx * q * q, Y = (y, q) => y + by * q * q;
  let ty = 0; for (const p of PL) { if (p.s === null || tun) { p.g.visible = false; continue; } const pz = z(p.s); p.g.visible = pz > -760 && pz < (p.id === "sun" ? 160 : 90) && !(G.win && p.id !== "earth"); if (!p.g.visible) continue; p.g.position.z = pz - (p.side ? 0 : 12); if (p.side) p.m.rotation.y += dt * .035; if (p.cl) p.cl.rotation.y += dt * .012; if (p.tail) p.tail.material.uniforms.t.value = t; const d = -pz; if (p.side) ty -= p.side * .17 * smooth((150 - d) / 90) * smooth((d + 12) / 40); }
  yaw = mix(yaw, ty, 1 - Math.exp(-dt * 2)); roll = mix(roll, calm ? 0 : clamp((G.tx - G.x) * .05, -.16, .16) + bx * 60 + (G.spin > 0 ? .35 * Math.sin(G.t * 9) : 0) + (tun ? Math.sin(t * 1.1) * .22 : 0), 1 - Math.exp(-dt * 5));
  // герой
  const big = (G.star > 0 ? 1.35 + .08 * Math.sin(t * 16) : 1), blink = G.inv > 0 && !G.slow && !tun ? .6 + .4 * Math.sin(t * 30) : 1, st1 = G.slow > 0 ? 1 + .9 * Math.sin(Math.min(1, (3.2 - G.slow) / 1.2) * Math.PI) : 1, pl = !!HR.plane; orb.visible = !gone && pl; hero.visible = !gone && !pl; tail.visible = halo.visible = !gone;
  if (pl) { orb.position.set(G.x, G.y, 0); orb.quaternion.copy(cam.quaternion); const k = HR.plane / 1.9; orb.scale.set(big * k / Math.sqrt(st1), big * k * st1, 1); const ff = (t * 9) % 30; orb.material.uniforms.f.value = ff < 15 ? ff : 30 - ff; orb.material.uniforms.k.value = dim * blink * (1 + G.pulse * .25) * (G.star > 0 ? 1.5 : 1); }
  else { hero.position.set(G.x, G.y, 0); hero.scale.set(big / Math.sqrt(st1), big * st1, big); hero.visible = !gone && blink > .35; heroStep(t); }
  if (!gone && mode === "fly" && (HR.ice || HR.fire) && Math.random() < dt * 34) Object.assign(SP[spi++ % 320], { x: G.x + rnd(-.5, .5), y: G.y + rnd(-.4, .4), z: .3, vx: rnd(-1.4, 1.4), vy: rnd(-2.6, .4), vz: rnd(0, 5), l: rnd(.5, 1), c: HR.ice || HR.fire });
  halo.position.set(G.x, G.y, -.5); halo.scale.setScalar((5.2 + G.pulse * 1.2 + (G.boost > 0 ? 1.6 : 0)) * big * (G.star > 0 ? 1.7 : 1)); halo.material.opacity = (G.star > 0 ? .9 : .42) * dim * (HR.haloK || 1); lamp.position.set(G.x, G.y, pl ? 1 : -2.6); lamp.intensity = 2.2 * dim * big; tail.material.opacity = dim; drawTail(t, clamp(G.boost, 0, 1));
  shieldM.visible = !gone && G.shield > 0; shieldM.position.set(G.x, G.y, .1); shieldM.quaternion.copy(cam.quaternion); shieldM.scale.setScalar(1.06 + .03 * Math.sin(t * 5));
  // бурі: на Марсі руда, на Венері жовта
  const fg = tun ? 0 : G.fog; S.fog.near = mix(400, 14, fg); S.fog.far = mix(900, G.fogC ? 78 : 62, fg); S.fog.color.copy(FGF[G.fogC]); S.background.copy(BG0).lerp(BGF[G.fogC], fg * .9); for (const s of storm) { s.material.opacity = fg * .2; if (fg > .02) { s.material.color.set(G.fogC ? 0xb89a4a : 0xb0592c); s.position.z += G.v * 1.5 * dt; s.position.x += 9 * dt; if (s.position.z > 8) s.position.set(rnd(-34, 18), rnd(-18, 18), -130); } }
  // каміння, супутники
  const cnt = [0, 0, 0, 0]; let sn = 0; const lay = (r, x, y, rz, a, c, w) => { Q.setFromAxisAngle(r.ax, w); M.compose(V.set(x, y, rz), Q, Z.setScalar(Math.max(.001, a))); if (r.sat) { if (sn < 30) sats.setMatrixAt(sn++, M); return; } if (cnt[r.k] >= RC) return; const im = rocks[r.k], i = cnt[r.k]++; im.setMatrixAt(i, M); im.setColorAt(i, col.set(c)); };
  if (!tun) { for (const r of W.rock) { const rz = z(r.s); if (rz > 14) continue; if (rz < -230) break; if (r.hit) continue; const [x, y] = at(r, rz); lay(r, X(x, rz), Y(y, rz), rz, smooth((rz + 230) / 50) * r.r, r.ice ? 0xdcf0ff : r.far ? 0x8a8078 : 0xb9a48e, r.w * t); } for (const q of G.shots) lay(q, q.x, q.y, q.z, q.r, 0xff9a62, t * 3); }
  rocks.forEach((im, k) => { im.count = cnt[k]; im.instanceMatrix.needsUpdate = true; if (im.instanceColor) im.instanceColor.needsUpdate = true; }); sats.count = sn; sats.instanceMatrix.needsUpdate = true;
  boss.visible = G.boss === 1 && !tun; if (G.B) { const B = G.B; boss.position.set(B.x, B.y, B.z); boss.scale.setScalar(7.5 + B.red * .5); boss.rotation.set(t * .25, t * .35, 0); boss.material.emissiveIntensity = (5 - B.hp) * .16 + B.red * 1.6; }
  let gn = 0; if (!tun) for (const g of W.gem) { const gz = z(g.s); if (gz > 12 || g.got) continue; if (gz < -190 || gn >= 24) break; const x = X(g.x, gz), y = Y(g.y - g.v * gz, gz); Q.setFromAxisAngle(UY, t * 2 + g.s); gems.setMatrixAt(gn, M.compose(V.set(x, y, gz), Q, Z.setScalar(1.05))); const b = .55 + .35 * Math.sin(t * 6 + g.s); gemGlow.p.setXYZ(gn, x, y, gz); gemGlow.c.setXYZ(gn, .3 * b, .75 * b, b); gn++; } gems.count = gn; gems.instanceMatrix.needsUpdate = true; gemGlow.m.geometry.setDrawRange(0, gn); gemGlow.p.needsUpdate = gemGlow.c.needsUpdate = true;
  // пил
  let i = 0; for (const d of tun ? W.tdust : W.dust) { const dz = tun ? G.ts - d.s : z(d.s); if (dz > 12 || d.got) continue; if (dz < -200 || i >= 260) break; const b = smooth((dz + 200) / 60) * (.8 + .2 * Math.sin(t * 5 + d.s)), x = tun ? d.x : X(d.x, dz), y = tun ? d.y : Y(d.y, dz); dustC.p.setXYZ(i, x, y, dz); dustC.c.setXYZ(i, b, b * .62, b * .22); dustK.p.setXYZ(i, x, y, dz); dustK.c.setXYZ(i, b, b, b * .9); i++; }
  for (const c of [dustC, dustK]) { c.m.geometry.setDrawRange(0, i); c.p.needsUpdate = c.c.needsUpdate = true; }
  SP.forEach((s, j) => { if (s.l > 0) { s.l -= dt * 1.5; s.x += s.vx * dt; s.y += s.vy * dt; s.z += (s.vz + G.v * .3) * dt; } const b = Math.max(0, s.l); col.set(s.c || 0); spark.p.setXYZ(j, s.x || 0, s.y || 0, b ? s.z : 99); spark.c.setXYZ(j, col.r * b, col.g * b, col.b * b); }); spark.p.needsUpdate = spark.c.needsUpdate = true;
  // пул предметів: показати найближчі, решту сховати
  const pool = (list, objs, far, keep, f) => { let n = 0; if (!tun) for (const o of list) { const gz = z(o.s); if (o.got && !keep || gz > 7) continue; if (gz < -far || n >= objs.length) break; const g = objs[n++]; (g.m || g).visible = true; f(o, g, gz); } while (n < objs.length) { const g = objs[n++]; (g.m || g).visible = false; } };
  pool(W.gate, gates, 240, 0, (o, g, gz) => { g.position.set(X(o.x, gz), Y(o.y, gz), gz); g.rotation.z = t * .7; g.scale.setScalar((o.ice ? 1.22 : 1) + .04 * Math.sin(t * 4)); });
  pool(W.bub, bubs, 170, 0, (o, g, gz) => { if (g.material.map !== BT[o.t]) { g.material.map = BT[o.t]; g.material.needsUpdate = true; } g.position.set(X(o.x, gz), Y(o.y, gz) + .15 * Math.sin(t * 3 + o.s), gz); g.scale.setScalar(2.5); });
  pool(W.loop, loopsM, 230, 1, (o, g, gz) => { const [x, y] = loopAt(o); g.position.set(X(x, gz), Y(y, gz), gz); g.scale.setScalar(o.r); g.rotation.z = o.h; g.material.uniforms.t.value = t + o.h; g.material.uniforms.k.value = smooth((gz + 230) / 60); });
  pool(W.cloud, acid, 200, 1, (o, g, gz) => { g.position.set(X(o.x, gz), Y(o.y, gz), gz); g.scale.setScalar(o.r * .62 * (1 + .05 * Math.sin(t * 2 + o.s))); g.children.forEach(s => s.material.opacity = .55 * smooth((gz + 200) / 60) * smooth((8 - gz) / 7)); });
  pool(W.hole, holesM, 420, 1, (o, g, gz) => { g.position.set(X(o.x, gz) * smooth((gz + 420) / 300) + o.x * (1 - smooth((gz + 420) / 300)), Y(o.y, gz), gz); g.quaternion.copy(cam.quaternion); g.scale.setScalar(17); g.material.uniforms.t.value = t; g.material.uniforms.k.value = 1.1; });
  pool(W.worm, wormsM, 300, 0, (o, g, gz) => { g.position.set(X(o.x, gz), Y(o.y, gz), gz); g.quaternion.copy(cam.quaternion); g.scale.setScalar(7.6 * (1 + .03 * Math.sin(t * 3))); g.material.uniforms.t.value = t; });
  pool(W.col, columns, 190, 1, (o, c, gz) => { const dv = o.k === "devil", x = X(colX(o), gz), on = dv ? 1 : jetOn(o) ? 1 : .22; for (let j = 0; j < VN; j++) { const [a, h, r] = colS[j], u = (h + t * (dv ? .22 : on > .5 ? 1.5 : .3)) % 1, H = -8 + u * 17, R = dv ? (.35 + u * 1.5) * r : .28 + u * .55 * r, an = a + (dv ? t * 7 - u * 5 : u * 2), b = (dv ? .5 : .75 * on) * Math.sin(Math.PI * Math.min(1, u * 1.05)) * smooth((gz + 190) / 60); if (!dv && on < .5 && u > .3) { c.p.setXYZ(j, x, -99, gz); continue; } c.p.setXYZ(j, x + Math.cos(an) * R, Y(H, gz), gz + Math.sin(an) * R); dv ? c.c.setXYZ(j, b, b * .55, b * .3) : c.c.setXYZ(j, b * .6, b * .82, b); } c.p.needsUpdate = c.c.needsUpdate = true; });
  const mz = !gone && !tun && G.zone >= 0 && ZS[G.zone].id === "mercury"; wall.visible = mz; if (mz) { wall.position.set(G.term, 0, -72); wall.material.uniforms.t.value = t; }
  tube.visible = tun; if (tun) { tube.material.uniforms.v.value = G.ts * .09; tube.material.uniforms.t.value = t; }
  for (const w of waves) { w.g.visible = w.on && !tun; if (w.on) { w.g.position.set(w.x, w.y, w.z); w.g.scale.setScalar((2.5 + Math.min(2.2, -w.z * .06)) * w.w); const o = clamp(1 + w.z / 110, 0, 1); w.g.children[0].material.opacity = o; w.g.children[1].material.opacity = o * .2; } }
  for (const b of bolts) { b.g.visible = b.on && !gone && !tun; if (!b.on) continue; const hit = b.t >= 1.05, P = b.l.geometry.attributes.position; b.g.position.set(b.x, b.y, 0); b.g.rotation.z = b.a; b.w.material.opacity = hit ? .6 * (1 - (b.t - 1.05) / .35) : (.45 + .5 * b.t) * (.7 + .3 * Math.sin(b.t * 30)); b.w.material.color.set(hit ? 0xa8c4ff : 0xff7a3a); b.w.scale.x = hit ? 1.5 : .8; b.l.material.color.set(hit ? 0xf2f6ff : 0xffb07a); b.l.material.opacity = hit ? 1 : .35 + .5 * b.t; let q = 0; for (let k = 0; k <= b.n; k++) { q = hit ? q * .6 + rnd(-.55, .55) : 0; const w = hit ? rnd(.06, .16) : .05; P.setX(k * 2, q - w); P.setX(k * 2 + 1, q + w); } P.needsUpdate = true; }
  streak.visible = !tun; st.forEach((s, j) => { s.z += G.v * dt; s.x += G.wind * 26 * dt; if (s.z > 12 || Math.abs(s.x) > 40) { const a = rnd(0, 6.283), r = rnd(5, 26); s.x = Math.cos(a) * r - G.wind * 14; s.y = Math.sin(a) * r; s.z = -rnd(60, 180) * (1 - Math.abs(G.wind) * .6); } const l = G.v * .055; sp.set([s.x, s.y, s.z, s.x - G.wind * 3.2, s.y, s.z - l], j * 6); }); sg.attributes.position.needsUpdate = true; streak.material.opacity = .16 + clamp((G.v - 24) / 26, 0, 1) * .4 + Math.abs(G.wind) * .5;
  // камера вища за героя: він унизу екрана, а дорога попереду відкрита
  const sh = calm ? 0 : G.shake * G.shake * .5, wide = innerWidth > innerHeight, d = wide ? 15 : 17.5, up = mode === "start" ? 1.2 : wide ? 4.4 : 5.6; cam.position.set(G.x * .66 + Math.sin(yaw) * d + rnd(-sh, sh), G.y * .62 + up + rnd(-sh, sh), Math.cos(yaw) * d); cam.rotation.set(-.085, yaw, -roll, "YXZ");
  const fv = (wide ? 52 : 64) + (calm ? 0 : clamp((G.v - 30) / 20, 0, 1) * 9 + (tun ? 12 : 0) - (G.slow > 0 ? 14 : 0)); if (Math.abs(cam.fov - fv) > .05) { cam.fov = mix(cam.fov, fv, 1 - Math.exp(-dt * 3)); cam.updateProjectionMatrix(); }
  R.render(S, cam);
}
let last = 0, slowF = 0, frames = 0;
function loop(now) { requestAnimationFrame(loop); const raw = (now - last) / 1000; last = now; if (paused || raw <= 0) return; if (raw < .3) { frames++; slowF += raw; if (frames === 60) { if (slowF / 60 > .026 && q > 1) { q = Math.max(1, q - .5); size(); } frames = slowF = 0; } } let dt = Math.min(raw, .1); while (dt > 1e-4) { const h = Math.min(dt, .034); dt -= h; dt > 1e-4 ? stepQuiet(h) : step(h); } }
const realRender = R.render.bind(R); function stepQuiet(h) { R.render = () => {}; step(h); R.render = realRender; }
size(); reset(); G.s = 40; home(); requestAnimationFrame(loop);
window.gra = { quiet: stepQuiet, get G() { return G; }, get W() { return W; }, get ZS() { return ZS; }, get END() { return END; }, get sv() { return sv; }, bolts, step, begin, flash, reset, setHero, enter, loopAt, colX, jetOn, get mode() { return mode; }, set mode(m) { mode = m; }, stop() { paused = true; } };   // для перевірок
