/* main.js: start. WebGL2 or a clear message; the layout (on a phone the jig closed and the panel a sheet at its half stop);
   the address; the first frame; fonts (the sprites are rastered again once the web fonts are in); the find index
   ahead of the first ⌘K when the page is idle; a change of screen resolution; window.atlasApi for other tools.
   Exports: atlasApi (window). */
if (!initGL()) {
  $('loading').hidden = true;   // nothing is loading any more: the note below says why
  showGLNote('This map needs WebGL2, which this browser or device does not offer (or it is switched off). Try a current Chrome, Edge, Firefox or Safari.');
  throw new Error('no WebGL2');
}
readColours();
st.jig = false; st.intro = true;   // the intro: open on a phone too (under the name), it folds at the first move   // the jig is the designer's tool: closed unless the address asks (#jig=1)
st.sheet = phone() && innerHeight < 480 ? 0 : 1;   // a short screen (a small phone on its side) starts at the peek, or the sheet is all there is
document.body.classList.toggle('jig-on', st.jig); document.body.classList.toggle('panel-on', true); sheetMark();
$('jig-open').setAttribute('aria-pressed', String(st.jig)); $('intro').dataset.open = st.intro ? '1' : '0';
buildJig(); paintTM();
/* the intro (page.html): the map's title, its time span (build.py), the two groups with their dot colour, name and count,
   a key of the marks and the controls as key and verb. The controls are a finger's on a touch screen */
/* an area with no two sides names its kinds there instead, at most four */
const introRow = (k, name, n, what) => E('div', { class: 'sd' }, E('i', { style: { background: COL.side[k] } }), E('span', { class: 'nm', text: name }), E('b', { text: int(n) }), E('span', { class: 'what', text: what || '' }));
$('intro-sides').replaceChildren(...(TWO ? AREA.sides_order.map((k) => introRow(k, SIDE_NAME[k], SIDE_WORKS[k], AREA.sides[k].what))
  : KIND_ORDER.map((l) => [l, ORDER.reduce((n, i) => n + (M.L[i] === l ? 1 : 0), 0)]).filter((x) => x[1]).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([l, n]) => introRow(0, KIND_NAME[l], n))));
$('how-to').replaceChildren(...(matchMedia('(pointer: coarse)').matches
  ? [['Drag', 'pan'], ['Pinch', 'zoom'], ['Tap', 'a phrase'], ['Hold', 'lens']]
  : [['Drag', 'pan'], ['Scroll', 'zoom'], ['Click', 'a phrase'], ['Shift|Drag', 'a box'], ['L', 'lens']]).map(([k, verb]) =>
  E('span', null, ...k.split('|').map((t) => E('kbd', { text: t })), verb)));
if (window.ResizeObserver) new ResizeObserver(() => { if (st.view) markCtl(); }).observe($('intro'));   // its box is where the map's names keep out (view.js)
if (touchy()) {   // the words a finger needs: no keys, no wheel
  $('keys').textContent = 'On the map: drag pans, a pinch zooms, a tap on a dot pins the work, press and hold opens the lens.';
  $('tool-lens').title = 'Lens: lists the works nearest its centre. Tap the map to move it, tap a title to pin that work.';
  document.querySelector('[data-z="fit"]').title = 'Show the whole map';
}
if (!/Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent)) $('find-kbd').textContent = 'Ctrl+K';
if (BUILD.public) $('jig-link').hidden = true;   // a public build reads no jig settings from an address, so it offers no link that carries them
glc.setAttribute('aria-label', 'Map of ' + int(MT.works) + ' works in ' + REG.length + ' regions. ' + (touchy() ? 'Drag to pan, pinch to zoom, tap a dot to pin its work.' : 'Drag to pan, scroll to zoom, Shift and drag to draw a box.'));
sizeCanvas();
st.xOk = true;   // every module is in: the X may read them
st.tab = AREA.preview ? 'preview' : 'about';   // a visit starts on About: what this is, how to use it, three works to open. An address that names a focus, a work or a filter opens Focus (applyHash)
if (location.hash && location.hash.length > 2) applyHash(location.hash, true);
st.loadKey = focusKey(st.focus); st.loadJig = st.jig; st.loadDebug = st.debug;
st.staticEntry = $('entry') ? $('entry').textContent : '';   // build.py's start, for the self test to compare
st.staticSparks = [...document.querySelectorAll('#entry .spark svg')].map((x) => x.outerHTML);   // and its month lines, mark for mark
paintBar(); paintLegend(); renderTimeline(); setTab(st.tab, true); renderPanel(); renderPin();
/* a reload keeps the browser's history entry: the trail resumes at its step, so Back here and the browser's Back agree */
if (history.state && history.state.atlas && history.state.n > 0) { hist.at = hist.top = history.state.n; }
hist.list[hist.at] = { fk: focusKey(st.focus), f: { ...st.focus } };
try { history.replaceState(histState(), '', location.hash || stateHash()); } catch (e) { hist.native = false; }
paintNav(); mountCompass();
/* the region names' serif is drawn only on the canvas: the first frame waits for it, at most SERIF_WAIT ms (then the
   names start in the system's serif italic and are drawn again when it comes) */
const serifIn = document.fonts && document.fonts.load ? document.fonts.load(SERIF_FACE).catch(() => null) : Promise.resolve();
await Promise.race([serifIn, new Promise((ok) => setTimeout(ok, SERIF_WAIT))]);
drawNow(1e9);
{ const pr = $('poster'); st.posterCheck = pr && !pr.hidden ? { r: pr.getBoundingClientRect(), m: mapEl.getBoundingClientRect(), v: { ...st.view } } : null; }   // for the self test
document.body.classList.remove('loading'); errArmed = true; dropPoster();
const fontsReady = document.fonts && document.fonts.ready ? Promise.all([serifIn, document.fonts.ready]) : Promise.resolve();
fontsReady.then(() => {
  mcache.clear(); tw10.clear(); regFontsIn(); resetSprites(); dirty.place = true;
  layoutOverlays(st.view.W);   // the maker line is fitted by its width, which the web font sets
  paintBar();   // and the find field's hint by the room the font leaves it
  drawNow(1e9); booted = true; window.atlasReady = true;
});
/* the find bar's slow first use made ahead: the works' search index, after 3 s without input, when the page is idle.
   The compass (when the build has it) is never fetched ahead: it loads the first time the find field is used. */
{
  let lastInput = performance.now();
  for (const ev of ['pointermove', 'pointerdown', 'wheel', 'keydown']) window.addEventListener(ev, () => { lastInput = performance.now(); }, { passive: true, capture: true });
  const ahead = () => {
    if (WSEARCH) return;
    if (performance.now() - lastInput < 3000) { setTimeout(ahead, 1000); return; }
    (window.requestIdleCallback ? (f) => requestIdleCallback(f, { timeout: 1000 }) : (f) => setTimeout(f, 0))(() => workIndex());
  };
  setTimeout(ahead, 3000);
}
let rt = 0;
/* a window made narrow while the range plays: a phone's strip is closed until its button opens it, and a closed strip does not play */
new ResizeObserver(() => { clearTimeout(rt); rt = setTimeout(() => { if (phone() && !stripUp()) stopPlay(); sizeCanvas(); renderTimeline(); paintBar(); paintTimeBtn(); redraw(); }, 100); }).observe(mapEl);
/* a phone: the name is the way back to the start. A tap on it closes what is open (the pinned work, the Lens, the
   focus), shows the About tab at the half stop and fits the map. The filters stay on: they have their own marks.
   On a laptop the name is a plain link to the page's own address. */
document.querySelector('.topbar .name').addEventListener('click', (e) => {
  if (!phone()) return;
  e.preventDefault();
  if (st.picked >= 0) pick(-1);
  if (LP.on) setTool('pan');
  if (!isEmpty(st.focus)) commit({ where: null, what: null }, { tab: AREA.preview ? 'preview' : 'about' });
  { const start = AREA.preview ? 'preview' : 'about'; if (st.tab !== start) setTab(start, true); }
  if (st.sheet !== 1) setSheet(1);
  renderPanel(); $('scroll').scrollTop = 0; scheduleHash();
  fitHome();
});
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
  /* the graph, for the checks: in when it has loaded; a node by its id or name */
  graph: { ready: () => graphReady().then((g) => !!g), ids: () => (GX ? GX.nodes.map((x) => x.id) : []), open: (id) => { const nd = GX && (GX.byId.get(id) || GX.nodes.find((x) => x.name === id)); if (nd) openNode(nd); return !!nd; }, lines: (on) => { if (on != null) setLines(on); return st.gx ? st.gx.ends.filter((o) => o.lit !== false).map((o) => ({ to: o.node != null ? GX.nodes[o.node].id : M.ID[o.i], on: o.on, named: !!(o.show || o.box) })) : []; } },
  view: () => ({ ...st.view }), slot: () => compassSlot, asked: () => st.compassAsked || '',
};
