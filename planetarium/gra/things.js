// «Політ зорі»: предмети гри — діаманти, супутники, велетень, бонуси, явища природи, чорні діри, кротовини й герої.
"use strict";
for (const p of PL) if (p.g) p.g.traverse(o => { if (o.material) o.material.fog = false; });
S.fog = new T3.Fog(0x7a3818, 400, 900);
const add = (c, o = 1) => new T3.MeshBasicMaterial({ color: c, transparent: true, opacity: o, blending: T3.AdditiveBlending, depthWrite: false, side: T3.DoubleSide, fog: false });
const std = o => new T3.MeshStandardMaterial(Object.assign({ fog: false, roughness: .6 }, o));
const shader = (u, frag, o = {}) => new T3.ShaderMaterial(Object.assign({ uniforms: Object.assign({ t: { value: 0 }, k: { value: 1 } }, u), transparent: true, depthWrite: false, side: T3.DoubleSide,
  vertexShader: "varying vec2 u;varying vec3 p;void main(){u=uv;p=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
  fragmentShader: `uniform float t,k;varying vec2 u;varying vec3 p;
float h2(vec2 a){return fract(sin(dot(a,vec2(127.1,311.7)))*43758.5453);}
float ns(vec2 a){vec2 i=floor(a),f=fract(a);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+vec2(1,1)),f.x),f.y);}
float fb(vec2 a){return ns(a)*.5+ns(a*2.1+3.)*.27+ns(a*4.3+7.)*.15+ns(a*8.7)*.08;}
` + frag }, o));

/* ---------- діаманти, супутники, велетень ---------- */
const gemG = new T3.CylinderGeometry(.42, .75, .34, 8, 1).toNonIndexed(); { const l = new T3.ConeGeometry(.75, .95, 8, 1).toNonIndexed(); l.rotateX(Math.PI); l.translate(0, -.645, 0); const a = gemG.attributes.position.array, b = l.attributes.position.array, c = new Float32Array(a.length + b.length); c.set(a); c.set(b, a.length); gemG.deleteAttribute("uv"); gemG.deleteAttribute("normal"); gemG.setAttribute("position", new T3.BufferAttribute(c, 3)); gemG.clearGroups(); gemG.computeVertexNormals(); }
const gems = new T3.InstancedMesh(gemG, std({ color: 0xcdf3ff, emissive: 0x3f9fd0, emissiveIntensity: .55, roughness: .08, metalness: .25, flatShading: true }), 24); gems.frustumCulled = false; S.add(gems);
const gemGlow = cloud(24, 3.6);
function merged(parts) {
  const P = [], N = [], C = []; for (const [g0, c, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0] of parts) { const g = g0.index ? g0.toNonIndexed() : g0.clone(); g.applyMatrix4(new T3.Matrix4().compose(new T3.Vector3(x, y, z), new T3.Quaternion().setFromEuler(new T3.Euler(rx, ry, rz)), new T3.Vector3(1, 1, 1))); const k = new T3.Color(c); P.push(...g.attributes.position.array); N.push(...g.attributes.normal.array); for (let i = 0; i < g.attributes.position.count; i++) C.push(k.r, k.g, k.b); }
  const g = new T3.BufferGeometry(); g.setAttribute("position", new T3.Float32BufferAttribute(P, 3)); g.setAttribute("normal", new T3.Float32BufferAttribute(N, 3)); g.setAttribute("color", new T3.Float32BufferAttribute(C, 3)); return g;
}
const box = (w, h, d) => new T3.BoxGeometry(w, h, d), cyl = (a, b, h, n = 12) => new T3.CylinderGeometry(a, b, h, n);
const satG = merged([[box(.8, 1.1, .8), 0xd09a3a], [box(.9, .12, .9), 0xd8dce4, 0, .6], [box(.5, .5, .1), 0x8a93a5, 0, 0, .45], ...[-1, 1].flatMap(q => [[box(.35, .08, .08), 0xb0b6c2, q * .55], ...[0, 1, 2].flatMap(j => [[box(.56, .95, .05), 0x16306e, q * (1.02 + j * .62)], [box(.6, .03, .07), 0xc8d2e6, q * (1.02 + j * .62)]])])]);
const sats = new T3.InstancedMesh(satG, new T3.MeshStandardMaterial({ vertexColors: true, roughness: .4, metalness: .45 }), 30); sats.frustumCulled = false; S.add(sats);
const boss = new T3.Mesh(geos[2], std({ map: moonT, bumpMap: moonT, bumpScale: .12, roughness: 1, color: 0xa08a78, emissive: 0xff4a12, emissiveMap: moonT, emissiveIntensity: 0 })); boss.visible = false; S.add(boss);

/* ---------- комета маршруту «Від Сонця» ---------- */
{
  const p = ZONES.comet, g = p.g = new T3.Group(); p.m = new T3.Mesh(geos[1], std({ map: moonT, bumpMap: moonT, bumpScale: .3, color: 0x6a635e, roughness: 1 })); p.m.scale.set(p.r * 1.25, p.r * .85, p.r); g.add(p.m);
  for (const [k, o, c] of [[3.6, .7, 0xbfe0ff], [7, .3, 0x6fa8ff]]) { const h = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: c, opacity: o, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); h.scale.setScalar(p.r * k); g.add(h); }
  // хвіст відвернутий від Сонця — туди, куди й летимо
  const tl = new T3.Mesh(new T3.PlaneGeometry(70, 300, 1, 1), shader({}, "void main(){float d=1.-u.y;float w=.10+.40*d;float x=abs(u.x-.5)/w;float a=exp(-x*x*3.)*pow(1.-d,1.3)*(.55+.7*fb(vec2(u.x*14.,d*5.-t*.5)));gl_FragColor=vec4(vec3(.45,.68,1.)*a*.75*k,1.);}", { blending: T3.AdditiveBlending })); tl.rotation.x = Math.PI / 2 - .12; tl.position.set(8, 8, -150); tl.rotation.z = 0; tl.scale.y = -1; g.add(tl); p.tail = tl;
  g.position.set(p.side * (p.r + 12), 10, 0); g.visible = false; S.add(g);
}

/* ---------- бонуси: кульки зі значками ---------- */
const icon = draw => canvasTex(128, 128, g => { const a = g.createRadialGradient(64, 64, 20, 64, 64, 62); a.addColorStop(0, "rgba(16,26,54,.9)"); a.addColorStop(.78, "rgba(24,40,84,.85)"); a.addColorStop(.86, "rgba(190,215,255,1)"); a.addColorStop(1, "rgba(120,170,255,0)"); g.fillStyle = a; g.fillRect(0, 0, 128, 128); g.lineCap = "butt"; g.lineJoin = "round"; draw(g); });
const poly = (g, p, c) => { g.fillStyle = c; g.beginPath(); p.forEach(q => g.lineTo(...q)); g.closePath(); g.fill(); };
const BT = { magnet: icon(g => { g.lineWidth = 15; g.strokeStyle = "#ff6a5a"; g.beginPath(); g.arc(64, 60, 21, Math.PI, 0, true); g.stroke(); g.beginPath(); g.moveTo(43, 61); g.lineTo(43, 46); g.moveTo(85, 61); g.lineTo(85, 46); g.stroke(); g.strokeStyle = "#fff"; g.beginPath(); g.moveTo(43, 46); g.lineTo(43, 35); g.moveTo(85, 46); g.lineTo(85, 35); g.stroke(); }),
  shield: icon(g => poly(g, [[64, 30], [92, 40], [90, 66], [80, 84], [64, 97], [48, 84], [38, 66], [36, 40]], "#9cc2ff")),
  star: icon(g => poly(g, Array.from({ length: 10 }, (_, i) => { const a = i * Math.PI / 5 - Math.PI / 2, r = i % 2 ? 15 : 36; return [64 + r * Math.cos(a), 66 + r * Math.sin(a)]; }), "#ffd68c")),
  exo: canvasTex(128, 128, g => { const a = g.createRadialGradient(64, 64, 8, 64, 64, 62); a.addColorStop(0, "rgba(190,90,255,.75)"); a.addColorStop(1, "rgba(90,40,255,0)"); g.fillStyle = a; g.fillRect(0, 0, 128, 128); poly(g, [[64, 20], [88, 60], [64, 108], [40, 60]], "#d9b0ff"); poly(g, [[64, 20], [88, 60], [64, 66]], "#f6eaff"); poly(g, [[40, 60], [64, 66], [64, 108]], "#9a62e8"); }),
  rec: canvasTex(128, 128, g => { const a = g.createRadialGradient(64, 64, 10, 64, 64, 62); a.addColorStop(0, "#fff0b8"); a.addColorStop(.75, "#e0a83a"); a.addColorStop(.86, "#b87c1c"); a.addColorStop(.88, "rgba(255,200,90,.5)"); a.addColorStop(1, "rgba(255,190,80,0)"); g.fillStyle = a; g.fillRect(0, 0, 128, 128); g.strokeStyle = "rgba(120,74,10,.6)"; g.lineWidth = 1.5; for (let r = 18; r < 52; r += 4) { g.beginPath(); g.arc(64, 64, r, 0, 7); g.stroke(); } g.fillStyle = "#4a2c06"; g.beginPath(); g.arc(64, 64, 5, 0, 7); g.fill(); }),
  bolt: icon(g => poly(g, [[72, 28], [42, 70], [61, 70], [54, 100], [86, 56], [67, 56]], "#ffd68c")) };
const bubs = Array.from({ length: 6 }, () => { const s = new T3.Sprite(new T3.SpriteMaterial({ transparent: true, depthWrite: false, fog: false })); s.visible = false; S.add(s); return s; });
const shieldM = new T3.Mesh(new T3.RingGeometry(1.12, 1.19, 64), add(0x5f9cff, .8)); S.add(shieldM);

/* ---------- спалах, блискавки, буря ---------- */
const waves = Array.from({ length: 4 }, () => { const g = new T3.Group(); g.add(new T3.Mesh(new T3.TorusGeometry(1, .06, 8, 72), add(0xfff0c8)), new T3.Mesh(new T3.CircleGeometry(1, 48), add(0xffa040, .16))); g.visible = false; S.add(g); return { g, on: false }; });
const bandT = canvasTex(64, 4, c => { const a = c.createLinearGradient(0, 0, 64, 0); a.addColorStop(0, "rgba(255,255,255,0)"); a.addColorStop(.5, "rgba(255,255,255,1)"); a.addColorStop(1, "rgba(255,255,255,0)"); c.fillStyle = a; c.fillRect(0, 0, 64, 4); });
const bolts = Array.from({ length: 3 }, () => { const g = new T3.Group(), n = 26, m = add(0x7fa6ff); m.map = bandT; const w = new T3.Mesh(new T3.PlaneGeometry(3.4, 28), m), l = new T3.Mesh(new T3.PlaneGeometry(.22, 26, 1, n), add(0xf2f6ff)); g.add(w, l); g.visible = false; S.add(g); return { g, w, l, n, on: false }; });
const storm = Array.from({ length: 22 }, () => { const s = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: 0xb0592c, transparent: true, opacity: 0, depthWrite: false, fog: false })); s.scale.setScalar(rnd(12, 26)); s.position.set(rnd(-24, 24), rnd(-18, 18), rnd(-120, 0)); s.renderOrder = 2; S.add(s); return s; });

/* ---------- вихори, струмені, плазмові петлі, кислотні хмари, межа світла й тіні ---------- */
const VN = 110, columns = Array.from({ length: 4 }, () => { const c = cloud(VN, 1.5); c.m.visible = false; return c; }), colS = Array.from({ length: VN }, () => [rnd(0, 6.283), Math.random(), rnd(.6, 1.3)]);
const loopsM = Array.from({ length: 5 }, () => { const m = new T3.Mesh(new T3.TorusGeometry(1, .13, 18, 90), shader({}, "void main(){float a=u.x*6.2832;float n=fb(vec2(cos(a)*3.+t*1.3,sin(a)*3.+u.y*5.-t*2.));float e=.55+.9*n;vec3 c=mix(vec3(1.,.22,.03),vec3(1.,.86,.45),smoothstep(.25,.75,n));gl_FragColor=vec4(c*c*e*.85*k,1.);}", { blending: T3.AdditiveBlending })); const h = new T3.Mesh(new T3.TorusGeometry(1, .34, 10, 60), add(0xff3a08, .12)); m.add(h); m.visible = false; S.add(m); return m; });
const acid = Array.from({ length: 14 }, () => { const g = new T3.Group(); for (let i = 0; i < 5; i++) { const s = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: i % 2 ? 0xc9b94a : 0x9fae3a, transparent: true, opacity: .5, depthWrite: false, fog: false })); s.position.set(rnd(-.9, .9), rnd(-.6, .6), rnd(-.3, .3)); s.scale.setScalar(rnd(2.6, 4)); g.add(s); } g.visible = false; S.add(g); return g; });
const wall = new T3.Mesh(new T3.PlaneGeometry(170, 22), shader({}, "void main(){float a=smoothstep(0.,.25,u.x)*smoothstep(1.,.55,u.x)*smoothstep(0.,.3,u.y)*smoothstep(1.,.7,u.y);gl_FragColor=vec4(vec3(1.,.72,.42)*a*(.30+.42*fb(vec2(u.x*22.+t*3.,u.y*5.)))*k,1.);}", { blending: T3.AdditiveBlending })); wall.rotation.y = Math.PI / 2; wall.visible = false; S.add(wall);

/* ---------- чорна діра: тінь, кільце фотонів, диск, який ми бачимо і спереду, і над тінню (світло огинає діру) ---------- */
const BH = `void main(){vec2 q=(u-.5)*2.;float c=cos(-.32),s=sin(-.32);q=mat2(c,-s,s,c)*q;float r=length(q),an=atan(q.y,q.x);
float sh=smoothstep(.235,.222,r);float ph=exp(-pow((r-.245)/.012,2.))*1.5;
float dop=.55+.75*smoothstep(.7,-.7,q.x);
float ha=smoothstep(.25,.29,r)*exp(-pow((r-.30)/.085,2.))*(.35+.65*smoothstep(-.35,.5,q.y))*(.5+.9*fb(vec2(an*2.6+t*.8,r*16.)));
vec2 d=vec2(q.x,q.y/.17);float rd=length(d),ad=atan(d.y,d.x);float di=smoothstep(.30,.36,rd)*smoothstep(1.,.42,rd)*(.35+1.1*fb(vec2(ad*2.2-t*1.6/(.3+rd),rd*13.)));
float front=smoothstep(.012,-.012,q.y);float vis=max(front,1.-sh);
vec3 hot=mix(vec3(1.,.42,.12),vec3(1.,.93,.78),clamp(di*1.1*dop,0.,1.));
vec3 col=(hot*di*1.5*vis+mix(vec3(1.,.5,.2),vec3(1.,.95,.85),ha)*ha*1.15*(1.-sh)+vec3(1.,.9,.75)*ph*(1.-sh*.4))*dop;
float gl=exp(-r*3.4)*.35*(1.-sh);col+=vec3(1.,.55,.25)*gl;float edge=smoothstep(1.,.8,r);
float a=clamp(max(sh,max(di*vis*1.4,max(ha,ph))),0.,1.);gl_FragColor=vec4(col*edge*k,max(a,gl)*edge);\n#include <encodings_fragment>\n}`;
const holesM = Array.from({ length: 2 }, () => { const m = new T3.Mesh(new T3.PlaneGeometry(1, 1), shader({}, BH)); m.visible = false; S.add(m); return m; });
// зелена смуга довкола діри — орбіта, де вдасться розігнатися; велетенська діра в центрі Галактики
const orbitM = new T3.Mesh(new T3.RingGeometry(.86, 1.14, 80), add(0x4dffa0, .3)); orbitM.visible = false; S.add(orbitM); const orbitL = new T3.Mesh(new T3.RingGeometry(.985, 1.015, 80), add(0x9affc8, .9)); orbitM.add(orbitL);
const sgrM = new T3.Mesh(new T3.PlaneGeometry(1, 1), shader({}, BH)); sgrM.visible = false; S.add(sgrM);
// кротовина: куля, крізь яку видно інше небо
const WH = `void main(){vec2 q=(u-.5)*2.;float r=length(q),an=atan(q.y,q.x);float in1=smoothstep(.72,.69,r);float z=sqrt(max(0.,1.-r*r/.52));vec2 w=q/(.35+z)*1.7+vec2(t*.12,0.);
float n=fb(w*2.+fb(w*3.-t*.1)*1.4);vec3 c=mix(vec3(.05,.03,.18),vec3(.35,.62,1.),smoothstep(.3,.75,n));c+=vec3(.95,.45,.9)*pow(fb(w*3.3+9.),4.)*2.2;
vec2 g=floor(w*22.);float st=step(.985,h2(g))*smoothstep(.5,.1,length(fract(w*22.)-.5));c+=st*1.4;
float sw=.5+.5*sin(an*3.+r*16.-t*4.);float rim=exp(-pow((r-.71)/.035,2.));float out1=smoothstep(.70,.74,r)*exp(-(r-.72)*9.);
vec3 col=c*in1*(.75+.5*pow(r/.7,4.))+vec3(.62,.85,1.)*rim*1.5+vec3(.35,.55,1.)*out1*(.35+.5*sw);gl_FragColor=vec4(col*k,clamp(in1+rim+out1,0.,1.)*smoothstep(1.,.86,r));\n#include <encodings_fragment>\n}`;
const wormsM = Array.from({ length: 2 }, () => { const m = new T3.Mesh(new T3.PlaneGeometry(1, 1), shader({}, WH)); m.visible = false; S.add(m); return m; });
const tube = new T3.Mesh(new T3.CylinderGeometry(11, 11, 300, 64, 1, true), shader({ v: { value: 0 } }, `uniform float v;void main(){float d=u.y;float a=u.x*6.2832+d*5.+t*.25;vec2 w=vec2(cos(a)*2.2,sin(a)*2.2)+vec2(d*30.-v,d*7.);
float n=fb(w+fb(w*1.7)*1.2);vec3 c=mix(vec3(.03,.02,.14),vec3(.22,.50,1.),smoothstep(.32,.72,n));c+=vec3(1.,.42,.85)*pow(n,5.)*3.4;float ln=pow(max(0.,1.-abs(fract(u.x*26.+ns(vec2(d*8.-v*.25,u.x*6.))*.5)-.5)*9.),2.)*ns(vec2(u.x*26.,d*26.-v*1.1));c+=vec3(.75,.9,1.)*ln*.8;
float f=smoothstep(0.,.12,1.-d)*(.35+.75*d);gl_FragColor=vec4(c*f*k+vec3(.7,.86,1.)*smoothstep(.13,0.,d)*k,1.);\n#include <encodings_fragment>\n}`, { transparent: false, depthWrite: true })); tube.rotation.x = -Math.PI / 2; tube.position.z = -128; tube.visible = false; S.add(tube);

/* ---------- герої ---------- */
const hero = new T3.Group(); S.add(hero); const astroT = tex("astro.webp"); astroT.generateMipmaps = false; astroT.minFilter = T3.LinearFilter;
const glowS = (c, s, o = .8) => { const m = new T3.Sprite(new T3.SpriteMaterial({ map: glowT, color: c, opacity: o, transparent: true, blending: T3.AdditiveBlending, depthWrite: false, fog: false })); m.scale.setScalar(s); return m; };
const W3 = [1, 1, 1];
const HERO = {
  soul: { plane: 1.9, map: orbT, halo: 0xff9a3c, tl: { c: [[1, .71, .35], [1, .89, .66], [.61, .76, 1]], r: 1, len: 1, wob: .05, tw: 1, drop: 1, k: .5 } },
  astro: { plane: 2.9, map: astroT, halo: 0x86b4ff, haloK: .5, tl: { c: [[.62, .82, 1], W3, [1, .8, .5]], r: 1, jets: true, len: .8, wob: .10, flick: 16, tw: 2, drop: 2.2, k: .62 } },
  comet: { halo: 0x7fc0ff, tl: { c: [[.92, .9, .84], W3, [.30, .58, 1]], two: true, solid: .25, r: .9, len: 1.25, wob: .10, tw: 1, drop: .6, k: .5, flare: .9 }, make(g) {
    const m = new T3.Mesh(geos[1], std({ map: moonT, bumpMap: moonT, bumpScale: .06, color: 0x8a8078, roughness: 1 })); m.scale.set(.62, .46, .5); g.add(m, glowS(0x9fd0ff, 3.0, .42), glowS(0xd8ecff, 1.7, .16)); return t => { m.rotation.set(t * .5, t * .7, 0); }; }, ice: 0xcfe8ff },
  meteor: { halo: 0xff5a1a, tl: { c: [[1, .50, .10], [1, .80, .32], [1, .25, .04]], solid: .12, r: 1.05, len: .85, wob: .24, flick: 13, tw: 3, drop: .5, k: .75, fire: true, flare: -.45 }, make(g) {
    const m = new T3.Mesh(geos[3], std({ map: moonT, bumpMap: moonT, bumpScale: .08, color: 0x5a3a2c, emissive: 0xff5a10, emissiveMap: moonT, emissiveIntensity: 1.1, roughness: 1 })); m.scale.setScalar(.66); const f = Array.from({ length: 7 }, (_, i) => { const s = glowS(i % 2 ? 0xff7a1c : 0xffc050, 1.3, .6); g.add(s); return s; }); g.add(m);
    return t => { m.rotation.set(t * 1.3, t * .9, 0); m.material.emissiveIntensity = 1 + .35 * Math.sin(t * 11); f.forEach((s, i) => { const a = i * .9 + t * 5, r = .45 + .2 * Math.sin(t * 9 + i * 2); s.position.set(Math.cos(a) * r, Math.sin(a) * r, .1); s.scale.setScalar(1 + .5 * Math.sin(t * 14 + i * 3)); }); }; }, fire: 0xff8a2a },
  saturn: { halo: 0xe6c98c, haloK: .7, tl: { c: [[.95, .86, .66], [1, .96, .88], [.7, .82, 1]], solid: .7, r: .75, len: 1.1, wob: .03, tw: 4, drop: .8, k: .34, spin: 3 }, make(g) {
    const P = ZONES.saturn, a = new T3.Group(), m = new T3.Mesh(new T3.SphereGeometry(.62, 48, 32), P.m.material), r0 = .62 * 1.24, r1 = .62 * 2.2, rg = new T3.RingGeometry(r0, r1, 90, 1), Q = rg.attributes.position, U = rg.attributes.uv; for (let i = 0; i < Q.count; i++) U.setXY(i, (Math.hypot(Q.getX(i), Q.getY(i)) - r0) / (r1 - r0), .5);
    let rm; P.g.traverse(o => { if (o.geometry && o.geometry.type === "RingGeometry") rm = o.material; }); const r = new T3.Mesh(rg, rm); r.rotation.x = Math.PI / 2; a.add(m, r); a.rotation.set(.45, 0, .42); g.add(a); return t => { m.rotation.y = t * 1.2; a.rotation.z = .42 + .12 * Math.sin(t * 1.3); }; }, ice: 0xf0e0c0 },
  voyager: { halo: 0x6fa8ff, haloK: .55, tl: { c: [[.45, .72, 1], [.9, .96, 1], [.55, .5, 1]], solid: .3, r: .28, len: 1.7, wob: .02, tw: .5, drop: .5, k: .7 }, make(g) {
    const pts = Array.from({ length: 9 }, (_, i) => new T3.Vector2(i / 8 * .82, .30 * (i / 8) ** 2)), dish = new T3.Mesh(new T3.LatheGeometry(pts, 48), std({ color: 0xb9bfca, roughness: .6, side: T3.DoubleSide }));
    const v = new T3.Mesh(merged([[cyl(.27, .27, .2, 10), 0x2c313c, 0, -.16, 0], [cyl(.275, .275, .05, 10), 0xd0a040, 0, -.10, 0], [cyl(.012, .012, .42, 6), 0xd8dce4, .16, .34, .10, 0, 0, .32], [cyl(.012, .012, .42, 6), 0xd8dce4, -.16, .34, .10, 0, 0, -.32], [cyl(.012, .012, .42, 6), 0xd8dce4, 0, .34, -.18, -.4], [cyl(.09, .05, .07, 14), 0xb8bec8, 0, .53, 0],
      [cyl(.018, .018, 1.5, 6), 0xc8ccd4, -.95, -.2, 0, 0, 0, Math.PI / 2], [cyl(.018, .018, .9, 6), 0xc8ccd4, .65, -.2, 0, 0, 0, Math.PI / 2], [cyl(.085, .085, .5, 10), 0x3a3f4a, 1.22, -.2, 0, 0, 0, Math.PI / 2], [box(.22, .2, .16), 0x9aa2b0, -.62, -.12, .05], [cyl(.12, .12, .02, 24), 0xffc84a, 0, -.17, .275, Math.PI / 2]]), std({ vertexColors: true, roughness: .4, metalness: .35 }));
    const a = new T3.Group(); a.add(dish, v); a.scale.setScalar(1.05); g.add(a); return t => { a.rotation.set(.62 + .1 * Math.sin(t * .9), .35 * Math.sin(t * .6), .16 * Math.sin(t * .8)); }; } },
  pulsar: { halo: 0x6f9cff, haloK: 1.25, tl: { c: [[.45, .62, 1], [.85, .92, 1], [.75, .5, 1]], solid: .5, r: .6, len: .9, wob: .16, flick: 22, tw: 6, drop: .7, k: .5 }, make(g) {
    const m = new T3.Mesh(new T3.SphereGeometry(.36, 32, 24), new T3.MeshBasicMaterial({ color: 0xe8f2ff, fog: false })), ax = new T3.Group(), beam = shader({}, "void main(){float a=pow(1.-u.y,1.2)*(.55+.45*sin(u.y*40.-t*30.));gl_FragColor=vec4(vec3(.55,.75,1.)*a*k,1.);}", { blending: T3.AdditiveBlending });
    for (const q of [1, -1]) { const b = new T3.Mesh(new T3.CylinderGeometry(.34, .05, 2.5, 24, 1, true), beam); b.position.y = q * 1.3; if (q < 0) b.rotation.x = Math.PI; ax.add(b); }
    for (let i = 0; i < 4; i++) { const l = new T3.Mesh(new T3.TorusGeometry(.62, .012, 6, 60), add(0x7fa8ff, .6)); l.rotation.y = i * Math.PI / 4; l.scale.set(1, 1.25, 1); ax.add(l); }
    const s = new T3.Group(); s.add(ax); ax.rotation.z = .62; g.add(m, s, glowS(0xa8c8ff, 2.4, .8)); return t => { s.rotation.y = t * 9; s.rotation.x = .35; beam.uniforms.t.value = t; }; } },
  hole: { halo: 0xff7a30, haloK: .8, tl: { c: [[1, .5, .18], [1, .85, .6], [.62, .35, 1]], solid: .3, r: 1.25, len: .9, wob: .04, tw: 2, drop: .6, k: .42, spin: 7, flare: -.5 }, make(g) { const m = new T3.Mesh(new T3.PlaneGeometry(4.6, 4.6), shader({}, BH)); m.renderOrder = 6; g.add(m); return t => { m.material.uniforms.t.value = t * 1.4; m.quaternion.copy(cam.quaternion); }; } } };
let HR = HERO.soul, heroStep = null; const built = {};
function setHero(id) {
  HR = HERO[id] || HERO.soul; TL = HR.tl; halo.material.color.set(HR.halo); for (const k in built) built[k].g.visible = false; heroStep = null;
  if (HR.plane) { orb.scale.setScalar(1); orb.material.uniforms.t.value = HR.map; return; }
  if (!built[id]) { const g = new T3.Group(); hero.add(g); built[id] = { g, f: HR.make(g) }; } built[id].g.visible = true; heroStep = built[id].f;
}

/* ---------- ударні хвилі, промінь пульсара, туманність ---------- */
const frontsM = Array.from({ length: 4 }, () => { const m = new T3.Mesh(new T3.RingGeometry(1, 6.5, 80, 1), shader({ c: { value: new T3.Color(0x8a5cff) } }, "uniform vec3 c;void main(){float r=length(p.xy);float a=atan(p.y,p.x);float n=fb(vec2(a*3.+t*.6,r*1.6-t*1.3));float e=exp(-(r-1.)*5.);float o=.16+.5*n*n+e*1.2;gl_FragColor=vec4(mix(c,vec3(.95,.85,1.),e)*o*k*smoothstep(6.5,4.2,r),1.);}", { blending: T3.AdditiveBlending })); m.visible = false; S.add(m); return m; });
const rayM = (() => { const g = new T3.Group(), m = add(0x8ab4ff, .8); m.map = bandT; const w = new T3.Mesh(new T3.PlaneGeometry(2.6, 34), m), l = new T3.Mesh(new T3.PlaneGeometry(.16, 34), add(0xf4f8ff)), c = glowS(0xbcd4ff, 4.6, .9); g.add(w, l, c); g.visible = false; S.add(g); return { g, w, l }; })();
const nebM = new T3.Mesh(new T3.PlaneGeometry(2600, 2000), shader({}, `void main(){vec2 q=(u-.5)*vec2(3.2,2.5);float n=fb(q*1.6+fb(q*2.2+t*.012)*1.5),m=fb(q*2.7+7.+fb(q*3.+2.)),d=smoothstep(.42,.72,fb(q*2.1+13.));
vec3 c=mix(vec3(.02,.01,.06),vec3(.75,.16,.34),smoothstep(.34,.72,n));c=mix(c,vec3(.10,.46,.58),smoothstep(.5,.8,m)*.75);c+=vec3(1.,.72,.55)*pow(max(0.,n-.45),2.)*3.2;c*=1.-d*.7;
float s=0.;for(int i=0;i<3;i++){vec2 g=q*(9.+float(i)*8.);vec2 f=floor(g);float h=h2(f+float(i)*31.);if(h>.93){vec2 o=vec2(h2(f+3.),h2(f+5.))*.6+.2;s+=smoothstep(.14,0.,length(fract(g)-o))*(h-.93)*12.;}}
float e=smoothstep(1.,.55,length((u-.5)*2.));gl_FragColor=vec4((c*.8+s)*e*k,e*k*.96);\n#include <encodings_fragment>\n}`)); nebM.position.set(0, 60, -1050); nebM.visible = false; nebM.renderOrder = -1; S.add(nebM);
const drones = Array.from({ length: 4 }, () => { const g = new T3.Group(); g.add(new T3.Mesh(merged([[box(.2, .2, .2), 0xe0b050], [box(.3, .16, .02), 0x2a55b0, .28], [box(.3, .16, .02), 0x2a55b0, -.28]]), std({ vertexColors: true, roughness: .4 })), glowS(0x8fd0ff, .9, .6)); g.visible = false; S.add(g); return g; });
const shotsM = Array.from({ length: 10 }, () => { const m = new T3.Mesh(new T3.CylinderGeometry(.05, .05, 2.2, 6), add(0x7fe0ff)); m.rotation.x = Math.PI / 2; m.add(glowS(0x4fb0ff, 1.1, .7)); m.visible = false; S.add(m); return { m, on: false }; });

/* ---------- станція: крізь її кільце пролітаємо, щоб обрати підсилення ---------- */
const station = (() => {
  const g = new T3.Group(), P = [], R0 = 8.5; for (let i = 0; i < 24; i++) { const a = i * Math.PI / 12; P.push([cyl(.72, .72, 2.32, 14), i % 6 === 0 ? 0xe8ecf4 : i % 2 ? 0xc4cad6 : 0xaab2c2, Math.cos(a) * R0, Math.sin(a) * R0, 0, 0, 0, a]); if (i % 3 === 0) P.push([box(1.1, 1.5, 1.7), 0x8a94a8, Math.cos(a) * (R0 + .2), Math.sin(a) * (R0 + .2), 0, 0, 0, a]); if (i % 2 === 0) P.push([box(.12, .5, .1), 0xffd890, Math.cos(a) * (R0 - .74), Math.sin(a) * (R0 - .74), .3, 0, 0, a]); }
  for (const q of [0, 1, 2, 3]) { const a = q * Math.PI / 2 + Math.PI / 4; P.push([cyl(.16, .16, 7, 8), 0x9aa4b6, Math.cos(a) * (R0 + 3.8), Math.sin(a) * (R0 + 3.8), 0, 0, 0, a + Math.PI / 2]); for (const k of [-1, 1]) for (let j = 0; j < 3; j++) P.push([box(2, 3.1, .08), 0x1c3f8c, Math.cos(a) * (R0 + 3.2 + j * 2.1) - Math.sin(a) * k * 1.9, Math.sin(a) * (R0 + 3.2 + j * 2.1) + Math.cos(a) * k * 1.9, 0, 0, 0, a]); }
  g.add(new T3.Mesh(merged(P), std({ vertexColors: true, roughness: .5, metalness: .25 }))); const l = new T3.Mesh(new T3.TorusGeometry(R0 - .72, .05, 8, 120), add(0xffd890)); l.position.z = .4; g.add(l);
  for (let i = 0; i < 12; i++) { const a = i * Math.PI / 6, s = glowS(i % 3 ? 0xffd890 : 0x7fe0ff, 1.3, .9); s.position.set(Math.cos(a) * (R0 - .8), Math.sin(a) * (R0 - .8), .7); g.add(s); } g.visible = false; S.add(g); return g; })();

/* ---------- зорельоти: ніс дивиться вперед (−z), на хвості сопла ---------- */
const lathe = (p, n = 28) => new T3.LatheGeometry(p.map(q => new T3.Vector2(...q)), n), slab = (pts, d) => { const s = new T3.Shape(); pts.forEach((q, i) => i ? s.lineTo(...q) : s.moveTo(...q)); const g = new T3.ExtrudeGeometry(s, { depth: d, bevelEnabled: true, bevelSize: .025, bevelThickness: .025, bevelSegments: 1 }); g.translate(0, 0, -d / 2); g.deleteAttribute("uv"); return g; }, H = Math.PI / 2;
const mirror = f => [1, -1].flatMap(f), jetGlow = (g, l) => l.map(([x, y, z, s, c]) => { const a = glowS(c || 0x6fc4ff, s, 1); a.position.set(x, y, z); a.userData.s = s; g.add(a); return a; }), hull = o => std(Object.assign({ vertexColors: true, roughness: .38, metalness: .35, side: T3.DoubleSide }, o));
const SHIP = {
  ray: { tl: { c: [[.35, .75, 1], [.9, .98, 1], [.4, .5, 1]], solid: .2, r: 1, jets: true, len: 1.0, wob: .03, tw: .4, drop: .4, k: .8 }, make(g) {
    const P = [[lathe([[0, -1.5], [.10, -1.2], [.24, -.6], [.31, 0], [.30, .5], [.22, .9], [0, .92]]), 0xe6eaf2, 0, 0, 0, H]]; P.push(...mirror(q => [[slab([[0, -.55], [q * 1.45, .55], [q * 1.45, .78], [q * .1, .70]], .05), 0xc6ccd8, q * .18, -.03, 0, H], [slab([[0, 0], [q * .5, .16], [q * .5, .24], [0, .22]], .06), 0x2f6fe0, q * .62, 0, .34, H], [slab([[0, 0], [q * .5, .16], [q * .5, .24], [0, .22]], .06), 0xffd23a, q * .62, 0, .52, H], [cyl(.13, .16, .85, 16), 0x49505f, q * .30, .05, .62, H], [cyl(.035, .035, .95, 8), 0x7a8496, q * 1.42, 0, .1, H], [slab([[0, 0], [.42, .5], [.62, .5], [.55, 0]], .04), 0xdfe4ee, q * .34, .12, .35, 0, -H]]));
    g.add(new T3.Mesh(merged(P), hull())); const c = new T3.Mesh(new T3.SphereGeometry(.2, 24, 16), std({ color: 0x18324f, roughness: .08, metalness: .6 })); c.scale.set(.85, .7, 2); c.position.set(0, .2, -.35); g.add(c); return jetGlow(g, [[.3, .05, 1.1, 1.0], [-.3, .05, 1.1, 1.0]]); } },
  reap: { tl: { c: [[1, .75, .35], [1, .95, .75], [1, .5, .2]], solid: .3, r: .5, len: 1.1, wob: .05, tw: 3, drop: .5, k: .6, spin: 5 }, make(g) {
    const P = [[lathe([[0, -.8], [.22, -.55], [.30, .1], [.26, .8], [0, .85]]), 0xd8c8a8, 0, 0, 0, H], [new T3.TorusGeometry(1.15, .11, 12, 48), 0xb88a3a, 0, 0, -.55], [new T3.TorusGeometry(1.15, .05, 8, 48), 0xf0d890, 0, 0, -.72], [cyl(.24, .30, .3, 18), 0x4a4238, 0, 0, .92, H]]; for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; P.push([cyl(.035, .05, 1.0, 8), 0x8a7a5a, Math.cos(a) * .68, Math.sin(a) * .68, -.38, 0, 0, a + H]); }
    g.add(new T3.Mesh(merged(P), hull())); const f = new T3.Mesh(new T3.CircleGeometry(1.08, 40), shader({}, "void main(){vec2 q=u-.5;float r=length(q)*2.,a=atan(q.y,q.x);float n=.5+.5*sin(a*4.+r*14.-t*9.);gl_FragColor=vec4(vec3(1.,.7,.3)*n*(1.-r*.6)*.34*k,1.);}", { blending: T3.AdditiveBlending })); f.position.z = -.56; g.add(f); g.userData.f = f; return jetGlow(g, [[0, 0, 1.15, 1.4, 0xffb050]]); } },
  sail: { tl: { c: [[1, .92, .6], W3, [.7, .85, 1]], solid: .9, r: .5, len: 1.4, wob: .02, tw: .5, drop: .5, k: .3 }, make(g) {
    const v = new T3.Mesh(new T3.PlaneGeometry(3.1, 3.1, 14, 14), std({ color: 0x8a7040, metalness: .4, roughness: .6, side: T3.DoubleSide, emissive: 0x4a3410, emissiveIntensity: .25 })), Q = v.geometry.attributes.position; for (let i = 0; i < Q.count; i++) { const x = Q.getX(i), y = Q.getY(i); Q.setZ(i, .28 * (1 - (x * x + y * y) / 4.8) * -1 + .02 * Math.sin(x * 9) * Math.cos(y * 8)); } v.geometry.computeVertexNormals(); v.rotation.z = Math.PI / 4; v.position.z = -.5; v.scale.setScalar(.72); g.add(v);
    const P = [[box(.34, .34, .5), 0xd8dce6, 0, 0, .25], [cyl(.12, .16, .2, 14), 0x4a505e, 0, 0, .58, H]]; for (let i = 0; i < 4; i++) { const a = i * H; P.push([cyl(.022, .022, 1.86, 6), 0xf0f2f6, Math.cos(a) * .86, Math.sin(a) * .86, -.1, 0, 0, a + H]); } g.add(new T3.Mesh(merged(P), hull())); return jetGlow(g, [[0, 0, .7, .7, 0xffe0a0]]); } },
  ram: { tl: { c: [[1, .45, .12], [1, .8, .4], [1, .2, .05]], solid: .1, r: 1, jets: true, len: .9, wob: .12, flick: 14, tw: 2, drop: .4, k: .9, fire: true }, make(g) {
    const P = [[box(1.0, .55, 1.3), 0x7a828f, 0, 0, .15], [slab([[-.85, .5], [0, -.75], [.85, .5], [.6, .62], [0, -.35], [-.6, .62]], .8), 0xb8bec8, 0, 0, -.62, H], [box(.7, .22, .7), 0x565e6c, 0, .36, .3], [slab([[-.6, .3], [0, -.5], [.6, .3], [.5, .4], [0, -.32], [-.5, .4]], .86), 0xe8a030, 0, 0, -.55, H]]; P.push(...mirror(q => [[box(.34, .62, 1.0), 0x4c5462, q * .68, 0, .35], [cyl(.20, .24, .4, 16), 0x2c313c, q * .42, 0, .95, H], [box(.36, .08, .5), 0xe8a030, q * .68, .32, .35]]));
    g.add(new T3.Mesh(merged(P), hull({ metalness: .5, roughness: .45 }))); const c = new T3.Mesh(box(.42, .12, .2), new T3.MeshBasicMaterial({ color: 0xffd890, fog: false })); c.position.set(0, .4, -.08); g.add(c); return jetGlow(g, [[.42, 0, 1.2, 1.2, 0xff8a3a], [-.42, 0, 1.2, 1.2, 0xff8a3a]]); } } };
const shipG = new T3.Group(); shipG.visible = false; S.add(shipG); const shipB = {}; let shipNow = "";
function setShip(id) { if (!shipB[id]) { const g = new T3.Group(); const j = SHIP[id].make(g); shipG.add(g); shipB[id] = { g, j }; } for (const k in shipB) shipB[k].g.visible = k === id; shipNow = id; }
const dockM = new T3.Mesh(new T3.RingGeometry(0, 2.15, 72, 1), shader({ f: { value: 0 }, on: { value: 0 } }, "uniform float f,on;void main(){float r=length(p.xy),a=atan(p.x,p.y)/6.2832+.5;float ring=smoothstep(1.62,1.68,r)*smoothstep(2.02,1.96,r);float fill=step(a,f);float dash=step(.35,fract(a*24.-t*.7));vec3 c=mix(vec3(.15,.85,.45)*(.45+.55*dash),vec3(.75,1.,.8)*1.5,fill)*ring;c+=vec3(.2,1.,.55)*(.10+.14*on)*smoothstep(1.7,.4,r);c+=vec3(.3,1.,.6)*.5*smoothstep(.05,0.,abs(r-fract(t*.8)*1.7+0.)-.02)*(1.-on);gl_FragColor=vec4(c*k,1.);}", { blending: T3.AdditiveBlending })); dockM.visible = false; dockM.renderOrder = 4; S.add(dockM);
const beamM = new T3.Mesh(new T3.CylinderGeometry(.22, 1.75, 1, 40, 1, true), shader({}, "void main(){float w=.5+.5*sin(u.y*34.+t*11.);gl_FragColor=vec4(vec3(.25,1.,.6)*(.10+.12*w)*smoothstep(0.,.12,u.y)*k,1.);}", { blending: T3.AdditiveBlending })); beamM.rotation.x = -Math.PI / 2; beamM.visible = false; S.add(beamM);

// лінія польоту й нитка до цілі: стрічка, що вигинається разом із дорогою, тож предмет на лінії справді трапиться на шляху
const BEND = [.00042, .00010];
const ribbon = (w, col) => { const m = new T3.Mesh(new T3.PlaneGeometry(1, 1, 1, 28), new T3.ShaderMaterial({ transparent: true, depthWrite: false, depthTest: false, side: T3.DoubleSide, blending: T3.AdditiveBlending, uniforms: { a: { value: new T3.Vector3() }, b: { value: new T3.Vector2() }, len: { value: 40 }, w: { value: w }, c: { value: new T3.Color(col) }, t: { value: 0 }, k: { value: 1 } },
  vertexShader: "uniform vec3 a;uniform vec2 b;uniform float len,w;varying vec2 u;void main(){u=uv;float z=a.z-len*uv.y;vec3 q=vec3(a.x+(uv.x-.5)*w*(1.+uv.y*1.6)+b.x*z*z,a.y+b.y*z*z,z);gl_Position=projectionMatrix*viewMatrix*vec4(q,1.);}",
  fragmentShader: "uniform vec3 c;uniform float t,k,len;varying vec2 u;void main(){float e=1.-abs(u.x-.5)*2.;float d=.45+.55*smoothstep(.25,.5,abs(fract(u.y*len/3.2-t*1.6)-.5)*2.);gl_FragColor=vec4(c*e*d*k*smoothstep(1.,.55,u.y)*smoothstep(0.,.05,u.y),1.);}" })); m.frustumCulled = false; m.visible = false; m.renderOrder = 3; S.add(m); return m; };
const guideM = ribbon(.34, 0xffc060), tetherM = ribbon(.26, 0x4dffa0);
// коло просто біля героя показує, де саме пролетить ціль; стискається, коли вона поруч
const markM = new T3.Mesh(new T3.RingGeometry(.86, 1.14, 64), shader({ on: { value: 0 } }, "uniform float on;void main(){float r=length(p.xy),a=atan(p.x,p.y)/6.2832+.5;float e=abs(r-1.),g=smoothstep(.035,.012,e)*.62+smoothstep(.13,0.,e)*.12;float d=mix(.25+.75*smoothstep(.3,.42,abs(fract(a*12.+t*.25)-.5)*2.),1.,on);gl_FragColor=vec4(mix(vec3(.10,.62,.32),vec3(.16,1.,.46),on)*g*d*k,1.);}", { blending: T3.AdditiveBlending, depthTest: false })); markM.visible = false; markM.renderOrder = 4; S.add(markM);
const orbit2 = new T3.Mesh(new T3.RingGeometry(.965, 1.035, 80), add(0x0a9a48, .9)); orbit2.visible = false; S.add(orbit2);
