// Портрети 14 зондів для колекції гри «Політ зорі»: знімаємо моделі з events.js -> planetarium/gra/tex/probes.webp (7 × 2 клітинки по 200)
//   NODE_PATH=$(npm root -g) node scenes/gra/probes.js <тека з three@0.147.0/package> [файл для перегляду .png]
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), http = require('http');
const D = path.resolve(__dirname, '../../../../planetarium/gra'), THREE_DIR = path.resolve(process.argv[2]);
(async () => {
  const srv = http.createServer((q, r) => { const f = path.join(D, q.url === '/' ? 'index.html' : q.url.split('?')[0]); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0, '127.0.0.1'); await new Promise(r => srv.on('listening', r));
  const br = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'] }), p = await br.newPage(); p.on('pageerror', e => console.log('ERR', e.message));
  await p.route('**/cdn.jsdelivr.net/**', r => r.fulfill({ path: THREE_DIR + '/build/three.min.js', contentType: 'text/javascript' })); await p.route('**/fonts.g*/**', r => r.abort());
  await p.goto(`http://127.0.0.1:${srv.address().port}/`); await p.waitForFunction(() => !document.getElementById('go').disabled || window.gra, null, { timeout: 60000 }); await p.waitForTimeout(2500); await p.evaluate(() => gra.stop());
  const [webp, png] = await p.evaluate(() => {
    const N = 200, SS = 2, o = document.createElement('canvas'); o.width = N * 7; o.height = N * 2; const g = o.getContext('2d'); g.imageSmoothingQuality = 'high';
    for (const k of S.children) if (!k.isLight) k.visible = false; S.background = new THREE.Color(0); R.setPixelRatio(1); R.setSize(N * SS, N * SS, false); lamp.intensity = 0; sun.intensity = 2.1; const rim = new THREE.DirectionalLight(0x8fb8ff, 1); rim.position.set(-1, .2, -.6); S.add(rim);
    const c = new THREE.PerspectiveCamera(24, 1, .1, 60);
    PROBES.forEach((q, i) => {
      const b = setProbe(q.id); prbG.visible = true; b.l.visible = false; prbG.position.set(0, 0, 0); prbG.scale.setScalar(1); prbG.rotation.set(.42, q.id === 'web' ? .55 : q.id === 'mes' ? 2.1 : -.62, .18); prbG.updateMatrixWorld(true);
      const B = new THREE.Box3().setFromObject(b.o), v = B.getCenter(new THREE.Vector3()), r = B.getSize(new THREE.Vector3()); c.position.set(v.x, v.y, v.z + Math.max(r.x, r.y) * .56 / Math.tan(.2094) + r.z / 2); c.lookAt(v); c.updateMatrixWorld(); R.render(S, c);
      const t = document.createElement('canvas'); t.width = t.height = N; const e = t.getContext('2d', { willReadFrequently: true }); e.imageSmoothingQuality = 'high'; e.drawImage(R.domElement, 0, 0, N, N);
      // тло прозоре: альфа — з окремого знімка на білому
      S.background = new THREE.Color(1, 1, 1); R.render(S, c); const w = document.createElement('canvas'); w.width = w.height = N; const h = w.getContext('2d', { willReadFrequently: true }); h.imageSmoothingQuality = 'high'; h.drawImage(R.domElement, 0, 0, N, N); S.background = new THREE.Color(0);
      const I = e.getImageData(0, 0, N, N), J = h.getImageData(0, 0, N, N); for (let j = 0; j < I.data.length; j += 4) { const a = 255 - Math.max(0, Math.min(J.data[j] - I.data[j], J.data[j + 1] - I.data[j + 1], J.data[j + 2] - I.data[j + 2])); if (a > 6) for (let m = 0; m < 3; m++) I.data[j + m] = Math.min(255, I.data[j + m] * 255 / a); I.data[j + 3] = a > 6 ? a : 0; } e.putImageData(I, 0, 0); g.drawImage(t, i % 7 * N, (i / 7 | 0) * N);
    });
    const u = o.toDataURL('image/webp', .9), z = document.createElement('canvas'); z.width = o.width; z.height = o.height; const y = z.getContext('2d'); y.fillStyle = '#0a1020'; y.fillRect(0, 0, z.width, z.height); y.drawImage(o, 0, 0); return [u, z.toDataURL()];
  });
  fs.writeFileSync(path.join(D, 'tex', 'probes.webp'), Buffer.from(webp.split(',')[1], 'base64')); if (process.argv[3]) fs.writeFileSync(process.argv[3], Buffer.from(png.split(',')[1], 'base64'));
  await br.close(); srv.close(); console.log('ok');
})();
