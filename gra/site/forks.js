// «Політ зорі»: розвилка — скеля ділить дорогу. З одного боку спокійно, з другого каміння, золото й приз.
"use strict";
EVT.frk = { n: "Розвилка", a: "", f: "", len: 150 };
const FKA = 26, FKB = 136, FKW = 1.25;      // де починається й кінчається скеля, найменша відстань героя від середини
const fkOk = z => !z.boss && !z.mut.some(m => ["fronts", "loops", "holes", "shrink"].includes(m)) && !["moon", "saturn", "sgr", "pulsar", "sun", "proxima", "helio", "venus"].includes(z.id), fkOdds = (plan, l) => plan.mode === "surv" ? .13 : l ? plan.lvl < 4 || AIM[l.a].run || ["boss", "rescue", "tail", "tun"].includes(l.a) ? 0 : .42 : .5;
const fkRoad = (e, s, side) => { const u = s - e.s; return [side * (3.05 + .85 * Math.sin(u * .085 + e.h)), 1.7 * Math.sin(u * .062 + e.h * 2 + side)]; };
BUILD.frk = (e, T) => {
  e.d = e.q; for (let i = T.dust.length - 1; i >= 0; i--) { const d = T.dust[i]; if (!d.ev && d.s > e.s + 4 && d.s < e.e + 4) T.dust.splice(i, 1); }
  for (let s = e.s + 6; s < e.s + 22; s += 4.6) { const k = smooth((s - e.s - 4) / 20); for (const q of [-1, 1]) { const [x, y] = fkRoad(e, s, q); T.dust.push({ s, x: x * k, y, fk: 1 }); } }
  for (let s = e.s + 25; s < e.s + 140; s += 4.6) { const [x, y] = fkRoad(e, s, -e.d); T.dust.push({ s, x, y, fk: 1 }); }
  for (let s = e.s + 28, i = 0; s < e.s + 134; s += 5.9, i++) { const [x, y] = fkRoad(e, s, e.d); T.dust.push({ s, x, y, g: 1, fk: 1 }); if (i % 2 === 0 && s < e.s + 126) { const r = rnd(.72, 1.05), d = r * .85 + .52 + rnd(.3, .75), a = rnd(0, 6.283), rx = clamp(x + Math.cos(a) * d, e.d > 0 ? 1.9 : -4.9, e.d > 0 ? 4.9 : -1.9), ry = clamp(y + Math.sin(a) * d * (Math.abs(rx - x) < .6 ? 1.25 : 1), -4, 4); if (Math.hypot(rx - x, ry - y) > r * .85 + .6) T.guards.push(T.mk(s + 2.4, rx, ry, r, { evt: 1, vx: rnd(-.03, .03), vy: rnd(-.05, .05) })); } }
  const [px, py] = fkRoad(e, e.s + 139, e.d); if (Math.random() < .5) T.prize.push({ s: e.s + 139, x: px, y: py, t: randT() }); else T.bub.push({ s: e.s + 139, x: px, y: py, t: "star", evt: 1 });
};
// дорога по той бік скелі не тягне до себе ні помічника, ні автопілота
const otherLane = d => !!d.fk && d.x * G.x < 0;
function forkRules(dt) {
  G.fkS = 0; for (const e of W.ev) { if (e.k !== "frk" || G.s < e.s - 4 || G.s > e.e) continue; const u = G.s - e.s;
    if (u < FKA) { if (G.aid && u > 8 && Math.abs(G.x) < 1.6) G.tx += (Math.abs(G.x) < .3 ? -e.d : Math.sign(G.x)) * 7 * G.aid * dt; continue; }
    if (!e.side) { e.side = G.x < 0 ? -1 : 1; if (Math.abs(G.x) < .85) { G.x = e.side * FKW; G.tx = e.side * 2.2; hurt(12, "Просто в скелю!"); } const risk = e.side === e.d; st1(risk ? "fkRisk" : "fkCalm"); pop(risk ? "Небезпечний бік: золото твоє!" : "Спокійний бік", G.x, G.y + 2.2, true); SND.play("gate", { step: risk ? 2 : 0 }); }
    if (u > FKB) { if (!e.out) { e.out = true; if (e.side === e.d) { const v = gain(25); pop("Небезпечну дорогу пройдено! +" + v, G.x, G.y + 2.2, true); SND.play("bonus", { step: 2 }); } } continue; }
    G.fkS = e.side; const m = FKW - .02; if (G.x * e.side < m) { G.x = e.side * FKW; if (G.tx * e.side < FKW) G.tx = e.side * FKW; if ((G.fkT = (G.fkT || 0) - dt) <= 0) { G.fkT = .22; G.shake = Math.max(G.shake, .3); burst(G.x - e.side * .5, G.y, 8, 0xffc080, 6); SND.play("smash", { vol: .28 }); } } }
}

/* ---------- малюнок: гряда з гострим носом і два кільця-знаки ---------- */
const FS = 130, FC2 = 40; let ridge = null, sign = null;
function buildRidge() {
  // камінь: кілька шарів шуму — великі плечі, брили, дрібні сколи
  const h3 = (x, y, z) => { const v = Math.sin(x * 127.1 + y * 311.7 + z * 74.7) * 43758.5453; return v - Math.floor(v); }, n3 = (x, y, z) => { const i = Math.floor(x), j = Math.floor(y), k = Math.floor(z), f = v => v * v * (3 - 2 * v), a = f(x - i), b = f(y - j), c = f(z - k); let r = 0; for (let q = 0; q < 8; q++) { const u = q & 1, v = q >> 1 & 1, w = q >> 2; r += h3(i + u, j + v, k + w) * (u ? a : 1 - a) * (v ? b : 1 - b) * (w ? c : 1 - c); } return r - .5; }, fb3 = (x, y, z) => n3(x, y, z) + .5 * n3(x * 2.1 + 7, y * 2.1, z * 2.1) + .26 * n3(x * 4.3, y * 4.3 + 3, z * 4.3) + .15 * n3(x * 8.7, y * 8.7, z * 8.7 + 5);
  const g = new T3.BufferGeometry(), n = (FS + 1) * (FC2 + 1), U = [], I = [], sh = [], L1 = FKB - FKA;
  for (let j = 0; j <= FS; j++) for (let i = 0; i <= FC2; i++) { const b = i / FC2 * 6.2832, u = j / FS, w = Math.pow(Math.min(1, u * 8, (1 - u) * 8), .6), c = Math.cos(b), q = Math.sin(b), Z = u * L1, x0 = Math.sign(c) * Math.pow(Math.abs(c), .7) * (q > 0 ? 1 - .45 * q * q : 1), hi = 4.4 + 2.2 * n3(Z * .11, 1, 2) + 1.6 * n3(Z * .37, 5, 2), y = q > 0 ? -2.4 + q * (hi + 2.4) * (.5 + .5 * w) : -2.4 + q * 8, d = fb3(x0 * .9 + (c > 0 ? 9 : 0), y * .42, Z * .30); sh.push([(x0 * (.66 + .34 * Math.abs(d) * 1.4) + d * .62 * Math.sign(c || 1)) * w, y + .8 * fb3(Z * .5, y * .5, 3) * w, u]); U.push(Z / 8.5, y / 6.5 + (c > 0 ? .5 : 0)); if (j < FS && i < FC2) { const v = j * (FC2 + 1) + i; I.push(v, v + 1, v + FC2 + 1, v + 1, v + FC2 + 2, v + FC2 + 1); } }
  g.setAttribute("position", new T3.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute("color", new T3.BufferAttribute(new Float32Array(n * 3), 3)); g.setAttribute("uv", new T3.Float32BufferAttribute(U, 2)); g.setIndex(I); const P = g.attributes.position; sh.forEach(([x, y, u], v) => P.setXYZ(v, x, y, -u * L1)); g.computeVertexNormals();
  const tx = moonT.clone(); tx.wrapS = tx.wrapT = T3.MirroredRepeatWrapping; tx.needsUpdate = true; ridge = new T3.Mesh(g, std({ map: tx, bumpMap: tx, bumpScale: .14, roughness: 1, vertexColors: true, side: T3.DoubleSide })); ridge.frustumCulled = false; ridge.userData = { sh, d: 0 }; S.add(ridge);
  const lab = (t, c) => canvasTex(512, 128, (x, w, h) => { x.font = "600 58px Commissioner,sans-serif"; x.textAlign = "center"; x.textBaseline = "middle"; x.shadowColor = "#000"; x.shadowBlur = 16; x.fillStyle = c; x.fillText(t, w / 2, h / 2); x.fillText(t, w / 2, h / 2); });
  sign = [["Спокійно", "#a9d2ff", 0x2a78ff], ["Ризик і золото", "#ffd982", 0xff8c14]].map(([t, css, c]) => { const q = new T3.Group(), s = new T3.Sprite(new T3.SpriteMaterial({ map: lab(t, css), transparent: true, depthWrite: false, fog: false })); s.scale.set(6, 1.5, 1); s.position.y = 2.75; q.add(new T3.Mesh(new T3.TorusGeometry(1.85, .07, 10, 90), add(c, 1)), new T3.Mesh(new T3.TorusGeometry(1.85, .22, 10, 60), add(c, .22)), glowS(c, 6.4, .34), s); q.visible = false; S.add(q); return q; });
}
function forkDraw(t, X, Y) {
  const fly = (mode === "fly" || mode === "pick") && G.tun <= 0, e = fly && W.ev.find(e => e.k === "frk" && G.s > e.s - 230 && G.s < e.e + 26); if (e && !ridge && moonT.image) buildRidge(); if (!ridge) return; ridge.visible = !!e; for (const s of sign) s.visible = false; if (!e) return; const R1 = ridge.userData, P = ridge.geometry.attributes.position, L1 = FKB - FKA;
  if (R1.d !== e.d) { R1.d = e.d; const C = ridge.geometry.attributes.color; R1.sh.forEach(([x], q) => { const k = clamp(x * e.d * 1.6, -1, 1) * .5 + .5; C.setXYZ(q, mix(.36, .70, k), mix(.42, .50, k), mix(.52, .34, k)); }); C.needsUpdate = true; }
  R1.sh.forEach(([x, y, u], q) => { const z = G.s - (e.s + FKA + u * L1); P.setXYZ(q, X(x, z), Y(y, z), z); }); P.needsUpdate = true;
  const zs = G.s - (e.s + 21); if (zs < 8 && zs > -200) for (const [i, s] of [[0, -e.d], [1, e.d]]) { const g = sign[i], [x, y] = fkRoad(e, e.s + 21, s), k = smooth((zs + 200) / 50); g.visible = true; g.position.set(X(x, zs), Y(y * .5, zs), zs); g.scale.setScalar(k * (1 + .04 * Math.sin(t * 4 + i))); g.children[3].scale.set(6 * (1 + .9 * smooth((-zs - 20) / 90)), 1.5 * (1 + .9 * smooth((-zs - 20) / 90)), 1); }
}
