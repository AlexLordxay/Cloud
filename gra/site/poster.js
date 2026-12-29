// «Політ зорі»: картка польоту для сторіз, 1080×1920. Тло — справжній кадр зі сцени гри (герой, його хвіст, місце, куди долетіли) або сузір'я з карти неба.
"use strict";
const PW = 1080, PH = 1920, PC = new T3.PerspectiveCamera(46, PW / PH, .1, 1600), framed = (() => { try { return window.top !== window; } catch { return true; } })();
const cardC = document.createElement("canvas"); cardC.width = PW; cardC.height = PH; let poT = "", poF = null;
// намалювати щось у повному розмірі картки й повернути екран, яким він був
function shotTo(f) { const g = cardC.getContext("2d"); try { R.setPixelRatio(1); R.setSize(PW, PH, false); f(); g.drawImage(R.domElement, 0, 0, PW, PH); } finally { size(); if (mode === "sky") skyStep(0); else draw(0); } return g; }

/* ---------- кадр польоту ---------- */
// де планета на картці: кутовий радіус, зсув від середини (градуси)
const PSH = { saturn: [8.2, 1.5, 9.5], sun: [12, 7, 13], earth: [15, 2, 14], proxima: [12, -7, 13], pluto: [13, -6, 12], jupiter: [17, 8, 13] };
function flightShot(id) {
  const on = S.children.map(o => o.visible), b0 = S.background.clone(), F = [S.fog.near, S.fog.far, S.fog.color.clone()], h0 = hist.map(h => [...h]), P = ZONES[id], t = clock || 1, D = 8.6, ice = id === "kuiper" || id === "comet" || id === "uranus";
  shotTo(() => {
    S.children.forEach((o, i) => o.visible = i < SKYK && on[i]); S.background.set(0x03050c); S.fog.near = 500; S.fog.far = 1500; PC.position.set(0, 1.1, D); PC.rotation.set(-.035, 0, 0); PC.updateMatrixWorld(); cam.quaternion.copy(PC.quaternion); const put = (a, b, d) => new T3.Vector3(Math.tan(a * RD), Math.tan(b * RD), -1).normalize().multiplyScalar(d).applyQuaternion(PC.quaternion).add(PC.position);
    if (P.r && !P.rock) { const [r, x, y] = PSH[id] || [15, 7, 13], g = P.g; g.visible = true; g.position.copy(put(x, y, P.r / Math.sin(r * RD))); if (P.tail) P.tail.material.uniforms.t.value = t; }
    if (id === "sgr") { sgrM.visible = true; sgrM.position.copy(put(1, 10, 420)); sgrM.quaternion.copy(PC.quaternion); sgrM.scale.setScalar(400); sgrM.material.uniforms.t.value = t; sgrM.material.uniforms.k.value = 1; }
    if (!P.r || P.rock || id === "rogue") { nebM.visible = id !== "belt" && id !== "sgr"; nebM.material.uniforms.k.value = id === "orion" ? 1.1 : .5; nebM.material.uniforms.t.value = t; }
    // каміння: кілька великих брил по краях і дрібні вглиб; положення стале, щоб картка не мінялася
    const big = !P.r || P.rock ? id === "orion" || id === "sgr" || id === "pulsar" ? 0 : 5 : 0, c = [0, 0, 0, 0], rs = i => { const x = Math.sin(i * 127.1 + 9) * 43758.5453; return x - Math.floor(x); }; const rock = (i, a, b, d, r) => { const k = i % 4; Q.setFromAxisAngle(V.set(rs(i) - .5, rs(i + 9) - .5, rs(i + 5) - .5).normalize(), rs(i + 3) * 6.28); M.compose(put(a, b, d), Q, Z.setScalar(r)); rocks[k].setMatrixAt(c[k], M); rocks[k].setColorAt(c[k]++, col.set(ice ? 0xcfe6ff : 0xb9a48e)); };
    [[8, 14, 52, 9.5], [-11, 8, 60, 6], [-7, 19, 90, 6], [12, 2, 46, 3], [-13, 17, 74, 5]].slice(0, big).forEach((q, i) => rock(i + 1, ...q)); for (let i = 0; i < 34; i++) rock(i + 10, (rs(i) - .5) * 34, -6 + rs(i + 50) * 30, 34 + rs(i + 70) * 120, .25 + .9 * rs(i + 90) ** 3); rock(77, -10.5, -5, 15, .55); rock(78, 11.5, 2.5, 19, .75);
    rocks.forEach((m, k) => { m.visible = true; m.count = c[k]; m.instanceMatrix.needsUpdate = true; m.instanceColor.needsUpdate = true; });
    // герой із хвостом, що вигинається до глядача
    const pl = HR.plane, x = -.42, y = pl > 2 ? 1.42 : 1.34; hist.forEach((h, i) => { const k = i / (TS - 1); h[0] = x - 1.2 * k * k; h[1] = y - .30 * Math.min(1, k * 7) - 1.4 * k; }); drawTail(t, .35); for (let v = 0, n = tc.length / 3, S2 = (TS - 1) * 2; v < n; v++) { const e = (v % S2 >> 1) + v % 2, f = smooth((e / (TS - 1) - .13) / .30); tc[v * 3] *= f; tc[v * 3 + 1] *= f; tc[v * 3 + 2] *= f; } tail.visible = halo.visible = true; tail.material.opacity = 1; halo.position.set(x, y, -.5); halo.scale.setScalar(5); halo.material.opacity = .5 * (HR.haloK || 1); lamp.position.set(x, y, HR.plane ? 1 : -2.2); lamp.intensity = 2.6;
    if (HR.plane) { orb.visible = true; orb.position.set(x, y, 0); orb.quaternion.copy(PC.quaternion); orb.scale.setScalar(pl > 2 ? 1.02 : .84); orb.material.uniforms.f.value = 6; orb.material.uniforms.k.value = 1.05; } else { hero.visible = true; hero.position.set(x, y, 0); hero.scale.setScalar(.92); heroStep(t); }
    PC.clearViewOffset(); R.render(S, PC);
    // нитки хвоста на великому полотні затонкі: домальовуємо їх зі зсувом на точку-дві
    const vis = S.children.map(o => o.visible), bk = S.background; S.children.forEach(o => o.visible = o === tail); S.background = null; R.autoClear = false; tail.material.opacity = .55; for (const [a, b] of [[1, 0], [0, 1], [1, 1]]) { PC.setViewOffset(PW, PH, a, b, PW, PH); R.render(S, PC); } R.autoClear = true; PC.clearViewOffset(); S.background = bk; S.children.forEach((o, i) => o.visible = vis[i]);
  });
  S.children.forEach((o, i) => o.visible = on[i]); S.background.copy(b0); S.fog.near = F[0]; S.fog.far = F[1]; S.fog.color.copy(F[2]); hist.forEach((h, i) => { h[0] = h0[i][0]; h[1] = h0[i][1]; }); draw(0);
}
/* ---------- кадр сузір'я ---------- */
function skyShot(i) {
  const K = KY, C = CONG[i], f = 2 * Math.atan(C.R * PH / 2 / Math.min(PW * .42, PH * .172)) / RD; skyFocus(i, true); K.fov = K.af = f; K.nk = 1.05; K.neb.visible = true; C.s.forEach((_, j) => K.F[COFF[i] + j] = 0); K.W.fill(0); K.W[i] = 1; const rr = R.render; R.render = () => {}; try { K.seg.forEach(s => { if (s.i === i) s.o = 1; }); skyStep(.001); } finally { R.render = rr; } K.fov = f; K.nk = 1.05; K.neb.material.uniforms.k.value = 1.05; K.neb.visible = true;
  shotTo(() => { skyFrame(PW, PH, .145, false, 2.5); R.render(KS, KC); }); skyFocus(i, true);
}

/* ---------- напис ---------- */
const poFont = (s, f = "u") => ({ u: `600 ${s}px Unbounded, sans-serif`, c: `600 ${s}px Commissioner, sans-serif`, m: `500 ${s}px Commissioner, sans-serif`, l: `italic 700 ${s}px Cormorant, Georgia, serif` })[f];
const wrapT = (g, t, w) => { const o = [""]; for (const q of t.replace(/(^| )([А-ЯІЇЄҐа-яіїєґ]{1,2}) /g, "$1$2\u00a0").split(" ")) { const n = o[o.length - 1] ? o[o.length - 1] + " " + q : q; if (g.measureText(n).width > w && o[o.length - 1]) o.push(q); else o[o.length - 1] = n; } return o; }, balT = (g, t, w) => { const n = wrapT(g, t, w).length; if (n < 2) return [t]; let k = w; while (k > 200 && wrapT(g, t, k - 20).length === n) k -= 20; return wrapT(g, t, k); };
function starAt(g, x, y, r, c) { g.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, q = i % 2 ? r * .46 : r; g.lineTo(x + Math.cos(a) * q, y + Math.sin(a) * q); } g.closePath(); if (c) { g.save(); g.shadowColor = c; g.shadowBlur = r * .7; g.fillStyle = c; g.fill(); g.restore(); } else { g.fillStyle = "rgba(150,170,215,.16)"; g.fill(); g.lineWidth = 4; g.strokeStyle = "rgba(170,190,235,.5)"; g.stroke(); } }
// d: k — рядок над назвою, h — назва, st — маска зір, n — [[число, підпис]], t — розповідь, q — заклик
function lettering(d) {
  const g = cardC.getContext("2d"), X = PW / 2; g.textAlign = "center"; g.textBaseline = "alphabetic"; g.lineJoin = "round"; let a = g.createLinearGradient(0, 0, 0, 460); a.addColorStop(0, "rgba(2,4,10,.72)"); a.addColorStop(1, "rgba(2,4,10,0)"); g.fillStyle = a; g.fillRect(0, 0, PW, 460);
  // знизу вгору: так блок завжди стоїть над смугою, яку закриває інстаграм
  g.font = poFont(d.h.length > 15 ? 74 : d.h.length > 9 ? 92 : 122); const hs = +/(\d+)px/.exec(g.font)[1], hl = balT(g, d.h, 960); g.font = poFont(42, "m"); const tl = d.t ? balT(g, d.t, 900) : []; g.font = poFont(46, "c"); const ql = balT(g, d.q, 940); const H1 = 64 + hl.length * hs * 1.12 + (d.st !== undefined ? 150 : 0) + (d.n ? 172 : 0) + (tl.length ? tl.length * 57 + 26 : 0) + ql.length * 58 + 96; let y = 1690 - H1;
  a = g.createLinearGradient(0, y - 330, 0, y + 120); a.addColorStop(0, "rgba(3,5,12,0)"); a.addColorStop(1, "rgba(3,5,12,.80)"); g.fillStyle = a; g.fillRect(0, y - 330, PW, 450); g.fillStyle = "rgba(3,5,12,.80)"; g.fillRect(0, y + 120, PW, PH);
  a = g.createLinearGradient(X - 210, 0, X + 210, 0); a.addColorStop(0, "#f3b964"); a.addColorStop(.5, "#ee9d86"); a.addColorStop(1, "#9cc2ff"); g.fillStyle = a; g.font = poFont(104, "l"); g.shadowColor = "rgba(0,0,0,.7)"; g.shadowBlur = 22; g.fillText("Небозвід", X, 292); g.fillStyle = "#e9edf6"; g.font = poFont(38, "c"); g.fillText("Гра «Політ зорі»", X, 352); g.shadowBlur = 0;
  g.fillStyle = "#9cc2ff"; g.font = poFont(43, "c"); g.fillText(d.k, X, y + 40); y += 64; g.fillStyle = "#fff"; g.font = poFont(hs); for (const l of hl) { y += hs * 1.12; g.fillText(l, X, y - hs * .12); }
  if (d.st !== undefined) { [0, 1, 2].forEach(i => starAt(g, X + (i - 1) * 150, y + 92 - (i === 1 ? 8 : 0), i === 1 ? 64 : 56, d.st & 1 << i ? SCOL[i].css : null)); y += 150; }
  if (d.n) { const w = 900 / d.n.length; d.n.forEach(([v, s], i) => { const x = X + (i - (d.n.length - 1) / 2) * w; let z = 62; g.fillStyle = "#ffd58a"; do g.font = poFont(z); while (g.measureText(v).width > w - 30 && (z -= 3) > 26); g.fillText(v, x, y + 92); g.fillStyle = "#b9c5de"; g.font = poFont(36, "m"); g.fillText(s, x, y + 142); }); y += 172; }
  if (tl.length) { y += 26; g.fillStyle = "#dfe6f4"; g.font = poFont(42, "m"); for (const l of tl) { y += 57; g.fillText(l, X, y - 12); } }
  y += 34; g.fillStyle = "#f3b964"; g.font = poFont(46, "c"); for (const l of ql) { y += 58; g.fillText(l, X, y - 10); } g.fillStyle = "#93a2c4"; g.font = poFont(36, "m"); g.fillText((LINK.includes("nebozvid.com.ua") ? "nebozvid.com.ua/gra" : "@nebozvid") + (d.c || ""), X, y + 50);
}
const zonePic = l => l.find(q => ZONES[q].r && !ZONES[q].rock) || l[0], sp4 = n => sp3(Math.floor(n));
function flightData() {
  const tm = [mmss(G.t), "час"], mul = ["×" + G.maxMul, "серія"], w = Math.max(1, G.zone + 1), at0 = ZS[clamp(G.zone, 0, ZS.length - 1)].id;
  if (G.mode === "lvl") { const l = LEVELS[G.lvl], z = l.a === "sling" ? "sgr" : l.a === "boss" ? l.z[l.z.length - 1] : zonePic(l.z); return { z, k: G.win ? `${WORLDS[l.w].n} · рівень ${G.lvl + 1}` : `Рівень ${G.lvl + 1} поки не здається`, h: l.n, st: maskOf(G.lvl), n: [["✦ " + sp4(G.dust), "пилу"], mul, tm], q: G.win ? "А ти впіймаєш усі три зорі?" : "А тобі вдасться?" }; }
  if (G.day) { const k = dayOf().k; return { z: at0, k: `Політ дня · ${dayName(k)}`, h: `Хвиля ${w}`, n: [[sp4(G.s), "відстань"], mul, tm], q: "Сьогодні шлях однаковий для всіх. Долетиш далі?" }; }
  if (G.mode === "surv") return { z: at0, k: Math.floor(G.s) >= sv.surv.dist ? "Виживання · новий рекорд" : "Виживання", h: `Хвиля ${w}`, n: [[sp4(G.s), "відстань"], mul, tm], q: "А ти протримаєшся довше?" };
  const C = CHAPTERS[G.chap]; return { z: G.win ? C.z[C.z.length - 1] : at0, k: G.win ? "Розділ подорожі пройдено" : "Велика подорож", h: C.n, n: [["✦ " + sp4(G.dust), "пилу"], mul, tm], q: "А ти долетиш далі?" };
}

/* ---------- вікно ---------- */
async function posterOpen(make, text) {
  poT = text; poF = null; const I = $("poI"); I.removeAttribute("src"); I.classList.remove("on"); $("poB").replaceChildren(cardC); $("post").classList.add("on"); $("poS").style.display = "none"; $("poH").textContent = "Готую картку…"; cardC.getContext("2d").clearRect(0, 0, PW, PH); await new Promise(r => setTimeout(r, 60));
  try { await Promise.all(["u", "c", "m", "l"].map(f => document.fonts.load(poFont(40, f), "Політ"))); } catch {} make(); const url = cardC.toDataURL("image/jpeg", .93); I.onload = () => I.classList.add("on"); I.src = url;
  const b = await new Promise(r => cardC.toBlob(r, "image/jpeg", .93)); try { poF = new File([b], "polit-zori.jpg", { type: "image/jpeg" }); } catch {} const can = !framed && poF && navigator.canShare && navigator.canShare({ files: [poF] }), touch = matchMedia("(pointer:coarse)").matches; $("poS").style.display = framed ? "none" : ""; $("poS").textContent = can ? "Надіслати" : "Зберегти"; $("poS").dataset.k = can ? "s" : "d";
  $("poH").textContent = can ? "Надішли в сторіз або друзям" : framed ? touch ? "Затисни картку пальцем і вибери «Зберегти». Або зроби знімок екрана" : "Натисни на картку правою кнопкою і вибери «Зберегти зображення»" : "Картка готова";
}
const posterFlight = () => { const d = flightData(); posterOpen(() => { flightShot(d.z); lettering(d); }, shareText); };
const posterSky = i => posterOpen(() => { const D = CONI[i], n = litMax(); skyShot(i); lettering({ c: " · тло: ESO/S. Brunier", k: `Сузір'я складено · ${sv.sky.d} з ${CONG.length}`, h: D.n, t: D.t, q: `Упіймано ${sv.sky.n} ${plur(sv.sky.n, "зорю", "зорі", "зір")} зі ${SKYN}. А ти складеш своє небо?` }); }, `Моє сузір'я ${CONI[i].n} у грі «Політ зорі» складено! Упіймано зір: ${sv.sky.n} зі ${SKYN}. А ти складеш своє небо? ${LINK}`);
$("poS").onclick = async () => { if ($("poS").dataset.k === "s") { try { await navigator.share({ files: [poF], text: poT }); return; } catch (e) { if (e.name === "AbortError") return; } } const a = document.createElement("a"); a.href = cardC.toDataURL("image/jpeg", .93); a.download = "polit-zori.jpg"; a.click(); };
$("poC").onclick = async () => { try { await navigator.clipboard.writeText(poT); $("poH").textContent = "Текст із посиланням скопійовано. Додай його до картки"; } catch { $("poH").textContent = poT; } };
const posterHide = () => $("post").classList.remove("on"); $("poX").onclick = posterHide; $("post").addEventListener("click", e => { if (e.target === $("post")) posterHide(); }); addEventListener("keydown", e => { if (e.key === "Escape" && $("post").classList.contains("on")) { e.stopImmediatePropagation(); posterHide(); } }, true);
