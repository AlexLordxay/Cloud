// сервер, браузер і шрифти для перевірок гри
const { chromium } = require('playwright'), http = require('http'), fs = require('fs'), path = require('path');
const D = process.env.SITE || path.resolve(__dirname, '../site'), SC = process.env.SHOTS || require('os').tmpdir(), THREE_DIR = process.env.THREE, FONTS_DIR = process.env.FONTS || '';      // THREE — тека three@0.147.0/package, FONTS — node_modules/@fontsource, SHOTS — куди класти знімки
const TY = { '.html': 'text/html', '.js': 'text/javascript', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.mp3': 'audio/mpeg', '.json': 'application/json' };
exports.SC = SC;
// справжні шрифти сайту з локальних пакетів
let FC = null; const FONTS = () => { if (FC) return FC; const b = FONTS_DIR + '/', R = { cyrillic: 'U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116', latin: 'U+0000-00FF,U+2000-206F,U+2190-21FF,U+2212' }; FC = ''; if (FONTS_DIR) for (const [n, d, w, s] of [['Unbounded', 'unbounded', 400, 'normal'], ['Unbounded', 'unbounded', 600, 'normal'], ['Commissioner', 'commissioner', 400, 'normal'], ['Commissioner', 'commissioner', 500, 'normal'], ['Commissioner', 'commissioner', 600, 'normal'], ['Cormorant', 'cormorant', 700, 'italic']]) for (const k in R) { const f = `${b}${d}/files/${d}-${k}-${w}-${s}.woff2`; if (fs.existsSync(f)) FC += `@font-face{font-family:${n};font-weight:${w};font-style:${s};unicode-range:${R[k]};src:url(data:font/woff2;base64,${fs.readFileSync(f).toString('base64')}) format('woff2')}`; else console.log('нема', f); } return FC; };
exports.open = async (vp = { width: 390, height: 844 }, saved, src) => {
  const srv = http.createServer((q, r) => { let u = q.url.split('?')[0]; if (u === '/') u = '/index.html'; const f = path.join(D, u); if (!fs.existsSync(f)) { console.log('404', u); r.writeHead(404); return r.end(); } r.writeHead(200, { 'Content-Type': TY[path.extname(f)] || 'x/x' }); fs.createReadStream(f).pipe(r); }).listen(0, '127.0.0.1'); await new Promise(r => srv.on('listening', r));
  const br = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'] }), p = await br.newPage({ viewport: vp });
  p.on('pageerror', e => console.log('ERR', e.message, (e.stack || '').split('\n').slice(1, 3).join(' '))); p.on('console', m => { if (['error', 'warning'].includes(m.type()) && !/ReadPixels|fonts|ERR_FAILED/.test(m.text())) console.log(m.type(), m.text().slice(0, 500)); });
  await p.route('**/cdn.jsdelivr.net/**', r => r.fulfill({ path: THREE_DIR + '/build/three.min.js', contentType: 'text/javascript' })); await p.route('**/fonts.g*/**', r => r.fulfill({ contentType: 'text/css', body: FONTS() }));
  if (src) await p.route('**/game.js', r => r.fulfill({ body: src, contentType: 'text/javascript' }));
  if (saved) await p.addInitScript(s => { if (!localStorage.getItem('gra2')) localStorage.setItem('gra2', s); }, JSON.stringify(saved));
  await p.goto('http://127.0.0.1:' + srv.address().port + '/'); await p.waitForFunction(() => !document.getElementById('go').disabled, null, { timeout: 60000 }); await p.evaluate(() => gra.stop());
  const shot = async (n, ms = 700) => { await p.waitForTimeout(ms); await p.screenshot({ path: `${SC}/${n}.png` }); };
  return { p, br, shot, close: async () => { await br.close(); srv.close(); } };
};
