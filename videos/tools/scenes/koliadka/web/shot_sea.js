// «Колядка», shot 3–4 — «Лиш синє море, зелений явір, на тім яворі три голубоньки»: before the world, no sky and no
// land, only a dark blue sea under a void of drifting mist; in the middle of it a rock, and on the rock a great old
// sycamore (явір, Acer pseudoplatanus); three white doves sit on a limb. A soft light from behind and above (the light
// before the Sun) makes the leaves glow green and rims the doves. Units: metres; y up, the camera looks along -z.
import * as THREE from 'three';
import { mergeBufferGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { MarchingCubes } from 'three/addons/objects/MarchingCubes.js';
import { GLSL_NOISE, fbm, vnoise, sm, lerp, rng, log, W, H } from './core.js';

const TREE = new THREE.Vector3(0, 1.2, -30);
const LBACK = new THREE.Vector3(0.22, 0.36, -1).normalize();   // towards the light: it is behind the tree, a little up and right
const LTOP = new THREE.Vector3(-0.35, 1, 0.45).normalize();    // a weaker light from above, in front

// shared uniforms: light, fog, and the mirror pass's clipping
const U = {
  lb: { value: LBACK }, lt: { value: LTOP }, cb: { value: new THREE.Color(0.060, 0.064, 0.070) }, ct: { value: new THREE.Color(0.0065, 0.0095, 0.014) },
  amb: { value: new THREE.Color(0.0018, 0.0028, 0.0046) }, fogc: { value: new THREE.Color(0.0024, 0.0042, 0.0078) }, cam: { value: new THREE.Vector3() },
  clip: { value: 0 }, t: { value: 0 }
};
const COMMON = /* glsl */`
uniform vec3 lb, lt, cb, ct, amb, fogc, cam; uniform float clip, t;
vec3 fogit(vec3 c, vec3 p){ float d = length(p - cam);
  float f = 1. - exp(-d / 420.);
  float mist = exp(-max(p.y, 0.) / 3.5) * smoothstep(8., 60., d) * .55;         // mist lying on the water
  return mix(c, fogc, clamp(f + mist, 0., .96)); }
`;

// ------------------------------------------------------------------ the void above: deep blue, mist, the glow
function voidDome() {
  return new THREE.Mesh(new THREE.SphereGeometry(3000, 64, 32), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, uniforms: U,
    vertexShader: `varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); gl_Position.z = gl_Position.w; }`,
    fragmentShader: GLSL_NOISE + COMMON + `varying vec3 vD;
      void main(){ vec3 d = normalize(vD); float y = d.y;
        vec3 c = mix(fogc * 1.05, vec3(.0007, .0012, .0028), smoothstep(.0, .55, y));
        float g = max(dot(d, lb), 0.);                                      // where the light comes from: behind the tree
        c += vec3(.030, .034, .040) * pow(g, 260.) + vec3(.0045, .0055, .0075) * pow(g, 28.) + vec3(.0009, .0014, .0024) * pow(g, 3.);
        float m = fbm3(vec3(d.x * 3., d.y * 9., d.z * 3.) + vec3(t * .015, 0., t * .01), 5);    // drifting veils of mist
        c += vec3(.0025, .0040, .0065) * smoothstep(.45, .8, m) * exp(-max(y, 0.) / .25) * (.3 + 2.5 * pow(g, 3.));
        gl_FragColor = vec4(c, 1.); }`
  }));
}

// ------------------------------------------------------------------ the sea: a gently heaving surface with a mirror
function seaGeometry() {
  // a polar grid around the camera's spot: fine near, coarse far
  const NR = 480, NA = 560, R0 = 2, R1 = 2500, A = 80 * Math.PI / 180, pos = [];
  for (let j = 0; j < NR; j++) { const r = R0 * Math.pow(R1 / R0, j / (NR - 1));
    for (let i = 0; i < NA; i++) { const a = -A + 2 * A * i / (NA - 1); pos.push(r * Math.sin(a), 0, -r * Math.cos(a) + 40); } }
  const idx = [];
  for (let j = 0; j < NR - 1; j++) for (let i = 0; i < NA - 1; i++) { const a = j * NA + i, b = a + 1, c = a + NA, d = c + 1; idx.push(a, b, c, b, d, c); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
  return g;
}
const WAVES = /* glsl */`
// a few long swells (Gerstner-like heights), then ripples in the normal
vec3 swell(vec2 p, float t){
  float h = 0.; vec2 gr = vec2(0.);
  for (int i = 0; i < 5; i++){
    float fi = float(i); float ang = 1.9 + fi * .63; vec2 dir = vec2(cos(ang), sin(ang));
    float k = 6.2831 / (24. / (1. + fi * .65)); float a = .16 / (1. + fi * .9); float w = sqrt(9.8 * k);
    float ph = dot(dir, p) * k - w * t * .55 + fi * 1.7;
    h += a * sin(ph); gr += a * k * cos(ph) * dir;
  }
  return vec3(h, gr);
}`;
function seaMaterial(mirror) {
  return new THREE.ShaderMaterial({
    uniforms: { ...U, mir: { value: mirror.texture }, tm: { value: new THREE.Matrix4() } },
    vertexShader: WAVES + `uniform float t; uniform mat4 tm; varying vec3 vP; varying vec2 vG; varying vec4 vM;
      void main(){ vec4 w = modelMatrix * vec4(position, 1.); vec3 s = swell(w.xz, t); w.y += s.x; vP = w.xyz; vG = s.yz;
        vM = tm * vec4(w.xyz, 1.); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: GLSL_NOISE + COMMON + `uniform sampler2D mir; varying vec3 vP; varying vec2 vG; varying vec4 vM;
      void main(){ float d = length(vP - cam); vec3 v = normalize(cam - vP);
        vec3 n = normalize(vec3(-vG.x, 1., -vG.y));
        float rip = 1. - smoothstep(25., 160., d);                                // ripples: fade before they alias
        vec2 q = vP.xz; float e = .06;
        float r0 = fbm(q * .9 + vec2(t * .21, t * .13), 5) + .5 * fbm(q * 3.1 - vec2(t * .33, -t * .27), 4);
        float rx = fbm((q + vec2(e, 0)) * .9 + vec2(t * .21, t * .13), 5) + .5 * fbm((q + vec2(e, 0)) * 3.1 - vec2(t * .33, -t * .27), 4);
        float rz = fbm((q + vec2(0, e)) * .9 + vec2(t * .21, t * .13), 5) + .5 * fbm((q + vec2(0, e)) * 3.1 - vec2(t * .33, -t * .27), 4);
        n = normalize(n + vec3(r0 - rx, 0., r0 - rz) / e * .16 * rip);
        float fr = .02 + .98 * pow(1. - max(dot(n, v), 0.), 5.);
        vec2 uv = vM.xy / vM.w + n.xz * (.012 + 2.5 / max(d, 4.)) * .35;
        vec3 refl = texture2D(mir, uv).rgb;
        vec3 deep = vec3(.0006, .0018, .0045) + vec3(.0, .004, .009) * pow(max(dot(-v, lb), 0.), 2.) * .3;
        vec3 c = mix(deep, refl, clamp(fr * 1.25, 0., 1.));
        vec3 hv = normalize(lb + v); c += cb * .9 * pow(max(dot(n, hv), 0.), 220.) * (1. - rip * .3);     // the glow's glitter path
        gl_FragColor = vec4(fogit(c, vP), 1.); }`
  });
}

// ------------------------------------------------------------------ the rock
function rock() {
  const g = new THREE.IcosahedronGeometry(1, 40), p = g.attributes.position;
  for (let i = 0; i < p.count; i++) {
    const v = new THREE.Vector3(p.getX(i), p.getY(i), p.getZ(i)).normalize();
    const n = fbm(v.x * 2.3 + 4, v.z * 2.3 + v.y * 1.7, 5), n2 = fbm(v.x * 9, v.y * 9 + v.z * 7, 4);
    const n3 = fbm(v.x * 22 + 3, v.z * 22 + v.y * 19, 4), cr = Math.abs(fbm(v.x * 5 - 2, v.y * 6 + v.z * 5, 3) - .5);
    const r = 1 + .34 * (n - .5) + .1 * (n2 - .5) + .035 * (n3 - .5) - .05 * Math.max(0, .06 - cr) / .06;
    p.setXYZ(i, v.x * r * 7.5, v.y * r * 3.4 - .9, v.z * r * 6.5);
  }
  g.computeVertexNormals();
  return new THREE.Mesh(g, new THREE.ShaderMaterial({
    uniforms: U,
    vertexShader: `varying vec3 vP, vN; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vP = w.xyz; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: GLSL_NOISE + COMMON + `varying vec3 vP, vN;
      void main(){ if (clip > .5 && vP.y < -.05) discard;
        vec3 n = normalize(vN); float k = fbm3(vP * 1.7, 5), k2 = fbm3(vP * 7., 4);
        vec3 alb = mix(vec3(.05, .05, .055), vec3(.12, .115, .11), k) * (.7 + .5 * k2);
        float moss = smoothstep(.35, .75, n.y + .4 * (k - .5)) * smoothstep(-.3, .6, vP.y);
        alb = mix(alb, vec3(.03, .07, .025) * (.6 + .6 * k2), moss);
        float wet = 1. - smoothstep(.0, .5, vP.y); alb *= 1. - .45 * wet;
        vec3 c = alb * (amb * (.5 + .5 * n.y) + ct * max(dot(n, lt), 0.) + cb * .35 * max(dot(n, lb), 0.));
        c += vec3(.4) * cb * pow(max(dot(reflect(-normalize(cam - vP), n), lb), 0.), 40.) * wet;
        gl_FragColor = vec4(fogit(c, vP), 1.); }`
  }));
}

// ------------------------------------------------------------------ the sycamore
function barkMaterial() {
  return new THREE.ShaderMaterial({
    uniforms: U,
    vertexShader: `attribute vec2 bu; varying vec3 vP, vN; varying vec2 vB; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vP = w.xyz; vB = bu; vN = normalize(mat3(modelMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: GLSL_NOISE + COMMON + `varying vec3 vP, vN; varying vec2 vB;
      void main(){ if (clip > .5 && vP.y < -.05) discard;
        vec3 n = normalize(vN);
        // sycamore bark: grey-brown, flaking in plates on old wood
        float pl = vnoise(vec2(vB.x * 6., vB.y * 2.2)) * .6 + vnoise(vec2(vB.x * 22., vB.y * 7.)) * .4;
        vec3 alb = mix(vec3(.07, .065, .06), vec3(.16, .15, .13), smoothstep(.35, .7, pl));
        alb = mix(alb, vec3(.05, .08, .04), smoothstep(.55, .8, vnoise(vB * vec2(3., 1.))) * smoothstep(.2, .8, n.y) * .6);
        float wrap = .5 + .5 * dot(n, lt);
        vec3 c = alb * (amb * (.6 + .4 * n.y) + ct * wrap * .9 + cb * .4 * max(dot(n, lb), 0.));
        gl_FragColor = vec4(fogit(c, vP), 1.); }`
  });
}
function leafTexture() {
  const S = 128, cv = document.createElement('canvas'); cv.width = cv.height = S;
  const g = cv.getContext('2d'); g.clearRect(0, 0, S, S);
  // a sycamore leaf: five pointed, toothed lobes; the stalk at the bottom
  g.save(); g.translate(S / 2, S * .86); g.beginPath();
  const lobes = [[-1.3, .62], [-.66, .92], [0, 1], [.66, .92], [1.3, .62]];
  const pts = [];
  for (let i = 0; i <= 200; i++) {
    const a = -1.65 + 3.3 * i / 200;
    let r = .5;
    for (const [la, lr] of lobes) r = Math.max(r, lr * (1 - .5 * Math.min(1, Math.abs(a - la) / .42) ** 1.6));
    r *= 1 + .025 * Math.sin(i * 2.3);                               // fine teeth
    pts.push([Math.sin(a) * r * S * .48, -Math.cos(a) * r * S * .62 + S * .08]);
  }
  g.moveTo(0, S * .06); pts.forEach(([x, y]) => g.lineTo(x, y)); g.closePath();
  const gr = g.createRadialGradient(0, -S * .2, 2, 0, -S * .2, S * .55);
  gr.addColorStop(0, 'rgb(70,120,40)'); gr.addColorStop(1, 'rgb(38,82,28)');
  g.fillStyle = gr; g.fill();
  g.strokeStyle = 'rgba(190,220,140,.55)'; g.lineWidth = 1.2;
  for (const [la, lr] of lobes) { g.beginPath(); g.moveTo(0, S * .06); g.lineTo(Math.sin(la) * lr * S * .42, -Math.cos(la) * lr * S * .55 + S * .08); g.stroke(); }
  g.restore();
  const tx = new THREE.CanvasTexture(cv); tx.encoding = THREE.sRGBEncoding; return tx;
}

export function growTree(seed) {
  const r = rng(seed), P = [], N = [], B = [], I = [], leaves = [], limbs = [];
  const V = (x, y, z) => new THREE.Vector3(x, y, z);
  function tube(path, r0, r1, sides) {
    // a tapered tube along a polyline, with rings oriented by parallel transport
    let ref = Math.abs(path[1].clone().sub(path[0]).normalize().y) < .9 ? V(0, 1, 0) : V(1, 0, 0);
    const base = P.length / 3;
    let along = 0;
    for (let i = 0; i < path.length; i++) {
      const tng = (i < path.length - 1 ? path[i + 1].clone().sub(path[i]) : path[i].clone().sub(path[i - 1])).normalize();
      const nx = ref.clone().sub(tng.clone().multiplyScalar(ref.dot(tng))).normalize(), bx = tng.clone().cross(nx);
      ref = nx;
      const k = i / (path.length - 1), rad = lerp(r0, r1, Math.pow(k, .8));
      if (i > 0) along += path[i].distanceTo(path[i - 1]);
      for (let s = 0; s <= sides; s++) {
        const a = s / sides * Math.PI * 2, c = Math.cos(a), si = Math.sin(a);
        const flare = (i === 0 && r0 > .3) ? 1.25 : 1;
        const nn = nx.clone().multiplyScalar(c).add(bx.clone().multiplyScalar(si));
        const p = path[i].clone().add(nn.clone().multiplyScalar(rad * flare * (1 + .06 * Math.sin(a * 5 + i))));
        P.push(p.x, p.y, p.z); N.push(nn.x, nn.y, nn.z); B.push(s / sides * Math.max(1, rad * 12), along);
      }
      if (i > 0) for (let s = 0; s < sides; s++) {
        const a0 = base + (i - 1) * (sides + 1) + s, a1 = a0 + sides + 1;
        I.push(a0, a1, a0 + 1, a0 + 1, a1, a1 + 1);
      }
    }
  }
  function branch(p, dir, len, rad, depth) {
    const segs = Math.max(3, Math.round(len * 1.6)), path = [p.clone()];
    const d = dir.clone();
    for (let i = 1; i <= segs; i++) {
      d.add(V((r() - .5) * .28, (r() - .5) * .2 + (depth > 3 ? -.05 * depth / 7 : .04), (r() - .5) * .28)).normalize();
      const out = V(path[i - 1].x - TREE.x, 0, path[i - 1].z - TREE.z);
      if (out.length() > .1) d.add(out.normalize().multiplyScalar(.05)).normalize();    // spread outwards
      path.push(path[i - 1].clone().add(d.clone().multiplyScalar(len / segs)));
    }
    const rEnd = rad * .74;
    tube(path, rad, rEnd, rad > .25 ? 14 : rad > .06 ? 9 : 5);
    if (depth === 1) limbs.push({ path, rad });
    const end = path[path.length - 1];
    if (depth >= 4) for (let i = 1; i < path.length; i++) {                                   // leaf clusters
      const nL = depth >= 7 ? 12 : depth >= 6 ? 8 : depth >= 5 ? 4 : 1;
      for (let k = 0; k < nL; k++) {
        const q = path[i - 1].clone().lerp(path[i], r());
        leaves.push(q.add(V((r() - .5) * .7, (r() - .5) * .45, (r() - .5) * .7)));
      }
    }
    if (depth >= 8 || rad < .007) return;
    const n = depth === 0 ? 5 : depth < 3 ? 3 : (r() < .4 ? 3 : 2);
    for (let c = 0; c < n; c++) {
      const ax = V(r() - .5, 0, r() - .5).normalize();
      const ang = (depth === 0 ? .62 : .42 + r() * .35) * (c === 0 && depth > 0 ? .55 : 1);
      const cd = dir.clone().applyAxisAngle(ax, ang);
      if (depth === 0) cd.copy(V(Math.cos(c / n * 6.28 + .4) * (.8 + r() * .4), 1.25 + r() * .5, Math.sin(c / n * 6.28 + .4) * (.8 + r() * .4)).normalize());
      const cp = depth === 0 ? end : path[Math.max(1, path.length - 1 - Math.floor(r() * 2))];
      branch(cp, cd, len * (depth === 0 ? .78 : .74 + r() * .1), Math.max(rEnd * (.84 - .1 * c), .006), depth + 1);
    }
  }
  branch(TREE.clone().add(V(0, -1.2, 0)), V(.03, 1, .02).normalize(), 4.6, .68, 0);
  // the doves' limb: low, reaching out towards us
  const dl = TREE.clone().add(V(.3, 3.4, .4));
  const dpath = [dl.clone()]; const dd = V(.38, .22, 1).normalize();
  for (let i = 1; i <= 12; i++) { dd.add(V(0, -.018, 0)).normalize(); dpath.push(dpath[i - 1].clone().add(dd.clone().multiplyScalar(.75))); }
  tube(dpath, .2, .06, 12);
  for (let i = 10; i < dpath.length; i++) for (let k = 0; k < 60; k++) leaves.push(dpath[i].clone().add(V((r() - .5) * 1.4, (r() - .1) * 1.0, (r() - .3) * 1.6)));
  for (let k = 0; k < 6; k++) { const s = dpath[12].clone(), d2 = V(r() - .5, .4, r()).normalize(), path = [s];
    for (let i = 1; i < 5; i++) path.push(path[i - 1].clone().add(d2.clone().multiplyScalar(.35))); tube(path, .05, .015, 5); }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  g.setAttribute('bu', new THREE.Float32BufferAttribute(B, 2)); g.setIndex(I);
  return { geo: g, leaves, doveLimb: dpath };
}
function leafMesh(points, tex) {
  const r = rng(77), quad = new THREE.PlaneGeometry(.15, .15); quad.translate(0, .075, 0);
  const im = new THREE.InstancedMesh(quad, new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: { ...U, tex: { value: tex } },
    vertexShader: `attribute float tint; varying vec3 vP, vN; varying vec2 vUv; varying float vT;
      void main(){ vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.); vP = w.xyz; vUv = uv; vT = tint;
        vN = normalize(mat3(modelMatrix * instanceMatrix) * vec3(0., 0., 1.)); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: GLSL_NOISE + COMMON + `uniform sampler2D tex; varying vec3 vP, vN; varying vec2 vUv; varying float vT;
      void main(){ if (clip > .5 && vP.y < -.05) discard;
        vec4 L = texture2D(tex, vUv); if (L.a < .5) discard;
        vec3 n = normalize(vN); vec3 v = normalize(cam - vP); if (dot(n, v) < 0.) n = -n;
        vec3 alb = L.rgb * mix(vec3(.85, 1., .8), vec3(1.15, 1.05, .7), vT);
        vec3 front = ct * max(dot(n, lt), 0.) + amb * .8;
        float through = max(dot(-n, lb), 0.) + .35 * max(dot(-v, lb), 0.);            // light shining through the leaf
        vec3 trans = cb * vec3(.55, 1., .35) * pow(through, 1.5) * .9;
        // leaves deep inside the crown get less of everything
        float inner = smoothstep(2., 9., length(vP.xz - vec2(${TREE.x.toFixed(1)}, ${TREE.z.toFixed(1)})) + vP.y * .1);
        vec3 c = alb * (front + trans * (.25 + .75 * inner)) * (.3 + .7 * inner) * .75;
        gl_FragColor = vec4(fogit(c, vP), 1.); }`
  }), points.length);
  const tint = new Float32Array(points.length);
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), s = new THREE.Vector3();
  points.forEach((p, i) => {
    e.set((r() - .5) * 2.4 - .6, r() * 6.28, (r() - .5) * 1.4); q.setFromEuler(e);
    const k = .9 + r() * .6; m.compose(p, q, s.set(k, k, k)); im.setMatrixAt(i, m); tint[i] = r();
  });
  quad.setAttribute('tint', new THREE.InstancedBufferAttribute(tint, 1));
  im.frustumCulled = false;
  return im;
}

// ------------------------------------------------------------------ a dove: body, head, beak, eyes, folded wings of feathers, a fanned tail
function featherTexture() {
  const cv = document.createElement('canvas'); cv.width = 64; cv.height = 256; const g = cv.getContext('2d');
  g.clearRect(0, 0, 64, 256);
  g.beginPath(); g.moveTo(32, 252);
  for (let i = 0; i <= 40; i++) { const y = 252 - i * 6.2, w = 26 * Math.sin(Math.PI * Math.min(1, .08 + i / 40 * .95)) ** .6; g.lineTo(32 + w, y); }
  for (let i = 40; i >= 0; i--) { const y = 252 - i * 6.2, w = 22 * Math.sin(Math.PI * Math.min(1, .08 + i / 40 * .95)) ** .6; g.lineTo(32 - w, y); }
  g.closePath(); const gr = g.createLinearGradient(0, 256, 0, 0); gr.addColorStop(0, '#f4f4f2'); gr.addColorStop(.75, '#ecece9'); gr.addColorStop(1, '#cfd0d0');
  g.fillStyle = gr; g.fill();
  g.strokeStyle = 'rgba(200,200,198,.9)'; g.lineWidth = 1.5; g.beginPath(); g.moveTo(32, 252); g.lineTo(31, 8); g.stroke();
  g.strokeStyle = 'rgba(215,215,212,.6)'; g.lineWidth = .8;
  for (let y = 240; y > 20; y -= 5) { g.beginPath(); g.moveTo(32, y); g.lineTo(52, y - 14); g.moveTo(32, y); g.lineTo(12, y - 14); g.stroke(); }
  const tx = new THREE.CanvasTexture(cv); tx.encoding = THREE.sRGBEncoding; return tx;
}
// the dove as one smooth signed-distance shape (breast, body, rump, neck, head, beak, folded wings, primaries, tail, legs),
// polygonised with marching cubes (~3.4 mm cells), so every part flows into the next like plumage does
function sdEll(x, y, z, cx, cy, cz, rx, ry, rz) {
  const a = (x - cx) / rx, b = (y - cy) / ry, c = (z - cz) / rz, k0 = Math.hypot(a, b, c), k1 = Math.hypot(a / rx, b / ry, c / rz);
  return k0 * (k0 - 1) / Math.max(k1, 1e-6);
}
function sdCap(x, y, z, ax, ay, az, bx, by, bz, r) {
  const px = x - ax, py = y - ay, pz = z - az, ex = bx - ax, ey = by - ay, ez = bz - az;
  const h = Math.max(0, Math.min(1, (px * ex + py * ey + pz * ez) / (ex * ex + ey * ey + ez * ez)));
  return Math.hypot(px - ex * h, py - ey * h, pz - ez * h) - r;
}
function smin(a, b, k) { const h = Math.max(k - Math.abs(a - b), 0) / k; return Math.min(a, b) - h * h * k * .25; }
function doveSDF(x, y, z) {
  let d = sdEll(x, y, z, 0, 0, -.012, .064, .07, .142);
  d = smin(d, sdEll(x, y, z, 0, -.004, .052, .063, .066, .074), .03);                 // the breast
  d = smin(d, sdEll(x, y, z, 0, .014, -.1, .04, .038, .09), .03);                    // the rump
  d = smin(d, sdCap(x, y, z, 0, .03, .074, 0, .088, .106, .029), .026);              // the neck
  d = smin(d, sdEll(x, y, z, 0, .1, .117, .026, .028, .032), .018);                  // the head
  d = smin(d, sdCap(x, y, z, 0, .096, .14, 0, .092, .162, .0055), .006);             // the beak
  for (const s of [-1, 1]) {
    d = smin(d, sdEll(x, y, z, s * .047, .04, -.035, .018, .046, .116), .014);       // a folded wing
    d = smin(d, sdEll(x, y, z, s * .029, .041, -.165, .015, .011, .075), .01);       // its long primaries over the tail
    d = smin(d, sdCap(x, y, z, s * .02, -.055, .018, s * .021, -.094, .026, .0048), .006);   // a leg
    for (const t of [-.4, 0, .4]) d = smin(d, sdCap(x, y, z, s * .021, -.095, .026, s * .021 + Math.sin(t) * .022, -.097, .026 + Math.cos(t) * .022, .0032), .003);
  }
  d = smin(d, sdEll(x, y, z, 0, .02, -.205, .031, .0085, .088), .02);                // the tail
  return d;
}
function doveGeometry() {
  const RES = 150, C = [0, .02, -.06], HS = .27;
  const mc = new MarchingCubes(RES, new THREE.MeshBasicMaterial(), false, false, 400000);
  mc.isolation = 0;
  const f = mc.field;
  for (let k = 0; k < RES; k++) for (let j = 0; j < RES; j++) for (let i = 0; i < RES; i++) {
    const x = C[0] + (i - RES / 2) / (RES / 2) * HS, y = C[1] + (j - RES / 2) / (RES / 2) * HS, z = C[2] + (k - RES / 2) / (RES / 2) * HS;
    f[i + j * RES + k * RES * RES] = -doveSDF(x, y, z);
  }
  mc.update();
  const n = mc.count, P = new Float32Array(n * 3), N = new Float32Array(n * 3), K = new Float32Array(n);
  for (let v = 0; v < n; v++) {
    const x = C[0] + mc.positionArray[v * 3] * HS, y = C[1] + mc.positionArray[v * 3 + 1] * HS, z = C[2] + mc.positionArray[v * 3 + 2] * HS;
    P.set([x, y, z], v * 3);
    const nx = mc.normalArray[v * 3], ny = mc.normalArray[v * 3 + 1], nz = mc.normalArray[v * 3 + 2], l = Math.hypot(nx, ny, nz) || 1;
    N.set([nx / l, ny / l, nz / l], v * 3);
    K[v] = (z > .147 && y > .084 && y < .105) || y < -.074 ? 1 : 0;                   // beak and feet
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3));
  g.setAttribute('kind', new THREE.BufferAttribute(K, 1)); g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(n * 2), 2));
  const parts = [g];
  for (const s of [-1, 1]) {                                                          // the eyes
    const e = new THREE.SphereGeometry(.0058, 14, 10).toNonIndexed(); e.translate(s * .0228, .104, .127);
    e.setAttribute('kind', new THREE.BufferAttribute(new Float32Array(e.attributes.position.count).fill(2), 1));
    parts.push(e);
  }
  log('dove tris', n / 3);
  return mergeBufferGeometries(parts);
}
function doveMaterial(tex) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: { ...U, tex: { value: tex }, glow: { value: 1 } },
    vertexShader: `attribute float kind; varying vec3 vP, vN, vL; varying vec2 vUv; varying float vK;
      void main(){ vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.); vP = w.xyz; vL = position; vUv = uv; vK = kind;
        vN = normalize(mat3(modelMatrix * instanceMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: GLSL_NOISE + COMMON + `uniform sampler2D tex; uniform float glow; varying vec3 vP, vN, vL; varying vec2 vUv; varying float vK;
      void main(){ vec3 n = normalize(vN); vec3 v = normalize(cam - vP); if (dot(n, v) < 0.) n = -n;
        vec3 alb = vec3(.92, .92, .9);
        if (vK > .5 && vK < 1.5) alb = vec3(.55, .38, .38);                    // beak, cere, feet
        else if (vK > 1.5 && vK < 2.5) alb = vec3(.02, .015, .012);            // the eye
        vec3 lp = vL;
        float wing = smoothstep(.03, .045, abs(lp.x)) * smoothstep(.0, .03, lp.y + .01) * (1. - smoothstep(.08, .11, lp.z));
        float rows = fract(lp.z * 70. + sin(lp.y * 90.) * .3 + vnoise(lp.yz * 260.) * .35);
        float edge = smoothstep(.0, .12, rows) * (1. - smoothstep(.75, 1., rows));
        float back = smoothstep(.02, .06, lp.y) * (1. - wing);
        float scales = fract(lp.z * 120. + abs(lp.x) * 60.);
        alb *= 1. - wing * (1. - edge) * .16 - back * (1. - smoothstep(.0, .2, scales)) * .06;
        alb = mix(alb, alb * vec3(.86, .87, .9), smoothstep(-.12, -.22, lp.z));      // greyer tips of tail and primaries
        n = normalize(n + (vec3(vnoise(lp.xz * 600.), vnoise(lp.yz * 600.), vnoise(lp.xy * 600.)) - .5) * .25);
        float wrap = .45 + .55 * dot(n, lt);
        float rim = pow(1. - max(dot(n, v), 0.), 2.5) * max(dot(-v, lb) + .2, 0.);
        vec3 c = alb * (amb + ct * wrap * 1.2 + cb * .9 * max(dot(n, lb), 0.)) + cb * rim * .9 * (vK < 1.5 || vK > 2.5 ? 1. : 0.);
        c += alb * vec3(.020, .023, .028) * glow * (.6 + .4 * pow(1. - max(dot(n, v), 0.), 1.5));   // a soft light of their own
        if (vK > 1.5 && vK < 2.5) c += vec3(.03) * pow(max(dot(reflect(-v, n), normalize(lt)), 0.), 60.);
        gl_FragColor = vec4(fogit(c, vP), 1.); }`
  });
}

// ------------------------------------------------------------------ the shot
export async function build({ renderer, scene, camera, fin, bloom }) {
  const mirror = new THREE.WebGLRenderTarget(W / 2, H / 2, { type: THREE.HalfFloatType });
  const dome = voidDome(); scene.add(dome);
  const sea = new THREE.Mesh(seaGeometry(), seaMaterial(mirror)); scene.add(sea);
  { const rk = rock(); rk.position.set(TREE.x, 0, TREE.z); scene.add(rk); }
  const tree = growTree(3); log('tree verts', tree.geo.attributes.position.count, 'leaves', tree.leaves.length);
  scene.add(new THREE.Mesh(tree.geo, barkMaterial()));
  scene.add(leafMesh(tree.leaves, leafTexture()));
  // the three doves on the limb
  const dg = doveGeometry(), dm = doveMaterial(featherTexture());
  const doves = new THREE.InstancedMesh(dg, dm, 3); doves.frustumCulled = false; scene.add(doves);
  const L = tree.doveLimb, spots = [[6.45, 1.25, 0], [7.05, -.35, .08], [7.65, .45, -.06]];
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), sc = new THREE.Vector3(1, 1, 1);
  spots.forEach(([i, yaw, roll], k) => {
    const i0 = Math.floor(i), p = L[i0].clone().lerp(L[i0 + 1], i - i0).add(new THREE.Vector3(0, .2 - k * .006 + .008, 0));
    q.setFromEuler(new THREE.Euler(0, yaw + Math.PI * .1, roll)); m.compose(p, q, sc.setScalar(1.05)); doves.setMatrixAt(k, m);
  });
  const doveAt = L[7].clone().lerp(L[8], .2);
  camera.fov = 52; camera.near = .05; camera.far = 6000; camera.updateProjectionMatrix();
  fin.uniforms.expo.value = 9.0; fin.uniforms.grain.value = .02; fin.uniforms.vig.value = .34;
  bloom.strength = .5; bloom.radius = .6; bloom.threshold = .6;
  const mcam = new THREE.PerspectiveCamera();
  const bias = new THREE.Matrix4().set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1);
  return {
    render(t) {
      U.t.value = t;
      if (t < 10) {          // wide: the tree on its rock in the sea, a slow drift in over the water
        const k = sm(0, 10, t);
        camera.position.set(lerp(-4, -2.5, k), lerp(2.0, 2.6, k), lerp(16, 9, k));
        camera.lookAt(new THREE.Vector3(0, 8.5, TREE.z));
      } else {               // close: the doves on their limb
        const k = sm(10, 20, t);
        camera.position.copy(doveAt).add(new THREE.Vector3(lerp(2.5, 2.2, k), lerp(-.42, -.36, k), lerp(1.25, 1.05, k)));
        camera.lookAt(doveAt.clone().add(new THREE.Vector3(0, .42, -.35)));
      }
      camera.updateMatrixWorld(); U.cam.value.copy(camera.position);
      dome.position.copy(camera.position);
      // the mirror: the camera reflected in the sea's mean surface
      mcam.copy(camera); mcam.fov = 115; mcam.position.set(camera.position.x, -camera.position.y, camera.position.z);
      const look = new THREE.Vector3(0, 0, -1).applyQuaternion(camera.quaternion); look.y = -look.y;
      const up = new THREE.Vector3(0, 1, 0).applyQuaternion(camera.quaternion); up.y = -up.y;
      mcam.up.copy(up); mcam.lookAt(mcam.position.clone().add(look)); mcam.updateMatrixWorld(); mcam.updateProjectionMatrix();
      sea.material.uniforms.tm.value.copy(bias).multiply(mcam.projectionMatrix).multiply(mcam.matrixWorldInverse);
      sea.visible = false; U.clip.value = 1;
      renderer.setRenderTarget(mirror); renderer.clear(); renderer.render(scene, mcam);
      renderer.setRenderTarget(null); sea.visible = true; U.clip.value = 0;
    }
  };
}
