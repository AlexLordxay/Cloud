// «Політ зорі»: перший світ. Кожен рівень — про одне: зайвого на дорозі нема, напруга росте, а наприкінці — найсильніший момент.
// Опис рівня — у LEVELS (поле one): rk — каміння [рідше, густіше], fin — де починається фінал, cl — його назва, fv — на скільки тоді швидше, set — куди летимо (планета попереду),
// k — про що розповідаємо (know.js), ask — де брами, dg — через скільки дороги каміння летить просто на слід (на початку й у кінці), dk — яке, au/km — відстань до Сонця або Землі на початку й у кінці, ab — балони [де, який], sl — до якого місця лежать сховані зорі, o — рядки кінцевої сцени (story.js).
"use strict";
const oneOf = p => p.mode === "lvl" && !p.home && LEVELS[p.lvl].one ? LEVELS[p.lvl].one : null, one = () => G && G.plan ? oneOf(G.plan) : null;

/* ---------- планета, до якої летиш ---------- */
for (const p of PL) p.b0 = [Math.abs(p.g.position.x), p.g.position.y, p.m && p.m.material.color ? p.m.material.color.clone() : null];
function setPlanets(plan) {
  for (const p of PL) { p.g.position.x = (p.side || 0) * p.b0[0]; p.g.position.y = p.b0[1]; p.g.scale.setScalar(1); p.flip = false; p.set = null; if (p.b0[2]) p.m.material.color.copy(p.b0[2]); } const o = oneOf(plan); if (!o) return;
  for (const p of PL) p.s = null; for (const q of o.set || []) { const p = ZONES[q.id]; p.s = q.at !== undefined ? END * q.at : END + q.d; p.set = q; p.g.scale.setScalar(q.k); p.g.position.x = q.x; p.g.position.y = q.y; if (q.dim && p.b0[2]) p.m.material.color.multiplyScalar(q.dim); }
}

/* ---------- траса ---------- */
const cutFrom = (a, s, e = 1e9) => { for (let i = a.length - 1; i >= 0; i--) if (a[i].s > s && a[i].s < e) a.splice(i, 1); }, putIn = (l, a) => { l.push(...a); l.sort((p, q) => p.s - q.s); };
// ріка пилу: кілька пасом, що обвивають шлях
const river = (path, a, b, n = 3, r = 1.35, st = 3.2) => { const o = []; for (let s = a; s < b; s += st) for (let j = 0; j < n; j++) { const p = path(s), w = s * .07 + j * 6.283 / n; o.push({ s: s + j * .9, x: clamp(p[0] + Math.cos(w) * r, -4.6, 4.6), y: clamp(p[1] + Math.sin(w) * r * .8, -3.8, 3.8) }); } return o; };
const trail = (path, a, b, st = 4.6) => { const o = []; for (let s = a; s < b; s += st) { const p = path(s); o.push({ s, x: p[0], y: p[1] }); } return o; };
// поле каміння з вільною смугою довкола шляху
function field(path, mk, a, b, g0, g1, free, r0 = .7, r1 = 1.5, o = {}) { const l = []; for (let s = a; s < b; s += mix(g0, g1, (s - a) / (b - a)) * rnd(.7, 1.3)) { const p = path(s), r = rnd(r0, r1); let x, y, j = 0; do { x = rnd(-6.4, 6.4); y = rnd(-5.4, 5.4); } while (Math.hypot(x - p[0], y - p[1]) < r + free && ++j < 40); if (j < 40) l.push(mk(s, x, y, r, Object.assign({ evt: 1, vx: rnd(-.06, .06), vy: rnd(-.05, .05) }, o))); } return l; }
// каміння, що перетинає саме слід пилу: хто летить, не дивлячись, — уріжеться. Новачкові (помічник) трапляється рідко
const dgGap = g => g * (1 + 2.6 * sv.aid) / HT(), DGK = { ice: { ice: true }, met: { met: 1 }, sat: { sat: true } };
function danger(T, a, b, g0, g1, kind) {
  const o = [], skip = s => T.ask.some(q => s > q.s - 150 && s < q.s + 16) || T.gate.some(q => Math.abs(q.s - s) < (q.ice ? 13 : 9));
  for (let s = a + rnd(.3, .9) * dgGap(g0); s < b; s += dgGap(mix(g0, g1, clamp((s - a) / (b - a), 0, 1))) * rnd(.7, 1.3)) { let v = s, n = 0; while (skip(v) && n++ < 30) v += 6; if (v > b || n > 29) continue; const p = T.path(v), w = rnd(0, 6.283), k = rnd(.09, .2); o.push(T.mk(v, clamp(p[0] + rnd(-.5, .5), -4.6, 4.6), clamp(p[1] + rnd(-.4, .4), -3.9, 3.9), rnd(.8, 1.25), Object.assign({ evt: 1, dgr: 1, vx: Math.cos(w) * k, vy: Math.sin(w) * k }, DGK[kind]))); } return o;
}
function oneBuild(T, o) {
  const { dust, rock, gate, gem, bub, path, mk, wall } = T, F = END * o.fin; for (const [u, t] of o.ab || []) { const s = END * u, p = path(s); bub.push({ s, x: clamp(p[0] + pick([-1, 1]) * 1.9, -4.4, 4.4), y: clamp(p[1] + rnd(-.8, .8), -3.3, 3.3), t, evt: 1 }); }
  if (o.ask && oneAsk(T, END * o.ask)) ; if (o.w === "light") { cutFrom(dust, F); cutFrom(rock, F); dust.push(...river(path, F + 6, END + 30)); }
  if (o.w === "gems") { gem.length = 0; cutFrom(rock, F); cutFrom(dust, F); dust.push(...trail(path, F, END, 9)); const add1 = (s, k) => { const p = path(s); gem.push({ s, x: clamp(p[0] + rnd(-k, k), -4.6, 4.6), y: clamp(p[1] + rnd(-k * .6, k * .6), -3.4, 3.4), v: rnd(.02, .06) }); }; for (let s = 150; s < F; s += mix(30, 14, s / F)) { const a = END * o.ask; if (T.ask.length && s > a - 60 && s < a + 12) continue; add1(s, 2.6); const g = gem[gem.length - 1]; if (s > a && Math.random() < .6) { const w = rnd(0, 3.14); for (const q of [-1, 1]) { const r = rnd(.7, 1.05); rock.push(mk(s + q * 2, g.x + Math.cos(w) * q * (r + 1.3), g.y + Math.sin(w) * q * (r + 1.3), r, { ice: true, evt: 1 })); } } } for (let s = F + 14; s < END - 40; s += 4.4) add1(s, 3.2); const p = path(END - 12); gem.push({ s: END - 12, x: p[0] * .3, y: p[1] * .3, v: 0, big: 1 }); }
  if (o.w === "rings") { let s = 170; const q = [], a = END * o.ask, put = (s, dx = 0, dy = 0) => { q.push(s); wall(s, dx, dy); }; for (let i = 0; i < 7; i++) { put(s); s += 94 - 4 * i; }
    // далі стіни йдуть парами: за першою одразу друга, а отвір у ній зсунуто
    s = Math.max(s, a + 128); for (let n = 0; s < END - 110; n++) { put(s); const w = rnd(0, 6.283), d = mix(1.9, 2.7, clamp(n / 4, 0, 1)), p = path(s), x1 = clamp(p[0], -3.9, 3.9), y1 = clamp(p[1], -3.2, 3.2), dx = x1 > 0 ? -d * Math.abs(Math.cos(w)) - .5 : d * Math.abs(Math.cos(w)) + .5, dy = clamp(d * Math.sin(w) * .7, -3 - y1, 3 - y1), g = 34; cutFrom(dust, s + 3, s + g + 20); for (let j = 1; j < 11; j++) { const k = smooth((j - 1) / 7), c = path(s + g); dust.push({ s: s + j * 4.6, x: mix(x1, clamp(c[0] + dx, -3.9, 3.9), k), y: mix(y1, clamp(c[1] + dy, -3.2, 3.2), k) }); } put(s + g, dx, dy); s += g + mix(86, 66, clamp(n / 5, 0, 1)); } cutFrom(dust, q[q.length - 1] + 8); dust.push(...river(path, q[q.length - 1] + 14, END + 30, 4, 1.7)); G1.wl = q; }
  if (o.w === "moon") { let s = 150, n = 0, l = null; const a = END * o.ask; while (s < END - 46) { if (T.ask.length && s > a - 62 && s < a + 40) { s = a + 44; l = null; } const p = path(s), q = Math.max(50, 86 - 2 * n), w = clamp((n - 9) / 7, 0, 1) * 1.7 * (n % 2 ? 1 : -1), g = { s, x: clamp(p[0] + w, -4, 4), y: clamp(p[1] + w * .5, -3.1, 3.1), moon: true }; gate.push(g); if (l) for (let v = l.s + 7; v < s - 5; v += 5) { const k = smooth((v - l.s) / (s - l.s)); dust.push({ s: v, x: mix(l.x, g.x, k), y: mix(l.y, g.y, k) }); } l = g; s += q; n++; } }
  if (o.w === "race") { cutFrom(dust, F); dust.push(...river(path, F + 4, END, 2, 1.1)); for (const u of [.86, .93]) { const p = path(END * u); gate.push({ s: END * u, x: p[0], y: p[1] }); } gate.push({ s: END - 3, x: 0, y: 0, fl: 1 }); }
  if (o.w === "moon") moonRocks(T, o); else if (o.dg) rock.push(...danger(T, o.w === "rings" ? 200 : 130, o.w === "comet" ? 240 : o.w === "probe" ? 300 : o.w === "ship" ? 185 : o.w === "light" ? F - 10 : END - 46, ...o.dg, o.dk));
}
// брами-запитання: звільняємо перед ними дорогу; T — те, з чого будується траса
function oneAsk(T, s) { const a = askNew(s, lvOf(T)); if (!a) return false; T.ask.push(a); for (const k of ["rock", "gem", "bub"]) { const l = T[k], m = l.filter(q => askFree(q, s)); l.length = 0; l.push(...m); } cutFrom(T.dust, s - 58, s + 8); T.dust.push(...askDust(s)); return true; }
const lvOf = T => T.lvl === undefined ? G.lvl : T.lvl;
// Місяць: спершу метеорити навскоси падають на поверхню, далі звідти віялом здіймається вибите каміння, а ближче до Землі — супутники й уламки
function moonRocks(T, o) {
  const { rock, mk, path, gate } = T, A = END * o.ask, B = END * .74, free = s => !T.ask.some(q => s > q.s - 150 && s < q.s + 16), lone = s => gate.every(g => Math.abs(g.s - s) > 9), far1 = (s, r) => { const a = rnd(0, 6.283), d = rnd(9, 24); rock.push(mk(s, Math.cos(a) * d, Math.abs(Math.sin(a)) * d * .8 + 2, r, { far: true, evt: 1, met: 1, vx: -.5, vy: -.62 })); };
  for (let s = 130; s < A; s += 11) far1(s, rnd(.4, .9)); rock.push(...danger(T, 150, A, 62, 48, "met").map(q => Object.assign(q, { vx: -rnd(.28, .42), vy: -rnd(.34, .5) })));
  for (let s = A + 60; s < B; s += dgGap(96) * rnd(.85, 1.15)) { if (!free(s)) continue; let v = s; while (!lone(v)) v += 4; const p = path(v), gap = rnd(-.5, .5), n = 6; T.fan.push({ s: v, x: p[0] }); for (let i = 0; i < n; i++) { const a = -1.25 + 2.5 * i / (n - 1); if (Math.abs(a - gap) < .34) continue; const x = clamp(p[0] + a * 3.1, -5.2, 5.2); rock.push(mk(v + rnd(-2, 2), x, clamp(p[1] + rnd(-1.5, 1.2), -3.9, 3.9), rnd(.6, 1.05), { evt: 1, dgr: 1, vx: a * .06, vy: rnd(.24, .36) })); } }
  for (let s = B; s < END - 50; s += rnd(13, 20) / HT() * (1 + sv.aid)) { const a = rnd(0, 6.283), d = rnd(2.6, 5), p = path(s); if (lone(s)) rock.push(mk(s, clamp(p[0] + Math.cos(a) * d, -5.4, 5.4), clamp(p[1] + Math.sin(a) * d, -4.4, 4.4), rnd(.9, 1.3), { evt: 1, sat: true, vx: rnd(-.05, .05), vy: rnd(-.04, .04) })); } rock.push(...danger(T, B, END - 50, 84, 60, "sat"));
}
let G1 = {};      // стан рівня першого світу: де фінал, чи його вже оголошено

/* ---------- правила ---------- */
// фінал починається з події (зонд ожив, комету спіймано, корабель узяв на борт): дорогу далі добудовуємо вже тепер, тому порожнього польоту нема
function oneGo(len, f) { G1.F = G.s + 46; for (const k of ["dust", "rock", "gem", "bub"]) W[k] = W[k].filter(q => q.s < G.s + 34 || q.far); END = G1.F + len;
  // ще не зустрінуті зорі переїжджають на нову дорогу
  const L = W.star.filter(q => !q.done && !q.on && q.s > G.s + 20 && q.s < 1e8); L.forEach((q, i) => q.s = G1.F + 50 + i * (len - 250) / Math.max(1, L.length - 1)); f(G1.F); const p = PL.find(p => p.set && p.set.d !== undefined); if (p) { G1.ps = p.s; G1.pe = END + p.set.d; } }
function oneStart() { G1 = { F: 0, cl: 0, lit: 1, disc: G.lvl > 1 ? 1 : 0, wl: G1.wl }; const o = one(); if (!o) return; G1.F = END * o.fin; if (o.w === "giant" && !nightM) setTimeout(() => nightM || nightMake(), 1200); }      // нічну Землю готуємо заздалегідь
function oneRules(dt) {
  const o = one(); if (!o || G.tun > 0) return; const path = W.path, mk = (s, x, y, r, q) => Object.assign({ s, x, y, r, k: Math.random() * RK | 0, ax: new T3.Vector3(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)).normalize(), w: rnd(-1.2, 1.2), vx: 0, vy: 0 }, q);
  if (o.w === "probe" && !G1.go && G.probes) { G1.go = 1; oneGo(860, F => { putIn(W.dust, trail(path, F - 20, END)); putIn(W.rock, field(path, mk, F, F + 330, 3.8 / HT(), 2.4 / HT(), 2.1)); putIn(W.rock, field(path, mk, F + 510, END - 40, 2.9 / HT(), 1.8 / HT(), 1.85, .7, 1.6, { vx: rnd(-.05, .05) })); oneAsk(W, F + 492); putIn(W.rock, danger(Object.assign({ mk }, { ask: W.ask, gate: W.gate, path }), F + 20, END - 50, 120, 74)); W.prb = W.prb.filter(p => p.got); }); }
  if (o.w === "comet" && !G1.go && G.comC) { G1.go = 1; oneGo(600, F => { G1.F = F + 168; putIn(W.dust, river(path, F + 170, END + 20, 3, 1.5)); if (!oneAsk(W, F + 140)) putIn(W.dust, trail(path, F, F + 168)); putIn(W.rock, danger({ mk, ask: W.ask, gate: W.gate, path }, F + 180, END - 50, 84, 56, "ice")); const e = { k: "com", s: G.s, e: END + 900, on: true, done: true, ld: 2, x: G.x, y: G.y, got: 0, need: 1, rid: 1, h: 0, q: 1 }; W.ev.push(e); G1.com = e; }); }
  if (o.w === "ship" && !G1.go && G.ride) { G1.go = 1; G.ride.t = G.ride.max = 999; G.ride.hp = 4; oneGo(1260, F => { putIn(W.dust, trail(path, F - 20, END, 6)); putIn(W.rock, field(path, mk, F, END - 30, 6 / HT(), 1.9 / HT(), .5, .8, 2).filter(r => !W.star.some(q => Math.abs(q.s - r.s) < 9 && Math.hypot(q.cx - r.x, q.cy - r.y) < r.r + 3.4))); oneAsk(W, F + 620); W.ship = W.ship.filter(h => h.got); }); }
  if (G1.pe && G1.ps !== G1.pe) { const p = PL.find(p => p.set && p.set.d !== undefined); G1.ps = mix(G1.ps, G1.pe, 1 - Math.exp(-dt * .9)); p.s = G1.ps; }
  const on = G.s > G1.F && G1.F && (!o.dyn || G1.go); if (on && !G1.said) { G1.said = 1; if (o.cl) { card(o.cl, ""); SND.play("zone", { semi: 5 }); G.pulse = 1.6; G.shake = Math.max(G.shake, .3); } } G1.cl = mix(G1.cl, on ? 1 : 0, 1 - Math.exp(-dt * 1.6));
  if (o.w === "light") { G1.lit = mix(G1.lit, .2 + .55 * smooth(G.eaten / 40) + .35 * G1.cl, 1 - Math.exp(-dt * 2)); if (on && (G1.fl = (G1.fl || 0) - dt) <= 0) { G1.fl = 1.5; G.shk.push({ z: 0, x: G.x, y: G.y, end: -60 }); G.pulse = 1.5; } }
  // велетень не тікає: дорога довшає, поки його не розколото
  if (o.w === "giant" && G.boss === 1 && G.s > END - 330) { const a = END - 30, b = a + 220, B = []; END += 220; LEG += 220; for (const p of PL) if (p.set && p.s !== null) p.s += 220; for (let s = a + 20; s < b; s += 46) { const p = path(s); B.push({ s, x: p[0], y: p[1], t: "bolt" }); } putIn(W.bub, B); putIn(W.dust, trail(path, a, b)); putIn(W.rock, field(path, mk, a, b, 26, 24, 1.9)); }
  if (o.w === "storm") { G.fogC = 1; G.fog = .62 * smooth((G.s - 130) / 120) * smooth((END - 40 - G.s) / 70); G1.flash = Math.max(0, (G1.flash || 0) - dt * 3); }
}
// гроза: блискавки частішають, у фіналі б'ють парами — одна в героя, друга поруч
const stormT = () => G.s > END - 110 || askNow() ? 2 + 7 * !askNow() : (1 - .2 * sv.hot) * (G.s > G1.F ? 2 : mix(3.5, 2.7, clamp(G.s / G1.F, 0, 1)));
// хто летить легко (sv.hot), тому густіше й швидше; новачкові (помічник) — навпаки
const HT = () => 1 + .5 * sv.hot * (1 - sv.aid), speed1 = () => { const o = one(); return o ? G1.cl * (o.fv || 0) + (o.w === "race" ? 0 : 2 * (1 - G.aid) + 3 * sv.hot * (1 - G.aid)) - (askNow() ? 2.5 : 0) : 0; };
// після рівня: чисто й легко — наступні сміливіші; багато ударів чи поразка — спокійніші
function hotLearn(win) { sv.hot = clamp(sv.hot + (!win ? -.3 : G.tch <= 1 ? .2 : G.tch >= 5 ? -.12 : 0), 0, 1); }

/* ---------- малюнок ---------- */
const amb = S.children.find(o => o.isAmbientLight), SUN0 = sun.intensity, AMB0 = amb.intensity;
// лист «Вояджера»: золота платівка, що летить поруч із героєм
const disc = new T3.Group(), groove = canvasTex(256, 256, (g, w) => { const c = w / 2; g.fillStyle = "#b9822a"; g.fillRect(0, 0, w, w); for (let r = 46; r < 126; r += 4) { g.strokeStyle = (r / 4 | 0) % 5 === 0 ? "rgba(50,28,2,.95)" : r % 8 ? "rgba(90,55,8,.6)" : "rgba(255,232,160,.55)"; g.lineWidth = (r / 4 | 0) % 5 === 0 ? 5 : 1.6; g.beginPath(); g.arc(c, c, r, 0, 7); g.stroke(); } g.fillStyle = "#4a2c06"; g.beginPath(); g.arc(c, c, 42, 0, 7); g.fill(); g.fillStyle = "#f0d490"; g.beginPath(); g.arc(c, c, 34, 0, 7); g.fill(); g.fillStyle = "#3a2608"; g.beginPath(); g.arc(c, c, 8, 0, 7); g.fill(); });
{ const m = std({ map: groove, metalness: .55, roughness: .28, emissive: 0x6a4208, emissiveIntensity: .22 }), e = std({ color: 0xc08a28, metalness: .6, roughness: .3 }), d = new T3.Mesh(new T3.CylinderGeometry(.36, .36, .03, 56), [e, m, m]); d.rotation.x = H; disc.add(d, glowS(0xffc860, 1.3, .2)); disc.visible = false; S.add(disc); } const DP = [0, 0];
// далеке Сонце й блакитна цятка біля нього
const farSun = new T3.Mesh(new T3.PlaneGeometry(1, 1), shader({}, "void main(){vec2 q=(u-.5)*2.;float r=length(q),a=atan(q.y,q.x);float c=exp(-r*r*900.)*1.6+exp(-r*17.)*.9+exp(-r*5.)*.16;float y=(pow(abs(cos(a+.3)),240.)+pow(abs(sin(a+.3)),240.)*.8+pow(abs(cos(a*1.+1.08)),300.)*.5)*exp(-r*5.5)*.55;gl_FragColor=vec4((vec3(1.,.93,.80)*c+vec3(1.,.86,.66)*y)*k*smoothstep(1.,.7,r),1.);}", { blending: T3.AdditiveBlending })), dot = glowS(0x6fb4ff, 7, 0); farSun.visible = dot.visible = false; S.add(farSun, dot);
function oneDraw(dt, t) {
  const o = one(), live = o && mode !== "start", lit = live ? CN.k === "in" ? CN.lit : G1.lit : 1, fl = live ? G1.flash || 0 : 0; sun.intensity = SUN0 * lit + 2.2 * fl; amb.intensity = AMB0 * (.45 + .55 * lit) + .8 * fl; farSun.visible = dot.visible = false;
  if (live && o.sun) { farSun.visible = true; farSun.position.set(cam.position.x * .9 + o.sun[0], cam.position.y * .9 + o.sun[1], -760); farSun.quaternion.copy(cam.quaternion); farSun.scale.setScalar(620); farSun.material.uniforms.k.value = .9; const k = CN.k === "out" && o.w === "probe" ? smooth((CN.t - .8) / 1.6) : 0; if (k) { dot.visible = true; dot.position.set(farSun.position.x - 58, farSun.position.y - 20, -740); dot.material.opacity = k; dot.scale.setScalar(34 + 6 * Math.sin(t * 3)); } }
  // платівка пливе поруч і хилиться на поворотах
  const has = live && G1.disc && !G.ride && (mode !== "end" || CN.k === "out") && G.tun <= 0; disc.visible = !!has; if (!has) { DP[0] = G.x + 1.6; DP[1] = G.y - 1; } else { const e = 1 - Math.exp(-dt * 5.5), q = mode === "fly" ? 1 : 0; DP[0] = mix(DP[0], G.x + 1.6 + .12 * Math.sin(t * .9), e); DP[1] = mix(DP[1], G.y - .95 + .18 * Math.sin(t * 1.3), e); disc.position.set(DP[0], DP[1], .3); disc.rotation.set(.35 + .25 * Math.sin(t * 1.1) - (G.ty - G.y) * .2, .5 * Math.sin(t * .8) + (G.tx - G.x) * .25 * q, t * .9); }
  // Земля сходить над краєм Місяця
  if (live && o.w === "moon") { const p = ZONES.earth; p.g.position.y = mix(-420, 26, smooth((G.s / END - .42) / .5)); }
  // удар об Місяць: спалах на поверхні й фонтан пилу
  if (live && mode === "fly") for (const f of W.fan || []) { const z = G.s - f.s; if (z > -6 || z < -125) continue; if (!f.b) { f.b = 1; burst(f.x, -9, 26, 0xfff2d8, 10, z); SND.play("bosshit", { vol: .25, semi: -3 }); } for (let i = 0; i < 2; i++) if (Math.random() < dt * 45) Object.assign(SP[spi++ % 320], { x: f.x + rnd(-1.6, 1.6), y: -9, z: z + rnd(-3, 3), vx: rnd(-4, 4), vy: rnd(10, 21), vz: G.v * .7, l: rnd(.8, 1.3), c: Math.random() < .5 ? 0xc9c0b2 : 0x8f877c }); }
  // «Вояджер» веде крізь каміння
  if (live && o.w === "probe" && G1.go && !G.prb && mode !== "pick") { const z = CN.k === "out" ? -13 + CN.off * .25 : -mix(5, 15, smooth((G.s - G1.F + 46) / 40)), p = W.path(G.s - z), b = prbB.vg2 || setProbe("vg2"); prbG.visible = true; const w = CN.k === "out" ? 1 : 0, e = 1 - Math.exp(-dt * 4); G1.vx = mix(G1.vx === undefined ? prbG.position.x : G1.vx, w ? -3.4 : p[0], e); G1.vy = mix(G1.vy === undefined ? prbG.position.y : G1.vy, w ? 2.6 : p[1], e); prbG.position.set(G1.vx, G1.vy, z); prbG.rotation.set(.4, .5 + .2 * Math.sin(t * .6), .15 + .1 * Math.sin(t)); prbG.scale.setScalar(1.1); b.l.material.color.set(0x50c8ff); b.l.material.opacity = .7 + .3 * Math.sin(t * 5); }
}
