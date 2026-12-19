// «Колядка» — the frame shooter: a tiny local server for scenes/koliadka/web (+ three.js, the sky panorama, generated
// assets in work/koliadka/assets), headless Chromium with SwiftShader WebGL, and a loop that sets the clock and grabs
// the canvas. Every picture is a pure function of (shot, t), so any frame can be redone alone.
//   node scenes/koliadka/shoot.js stills <shot> 0,2.5,5        -> work/koliadka/stills/<shot>_<t>.jpg
//   node scenes/koliadka/shoot.js video  <shot> <t0> <t1> [off] -> work/koliadka/frames/f_<n>.jpg  (n = (t + off) * 30)
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require(require('child_process').execSync('npm root -g').toString().trim() + '/playwright');
const HERE = __dirname, TOOLS = path.resolve(HERE, '..', '..');
const WEB = path.join(HERE, 'web'), THREE_DIR = path.join(TOOLS, 'node_modules', 'three');
const WORK = path.join(TOOLS, 'work', 'koliadka'), ASSETS = path.join(WORK, 'assets');
const W = +(process.env.KW || 1080), H = +(process.env.KH || 1920), FPS = 30;
const TYPES = { '.html': 'text/html', '.js': 'application/javascript', '.jpg': 'image/jpeg', '.png': 'image/png', '.bin': 'application/octet-stream', '.json': 'application/json' };
const [mode, shot, a, b, off] = process.argv.slice(2);

function serve() {
  const roots = [['/three/', THREE_DIR], ['/assets/', ASSETS], ['/sky/', path.join(TOOLS, 'data', 'sky')], ['/', WEB]];
  return new Promise(res => {
    const srv = http.createServer((rq, rs) => {
      const u = decodeURIComponent(rq.url.split('?')[0]);
      for (const [pre, dir] of roots) {
        if (!u.startsWith(pre)) continue;
        const f = path.join(dir, u.slice(pre.length) || 'index.html');
        if (!f.startsWith(dir) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) break;
        rs.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
        return fs.createReadStream(f).pipe(rs);
      }
      rs.writeHead(404); rs.end();
    }).listen(0, '127.0.0.1', () => res(srv));
  });
}

(async () => {
  const srv = await serve();
  const br = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--disable-gpu-watchdog'] });
  const p = await br.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  p.on('pageerror', e => console.log('pageerror:', e.message));
  p.on('console', m => console.log('[page]', m.text().slice(0, 400)));
  await p.goto(`http://127.0.0.1:${srv.address().port}/index.html?shot=${shot}&w=${W}&h=${H}`);
  await p.waitForFunction(() => window.K && window.K.ready, null, { timeout: 600000, polling: 200 });
  const grab = async t => {
    const url = await p.evaluate(t => { window.K.render(t); return window.K.canvas.toDataURL('image/jpeg', 0.95); }, t);
    return Buffer.from(url.split(',')[1], 'base64');
  };
  if (mode === 'stills') {
    const dir = path.join(WORK, 'stills'); fs.mkdirSync(dir, { recursive: true });
    for (const t of String(a).split(',').map(Number)) {
      const s = Date.now();
      fs.writeFileSync(path.join(dir, `${shot}_${t}.jpg`), await grab(t));
      console.log('still', shot, t, ((Date.now() - s) / 1000).toFixed(1) + ' s');
    }
  } else {
    const dir = path.join(WORK, 'frames'); fs.mkdirSync(dir, { recursive: true });
    const o = +(off || 0), n0 = Math.round((+a + o) * FPS), n1 = Math.round((+b + o) * FPS), s = Date.now();
    for (let n = n0; n < n1; n++) {
      fs.writeFileSync(path.join(dir, `f_${String(n).padStart(5, '0')}.jpg`), await grab(n / FPS - o));
      if ((n - n0) % 60 === 0) console.log('frame', n, '/', n1, ((Date.now() - s) / 1000 / (n - n0 + 1)).toFixed(2), 's/frame');
    }
  }
  await br.close(); srv.close();
})();
