// «Політ зорі»: щоб новачкові було легко. Помічник, що сам вмикається й тане, навчання пальцем на першому рівні, налаштування керування.
"use strict";
const CT = { f: .62, g: 1.2 }, SENS = [["Спокійна", .8], ["Звичайна", 1], ["Швидка", 1.45]];      // f — наскільки камера йде за героєм, g — чутливість пальця
// sv.aid: 1 — помічник допомагає на повну, 0 — гра без допомоги. Хто вже награв чимало, починає з нуля
function easeSave() { if (sv.aid === undefined) { const n = Object.keys(sv.win).length; sv.aid = n >= 5 || sv.surv.wave >= 8 || sv.fin.length ? 0 : sv.told ? .7 : 1; } if (sv.sens === undefined) sv.sens = 1; if (sv.tut === undefined) sv.tut = sv.aid ? 0 : 1; if (sv.fail === undefined) sv.fail = 0; }
const aidOf = m => m === "surv" || sv.noAid ? 0 : sv.aid;      // рекорд виживання — завжди чесний
// вітер, мороз і тяжіння на перших рівнях не заважають вчитися: повна сила — з дев'ятого
const ramp = () => (G.mode === "lvl" ? G.lvl < 2 ? 0 : Math.min(1, .3 + .1 * (G.lvl - 1)) : 1) * (1 - .6 * G.aid);
// палець: повільний рух точний, швидкий веде далі
function drag(dx, dy, ms = 16) { const v = Math.hypot(dx, dy) / Math.max(4, ms), u = 21 / innerHeight * CT.g * SENS[sv.sens][1] * (1 + .4 * smooth((v - .4) / 1.1)); const q = turn2(dx * u * flip(), -dy * u); G.tx += q[0]; G.ty += q[1]; G.dragY = (G.dragY || 0) + Math.abs(dy); G.dragN = (G.dragN || 0) + Math.hypot(dx, dy); bound(); }
// після польоту: зібрано багато пилу — допомоги менше; невдача чи майже порожні руки — більше
function aidLearn(win) {
  if (G.mode === "surv" || sv.noAid) return ""; const d = G.eatN / Math.max(1, G.dustAll * Math.min(1, G.s / END)), a0 = sv.aid; if (win) { sv.fail = 0; if (d > .85) sv.aid -= .17; else if (d > .65) sv.aid -= .08; else if (d < .38 && !["gems", "sling", "guard"].includes(G.mode === "lvl" ? LEVELS[G.lvl].a : "")) sv.aid += .12; } else sv.aid += ++sv.fail >= 2 ? .25 : d < .5 ? .15 : 0;
  sv.aid = clamp(sv.aid, 0, 1); if (sv.aid < .06) sv.aid = 0; return sv.aid > a0 ? "Помічник трохи полегшить наступний політ" : "";
}
// помічник рівняє висоту за слідом пилу й ледь-ледь підводить убік; рухи пальця важливіші
function aidSteer(dt) {
  const A = G.aid; G.dragY = (G.dragY || 0) * Math.exp(-dt * 5); if (!A || G.tun || G.dock || G.boss === 1 || chasing()) { G.ay = mix(G.ay || 0, 0, 1 - Math.exp(-dt * 5)); return; }
  const d = W.dust.find(d => !d.got && !d.h && !d.g && !otherLane(d) && d.s > G.s + 2 && d.s < G.s + 24); if (!d) return; const free = 1 - .6 * smooth(G.dragY / 60), e = 1 - Math.exp(-dt * 4.2 * A * free), dx = d.x - G.tx;
  if (G.mouse) G.ay = mix(G.ay || 0, clamp((d.y - G.ty) * .85 * A, -3, 3), 1 - Math.exp(-dt * 5)); else { G.ty = mix(G.ty, d.y, e); if (Math.abs(dx) < 2.4) G.tx += dx * (1 - Math.exp(-dt * 1.1 * A)); }
}

/* ---------- навчання: чотири кроки, світ чекає, поки вийде ---------- */
const HAND = '<svg viewBox="0 0 64 64" aria-hidden="true"><circle cx="24" cy="14" r="10" fill="none" stroke="#ffd27a" stroke-width="2.5"/><path d="M20 14a4 4 0 0 1 8 0v18l3-1a4 4 0 0 1 5 2 4 4 0 0 1 6 1 4 4 0 0 1 6 3v9c0 8-5 14-13 14h-3c-5 0-8-2-11-6L11 41a4 4 0 0 1 6-5l3 3z" fill="#fff" stroke="#1a2748" stroke-width="2" stroke-linejoin="round"/></svg>';
const TUT = [
  { t: m => m ? "Води мишкою: зоря летить за нею" : "Веди пальцем будь-де: зоря летить за ним", c: "mv", v: q => G.s > 62 ? .06 : .7, ok: q => (G.dragN || 0) > 420 || (q.xs = Math.max(q.xs || 0, Math.abs(G.x - q.x0))) > 2.6 && q.T > 1.2 },
  { t: () => "Лови вогники на своєму шляху", v: () => .72, ok: () => G.eaten >= 8 },
  { t: () => "Каміння обминай: удар забирає світло", v: () => .72, ok: q => q.T > 4.2 },
  { t: m => m ? "Просто на тебе камінь! Клацни, щоб розбити" : "Просто на тебе камінь! Тисни «Спалах»", c: "fl", v: q => q.r && q.r.s - G.s < 20 ? .05 : .6, in: q => { G.ch = Math.max(1, G.ch); q.b0 = G.broken; const r = q.r = { s: G.s + 46, x: G.x, y: G.y, r: 1.5, k: 1, ax: new T3.Vector3(.3, 1, .2).normalize(), w: .5, vx: 0, vy: 0, evt: 1 }; W.rock.push(r); W.rock.sort((a, b) => a.s - b.s); }, ok: q => { if (!q.r.hit) { q.r.x = G.x; q.r.y = G.y; } return q.r.hit || G.broken > q.b0; } } ];
function tutStart() { G.tut = G.mode === "lvl" && ["eat", "gems", "tail"].includes(LEVELS[G.lvl].a) && !sv.tut ? { k: -1, T: 0, w: .9 } : null; $("tut").className = ""; $("fl").classList.remove("hint"); }
function tutStep(dt) {
  const q = G.tut; if (!q) return; G.light = G.max; q.T += dt; if (q.w > 0) { if ((q.w -= dt) > 0) return; q.k++; q.T = 0; q.x0 = G.x; q.xs = 0; G.dragN = 0; const s = TUT[q.k]; if (!s) { G.tut = null; sv.tut = 1; save(); $("tut").className = ""; const l = lvNow(); if (!one()) card(l.n, aimOf(G.lvl), aimH(l)); return; }
    if (s.in) s.in(q); $("tut").innerHTML = s.c === "mv" ? HAND : ""; $("tut").append(el("p", "", s.t(G.mouse))); $("tut").className = "on " + (s.c || ""); $("fl").classList.toggle("hint", s.c === "fl"); return; }
  if (TUT[q.k].ok(q)) { q.w = .8; $("fl").classList.remove("hint"); $("tut").replaceChildren(el("p", "", ["Так!", "Чудово!", "Добре!", "Є! Тепер ти вмієш усе"][q.k])); $("tut").className = "on yes"; SND.play("mul", { step: q.k }); }
}
const tutV = () => G.tut ? G.tut.w > 0 ? .7 : TUT[G.tut.k].v(G.tut) : 1;

/* ---------- вікно «Керування» ---------- */
function ctlShow() {
  $("ctS").replaceChildren(...SENS.map(([n], i) => { const b = el("button", sv.sens === i ? "cur" : "", n); b.setAttribute("aria-pressed", sv.sens === i); b.onclick = () => { sv.sens = i; save(); ctlShow(); }; return b; }));
  $("ctA").replaceChildren(...["Вмикається сам", "Вимкнено"].map((n, i) => { const on = !!sv.noAid === !!i, b = el("button", on ? "cur" : "", n); b.setAttribute("aria-pressed", on); b.onclick = () => { sv.noAid = i; save(); ctlShow(); }; return b; })); $("ctK").replaceChildren(...["Є", "Без них"].map((n, i) => { const on = !!sv.noAsk === !!i, b = el("button", on ? "cur" : "", n); b.setAttribute("aria-pressed", on); b.onclick = () => { sv.noAsk = i; save(); ctlShow(); }; return b; })); $("ctN").textContent = sv.noAid ? "Гра не допомагає зовсім." : `Коли важко, каміння й вітру менше, а пил ловити легше. Коли вдається, допомога тане. Зараз: ${sv.aid > .6 ? "допомагає на повну" : sv.aid > 0 ? "трохи допомагає" : "не потрібна"}.`; $("ctl").classList.add("on");
}
const ctlHide = () => $("ctl").classList.remove("on"); $("gear").onclick = ctlShow; $("ctX").onclick = ctlHide; $("ctl").addEventListener("click", e => { if (e.target === $("ctl")) ctlHide(); }); addEventListener("keydown", e => { if (e.key === "Escape") ctlHide(); });
$("ctT").onclick = () => { ctlHide(); sv.tut = 0; save(); launch(lvlPlan(0), null); };
