// «Оновлення 1.1» — screen recording of the real site on a phone, frame by frame in virtual time.
//
//   node rec_ui.js <site folder> [segments, e.g. A,B]     -> ../../work/update11/screen/<seg>/f_0000.jpg … + taps.json
//
// The site is served as is (planetarium/ of main). Time is Playwright's fake clock, paused: every frame advances it by
// exactly 1/30 s, so 3D flights, timers and our own scrolling are smooth however slow the machine is. CSS animations run on
// the compositor's own clock, so each frame they are paused and seeked to the virtual time (window.__seek).
// Each segment is its own clip; taps are logged (frame, x, y in CSS px) for the ripple drawn later (frames.py).
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require(require('child_process').execSync('npm root -g').toString().trim() + '/playwright');
const ROOT = path.resolve(process.argv[2] || '../../../../planetarium');
const ONLY = process.argv[3] ? process.argv[3].split(',') : null;
const OUT = path.resolve(__dirname, '../../work/update11/screen');
const THREE = path.resolve(__dirname, '../../node_modules/three');
const FPS = 30, DT = 1000 / FPS;
const NOW = '2026-12-16T19:30:00+02:00';      // the evening before publication: next event = the solstice

const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.jpg': 'image/jpeg', '.png': 'image/png', '.svg': 'image/svg+xml', '.webp': 'image/webp',
  '.ics': 'text/calendar; charset=utf-8', '.ico': 'image/x-icon', '.mp3': 'audio/mpeg' };
function serve() {
  return new Promise(res => {
    const srv = http.createServer((req, rsp) => {
      let u = decodeURIComponent(req.url.split('?')[0]); if (u.endsWith('/')) u += 'index.html';
      const f = path.join(ROOT, u);
      if (!f.startsWith(ROOT) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { rsp.writeHead(404); return rsp.end(); }
      rsp.writeHead(200, { 'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream' });
      fs.createReadStream(f).pipe(rsp);
    }).listen(0, '127.0.0.1', () => res(srv));
  });
}

const PAGE_INIT = () => {
  try {
    localStorage.setItem('planetarium.hintSeen', '1'); localStorage.setItem('planetarium.quality', 'high');
    // «Оновлення 1.1» only where segment A asks for it; everywhere else it is already seen
    if (sessionStorage.getItem('showNews')) localStorage.removeItem('planetarium.news'); else localStorage.setItem('planetarium.news', '1.1');
    localStorage.setItem('planetarium.lang', 'uk');      // Ukrainian everywhere; only H2 asks for ?lang=en in its address
  } catch (e) {}
  // CSS animations and transitions: paused and seeked to the virtual time, frame by frame
  window.__animT0 = new WeakMap();
  window.__seek = (t) => {
    for (const a of document.getAnimations()) {
      if (!__animT0.has(a)) { __animT0.set(a, t); try { a.pause(); } catch (e) {} }
      try { a.currentTime = t - __animT0.get(a); } catch (e) {}
    }
  };
  // our own scrolling only (smooth scroll would run on real time); scrollIntoView is done by the recorder
  const st = document.createElement('style');
  st.textContent = 'html{scroll-behavior:auto!important}::-webkit-scrollbar{display:none}';
  document.addEventListener('DOMContentLoaded', () => document.head.appendChild(st));
  Element.prototype.scrollIntoView = function () { window.__wantTop = this.getBoundingClientRect().top + scrollY; };
};

(async () => {
  const srv = await serve(); const base = `http://127.0.0.1:${srv.address().port}`;
  const br = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-unsafe-swiftshader', '--disable-gpu-watchdog'] });
  // FULL=1: the same site full-frame 9:16 (405 × 720 CSS px × 2.667 = 1080 × 1920) with its buttons hidden — for the 3D moments
  const FULL = !!process.env.FULL;
  const ctx = await br.newContext({ viewport: FULL ? { width: 405, height: 720 } : { width: 390, height: 844 }, deviceScaleFactor: FULL ? 1080 / 405 : 2, isMobile: true, hasTouch: true,
    userAgent: 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
    locale: 'uk-UA', timezoneId: 'Europe/Kyiv' });
  await ctx.addInitScript(PAGE_INIT);
  if (FULL) await ctx.addInitScript(() => document.addEventListener('DOMContentLoaded', () => {
    const st = document.createElement('style');
    st.textContent = 'header,.dock,.info,.clock,#controls,.next-ev,.brand,.catalog,nav,.top,.bar,.tags,.tag,.hint,.credits,.welcome{visibility:hidden!important}';
    document.head.appendChild(st);
  }));
  await ctx.route('**/cdn.jsdelivr.net/npm/three@0.147.0/**', r => r.fulfill({ path: path.join(THREE, r.request().url().split('three@0.147.0/')[1]), contentType: 'application/javascript' }));
  await ctx.route('**/fonts.googleapis.com/**', r => r.continue());
  const p = await ctx.newPage();
  p.on('pageerror', e => console.log('pageerror:', e.message));
  await p.clock.install({ time: new Date(NOW) });
  await p.clock.pauseAt(new Date(NOW));
  let vt = 0;                                   // virtual ms since the start (for the CSS seeking)
  const run = async ms => { await p.clock.runFor(ms); vt += ms; };

  // -------- recording helpers
  let seg = null, n = 0, taps = [];
  const begin = name => { seg = name; n = 0; taps = []; fs.mkdirSync(path.join(OUT, name), { recursive: true });
    for (const f of fs.readdirSync(path.join(OUT, name))) fs.unlinkSync(path.join(OUT, name, f)); };
  const end = () => { fs.writeFileSync(path.join(OUT, seg, 'taps.json'), JSON.stringify({ frames: n, taps })); console.log(seg, n, 'frames'); };
  const frame = async (each) => {
    await run(DT);
    if (each) await each(n);
    await p.evaluate(t => window.__seek && window.__seek(t), vt).catch(() => {});
    await p.screenshot({ path: path.join(OUT, seg, `f_${String(n).padStart(4, '0')}.jpg`), quality: 92 });
    n++;
  };
  const hold = async (sec, each) => { for (let i = 0, k = Math.round(sec * FPS); i < k; i++) await frame(each); };
  const ease = x => x < 0 ? 0 : x > 1 ? 1 : x * x * (3 - 2 * x);
  const scrollTo = async (y1, sec, each) => {
    const y0 = await p.evaluate(() => scrollY), k = Math.round(sec * FPS);
    for (let i = 1; i <= k; i++) await frame(async j => { await p.evaluate(y => window.scrollTo(0, y), y0 + (y1 - y0) * ease(i / k)); if (each) await each(j); });
  };
  const box = async sel => p.evaluate(s => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, top: r.top + scrollY, w: r.width, h: r.height }; }, sel);
  const tap = async (sel, really = true) => {
    const b = await box(sel); if (!b) throw new Error('no ' + sel);
    taps.push({ f: n, x: b.x, y: b.y });
    if (really) await p.touchscreen.tap(b.x, b.y);
    return b;
  };
  // open a page and let it settle (not recorded): real waits for the network, virtual time for the scene
  const open = async (url, settleMs = 1500) => {
    await p.goto(base + url, { waitUntil: 'load' });
    await p.waitForLoadState('networkidle').catch(() => {});
    for (let i = 0; i < 12; i++) { await run(100); await p.waitForTimeout(150); }
    // the 3D page: until its loading screen has gone (textures in, shaders compiled), then its fade-out in real time
    for (let i = 0; i < 120; i++) {
      if (await p.evaluate(() => { const l = document.getElementById('loader'); return !l || l.classList.contains('done'); })) break;
      await run(100); await p.waitForTimeout(250);
    }
    await p.waitForTimeout(1200);
    await run(settleMs);
  };
  const want = s => !ONLY || ONLY.includes(s);

  // ======== A: the site opens, «Оновлення 1.1» comes up (0–4.4 s)
  if (want('A')) {
    await p.goto(base + '/calendar/', { waitUntil: 'load' });
    await p.evaluate(() => sessionStorage.setItem('showNews', '1'));
    await open('/', 2200);                         // the camera has flown in; the card comes up ~1.6 s into the clip
    begin('A');
    await hold(4.15);
    await tap('#newsGo', false);
    await hold(0.25);
    end();
    await p.evaluate(() => sessionStorage.removeItem('showNews'));
  }
  // ======== B+C+D: the calendar — scroll the list, the Christmas Eve full moon, add to calendar, photo tips (4.5–20.3 s)
  if (want('B')) {
    await open('/calendar/', 600);
    begin('B');
    await hold(1.8);
    const xmas = await box('.ev[data-id="supermoon"]') || await box('.ev:nth-of-type(6)');
    await scrollTo(1500, 2.4); await scrollTo(3300, 2.6); await hold(0.5);
    const tgt = (await box('.ev[data-id="supermoon"]')).top - 300;
    await scrollTo(tgt, 1.6); await hold(0.25);
    await tap('.ev[data-id="supermoon"]'); await hold(0.2);
    await scrollTo(await p.evaluate(() => window.__wantTop || 0), 0.8); await hold(0.6);
    await tap('#addCal', false);                 // (not tapped for real: it would download the .ics)
    await hold(2.2);
    await tap('#tipsBtn'); await hold(0.5);
    const tips = await box('#tips');
    await scrollTo(Math.max(0, tips.top - 420), 0.8); await hold(1.3);
    await scrollTo(0, 0.6); await hold(0.4);
    await tap('#acts a[href*="date="]'); await hold(0.25);
    end();
  }
  // ======== E: «Показати в 3D» — the planetarium on 24 December, the Moon (21.4–24.7 s)
  if (want('E')) {
    await open('/calendar/#supermoon', 300);
    const u = new URL(await p.evaluate(() => document.querySelector('#acts a[href*="date="]').href));
    console.log('3D link:', u.pathname + u.search + u.hash);
    await open(u.pathname + u.search + u.hash, 3500);
    begin('E');
    await hold(3.4);
    end();
  }
  // ======== F: the next event under the date, one tap into the calendar (24.7–31.3 s)
  if (want('F')) {
    await open('/', 2500);
    begin('F');
    await hold(4.7);
    await tap('#nextEv'); await hold(0.25);
    end();
    await open('/calendar/#solstice', 400);
    begin('F2');
    await hold(1.5);
    end();
  }
  // ======== G: the belts in the overview, a tap on «Пояс астероїдів», into the stream of rocks (31.3–39.6 s)
  if (want('G')) {
    await open('/#overview', 3000);
    begin('G');
    await hold(1.2);
    const lab = await p.evaluate(() => { const t = [...document.querySelectorAll('.tag.belt')].find(e => !e.hidden && /астероїд/i.test(e.textContent)); if (!t) return null; const r = t.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });
    if (lab) { taps.push({ f: n, x: lab.x, y: lab.y }); await p.touchscreen.tap(lab.x, lab.y); }
    else console.log('no belt label visible');
    await hold(2.9);
    await p.evaluate(() => { const m = document.getElementById('more'); if (m && /Згорнути/.test(m.textContent)) m.click(); });   // the card out of the way of the rocks
    await hold(4.2);
    end();
  }
  // ======== H: English — the EN switch on the calendar (39.6–44.9 s)
  if (want('H')) {
    await open('/calendar/', 400);
    begin('H');
    await hold(1.0);
    await tap('#lang'); await hold(0.2);
    end();
    await open('/calendar/?lang=en', 400);
    begin('H2');
    await hold(1.2); await scrollTo(700, 1.6); await hold(1.2);
    end();
  }
  // ======== I: the planets come alive — Sun, Jupiter, Saturn, Mars (44.9–52.6 s)
  if (want('I')) {
    // each body: a fresh page (a hash-only change would not reload), then the camera turned and moved in a little —
    // Mars towards the terminator, where its relief shows
    for (const [id, sec, turn, near] of [['sun', 4.2, 0, 1], ['jupiter', 1.3, 0.35, 0.72], ['saturn', 1.25, 0.25, 0.75], ['mars', 1.7, 1.25, 0.6]]) {
      await open('/?v=' + id + '#' + id, 4000);
      if (turn || near !== 1) {
        await p.evaluate(([turn, near]) => {
          const off = camera.position.clone().sub(controls.target);
          off.applyAxisAngle(new THREE.Vector3(0, 1, 0), turn).multiplyScalar(near);
          camera.position.copy(controls.target).add(off); controls.update();
        }, [turn, near]);
        await run(1500);
      }
      begin('I_' + id);
      await hold(sec);
      end();
    }
  }
  // ======== K: how to support the project — the menu, «✦ Підтримати», the sums (phone; ~54.0–63.4 s)
  if (want('K')) {
    await open('/?v=support', 3000);
    begin('K');                                             // (clip 0 = video 54.0)
    await hold(5.7);                                        // «Небозвід безкоштовний і без реклами. Якщо хочете…»
    await tap('#menuBtn'); await hold(1.2);                 // «підтримайте проєкт» — the menu
    await tap('#supportBtn'); await hold(1.1);              // «кнопка „Підтримати“» — the window with the sums
    await tap('#supportSums a:nth-child(2)', false); await hold(0.9);   // any sum… (shown, not tapped: they open Monobank)
    await tap('#supportSums a.own', false); await hold(0.7);            // …or your own
    end();
  }
  // ======== full-frame versions (FULL=1): the flight into the belt (same timing as G), the planets, the overview
  if (want('GF')) {
    await open('/', 3000);
    begin('GF');
    await hold(1.2);
    await p.evaluate(() => showBelt('asteroid-belt'));
    await hold(7.1);
    end();
  }
  if (want('IF')) {
    const only = process.env.BODIES ? process.env.BODIES.split(',') : null;
    for (const [id, sec, turn, near] of [['sun', 4.2, 0, 0.85], ['jupiter', 1.3, 0.35, 0.62], ['saturn', 1.25, 0.25, 0.7], ['mars', 1.9, 1.25, 0.5], ['mercury', 1.9, 0.6, 0.45]]) {
      if (only && !only.includes(id)) continue;
      await open('/?v=' + id + '#' + id, 4000);
      // full-frame: no orbit lines across the planet
      await p.evaluate(() => { const b = document.getElementById('orbits'); if (b && b.getAttribute('aria-pressed') === 'true') b.click(); });
      await p.evaluate(([turn, near]) => {
        const off = camera.position.clone().sub(controls.target);
        off.applyAxisAngle(new THREE.Vector3(0, 1, 0), turn).multiplyScalar(near);
        camera.position.copy(controls.target).add(off); controls.update();
      }, [turn, near]);
      await run(1500);
      begin('IF_' + id);
      await hold(sec);
      end();
    }
  }
  if (want('JF')) {
    await open('/?v=endf', 3000);
    begin('JF');
    await hold(10);
    end();
  }
  // ======== J: the overview to close (52.6–62.5 s)
  if (want('J')) {
    await open('/?v=end', 3000);
    begin('J');
    await hold(10);
    end();
  }
  await br.close(); srv.close();
})();
