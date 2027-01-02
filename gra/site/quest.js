// «Політ зорі»: пригоди на рівнях — перегони, втеча, охорона зонда; показ цілі в польоті.
"use strict";
const lvNow = () => G && G.mode === "lvl" ? LEVELS[G.lvl] : null, RB = () => (20 + .2 * G.lvl) * (1 - .14 * G.aid);      // звичайна швидкість рівня
const RIVAL = 5.6, CHASE = 5.4;      // на скільки суперник і переслідувач швидші за того, хто не ловить пил; далі вони підлаштовуються, щоб боротьба тривала до кінця
function questReset() { const l = lvNow(); G.run = !!l && !!AIM[l.a].run; G.guard = !!l && l.a === "guard"; G.cq = l && (l.a === "smash" || l.a === "combo") ? .4 : 1; G.rv = l && l.a === "race" ? 24 : 0; G.gap = l && l.a === "escape" ? 60 : 0; if (G.guard) { G.ch = chFree(); setProbe(l.prb); } if (G.cq < 1) G.nextCom = comNeed(); }
const guardAt = s => { const p = W.path(s); return [clamp(p[0] * .9, -4, 4), clamp(p[1] * .9, -3, 3)]; };
// камені, що летять просто в зонд: палають, щоб їх було видно здалеку
function guardRocks(T) { for (let s = 185, n = 0; s < END - 50; s += rnd(46, 58) + (n++ < 2 ? 26 : 0)) { const p = T.path(s), px = clamp(p[0] * .9, -4, 4), py = clamp(p[1] * .9, -3, 3), a = rnd(0, 6.283), v = rnd(.13, .20), vx = Math.cos(a) * v, vy = Math.sin(a) * v; T.guards.push(T.mk(s, px + 13 * vx, py + 13 * vy, rnd(.8, 1.05), { evt: 1, met: 1, grd: 1, vx, vy })); } }
const lose = why => { if (revAsk(why)) return; G.why = why; finish(false); };
function questRules(dt, s0) {
  G.x5t = G.mul >= 5 ? G.x5t + dt : 0; G.x5m = Math.max(G.x5m, G.x5t); const l = lvNow(); if (!l) return; const A = AIM[l.a], z = ZS[Math.max(0, G.zone)];
  if (G.run) G.rush *= Math.exp(-dt * .3);
  if (l.a === "race" && G.s > 30) { const d0 = G.s - G.rv; const nr = G.rnN || 0; if (nr < 2 && G.rv > END * (nr ? .78 : .42) && d0 > (nr ? 12 : 6) + 30 * G.aid) { G.rnN = nr + 1; G.rn = 3.4; pop(`«${shName(l.rv)}» вмикає форсаж!`, 0, 12, true); SND.play("nitro", { vol: .5 }); } G.rn = Math.max(0, (G.rn || 0) - dt); const rb = G.rn > 0 ? 9 : 0; G.rv += (RB() + rb + RIVAL + (l.ez || 0) + clamp(d0 * .035, -1.7, 1.9 + 2 * G.nitN)) * dt; const d = G.s - G.rv; G.rt = Math.max(0, (G.rt || 0) - dt); if (!G.rt && d0 < 0 && d >= 0) { G.rt = 3; pop("Обігнав!", G.x, G.y + 2.2, true); SND.play("gate", { semi: 6 }); } if (!G.rt && d0 >= 0 && d < 0) { G.rt = 3; pop(`«${shName(l.rv)}» попереду! Лови пил`, G.x, G.y + 2.2, true); SND.play("warn"); } if (G.rv >= END) return lose(`«${shName(l.rv)}» прилетів першим. Більше пилу — більша швидкість.`); }
  if (l.a === "escape" && G.s > 60) { G.gap = Math.min(75, G.gap + (G.v - RB() - CHASE - clamp((G.gap - 38) * .05, -1.6, 2.8)) * dt); if (G.gap < 24 && (G.gw = (G.gw || 0) - dt) <= 0) { G.gw = 2.6; pop("Наздоганяє! Лови пил", G.x, G.y + 2.2, true); SND.play("jet", { semi: -6 }); G.shake = Math.max(G.shake, .4); } if (G.gap <= 0) return lose(`Не втік від ${l.name}. Лови більше пилу: він розганяє.`); }
  if (G.guard) for (const q of W.rock) { if (q.s > G.s + 15) break; if (!q.grd || q.hit) continue; const r1 = G.s - q.s; if (r1 >= -13) { q.hit = true; if (!G.gWarn) { G.gWarn = 1; card("Зонд ледь витримав!", "Наведися на палаючий камінь і тисни «Спалах»"); } else G.gHit++; const [x, y] = guardAt(G.s + 13); burst(x, y, 40, 0xff8a40, 13, -13); G.shake = .7; SND.play("hit", { semi: 3 }); if (G.gHit && G.gHit < l.k) pop("Зонд ушкоджено!"); } }
  if (A.bars && A.bars(l, G) <= 0) return lose(A.bad);
  const v = A.g(G); if (!A.bars && !A.run && !G.aimed && v >= l.k) { G.aimed = true; if (!one()) pop(l.a === "boss" ? "Перемога!" : "Є! Тепер долети до фінішу", G.x, G.y + 2, true); SND.play("bonus"); if (l.a === "boss") G.winT = 2.6; }
  if (G.winT && (G.winT -= dt) <= 0) return finish(true);
  // за кілька секунд нагадуємо про місце або зміну правил, а на півдорозі — як виконати ціль
  if (!G.tip1 && G.t > 8 && cardN.t <= 0) { G.tip1 = 1; const m = z.mut.map(m => MUT[m]); if (!passed(G.lvl) && !G.tut && !one()) { if (m.length) card(m.map(q => q.n).join(" + "), m.map(q => q.d).join(". ")); else if (l.z[0] !== "belt" && G.lvl > 1) say(z.do); } }
  if (!G.tip2 && !A.bars && !A.run && l.a !== "boss" && !v && G.s > END * (one() ? .55 : .42)) { G.tip2 = 1; card(aimOf(G.lvl), aimH(l)); }
}
function questHud() {
  const l = lvNow(), run = G.run; css("rv", "display", run ? "block" : "none"); $("wave").classList.toggle("bad", l && l.a === "escape" && G.gap < 24 || l && l.a === "race" && G.s < G.rv); if (!l) return put("wave", ""); const A = AIM[l.a];
  if (l.a === "race") { const d = Math.round(G.s - G.rv); css("rv", "left", clamp(G.rv / END, 0, 1) * 100 + "%"); return put("wave", d >= 0 ? `Ти попереду на ${d}` : `«${shName(l.rv)}» попереду на ${-d}`); }
  if (l.a === "escape") { css("rv", "left", clamp(G.s / END - G.gap / 75 * .16, 0, 1) * 100 + "%"); return put("wave", `Відрив ${Math.max(0, Math.round(G.gap))}`); }
  if (A.bars) { const n = Math.max(0, A.bars(l, G)); return put("wave", `${l.one && l.a === "cargo" ? l.one.hud || "Лист" : A.s} ${"▮".repeat(n)}${"▯".repeat(l.k - n)}`); }
  put("wave", `${A.s} ${Math.min(A.g(G), l.k)} з ${l.k}${G.aimed ? " ✓" : ""}`);
}
/* ---------- малюнок ---------- */
const rivB = {};
function questDraw(dt, t, X, Y) {
  const l = mode === "fly" || mode === "pick" ? lvNow() : null; for (const k in rivB) rivB[k].visible = false;
  if (l && l.a === "race" && G.tun <= 0) { let g = rivB[l.rv]; if (!g) { g = rivB[l.rv] = new T3.Group(); g.userData.j = SHIP[l.rv].make(g); S.add(g); } const z = G.s - G.rv; if (z > -190 && z < 10) { const p = W.path(G.rv), side = G.rvs = Math.abs(z) > 24 || !G.rvs ? G.x > 0 ? -3 : 3 : G.rvs, k = smooth((40 + z) / 40), x = clamp(p[0] * .8, -3.4, 3.4) * (1 - k) + clamp(G.x + side, -6, 6) * k, y = clamp(p[1] * .8, -2.6, 2.6); g.visible = true; g.position.set(X(x, z), Y(y, z), z); g.rotation.set(.05 * Math.sin(t * 2), 0, .18 * Math.sin(t * 1.3)); g.userData.j.forEach((q, i) => q.scale.setScalar(q.userData.s * (1.15 + .2 * Math.sin(t * 31 + i)) * (G.rn > 0 ? 2 : 1))); } }
  // переслідувач: іскри обганяють героя, краї екрана тліють
  if (l && l.a === "escape" && mode === "fly") { const k = smooth((52 - G.gap) / 46), c = l.c.split(",").map(Number); G.hotE = k; if (Math.random() < dt * (8 + 70 * k)) { const a = rnd(0, 6.283), r = rnd(2.6, 7); Object.assign(SP[spi++ % 320], { x: G.x + Math.cos(a) * r, y: G.y + Math.sin(a) * r, z: 13, vx: 0, vy: 0, vz: -rnd(34, 64), l: 1.3, c: c[0] << 16 | c[1] << 8 | c[2] }); } }
  if (G.guard && (mode === "fly" || mode === "pick")) { const [x, y] = guardAt(G.s + 13), b = prbB[prbNow]; prbG.visible = true; prbG.position.set(X(x, -13), Y(y, -13), -13); prbG.rotation.set(.35, .5 + .12 * Math.sin(t * .7), .12 + .06 * Math.sin(t)); prbG.scale.setScalar(1.15); if (b) { b.l.material.color.set(G.gHit > 1 ? 0xff4a38 : 0x50c8ff); b.l.material.opacity = 1; } }
}
