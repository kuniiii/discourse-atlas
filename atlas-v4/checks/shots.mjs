// The side-by-side pictures, v3 against v4, on Peter's Mac (laptop-browser, real screenshots with the DOM):
//   node atlas-v4/checks/shots.mjs --cdp PORT [--url BASE] [--v3-url URL] [--only whole,peter] [--targets v3,v4]
// States: the whole map; Peter's region state; a spot with its titles; the lens held with a hover card; a pinned card;
// the phone (390 x 844, touch). Writes checks/shots/<target>-<state>.png; checks/sheet.py makes the contact sheet.
import fs from 'node:fs';
import path from 'node:path';
import { connect, openTab, sleep } from './cdp.mjs';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const V4 = arg('--url', process.env.ATLAS_URL || 'http://localhost:8000/') + 'index.test.html', V3 = arg('--v3-url', process.env.ATLAS_V3_URL || ''), BUST = '?s=' + Date.now();
const here = path.dirname(new URL(import.meta.url).pathname), OUT = path.join(here, 'shots');
fs.mkdirSync(OUT, { recursive: true });
const W = 1440, H = 900;
const PETER = '#w=2025-01.2026-11&l=p%3Avisualization&s=none&b=none&z=1.000,0.5233,0.3845&t=focus&pl=r9&in=0';
const STATES = {
  whole: { hash: '#in=0' },
  peter: { hash: PETER },
  spot: { hash: '#in=0&pl=s741', js: `atlasDo.zoomFocus(); await new Promise((r) => setTimeout(r, 900));` },
  lens: { hash: '#in=0&z=4.000,0.5800,0.5600', lens: true },
  pinned: { hash: '#in=0&pl=s741', js: `atlasDo.zoomFocus(); await new Promise((r) => setTimeout(r, 900)); atlasDo.clickDot(); await new Promise((r) => setTimeout(r, 400));` },
  phone: { hash: '#in=0', phone: true },
  // the text at 1:1 device pixels (1800 x 1038, dpr 2), the spike's sharpness check: zoom 1, 3 and 8 round one place
  z1: { hash: '#in=0&z=1.000,0.5000,0.5000', big: true }, z3: { hash: '#in=0&z=3.000,0.5600,0.5200', big: true }, z8: { hash: '#in=0&z=8.000,0.5600,0.5200', big: true },
};
const ONLY = arg('--only', 'whole,peter,spot,lens,pinned,phone').split(','), TARGETS = arg('--targets', V3 ? 'v3,v4' : 'v4').split(',');
const B = await connect(arg('--cdp', '9343'));
const errs = [];
for (const name of ONLY) for (const t of TARGETS) {
  const s = STATES[name], ph = !!s.phone;
  const url = (t === 'v3' ? V3 : V4) + BUST + s.hash;
  const P = await openTab(B, 'about:blank', { W: ph ? 390 : s.big ? 1800 : W, H: ph ? 844 : s.big ? 1038 : H, DPR: ph ? 3 : 2, errors: errs });
  if (ph) { await P.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 3, mobile: true }); await P.send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 }); }
  await P.send('Page.navigate', { url });
  for (let k = 0; k < 150; k++) { await sleep(200); try { if (await P.ev(t === 'v3' ? '!!(window.atlasDo && window.atlasState)' : '!!window.atlasReady')) break; } catch (e) { /* loading */ } }
  await sleep(1800);
  if (s.js) await P.ev(`(async () => { ${s.js} return 1; })()`);
  if (s.lens) {   // the lens with a real mouse: L, a point, a click to hold it, then onto one of its titles
    const mouse = (type, x, y, extra = {}) => P.send('Input.dispatchMouseEvent', { type, x, y, button: 'none', buttons: 0, pointerType: 'mouse', ...extra });
    const top = await P.ev(`document.getElementById(${JSON.stringify(t === 'v3' ? 'ca-canvas' : 'gl')}).getBoundingClientRect().top`);
    const x = 760, y = 470;
    await mouse('mouseMoved', x, y); await sleep(200);
    await P.send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'l', text: 'l' }); await P.send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'l' });
    await sleep(200); await mouse('mouseMoved', x + 1, y + 1); await sleep(300);
    await mouse('mousePressed', x + 1, y + 1, { button: 'left', buttons: 1, clickCount: 1 }); await mouse('mouseReleased', x + 1, y + 1, { button: 'left', clickCount: 1 }); await sleep(300);
    const L = await P.ev(`atlasDo.lens()`);
    if (L.hits.length) { const b = L.hits[Math.min(2, L.hits.length - 1)].box; await mouse('mouseMoved', Math.round(b.x + 12), Math.round(top + b.y + b.h / 2)); await sleep(400); }
  }
  await sleep(500);
  const shot = await P.send('Page.captureScreenshot', { format: 'png' });
  fs.writeFileSync(path.join(OUT, t + '-' + name + '.png'), Buffer.from(shot.data, 'base64'));
  console.log('wrote', t + '-' + name + '.png');
  await P.close().catch(() => {});
}
if (errs.length) console.log('page errors:\n' + errs.slice(0, 10).join('\n'));
B.close();
process.exit(0);
