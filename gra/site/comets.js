// «Політ зорі»: комета, яку можна наздогнати, колекція справжніх комет і пауза, щоб прочитати, кого ти щойно зустрів.
"use strict";
// джерела — facts.md
const COMETS = [
  { id: "hal", n: "Комета Галлея", p: "Гостя раз на 76 років", t: "Повертається до Сонця приблизно раз на 76 років. Востаннє гостювала 1986-го, наступна зустріч буде 2061 року." },
  { id: "chg", n: "Комета Чурюмова — Герасименко", p: "Дві брили, зліплені в одну", t: "1969 року її відкрили Клим Чурюмов і Світлана Герасименко з Київського університету. 2014-го на неї сів модуль «Філи»: доти на комету не сідав ніхто." },
  { id: "bor", n: "Комета Борисова", p: "Прилетіла від іншої зорі", t: "Перша відома комета від іншої зорі. 30 серпня 2019 року її помітив у Криму Геннадій Борисов — телескопом, який зробив сам." },
  { id: "hb", n: "Комета Гейла — Боппа", p: "Світила півтора року", t: "Її бачили без телескопа рекордні 18 місяців, у 1996 і 1997 роках. Повернеться приблизно 4385 року." },
  { id: "neo", n: "Комета NEOWISE", p: "Прикраса літа 2020 року", t: "У липні 2020 року її було видно без телескопа. Наступного разу прилетить приблизно через 6800 років." },
  { id: "sl9", n: "Комета Шумейкерів — Леві\u00a09", p: "Розірвана на шматки", t: "Юпітер розірвав її на шматки, і в липні 1994 року вони один за одним упали на планету. Так люди вперше побачили зіткнення двох небесних тіл." },
  { id: "tem", n: "Комета Темпеля\u00a01", p: "У неї влучили навмисне", t: "4 липня 2005 року апарат Deep Impact влучив у неї снарядом на швидкості понад 10 км за секунду, щоб побачити, що в комети всередині." },
  { id: "lov", n: "Комета Лавджоя", p: "Пройшла крізь корону Сонця", t: "У грудні 2011 року пролетіла крізь розпечену корону Сонця, приблизно за 140 тисяч км від поверхні. Усі думали, що вона згорить, а вона вийшла з іншого боку." },
  { id: "enk", n: "Комета Енке", p: "Найчастіша гостя", t: "Облітає Сонце за 3,3 року, швидше за майже всі інші комети. Її пил щоосені спалахує в нашому небі метеорами Тауридами." },
  { id: "atl", n: "Комета Цзицзіньшань — ATLAS", p: "Осінь 2024 року", t: "12 жовтня 2024 року пролетіла за 71 мільйон км від Землі. Можливо, вона назавжди покидає Сонячну систему." } ];
const comPic = (i, size) => picture("comets", size, i % 5 * 200, (i / 5 | 0) * 200, 200);

// шанс зустріти комету за політ (у виживанні — за хвилю); після семи польотів без комети вона прилетить точно
const comOdds = m => m === "surv" ? .09 : sv.comGap >= 7 ? 1 : .13;

/* ---------- погоня: комета губить золото, кожна пилинка наближає до неї ---------- */
const CRUN = 88, CNUM = 16, CST = 6.6;      // за скільки одиниць після початку події комета лягає на твій курс, скільки пилинок і через скільки вони
const comRun = (e, s) => { const u = s - e.s - CRUN; return [e.q * 3 * Math.sin(u * .045 + .5), 1.5 * Math.sin(u * .058 + e.h)]; }, comNeedN = () => Math.round(9 - 3 * G.aid);
BUILD.com = (e, T) => { const n = e.cn || CNUM; for (let i = 0; i < n; i++) { const s = e.s + CRUN + i * CST, [x, y] = comRun(e, s); T.dust.push({ s, x, y, g: 1, ev: e }); } for (let i = 0; i < n / 4; i++) { const j = 3 + i * 3.5, s = e.s + CRUN + j * CST, [x, y] = comRun(e, s), r = rnd(.6, .9), d = r * .85 + .52 + rnd(.45, .7), a = i % 2 ? 1.57 : -1.57; T.guards.push(T.mk(s + 1.5, x + Math.cos(a) * d, y + Math.sin(a) * d, r, { ice: true, evt: 1 })); } };
// золото видно лише там, де комета вже пролетіла
const hidden = d => d.ev && (d.ev.ld === undefined || d.s > G.s + d.ev.ld + 1);
function comRules(dt) {
  for (const e of W.ev) { if (e.k !== "com" || !e.on || e.gone) continue; if (e.rid) { const p = W.path(G.s + 20), q = 1 - Math.exp(-dt * 2); e.ld = mix(e.ld, 19, 1 - Math.exp(-dt * 1.1)); e.x = mix(e.x, p[0] * .8, q); e.y = mix(e.y, p[1] * .8, q); continue; } const u = G.s - e.s; if (u < 62) continue;
    if (e.ld === undefined) { e.ld = 88; const [x, y] = comAt(e, 1); e.x = x; e.y = y; e.need = e.cn ? Math.round(e.cn * (.46 - .18 * G.aid)) : comNeedN(); e.got = 0; const miss = COMETS.filter(c => !sv.coms.includes(c.id)), old = COMETS.filter(c => sv.coms.includes(c.id)), farm = G.mode === "lvl" && LEVELS[G.lvl].a === "tail" && passed(G.lvl) && Math.random() < .8; e.id = pick(miss.length && !(farm && old.length) ? miss : old).id; sv.comGap = 0; save(); if (!$("card").classList.contains("on")) pop("Комета попереду! Наздоганяй", 0, 12, true); }
    const k = 1 - Math.exp(-dt * 2.6), [x, y] = comRun(e, G.s + e.ld);
    if (e.got >= e.need) { e.cat = (e.cat || 0) + dt; e.ld = mix(e.ld, 0, 1 - Math.exp(-dt * 4)); const q = 1 - Math.exp(-dt * 7 * Math.min(1, e.cat * 1.6)); e.x = mix(e.x, G.x, q); e.y = mix(e.y, G.y, q); G.inv = Math.max(G.inv, .3); if (e.cat > .95) { e.gone = true; comCaught(e); } continue; }
    if (u > e.e - e.s - 6) { e.ld += 90 * dt; if (e.ld > 170) { e.gone = true; pop(`Утекла! Зібрано ${Math.floor(e.got)} з ${e.need}`, G.x, G.y + 2); } continue; }
    e.ld = mix(e.ld, mix(46, 9, clamp(e.got / e.need, 0, 1)), 1 - Math.exp(-dt * 1.5)); e.x = mix(e.x, x, k); e.y = mix(e.y, y, k); }
}
function comCaught(e) {
  const i = COMETS.findIndex(c => c.id === e.id), c = COMETS[i], nw = !sv.coms.includes(c.id); G.comC++; st1("comC"); if (nw) { sv.coms.push(c.id); sv.cores += 2; sv.caps.s++; G.capN++; G.newK.push(c.n); } else sv.cores++; save(); const v = gain(nw ? 60 : 30); heal(20); G.boost = Math.max(G.boost, 1.2); G.shake = .5; G.pulse = 1.6; burst(G.x, G.y, 90, 0x9fd8ff, 17); burst(G.x, G.y, 40, 0xffe0a0, 11); SND.play("win", { vol: .7, step: 1 }); SND.play("frost");
  pop(`Упіймано! +${v}  +${nw ? 2 : 1} ◆`, G.x, G.y + 2.2, true); if (nw) readLater({ k: `Нова комета, ${sv.coms.length} з ${COMETS.length}`, n: c.n, t: c.t, pic: () => comPic(i, 168), rw: "+2 ◆ і срібна капсула" }); else (G.fact = [c.n, c.t], say(`Давня знайома: ${c.n}`));
}

/* ---------- малюнок комети в погоні: ядро, сяйво й хвіст, у якому летиш ---------- */
const wakeM = new T3.Mesh(new T3.LatheGeometry(Array.from({ length: 26 }, (_, i) => new T3.Vector2(.9 + 3.4 * (i / 25) ** .8, 30 * (i / 25) ** 1.2)), 56).rotateX(H), shader({}, "void main(){float q=u.x*6.2832;float n=fb(vec2(sin(q)*2.4,cos(q)*2.4+u.y*4.-t*2.6));float s=smoothstep(.45,.85,fb(vec2(floor(u.x*64.)*1.7,u.y*3.-t*4.)));float e=pow(1.-u.y,1.5)*smoothstep(0.,.06,u.y);vec3 c=mix(vec3(.42,.74,1.),vec3(1.,.86,.62),smoothstep(.35,.7,fb(vec2(u.x*5.,3.))));gl_FragColor=vec4(c*(.10+.55*n*n+s*.5)*e*k,1.);}", { blending: T3.AdditiveBlending })); wakeM.visible = false; S.add(wakeM);
const comGlow = [glowS(0x8fd0ff, 1, .6), glowS(0xeaf6ff, 1, .7)], comN2 = new T3.Mesh(geos[1], std({ map: moonT, bumpMap: moonT, bumpScale: .1, color: 0xdcebf6, roughness: .9, emissive: 0x5aa0d8, emissiveIntensity: .45 })); for (const o of [...comGlow, comN2]) { o.visible = false; S.add(o); }
function comDraw(t, X, Y) {
  const fly = (mode === "fly" || mode === "pick" || CN.k === "out") && G.tun <= 0, e = fly && W.ev.find(e => e.k === "com" && e.ld !== undefined && !e.gone && G.s < e.e + 260), on = !!e; wakeM.visible = comN2.visible = on; for (const g of comGlow) g.visible = on; if (!on) return;
  const z = -e.ld, x = X(e.x, z), y = Y(e.y, z), n = smooth((60 - e.ld) / 45), s = mix(2.2, .72, n), a = smooth((178 - e.ld) / 60); comN2.position.set(x, y, z); comN2.rotation.set(t * .8, t * 1.1, 0); comN2.scale.set(s * 1.15, s * .82, s); comGlow[0].position.set(x, y, z); comGlow[0].scale.setScalar(s * 12); comGlow[0].material.opacity = .62 * a; comGlow[1].position.set(x, y, z + .3); comGlow[1].scale.setScalar(s * 4.8); comGlow[1].material.opacity = .8 * a;
  wakeM.position.set(x, y, z); wakeM.scale.set(s * .72, s * .72, s * .95); wakeM.rotation.set((e.y - G.y) * .012, -(e.x - G.x) * .012, 0); wakeM.material.uniforms.t.value = t; wakeM.material.uniforms.k.value = a * mix(1.25, .85, n);
  if (mode === "fly" && !e.cat && !e.rid && !G.dock && !G.prb && G.s < e.e - 6) { put("dockT", `Наздоганяй комету: ${Math.min(Math.floor(e.got), e.need)} з ${e.need}`); $("dockT").classList.toggle("ok", e.got >= e.need * .6); $("dockT").style.display = "block"; }
}

/* ---------- пауза, щоб прочитати ---------- */
// o: k — рядок угорі, n — назва, t — розповідь, pic — малюнок, rw — нагорода. Показуємо лише нове: знайоме не спиняє політ
const readLater = o => { G.rq.push(o); G.rqT = Math.max(G.rqT, .8); G.inv = Math.max(G.inv, 1.6); };
function readStep(dt) { if (!G.rq.length || mode !== "fly" || G.tun > 0 || G.slow > 0 || G.dock) return; G.inv = Math.max(G.inv, .2); if ((G.rqT -= dt) <= 0) readShow(G.rq.shift()); }
let readAt = 0;
function readShow(o) {
  mode = "pick"; G.hold = 1; ptr.id = null; readAt = performance.now(); $("dockT").style.display = "none"; $("card").classList.remove("on"); $("rdK").textContent = o.k; $("rdN").textContent = o.n; $("rdT").textContent = o.t; $("rdR").textContent = o.rw ? "Нагорода: " + o.rw : ""; $("rdP").replaceChildren(...(o.pic ? [o.pic()] : [])); $("rdP").style.display = o.pic ? "" : "none"; show("read"); SND.play("zone");
}
// випадковий дотик у перші пів секунди не закриває
function readDone() { if (G.hold !== 1 || performance.now() - readAt < 550) return; G.hold = 0; mode = "fly"; show(""); G.inv = Math.max(G.inv, 1.8); G.rqT = .4; SND.play("click"); }
$("rdG").onclick = readDone; addEventListener("keydown", e => { if (mode === "pick" && G.hold === 1 && (e.key === "Enter" || e.code === "Space") && !e.repeat) { e.preventDefault(); readDone(); } });
