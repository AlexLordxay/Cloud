// «Колядка» — the shared core: renderer, HDR composer (scene → bloom → a filmic finish), the real sky (Milky Way
// panorama + catalogue stars placed for Chornohora, 24.12.2026 19:00), small noise helpers. Each shot is a module
// web/shot_<name>.js exporting build(ctx) -> { render(t) } (t in seconds, the picture a pure function of t).
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

const Q = new URLSearchParams(location.search);
export const W = +Q.get('w') || 1080, H = +Q.get('h') || 1920;
export const log = (...a) => console.log('[k]', ...a);

// ------------------------------------------------------------------ GLSL pieces shared by the shots
export const GLSL_NOISE = /* glsl */`
float hash12(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
float hash13(vec3 p3){ p3 = fract(p3 * .1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }
vec2 hash22(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973)); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.xx + p3.yz) * p3.zy); }
float vnoise(vec2 p){ vec2 i = floor(p), f = fract(p); vec2 u = f * f * (3. - 2. * f);
  return mix(mix(hash12(i), hash12(i + vec2(1, 0)), u.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), u.x), u.y); }
float vnoise3(vec3 p){ vec3 i = floor(p), f = fract(p); vec3 u = f * f * (3. - 2. * f);
  return mix(mix(mix(hash13(i), hash13(i + vec3(1,0,0)), u.x), mix(hash13(i + vec3(0,1,0)), hash13(i + vec3(1,1,0)), u.x), u.y),
             mix(mix(hash13(i + vec3(0,0,1)), hash13(i + vec3(1,0,1)), u.x), mix(hash13(i + vec3(0,1,1)), hash13(i + vec3(1,1,1)), u.x), u.y), u.z); }
float fbm(vec2 p, int o){ float v = 0., a = .5; for (int i = 0; i < 8; i++){ if (i >= o) break; v += a * vnoise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= .5; } return v; }
float fbm3(vec3 p, int o){ float v = 0., a = .5; for (int i = 0; i < 8; i++){ if (i >= o) break; v += a * vnoise3(p); p = p * 2.03 + vec3(.31, -.17, .23); a *= .5; } return v; }
`;

// the same value noise in JS (for geometry): identical hash so CPU and GPU agree where it matters
function fract(x) { return x - Math.floor(x); }
export function hash12(x, y) {
  let a = fract(x * .1031), b = fract(y * .1031), c = fract(x * .1031);
  const d = a * (b + 33.33) + b * (c + 33.33) + c * (a + 33.33);
  a += d; b += d; c += d;
  return fract((a + b) * c);
}
export function vnoise(x, y) {
  const ix = Math.floor(x), iy = Math.floor(y), fx = x - ix, fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx), uy = fy * fy * (3 - 2 * fy);
  const a = hash12(ix, iy), b = hash12(ix + 1, iy), c = hash12(ix, iy + 1), d = hash12(ix + 1, iy + 1);
  return (a + (b - a) * ux) * (1 - uy) + (c + (d - c) * ux) * uy;
}
export function fbm(x, y, o = 5) {
  let v = 0, a = .5;
  for (let i = 0; i < o; i++) { v += a * vnoise(x, y); const nx = 1.6 * x - 1.2 * y, ny = 1.2 * x + 1.6 * y; x = nx; y = ny; a *= .5; }
  return v;
}
export function ridged(x, y, o = 6) {
  let v = 0, a = .5, w = 1, tot = 0;
  for (let i = 0; i < o; i++) {
    let n = 1 - Math.abs(vnoise(x, y) * 2 - 1); n = n * n * w; w = Math.min(1, n * 1.6);
    v += n * a; tot += a; const nx = 1.6 * x - 1.2 * y, ny = 1.2 * x + 1.6 * y; x = nx + 3.1; y = ny - 1.7; a *= .5;
  }
  return v / tot;
}
export const sm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export const lerp = (a, b, k) => a + (b - a) * k;
export function rng(seed) { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; }

// ------------------------------------------------------------------ the real sky
// world: x right, y up, -z forward along the heading `az` (degrees from north, east positive)
export async function makeSky(az, opts = {}) {
  const info = await (await fetch('/assets/sky.json')).json();
  const a = az * Math.PI / 180;
  const R = [Math.cos(a), -Math.sin(a), 0], F = [Math.sin(a), Math.cos(a), 0];
  // B: world -> enu (columns are the images of the world axes)
  const B = new THREE.Matrix3().set(R[0], 0, -F[0], R[1], 0, -F[1], R[2], 1, -F[2]);
  const M = new THREE.Matrix3().fromArray(info.eq2enu.flat()).transpose();      // fromArray is column-major
  const G = new THREE.Matrix3().fromArray(info.eq2gal.flat()).transpose();
  const Mt = M.clone().transpose();
  const w2g = new THREE.Matrix3().multiplyMatrices(G, new THREE.Matrix3().multiplyMatrices(Mt, B));
  const eq2w = new THREE.Matrix3().multiplyMatrices(B.clone().transpose(), M);
  const mw = await new THREE.TextureLoader().loadAsync('/assets/mw.jpg');
  mw.encoding = THREE.sRGBEncoding; mw.minFilter = THREE.LinearMipmapLinearFilter; mw.anisotropy = 8;
  const group = new THREE.Group();
  const RAD = 90000;
  const dome = new THREE.Mesh(new THREE.SphereGeometry(RAD, 96, 48), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false,
    uniforms: { mw: { value: mw }, w2g: { value: w2g }, glow: { value: opts.glow ?? 0.05 }, air: { value: new THREE.Color(...(opts.air || [0.010, 0.016, 0.022])) }, k: { value: 1 } },
    vertexShader: `varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); gl_Position.z = gl_Position.w; }`,
    fragmentShader: `uniform sampler2D mw; uniform mat3 w2g; uniform float glow, k; uniform vec3 air; varying vec3 vD;
      void main(){ vec3 d = normalize(vD); vec3 g = w2g * d;
        float l = atan(g.y, g.x), b = asin(clamp(g.z, -1., 1.));
        vec2 uv = vec2(fract(.5 - l / 6.2831853), .5 + b / 3.1415927);
        vec3 c = texture2D(mw, uv).rgb;
        c = mix(vec3(dot(c, vec3(.3, .55, .15))), c, .55);              // the photo's colours, a little calmer
        c = pow(max(c - .02, 0.), vec3(1.6)) * glow * 1.3;
        float alt = asin(clamp(d.y, -1., 1.));
        c += air * (exp(-max(alt, 0.) / .16) * .9 + .1) + vec3(.002, .0035, .004) * exp(-max(alt, 0.) / .07);   // airglow low down
        gl_FragColor = vec4(c * k, 1.); }`
  }));
  dome.renderOrder = -10; group.add(dome);
  // the stars
  const buf = new Float32Array(await (await fetch('/assets/stars.bin')).arrayBuffer());
  const n = buf.length / 7, pos = new Float32Array(n * 3), col = new Float32Array(n * 3), fl = new Float32Array(n);
  const v = new THREE.Vector3();
  for (let i = 0; i < n; i++) {
    v.set(buf[i * 7], buf[i * 7 + 1], buf[i * 7 + 2]).applyMatrix3(eq2w).multiplyScalar(RAD * 0.95);
    pos.set([v.x, v.y, v.z], i * 3); col.set([buf[i * 7 + 4], buf[i * 7 + 5], buf[i * 7 + 6]], i * 3); fl[i] = buf[i * 7 + 3];
  }
  const sg = new THREE.BufferGeometry();
  sg.setAttribute('position', new THREE.BufferAttribute(pos, 3)); sg.setAttribute('color', new THREE.BufferAttribute(col, 3));
  sg.setAttribute('flux', new THREE.BufferAttribute(fl, 1));
  const stars = new THREE.Points(sg, new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true,
    uniforms: { gain: { value: opts.starGain ?? 1.0 }, t: { value: 0 }, k: { value: 1 }, px: { value: H / 1920 } },
    vertexShader: `attribute float flux; varying vec3 vC; varying float vF; uniform float gain, t, k, px;
      void main(){ vec4 mv = modelViewMatrix * vec4(position, 1.); gl_Position = projectionMatrix * mv; gl_Position.z = gl_Position.w * .99999;
        float alt = normalize(position).y;
        float ext = exp(-.25 / max(alt + .03, .02));                       // extinction low over the horizon
        float tw = 1. + .25 * sin(t * (7. + fract(position.x * 13.7) * 9.) + position.y);   // a gentle twinkle
        float f = pow(flux * gain, .78) * .55 * ext * mix(1., tw, smoothstep(.0, .4, 1. - alt)) * k;
        vF = f; vC = color;
        gl_PointSize = (1.6 + 2.2 * sqrt(min(f, 40.))) * px; }`,
    fragmentShader: `varying vec3 vC; varying float vF;
      void main(){ vec2 q = gl_PointCoord * 2. - 1.; float r2 = dot(q, q); if (r2 > 1.) discard;
        float g = exp(-r2 * 5.5); gl_FragColor = vec4(vC * vF * g * .9, 1.); }`
  }));
  stars.renderOrder = -9; group.add(stars);
  return { group, dome, stars, w2g, eq2w, info,
    update(t, k = 1) { stars.material.uniforms.t.value = t; stars.material.uniforms.k.value = k; dome.material.uniforms.k.value = k; } };
}

// ------------------------------------------------------------------ renderer + post
const FinishShader = {
  uniforms: { tDiffuse: { value: null }, expo: { value: 1 }, t: { value: 0 }, grain: { value: 0.018 }, vig: { value: 0.28 }, res: { value: new THREE.Vector2(W, H) }, lift: { value: 0.0 } },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform float expo, t, grain, vig, lift; uniform vec2 res; varying vec2 vUv;
    vec3 fit(vec3 v){ vec3 a = v * (v + .0245786) - .000090537; vec3 b = v * (.983729 * v + .4329510) + .238081; return a / b; }
    vec3 aces(vec3 c){ const mat3 I = mat3(.59719, .07600, .02840, .35458, .90834, .13383, .04823, .01566, .83777);
      const mat3 O = mat3(1.60475, -.10208, -.00327, -.53108, 1.10813, -.07276, -.07367, -.00605, 1.07602);
      return clamp(O * fit(I * c), 0., 1.); }
    float h(vec2 p){ vec3 p3 = fract(vec3(p.xyx) * .1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
    void main(){ vec3 c = texture2D(tDiffuse, vUv).rgb * expo / .6;
      vec2 q = vUv - .5; q.x *= res.x / res.y; c *= 1. - vig * dot(q, q) * 2.2;
      c = aces(c); c = pow(c, vec3(1. / 2.2)); c = c * (1. - lift) + lift;
      float n = h(vUv * res + fract(t * 7.13) * 917.) + h(vUv * res * 1.7 + fract(t * 3.71) * 311.) - 1.;
      c += n * grain; gl_FragColor = vec4(c, 1.); }`
};

export async function start(name) {
  const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(1); renderer.setSize(W, H);
  renderer.outputEncoding = THREE.LinearEncoding; renderer.toneMapping = THREE.NoToneMapping;
  document.body.appendChild(renderer.domElement);
  const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: 4 });
  const composer = new EffectComposer(renderer, rt);
  const camera = new THREE.PerspectiveCamera(60, W / H, 0.05, 200000);
  const scene = new THREE.Scene();
  const rp = new RenderPass(scene, camera); composer.addPass(rp);
  const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), 0.6, 0.55, 0.9); composer.addPass(bloom);
  const fin = new ShaderPass(FinishShader); composer.addPass(fin);
  const ctx = { THREE, renderer, scene, camera, composer, bloom, fin, W, H };
  let mod, shot;
  try { mod = await import(`./shot_${name}.js`); shot = await mod.build(ctx); }
  catch (e) { log('FAILED', name, String(e && e.stack || e)); throw e; }
  window.K = {
    canvas: renderer.domElement, ready: true,
    render(t) { fin.uniforms.t.value = t; shot.render(t); composer.render(); }
  };
  log('ready', name);
}
