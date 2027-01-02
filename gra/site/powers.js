// «Політ зорі»: сила героя — у кожного своя, заряджається пилом, вмикається кнопкою ліворуч унизу.
"use strict";
// need — скільки пилинок на заряд, t — скільки секунд діє, i — значок, d — що робить (видно в майстерні)
const POWER = {
  soul: { n: "Тепло душі", d: "Повертає третину світла", need: 44, i: "M12 21C5 16 3 12 4 8.5c1.5-4 6-4 8-.5 2-3.5 6.5-3.5 8 .5 1 3.5-1 7.5-8 12.5z" },
  comet: { n: "Крижаний подих", d: "Уповільнює все довкола на 4 секунди", need: 42, t: 4, i: "M12 2v20M3.3 7l17.4 10M20.7 7L3.3 17M9 4l3 3 3-3M9 20l3-3 3 3" },
  meteor: { n: "Таран", d: "3 секунди трощить каміння собою", need: 48, i: "M12 3c1 4 5 6 5 11a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 1-3-1-6 1-10z" },
  saturn: { n: "Кільця", d: "5 секунд кільця нищать каміння довкола", need: 46, t: 5, i: "M12 8a4 4 0 1 0 0 8 4 4 0 1 0 0-8M4 15c-2 2-1.5 3.5 1 3.2 3-.3 8-3 12-6.2s5.5-6 4-7c-1.2-.7-3 0-4 .6" },
  voyager: { n: "Гравітаційний маневр", d: "Вмикає форсаж без балона", need: 42, i: "M4 5l7 7-7 7M12 5l7 7-7 7" },
  astro: { n: "Скафандр", d: "Дає щит на один удар", need: 46, i: "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z" },
  pulsar: { n: "Залп", d: "П'ять спалахів поспіль", need: 44, t: .8, i: "M12 9a3 3 0 1 0 0 6 3 3 0 1 0 0-6M12 1v5M12 18v5M1 12h5M18 12h5M4.5 4.5l3 3M16.5 16.5l3 3" },
  hole: { n: "Поглинання", d: "Втягує все каміння попереду", need: 46, t: .9, i: "M12 9.5a2.5 2.5 0 1 0 0 5 2.5 2.5 0 1 0 0-5M4 12a8 8 0 0 1 8-8M20 12a8 8 0 0 1-8 8M7.5 5l4.5-1-1-3.5M16.5 19L12 20l1 3.5" },
  auro: { n: "Полярне сяйво", d: "Миттєво запалює зоряний вогонь", need: 50, i: "M3 18c2-9 4-9 5-5s3 4 4-3 3-7 4 0 3 5 5-3" } };
const powId = () => dayOn ? "soul" : sv.skin, powOf = () => POWER[powId()] || POWER.soul;
function powCharge(n) { if (G.tut || G.pwT > 0 || G.pw >= 1) return; G.pw = Math.min(1, G.pw + n / powOf().need); if (G.pw < 1) return; SND.play("mul", { step: 2, vol: .8 }); if (!sv.pwSeen) { const P = powOf(); $("pw").classList.add("hint"); card("Сила героя готова!", `${P.n}: ${P.d[0].toLowerCase() + P.d.slice(1)}. Кнопка ліворуч унизу`, ""); } }
function power() {
  if (mode !== "fly" || G.tun > 0 || G.slow > 0 || G.tut) return; const P = powOf(), id = powId(); if (G.pwT > 0) return; if (G.pw < 1) return pop(`Ще ${Math.ceil((1 - G.pw) * P.need)} пилинок до сили героя`); if (id === "voyager" && G.nt > 0) return;
  G.pw = 0; G.pwN++; st1("pow"); if (!sv.pwSeen) { sv.pwSeen = 1; save(); } $("pw").classList.remove("hint"); G.pulse = 1.6; G.shake = Math.max(G.shake, .4); burst(G.x, G.y, 44, HR.halo, 12); pop(P.n + "!", G.x, G.y + 2.2, true); SND.play("power", { step: 0 }); if (navigator.vibrate) try { navigator.vibrate(35); } catch {}
  if (id === "soul") { const n = .34 * G.max / (G.mode === "surv" ? 1 + .05 * zoneH() : 1); G.light = Math.min(G.max, G.light + n); for (let i = 0; i < 3; i++) burst(G.x, G.y, 30, 0xffd48a, 5 + i * 5); }
  if (id === "meteor") { G.star = Math.max(G.star, 3.2); G.boost = Math.max(G.boost, 1); } if (id === "voyager") { G.nt = NT; SND.play("nitro", { vol: .8 }); } if (id === "astro") { G.shield = Math.min(4, G.shield + 1); SND.play("shield"); } if (id === "auro") comet(); if (P.t) G.pwT = P.t; G.pwK = 0;
  if (id === "hole") { SND.play("hole", { vol: .7, semi: 4 }); for (const q of W.rock) { const z = G.s - q.s; if (z > 2) continue; if (z < -50) break; if (q.far || q.hit || q.cage) continue; const [x, y] = at(q, z); if (Math.hypot(x - G.x, y - G.y) > 7) continue; q.hit = true; G.sk.push({ x, y, z, x0: x, y0: y, z0: z, r: q.r, k: q.k, ax: q.ax, sat: q.sat, ice: q.ice, t: -Math.abs(z) / 110 }); } for (const q of G.shots) { q.dead = true; G.sk.push({ x: q.x, y: q.y, z: q.z, x0: q.x, y0: q.y, z0: q.z, r: q.r, k: q.k, ax: q.ax, ice: q.ice, t: 0 }); } }
}
// у скільки разів повільніше летить усе чуже (комета)
const powSlow = () => G.pwT > 0 && powId() === "comet" ? .42 : 1;
function powRules(dt) {
  if (G.sk.length) { for (const q of G.sk) { q.t += dt; const k = clamp(q.t / .55, 0, 1), e = k * k, a = k * 3; const dx = (q.x0 - G.x) * (1 - e), dy = (q.y0 - G.y) * (1 - e); q.x = G.x + dx * Math.cos(a) - dy * Math.sin(a); q.y = G.y + dx * Math.sin(a) + dy * Math.cos(a); q.z = q.z0 * (1 - e) - .2; q.s1 = 1 - .75 * e; if (k >= 1) { q.gone = true; G.broken++; const v = gain(3); if (Math.random() < .4) pop("+" + v, G.x + rnd(-1.5, 1.5), G.y + 1.4); burst(G.x, G.y, 6, 0xffb060, 7); SND.play("smash", { vol: .35 }); } } G.sk = G.sk.filter(q => !q.gone); }
  if (G.pwT <= 0) return; const id = powId(); G.pwT = Math.max(0, G.pwT - dt); G.pwK += dt;
  if (id === "pulsar" && G.pwK >= .15) { G.pwK = 0; if (shoot(0, true)) { SND.play("flash", { vol: .5, step: 5 - Math.ceil(G.pwT / .16) }); G.pulse = 1; } }
  if (id === "saturn") { for (const q of W.rock) { const z = G.s - q.s; if (z > 1.5) continue; if (z < -5) break; if (q.far || q.hit) continue; const [x, y] = at(q, z); if (Math.hypot(x - G.x, y - G.y) < 3 + q.r * .8) { q.hit = true; smash(x, y, z, q.r); } } for (const q of G.shots) if (q.z > -5 && q.z < 1 && Math.hypot(q.x - G.x, q.y - G.y) < 3 + q.r) { q.dead = true; smash(q.x, q.y, q.z, q.r); } }
}
$("pw").addEventListener("pointerdown", e => { e.preventDefault(); e.stopPropagation(); power(); }); addEventListener("keydown", e => { if ((e.code === "KeyE" || e.code === "KeyF") && !e.repeat) power(); });

/* ---------- малюнок ---------- */
const ringP = new T3.Mesh((() => { const g = new T3.RingGeometry(1.45, 3.1, 120, 1), P = g.attributes.position, U = g.attributes.uv; for (let i = 0; i < P.count; i++) U.setXY(i, (Math.hypot(P.getX(i), P.getY(i)) - 1.45) / 1.65, .5); return g; })(), new T3.MeshBasicMaterial({ map: tex("ring.png"), side: T3.DoubleSide, transparent: true, depthWrite: false, fog: false, color: 0xffe6b8 })); ringP.visible = false; S.add(ringP); const ringQ = new T3.Mesh(new T3.TorusGeometry(3.05, .05, 8, 120), add(0xffd890, .9)); ringP.add(ringQ);
const icePl = new T3.Mesh(new T3.PlaneGeometry(1, 1), shader({}, "void main(){vec2 q=(u-.5)*2.;float l=length(q),a=atan(q.y,q.x);float n=fb(vec2(cos(a)*3.,sin(a)*3.)+vec2(l*5.-t*.5));float r=exp(-pow((l-.62-.05*n)/.10,2.))*(.4+n)+.22*exp(-l*2.)*n;float c=pow(abs(sin(a*12.+n*4.)),14.)*exp(-pow((l-.6)/.22,2.));gl_FragColor=vec4((vec3(.45,.78,1.)*r+vec3(.85,.96,1.)*c*.7)*k,1.);}", { blending: T3.AdditiveBlending })); icePl.visible = false; S.add(icePl); const gulp = new T3.Mesh(new T3.PlaneGeometry(1, 1), shader({}, BH)); gulp.visible = false; gulp.renderOrder = 5; S.add(gulp);
let pwIc = "";
function powDraw(dt, t) {
  const fly = mode === "fly" || mode === "pick", id = powId(), P = powOf(), on = fly && G.pwT > 0 && G.tun <= 0; G.pk = mix(G.pk || 0, on ? 1 : 0, 1 - Math.exp(-dt * 7)); const k = G.pk; ringP.visible = icePl.visible = gulp.visible = false;
  if (k > .02 && fly) { if (id === "saturn") { ringP.visible = true; ringP.position.set(G.x, G.y, 0); ringP.rotation.set(-1.15 + .15 * Math.sin(t * 2), .25 * Math.sin(t * 1.3), t * 5); ringP.scale.setScalar(k * (1 + .03 * Math.sin(t * 9))); ringP.material.opacity = k; } if (id === "comet") { icePl.visible = true; icePl.position.set(G.x, G.y, -.3); icePl.quaternion.copy(cam.quaternion); icePl.scale.setScalar(9 * k); icePl.material.uniforms.t.value = t; icePl.material.uniforms.k.value = k; } }
  if (id === "hole" && fly && (G.pwT > 0 || G.sk.length)) { gulp.visible = true; gulp.position.set(G.x, G.y, .3); gulp.quaternion.copy(cam.quaternion); gulp.scale.setScalar(4.6 + 4.2 * k); gulp.material.uniforms.t.value = t * 2; }
  const b = $("pw"), v = fly && !CN.k && !G.tut && (G.mode !== "lvl" || G.lvl > 0 || sv.pwSeen); b.classList.toggle("on", v); if (!v) return; if (pwIc !== id) { pwIc = id; $("pwI").innerHTML = svg(P.i); b.setAttribute("aria-label", "Сила героя: " + P.n); } css("pw", "--p", (G.pwT > 0 && P.t ? G.pwT / P.t : G.pw).toFixed(2)); b.classList.toggle("rdy", G.pw >= 1); b.classList.toggle("go", G.pwT > 0);
}
