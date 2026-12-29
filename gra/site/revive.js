// «Політ зорі»: друге народження. Коли світло згасло, один раз за політ можна спалахнути знову — за зоряні ядра ◆.
// Ядра лише заробляють у грі, за гроші їх нема. У «Політі дня» відродження немає: умови там рівні для всіх.
"use strict";
const RVC = 5; let rvAt = 0;
function revAsk(why) {
  if (mode !== "fly" || G.rvN || G.day || sv.cores < RVC || G.lvWin) return false; G.rvW = why; mode = "pick"; G.hold = 4; rvAt = performance.now(); ptr.id = null; $("dockT").style.display = "none"; talkClear(); burst(G.x, G.y, 60, 0xff8a3a, 9);
  const l = lvNow(), p = G.mode === "surv" ? `Хвиля ${Math.max(1, G.zone + 1)}` : `Пройдено ${Math.min(99, Math.round(clamp(G.s / END, 0, 1) * 100))}% шляху`; $("rvN").textContent = why ? "Майже вийшло!" : "Світло згасає…"; $("rvT").textContent = `${p}. ${why ? "Ще одна спроба, просто звідси?" : "Можна спалахнути знову й летіти далі."}`; $("rvG").textContent = `Спалахнути знову · ${RVC} ◆`; $("rvC").textContent = `У тебе ${sv.cores} ◆. Лише раз за політ`; show("revive"); $("pz").classList.remove("on"); SND.play("lose", { vol: .7 }); return true;
}
function revGo() {
  if (G.hold !== 4) return; sv.cores -= RVC; G.rvN = 1; st1("revive"); save(); G.light = G.max * .7; G.cold = G.temp = 0; G.slow = 0; G.shield = Math.max(1, G.shield); const l = lvNow(), A = l && AIM[l.a]; if (A && A.bars) { const n = Math.max(0, 3 - A.bars(l, G)); if (l.a === "guard") G.gback += n; else G.back += n; } if (G.gap > 0 || l && l.a === "escape") G.gap = Math.max(G.gap, 45); if (l && l.a === "race") { G.rv = Math.min(G.rv, G.s + 14); G.rnN = 2; G.rn = 0; }
  G.inv = 3.4; G.shake = .8; G.pulse = 2; for (const q of W.rock) if (!q.far && !q.hit && q.s > G.s - 2 && q.s < G.s + 34 && !q.cage && !q.wall) { q.hit = true; const z = G.s - q.s, [x, y] = at(q, z); burst(x, y, 10, 0xffb060, 7, z); } G.shots.forEach(q => q.dead = true); G.shots = [];
  burst(G.x, G.y, 110, 0xffd88a, 19); G.shk.push({ z: 0, x: G.x, y: G.y }); glare("#fff0cc", .85, 1.1); SND.play("win"); SND.play("power", { step: 3 }); if (navigator.vibrate) try { navigator.vibrate([40, 60, 120]); } catch {} say("Друге народження!", 3); G.hold = 2; pauseEnd();
}
function revNo() { if (G.hold !== 4) return; G.hold = 0; mode = "fly"; G.rvN = 1; G.why = G.rvW || ""; G.light = 0; show(""); burst(G.x, G.y, 90, 0xffc070, 14); finish(false); }
// палець, що саме вів героя, не має натиснути кнопку випадково
const rvOk = f => () => { if (performance.now() - rvAt > 500) f(); }; $("rvG").onclick = rvOk(revGo); $("rvX").onclick = rvOk(revNo);
