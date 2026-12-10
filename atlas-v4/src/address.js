/* address.js: Back and Forward, and the address. Every change of where or what is a history step (pushState); the
   view of a step comes back with it. The address keeps v3's keys, so an atlas-v3 link opens the same view here:
   w (the window), l (the what: p:<phrase> or k:<current>), z (the view), t (the tab), pl (a region r<code>, a cluster
   c<code> or a spot s:<phrase>@<x>,<y>, the phrase's spot nearest that point, so a link survives new data; the old
   s<j> still opens), b (a box), nb (a work's neighbourhood), cq=1 (the phrase from the compass), src (the
   sources filter, #src=chi,uist; an older sd, the side, still opens), tm, hl, f (time), wc, fp, fw, fd (the focus switches), it (the pinned work), j (the jig, its changes from
   the defaults), jig=1 (the jig open; it is closed for a visitor), pn=0, in=0.
   Exports: hist, histStep, goHist, scheduleHash, writeHash, applyHash, stateHash. */
const hist = { at: 0, top: 0, list: [], native: true };
let lastPop = 0, hashT = 0, applying = false;
const histState = () => ({ atlas: 1, n: hist.at, fk: focusKey(st.focus) });
function histStep(replace) {
  if (!replace) { hist.at++; hist.top = hist.at; }
  hist.list.length = hist.at + 1;
  hist.list[hist.at] = { fk: focusKey(st.focus), f: { ...st.focus } };
  try { (replace ? history.replaceState : history.pushState).call(history, histState(), '', stateHash()); } catch (e) { hist.native = false; }
  paintNav();
}
function goHist(d) {
  const j = hist.at + d;
  if (j < 0 || j > hist.top) return;
  if (hist.native) { try { history.go(d); return; } catch (e) { hist.native = false; } }
  toHist(j, null);
}
function toHist(j, z) {
  const e = hist.list[j];
  hist.at = j;
  if (e) restoreFocus(e.f, e.fk);
  if (z) { stopFly(); flyTo(clampV({ ...st.view, k: z.k, cx: z.cx, cy: z.cy }), 260); }
  paintNav();
}
function restoreFocus(f, fk) {
  const snap = cxCache.get(fk);
  if (f.what && f.what.cmp && snap && core) { Object.assign(cx, snap); cx.on = true; cx.status = 'ready'; cx.error = ''; }
  commit(f, { fromHist: true, keepScroll: false });
  if (f.what && f.what.cmp && f.what.k === 'p' && !(snap && core)) openCompassOn(f.what.t);
}
window.addEventListener('popstate', (e) => {
  lastPop = performance.now();
  const s = e.state, o = CA.decodeHash(location.hash);
  if (s && s.atlas) {
    if (!hist.list[s.n] || hist.list[s.n].fk !== s.fk) hist.list[s.n] = { fk: s.fk, f: focusFromKey(s.fk, 'hist') };
    hist.top = Math.max(hist.top, s.n);
    toHist(s.n, o.z || { k: 1, cx: 0.5, cy: 0.5 });
    /* a step with no focus that was left on the About tab (the start) comes back on it; the step's address says so
       when this visit no longer remembers (a page loaded again) */
    if (isEmpty(st.focus) && (o.t === 'about' || o.t === 'preview') && st.tab !== o.t) { setTab(o.t, true); renderPanel(); }
  } else if (location.hash.length > 2) applyHash(location.hash);
});
const scheduleHash = () => { if (applying) return; clearTimeout(hashT); hashT = setTimeout(() => { st.invDue = true; redraw(); writeHash(); }, 250); };
const whatUrl = (wt) => (!wt ? '' : wt.k === 'p' ? 'p:' + VOC[wt.t][0] : wt.k === 'k' || wt.k === 'e' ? wt.k + ':' + wt.id : '');
const whereUrl = (wh) => (!wh ? '' : wh.k === 'r' ? 'r' + REG[wh.id].code : wh.k === 'c' ? 'c' + CL[wh.id].code : wh.k === 'b' ? 'b' + wh.B.map((x) => Math.round(x * 1e4)).join(',') : wh.k === 's' ? spotUrl(wh.j) : 'n' + M.ID[wh.i]);
const clamp01 = (x) => Math.min(1, Math.max(0, x));
const spotUrl = (j) => 's:' + VOC[TERMS[j][0]][0] + '@' + Math.round(TERMS[j][1] * 1e4) + ',' + Math.round(TERMS[j][2] * 1e4);
function spotFromUrl(v) {   // ':<phrase>@<x>,<y>' -> the phrase's spot nearest the point
  const at = v.lastIndexOf('@'), t = at > 1 ? VKEY.get(v.slice(1, at)) : undefined;
  if (t == null) return -1;
  const [x, y] = v.slice(at + 1).split(',').map((q) => +q / 1e4);
  let best = -1, bd = Infinity;
  for (let j = 0; j < TN; j++) if (TERMS[j][0] === t) { const d = Number.isFinite(x) && Number.isFinite(y) ? (TERMS[j][1] - x) ** 2 + (TERMS[j][2] - y) ** 2 : -TERMS[j][3]; if (d < bd) { bd = d; best = j; } }
  return best;
}
function whereFromUrl(s, how) {
  if (!s) return null;
  const k = s[0], v = s.slice(1);
  if (k === 'r') { const r = REG.findIndex((g) => g.code === v); return r >= 0 ? { k, id: r, how } : null; }
  if (k === 'c') return codeToId.has(v) ? { k, id: codeToId.get(v), how } : null;
  if (k === 'b') { const B = v.split(',').map((x) => +x / 1e4); return B.length === 4 && B.every(Number.isFinite) ? { k, B: CA.normBox([clamp01(B[0]), clamp01(B[1])], [clamp01(B[2]), clamp01(B[3])]), how } : null; }
  if (k === 'n' && ID_INDEX.has(v)) { const i = CA.workOf(M, ID_INDEX.get(v)); return { k, i, ids: CA.nearestWorks(M, i, NEIGH_K), how }; }
  if (k === 's' && v[0] === ':') { const j = spotFromUrl(v); return j >= 0 ? spotWhere(j, how) : null; }
  if (k === 's' && /^\d+$/.test(v) && +v < TN) return spotWhere(+v, how);
  return null;
}
function whatFromUrl(l, cq, how) {
  if (!l) return null;
  const k = l[0], v = l.slice(2);
  if (k === 'p') { const t = VKEY.has(v) ? VKEY.get(v) : -1; return t >= 0 ? { k: 'p', t, cmp: !!cq, how } : null; }
  if (k === 'k') return CUR[+v] ? { k: 'k', id: +v, how } : null;
  if (k === 'e') return graphWhat(v, how);
  return null;
}
function stateHash() {
  const v = st.view, home = v && Math.abs(v.k - 1) < 1e-4 && Math.abs(v.cx - 0.5) < 1e-4 && Math.abs(v.cy - 0.5) < 1e-4, wh = st.focus.where;
  return CA.encodeHash({ w: [MONTHS[st.win[0]], MONTHS[st.win[1]]], l: whatUrl(st.focus.what), b: wh && wh.k === 'b' ? wh.B : null, z: v && !home ? { k: v.k, cx: v.cx, cy: v.cy } : null, t: st.tab, x: xHash() });
}
function xHash() {
  const x = {}, f = st.focus;
  for (const k of Object.keys(TM_DEF)) if (TM[k] !== TM_DEF[k]) x[k] = TM[k];
  if (f.where && (f.where.k === 'r' || f.where.k === 'c' || f.where.k === 's')) x.pl = whereUrl(f.where);
  if (f.where && f.where.k === 'n') x.nb = M.ID[f.where.i];
  if (f.what && f.what.k === 'p' && f.what.cmp) x.cq = '1';
  if (lensOn()) x.src = srcToAddr(srcIdx());   // the sources filter: #src=chi,uist
  if (FJ.wc !== FDEF.wc) x.wc = FJ.wc;
  if (FJ.phr !== FDEF.phr) x.fp = FJ.phr; if (FJ.work !== FDEF.work) x.fw = FJ.work; if (FJ.draw !== FDEF.draw) x.fd = FJ.draw;
  if (st.picked >= 0) x.it = KEYS ? KEYS[st.picked] : M.ID[st.picked];   // the stable key once keys.v1.json is in (share.js)
  if (!BUILD.public) {   // a public build ignores both when it reads an address, so it never writes them
    const jd = jDiff(); if (Object.keys(jd).length) x.j = JSON.stringify(jd);
    if (st.jig) x.jig = '1';
  }
  if (!st.panel) x.pn = '0';
  if (!st.intro) x.in = '0';
  if (st.entry !== ENTRY_DEF) x.entry = st.entry;
  return x;
}
/* the current step keeps its state (Back and Forward read it), so the hash is rewritten in place */
function writeHash() { const h = stateHash(); if (location.hash !== h) { try { history.replaceState(history.state && history.state.atlas ? history.state : histState(), '', h); } catch (e) { /* sandboxed frames */ } } }
function applyHash(h, first) {
  const o = CA.decodeHash(h);
  applying = true;
  try {
    const x = o.x || {};
    for (const k of Object.keys(TM_DEF)) TM[k] = x[k] != null && TM_OK[k].includes(x[k]) ? x[k] : TM_DEF[k];
    if (o.w) { const a = MONTHS.indexOf(o.w[0]), b = MONTHS.indexOf(o.w[1]); if (a >= 0 && b >= 0) st.win = [Math.min(a, b), Math.max(a, b)]; }
    if (TM.tm === 'decay') st.win = [0, LASTM];
    const tools = !BUILD.public;   // a launch build (build_site.py --launch) ignores the jig, its settings and the start variants in an address
    let jo = {}; try { jo = x.j && tools ? JSON.parse(x.j) : {}; } catch (e) { jo = {}; }
    applyJ({ ...JDEF, ...jo });
    applyF({ wc: x.wc, phr: x.fp, work: x.fw, draw: x.fd });
    st.lens = { src: srcFromAddr(x.src, x.sd).map((k) => SRC.units[k].key) };   // an older address's side (sd) too
    st.entry = tools && ENTRY_OK.includes(x.entry) ? x.entry : ENTRY_DEF;
    st.jig = tools && x.jig === '1'; st.panel = x.pn !== '0'; st.intro = x.in !== '0';
    if (st.jig) document.body.classList.add('jig-avail');
    document.body.classList.toggle('jig-on', st.jig); document.body.classList.toggle('panel-on', st.panel);
    $('jig-open').setAttribute('aria-pressed', String(st.jig));
    $('intro').dataset.open = st.intro ? '1' : '0'; $('intro-x').textContent = st.intro ? 'Hide' : 'Show';
    /* a phone's sheet is never closed. The address a visit opens with (first) sets its stop: the peek when it has the
       panel closed, half or higher when it names a focus, so a shared place lands with its picks on screen. A later
       address (Back, Forward, one edited by hand) leaves the sheet at the stop the visitor put it at */
    if (phone()) { if (first) st.sheet = x.pl || x.nb || o.b || o.l ? Math.max(1, st.sheet) : x.pn === '0' ? 0 : st.sheet; sheetMark(); $('panel').style.height = ''; }
    /* the time strip stands over the lowest stop only: an address that brings the sheet up closes it, as a drag does */
    if (st.timeOpen && (st.sheet > 0 || !phone())) { st.timeOpen = false; document.body.classList.remove('time-open'); stopPlay(); }
    sizeCanvas();
    st.view = o.z ? clampV({ ...st.view, k: o.z.k, cx: o.z.cx, cy: o.z.cy }) : homeView(st.view.W, st.view.H);
    const where = whereFromUrl(x.pl, 'address') || (o.b && o.b.length === 4 && o.b.every(Number.isFinite) ? { k: 'b', B: CA.normBox([clamp01(o.b[0]), clamp01(o.b[1])], [clamp01(o.b[2]), clamp01(o.b[3])]), how: 'address' } : null) || whereFromUrl(x.nb ? 'n' + x.nb : '', 'address');
    const what = whatFromUrl(o.l || '', x.cq === '1', 'address');
    if (cx.on) closeCompassQuiet();
    st.focus = { where, what }; st.ask = null; st.offer = null;
    if (!st.intro) st.gestured = true;
    st.picked = x.it && ID_INDEX.has(x.it) ? ID_INDEX.get(x.it) : -1;
    if (x.it && st.picked < 0 && x.it.includes(':')) openWorkKey(x.it, !!o.z);   // a shared work: its stable key (share.js)
    /* an address without a tab (a shared place or work, a hand-made link): Focus when it names a focus, a work, a
       filter or a start variant, else About, where a visit starts */
    setTab(o.t || (where || what || timeOn() || lensOn() || (tools && x.entry) ? 'focus' : AREA.preview ? 'preview' : x.it ? 'focus' : 'about'), true);
  } finally { applying = false; }
  dirty.dots = dirty.focus = dirty.ground = true;
  st.fromAbout = false;
  paintTM(); renderTimeline(); paintBar(); paintWindow(); paintLegend(); renderPanel(); renderPin(); pinRoom(); paintSrcList(); redraw();
  if (st.focus.what && st.focus.what.cmp && st.focus.what.k === 'p') openCompassOn(st.focus.what.t);
  /* a named thing (#l=e:<id>) is known once the graph is in */
  if (/^e:/.test(o.l || '') && !st.focus.what) graphReady().then(() => { const w = graphWhat(o.l.slice(2), 'address'); if (w && !st.focus.what) commit({ where: st.focus.where, what: w }, { replace: true, tab: o.t }); });
  else if (!isEmpty(st.focus) || st.picked >= 0) graphWant();
}
/* a hand-edited address (not a step of the trail: popstate handles those) */
window.addEventListener('hashchange', () => { if (performance.now() - lastPop < 80) return; if (location.hash !== stateHash()) { applyHash(location.hash); histStep(true); } });
