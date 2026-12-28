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
