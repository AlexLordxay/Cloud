// «Політ зорі»: велетні. Чотири вдачі: щитоносець, рій, двійник і безодня.
"use strict";
// n — ім'я, a — що робити, hp — множник міцності, end — напис, коли його подолано
const GIANT = {
  shield: { n: "Щитоносець", a: "Кам'яний щит кружляє. Бий у просвіт", hp: .62, c: 0xa08a78, e: 0xff4a12, end: "Щитоносця розбито!" },
  swarm: { n: "Володар рою", a: "Кидає каміння підковою. Пірнай у просвіт", hp: .8, c: 0xb8764a, e: 0xff5a10, end: "Володаря рою розбито!" },
  split: { n: "Двійник", a: "Розколеться надвоє. Добий обидві половини", hp: .74, c: 0xa8d4ff, e: 0x2a7aff, ice: 1, end: "Двійника розбито!" },
  pull: { n: "Безодня", a: "Затягує, мов чорна діра. Тримайся збоку, а між подихами бий", hp: .8, c: 0x000000, e: 0xff7a30, end: "Безодню розвіяно!" } }, GKIND = Object.keys(GIANT);
const giantKind = zi => G.mode === "lvl" ? GKIND[G.lvl / 10 | 0] : G.mode === "surv" ? GKIND[(zi / 5 | 0) % 4] : GKIND[(G.chap + G.ring - 1) % 4];
const wrapA = a => Math.atan2(Math.sin(a), Math.cos(a)), giantOpen = () => { const B = G.B; return !B || (B.k !== "shield" || Math.abs(wrapA(B.a)) < 1.0) && !(B.k === "pull" && B.in); }, bodies = () => G.B ? G.B.b.filter(q => q.hp > .01) : [];

function giantSpawn(Bz, zi) {
  const k = giantKind(zi), K = GIANT[k], hp = Math.max(3, Math.round(hpOf(Bz, zi) * K.hp)); G.boss = 1; G.B = { k, z0: zi, max: hp, hp, x: 0, y: 0, z: -150, t: 0, sh: 2, red: 0, ice: !!K.ice, n: K.n, a: 2.4, b: [{ x: 0, y: 0, hp, r: 1, red: 0 }] }; boss.material.color.set(K.c); card(K.n, K.a, ""); SND.play("thunder", { semi: -4, vol: .8 });
}
const giantShot = (b, ax, ay, r, T = 1.3) => { const B = G.B; G.shots.push({ x: b.x, y: b.y, z: B.z + 6, vx: (ax - b.x) / T, vy: (ay - b.y) / T, vz: -(B.z + 6) / T, r, ice: B.ice, k: Math.random() * RK | 0, ax: new T3.Vector3(rnd(-1, 1), 1, rnd(-1, 1)).normalize() }); };
function giantStep(dt, u, zi) {
  const B = G.B; if (!B || G.boss !== 1) return; B.t += dt; B.red = Math.max(0, B.red - dt * 2); const gone = u > .92 || zi !== B.z0, low = 1 - B.hp / B.max, L = bodies(), two = L.length > 1 || B.split; B.z = mix(B.z, gone ? -320 : -58, 1 - Math.exp(-dt * (gone ? .9 : 1.5)));
  B.b.forEach((b, i) => { b.red = Math.max(0, b.red - dt * 2); const p = B.t + i * 3.14; b.x = Math.sin(p * (two ? 1.05 : .8)) * (two ? 4.6 : B.k === "pull" ? 2.2 : 3.4); b.y = 1 + Math.sin(p * 1.15 + i) * (two ? 2.6 : 2); }); const b0 = L[0] || B.b[0]; B.x = b0.x; B.y = b0.y;
  if (gone && B.z < -250) { G.boss = 3; pop("Велетень утік", G.x, G.y + 2); return; } if (gone || B.z < -80) return;
  if (B.k === "shield") B.a = wrapA(B.a + dt * (1.0 + .7 * low));
  if (B.k === "pull") { const c = B.t % 5.6, was = B.in; B.in = c > 2.9; if (B.in && !was) { SND.play("hole", { vol: .8, semi: 2 }); pop("Затягує! Тримайся збоку", G.x, G.y + 2.2, true); }
    if (B.in) { const cx = B.x * .4, cy = B.y * .4, dx = cx - G.x, dy = cy - G.y, d = Math.hypot(dx, dy) || 1, f = (7.6 + 2.6 * low) * smooth((c - 2.9) / .5) * (1 - .4 * G.aid) * (1 - .06 * lvl("grav")); G.tx += dx / d * f * dt; G.ty += dy / d * f * dt; G.shake = Math.max(G.shake, .28); if (d < 1.3) { G.light -= 24 * (1 - .4 * G.aid) * dt; G.shake = .6; } } }
  B.sh -= dt; if (B.sh > 0) return; const hd = hard() * (1 - .25 * G.aid);
  if (B.k === "swarm") { B.sh = mix(2.7, 2.0, low) / hd; const cx = clamp(G.x, -3, 3), cy = clamp(G.y, -2.2, 2.2), gap = Math.atan2(-cy, -cx) + rnd(-.7, .7), r0 = 2.5, n = 8; for (let i = 0; i < n; i++) { const a = gap + 1.0 + (6.283 - 2.0) * i / (n - 1); giantShot(b0, cx + Math.cos(a) * r0, cy + Math.sin(a) * r0, .74, 1.65); } giantShot(b0, cx, cy, 1.0, 1.65); }
  else if (B.k === "split") { B.sh = mix(1.5, 1.05, low) / hd; const b = L[(B.turn = (B.turn || 0) + 1) % L.length]; for (const q of B.split ? [0] : [-1, 1]) giantShot(b, G.x + q * 1.9, G.y + q * rnd(-1, 1), rnd(.8, 1.1)); }
  else if (B.k === "pull") { if (B.in) { B.sh = .3; return; } B.sh = mix(1.15, .85, low) / hd; giantShot(b0, G.x + rnd(-.6, .6), G.y + rnd(-.6, .6), rnd(.8, 1.05)); }
  else { B.sh = mix(1.8, 1.2, low) / hd; giantShot(b0, G.x, G.y, rnd(.85, 1.15)); }
  SND.play("throw", { pan: clamp(b0.x / 6, -.6, .6), far: .25 }); if ((B.gr = (B.gr || 0) + 1) % 4 === 0) SND.play("growl", { vol: .6 + .5 * low, far: .2 });
}
// хвиля спалаху долетіла: куди влучила
function giantWave(w) {
  const B = G.B, R0 = (G.B.split ? 4.2 : 5) + 1.5 * G.aid, b = bodies().map(b => [Math.hypot(b.x - w.x, b.y - w.y), b]).sort((p, q) => p[0] - q[0])[0]; w.hit = 1; if (!b || b[0] > R0 * w.w) return pop("Повз! Ціляй у велетня", G.x, G.y + 2);
  w.on = false; if (B.k === "shield" && Math.abs(wrapA(B.a)) >= 1.0) { burst(w.x, w.y, 26, 0xffd0a0, 13, B.z + 10); SND.play("smash", { vol: .7 }); G.shake = .3; B.def = .5; return pop("Щит! Чекай просвіту", G.x, G.y + 2, true); }
  giantWound(1, b[1]);
}
function giantWound(n, b = bodies()[0]) {
  const B = G.B, K = GIANT[B.k]; if (!b) return; b.hp -= n; B.hp = B.b.reduce((a, q) => a + Math.max(0, q.hp), 0); B.red = b.red = Math.max(b.red, n > .5 ? 1 : .25); if (n > .5) { G.shake = .5; burst(b.x, b.y, 40, K.ice ? 0x9fdcff : 0xffa050, 16, B.z + 7); SND.play("bosshit"); }
  if (B.k === "split" && !B.split && B.hp <= B.max / 2 && B.hp > .01) { B.split = true; const h = Math.max(1, Math.ceil(B.hp / 2)); B.b = [{ x: b.x, y: b.y, hp: h, r: .68, red: 1 }, { x: b.x, y: b.y, hp: h, r: .68, red: 1 }]; B.hp = h * 2; for (let j = 0; j < 3; j++) burst(b.x + rnd(-3, 3), b.y + rnd(-3, 3), 44, 0x9fdcff, 20, B.z + 6); G.shake = 1; SND.play("frost"); SND.play("bosshit"); SND.play("growl", { semi: 4 }); return pop("Розколовся надвоє! Добий обох", 0, 4, true); }
  if (B.hp > .01) { if (b.hp <= .01) { for (let j = 0; j < 3; j++) burst(b.x + rnd(-3, 3), b.y + rnd(-3, 3), 40, 0x9fdcff, 20, B.z + 6); pop("Одного немає! Лишився ще один", 0, 4, true); } else if (n > .5) pop("Влучно! Ще " + Math.ceil(B.hp), b.x * .4, 4.5, true); return; }
  G.boss = 2; G.bosses++; G.z.slain = true; B.x = b.x; B.y = b.y; if (K.ice) st1("ice"); if (Math.random() < .5) { const t = Math.random() < .4 ? "s" : "b"; setTimeout(() => { if (mode === "fly") giveCap(t, "Велетень ховав капсулу!"); }, 1500); } sv.cores++; save(); boss.visible = false; for (let j = 0; j < 5; j++) burst(B.x + rnd(-4, 4), B.y + rnd(-4, 4), 46, [K.ice ? 0x9fdcff : 0xffa050, 0xfff0c8, 0x9a8672][j % 3], 24, B.z + 6); const v = gain(60); pop(`${K.end} +1 ◆ +${v}`, 0, 4, true); G.shake = 1; SND.play("bossdie"); $("flash").style.cssText = "background:#ffe9c4;opacity:.5"; requestAnimationFrame(() => $("flash").style.cssText = "background:#ffe9c4;opacity:0;transition:opacity .7s");
}

/* ---------- малюнок ---------- */
const boss2 = new T3.Mesh(geos[0], boss.material.clone()); boss2.visible = false; S.add(boss2);
// щит: шкаралупа з того самого каменю, що й астероїди, з розжареними тріщинами й широким просвітом
const shellM = (() => { const src = geos[1].index ? geos[1].toNonIndexed() : geos[1], P = src.attributes.position.array, N = src.attributes.normal.array, U = src.attributes.uv.array, p = [], n = [], u = []; for (let i = 0; i < P.length; i += 9) { let x = 0, y = 0, z = 0; for (let k = 0; k < 9; k += 3) { x += P[i + k] / 3; y += P[i + k + 1] / 3; z += P[i + k + 2] / 3; } const th = Math.abs(Math.atan2(x, z)), l = Math.hypot(x, y, z), lim = 1.14 + .15 * Math.sin(y * 7) + .10 * Math.sin(y * 17 + 1); if (th < lim && Math.abs(y / l) < .93) continue; for (let k = 0; k < 9; k++) { p.push(P[i + k]); n.push(N[i + k]); } for (let k = 0; k < 6; k++) u.push(U[i / 9 * 6 + k]); }
  const g = new T3.BufferGeometry(); g.setAttribute("position", new T3.Float32BufferAttribute(p, 3)); g.setAttribute("normal", new T3.Float32BufferAttribute(n, 3)); g.setAttribute("uv", new T3.Float32BufferAttribute(u, 2)); const m = new T3.Mesh(g, std({ map: moonT, bumpMap: moonT, bumpScale: .12, color: 0x8d7a6a, roughness: 1, side: T3.DoubleSide, emissive: 0xff5a18, emissiveMap: moonT, emissiveIntensity: .25 })); m.visible = false; S.add(m); return m; })();
const abyss = new T3.Mesh(new T3.PlaneGeometry(1, 1), shader({}, BH)); abyss.visible = false; S.add(abyss); const suck = cloud(90, 1.1); suck.m.visible = false; const SK0 = Array.from({ length: 90 }, () => [rnd(0, 6.283), Math.random(), rnd(.7, 1.3)]);
function giantDraw(t) {
  const B = G.B, on = G.boss === 1 && G.tun <= 0 && !!B; boss.visible = boss2.visible = shellM.visible = abyss.visible = suck.m.visible = false; if (!on) return; const K = GIANT[B.k], low = 1 - B.hp / B.max;
  [boss, boss2].forEach((m, i) => { const b = B.b[i]; if (!b || b.hp <= .01 || B.k === "pull") return; m.visible = true; m.position.set(b.x, b.y, B.z); m.scale.setScalar((7.5 * b.r) + b.red * .5); m.rotation.set(t * .25 + i, t * .35 * (i ? -1 : 1), 0); m.material.color.set(K.c); m.material.emissive.set(K.e); m.material.emissiveIntensity = (B.k === "shield" ? .35 : 0) + low * .8 + b.red * 1.6; });
  if (B.k === "shield") { B.def = Math.max(0, (B.def || 0) - .016); shellM.visible = true; shellM.position.set(B.x, B.y, B.z); shellM.scale.set(10.2, 11.4, 10.2); shellM.rotation.set(.12 * Math.sin(t), B.a, .08); shellM.material.emissiveIntensity = .2 + 1.6 * (B.def || 0) + .25 * low; }
  if (B.k === "pull") { abyss.visible = true; abyss.position.set(B.x, B.y, B.z); abyss.quaternion.copy(cam.quaternion); abyss.scale.setScalar(42 * (1 + .05 * Math.sin(t * 2) + .16 * B.red)); abyss.material.uniforms.t.value = t * (1.2 + 2 * low); abyss.material.uniforms.k.value = 1 + .9 * B.red + .4 * low; if (B.in) { suck.m.visible = true; SK0.forEach(([a, u, r], i) => { const q = (u + t * .55 * r) % 1, R = 7.5 * (1 - q) ** .8 + .4, z = mix(3, B.z + 4, q), an = a + q * 5, f = q * .55; suck.p.setXYZ(i, mix(G.x * .5, B.x, q) + Math.cos(an) * R, mix(G.y * .5, B.y, q) + Math.sin(an) * R, z); const k = Math.sin(q * 3.14) * .9; suck.c.setXYZ(i, k, k * (.55 + f * .3), k * .28); }); suck.p.needsUpdate = suck.c.needsUpdate = true; } }
}
