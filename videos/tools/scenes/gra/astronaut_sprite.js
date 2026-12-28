// Космонавт Небозводу зі спини для гри «Політ зорі»: 16 кадрів вільного польоту на прозорому тлі -> planetarium/gra/tex/astro.webp
//   NODE_PATH=$(npm root -g) node scenes/gra/astronaut_sprite.js <тека з three@0.147.0/package>
// Вигляд космонавта (astronaut-v1) не змінюємо — лише знімаємо.
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const TOOLS = path.resolve(__dirname, '../..'), OUT = path.resolve(TOOLS, '../../planetarium/gra/tex/astro.webp'), THREE_DIR = path.resolve(process.argv[2]);
(async () => {
  const br = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'] }), p = await br.newPage();
  p.on('pageerror', e => console.log('ERR', e.message));
  await p.setContent('<canvas id="c"></canvas>');
  for (const f of [path.join(THREE_DIR, 'build/three.min.js'), path.join(TOOLS, 'characters/emblem.js'), path.join(TOOLS, 'characters/astronaut.js')]) await p.addScriptTag({ path: f });
  const url = await p.evaluate(async () => {
    const T = THREE, N = 256, SS = 2, ren = new T.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true, alpha: true, preserveDrawingBuffer: true });
    ren.setPixelRatio(1); ren.setSize(N * SS, N * SS); ren.outputEncoding = T.sRGBEncoding; ren.toneMapping = T.ACESFilmicToneMapping; ren.toneMappingExposure = .82; ren.shadowMap.enabled = true; ren.shadowMap.type = T.PCFSoftShadowMap; ren.setClearColor(0, 0);
    const S = new T.Scene(), a = window.__makeAstronaut(T); await a.ready; S.add(a.group);
    const sun = new T.Vector3(.75, .75, .8); S.environment = window.__astronautEnv(T, ren, { warm: new T.Vector3(0, .2, -1) });
    const key = a.light(0xfff1dc, 2.3, sun), fill = a.light(0x7fa6e0, .6, new T.Vector3(-.7, -.3, .4)); S.add(key, key.target, fill, fill.target, new T.HemisphereLight(0x8aa4d8, 0x203048, .35)); a.rim.color.value.setRGB(.7, .5, .3);
    const cam = new T.PerspectiveCamera(26, 1, .1, 50); cam.position.set(0, .55, 5.6); cam.lookAt(0, -.12, 0);
    const o = document.createElement('canvas'); o.width = o.height = N * 4; const g = o.getContext('2d'); g.imageSmoothingQuality = 'high';
    for (let i = 0; i < 16; i++) { a.pose(2 + i * .12); a.group.rotation.set(-.22, 0, 0); a.group.updateMatrixWorld(true); a.aim(); ren.render(S, cam); g.drawImage(ren.domElement, (i % 4) * N, (i >> 2) * N, N, N); }
    return o.toDataURL('image/webp', .9);
  });
  fs.writeFileSync(OUT, Buffer.from(url.split(',')[1], 'base64')); console.log(OUT, fs.statSync(OUT).size); await br.close();
})();
