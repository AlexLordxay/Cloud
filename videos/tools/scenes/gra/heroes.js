// Портрети героїв для майстерні гри «Політ зорі»: знімаємо самих героїв гри на чорному -> planetarium/gra/tex/skin_*.webp
//   NODE_PATH=$(npm root -g) node scenes/gra/heroes.js <тека з three@0.147.0/package>
const { chromium } = require('playwright'), fs = require('fs'), path = require('path'), http = require('http');
const D = path.resolve(__dirname, '../../../../planetarium/gra'), THREE_DIR = path.resolve(process.argv[2]);
(async () => {
  const srv = http.createServer((q, r) => { const f = path.join(D, q.url === '/' ? 'index.html' : q.url.split('?')[0]); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : 'application/octet-stream' }); fs.createReadStream(f).pipe(r); }).listen(0, '127.0.0.1'); await new Promise(r => srv.on('listening', r));
  const br = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader'] }), p = await br.newPage(); p.on('pageerror', e => console.log('ERR', e.message));
  await p.route('**/cdn.jsdelivr.net/**', r => r.fulfill({ path: THREE_DIR + '/build/three.min.js', contentType: 'text/javascript' })); await p.route('**/fonts.g*/**', r => r.abort());
  await p.goto(`http://127.0.0.1:${srv.address().port}/`); await p.waitForFunction(() => !document.getElementById('go').disabled, null, { timeout: 60000 }); await p.evaluate(() => gra.stop());
  for (const id of await p.evaluate(() => SKINS.map(s => s.id))) {
    const url = await p.evaluate(id => {
      const N = 184, SS = 2; for (const o of S.children) if (!o.isLight) o.visible = false; S.background = new THREE.Color(0); R.setPixelRatio(1); R.setSize(N * SS, N * SS, false);
      const c = new THREE.PerspectiveCamera(23, 1, .1, 60); c.position.set(-1.3, 2.1, 7.6); c.lookAt(id === 'soul' || id === 'astro' ? .12 : 0, id === 'astro' ? -.3 : -.12, 0); c.updateMatrixWorld(); cam.quaternion.copy(c.quaternion);
      setHero(id); const t = 2.35; for (const h of hist) h[0] = h[1] = 0; const pl = !!HR.plane; orb.visible = pl; hero.visible = !pl; halo.visible = tail.visible = true; lamp.position.set(0, .6, 2.4); lamp.intensity = 0;
      if (pl) { orb.position.set(0, 0, 0); orb.quaternion.copy(c.quaternion); orb.scale.setScalar(HR.plane / 1.9 * (id === 'astro' ? .95 : 1.1)); orb.material.uniforms.k.value = 1; orb.material.uniforms.f.value = 4; } else { hero.position.set(0, 0, 0); hero.scale.setScalar(id === 'hole' ? .82 : 1.12); heroStep(t); }
      halo.position.set(0, 0, -.5); halo.scale.setScalar(5); halo.material.opacity = .4 * (HR.haloK || 1); drawTail(t, 0); R.render(S, c);
      const o = document.createElement('canvas'); o.width = o.height = N; const g = o.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(R.domElement, 0, 0, N, N); const I = g.getImageData(0, 0, N, N), d = I.data; for (let i = 0; i < d.length; i += 4) { const m = Math.max(d[i], d[i + 1], d[i + 2]); if (m) { const k = 255 / m; d[i] *= k; d[i + 1] *= k; d[i + 2] *= k; } d[i + 3] = m; } g.putImageData(I, 0, 0); return o.toDataURL('image/webp', .9);
    }, id);
    fs.writeFileSync(path.join(D, 'tex', `skin_${id}.webp`), Buffer.from(url.split(',')[1], 'base64'));
  }
  for (const id of await p.evaluate(() => SHIPS.map(s => s.id))) {
    const url = await p.evaluate(id => {
      const N = 184, SS = 2; for (const o of S.children) if (!o.isLight) o.visible = false; S.background = new THREE.Color(0); R.setSize(N * SS, N * SS, false); lamp.intensity = 0;
      const c = new THREE.PerspectiveCamera(26, 1, .1, 60); c.position.set(-3.4, 3.4, 6.2); c.lookAt(0, -.1, .1); c.updateMatrixWorld(); setShip(id); shipG.visible = true; shipG.position.set(0, 0, 0); shipG.rotation.set(0, 0, id === 'sail' ? 0 : -.12); shipG.scale.setScalar(id === 'sail' ? 1.05 : 1.08); shipB[id].j.forEach(q => q.scale.setScalar(q.userData.s)); R.render(S, c);
      const o = document.createElement('canvas'); o.width = o.height = N; const g = o.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(R.domElement, 0, 0, N, N); const I = g.getImageData(0, 0, N, N), d = I.data; for (let i = 0; i < d.length; i += 4) { const m = Math.max(d[i], d[i + 1], d[i + 2]); if (m) { const k = 255 / m; d[i] *= k; d[i + 1] *= k; d[i + 2] *= k; } d[i + 3] = m; } g.putImageData(I, 0, 0); return o.toDataURL('image/webp', .9);
    }, id);
    fs.writeFileSync(path.join(D, 'tex', `ship_${id}.webp`), Buffer.from(url.split(',')[1], 'base64'));
  }
  await br.close(); srv.close(); console.log('ok');
})();
