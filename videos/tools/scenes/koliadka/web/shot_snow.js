// «Колядка», shot 1 — a snowy polonyna in Chornohora on a winter night: we walk along a trail of footprints in deep
// powder towards a knoll with old snow-laden spruces; beyond, a valley in haze, a forested ridge, the bare alpine main
// ridge and fainter ranges behind; above, the real sky (the Milky Way rising from Aquila through Cygnus towards
// Cassiopeia in the zenith; Chornohora, 24.12, 19:00). Units: metres; world x right, y up, -z forward (azimuth AZ).
import * as THREE from 'three';
import { mergeBufferGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { GLSL_NOISE, makeSky, fbm, ridged, vnoise, hash12, sm, lerp, rng, log } from './core.js';

const AZ = 286;                     // looking WNW: Deneb (alt 48°) above the middle of the frame
const EYE = 1.62;
const LDIR = new THREE.Vector3(-0.80, 0.30, 0.52).normalize();    // a soft light from the left and behind, low

// ------------------------------------------------------------------ the land
function mtn(x, z, s, seed) {
  const wx = x / s, wz = z / s, w = fbm(wx * .7 + seed, wz * .7 - seed, 3) - .5;
  return ridged(wx + w * .7 + seed * 3.1, wz + w * .7 - seed * 1.7, 8);
}
export function base(x, z) {
  const d = -z, ax = Math.abs(x);
  let h = -0.03 * Math.max(d, 0);                                           // the polonyna falls gently ahead…
  h += 8 * Math.exp(-((x - 14) ** 2 + (d - 215) ** 2) / (2 * 60 * 60));    // …to a knoll with the spruces
  h += 2.4 * (fbm(x / 70 + 3.1, z / 70 - 1.3, 4) - .5) + .3 * (fbm(x / 9, z / 9, 3) - .5);
  h += 0.0002 * Math.min(x * x, 170 * 170) * (1 - sm(300, 900, d));       // a shallow trough
  h += sm(140, 520, ax) * (1 - sm(700, 1400, d)) * (30 + 60 * mtn(x, z, 320, 2.2));   // rising ground left and right
  h -= 580 * sm(280, 1300, d);                                               // the valley
  h += sm(1300, 2300, d) * (1 - sm(3300, 4500, d)) * (430 + 240 * mtn(x, z, 900, 1.3));     // a forested ridge
  const mb = mtn(x, z, 2600, 4.7), mf = fbm(x / 1500 + 2.2, z / 1500 - 5.1, 5);
  h += sm(3000, 5200, d) * (900 + 700 * mb + 520 * mf);                     // the main ridge: long, rounded, with summits
  h += sm(10000, 16000, d) * (700 + 900 * mtn(x, z, 4200, 9.2) + 300 * fbm(x / 3000, z / 3000, 4));   // far ranges
  return h;
}
function trailX(d) { return .35 + 9 * sm(5, 190, d) + 1.2 * Math.sin(d * .045) * sm(0, 30, d); }
// boot prints in deep powder (depth below the surface, m) and a furrow between them; returns [depth, ao]
function prints(x, z) {
  const d = -z; if (d < -3 || d > 95) return [0, 0];
  const step = .78, k0 = Math.floor(d / step);
  let dep = 0, ao = 0;
  for (let j = -1; j <= 1; j++) {
    const k = k0 + j, dk = k * step, side = (k & 1) ? 1 : -1;
    const tx = trailX(dk), tdx = (trailX(dk + .5) - tx) / .5, nl = Math.hypot(tdx, 1);
    const tgx = tdx / nl, tgz = -1 / nl, px = -tgz, pz = tgx;               // tangent and its perpendicular
    const cx = tx + px * side * .15 + (hash12(k, 3) - .5) * .07, cz = -dk + pz * side * .15 + (hash12(k, 7) - .5) * .06;
    const qx = x - cx, qz = z - cz, lx = qx * px + qz * pz, ly = qx * tgx + qz * tgz;
    const e = Math.hypot(lx / (.105 + .015 * Math.sign(ly)), ly / .17);
    const hole = 1 - sm(.72, 1.0, e), rim = sm(.9, 1.08, e) * (1 - sm(1.08, 1.7, e));
    const crumb = vnoise(lx * 28 + k * 3.1, ly * 28) * .6 + vnoise(lx * 70, ly * 70 + k) * .4;
    const dd = .27 * hole * (.8 + .2 * crumb) - .05 * rim * (.3 + 1.2 * crumb) - .02 * (1 - hole) * sm(.5, 1, crumb) * (1 - sm(1.2, 1.9, e));
    if (Math.abs(dd) > Math.abs(dep)) dep = dd;
    ao = Math.max(ao, hole);
  }
  const off = Math.abs(x - trailX(d) + .06 * (vnoise(d * 2.1, 5) - .5)) * (1 + .5 * (vnoise(d * 1.3, 9) - .5));
  const fur = (1 - sm(.06, .3, off)) * (.07 + .04 * vnoise(d * 3, 1)) - sm(.22, .34, off) * (1 - sm(.34, .6, off)) * .02 * vnoise(d * 6, x * 6);
  if (fur > dep) dep = fur;
  const k = 1 - sm(50, 92, d);
  return [dep * k, Math.max(ao, (1 - sm(.1, .36, off)) * .35) * k];
}
export function ground(x, z) { return base(x, z) - prints(x, z)[0]; }

function terrainGeometry() {
  // a polar grid around the start: rings at geometric distances, rays over ±52° — evenly fine on screen
  const NR = 1500, NA = 1150, R0 = 0.3, R1 = 60000, A = 52 * Math.PI / 180;
  const pos = new Float32Array(NR * NA * 3), aoA = new Float32Array(NR * NA);
  for (let j = 0; j < NR; j++) {
    const r = R0 * Math.pow(R1 / R0, j / (NR - 1));
    for (let i = 0; i < NA; i++) {
      const a = -A + 2 * A * i / (NA - 1);
      const x = r * Math.sin(a), z = -r * Math.cos(a) + 3;
      const p = prints(x, z);
      pos.set([x, base(x, z) - p[0], z], (j * NA + i) * 3); aoA[j * NA + i] = p[1];
    }
  }
  const idx = new Uint32Array((NR - 1) * (NA - 1) * 6); let k = 0;
  for (let j = 0; j < NR - 1; j++) for (let i = 0; i < NA - 1; i++) {
    const a = j * NA + i, b = a + 1, c = a + NA, d = c + 1;
    idx[k++] = a; idx[k++] = b; idx[k++] = c; idx[k++] = b; idx[k++] = d; idx[k++] = c;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('ao', new THREE.BufferAttribute(aoA, 1));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  g.computeVertexNormals();
  return g;
}

const COMMON = /* glsl */`
uniform vec3 amb, cam, fogc, ldir, lcol; uniform float t;
vec3 haze(vec3 c, vec3 p, float dist){
  float fog = 1. - exp(-dist / 8500.);
  float vf = smoothstep(-260., -560., p.y) * smoothstep(700., 2400., dist) * .6;      // the valley's mist
  return mix(c, fogc, clamp(fog + vf, 0., .94));
}`;

function snowMaterial(U) {
  return new THREE.ShaderMaterial({
    uniforms: U,
    vertexShader: `attribute float ao; varying vec3 vP, vN; varying float vAO; void main(){ vP = (modelMatrix * vec4(position, 1.)).xyz; vN = normal; vAO = ao;
      gl_Position = projectionMatrix * viewMatrix * vec4(vP, 1.); }`,
    fragmentShader: GLSL_NOISE + COMMON + `
      varying vec3 vP, vN; varying float vAO;
      void main(){
        vec3 n = normalize(vN); float dist = length(vP - cam);
        // wind-carved snow: long sastrugi ripples and soft pillows, close up only (no shimmer far away)
        float near = 1. - smoothstep(8., 45., dist);
        if (near > 0.) {
          vec2 q = vP.xz; float e = .04; vec2 s = vec2(1.1, 1.9);
          float h0 = fbm(q * s, 5) + .4 * fbm(q * .25, 3), hx = fbm((q + vec2(e, 0)) * s, 5) + .4 * fbm((q + vec2(e, 0)) * .25, 3),
                hz = fbm((q + vec2(0, e)) * s, 5) + .4 * fbm((q + vec2(0, e)) * .25, 3);
          n = normalize(n + vec3(h0 - hx, 0., h0 - hz) / e * .035 * near);
        }
        float grain = 0.;
        if (dist < 9.) {                                                         // the snow's own grain, millimetres to centimetres
          vec2 q = vP.xz * 260.; float g0 = vnoise(q), gx = vnoise(q + vec2(.5, 0)), gz = vnoise(q + vec2(0, .5));
          float k = 1. - smoothstep(2.5, 9., dist);
          n = normalize(n + vec3(g0 - gx, 0., g0 - gz) * .5 * k);
          grain = (vnoise(vP.xz * 90.) - .5) * k;
        }
        // far slopes: gullies, spurs and hummocks finer than the mesh (tens of metres)
        float farD = smoothstep(900., 2500., dist);
        if (farD > 0.) {
          vec3 q = vP * .012; float e = .35;
          float f0 = fbm3(q, 6), fx = fbm3(q + vec3(e, 0, 0), 6), fz = fbm3(q + vec3(0, 0, e), 6), fy = fbm3(q + vec3(0, e, 0), 6);
          vec3 gr = vec3(f0 - fx, f0 - fy, f0 - fz) / e;
          n = normalize(n + (gr - n * dot(gr, n)) * 1.4 * farD);
        }
        float steep = 1. - n.y, alt = vP.y;
        // the far land: spruce forest below the tree line, bare rock on the steepest slopes and crests
        float far = smoothstep(500., 2000., dist);
        float tl = 420. + 260. * (fbm(vP.xz / 1100., 3) - .5) + 120. * (fbm(vP.xz / 180., 3) - .5);
        float forest = far * (1. - smoothstep(tl - 60., tl + 60., alt)) * smoothstep(.3, .55, fbm(vP.xz / 220., 4) + .2) * (1. - smoothstep(.5, .78, steep));
        float rockn = fbm3(vP * .02, 5);
        float rock = far * smoothstep(.30, .50, steep + .35 * (rockn - .5)) ;
        rock *= .75;
        vec3 alb = vec3(.80, .85, .92) * (1. + .08 * grain);
        alb = mix(alb, vec3(.07, .075, .085) * (.7 + .6 * rockn), rock * .85);
        float speck = smoothstep(.45, .75, vnoise(vP.xz / 9.));
        alb = mix(alb, mix(vec3(.018, .026, .022), vec3(.5, .54, .6), .14 + .3 * speck), forest);
        // light: the whole night sky from above, a soft low light from behind-left for shape
        float skyl = .52 + .48 * n.y;
        float ao = vAO;
        float dl = max(dot(n, ldir), 0.);
        vec3 c = alb * (amb * skyl * (1. - .5 * ao) * (1. - .35 * farD) + lcol * dl * (1. - .75 * ao) * (1. + .6 * farD));
        c += alb * vec3(.0, .0015, .005) * ao;                                  // light glowing through the snow walls
        // glitter: single crystals catching the light, close up only
        if (dist < 18.) {
          vec2 cell = floor(vP.xz * 70.); float hh = hash12(cell);
          if (hh > .995) { vec2 o = hash22(cell);
            float ang = fract(hh * 91.7 + dot(cam, vec3(.37, .11, .23)) * 2.1);
            float g = pow(max(0., 1. - abs(ang - .5) * 6.), 4.) * (1. - ao);
            g *= smoothstep(.25, 0., length(fract(vP.xz * 70.) - o));
            c += vec3(.8, .9, 1.) * g * .5 * (1. - dist / 18.); }
        }
        gl_FragColor = vec4(haze(c, vP, dist), 1.);
      }`
  });
}

// ------------------------------------------------------------------ spruces: whorls of drooping needle sprays, snow on top
function needleTexture() {
  const cv = document.createElement('canvas'); cv.width = 256; cv.height = 512;
  const g = cv.getContext('2d'); const r = rng(5);
  g.clearRect(0, 0, 256, 512); g.lineCap = 'round';
  const twig = (x0, y0, x1, y1, w) => { g.strokeStyle = 'rgb(40,30,22)'; g.lineWidth = w; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); };
  twig(128, 512, 128, 4, 4);
  const sides = [];
  for (let y = 480; y > 40; y -= 34 + r() * 16) for (const s of [-1, 1]) {
    const len = (60 + r() * 50) * Math.min(1, (y + 60) / 400); const x1 = 128 + s * len, y1 = y - len * .75;
    twig(128, y, x1, y1, 2); sides.push([128, y, x1, y1]);
  }
  sides.push([128, 512, 128, 4]);
  for (const [x0, y0, x1, y1] of sides) {
    const n = 90;
    for (let i = 0; i < n; i++) {
      const k = r(), x = x0 + (x1 - x0) * k, y = y0 + (y1 - y0) * k;
      const a = r() * Math.PI * 2, l = 9 + r() * 11;
      const c = 18 + r() * 30; g.strokeStyle = `rgb(${c * .55 | 0},${c * 1.1 | 0},${c * .75 | 0})`; g.lineWidth = 1.6 + r() * 1.2;
      g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l - 3); g.stroke();
    }
  }
  const tx = new THREE.CanvasTexture(cv); tx.encoding = THREE.sRGBEncoding; tx.anisotropy = 8;
  return tx;
}
function spruceGeometry(seed) {
  const r = rng(seed), P = [], N = [], UV = [], I = [];
  const add = (p, n, u, v) => { P.push(...p); N.push(...n); UV.push(u, v); return P.length / 3 - 1; };
  const whorls = 40;
  for (let w = 0; w < whorls; w++) {
    const k = w / (whorls - 1), y = .05 + k * .9;
    const L = Math.pow(1 - k, .95) * .4 + .035, nb = Math.max(4, Math.round(9 - k * 4 + r() * 2));
    for (let b = 0; b < nb; b++) {
      for (const layer of [0, 1]) {
        const ang = (b + layer * .5) / nb * Math.PI * 2 + r() * .5 + w * 2.399;
        const LL = L * (layer ? .7 : 1) * (.85 + r() * .3), ca = Math.cos(ang), sa = Math.sin(ang);
        const droop = .16 + r() * .12, tilt = (r() - .5) * .5 + (layer ? .35 : -.1);
        const segs = 6; let first = -1;
        for (let i = 0; i <= segs; i++) {
          const s = i / segs, rr = s * LL;
          const yy = y - LL * droop * Math.pow(s, 1.5) + LL * .06 * sm(.65, 1, s) + (layer ? .012 : 0);
          const cx = ca * rr, cz = sa * rr, wid = LL * .5 * Math.pow(Math.sin(Math.PI * Math.min(.98, .12 + s * .88)), .6) + .006;
          const sx = -sa, sz = ca, sy = tilt;                                  // the spray's width, tilted a little
          const nx = -ca * .15 - sx * tilt * .3, ny = 1, nz = -sa * .15 - sz * tilt * .3;
          const i0 = add([cx - sx * wid / 2, yy - sy * wid / 2, cz - sz * wid / 2], [nx, ny, nz], 0, s);
          add([cx + sx * wid / 2, yy + sy * wid / 2, cz + sz * wid / 2], [nx, ny, nz], 1, s);
          if (i > 0) I.push(i0 - 2, i0 - 1, i0, i0 - 1, i0 + 1, i0);
        }
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(UV, 2)); g.setIndex(I);
  g.normalizeNormals?.();
  const trunk = new THREE.CylinderGeometry(.004, .02, .9, 8, 1); trunk.translate(0, .45, 0);
  trunk.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(trunk.attributes.position.count * 2).fill(-1), 2));
  return mergeBufferGeometries([g, trunk.toNonIndexed().index ? trunk : trunk]);
}
function spruceMaterial(U, tex) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: { ...U, tex: { value: tex } },
    vertexShader: `varying vec3 vP, vN, vL; varying vec2 vUv; void main(){ vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.); vP = w.xyz; vL = position; vUv = uv;
      vN = normalize(mat3(modelMatrix * instanceMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: GLSL_NOISE + COMMON + `uniform sampler2D tex; varying vec3 vP, vN, vL; varying vec2 vUv;
      void main(){ vec3 n = normalize(vN); float dist = length(vP - cam);
        vec3 alb; float a = 1.;
        if (vUv.x < 0.) { alb = vec3(.05, .035, .025); }                       // the trunk
        else {
          vec4 nd = texture2D(tex, vUv);
          // snow lying on the sprays: lumps, thicker towards the trunk and on the upper whorls' shelter
          float lump = fbm(vL.xz * 38. + vL.y * 17., 4);
          float snow = smoothstep(.42, .62, lump + .25 * (1. - abs(vUv.x - .5) * 2.) - .18 * vUv.y) * smoothstep(-.2, .4, n.y);
          float inside = 1. - smoothstep(.36, .5, abs(vUv.x - .5)) * smoothstep(.6, .95, vUv.y);
          a = max(nd.a, snow * inside);
          if (a < .5) discard;
          alb = mix(nd.rgb * 1.2, vec3(.80, .85, .93), snow * inside);
          if (!gl_FrontFacing) n = -n;
        }
        float skyl = .45 + .55 * max(n.y, 0.);
        float self = .55 + .45 * smoothstep(.0, .9, vL.y) * (.5 + .5 * length(vL.xz) / max(.4 * (1. - vL.y), .05));
        vec3 c = alb * (amb * skyl + lcol * max(dot(n, ldir), 0.) * .8) * self;
        gl_FragColor = vec4(haze(c, vP, dist), 1.); }`
  });
}
// distant trees: a cheap jagged cone, darker
function coneSpruce(seed) {
  const r = rng(seed), parts = [];
  for (let i = 0; i < 9; i++) {
    const k = i / 8, rad = (1 - k) * .3 + .02, h = .22 * (1 - k * .5);
    const cone = new THREE.ConeGeometry(rad, h, 14, 2, true), p = cone.attributes.position;
    for (let v = 0; v < p.count; v++) { const x = p.getX(v), z = p.getZ(v), a = Math.atan2(z, x), l = 1 + .3 * Math.sin(a * 6 + i * 1.7) + (r() - .5) * .2; p.setXYZ(v, x * l, p.getY(v), z * l); }
    cone.translate(0, .08 + k * .82 + h / 2, 0); parts.push(cone.toNonIndexed());
  }
  const g = mergeBufferGeometries(parts); g.computeVertexNormals();
  g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(g.attributes.position.count * 2).fill(.5), 2));
  return g;
}
function farMaterial(U) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide, uniforms: U,
    vertexShader: `varying vec3 vP, vN, vL; void main(){ vec4 w = modelMatrix * instanceMatrix * vec4(position, 1.); vP = w.xyz; vL = position;
      vN = normalize(mat3(modelMatrix * instanceMatrix) * normal); gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: GLSL_NOISE + COMMON + `varying vec3 vP, vN, vL;
      void main(){ vec3 n = normalize(vN); if (!gl_FrontFacing) n = -n; float dist = length(vP - cam);
        float snow = smoothstep(.2, .7, n.y + .3 * (vnoise(vL.xz * 40. + vL.y * 20.) - .5)) * .7;
        vec3 alb = mix(vec3(.015, .024, .019), vec3(.78, .83, .92), snow);
        vec3 c = alb * (amb * (.45 + .55 * max(n.y, 0.)) + lcol * max(dot(n, ldir), 0.) * .7);
        gl_FragColor = vec4(haze(c, vP, dist), 1.); }`
  });
}
function plantSpruces(scene, U) {
  const r = rng(11), tex = needleTexture();
  const nearM = spruceMaterial(U, tex), farM = farMaterial(U);
  const nearG = [spruceGeometry(1), spruceGeometry(2), spruceGeometry(3)], farG = [coneSpruce(4), coneSpruce(5)];
  const near = [], far = [];
  for (let i = 0; i < 13; i++) near.push([14 + (r() - .5) * 70, -(178 + r() * 80), 12 + r() * 14]);        // the knoll
  for (let i = 0; i < 22; i++) { const s = r() < .5 ? -1 : 1; near.push([s * (28 + r() * 150), -(20 + r() * 260), 5 + r() * 12]); }
  for (let i = 0; i < 2600; i++) {                                                                        // the forest edges
    const s = r() < .5 ? -1 : 1, d = 240 + r() * 900, x = s * (140 + r() * 900) + (r() - .5) * 120;
    if (Math.abs(x) < 120 + d * .25 && d < 700) continue;
    far.push([x, -d, 9 + r() * 15]);
  }
  const m = new THREE.Matrix4(), q = new THREE.Quaternion(), v = new THREE.Vector3(), sc = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0);
  const place = (list, geoms, mat) => geoms.forEach((g, gi) => {
    const mine = list.filter((_, i) => i % geoms.length === gi), im = new THREE.InstancedMesh(g, mat, mine.length);
    mine.forEach(([x, z, h], i) => { q.setFromAxisAngle(Y, r() * 6.28); const w = h * (.75 + r() * .3);
      m.compose(v.set(x, base(x, z) - .3, z), q, sc.set(w, h, w)); im.setMatrixAt(i, m); });
    im.frustumCulled = false; scene.add(im);
  });
  place(near, nearG, nearM); place(far, farG, farM);
}

// ------------------------------------------------------------------ the shot
export async function build({ scene, camera, fin, bloom }) {
  const U = { amb: { value: new THREE.Color(0.0085, 0.0125, 0.020) }, cam: { value: new THREE.Vector3() }, t: { value: 0 },
    fogc: { value: new THREE.Color(0.010, 0.016, 0.026) }, ldir: { value: LDIR }, lcol: { value: new THREE.Color(0.011, 0.0135, 0.019) } };
  const sky = await makeSky(AZ, { glow: 0.13, starGain: 1.7, air: [0.0055, 0.0085, 0.0145] });
  scene.add(sky.group);
  const tg = terrainGeometry(); log('terrain', tg.attributes.position.count);
  scene.add(new THREE.Mesh(tg, snowMaterial(U)));
  plantSpruces(scene, U);
  { // a koliba on the left slope: a warm window, smoke rising (a soft glow, it is far)
    const hx = -48, hz = -275, hy = base(hx, hz);
    const hut = new THREE.Mesh(new THREE.BoxGeometry(7, 3.2, 5), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.0012, 0.0013, 0.0016) }));
    hut.position.set(hx, hy + 1.4, hz); hut.rotation.y = .4; scene.add(hut);
    const roof = new THREE.Mesh(new THREE.ConeGeometry(5.6, 3.2, 4, 1), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.012, 0.016, 0.024) }));
    roof.position.set(hx, hy + 4.4, hz); roof.rotation.y = .4 + Math.PI / 4; roof.scale.set(1, 1, .8); scene.add(roof);
    const win = new THREE.Mesh(new THREE.PlaneGeometry(.9, .7), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 1.0, 0.35) }));
    win.position.set(hx + 1.2, hy + 1.6, hz + 2.55); win.rotation.y = .4; scene.add(win);
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ color: new THREE.Color(0.25, 0.11, 0.035), blending: THREE.AdditiveBlending, depthWrite: false,
      map: (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'); const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
        gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })() }));
    glow.position.set(hx + 1.2, hy + 1.8, hz + 3); glow.scale.set(14, 14, 1); scene.add(glow);
  }
  camera.fov = 76; camera.near = .05; camera.far = 120000; camera.updateProjectionMatrix();
  fin.uniforms.expo.value = 8.0; fin.uniforms.grain.value = .022; fin.uniforms.vig.value = .32;
  bloom.strength = .5; bloom.radius = .45; bloom.threshold = .5;
  return {
    render(t) {
      // walking ~0.95 m/s beside the trail, a soft step bob; the gaze lifts from the prints to the sky
      const d = 0.95 * t;
      const x = trailX(d) - .5, z = -d;
      const ph = t / 0.82 * Math.PI;
      const y = base(x, z) + EYE + .022 * Math.abs(Math.sin(ph)) - .011;
      camera.position.set(x + .012 * Math.sin(ph), y, z);
      const pitch = lerp(-24, 17, sm(1.2, 8.8, t)) * Math.PI / 180, yaw = (-3 + 1.5 * Math.sin(t * .25)) * Math.PI / 180;
      camera.rotation.order = 'YXZ'; camera.rotation.set(pitch, -yaw, .004 * Math.sin(ph * .5));
      camera.updateMatrixWorld();
      U.cam.value.copy(camera.position); U.t.value = t;
      sky.group.position.copy(camera.position);
      sky.update(t);
    }
  };
}
