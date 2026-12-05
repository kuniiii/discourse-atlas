/* main.js: start. WebGL2 or a clear message; the layout (on a phone the jig closed and the panel a folded sheet);
   the address; the first frame; fonts (the sprites are rastered again once the web fonts are in); the compass ahead
   of the first ⌘K when the page is idle (on a desktop; a phone or a slow link loads it on first use); a change of
   screen resolution; window.atlasApi for other tools.
   Exports: atlasApi (window). */
if (!initGL()) {
  showGLNote('This map needs WebGL2, which this browser or device does not offer (or it is switched off). Try a current Chrome, Edge, Firefox or Safari.');
  throw new Error('no WebGL2');
}
readColours();
st.jig = false; st.intro = !phone(); st.sheetMin = phone();   // the jig is the designer's tool: closed unless the address asks (#jig=1)
document.body.classList.toggle('jig-on', st.jig); document.body.classList.toggle('panel-on', true); document.body.classList.toggle('sheet-min', st.sheetMin);
$('jig-open').setAttribute('aria-pressed', String(st.jig)); $('intro').dataset.open = st.intro ? '1' : '0';
buildJig(); paintTM();
$('lede').textContent = int(MT.works) + ' papers, talks, Hacker News stories, YC companies and podcasts from ' + monthName(0) + ' to ' + monthName(LASTM) + ', placed by what they say. Near means similar text. The words are phrases found by code where their works crowd.';
$('how-to').textContent = 'Drag, scroll, hover a dot. Shift-drag: a box. L: the lens.';
mapEl.setAttribute('aria-label', 'Map of ' + int(MT.works) + ' works in ' + REG.length + ' regions. Drag to pan, scroll to zoom, Shift and drag to draw a box.');
mapEl.setAttribute('aria-describedby', 'keys');
sizeCanvas();
if (location.hash && location.hash.length > 2) applyHash(location.hash);
st.loadKey = focusKey(st.focus); st.loadJig = st.jig; st.loadDebug = st.debug;
paintBar(); paintLegend(); renderTimeline(); setTab(st.tab, true); renderPanel(); renderPin();
/* a reload keeps the browser's history entry: the trail resumes at its step, so Back here and the browser's Back agree */
if (history.state && history.state.atlas && history.state.n > 0) { hist.at = hist.top = history.state.n; }
hist.list[hist.at] = { fk: focusKey(st.focus), f: { ...st.focus } };
try { history.replaceState(histState(), '', location.hash || stateHash()); } catch (e) { hist.native = false; }
paintNav(); mountCompass();
drawNow(1e9);
document.body.classList.remove('loading'); errArmed = true;
const fontsReady = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
fontsReady.then(() => {
  mcache.clear(); tw10.clear(); resetSprites(); dirty.place = true;
  drawNow(1e9); booted = true; window.atlasReady = true;
});
/* the find bar's slow first use made ahead: after 3 s without input, when the page is idle. Not on a phone, with
   Save-Data or on a 2G or 3G link: there the compass (about 2.5 MB) loads on first use (find.js: focus, pointer or touch on the bar). */
const slowLink = () => { const c = navigator.connection; return !!(c && (c.saveData || /2g|3g/.test(c.effectiveType || ''))); };
{
  let lastInput = performance.now();
  for (const ev of ['pointermove', 'pointerdown', 'wheel', 'keydown']) window.addEventListener(ev, () => { lastInput = performance.now(); }, { passive: true, capture: true });
  const ahead = () => {
    if (corePromise && WSEARCH) return;
    if (phone() || slowLink()) return;
    if (performance.now() - lastInput < 3000) { setTimeout(ahead, 1000); return; }
    const idle = (f) => (window.requestIdleCallback ? requestIdleCallback(f, { timeout: 1000 }) : setTimeout(f, 0));
    idle(() => { workIndex(); });
    idle(() => { if (!corePromise && performance.now() - lastInput >= 3000) compassCore().catch(() => {}); else if (!corePromise) setTimeout(ahead, 1000); });
  };
  setTimeout(ahead, 3000);
}
let rt = 0;
new ResizeObserver(() => { clearTimeout(rt); rt = setTimeout(() => { sizeCanvas(); renderTimeline(); paintBar(); redraw(); }, 100); }).observe(mapEl);
/* the window moved to a screen of another pixel ratio: the size is the same, so only this tells */
const watchDpr = () => { try { matchMedia('(resolution: ' + devicePixelRatio + 'dppx)').addEventListener('change', () => { sizeCanvas(); renderTimeline(); redraw(); watchDpr(); }, { once: true }); } catch (e) { /* old engines */ } };
watchDpr();
window.atlasApi = {
  version: 'atlas-v4', data: D, model: M,
  indexOf: (id) => toIndex(id), idOf: (i) => M.ID[i], titleOf: (i) => titleOf(toIndex(i)), urlOf: (i) => urlOf(toIndex(i)),
  lightWorks(ids, name) {
    const m = new Uint8Array(N);
    for (const x of ids || []) { const i = toIndex(x); if (i >= 0) { m[i] = 1; if (M.TWON[i] >= 0) m[M.TWON[i]] = 1; } }
    setWhat(newX(m, name || 'A set handed over', false), { how: 'api' });
  },
  clearLight() { setWhat(null); },
  setBox(B) { setBox(B, 'api'); },
  openPlace(kind, id) { openPlace(kind === 'region' || kind === 'r' ? 'r' : 'c', id, 'api'); },
  pick(x) { pick(toIndex(x)); },
  focus: () => ({ where: st.focus.where, what: st.focus.what, key: focusKey(st.focus), title: focusTitle(st.focus), n: fStats().n }),
  setFocus(key) { commit(focusFromKey(key, 'api'), {}); },
  flyToWorks(ids) {
    const xs = [], ys = [];
    for (const x of ids || []) { const i = toIndex(x); if (i >= 0) { xs.push(M.X[i]); ys.push(M.Y[i]); } }
    if (!xs.length) return;
    xs.sort((a, b) => a - b); ys.sort((a, b) => a - b);
    const q = (a, f) => a[Math.floor(f * (a.length - 1))], pad = 0.02;
    flyTo(fitTo([q(xs, 0.05) - pad, q(ys, 0.05) - pad, q(xs, 0.95) + pad, q(ys, 0.95) + pad]), 320);
  },
  openTab(t) { setPanelOpen(true); setTab(t); },
  /* the find list as a visitor sees it for a query: [{ kind, id (a work) or lit, label }] in order */
  find(q) { findEl.value = q; openList(); const r = shownRows.map((e) => ({ kind: e.kind, id: e.work != null ? M.ID[e.work] : null, lit: e.lit || null, label: e.label() })); closeList(); findEl.value = ''; return r; },
  picks: (key) => picksOf(focusFromKey(key, 'api')).map((p) => ({ id: M.ID[p.i], source: p.source, reason: p.reason })), coreSources,
  view: () => ({ ...st.view }), slot: () => compassSlot, asked: () => st.compassAsked || '',
};
