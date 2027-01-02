// «Політ зорі»: три сховані зорі на кожному рівні — блакитна, золота й червона. Кожна поводиться по-своєму, і її треба впіймати.
"use strict";
const SCOL = [{ n: "Блакитна", c: 0x6fb4ff, css: "#7fbcff" }, { n: "Золота", c: 0xffc850, css: "#ffce5c" }, { n: "Червона", c: 0xff6a4a, css: "#ff7d5e" }];
const SK = {
  d: { n: "мандрівна", h: "Гойдається з боку в бік. Підгадай момент і перехопи.", len: 16 },
  g: { n: "під вартою", h: "Навколо кружляє каміння. Влуч точно в середину або розбий варту спалахом.", len: 30 },
  i: { n: "у кризі", h: "Вмерзла в брилу. Розбий лід спалахом і лови зорю, що вилетить.", len: 70 },
  r: { n: "утікачка", h: "Відскакує, щойно ти поруч. Іскри довкола — її сили. Згаснуть — хапай.", len: 215 },
  b: { n: "миготлива", h: "Зникає й спалахує деінде. Блимне цятка — лети туди. Торкнися кілька разів.", len: 215 },
  t: { n: "сузір'я", h: "Пролети крізь блакитні іскри одну за одною. Складеш обрис — засяє зоря.", len: 135 },
  v: { n: "серце велетня", h: "Вилетить, коли велетень розколеться. Не проґав.", len: 0 } };
// які зорі на якому рівні: по літері на зорю
const LSTAR = "ddd ddg dtd ddi dgb dtg dbd dtb dbr div tgb dir dtg gib dtr igr dtb gtd drb grv tbr dgi itr dgt drb dtg gir dgt dbr tiv gtr dbt gib dtr dgi gbt drt dgb dtr bgv".split(" ");
// справжні обриси за координатами зір (каталог J2000), повернуті, щоб уміститися на дорозі
const CONST = [{ n: "Великий Віз", p: [[-3.9, 2.45], [-1.68, 2.11], [-.69, 1.07], [.63, -.11], [.52, -1.58], [2.98, -2.45], [3.9, -.93]] }, { n: "Кассіопея", p: [[-3.9, -2.17], [-.63, -2.4], [.76, -.38], [3.89, -.95], [3.9, 2.4]] }, { n: "Дельфін", p: [[-3.71, -2.5], [1.35, -.85], [3.37, -.07], [3.71, 2.5], [2.09, 1.33]] }, { n: "Оріон", p: [[3.33, -1.19], [3.87, 2.5], [-.75, .72], [-.39, .17], [.05, -.35], [-3.87, -2.5]] }, { n: "Північна Корона", p: [[3.16, 2.31], [3.76, -.36], [1.56, -2.5], [-.45, -2.45], [-2.13, -2.25], [-3.76, -.87], [-3.71, 2.5]] }];

const passed = i => !!sv.win[i], maskOf = i => sv.mask[i] || 0, bits = m => (m & 1) + (m >> 1 & 1) + (m >> 2 & 1);
function starsSave() { sv.seen = sv.seen || []; if (!sv.win) { sv.win = {}; sv.mask = {}; for (const [i, v] of Object.entries(sv.lvls)) if (v > 0) { sv.win[i] = 1; sv.mask[i] = (1 << v) - 1; } } }      // поступ попередніх версій: рівні пройдені, зірки збережені

/* ---------- розставити ---------- */
// скільки дороги лишити між двома іскрами: палець веде зорю приблизно на 3,4 за секунду й ще мить думає; швидкість — така, як справді буде на цьому рівні
const starV = i => { const l = LEVELS[i], m = l.m || []; return (20 + .2 * i + (l.one ? 3.5 : 0) + (AIM[l.a].run ? 8 : 0)) * (m.includes("rush") ? 1.33 : 1); }, sparkGap = (i, d) => clamp(starV(i) * (d / 3.4 + .22) * ((LEVELS[i].m || []).includes("drift") ? 1.8 : 1), 11, 80);
// фігура, що вміститься на дорозі (на швидких рівнях — коротша)
const figLen = (i, c) => c.p.reduce((a, v, j) => j ? a + sparkGap(i, Math.hypot(v[0] - c.p[j - 1][0], v[1] - c.p[j - 1][1])) : 0, 0), pickFig = (i, m) => { const l = CONST.map(c => [figLen(i, c), c]).sort((a, b) => a[0] - b[0]), ok = l.filter(q => q[0] <= Math.max(m, l[1][0])); return pick(ok)[1]; };
// простір стискається — і зоря тримається в межах, куди можна долетіти
const roomAt = s => { const p = pressAt(ZS.find(z => s >= z.a && s < z.a + LEG), s); return [FX - 2 * p, FY - 1.5 * p]; };
function placeStars(T, ev, prb, busy) {
  const out = []; if (T.plan.mode !== "lvl") return out; const L = LSTAR[T.plan.lvl], O1 = oneOf(T.plan), last = O1 ? O1.sl || (O1.dyn ? END * .6 : END * O1.fin - 10) : Math.min(END - 40, T.zs[T.zs.length - 1].a + LEG - 40), bossAt = T.zs.find(z => z.boss), lim = bossAt && !O1 ? bossAt.a - 10 : last, lo = O1 ? 116 : Math.min(215, lim * .25);
  const again = LEVELS[T.plan.lvl].a === "rescue" && prb[1] ? prb[1].s : -99, P1 = prb.filter(p => p.s !== again), free1 = busy.filter(b => b[0] !== again - 10), hard = (T.ask || []).map(a => [a.s - 190, a.s + 12]).concat(ev.filter(e => e.k === "tun" || e.k === "wre" || e.k === "frk").map(e => [e.s - 20, e.e + 12]), P1.map(p => [p.s - 6, p.e]), T.ship.map(h => [h.s - 6, h.s + 285]), T.hole.map(h => [h.s - 90, h.s + 20]), T.worm.map(h => [h.s - 40, h.s + 20])), walls = T.gate.filter(g => g.ice || g.moon).concat(T.loop, T.front).map(g => [g.s - 8, g.s + 6]), took = [];
  [...L].forEach((k, i) => {
    if (k === "v") { out.push({ i, k, s: 1e9, x: 0, y: 0 }); return; } const roam = k === "r" || k === "b", fig = k === "t" ? pickFig(T.plan.lvl, (lim - lo) * .24) : null, off = []; if (fig) fig.p.reduce((a, v, j) => { const w = fig.p[j - 1], o = w ? a + sparkGap(T.plan.lvl, Math.hypot(v[0] - w[0], v[1] - w[1])) : 0; off.push(o); return o; }, 0); const n = fig ? off[off.length - 1] + starV(T.plan.lvl) * .7 + 10 : SK[k].len, u0 = [.14, .50, .84][i]; let best = null;
    for (const pass of [0, 1, 2]) { for (let j = 0; j < 46 && best === null; j++) { const s = lo + (lim - n - lo) * clamp(u0 + (j % 2 ? 1 : -1) * Math.ceil(j / 2) * .021, 0, 1), a = s - 8, b = s + n; if (took.some(q => a < q[1] && b > q[0])) continue; const B = pass === 0 && !roam ? free1.concat(walls) : pass < 2 ? hard.concat(k === "t" || roam ? [] : walls) : []; if (B.some(q => a < q[1] && b > q[0])) continue; best = s; } if (best !== null) break; }
    const s = best === null ? lo + (lim - lo - 40) * u0 : best; took.push([s - 8, s + n]); const p = T.path(s), q = { i, k, s, h: rnd(0, 6.283), cx: clamp(p[0] * .5, -1.8, 1.8), cy: clamp(p[1] * .6, -1.6, 1.6), x: 0, y: 0 };
    if (k === "g") { const at1 = T.path(s), d = at1[0] > 0 ? -1 : 1; q.cx = clamp(at1[0] + d * 3, -3, 3); q.cy = clamp(at1[1], -1.6, 1.6); q.rk = [0, 1, 2, 3, 4].map(j => { const r = T.mk(s, q.cx, q.cy, rnd(.72, .9), { evt: 1, orb: j * 1.02 }); T.guards.push(r); return r; }); }
    if (k === "i") { q.s = s + 46; const at1 = T.path(q.s), d = at1[0] > 0 ? -1 : 1; q.cx = clamp(at1[0] + d * 2.4, -3.2, 3.2); q.cy = clamp(at1[1] + rnd(-.6, .6), -2, 2); q.px = at1[0]; q.py = at1[1]; q.ice = T.mk(q.s, q.cx, q.cy, 1.75, { evt: 1, ice: true, cage: 1, w: .3 }); T.guards.push(q.ice); }
    if (k === "t") { const pz = T.zs.reduce((a, z) => Math.max(a, s < z.a + LEG && s + n > z.a ? Math.max(pressAt(z, clamp(s, z.a, z.a + LEG)), pressAt(z, clamp(s + n, z.a, z.a + LEG))) : 0), 0), kx = Math.min(1, (FX - 2 * pz - .2) / 3.9), ky = Math.min(1, (FY - 1.5 * pz - .2) / 2.5); q.name = fig.n; q.sp = fig.p.map((v, j) => ({ s: s + off[j], x: v[0] * kx, y: v[1] * ky })); const z = q.sp[q.sp.length - 1]; q.s = z.s + starV(T.plan.lvl) * .7; q.cx = z.x * .8; q.cy = z.y * .8; }
    out.push(q);
  }); return out;
}
// розчистити дорогу: біля зорі й іскор сузір'я — жодного чужого каменя, там, де тікає зоря, — удвічі рідше
const starRoom = (l, o) => o.far || o.evt && !o.dgr || o.wall || !l.some(q => { const c = (s, x, y, d, r) => Math.abs(o.s - s) < d && Math.hypot(o.x - x, o.y - y) < r + o.r; return q.k === "v" ? false : q.k === "r" || q.k === "b" ? o.s > q.s && o.s < q.s + 215 && o.k % 2 : q.k === "d" ? c(q.s, q.cx, q.cy, 6, 4) : q.k === "g" ? c(q.s, q.cx, q.cy, 9, 3.4) : q.k === "i" ? c(q.s, q.cx, q.cy, 9, 3.4) : c(q.s, q.cx, q.cy, 6, 2) || q.sp.some(p => c(p.s, p.x, p.y, 5, 1.4)); });
// стіни льоду, петлі, хвилі й кільця попереду: зоря, що тікає, теж пірнає в отвір
const openAt = () => { let b = null; for (const l of [W.gate, W.loop, W.front]) for (const o of l) { if (o.s > G.s + 30) break; if (o.s < G.s - 2 || l === W.gate && !o.ice && !o.moon) continue; if (!b || o.s < b.s) { const [x, y] = l === W.gate ? [o.x, o.y] : loopAt(o); b = { s: o.s, x, y }; } break; } return b; };
const wd = () => LEVELS[G.lvl].w, tagN = () => 3 + (wd() > 1 ? 1 : 0), needT = q => q.sp.length - (q.sp.length > 5 || AIM[LEVELS[G.lvl].a].run || (LEVELS[G.lvl].m || []).includes("drift") ? 2 : 1);      // світ 0–3: далі зорі спритніші; у сузір'ї можна проґавити іскру-дві
const starPos = q => { const [w, h] = roomAt(q.s), I = (x, y) => [clamp(x, .2 - w, w - .2), clamp(y, .2 - h, h - .2)]; return q.k === "g" ? I(q.cx + (.5 + .2 * wd()) * Math.sin(G.t * .8 + q.h), q.cy + .45 * Math.cos(G.t * .7 + q.h)) : q.k === "d" ? I(q.cx + 2.5 * Math.sin(G.t * (.85 + .1 * wd()) + q.h), q.cy + .9 * Math.cos(G.t * .7 + q.h * 2)) : I(q.cx, q.cy); };

/* ---------- правила ---------- */
// далеке видно вище, ніж воно є, тому по висоті запас більший, ніж убік
const reach = (x, y, r) => Math.hypot(x - G.x, (y - G.y) * (mu("drift") ? .62 : .74)) < r;
function catchStar(q, z = 0) {
  q.done = true; const l = G.lvl, old = maskOf(l), nw = !(old & 1 << q.i), c = SCOL[q.i]; burst(q.x, q.y, 60, c.c, 14, z); G.pulse = 1.6; G.shake = Math.max(G.shake, .25); G.stGot |= 1 << q.i; SND.play("win", { vol: .7, semi: 2 + q.i * 3 }); SND.play("gem", { semi: q.i * 4 }); heal(12);
  if (!nw) { const v = gain(25); pop(`${c.n} зоря! +${v}`, G.x, G.y + 2.2, true); return; }
  sv.mask[l] = old | 1 << q.i; sv.lvls[l] = bits(sv.mask[l]); sv.cores++; G.newStar++; pop(`${c.n} зоря твоя! +1 ◆`, G.x, G.y + 2.2, true);
  if (sv.mask[l] === 7) { sv.caps[LEVELS[l].a === "boss" ? "g" : "b"]++; G.capN++; setTimeout(() => mode === "fly" && pop("Усі три зорі! Тримай капсулу", G.x, G.y + 2.4, true), 1400); } save();
}
// зоря попереду: першого разу пояснюємо, як її впіймати, далі — короткий напис
function meet(q, z = -99) { if (G.tut) return; const kn = sv.seen.includes(q.k); if (z < -28 && z !== -99 && $("card").classList.contains("on")) return; if (kn && $("card").classList.contains("on")) { q.met = true; return; } q.met = true; if (maskOf(G.lvl) & 1 << q.i) return; const n = `${SCOL[q.i].n} зоря: ${SK[q.k].n}`; SND.play("bonus", { semi: 7, vol: .7 }); if (one() && kn) return; if (kn) return pop(n + "!", 0, 12, true); sv.seen.push(q.k); save(); card(n, SK[q.k].h, ""); }
const lostStar = q => { q.done = true; if (!one() && !(maskOf(G.lvl) & 1 << q.i)) pop(q.k === "t" ? "Обрис не склався" : "Зоря втекла", G.x, G.y + 2); };
function starRules(dt, s0) {
  for (const q of W.star) { if (q.done) continue; const z = G.s - q.s;
    if (q.k === "r" || q.k === "b") {
      if (z < 0) continue; if (!q.on) { q.on = true; q.T = 0; q.z = -70; q.x = q.cx; q.y = q.cy; q.n = 0; meet(q); }
      q.T += dt; const away = q.T > 9.4, dx = q.x - G.x, dy = q.y - G.y, d = Math.hypot(dx, dy) || 1; q.z = mix(q.z, away ? -190 : -3.5, 1 - Math.exp(-dt * (away ? 1.4 : 2.4))); if (away && q.z < -150) { lostStar(q); continue; } const op = openAt();
      if (q.k === "r") {
        if (q.d === undefined) { q.d = 4 + wd(); q.cd = .5; q.ax = q.x; q.ay = q.y; } q.cd -= dt; const near = q.z > -14 && d < 2.3;
        if (near && q.d > 0 && q.cd <= 0) { q.d--; q.cd = .62; let b = -9; const a0 = Math.atan2(dy, dx); for (let j = 0; j < 14; j++) { const a = a0 + rnd(-1.5, 1.5), l = rnd(3.6, 5.2), x = clamp(q.x + Math.cos(a) * l, G.press * 2 - 4.5, 4.5 - G.press * 2), y = clamp(q.y + Math.sin(a) * l, G.press - 3.3, 3.3 - G.press), v = Math.hypot(x - G.x, y - G.y) + rnd(0, 1); if (v > b) { b = v; q.ax = x; q.ay = y; } } burst(q.x, q.y, 16, SCOL[q.i].c, 8, q.z); SND.play("ping", { semi: 12 - q.d * 2, vol: .9 }); if (!q.d) pop("Втомилася! Хапай", q.x, q.y + 1.6, true); }
        if (op && op.s - G.s < 20) { q.ax = op.x + .8 * Math.sin(q.T * 3); q.ay = op.y + .8 * Math.cos(q.T * 3); } const e = 1 - Math.exp(-dt * 8), w = q.d ? .5 : .9; q.x = mix(q.x, q.ax + w * Math.sin(q.T * 2.1 + q.h), e); q.y = mix(q.y, q.ay + w * Math.cos(q.T * 1.7 + q.h), e);
        if (!away && q.z > -11 && d < 1.3 && (!q.d && q.cd < .4 || q.cd > 0 && q.cd < .3)) catchStar(q, q.z); }
      else { const dw = [1.15, 1.02, .92, .84][wd()]; q.n -= dt; if (q.n <= 0) { q.n = dw; if (q.nx !== undefined) { q.x = q.nx; q.y = q.ny; if (q.z > -20) { burst(q.x, q.y, 14, SCOL[q.i].c, 7, q.z); SND.play("ping", { semi: 9, vol: .7 }); } } let j = 0; do { q.nx = rnd(-4.2, 4.2); q.ny = rnd(-3, 3); } while ((Math.hypot(q.nx - q.x, q.ny - q.y) < 3 || Math.abs(Math.hypot(q.nx - G.x, q.ny - G.y) - 5) > 1.6) && ++j < 40); if (op) { q.nx = op.x + rnd(-1, 1); q.ny = op.y + rnd(-1, 1); } } if (!away && q.z > -11 && d < 1.4 && dw - q.n > .1) { q.c = (q.c || 0) + 1; if (q.c >= tagN()) catchStar(q, q.z); else { q.n = Math.min(q.n, .3); if (q.n < .3) q.n = .3; burst(q.x, q.y, 22, SCOL[q.i].c, 10, q.z); SND.play("gem", { semi: q.c * 4 - 4, vol: .8 }); pop(`${q.c} з ${tagN()}`, q.x, q.y + 1.6, true); q.x = 99; } } }
      continue;
    }
    if (q.k === "v") { if (!q.on) { if (G.boss === 2) { q.on = true; q.T = 0; q.x = G.B.x; q.y = G.B.y; q.z = G.B.z; q.tx = clamp(G.x + pick([-1, 1]) * 2.6, -4.2, 4.2); q.ty = clamp(G.y + rnd(-1.4, 1.4), -3, 3); G.winT = 4.4; } continue; } q.T += dt; const k = smooth(q.T / 2.7); q.x = mix(q.x, q.tx, 1 - Math.exp(-dt * 2)); q.y = mix(q.y, q.ty, 1 - Math.exp(-dt * 2)); q.z = mix(-58, 3, k); if (q.z > -3 && Math.hypot(q.x - G.x, q.y - G.y) < 2.2) catchStar(q); else if (q.T > 2.9) lostStar(q); continue; }
    if (z < -170) continue; [q.x, q.y] = starPos(q); if (!q.met && z > (q.k === "t" ? -56 - q.s + q.sp[0].s : -66)) meet(q, q.k === "t" ? z + q.s - q.sp[0].s : z);
    if (q.k === "g") for (const r of q.rk) { const a = r.orb + G.t * 1.05, d = 2.75 + .25 * Math.sin(G.t * 1.6); r.x = q.x + d * Math.cos(a); r.y = q.y + d * Math.sin(a); }
    if (q.k === "i") { if (!q.free) { if (q.ice.hit) { q.free = true; q.T = 0; burst(q.cx, q.cy, 60, 0xbfe8ff, 15, z); SND.play("frost"); pop("Лід розколото! Лови зорю", 0, 12, true); } else if (z >= 0) lostStar(q); continue; } q.T += dt; const k = smooth(q.T / 1.1); q.x = mix(q.cx, clamp(q.px + (q.cx > q.px ? -1.6 : 1.6), -4.2, 4.2), k); q.y = mix(q.cy, clamp(q.py, -3, 3), k); }
    if (q.k === "t") { for (const p of q.sp) if (!p.got && p.s > s0 - 1 && p.s <= G.s + 1 && reach(p.x, p.y, mu("drift") ? 2.8 : 2.3)) { p.got = true; q.c = (q.c || 0) + 1; burst(p.x, p.y, 14, 0x9fd0ff, 8); SND.play("ping", { step: q.c, vol: 1.3 }); if (q.c === needT(q)) pop(`${q.name}! Лови зорю`, 0, 12, true); } if ((q.c || 0) < needT(q)) { if (z >= 0) lostStar(q); continue; } }
    if (q.s > s0 - 1 && q.s <= G.s + 1 && reach(q.x, q.y, q.k === "g" ? 1.85 : 2.3)) catchStar(q); else if (z > 2) lostStar(q);
  }
}

// гравець женеться за зорею: м'яке доведення до кілець і бульбашок не втручається
const chasing = () => W.star.some(q => { if (q.done) return false; const z = G.s - q.s; return q.on ? q.z > -30 : q.k === "t" ? G.s > q.sp[0].s - 24 && z < 0 : z > -28 && z < 0 && Math.hypot(q.x - G.x, q.y - G.y) < 4.5; });

/* ---------- малюнок ---------- */
const starM = SCOL.map(c => { const m = new T3.Mesh(new T3.PlaneGeometry(1, 1), shader({ c: { value: new T3.Color(c.c) }, g: { value: 0 } }, "uniform vec3 c;uniform float g;void main(){vec2 q=(u-.5)*2.;float r=length(q),a=atan(q.y,q.x);float n=fb(q*5.+t*.5);float core=smoothstep(.20,.13,r)*(.85+.4*n);float cor=exp(-max(r-.15,0.)*mix(8.,12.,n))*.95;float ry=pow(abs(cos(a*2.+.2*sin(t*.7))),60.)*exp(-r*2.7)+.55*pow(abs(cos(a*2.+.785)),80.)*exp(-r*4.6);vec3 k1=mix(c,vec3(1.),core*.75);vec3 o=k1*core*1.5+c*cor+mix(c,vec3(1.),.4)*ry*(.75+.25*sin(t*3.));o=mix(o,vec3(dot(o,vec3(.33))),g*.75)*(1.-g*.45);gl_FragColor=vec4(o*k*smoothstep(1.,.72,r),1.);}", { blending: T3.AdditiveBlending })); m.visible = false; m.renderOrder = 3; S.add(m); return m; });
// брила льоду, крізь яку світить зоря
const iceG = new T3.IcosahedronGeometry(1, 1); { const P = iceG.attributes.position, m = {}; for (let i = 0; i < P.count; i++) { const k = [P.getX(i), P.getY(i), P.getZ(i)].map(v => v.toFixed(2)).join(), f = m[k] = m[k] || rnd(.84, 1.16); P.setXYZ(i, P.getX(i) * f, P.getY(i) * f, P.getZ(i) * f); } iceG.computeVertexNormals(); }
const iceM = new T3.Group(); for (const [sd, o] of [[T3.BackSide, .5], [T3.FrontSide, .42]]) { const m = new T3.Mesh(iceG, std({ color: 0xa9dcff, emissive: 0x4fa8e8, emissiveIntensity: .35, roughness: .05, metalness: .35, flatShading: true, transparent: true, opacity: o, side: sd, depthWrite: false })); m.renderOrder = sd === T3.BackSide ? 2 : 4; iceM.add(m); } iceM.visible = false; S.add(iceM);
const ghostM = glowS(0xffffff, 2.4, 0); ghostM.visible = false; S.add(ghostM); const spkC = cloud(24, 3.2); spkC.m.material.map = starT;
const linG = new T3.BufferGeometry(), linP = new T3.BufferAttribute(new Float32Array(60), 3); const linC = new T3.BufferAttribute(new Float32Array(60), 3); linG.setAttribute("position", linP); linG.setAttribute("color", linC); const linM = new T3.LineSegments(linG, new T3.LineBasicMaterial({ vertexColors: true, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); linM.frustumCulled = false; S.add(linM);
function starDraw(dt, t, X, Y) {
  for (const m of starM) m.visible = false; ghostM.visible = iceM.visible = false; let n = 0, e = 0; const fly = (mode === "fly" || mode === "pick") && G.mode === "lvl" && G.tun <= 0;
  if (fly) for (const q of W.star) { const free = q.k === "r" || q.k === "b" || q.k === "v", z = free ? q.z : G.s - q.s, had = maskOf(G.lvl) & 1 << q.i && !(G.stGot & 1 << q.i);
    if (q.k === "t" && !q.done) { let last = null; for (const p of q.sp) { const pz = G.s - p.s; if (pz < 16 && pz > -170 && n < 24) { const b = p.got ? .55 : (.75 + .25 * Math.sin(t * 8 + p.s)) * smooth((pz + 170) / 40); spkC.p.setXYZ(n, X(p.x, pz), Y(p.y, pz), pz); spkC.c.setXYZ(n++, .35 * b, .72 * b, 1.1 * b); } if (last && pz > -170 && e < 18) { const lz = G.s - last.s, k = p.got && last.got ? .9 : .28 * smooth((pz + 170) / 50); linP.setXYZ(e, X(last.x, lz), Y(last.y, lz), lz); linC.setXYZ(e++, .62 * k, .82 * k, k); linP.setXYZ(e, X(p.x, pz), Y(p.y, pz), pz); linC.setXYZ(e++, .62 * k, .82 * k, k); } last = p; } }
    if (q.done || free && !q.on || q.k === "t" && (q.c || 0) < needT(q) || z > 9 || z < -175) continue; const m = starM[q.i], u = m.material.uniforms, ice = q.k === "i" && !q.free; if (free || z > -170) { const [x, y] = free || q.k === "i" && q.free ? [q.x, q.y] : starPos(q); let k = smooth((z + 175) / 40); if (q.k === "b") k *= smooth(q.n / .22) * smooth(([1.15, 1.02, .92, .84][wd()] - q.n) / .12); if (ice) k *= .55 + .25 * Math.sin(t * 5); m.visible = true; m.position.set(X(x, z), Y(y, z), z); m.quaternion.copy(cam.quaternion); m.scale.setScalar((ice ? 6.4 : 8) * (1 + .05 * Math.sin(t * 4 + q.i))); u.t.value = t + q.i * 7; u.k.value = k; u.g.value = had ? 1 : 0; if (ice) { iceM.visible = true; iceM.position.copy(m.position); iceM.rotation.set(t * .3, t * .4, 0); iceM.scale.setScalar(2.05 * smooth((z + 175) / 40)); } if (!ice && z > -45 && Math.random() < dt * 26) Object.assign(SP[spi++ % 320], { x: x + rnd(-.3, .3), y: y + rnd(-.3, .3), z, vx: rnd(-.8, .8), vy: rnd(-.8, .8), vz: rnd(4, 12), l: rnd(.5, .9), c: SCOL[q.i].c }); }
    if (q.k === "r" && q.on) for (let j = 0; j < q.d && n < 24; j++) { const a = t * 2.4 + j * 6.283 / q.d; spkC.p.setXYZ(n, q.x + 1.25 * Math.cos(a), q.y + 1.25 * Math.sin(a), q.z); const c = SCOL[q.i].c; spkC.c.setXYZ(n++, (c >> 16) / 300, (c >> 8 & 255) / 300, (c & 255) / 300); }
    if (q.k === "b" && q.on && q.n < .45 && q.z > -30) { ghostM.visible = true; ghostM.position.set(q.nx, q.ny, q.z); ghostM.material.color.set(SCOL[q.i].c); ghostM.material.opacity = .85 * (1 - q.n / .45) * (.6 + .4 * Math.sin(t * 30)); } }
  spkC.m.geometry.setDrawRange(0, n); spkC.p.needsUpdate = spkC.c.needsUpdate = true; linM.visible = e > 0; linG.setDrawRange(0, e); linP.needsUpdate = linC.needsUpdate = true;
}

/* ---------- екрани ---------- */
const svgStar = "M12 1.8l2.9 6.6 7.1.7-5.4 4.7 1.6 7L12 17.1 5.8 20.8l1.6-7L2 9.1l7.1-.7z";
const starIcon = (i, on) => { const e = el("i", "sc" + (on ? " on" : "")); e.style.setProperty("--c", SCOL[i].css); e.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${svgStar}"/></svg>`; return e; };
// перед польотом: три плитки, натиск показує, як упіймати
function starChips(i) {
  const box = el("div", "chips"), tip = el("p", "chtip"); [...LSTAR[i]].forEach((k, j) => { const has = maskOf(i) & 1 << j, b = el("button", "chip" + (has ? " has" : "")); b.style.setProperty("--c", SCOL[j].css); b.append(starIcon(j, has)); const t = el("b", "", SK[k].n[0].toUpperCase() + SK[k].n.slice(1)); b.append(t, el("small", "", has ? "упіймано" : "схована")); b.setAttribute("aria-label", `${SCOL[j].n} зоря, ${SK[k].n}. ${SK[k].h}`); b.onclick = () => { const on = b.classList.contains("sel"); box.querySelectorAll(".chip").forEach(c => c.classList.remove("sel")); tip.textContent = ""; if (!on) { b.classList.add("sel"); tip.textContent = SK[k].h; } }; box.append(b); });
  const first = [...LSTAR[i]].findIndex((k, j) => !(maskOf(i) & 1 << j)), w = el("div", "chw"); const h = el("p", "chh", "Три сховані зорі"); h.append(el("small", "", "упіймана — твоя назавжди")); w.append(h, box, tip); if (first >= 0) { box.children[first].classList.add("sel"); tip.textContent = SK[LSTAR[i][first]].h; } return w;
}
const starRow = i => { const d = el("div", "strow"); d.append(...[0, 1, 2].map(j => starIcon(j, maskOf(i) & 1 << j)), el("span", "", maskOf(i) === 7 ? "Усі три зорі твої" : "Тут сховано три зорі")); return d; };
const starEnd = i => [0, 1, 2].map(j => starIcon(j, maskOf(i) & 1 << j));
const starLeft = i => [...LSTAR[i]].map((k, j) => maskOf(i) & 1 << j ? null : `${SCOL[j].n.toLowerCase()}, ${SK[k].n}`).filter(Boolean);
function starHud() { const lv = G.mode === "lvl", e = $("st3h"); css("st3h", "display", lv ? "flex" : "none"); if (!lv) return; const k = `${G.lvl}|${maskOf(G.lvl)}|${G.stGot}`; if (TX.st3h === k) return; TX.st3h = k; e.replaceChildren(...[0, 1, 2].map(j => { const s = starIcon(j, maskOf(G.lvl) & 1 << j); if (G.stGot & 1 << j) s.classList.add("now"); return s; })); }
