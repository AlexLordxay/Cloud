// автопілот і знімки
const L = require('./browser.js'); exports.SC = L.SC;
exports.base = { bank: 60000, best: 0, up: {}, skin: 'soul', own: ['soul'], done: [], told: 1, facts: [], cores: 60, ships: ['ray', 'reap', 'sail', 'ram'], chMax: 3, sel: 0, ring: 3, rsel: 1, fin: [], story: 1, v4: 1 };
exports.open = async (saved, vp, src) => {
  const g = await L.open(vp, saved, src);
  await g.p.evaluate(() => { window.pilot = sk => {
    const G = gra.G, W = gra.W; let tx, ty; const err = (1 - sk) * 1.8, id = G.zone >= 0 ? gra.ZS[G.zone].id : '';
    const list = G.tun ? W.tdust.filter(d => !d.got && d.s > G.ts + 1) : null, ahead = (l, d) => l.filter(o => !o.got && o.s > G.s + 1 && o.s < G.s + d);
    const c = list ? list[0] : [...(G.cold > .3 ? ahead(W.gem, 26) : []), ...ahead(W.bub, 26), ...ahead(W.gate, 26), ...ahead(W.loop, 26), ...ahead(W.front, 40)].sort((a, b) => a.s - b.s)[0] || W.dust.find(d => !d.got && d.s > G.s + 2 && !d.h && (!d.g || d.ev && !hidden(d)) && !otherLane(d));
    if (c) { [tx, ty] = c.m && c.r ? gra.loopAt(c) : [c.x, c.y]; } else { tx = G.tx; ty = G.ty; }
    if (G.dock && !window.noDock) [tx, ty] = gra.dockAt(G.dock);
    if (id === 'pulsar' && G.ray.on) { const a = G.ray.a + Math.PI / 2, s = Math.cos(a) * G.x + Math.sin(a) * G.y >= 0 ? 1 : -1; tx = Math.cos(a) * 3 * s; ty = Math.sin(a) * 3 * s; }
    if (id === 'sgr' && Math.hypot(tx, ty) < 2) { const k = Math.atan2(G.y, G.x) + .3; tx = 2.8 * Math.cos(k); ty = 2.8 * Math.sin(k); }
    const w = W.worm.find(w => !w.got && w.s > G.s && w.s - G.s < 45); if (w && G.exo >= 3) [tx, ty] = gra.wormAt(w);
    const h = W.hole.find(h => !h.got && h.s > G.s && h.s - G.s < 70); if (h) { const [hx, hy] = gra.holeAt(h); if (window.fall) { tx = hx; ty = hy; } else { const dx = G.x - hx, dy = G.y - hy, l = Math.hypot(dx, dy) || 1; tx = hx + dx / l * gra.ORB; ty = hy + dy / l * gra.ORB; } }
    if (id === 'mercury') { if (G.temp > .4) tx = G.term + 1.4; if (G.temp < -.4) tx = G.term - 1.4; }
    for (const c of W.cloud) if (c.s > G.s && c.s < G.s + 14 && Math.hypot(c.x - tx, c.y - ty) < c.r + .7) { const k = Math.atan2(ty - c.y, tx - c.x); tx = c.x + Math.cos(k) * (c.r + .9); ty = c.y + Math.sin(k) * (c.r + .9); }
    for (const c of W.col) if (c.s > G.s && c.s < G.s + 14 && (c.k === 'devil' || gra.jetOn(c)) && Math.abs(gra.colX(c) - tx) < 1.8) tx = gra.colX(c) + (gra.colX(c) > 0 ? -2 : 2);
    const B = G.B; if (B && G.boss === 1 && G.ch && B.z > -75) { tx = B.x; ty = B.y; if (Math.hypot(B.x - G.x, B.y - G.y) < 4 && giantOpen()) gra.flash(); if (B.k === 'pull' && B.in) { const dx = G.x - B.x * .4, dy = G.y - B.y * .4, d = Math.hypot(dx, dy) || 1; tx = B.x * .4 + dx / d * 4; ty = B.y * .4 + dy / d * 3.4; } }
    tx += Math.sin(G.t * 1.7) * err; ty += Math.cos(G.t * 2.3) * err;
    if (!G.tun && !h) for (const r of W.rock) { const a = r.s - G.s; if (a > 14) break; if (a < 0 || r.far || r.hit) continue; if (Math.hypot(r.x - tx, r.y - ty) < r.r + .9 && Math.random() < sk) { const k = Math.atan2(ty - r.y, tx - r.x); tx = r.x + Math.cos(k) * (r.r + 1.3); ty = r.y + Math.sin(k) * (r.r + 1.3); } }
    for (const b of gra.bolts) if (b.on && b.t < 1.05 && Math.random() < sk) { const n = (G.x - b.x) * Math.cos(b.a) + (G.y - b.y) * Math.sin(b.a); tx = G.x + Math.cos(b.a) * (n >= 0 ? 2 : -2); ty = G.y + Math.sin(b.a) * (n >= 0 ? 2 : -2); if (Math.abs(tx) > 5) tx = G.x - Math.cos(b.a) * 4; }
    for (const q of G.shots) if (q.z > -30 && q.z < 0 && Math.random() < sk) { const x = q.x - q.vx * q.z / q.vz, y = q.y - q.vy * q.z / q.vz; if (Math.hypot(x - tx, y - ty) < 2) tx = x + (x > 0 ? -2.2 : 2.2); }
    const v = 14 * .033 * (.5 + sk), dx = tx - G.tx, dy = ty - G.ty, l = Math.hypot(dx, dy) || 1; G.tx = Math.max(-5, Math.min(5, G.tx + dx / l * Math.min(l, v))); G.ty = Math.max(-4.4, Math.min(4.4, G.ty + dy / l * Math.min(l, v))); };
    window.go1 = (sk, f) => { let n = 0; while (n++ < 12000) { if (gra.mode === 'pick') { if (gra.G.hold && f && f(gra.G, gra.W)) break; if (gra.G.hold === 4) { window.REV ? revGo() : revNo(); if (gra.G.hold === 2) { clearTimeout(cntT); cntT = 0; gra.G.hold = 0; mode = 'fly'; } } else if (gra.G.hold) { readAt = 0; readDone(); } else document.querySelector('.pcard').click(); continue; } if (gra.mode !== 'fly' || f && f(gra.G, gra.W)) break; if (sk) pilot(sk); gra.quiet(.033); } }; });
  g.until = (cond, sk = .95) => g.p.evaluate(([cond, sk]) => { const f = new Function('G', 'W', 'return ' + cond); go1(sk, f); gra.step(.001); const G = gra.G; return [gra.mode, G.zone >= 0 ? gra.ZS[G.zone].id : '-', G.s | 0, '✦' + G.dust, 'x' + G.mul, 'уд' + G.hits, 'св' + (G.light | 0), 't' + (G.t | 0), 'орб' + G.slings + '/' + G.perfect + (G.fell ? 'F' : ''), 'крот' + G.worms, 'кор' + G.rides, 'вел' + G.bosses].join(' '); }, [cond, sk]);
  return g;
};
