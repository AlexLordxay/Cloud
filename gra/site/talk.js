// «Політ зорі»: що гра говорить у польоті. Правила: одне повідомлення за раз і завжди в одному місці вгорі; небезпека — першою;
// буденне пояснюється словами лише кілька перших разів, далі — тільки число біля героя, звук і лічильник угорі.
"use strict";
// [зразок, ключ, вид]: "n" — буденне з числом, "q" — буденне без числа, "!" — негайне; решта — звичайне
const SAID = 3, TALK = [
  [/^Впритул|^Крізь|^Майже/, "edge", "n"], [/^Діамант/, "gem", "n"], [/^(Чисто п|П)ройдено/, "ev", "n"], [/^(Ділянку|Хвилю) пройдено/, "zone", "n"], [/^Є просвіт/, "ice", "n"], [/^Кільце/, "ring", "n"], [/^Точно в просвіт/, "front", "n"], [/^Запас повний/, "full", "n"], [/^Гравітаційний розгін/, "sling", "n"],
  [/^Серія ×/, "mul", "q"], [/^Розжарення/, "hot", "q"], [/^Зоряний вогонь/, "fire", "q"], [/^(Магніт|Щит|Супернова)!$/, "bub", "q"], [/^\+1 спалах/, "bolt", "q"], [/^\+1 форсаж/, "nit", "q"], [/^Форсаж!/, "nitro", "q"], [/^Зоря втекла|^Обрис не/, "lost", "q"], [/^Удар!|^Серію втрачено|^Стіна/, "hit", "q"], [/^Повз орбіту/, "orb", "q"], [/^Влучно! Ще/, "bhit", "q"], [/^Летимо|^Збирай пил$/, "go", "q"], [/відстикувався$|^Зореліт полетів/, "undock", "q"], [/^Спокійний бік|^Небезпечний бік/, "side", "q"],
  [/^Спека|^Мороз|^Кислота|^Радіація|^Геть від|^Затягує|^Наздоганяє|^Зонд ушкоджено|^Промінь|^Щит! Чекай|^Втомилася|^Закрутило|^Ліворуч|^Є! Тепер|^Корабель/, "", "!"] ];
let sayQ = null, sayN = { t: 0, pr: 0, s: "" }, numV = 0, numT = 0, cardN = { t: 0, on: 0 }, cardQ = null;
function talkSave() { if (!sv.said) { sv.said = {}; if (Object.keys(sv.win).length >= 8 || sv.surv.wave >= 8) for (const [, k] of TALK) if (k) sv.said[k] = SAID; } }      // хто вже награв чимало, слів про буденне не потребує
// у першому світі космос важливіший за слова: з буденного лишається тільки це
const ONEOK = /^(Обігнав|«.*вмикає|Щит урят|Ти на кораблі|Рятівна|Друге дих|Охоронець|Лід роз|Втомилася|Упіймано|Сигнал|Спершу|Збирай|Корабель|Влучно|Щит!)|зоря твоя|Лови зорю|з \d$|^Кротовин|^Упав|Ідеальна/;
const talkClear = () => { sayQ = cardQ = null; sayN = { t: 0, pr: 0, s: "" }; numT = numV = cardN.t = 0; $("say").className = $("num").className = ""; $("card").classList.remove("on"); };
// число біля героя: сусідні нагороди складаються в одне
function num(v) { numV = numT > .35 ? numV + v : v; numT = 1; const e = $("num"); e.textContent = "+" + numV; e.className = ""; void e.offsetWidth; e.className = "on"; }
function sayShow(s, pr) { sayN = { s, pr, t: clamp(.75 + s.length * .036, 1.2, 2.3), t0: 0 }; const e = $("say"); e.textContent = s; e.className = ""; void e.offsetWidth; e.className = "on p" + pr; }
const sayAt = {}; function say(s, pr = 2) { const t = G ? G.t : 0; if (sayAt[s] !== undefined && t - sayAt[s] < 6 && t >= sayAt[s]) return; sayAt[s] = t; if (sayN.t <= 0 || pr > sayN.pr || pr === 3 || pr === sayN.pr && sayN.t < .5) return sayShow(s, pr); if (pr > 1 && (!sayQ || sayQ.pr <= pr)) sayQ = { s, pr, t: 1.7 }; }
// усі старі виклики йдуть сюди: сама вирішує, казати словами, показати число чи промовчати
function pop(txt) {
  if (/^\+\d+$/.test(txt)) return num(+txt.slice(1)); const r = TALK.find(q => q[0].test(txt)), k = r && r[1], m = / ?\+(\d+)$/.exec(txt); if (r && r[2] === "!") return say(txt, 3); if (one() && !ONEOK.test(txt)) { if (m) num(+m[1]); return; } if (!r) return say(txt, 2);
  if (r[2] === "n" && m) { num(+m[1]); txt = txt.slice(0, m.index).replace(/!?$/, "!"); } if ((sv.said[k] = (sv.said[k] || 0) + 1) <= SAID) say(txt, 1);
}
// картка: назва й одна порада. Науковий факт у польоті не прочитати, тому він чекає на паузі та на станції
function card(n, a, f) { if (G && G.tut) return; if (f && G) G.fact = [n, f]; if (cardN.t > 0 && cardN.on < 1.6) { cardQ = [n, a]; return; } const c = $("card"); c.children[0].textContent = n; c.children[1].textContent = a; c.classList.add("on"); cardN = { t: clamp(1.3 + (n.length + a.length) * .036, 2.2, 4), on: 0 }; }
function talkStep(dt) {
  if (cardN.t > 0) { cardN.t -= dt; cardN.on += dt; if (cardQ && cardN.on >= 1.6) { const q = cardQ; cardQ = null; cardN.t = 0; card(...q); } else if (cardN.t <= 0) { $("card").classList.remove("on"); cardN.off = .6; } } else if (cardN.off > 0) cardN.off -= dt;
  if (sayN.t > 0) { sayN.t -= dt; if (sayN.t <= 0) $("say").className = ""; } if (sayQ && (sayQ.t -= dt) <= 0) sayQ = null; if (sayN.t <= 0 && sayQ) { const q = sayQ; sayQ = null; sayShow(q.s, q.pr); }
  if (numT > 0) { numT -= dt; if (numT <= 0) { $("num").className = ""; numV = 0; } }
}
// місце на екрані: рядок — під карткою, якщо вона є; число — праворуч над героєм
const TV = new T3.Vector3(); function talkPlace() { if (sayN.t > 0) { const c = $("card"); if (cardN.t > 0 || cardN.off > 0) sayN.low = true; css("say", "top", sayN.low ? c.offsetTop + c.offsetHeight + 8 + "px" : ""); } if (numT > 0) { TV.set(G.x, G.y, 0).project(cam); const x = (TV.x + 1) / 2 * innerWidth, r = x > innerWidth - 120; css("num", "transform", `translate(${(x + (r ? -88 : 46)).toFixed(0)}px,${clamp((1 - TV.y) / 2 * innerHeight - 58, 150, innerHeight - 190).toFixed(0)}px)`); } }
const factText = () => G && G.fact ? `${G.fact[0]}. ${G.fact[1]}` : "";
