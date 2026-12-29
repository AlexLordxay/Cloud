// «Політ зорі»: пауза в польоті й «Політ дня» — один на всіх шлях, що змінюється щодня.
"use strict";
/* ---------- випадковість із зерна: та сама дата — та сама дорога в кожного ---------- */
const seeded = (seed, f) => { const r = Math.random; let a = seed >>> 0; Math.random = () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; try { return f(); } finally { Math.random = r; } };
const hash = s => { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; };
// день міняється опівночі за Києвом
const dayFmt = (() => { for (const z of ["Europe/Kyiv", "Europe/Kiev"]) try { return new Intl.DateTimeFormat("en-CA", { timeZone: z, year: "numeric", month: "2-digit", day: "2-digit" }); } catch {} return null; })();
const dayKey = (ms = Date.now()) => dayFmt ? dayFmt.format(ms) : new Date(ms + 72e5).toISOString().slice(0, 10), MON = "січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня".split(" "), dayName = k => `${+k.slice(8)} ${MON[+k.slice(5, 7) - 1]}`;
// DAYV — збільшити, якщо зміна гри міняє сьогоднішній шлях: спроби дня почнуться заново
const DAYV = 5, TRIES = 3, DAYK = 5, DRULES = ["rush", "gold", "giants", "swarm", "drift", "mirror", "fall", "dark"], dayRule = k => { const n = Math.floor(Date.parse(k + "T12:00:00Z") / 864e5); return DRULES[(n * 5 + 1) % 8]; }, DPRIZE = ["b", "b", "s", "b", "s", "s", "g"];      // капсули за дні поспіль; DAYK — на скільки хвиль одразу важче за виживання
const dayPlan = (k = dayKey()) => { const s = hash(k), m = dayRule(k); return seeded(s, () => { const z = []; for (let i = 0; i < 3; i++) z.push(wave(i + DAYK, z.map(q => q.id), m)); return { mode: "surv", day: s, key: k, rule: m, ch: 0, ring: 1, h: survH(0), len: 560, z, bh: [], wh: [], ship: [1], ph: rnd(0, 9) }; }); };
const dayOf = () => { const k = dayKey(); if (!sv.day) sv.day = { k: "", n: 0, dist: 0, wave: 0, run: 0, last: "" }; if (sv.day.k !== k || sv.day.v !== DAYV) Object.assign(sv.day, { k, v: DAYV, n: 0, dist: 0, wave: 0 }); return sv.day; }, dayBefore = k => dayKey(Date.parse(k + "T12:00:00Z") - 864e5), dayRun = d => d.last === d.k || d.last === dayBefore(d.k) ? d.run : 0;
function dayLaunch() { const d = dayOf(); d.n++; save(); launch(dayPlan(d.k), null); }
// кінець польоту дня: рахується найкраща з трьох спроб, перша приносить капсулу за дні поспіль
function dayEnd(w, dist) {
  const d = dayOf(); if (G.plan.key !== d.k) return { ttl: `Хвиля ${w}`, sub: `Відстань ${sp3(dist)}. Цей день уже минув, результат не рахується.`, hint: "" };
  const cnt = d.n <= TRIES, best = cnt && dist > d.dist; if (best) Object.assign(d, { dist, wave: w }); let msg = ""; if (d.last !== d.k) { d.run = d.last === dayBefore(d.k) ? d.run + 1 : 1; d.last = d.k; const t = DPRIZE[(d.run - 1) % 7]; sv.caps[t]++; G.capN++; msg = `${d.run > 1 ? `${d.run} ${plur(d.run, "день", "дні", "днів")} поспіль` : "Перший політ дня"}: ${TIER[t].n.toLowerCase()}! `; }
  const left = TRIES - d.n; return { best, msg, ttl: best && d.n > 1 ? "Найкраща спроба дня!" : `Хвиля ${w}`, sub: `Відстань ${sp3(dist)}, ${cnt ? `спроба ${d.n} з ${TRIES}` : "політ без заліку"}.` + (best ? "" : ` Найкраще сьогодні: ${sp3(d.dist)}.`), hint: left > 0 ? `Ще ${left} ${plur(left, "спроба", "спроби", "спроб")} на сьогодні. Завтра шлях буде інший` : "Залік на сьогодні закрито. Завтра буде новий шлях" };
}
const dayShare = () => { const d = dayOf(); return `Політ дня, ${dayName(d.k)}: хвиля ${d.wave}, відстань ${sp3(d.dist)} ✨ Шлях однаковий для всіх. Долетиш далі?`; };
// у вікні перед польотом: сім днів і нагорода за кожен
function dayWeek() {
  const d = dayOf(), run = dayRun(d), got = d.last === d.k, w = el("div", "wk"), base = got ? run - 1 : run, i0 = base - base % 7; const h = el("p", "chh", "Дні поспіль"); h.append(el("small", "", run ? `зараз ${run}` : "почни сьогодні")); const row = el("div", "wkr");
  for (let i = 0; i < 7; i++) { const n = i0 + i, on = n < run, now = n === base, e = el("div", (on ? "on" : "") + (now ? " now" : "")); const t = DPRIZE[i]; e.append(picture("capsule", 40, ["b", "s", "g"].indexOf(t) * 200, 0, 200), el("span", "", on ? "✓" : String(n + 1))); e.style.setProperty("--c", TIER[t].css); row.append(e); }
  w.append(h, row); w.append(el("p", "wkb", d.dist ? `Найкраще сьогодні: хвиля ${d.wave}, відстань ${sp3(d.dist)}` : "Сьогодні ще не було польоту")); return w;
}

/* ---------- пауза ---------- */
let cntT = 0;
function pauseShow() {
  if (mode !== "fly" || G.light <= 0) return; mode = "pick"; G.hold = 2; ptr.id = null; $("paF").textContent = factText(); $("dockT").style.display = "none"; const l = lvNow(), d = G.day; $("paN").textContent = l ? l.n : d ? "Політ дня" : G.mode === "surv" ? "Виживання" : CHAPTERS[G.chap].n; $("paA").textContent = l ? aimOf(G.lvl) : G.mode === "surv" ? `Хвиля ${Math.max(1, G.zone + 1)}, відстань ${sp3(Math.floor(G.s))}` : `Ділянка: ${ZS[Math.max(0, G.zone)].n}`;
  $("paS").replaceChildren(...(l ? [starChips(G.lvl)] : [])); $("paR").textContent = d ? "Нова спроба" : "Спочатку"; $("paQ").textContent = "На головну"; $("paU").textContent = stackText() ? "Підсилення: " + stackText() : ""; show("pause"); SND.play("click");
}
// після паузи — три удари годинника, щоб устигнути повернути палець
function pauseEnd() { if (G.hold !== 2 || cntT) return; show(""); $("pz").classList.remove("on"); let n = 3; const tick = () => { if (G.hold !== 2 || mode !== "pick") { cntT = 0; $("cnt").className = ""; return; } if (!n) { cntT = 0; $("cnt").className = ""; G.hold = 0; mode = "fly"; G.inv = Math.max(G.inv, 1.2); $("pz").classList.add("on"); return; } $("cnt").textContent = n; $("cnt").className = ""; void $("cnt").offsetWidth; $("cnt").className = "on"; SND.play("click", { step: 3 - n }); n--; cntT = setTimeout(tick, 520); }; tick(); }
// вийти посеред польоту: пів пилу лишається, рекорд виживання й політ дня зараховано
function bankQuit() { const s = G.mode === "surv", f = Math.floor(G.s), w = Math.max(1, G.zone + 1); sv.bank += Math.round((G.dust - G.banked) * (s ? .4 : .5)); G.banked = G.dust; if (G.day) dayEnd(w, f); else if (s && f > sv.surv.dist) sv.surv = { wave: Math.max(w, sv.surv.wave), dist: f }; taskEnd(); G.hold = 0; clearTimeout(cntT); cntT = 0; $("cnt").className = ""; save(); }
$("pz").onclick = pauseShow; $("paG").onclick = pauseEnd; $("paC").onclick = () => ctlShow();
$("paR").onclick = () => { bankQuit(); if (G.day) return dayLaunch(); launch(G.mode === "lvl" ? lvlPlan(G.lvl) : G.mode === "surv" ? survPlan() : G.start, null); };
$("paQ").onclick = () => { bankQuit(); calmFx(); $("hud").classList.remove("on"); $("fl").classList.remove("on"); $("tut").className = ""; $("toast").classList.remove("on"); $("card").classList.remove("on"); mode = "start"; stage(); home(); label(); show("start"); };
addEventListener("keydown", e => { if (e.repeat || e.key !== "Escape" && e.code !== "KeyP") return; if ($("ctl").classList.contains("on")) return; if (mode === "fly") pauseShow(); else if (G && G.hold === 2 && !cntT) pauseEnd(); });
