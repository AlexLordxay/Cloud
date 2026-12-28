// Зображення 44 медалей гри «Політ зорі»: метал, емаль і рельєфний символ, освітлені студійним світлом -> planetarium/gra/tex/medals.webp
//   NODE_PATH=$(npm root -g) node scenes/gra/medals.js <тека з three@0.147.0/package>
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
const D = path.resolve(__dirname, '../../../../planetarium/gra'), THREE_DIR = path.resolve(process.argv[2]);
(async () => {
  const br = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'] }), p = await br.newPage(); p.on('pageerror', e => console.log('ERR', e.message));
  await p.setContent('<canvas id="c"></canvas>'); await p.addScriptTag({ path: THREE_DIR + '/build/three.min.js' }); await p.addScriptTag({ content: fs.readFileSync(D + '/data.js', 'utf8') + '\n' + fs.readFileSync(D + '/medals.js', 'utf8').replace('"use strict";', '') });
  const url = await p.evaluate(() => {
    const T = THREE, N = 512, CELL = 176, COL = 8, ren = new T.WebGLRenderer({ canvas: document.getElementById('c'), antialias: true, alpha: true, preserveDrawingBuffer: true }); ren.setPixelRatio(1); ren.setSize(CELL * 2, CELL * 2); ren.outputEncoding = T.sRGBEncoding; ren.toneMapping = T.ACESFilmicToneMapping; ren.toneMappingExposure = 1.15; ren.setClearColor(0, 0);
    // студія: темна кімната з кількома світлими панелями — від них і блищить метал
    const st = new T.Scene(); st.background = new T.Color(0x10131c); const pan = (x, y, z, w, h, c, k) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(c).multiplyScalar(k), side: T.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); st.add(m); };
    pan(-5, 6, 5, 6, 3, 0xffffff, 9); pan(6, 2, 4, 2, 7, 0xfff0d8, 4); pan(-6, -2, 3, 1.4, 6, 0xbcd4ff, 3); pan(0, -6, 4, 8, 2, 0x8fa8d8, 1.2); pan(1, 7, -1, 7, 2, 0xffffff, 4);
    const env = new T.PMREMGenerator(ren).fromScene(st, .015).texture, S = new T.Scene(); S.environment = env; const key = new T.DirectionalLight(0xffffff, 1.5); key.position.set(-2, 3, 3); S.add(key);
    const cam = new T.PerspectiveCamera(22, 1, .1, 20); cam.position.set(0, 0, 5.75); const cv = (n = N) => { const c = document.createElement('canvas'); c.width = c.height = n; return [c, c.getContext('2d')]; };
    const [out, og] = cv(1); out.width = CELL * COL; out.height = CELL * Math.ceil(MEDALS.length / COL); og.imageSmoothingQuality = 'high';
    const METAL = [[0xe08a48, .30], [0xeef1f6, .24], [0xffc850, .22], [0xf0eaff, .14]], coin = new T.Group(), mat = new T.MeshStandardMaterial({ metalness: 1, roughness: 1, envMapIntensity: 2.3 }), side = new T.MeshStandardMaterial({ metalness: 1, roughness: .35, envMapIntensity: 1.6 });
    const face = new T.Mesh(new T.CircleGeometry(1, 128), mat), edge = new T.Mesh(new T.CylinderGeometry(1, 1, .14, 128, 1, true), side); edge.rotation.x = Math.PI / 2; edge.position.z = -.07; coin.add(face, edge); coin.rotation.set(-.16, .24, 0); S.add(coin);
    for (const m of MEDALS) {
      // висоти: обідок, намистинки, промені на емалі, опуклий символ
      const [hc, h] = cv(), R = N / 2, disc = (r, v) => { h.fillStyle = `rgb(${v},${v},${v})`; h.beginPath(); h.arc(R, R, r * R, 0, 7); h.fill(); }; disc(1, 90); disc(.985, 215); disc(.90, 120); for (let i = 0; i < 60; i++) { const a = i * Math.PI / 30; h.fillStyle = '#e6e6e6'; h.beginPath(); h.arc(R + Math.cos(a) * R * .855, R + Math.sin(a) * R * .855, R * .026, 0, 7); h.fill(); } disc(.80, 190); disc(.765, 70);
      h.save(); h.beginPath(); h.arc(R, R, .765 * R, 0, 7); h.clip(); h.strokeStyle = 'rgba(120,120,120,.55)'; h.lineWidth = 2.2; for (let i = 0; i < 72; i++) { const a = i * Math.PI / 36; h.beginPath(); h.moveTo(R + Math.cos(a) * R * .08, R + Math.sin(a) * R * .08); h.lineTo(R + Math.cos(a) * R * .77, R + Math.sin(a) * R * .77); h.stroke(); } h.restore();
      const icon = (g, col, w, blur) => { g.save(); g.filter = blur ? `blur(${blur}px)` : 'none'; const k = N * .0238; g.translate(R - 12 * k, R - 12 * k); g.scale(k, k); g.lineWidth = w; g.lineCap = g.lineJoin = 'round'; g.strokeStyle = col; g.stroke(new Path2D(m.i)); g.restore(); };
      icon(h, 'rgba(215,215,215,.8)', 2.3, 5); icon(h, '#f2f2f2', 1.6, 2.4);
      const H = h.getImageData(0, 0, N, N).data, [nc, n] = cv(), I = n.createImageData(N, N), at = (x, y) => H[(Math.min(N - 1, Math.max(0, y)) * N + Math.min(N - 1, Math.max(0, x))) * 4]; for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const dx = (at(x - 1, y) - at(x + 1, y)) / 34, dy = (at(x, y + 1) - at(x, y - 1)) / 34, l = Math.hypot(dx, dy, 1), i = (y * N + x) * 4; I.data[i] = (dx / l * .5 + .5) * 255; I.data[i + 1] = (dy / l * .5 + .5) * 255; I.data[i + 2] = (1 / l * .5 + .5) * 255; I.data[i + 3] = 255; } n.putImageData(I, 0, 0);
      // колір: метал усюди, емаль — у полі довкола символу
      const [mc, metal] = METAL[m.m], mcs = '#' + new T.Color(mc).getHexString(), [cc, c] = cv(), [pc, q] = cv(); c.fillStyle = mcs; c.fillRect(0, 0, N, N); const g = c.createRadialGradient(R * .8, R * .7, 0, R, R, R * .78), e = new T.Color(m.c); g.addColorStop(0, '#' + e.clone().lerp(new T.Color(0xffffff), .28).getHexString()); g.addColorStop(.55, m.c); g.addColorStop(1, '#' + e.clone().multiplyScalar(.42).getHexString()); c.fillStyle = g; c.beginPath(); c.arc(R, R, .765 * R, 0, 7); c.fill(); icon(c, 'rgba(0,0,0,.35)', 2.7, 3); icon(c, mcs, 1.75, 0);
      const pr = (r, mt) => `rgb(0,${r * 255 | 0},${mt * 255 | 0})`; q.fillStyle = pr(metal, 1); q.fillRect(0, 0, N, N); q.fillStyle = pr(.30, .15); q.beginPath(); q.arc(R, R, .765 * R, 0, 7); q.fill(); icon(q, pr(metal, 1), 1.75, 0);
      const tx = (k, srgb) => { const t = new T.CanvasTexture(k); if (srgb) t.encoding = T.sRGBEncoding; t.anisotropy = 8; return t; }; mat.map = tx(cc, true); mat.normalMap = tx(nc); mat.roughnessMap = mat.metalnessMap = tx(pc); mat.needsUpdate = true; side.color.set(mc); side.roughness = metal + .1; ren.render(S, cam); og.drawImage(ren.domElement, (m.k % COL) * CELL, (m.k / COL | 0) * CELL, CELL, CELL);
    }
    return out.toDataURL('image/webp', .9);
  });
  fs.writeFileSync(path.join(D, 'tex/medals.webp'), Buffer.from(url.split(',')[1], 'base64')); console.log('ok', fs.statSync(path.join(D, 'tex/medals.webp')).size); await br.close();
})();
