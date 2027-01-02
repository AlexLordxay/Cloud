// «Політ зорі»: підсилення зі станції складаються. Те саме, узяте вдруге, сильніше, а найвищий щабель робить щось нове й має свою назву.
// Самі підсилення, їхні щаблі й описи — у CARDS (data.js); тут — що вони роблять і як їх пропонує станція.
"use strict";
const CBY = Object.fromEntries(CARDS.map(c => [c.id, c])), topCard = (c, n) => !!c.x && n >= c.m, topOn = id => topCard(CBY[id], card1(id));
const ECHO = [0, 80, 60, 60], DRT = 14, RISK = [1, 1.5, 2, 3], WARM = [1, .5, .25, 0];      // пилинок на відлуння, секунд до нового захисту супутника, пилу за ризик, сила стихій
const roman = n => ["", "I", "II", "III"][n] || "";

/* ---------- вибір на станції ---------- */
// щоб було що складати, одне з трьох (інколи два) — з тих, які вже є
function cardDeal() {
  const heal = CBY.heal, open = CARDS.filter(c => c !== heal && card1(c.id) < c.m), own = mixed(open.filter(c => card1(c.id))), neu = mixed(open.filter(c => !card1(c.id))), n = G.light < G.max * .6 && Math.random() < .5 ? 2 : 3, two = Math.random() < .35, l = own.splice(0, two ? 2 : 1);
  while (l.length < n && neu.length) l.push(neu.shift()); while (l.length < n && own.length) l.push(own.shift()); const r = mixed(l); if (r.length < 3) r.push(heal); return r;      // усе інше вже взято — завжди лишається «Повне світло»
}
function cardBtn(c, done) {
  const n = card1(c.id), top = topCard(c, n + 1), b = el("button", "pcard" + (top ? " top" : n && c.x ? " up" : "")), t = el("div"), h = el("b", "", top ? c.x : c.n); b.append(ico(c.id, 64));
  if (c.x) { const p = el("i", "pip"); for (let i = 0; i < c.m; i++) p.append(el("i", i < n ? "on" : i === n ? "new" : "")); h.append(p); } if (n && c.x) t.append(el("small", "", top ? `${c.n}: найвищий щабель` : "Візьми ще раз — буде сильніше")); t.append(h, el("span", "", c.l[Math.min(n, c.l.length - 1)])); if (n && c.x && !top) t.prepend(h); b.append(t); b.onclick = () => { cardTake(c); done(c, top); }; return b;
}
function cardTake(c) {
  const n = G.c[c.id] = card1(c.id) + 1; G.picked++; if (c.id === "heal") { if (n > 1) { G.maxUp += 10; G.max += 10; } G.light = G.max; } if (c.id === "pack") G.ch += 4; if (c.id === "drone") G.dr.push(0); if (c.id === "spark" && n >= 2) G.phx = 1; if (topCard(c, n)) st1("tops");
}
// найвищий щабель — подія: коли гра рушить далі, герой спалахує
function topShow(c) { card(c.x + "!", c.l[c.l.length - 1]); burst(G.x, G.y, 110, 0xffd88a, 18); G.pulse = 2; G.shake = Math.max(G.shake, .5); glare("#ffeebf", .45, .8); SND.play("win", { vol: .7 }); SND.play("power", { step: 2 }); if (navigator.vibrate) try { navigator.vibrate([30, 40, 70]); } catch {} }
const stackText = () => CARDS.filter(c => c.x && card1(c.id)).map(c => { const n = card1(c.id); return topCard(c, n) ? c.x : c.n + (n > 1 ? " " + roman(n) : ""); }).join(", ");

/* ---------- що роблять щаблі ---------- */
const ring1 = d => { G.shk.push({ z: 0, x: G.x, y: G.y, d, end: -48 }); G.pulse = 1.6; SND.play("gust", { semi: 2, vol: .8 }); };      // ударна хвиля; d — лишає від каміння пил
function echoFire() { shoot(); if (topOn("echo")) ring1(1); }
// усе цінне довкола летить до героя
function lureAll(r, dt) { const k = 1 - Math.exp(-dt * 7); for (const l of [W.gem, W.bub, W.cap]) for (const o of l) { if (o.s > G.s + 16) break; if (o.got || o.h || o.s < G.s - 1) continue; if (Math.hypot(o.x - G.x, o.y - G.y) < r) { o.x = mix(o.x, G.x, k); o.y = mix(o.y, G.y, k); } } }
const droneAt = i => { const a = clock * 1.9 + i * 6.283 / Math.max(1, G.dr.length); return [G.x + Math.cos(a) * 1.75, G.y + Math.sin(a) * 1.75, .2]; };
function stackRules(dt) {
  if (topOn("warm")) heal(dt); if (topOn("pull")) lureAll(5, dt);
  if (topOn("drone") && (G.drT -= dt) <= 0) { const i = G.dr.findIndex(t => !t); G.drT = i >= 0 && strike(droneAt(i), 1, false, 30) ? 4.5 : .3; }
  // «Чуття»: перед самим ударом час на мить сповільнюється
  if (topOn("slow") && (G.btC = Math.max(0, G.btC - dt)) <= 0 && !G.inv && !G.star && !G.slow) for (const q of W.rock) { const z = G.s - q.s; if (z > -3) continue; if (z < -G.v * .6) break; if (q.far || q.hit || q.cage || Math.hypot(q.x - G.x, q.y - G.y) > q.r * .85 + .6) continue; G.bt = 1.1; G.btC = 10; SND.play("hole", { vol: .35, semi: 7 }); say("Чуття! Ухиляйся", 3); break; }
}
