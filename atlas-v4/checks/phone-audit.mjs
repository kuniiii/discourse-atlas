// The phone audit in a Chrome over CDP: at four screen sizes (three phones upright, one on its side), every control a finger can hit (hit area on both axes, by elementFromPoint,
// so a padded or pseudo-element target counts), inputs under 16 px type, sideways scroll, controls covering controls
import { connect, openTab, sleep } from './cdp.mjs';
//   node atlas-v4/checks/phone-audit.mjs PORT BASE_URL [-v]   (BASE_URL ends in index.test.html; -v lists each control)
const [port, url, mode] = process.argv.slice(2); const B = await connect(port);
const AUDIT = `(() => { const MIN = 44, bad = [], inputs = [], cover = [];
  const vis = (el) => { const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity < 0.05 || cs.pointerEvents === 'none') return null; const r = el.getBoundingClientRect(); if (r.width < 1 || r.height < 1 || r.bottom <= 0 || r.top >= innerHeight || r.right <= 0 || r.left >= innerWidth) return null;
    /* the middle of the control must be inside every box that clips it: a row scrolled out of a list is not on screen */
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2; for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) { const o = getComputedStyle(a); if (/(auto|scroll|hidden|clip)/.test(o.overflow + o.overflowX + o.overflowY)) { const q = a.getBoundingClientRect(); if (cx < q.left || cx > q.right || cy < q.top || cy > q.bottom) return null; } }
    return r; };
  const own = (el, x, y) => { if (x < 0 || y < 0 || x >= innerWidth || y >= innerHeight) return true; const h = document.elementFromPoint(x, y); return !!h && (el === h || el.contains(h) || (h.closest && h.closest('label') && h.closest('label').contains(el))); };
  const els = [...document.querySelectorAll('a[href], button, input, select, summary, [role=button], [tabindex]:not([tabindex="-1"])')].filter((e) => !e.matches('canvas, .stage, #stage') && !e.closest('#jig, .dbg-log'));
  /* a list scrolled to measure one control is put back before the next one is read, and at the end: the audit leaves the page as it found it */
  let n = 0, undo = null; const back = () => { if (undo) { undo[0].scrollTop = undo[1]; undo = null; } };
  for (const el of els) { back(); let r = vis(el); if (!r) continue; n++;
    /* a control cut by the top or bottom edge of the list it scrolls in is brought fully into view first: the cut is the list's edge, not the
       control's size (the screen's own edge is treated the same way in own(), below) */
    for (let a = el.parentElement; a && a !== document.body; a = a.parentElement) { if (/(auto|scroll)/.test(getComputedStyle(a).overflowY)) { const q = a.getBoundingClientRect(); if ((r.top < q.top || r.bottom > q.bottom) && r.height <= q.height) { undo = [a, a.scrollTop]; el.scrollIntoView({ block: 'nearest' }); r = vis(el) || r; } break; } }
    if (getComputedStyle(el).display.startsWith('inline') && el.getClientRects().length > 1) r = el.getClientRects()[0];   // a link that wraps: its first line is the target
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2; if (!own(el, cx, cy)) { cover.push((el.id || el.className || el.tagName) + ' @' + Math.round(cx) + ',' + Math.round(cy) + ' under ' + ((document.elementFromPoint(cx, cy) || {}).id || (document.elementFromPoint(cx, cy) || {}).className || '?')); continue; }
    // each side is walked on its own, so a box of exactly 44 px reads 44 (a mirrored walk reads it as 43)
    const reach = (dx, dy) => { let d = 0; while (d < 30 && own(el, cx + dx * (d + 1), cy + dy * (d + 1))) d++; return d; };
    const w = reach(-1, 0) + reach(1, 0) + 1, h = reach(0, -1) + reach(0, 1) + 1;
    const inText = el.tagName === 'A' && getComputedStyle(el).display.startsWith('inline') && !el.matches('.btn, .tab');   // a link inside running text: the line is its target
    if (Math.min(w, h) < MIN) bad.push({ el: (el.tagName.toLowerCase() + (el.id ? '#' + el.id : '') + (typeof el.className === 'string' && el.className ? '.' + el.className.split(' ')[0] : '')).slice(0, 34), hit: [w, h], box: [Math.round(r.width), Math.round(r.height)], text: (el.textContent || el.getAttribute('aria-label') || '').trim().slice(0, 24), inText });
    if (el.matches('input:not([type=checkbox]):not([type=radio]):not([type=range]), select, textarea') && parseFloat(getComputedStyle(el).fontSize) < 16) inputs.push((el.id || el.name || el.tagName) + ' ' + getComputedStyle(el).fontSize); }
  back();
  return { vw: innerWidth, vh: innerHeight, sideways: document.documentElement.scrollWidth > innerWidth, pageScroll: document.documentElement.scrollHeight > innerHeight, controls: n, small: bad.filter((b) => !b.inText), smallInText: bad.filter((b) => b.inText).length, inputs, cover }; })()`;
const SIZES = [[390, 844], [360, 640], [430, 932], [844, 390]];
const STATES = [['fresh', ''], ['place', '#pl=c3a']];
let fails = 0;
// every step has its own time limit and a name: a step that never answers ends the state with that name, the tab is closed and the state runs once more
const step = (what, p, ms = 15000) => Promise.race([p, sleep(ms).then(() => { throw new Error('no answer in ' + ms / 1000 + ' s: ' + what); })]);
async function state(W, H, name, hash) {
  const P = await step('open a tab', openTab(B, 'about:blank', { W, H, DPR: 3 }));
  try {
    await step('phone size', P.send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 3, mobile: true }));
    await step('touch', P.send('Emulation.setTouchEmulationEnabled', { enabled: true, maxTouchPoints: 5 }));
    await step('navigate', P.send('Page.navigate', { url: url + '?a=' + W + name + hash }));
    let ready = false;
    for (let k = 0; k < 100 && !ready; k++) { await sleep(200); try { ready = await step('ready?', P.ev('!!window.atlasReady'), 5000); } catch (e) { if (/no answer/.test(e.message)) throw e; } }
    if (!ready) throw new Error('the page never got ready');
    await sleep(1500);
    return await step('the audit itself', P.ev(AUDIT));
  } finally { await Promise.race([P.close().catch(() => {}), sleep(2000)]); }
}
for (const [W, H] of SIZES) for (const [name, hash] of STATES) {
  let r = null;
  for (let go = 0; go < 2 && !r; go++) { try { r = await state(W, H, name, hash); } catch (e) { console.log('stall ' + W + 'x' + H + ' ' + name + ' (try ' + (go + 1) + '): ' + e.message); } }
  if (!r) { fails++; continue; }
  const ok = !r.sideways && !r.small.length && !r.inputs.length && !r.cover.length; if (!ok) fails++;
  console.log((ok ? 'pass ' : 'FAIL ') + W + 'x' + H + ' ' + name + ': controls ' + r.controls + ', under 44 px: ' + r.small.length + ', inputs under 16 px: ' + r.inputs.length + ', covered: ' + r.cover.length + ', sideways ' + r.sideways + (r.smallInText ? ', links in text ' + r.smallInText : ''));
  if (mode === '-v') { for (const b of r.small) console.log('    ' + b.el.padEnd(35) + ' hit ' + b.hit.join('x').padEnd(6) + ' box ' + b.box.join('x').padEnd(8) + ' ' + b.text); for (const c of r.cover) console.log('    covered: ' + c); for (const c of r.inputs) console.log('    input: ' + c); }
}
console.log(fails ? 'audit: ' + fails + ' states fail' : 'audit: all pass'); process.exit(fails ? 1 : 0);
