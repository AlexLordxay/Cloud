// «Політ зорі»: космічні капсули (ловимо в польоті, відкриваємо після нього) і три завдання, за які їх дають.
// Правила: порожніх немає, повтор стає ядрами, кожна десята — рідкісна, шанси показано гравцеві, за гроші не продаються.
"use strict";
const TIER = { b: { n: "Бронзова капсула", c: 0xa8622e, g: 0xffa860, css: "#e09a5c" }, s: { n: "Срібна капсула", c: 0xaab6c8, g: 0xbfe0ff, css: "#c9dcf5" }, g: { n: "Золота капсула", c: 0xd8961f, g: 0xffd870, css: "#ffcf5e" } };
const ODDS = ["Бронзова, 1 річ: пил 46%, ядра 28%, підсилення 18%, хвіст 8%", "Срібна, 2 речі: пил або ядра, а ще підсилення 36%, хвіст 30%, метеорит 22%, частина героя 12%", "Золота, 3 речі: пил, ядра, а ще метеорит 45%, частина героя 35%, рідкісний хвіст 20%", "Порожніх немає. Повтор стає ядрами. Кожна десята капсула точно рідкісна. За гроші капсули не продаються."];

/* ---------- хвости героя ---------- */
const HUE = (h, o) => { for (let i = 0; i < 3; i++) o[i] = clamp(Math.abs((h * 6 + [0, 4, 2][i]) % 6 - 3) - 1, 0, 1) * .85 + .15; return o; }, TO = [0, 0, 0], tri = (a, b, c) => h => h.p === 0 ? a : h.p === 1 ? b : c, mixC = (a, b, k) => { for (let i = 0; i < 3; i++) TO[i] = a[i] + (b[i] - a[i]) * k; return TO; };
const TAILS = [
  { id: "own", n: "Рідний", p: "Такий, як у героя", css: "linear-gradient(120deg,#ffe9b8,#f3b964,#7a4a1c)" },
  { id: "em", n: "Смарагд", css: "linear-gradient(120deg,#d8ffe8,#2fe08a,#0a5a4a)", f: tri([.16, 1, .48], [.75, 1, .85], [.1, .7, .75]) }, { id: "ru", n: "Рубін", css: "linear-gradient(120deg,#ffe0dc,#ff3f55,#5a0a20)", f: tri([1, .16, .24], [1, .72, .66], [.8, .1, .5]) },
  { id: "sa", n: "Сапфір", css: "linear-gradient(120deg,#e0ecff,#3f7dff,#0a1a6a)", f: tri([.18, .42, 1], [.72, .86, 1], [.1, .7, 1]) }, { id: "am", n: "Аметист", css: "linear-gradient(120deg,#f4e4ff,#a85cff,#3a0a6a)", f: tri([.62, .24, 1], [.9, .74, 1], [1, .3, .8]) },
  { id: "rb", n: "Веселка", r: 1, css: "linear-gradient(120deg,#ff5a5a,#ffc83a,#4fe07a,#3fa0ff,#b05aff)", f: (h, k, t) => HUE((h.a / 6.283 + k * .55 - t * .12 + 9) % 1, TO) },
  { id: "au", n: "Полярне сяйво", r: 1, css: "linear-gradient(120deg,#d8ffe0,#2cf09a,#4f6bff,#c04cff)", f: (h, k, t) => mixC([.12, 1, .5], [.72, .2, 1], smooth(k * 1.5 + .28 * Math.sin(t * 1.7 + h.a * 3) - .1)) },
  { id: "pl", n: "Плазма", r: 1, css: "linear-gradient(120deg,#fff,#ff8af0,#5a5aff,#0a0a4a)", f: (h, k, t) => Math.sin(t * 24 + h.h * 9 + k * 14) > .55 ? mixC([1, 1, 1], [1, .7, 1], k) : mixC([1, .36, .85], [.22, .28, 1], k) },
  { id: "st", n: "Зоряний пил", r: 1, css: "radial-gradient(circle at 25% 40%,#fff 0 4%,transparent 5%),radial-gradient(circle at 60% 65%,#ffe9a0 0 4%,transparent 5%),radial-gradient(circle at 78% 28%,#fff 0 3%,transparent 4%),linear-gradient(120deg,#c9a04a,#1a1430)", f: (h, k, t) => Math.sin(h.h * 40 + Math.floor(k * 15) * 2.4 + t * 7) > .72 ? mixC([2.4, 2.2, 1.7], [1.6, 1.5, 1.2], k) : mixC([.75, .55, .22], [.22, .17, .32], k) },
  { id: "mw", n: "Чумацький Шлях", p: "За всі 12 сузір'їв", sky: 1, r: 1, css: "radial-gradient(circle at 30% 35%,#fff 0 3%,transparent 4%),radial-gradient(circle at 66% 60%,#ffe2b0 0 3%,transparent 4%),radial-gradient(circle at 82% 30%,#bcd4ff 0 3%,transparent 4%),linear-gradient(115deg,#fff3dc,#c9a2ff 34%,#4a6cff 62%,#0a0a30)", f: (h, k, t) => Math.sin(h.h * 53 + Math.floor(k * 22) * 1.9 + t * 4) > .80 ? mixC([2.2, 2.1, 2], [1.4, 1.5, 2], k) : mixC([1, .82, .62], h.p === 1 ? [.55, .28, 1] : [.16, .34, 1], smooth(k * 1.4 + .22 * Math.sin(h.a * 2 - t))) } ];
let tailF = null; const setTail = () => { const l = TAILS.find(q => q.id === sv.tail); tailF = l && l.f || null; };

/* ---------- метеорити: джерела — facts.md ---------- */
const METS = [
  { id: "kny", n: "Княгиня", p: "Закарпаття, 1866", t: "Упав 9 червня 1866 року на Закарпатті. Найбільший камінь важить майже 300 кг і зберігається у Відні. Довгий час це був найбільший відомий кам'яний метеорит." },
  { id: "kry", n: "Кримка", p: "Миколаївщина, 1946", t: "Упав 21 січня 1946 року на Миколаївщині. У ньому знайшли крихітні зерна, старші за Сонячну систему." },
  { id: "hob", n: "Гоба", p: "Намібія", t: "Найбільший відомий суцільний метеорит: близько 60 тонн заліза. Досі лежить там, де його знайшли 1920 року." },
  { id: "gib", n: "Гібеон", p: "Намібія", t: "Такий візерунок на зрізі виростає, лише коли залізо холоне мільйони років у надрах малого світу." },
  { id: "esq", n: "Есквель", p: "Аргентина, 1951", t: "Метал, у якому застигли жовто-зелені кристали олівіну. Його викопав фермер біля міста Есквель." },
  { id: "all", n: "Альєнде", p: "Мексика, 1969", t: "Його білим вкрапленням 4,567 мільярда років. Це найдавніші тверді частинки, що утворилися в Сонячній системі." },
  { id: "mur", n: "Мурчисон", p: "Австралія, 1969", t: "У ньому знайшли десятки амінокислот і зоряний пил, старший за Сонце." },
  { id: "org", n: "Оргей", p: "Франція, 1864", t: "Крихкий чорний камінь, який майже не змінився від часів народження Сонячної системи." },
  { id: "alh", n: "ALH 84001", p: "Антарктида, 1984", t: "Шматок Марса. 1996 року вчені оголосили, що бачать у ньому можливі сліди давнього життя, і про це сперечаються досі." },
  { id: "lun", n: "ALHA 81005", p: "Антарктида, 1982", t: "Перший метеорит, у якому впізнали шматок Місяця. Важить лише 31 грам." },
  { id: "mil", n: "Міллбіллілі", p: "Австралія, 1960", t: "Ймовірно, це уламок астероїда Веста: блискуча чорна кірка, а всередині світлий камінь." },
  { id: "syl", n: "Силакога", p: "США, 1954", t: "Пробив дах будинку й набив синець Енн Ходжес. Це єдиний задокументований випадок, коли метеорит улучив у людину." } ];

/* ---------- підсилення на наступний політ ---------- */
const BOOST = { shield: { n: "Щит на старті", i: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z" }, hot: { n: "Старт із серією ×3", i: "M12 2c1 4 5 6 5 11a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 1-3-1-6 1-10z" }, full: { n: "Усі спалахи заряджено", i: "M13 2L5 14h6l-1 8 8-12h-6z" }, rev: { n: "Друге дихання", i: "M12 20C5 15 3 11 4 8c1.5-4 6-4 8 0 2-4 6.5-4 8 0 1 3-1 7-8 12" } };
function applyBoost() {
  const l = Object.keys(sv.boost).filter(k => sv.boost[k] > 0); if (!l.length) return; for (const k of l) { sv.boost[k]--; if (k === "shield") G.shield++; if (k === "hot") { G.chain = 2 * (26 - 5 * card1("chain")) + 4; G.chainT = 7; G.mul = G.maxMul = 3; G.nextCom = comNeed(); } if (k === "full") G.ch = chMaxN(); if (k === "rev") G.rev += 2; } save();
  setTimeout(() => { if (mode === "fly") pop("З капсули: " + l.map(k => BOOST[k].n).join(", "), 0, -1, true); }, 1500);
}

/* ---------- вміст ---------- */
const MAXF = 5, rareOne = () => { const r = Math.random(); return loot(r < .45 ? "met" : r < .8 ? "frag" : "tail1"); }, sureRare = () => { for (let i = 0; i < 60; i++) { const q = rareOne(); if (q.rare) return q; } return { k: "core", n: 10, t: "Усе рідкісне вже зібрано" }; };      // гарантована десята: без повторів
function loot(k, a, b) {
  const core = (n, why) => ({ k: "core", n, t: why || "Зоряні ядра" });
  if (k === "dust") return { k, n: Math.round(rnd(a, b) / 10) * 10, t: "Зоряний пил" }; if (k === "core") return core(Math.round(rnd(a - .4, b + .4)));
  if (k === "boost") { const id = pick(Object.keys(BOOST)); return { k, id, t: BOOST[id].n, d: "Спрацює в наступному польоті" }; }
  if (k === "met") { const miss = METS.filter(m => !sv.mets.includes(m.id)), m = miss.length && Math.random() < .8 ? pick(miss) : pick(METS); return sv.mets.includes(m.id) ? core(4, `«${m.n}» вже є`) : { k, id: m.id, t: `Метеорит «${m.n}»`, d: m.p, rare: 1 }; }
  if (k === "frag") return sv.own.includes("auro") ? core(6, "«Сяйво» вже зібрано") : { k, t: "Частина героя «Сяйво»", d: `Стало ${Math.min(MAXF, sv.frag + 1)} з ${MAXF}`, rare: 1 };
  const l = TAILS.filter(q => q.id !== "own" && !q.sky && !!q.r === (k === "tail1")), miss = l.filter(q => !sv.tails.includes(q.id)), q = miss.length && Math.random() < .8 ? pick(miss) : pick(l); return sv.tails.includes(q.id) ? core(k === "tail1" ? 6 : 2, `Хвіст «${q.n}» вже є`) : { k: "tail", id: q.id, t: `Хвіст «${q.n}»`, d: "Обрати можна в майстерні", rare: q.r };
}
function rollCap(t) {
  const r = Math.random(), l = []; if (t === "b") l.push(r < .46 ? loot("dust", 300, 700) : r < .74 ? loot("core", 2, 3) : r < .92 ? loot("boost") : loot("tail0"));
  if (t === "s") { l.push(Math.random() < .5 ? loot("dust", 900, 1600) : loot("core", 4, 6)); l.push(r < .36 ? loot("boost") : r < .66 ? loot("tail0") : r < .88 ? loot("met") : loot("frag")); }
  if (t === "g") l.push(loot("dust", 2000, 3000), loot("core", 8, 12), rareOne());
  sv.pity++; if (l.some(q => q.rare)) sv.pity = 0; else if (sv.pity >= 10) { sv.pity = 0; l[l.length - 1] = sureRare(); }
  for (const q of l) { if (q.k === "dust") sv.bank += q.n; if (q.k === "core") sv.cores += q.n; if (q.k === "boost") sv.boost[q.id] = (sv.boost[q.id] || 0) + 1; if (q.k === "met") sv.mets.push(q.id); if (q.k === "tail") sv.tails.push(q.id); if (q.k === "frag" && ++sv.frag >= MAXF) { sv.own.push("auro"); q.t = "Героя «Сяйво» зібрано!"; q.d = "Чекає в майстерні"; } }
  sv.st.caps = (sv.st.caps || 0) + 1; save(); return l;
}
const capsN = () => sv.caps.b + sv.caps.s + sv.caps.g;
function giveCap(t, why) { sv.caps[t]++; G.capN++; save(); pop(why || `${TIER[t].n}! Відкриєш після польоту`, G.x, G.y + 2.4, true); SND.play("win", { vol: .5, semi: t === "g" ? 7 : t === "s" ? 4 : 0 }); }
const randT = () => { const r = Math.random(); return r < .62 ? "b" : r < .92 ? "s" : "g"; };

/* ---------- три завдання ---------- */
const TASKS = [
  { id: "star", n: "Упіймай нову зорю на рівнях", h: "На кожному рівні сховано три зорі. Перед польотом видно, як їх ловити", k: 1, g: g => g.newStar }, { id: "near", n: "Промчи впритул повз 8 каменів", h: "Так близько, щоб з'явився напис «Впритул!», але без удару", k: 8, g: g => g.near },
  { id: "com", n: "Двічі здобудь зоряний вогонь", h: "Лови пил без ударів, поки серія не стане ×5", k: 2, g: g => g.comets }, { id: "csm", n: "Зоряним вогнем розтрощи 6 каменів", h: "Коли герой палає синім, бий каміння собою", k: 6, g: g => g.comSmash },
  { id: "met", n: "Проскоч метеорний дощ без удару", h: "Вогняні камені летять навскоси. Тримайся сліду з пилу", k: 1, g: g => g.evc.met || 0 }, { id: "tun", n: "Пролети астероїд, не зачепивши стін", h: "Тунелі є біля Нептуна, Урана, Марса й Плутона", k: 1, g: g => g.tunOk },
  { id: "wre", n: "Прошмигни крізь розбиту станцію", h: "Лети в кільце станції й обминай уламки", k: 1, g: g => g.evc.wre || 0 },
  { id: "pow", n: "Тричі ввімкни силу героя", h: "Збирай пил: кнопка ліворуч унизу заповниться й засяє", k: 3, g: g => g.pwN }, { id: "mix", n: "Склади комбінацію вмінь", h: "Підбери балон, а поки він діє — ще один. Разом вони стануть чимось новим", k: 1, g: g => g.mxN }, { id: "nit", n: "Двічі ввімкни форсаж", h: "Підбери блакитний балон і натисни блакитну кнопку", k: 2, g: g => g.nitN }, { id: "cch", n: "Упіймай комету", h: "Вона завжди є на рівні 4, а деінде трапляється зрідка", k: 1, g: g => g.comC }, { id: "gold", n: "Вихопи 20 золотих пилинок", h: "Вони великі, з променями, і лежать біля самого каміння", k: 20, g: g => g.goldN }, { id: "mul", n: "Розбий 3 камені одним спалахом", h: "Дочекайся, поки камені стануть в одну лінію, і тисни «Спалах»", k: 3, one: 1, g: g => g.multi },
  { id: "prb", n: "Врятуй зонд", h: "Коли зонд блимає червоним, лети поруч, поки дуга не замкнеться", k: 1, g: g => g.probes }, { id: "dock", n: "Покатайся на зорельоті", h: "Влети в зелене коло й тримайся в ньому", k: 1, g: g => g.rides },
  { id: "boss", n: "Розколи велетня", h: "Він чекає на рівнях 10, 20, 30, 40 і в кожній п'ятій хвилі", k: 1, g: g => g.bosses }, { id: "x5", n: "Протримай серію ×5 десять секунд", h: "Не вдаряйся й не роби довгих перерв між пилинками", k: 10, one: 1, g: g => Math.floor(g.x5m) },
  { id: "wave", n: "Доживи до 5-ї хвилі", h: "Це режим «Виживання»", k: 5, one: 1, g: g => g.mode === "surv" ? g.zone + 1 : 0 }, { id: "sling", n: "Облети чорну діру", h: "Тримайся на зеленому кільці. Діра є на рівні 18 і в «Подорожі»", k: 1, g: g => g.slings },
  { id: "bub", n: "Спіймай 5 синіх бульбашок", h: "У них магніт, щит, супернова або спалах", k: 5, g: g => g.bubN }, { id: "gem", n: "Злови 6 діамантів", h: "Вони падають біля Урана: рівень 3 або «Подорож»", k: 6, g: g => g.gems } ];
const taskOf = q => TASKS.find(t => t.id === q.id), newTasks = () => { const old = sv.tasks.map(q => q.id); sv.tasks = (sv.st.sets ? mixed(TASKS.filter(t => !old.includes(t.id))).slice(0, 3) : ["star", "gold", "com"].map(i => TASKS.find(t => t.id === i))).map(t => ({ id: t.id, v: 0 })); };
// старі завдання, яких уже немає, замінюємо новими
function fixTasks() { sv.tasks = sv.tasks.filter(taskOf); if (!sv.tasks.length) return newTasks(); while (sv.tasks.length < 3) sv.tasks.push({ id: pick(TASKS.filter(t => !sv.tasks.some(q => q.id === t.id))).id, v: 0 }); }
const taskBase = () => sv.tasks.map(q => taskOf(q).g(G));
function taskTick() { sv.tasks.forEach((q, i) => { const t = taskOf(q), v = t.g(G); if (q.v >= t.k) return; q.v = Math.min(t.k, t.one ? Math.max(q.v, v) : q.v + Math.max(0, v - (G.tk[i] || 0))); if (q.v >= t.k) { sv.bank += 150; save(); if (mode === "fly") { pop("Завдання виконано! +150 ✦", G.x, G.y - 2.6, true); SND.play("bonus", { semi: 5 }); } } }); G.tk = taskBase(); }
// після польоту: якщо всі три готові — капсула й нові завдання
function taskEnd() { taskTick(); if (!sv.tasks.every(q => q.v >= taskOf(q).k)) return ""; const t = Math.random() < .15 ? "g" : "s"; sv.caps[t]++; G.capN++; sv.st.sets = (sv.st.sets || 0) + 1; newTasks(); return `Усі три завдання виконано: ${TIER[t].n.toLowerCase()}! `; }
const tasksOk = () => sv.tasks.filter(q => q.v >= taskOf(q).k).length;
function taskList(home, head = true) { const b = el("div", "tasks"); if (head) { const p = el("p", "", home ? "Виконай усі три" : "Виконай усі три — дістанеш капсулу"); p.append(el("b", "", `${tasksOk()} з 3`)); b.append(p); } const u = el("ul"); for (const q of sv.tasks) { const t = taskOf(q), ok = q.v >= t.k, l = el("li", ok ? "ok" : ""); l.style.setProperty("--p", q.v / t.k * 100 + "%"); const w = el("span", "", t.n); w.append(el("small", "", t.h)); l.append(el("i", "", ok ? "✓" : "?"), w, el("em", "", ok || t.k < 2 ? "" : `${q.v}/${t.k}`)); l.tabIndex = 0; l.setAttribute("role", "button"); l.setAttribute("aria-label", `${t.n}. ${t.h}`); l.onclick = () => { l.classList.toggle("open"); SND.play("click"); }; l.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); l.click(); } }; u.append(l); } b.append(u); return b; }
const showTasks = () => {
  for (const i of ["tasksH", "tasksT", "tasksB", "tasksE"]) $(i).replaceChildren(taskList(i === "tasksH")); const n = capsN(), c = $("capH"), t = n ? sv.caps.g ? 2 : sv.caps.s ? 1 : 0 : 1, g = c.querySelector("canvas").getContext("2d"), done = tasksOk(); $("capE").style.display = n ? "" : "none"; $("capE").textContent = n > 1 ? `Відкрити капсули: ${n}` : "Відкрити капсулу";
  c.classList.toggle("rdy", n > 0); c.firstElementChild.textContent = n ? n > 1 ? `Капсул: ${n}` : "Капсула є!" : "Нагорода"; c.lastElementChild.textContent = n ? "Відкрити" : "срібна капсула"; c.setAttribute("aria-label", n ? `Відкрити капсулу, усього ${n}` : `Нагорода за три завдання: срібна капсула. Виконано ${done} з 3. Натисни, щоб дізнатися більше`);
  c.querySelectorAll("path").forEach((p, i) => { const a = i * 2.0944 - 1.5708 + .17, b = a + 1.754, q = v => `${50 + 46 * Math.cos(v)} ${50 + 46 * Math.sin(v)}`; p.setAttribute("d", `M${q(a)}A46 46 0 0 1 ${q(b)}`); p.classList.toggle("on", i < done); }); g.clearRect(0, 0, 200, 200); if (IMG.capsule) g.drawImage(IMG.capsule, t * 200, 0, 200, 200, 0, 0, 200, 200);
};

// що таке капсули й звідки вони беруться: натиск на нагороду, коли відкривати ще нічого
const CAPINFO = { b: ["1 подарунок", "Трапляється в польоті. Ще її дають за всі три зорі рівня."], s: ["2 подарунки", "За три завдання. Інколи ховається в польоті чи у велетні."], g: ["3 подарунки, один рідкісний", "За всі зорі рівня з велетнем і за довге виживання. Зрідка — за три завдання."] };
function capInfo() {
  $("ciL").replaceChildren(...["b", "s", "g"].map((t, i) => { const l = el("li"), d = el("div"), [a, b] = CAPINFO[t]; l.style.setProperty("--c", TIER[t].css); d.append(el("b", "", TIER[t].n), el("span", "", `${a}. ${b}`)); l.append(picture("capsule", 62, i * 200, 0, 200), d); return l; }));
  const d = tasksOk(); $("ciN").textContent = `Завдань виконано: ${d} з 3. ${d ? `Ще ${3 - d}, і капсула твоя.` : "Виконай усі, і капсула твоя."}`; $("capI").classList.add("on"); $("ciX").focus({ preventScroll: true });
}
$("ciX").onclick = () => $("capI").classList.remove("on"); $("capI").addEventListener("click", e => { if (e.target === $("capI")) $("ciX").onclick(); }); addEventListener("keydown", e => { if (e.key === "Escape") $("ciX").onclick(); });

/* ---------- капсула: теплозахист знизу, кришка згори ---------- */
const capMesh = t => {
  const g = new T3.Group(), T = TIER[t], m = std({ color: T.c, metalness: .5, roughness: .34, bumpMap: foilT, bumpScale: .006, side: T3.DoubleSide }), L = (p, mt, n = 56) => { const o = new T3.Mesh(new T3.LatheGeometry(p.map(q => new T3.Vector2(...q)), n), mt); return o; }, arc = Array.from({ length: 10 }, (_, i) => [1.12 * Math.sin(i / 9 * 1.12) / Math.sin(1.12), -.34 - .46 * Math.cos(i / 9 * 1.5708)]);
  const base = new T3.Group(), lid = new T3.Group(); base.add(L(arc.concat([[1.14, -.26], [1.08, -.2]]), std({ color: 0x2c1d15, roughness: .92, bumpMap: foilT, bumpScale: .03, side: T3.DoubleSide })), L([[1.08, -.2], [1.0, -.08], [.96, 0], [.9, 0], [.9, -.2]], MT.drk));
  lid.add(L([[.97, .0], [.42, .74], [.40, .80], [0, .82]], m)); for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6; rod(lid, i % 3 ? "sil" : "drk", [Math.cos(a) * .955, .03, Math.sin(a) * .955], [Math.cos(a) * .43, .74, Math.sin(a) * .43], .011); } part(lid, new T3.TorusGeometry(.965, .035, 10, 64), "sil", 0, .02, 0, H); part(lid, new T3.TorusGeometry(.42, .03, 8, 40), "drk", 0, .76, 0, H); part(lid, cyl(.16, .16, .1, 20), "drk", 0, .86); for (let i = 0; i < 3; i++) { const a = i * 2.094 + .5; part(lid, cyl(.09, .09, .03, 20), std({ color: 0x0a1626, roughness: .1, metalness: .4 }), Math.cos(a) * .72, .36, Math.sin(a) * .72, 0, -a, -.93).rotation.set(0, -a, -.93); }
  g.add(base, lid); g.userData = { base, lid }; return g; };
const capF = {}; for (const t in TIER) { const g = capMesh(t), l = glowS(TIER[t].g, 4.6, .7), b = glowS(0xffffff, .9, 1); b.position.y = 1; g.add(l, b); g.userData.b = b; g.scale.setScalar(.72); g.visible = false; S.add(g); capF[t] = g; }
function capRules(s0) { for (const c of W.cap) { if (c.s > G.s + 3) break; if (!c.got && c.s > s0 - 1 && c.s <= G.s + 1 && Math.hypot(c.x - G.x, c.y - G.y) < 2.1 + (G.day ? .5 : 0)) { c.got = true; burst(c.x, c.y, 46, TIER[c.t].g, 12); giveCap(c.t); } } }
function capDraw(t, X, Y) { for (const k in capF) capF[k].visible = false; if (!(mode === "fly" || mode === "pick") || G.tun > 0) return; for (const c of W.cap) { const z = G.s - c.s; if (c.got || z > 7) continue; if (z < -190) break; const g = capF[c.t]; if (g.visible) continue; g.visible = true; g.position.set(X(c.x, z), Y(c.y, z) + .12 * Math.sin(t * 2), z); g.rotation.set(.35 + .15 * Math.sin(t * 1.3), t * .9, .25 * Math.sin(t)); g.userData.b.material.opacity = Math.sin(t * 6) > 0 ? 1 : .15; } }

/* ---------- герой «Сяйво»: маленька планета з полярним сяйвом; збирається з п'яти частин ---------- */
HERO.auro = { halo: 0x3dffb0, haloK: .8, tl: { c: [[.14, 1, .55], [.75, 1, .9], [.62, .3, 1]], solid: .2, r: 1, len: 1.15, wob: .16, flick: 3, tw: 2.4, drop: .8, k: .55 }, make(g) {
  const E = PL.find(p => p.id === "earth"), m = new T3.Mesh(new T3.SphereGeometry(.56, 48, 32), std({ map: E.m.material.map, color: 0x9fc0e8, roughness: .65, emissive: 0x0a2038, emissiveIntensity: .8 })), a = new T3.Group(), sh = shader({ d: { value: 1 } }, "uniform float d;void main(){float a=u.x*6.2832;float r=fb(vec2(sin(a)*3.+t*.35,cos(a)*3.-t*.2));float s=.35+.9*smoothstep(.35,.75,fb(vec2(u.x*42.+t*.9,t*.6)));float y=u.y;vec3 c=mix(vec3(.15,1.,.52),vec3(.70,.22,1.),smoothstep(.25,.9,y));float e=smoothstep(0.,.10,y)*pow(1.-y,1.25)*(.35+1.7*r*r)*s;gl_FragColor=vec4(c*e*2.1*k,1.);}", { blending: T3.AdditiveBlending });
  for (const q of [1, -1]) for (const [r, h] of [[.31, .80], [.40, .58]]) { const c = new T3.Mesh(new T3.CylinderGeometry(r * 1.75, r, h, 72, 1, true), sh); c.position.y = q * (.44 + h / 2 - (r > .35 ? .07 : 0)); if (q < 0) c.rotation.x = Math.PI; a.add(c); }
  a.add(m); a.rotation.z = -.38; g.add(a, glowS(0x2fe89a, 3.1, .42)); return t => { m.rotation.y = t * .7; a.rotation.x = .30 + .12 * Math.sin(t * .8); sh.uniforms.t.value = t; }; } };
