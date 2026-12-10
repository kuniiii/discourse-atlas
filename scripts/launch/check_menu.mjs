// The map menu of a built site, in a real browser, with real clicks: at 1280 x 800 and 390 x 844 it opens under its
// button, lists every map with this one marked, Escape closes it and leaves the map alone, a link leads to the other map,
// and Back returns. Needs a Chrome with a debugging port (as atlas-v4/checks/phone.mjs).
//   node scripts/launch/check_menu.mjs --cdp PORT --url https://SITE/ [--shots DIR]
import fs from 'node:fs';
import { connect, openTab, sleep } from '../../atlas-v4/checks/cdp.mjs';
const opt = (k, d) => { const i = process.argv.indexOf(k); return i < 0 ? d : process.argv[i + 1]; };
const url = opt('--url'), shots = opt('--shots', ''), B = await connect(+opt('--cdp'));
let bad = 0;
const ok = (name, pass, detail) => { if (!pass) bad++; console.log(pass ? 'pass' : 'FAIL', name, detail === undefined ? '' : JSON.stringify(detail)); };
for (const [W, H] of [[1280, 800], [390, 844]]) {
  const errors = [], t = await openTab(B, url, { W, H, DPR: 1, ready: 'window.atlasReady', errors });
  const ev = async (x) => JSON.parse(await t.ev(`JSON.stringify(${x} ?? null)`));
  const click = async (x, y) => { for (const type of ['mousePressed', 'mouseReleased']) await t.send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); await sleep(250); };
  const shot = async (n) => { if (shots) { const r = await t.send('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(`${shots}/menu-${W}-${n}.png`, Buffer.from(r.data, 'base64')); } };
  const box = (sel) => ev(`(() => { const b = document.querySelector(${JSON.stringify(sel)}).getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; })()`);
  const open = () => ev(`document.getElementById('maps').matches(':popover-open')`);
  await sleep(800);
  const at = `${W} x ${H}:`, b = await box('.maps-btn'), mid = [(b[0] + b[2]) / 2, (b[1] + b[3]) / 2];
  const hash0 = await ev('location.hash');
  // a finger's area: 44 px tall around the button, all of it the button's
  const hits = await ev(`[-12, 0, 12, 20].map((d) => { const e = document.elementFromPoint(${mid[0]}, ${mid[1]} + d); return !!e && !!e.closest('.maps-btn'); })`);
  if (W < 700) ok(`${at} the button takes a finger below its line`, hits[1] && hits[2] && hits[3], hits);
  await click(...mid);
  const m = await box('#maps'), links = await ev(`[...document.querySelectorAll('#maps a')].map((a) => [a.querySelector('.mn').textContent, a.href, a.getAttribute('aria-current'), Math.round(a.getBoundingClientRect().height)])`);
  ok(`${at} a click opens the list under the button, on the screen, each line 44 px or taller`, await open() && m[1] >= b[3] - 1 && m[0] >= 0 && m[2] <= W && m[3] <= H && links.every((l) => l[3] >= 44), { button: b.map(Math.round), list: m.map(Math.round), heights: links.map((l) => l[3]) });
  ok(`${at} it lists the maps, and marks this one`, links.length >= 2 && links.filter((l) => l[2] === 'page').length === 1, links.map((l) => l[0] + (l[2] ? ' *' : '')));
  await shot('open');
  for (const type of ['keyDown', 'keyUp']) await t.send('Input.dispatchKeyEvent', { type, key: 'Escape', code: 'Escape', windowsVirtualKeyCode: 27 });
  await sleep(250);
  ok(`${at} Escape closes the list and leaves the map as it was`, !(await open()) && await ev('location.hash') === hash0);
  await click(...mid); await click(W / 2, H * 0.4);
  ok(`${at} a click on the map closes the list`, !(await open()));
  ok(`${at} no errors on the page`, !errors.length, errors.slice(0, 3));
  await t.close();
  // every other map, each from a tab of its own (a tab that keeps several maps for Back is too much for a small machine)
  for (const l of links.filter((l) => l[2] !== 'page')) {
    const t2 = await openTab(B, url, { W, H, DPR: 1, ready: 'window.atlasReady', errors: [] });
    const ask = async (x) => { try { return JSON.parse(await t2.ev(`JSON.stringify(${x} ?? null)`)); } catch (e) { return null; } };
    const wait = async (x, ms = 60000) => { for (const t0 = Date.now(); Date.now() - t0 < ms; await sleep(250)) if (await ask(`!!(${x})`)) return true; return false; };
    const press = async ([x, y]) => { for (const type of ['mousePressed', 'mouseReleased']) await t2.send('Input.dispatchMouseEvent', { type, x, y, button: 'left', clickCount: 1 }); await sleep(400); };
    const centre = (x) => ask(`(() => { const r = (${x}).getBoundingClientRect(); return [(r.left + r.right) / 2, (r.top + r.bottom) / 2]; })()`);
    await sleep(800);
    await press(await centre(`document.querySelector('.maps-btn')`));
    await press(await centre(`[...document.querySelectorAll('#maps a')].find((x) => x.href === ${JSON.stringify(l[1])})`));
    const there = await wait(`location.href.split('#')[0] === ${JSON.stringify(l[1])} && window.atlasReady && document.querySelector('.maps-btn span').textContent === ${JSON.stringify(l[0])}`);
    const n = await ask(`[document.title, (document.querySelector('#scroll .entry-line') || {}).textContent, document.querySelector('.name').textContent]`);
    ok(`${at} ${l[0]} opens as a map of its own, under the name Discourse Atlas`, there && n && n[2] === 'Discourse Atlas', n);
    if (shots && there) { const r = await t2.send('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(`${shots}/menu-${W}-${l[0].toLowerCase().replace(/\W+/g, '-')}.png`, Buffer.from(r.data, 'base64')); }
    try { await t2.ev('setTimeout(() => history.back(), 50), 1'); } catch (e) { /* leaving */ }
    await sleep(600);
    ok(`${at} Back from ${l[0]} returns here`, await wait(`location.href.split('#')[0] === ${JSON.stringify(url)} && window.atlasReady`));
    await t2.close();
  }
}
console.log(bad ? `${bad} failed` : 'the map menu: all pass');
process.exit(bad ? 1 : 0);
