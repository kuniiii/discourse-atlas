/* debug.js: the page says why everything is drawn.
   atlasTrace: a ring buffer of the last 500 entries { t, kind, what, why, data }: input, state, draw (a frame whose
   scene differs from the last), panel, warn (an invariant that failed). atlasWhy(): the scene now, every layer with
   its count and rule. atlasInv(): the invariants now. The overlay: ?debug=1 or Cmd/Ctrl+Shift+D (on #ov, the 2D layer).
   Exports: trace, sceneEnd, checkInvariants, drawDebug, setDebug, tagPiece, ulAll, hoverOverTag. */
const tagTxt = (fs) => (fs.tag ? fs.tag.name + ' ' + fs.tag.sub : 'none');   // a phrase alone may have no tag (scene.js tagAt)
const TRACE_N = 500, traceBuf = new Array(TRACE_N), T0 = performance.now();
let traceAt = 0, traceN = 0, dbgQueued = 0, invT = 0;
const traceCost = { frames: 0, ms: 0, max: 0 }, invStats = { runs: 0, warns: 0, byRule: {} }, lastWarn = new Map();
function trace(kind, what, why, data) {
  traceBuf[traceAt] = { t: Math.round(performance.now() - T0), kind, what, why: why || '', data: data === undefined ? null : data };
  traceAt = (traceAt + 1) % TRACE_N; traceN++;
  if (kind === 'state') { st.invDue = true; st.stateSeq = (st.stateSeq || 0) + 1; }
  if (st.debug && !dbgQueued) dbgQueued = requestAnimationFrame(() => { dbgQueued = 0; paintDebugLog(); });
}
const traceList = (n) => { const m = Math.min(traceN, TRACE_N), out = []; for (let k = m - Math.min(m, n || m); k < m; k++) out.push(traceBuf[(traceAt - m + k + TRACE_N) % TRACE_N]); return out; };
window.atlasTrace = {
  entries: (n) => traceList(n), last: (n) => traceList(n || 20), clear: () => { traceAt = 0; traceN = 0; },
  get count() { return traceN; }, get size() { return TRACE_N; },
  cost: () => ({ frames: traceCost.frames, meanMs: traceCost.frames ? traceCost.ms / traceCost.frames : 0, maxMs: traceCost.max }),
  inv: () => ({ ...invStats, byRule: { ...invStats.byRule } }),
  text: (n) => traceList(n || 40).map((e) => e.t + 'ms ' + e.kind.padEnd(5) + ' ' + e.what + (e.why ? ' (' + e.why + ')' : '')).join('\n'),
};
const ulAll = (sc) => { const seen = new Set(), out = []; for (const u of (sc.focus && sc.focus.ul) || []) if (!seen.has(u.j)) { seen.add(u.j); out.push(u); } return out; };
function sceneLine(sc) {
  const fs = sc.focus;
  return 'band ' + sc.band + ': ' + sc.terms + ' words, ' + sc.regions + ' region names' + (sc.marks ? ', ' + sc.marks + ' marks' : '') + (sc.rings ? ', ' + sc.rings + ' compass marks' : '') +
    (fs ? (fs.drag ? '; a box being drawn' : '; focus ' + fs.key + ' ' + fs.mode + ' ' + fs.shape + ', tag “' + tagTxt(fs) + '”') : '; no focus') + (sc.hover ? ', hover ' + sc.hover : '');
}
/* one summary per frame; a trace entry when it differs from the last */
function sceneEnd(v, Lf, sc0) {
  const t0 = performance.now();
  let nt = 0, nr = 0, nm = 0, ncp = 0;
  for (const L of st.drawn) { const k = L.kind; if (k === 't') nt++; else if (k === 'r') nr++; else if (k === 'm') nm++; else if (k === 'cp') ncp++; }
  const fs = st.fscene, hv = st.hover ? st.hover.kind + ':' + st.hover.id : '', band = Lf.band;
  const sc = { band, k: v.k, fog: J.fog, lean: !!(J.lean && J.leanS > 0), contours: J.lev >= 2 ? terrain().levels.length : 0, dots: st.dotsDrawn, focusInView: fs ? fs.inView || 0 : 0, terms: nt, placed: Lf.P.terms.length,
    regions: nr, marks: nm, rings: ncp, focus: fs, hover: hv, picked: st.picked, seq: st.stateSeq || 0, fkey: focusKey(st.focus) };
  st.scene = sc;
  if (band !== st.lastBand) { if (st.lastBand != null) trace('state', 'zoom band ' + st.lastBand + ' to ' + band, 'zoom ' + v.k.toFixed(2) + ' passed ' + BANDS[band]); st.lastBand = band; }
  const sig = band + '|' + sc.fog + sc.lean + sc.contours + '|' + sc.placed + '|' + nr + '|' + nm + '|' + ncp + '|' + (fs ? fs.key + '|' + fs.mode + '|' + fs.shape + '|' + tagTxt(fs) : '-') + '|' + hv + '|' + st.picked;
  if (sig !== st.sceneSig) { st.sceneSig = sig; trace('draw', sceneLine(sc), 'the scene changed', { band, terms: nt, regions: nr, focus: fs ? fs.key : '', tag: fs ? tagTxt(fs) : '', hover: hv }); }
  // the invariants run by themselves only on the test page or with the debug overlay (atlasInv() runs them any time)
  if (st.invDue) { st.invDue = false; if (BUILD.test || st.debug) { clearTimeout(invT); invT = setTimeout(checkInvariants, 60); } }
  const dt = performance.now() - t0;
  traceCost.frames++; traceCost.ms += dt; if (dt > traceCost.max) traceCost.max = dt;
}
const pt = (x, y) => Math.round(x) + ',' + Math.round(y);
window.atlasWhy = function () {
  const sc = st.scene, v = st.view, f = st.focus, out = [];
  if (!sc) return ['nothing drawn yet'];
  out.push('View: zoom ' + v.k.toFixed(2) + ', band ' + sc.band + ' (bands start at ' + BANDS.join(', ') + '). Words at ' + sizeK(v.k).toFixed(2) + ' times their base size (k^0.162, at most ' + SIZE_CAP + ').');
  out.push('Fog: ' + (sc.fog ? 'on (jig: fog), the density of every work, grey.' : 'off (jig: fog).') + (sc.lean ? ' Lean tint on (jig).' : ''));
  out.push('Contours: ' + (sc.contours ? sc.contours + ' hairlines at density quantiles of every work (jig: contour lines).' : 'none (jig).'));
  out.push('Dots: ' + (sc.dots ? int(sc.dots) + ' works in view drawn quiet; outside the window or a lens at 12%.' : 'the quiet dots are hidden at this zoom (they fade in as you zoom in).') + (sc.focusInView ? ' ' + int(sc.focusInView) + ' of the focus’s works in view are drawn on top (below).' : ''));
  out.push('Words: ' + sc.terms + ' drawn of ' + sc.placed + ' placed for band ' + sc.band + ' (a word is a phrase where its works crowd, placed by build.py; greedy, biggest first; one that would overlap another fades out).');
  out.push('Region names: ' + sc.regions + (v.k <= REG_OFF[0] ? ' (shown up to zoom ' + REG_OFF[0] + ').' : v.k < REG_OFF[1] ? ' (fading out until zoom ' + REG_OFF[1] + ').' : ' (gone above zoom ' + REG_OFF[1] + ').') + ' Each sits at its region’s deepest cell.');
  if (sc.marks) out.push('Reading marks: ' + sc.marks + ' (jig: reading marks).');
  const fs = sc.focus;
  if (isEmpty(f) || !fs) out.push('Focus: none, the whole map. No outline, no tag.');
  else if (fs.drag) out.push('A box being drawn: its outline and count replace the focus until the drag ends (tag “' + tagTxt(fs) + '”).');
  else {
    const Gm = focusGeom(f), S = fStats();
    out.push('Focus: ' + focusTitle(f) + ' = where ' + (f.where ? whereKey(f.where) + ' (' + whereName(f.where) + ')' : 'the whole map') + (f.what ? ', what ' + whatKey(f.what) + ' (' + whatName(f.what) + ')' : '') + '. ' + fmtW(S.n) + ' works counted (' + timeLabel() + (lensOn() ? ', ' + lensWords() : '') + ').');
    out.push('Treatment: ' + fs.mode + (fs.dim ? ' (paper at ' + Math.round(DIM * 100) + '% over everything outside the outline' + (f.where && (f.what || f.where.k === 's') ? ', ' + Math.round(DIM_IN * 100) + '% inside it' : '') + ')' : '') + '.');
    out.push('Outline: ' + (Gm.stroke ? Gm.rule + '; ' + Gm.pieces.length + (Gm.pieces.length === 1 ? ' piece' : ' pieces') + ': ' + Gm.pieces.map((p, k) => 'piece ' + (k + 1) + ' holds ' + p.n).join(', ') + '; ' + Gm.inside + ' of ' + Gm.n + ' counted works inside (' + Math.round(100 * Gm.share) + '%).' : Gm.rule + '.'));
    const tp = tagPiece(Gm, fs);
    if (!fs.tag) out.push('Tag: none (a phrase alone with no word on the map and no clear group; the chip names it).');
    else out.push('Tag: “' + fs.tag.name + ' ' + fs.tag.sub + '” at ' + pt(fs.tag.x, fs.tag.y) + (tp >= 0 ? ', on piece ' + (tp + 1) + ' (holds ' + Gm.pieces[tp].n + ')' : ', on no piece') + (Gm.pieces.length ? '; the piece with most works is piece 1 (' + Gm.pieces[0].n + ').' : '.'));
    out.push('Focus dots: ' + fs.on + ' drawn strong in the side colours, ' + (fs.inView - fs.on) + ' faded (outside the window or a lens); ' + fs.inView + ' of the focus’s works are in view.');
    const uls = ulAll(sc);
    if (f.what && f.what.k === 'p') out.push(uls.length ? 'What word: ' + uls.map((u) => '“' + termText(u.j) + '” at ' + pt(VX(v, u.x), VY(v, u.y)) + (Gm.stroke ? (insideRings(Gm.rings, u.x, u.y) ? ' inside the outline' : ' OUTSIDE the outline') : '')).join('; ') + '.' : 'What word: not drawn at this zoom (no placed instance in view).');
  }
  const lc = st.lastClick;
  if (lc) out.push('Click: the word “' + lc.word + '” (mark ' + lc.j + ', level ' + lc.level + ', radius ' + fmt.one(100 * termR(lc.j)) + '%) with wc=' + lc.mode + ': ' + lc.rule + '. Before: ' + (lc.before === '|' ? 'nothing' : lc.before) + '; opened: ' + (lc.after === '|' ? 'nothing' : lc.after) + ', ' + fmtW(lc.n) + ' works' + (lc.after === focusKey(f) ? '.' : ' (the focus has changed since).'));
  if (f.where && f.where.k === 's' && fs) out.push('Other spots: ' + st.spotMarks.length + ' of ' + otherSpots(f.where).length + ' in view, dashed rings with the word and its count' + (st.spotMarks.length ? ' (' + st.spotMarks.map((m) => m.n).join(', ') + ')' : '') + '.');
  if (f.where && fs && !fs.drag) out.push('Titles: ' + st.titles.length + ' in place of the picks (or the panel’s first) ' + Math.min(TITLE_N, calloutWorks(f).length) + (st.titlesSkipped.length ? ', ' + st.titlesSkipped.length + ' out of view or left out (no room)' : '') + (st.titles.length ? ': ' + st.titles.map((t) => (t.grp === 'spot' ? 'other spot ' : '') + t.rank + ' “' + t.text + '” (' + (t.side < 0 ? 'left' : 'right') + ', leader ' + t.lead + ' px)').join('; ') : '') + '.');
  if (sc.rings) out.push('Compass marks: ' + sc.rings + ' (the what came from the compass).');
  if (st.hover) { const el = tip.el(); out.push('Hover: ' + sc.hover + (el && !el.hidden ? ', card at ' + pt(el.getBoundingClientRect().left, el.getBoundingClientRect().top) : '') + '.'); }
  if (st.picked >= 0) out.push('Card: work ' + M.ID[st.picked] + ' pinned beside its dot (Esc closes it).');
  return out;
};
/* which piece the tag sits on: the piece whose screen box the tag touches (or sits just above), nearest first */
function tagPiece(Gm, fs) {
  const v = st.view, t = fs.tag; let best = -1, bd = 1e9;
  if (!t) return -1;
  Gm.pieces.forEach((p, k) => {
    const x0 = VX(v, p.b[0]), x1 = VX(v, p.b[2]), y0 = VY(v, p.b[1]), y1 = VY(v, p.b[3]);
    const dx = Math.max(0, x0 - (t.x + t.w), t.x - x1), dy = Math.max(0, y0 - (t.y + t.h + 40), t.y - y1), d = Math.hypot(dx, dy);
    if (d < 12 && d < bd) { bd = d; best = k; }
  });
  return best;
}
function hoverOverTag() {
  const el = tip.el(), t = st.tagRect;
  if (!el || el.hidden || !t || !st.hover) return null;
  const a = el.getBoundingClientRect(), c = glc.getBoundingClientRect(), tx = c.left + t.x, ty = c.top + t.y;
  return a.left < tx + t.w && a.right > tx && a.top < ty + t.h && a.bottom > ty;
}
/* the invariants, after every state change (and when the view settles); judged only against a frame drawn after the
   last state change; a failure is looked at again 300 ms later (the panel renders late after a window change) */
function checkInvariants(again) {
  if (!st.scene || st.scene.seq !== (st.stateSeq || 0) || st.scene.fkey !== focusKey(st.focus)) { st.invDue = true; redraw(); return st.inv; }
  const f = st.focus, fs = st.scene.focus, v = st.view, res = [];
  const ok = (rule, pass, detail) => res.push({ rule, pass: pass === null ? null : !!pass, detail: detail || '' });
  invStats.runs++;
  if (isEmpty(f) || !fs || fs.drag) ok('focus drawn', true, isEmpty(f) ? 'no focus' : 'a box being drawn');
  else {
    const Gm = focusGeom(f), ins = v.ins, open = [ins.l, ins.t, v.W - ins.r, v.H - ins.b], t = fs.tag;
    const inView = !t || t.x >= open[0] - 1 && t.y >= open[1] - 1 && t.x + t.w <= open[2] + 1 && t.y + t.h <= open[3] + 1;
    const p0 = Gm.pieces[0], vis = p0 && VX(v, p0.b[2]) > open[0] && VX(v, p0.b[0]) < open[2] && VY(v, p0.b[3]) > open[1] && VY(v, p0.b[1]) < open[3], tp = tagPiece(Gm, fs);
    /* a place's tag sits on its biggest piece; a phrase or a question alone has its tag by its word or over a clear group
       of its works, else none (scene.js tagAt; a phone only by its word) */
    if (!f.where && !Gm.stroke) ok('tag on the main piece, in view', inView, (t ? 'a phrase alone: its tag' : 'a phrase alone: no tag') + '; in view: ' + inView);
    else if (!t) ok('tag on the main piece, in view', false, 'a place with no tag');
    else if (!p0) ok('tag on the main piece, in view', inView, 'no piece; tag in view: ' + inView);
    else if (!vis) ok('tag on the main piece, in view', inView ? null : false, 'the main piece is out of view; tag in view: ' + inView);
    else ok('tag on the main piece, in view', inView && tp === 0, (tp >= 0 ? 'tag on piece ' + (tp + 1) : 'tag on no piece') + ' of ' + Gm.pieces.length + ' (main holds ' + p0.n + ' of ' + Gm.n + '); in view: ' + inView);
    if (weighted()) ok('drawn = counted (in view)', null, 'recency decay: works are weighted, not counted');
    else {
      const vr = [WX(v, -8), WY(v, -8), WX(v, v.W + 8), WY(v, v.H + 8)];
      let cin = 0; for (const i of Gm.works) if (M.X[i] >= vr[0] && M.X[i] <= vr[2] && M.Y[i] >= vr[1] && M.Y[i] <= vr[3]) cin++;
      ok('drawn = counted (in view)', cin === fs.on, fs.on + ' drawn strong, ' + cin + ' counted in view');
    }
    if (Gm.stroke) ok('80% inside the outline', Gm.share >= 0.8, Gm.inside + ' of ' + Gm.n + ' (' + Math.round(100 * Gm.share) + '%), ' + Gm.pieces.length + ' pieces');
    else ok('80% inside the outline', null, 'no outline drawn: ' + Gm.rule);
    const uls = ulAll(st.scene);
    if (!uls.length) ok('what word among its works', null, f.what && f.what.k === 'p' ? 'not drawn' : 'no phrase');
    else {
      const bad = uls.filter((u) => (Gm.stroke ? !insideRings(Gm.rings, u.x, u.y) : Gm.works.filter((i) => Math.hypot(M.X[i] - u.x, M.Y[i] - u.y) < 0.03).length < Math.min(3, Gm.n)));
      ok('what word among its works', !bad.length, uls.length + ' drawn, ' + bad.length + ' away from the focus');
    }
    const stale = [];
    if (fs.key !== focusKey(f)) stale.push('tag of ' + fs.key);
    if (st.scene.rings && !(f.what && f.what.cmp)) stale.push(st.scene.rings + ' compass marks');
    if (uls.some((u) => !f.what || TERMS[u.j][0] !== f.what.t)) stale.push('an underlined word of another phrase');
    if (st.treat.length > 1) stale.push(st.treat.length + ' treatments');
    ok('no layer from an earlier focus', !stale.length, stale.join(', ') || 'none');
    const lc = st.lastClick;
    if (!lc || lc.after !== focusKey(f)) ok('word click opened its own', null, 'no word click for this focus');
    else if (lc.after === '|') ok('word click opened its own', true, '“' + lc.word + '” again: closed its spot');
    else if (lc.mode === 'spot') { const sw = spotWhere(lc.j), good = f.where && f.where.k === 's' && f.where.j === lc.j && !f.what && fStats().nAll === sw.ids.length; ok('word click opened its own', good, '“' + lc.word + '” spot: ' + fStats().nAll + ' works open, ' + sw.ids.length + ' under the word (tooltip ' + TERMS[lc.j][3] + '), from ' + (lc.before === '|' ? 'nothing' : lc.before)); }
    else { const wc = wordCluster(lc.j), good = f.where && f.where.k === 'c' && f.where.id === wc.c; ok('word click opened its own', good, '“' + lc.word + '” place: ' + clusterName(wc.c, 30) + ' (' + wc.rule + '), from ' + (lc.before === '|' ? 'nothing' : lc.before)); }
    if (!f.where) ok('titles in place', null, 'no place open');
    else {
      const T5 = new Set(calloutWorks(f).slice(0, TITLE_N)), tl = st.titles, mine = tl.filter((x) => x.grp === 'focus'), hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
      const bad = tl.filter((x, k) => (x.grp === 'focus' && !T5.has(x.i)) || (st.tagRect && hit(x.box, st.tagRect)) || tl.some((u, m) => m !== k && hit(x.box, u.box)));
      ok('titles in place', mine.length <= TITLE_N && !bad.length, mine.length + ' of ' + T5.size + ' drawn' + (tl.length > mine.length ? ', ' + (tl.length - mine.length) + ' for the other spots' : '') + (st.titlesSkipped.length ? ', ' + st.titlesSkipped.length + ' out of view' : '') + (bad.length ? ', ' + bad.length + ' overlap or not the panel’s' : ''));
    }
    const hc = hoverOverTag();
    ok('hover card clear of the tag', hc === null ? null : !hc, hc === null ? 'no card' : hc ? 'the card covers the tag' : 'clear');
    const pc = $('fx-count'), pn = pc && pc.querySelector('b') ? pc.querySelector('b').textContent : null, tn = t ? t.sub.split(' ')[0] : null, sn = fmtW(fStats().n);
    const chips = document.querySelectorAll('#chips [data-chip="where"], #chips [data-chip="what"]').length, want = (f.where ? 1 : 0) + (f.what ? 1 : 0);
    if (st.tab !== 'focus' || pn == null) ok('panel = tag = bar', chips === want, 'panel not on the Focus tab; chips ' + chips + ' of ' + want);
    else ok('panel = tag = bar', pn === sn && (!t || tn === sn) && chips === want, 'panel ' + pn + ', tag ' + (t ? tn : 'none') + ', count ' + sn + ', chips ' + chips + ' of ' + want);
  }
  { // titles when zoomed in: never over each other, a word, a region name, a mark, a callout, a spot name or the tag
    const T = st.drawn.filter((L) => L.kind === 'zt'), O = st.drawn.filter((L) => L.kind !== 'zt' && (L.kind !== 't' || L.a == null || L.a > 0.05)).map((L) => L.box).concat(st.tagRect ? [st.tagRect] : []);
    const hit = (a, b) => a.x < b.x + b.w - 0.5 && b.x < a.x + a.w - 0.5 && a.y < b.y + b.h - 0.5 && b.y < a.y + a.h - 0.5;
    let bad = 0; T.forEach((A, n) => { if (T.some((B, m) => m > n && hit(A.box, B.box)) || O.some((B) => hit(A.box, B))) bad++; });
    ok('zoom titles clear', T.length ? !bad : null, T.length ? T.length + ' titles, ' + bad + ' over another label or the tag' : 'no titles at this zoom' + (J.ti ? '' : ' (switched off)'));
  }
  if (!again && res.some((r) => r.pass === false)) { clearTimeout(invT); invT = setTimeout(() => checkInvariants(true), 300); return st.inv; }
  st.inv = res;
  const fk = focusKey(f);
  for (const r of res) if (r.pass === false && lastWarn.get(r.rule) !== fk + '|' + r.detail) { lastWarn.set(r.rule, fk + '|' + r.detail); invStats.warns++; invStats.byRule[r.rule] = (invStats.byRule[r.rule] || 0) + 1; trace('warn', r.rule, r.detail, { focus: fk }); }
  if (st.debug) paintDebugLog();
  return res;
}
st.inv = [];
window.atlasInv = () => { checkInvariants(true); return st.inv.map((r) => ({ ...r })); };
function drawDebug(c, v) {
  const sc = st.scene, f = st.focus, fs = sc && sc.focus, labels = [];
  if (!sc) return;
  c.save(); c.setTransform(dpr, 0, 0, dpr, 0, 0); c.font = '500 10.5px ' + MONO; c.textBaseline = 'top'; c.textAlign = 'left';
  const lab = (x, y, text, col) => labels.push([x, y, text, col || '#B4235A']);
  if (fs && !fs.drag && !isEmpty(f)) {
    const Gm = focusGeom(f);
    Gm.pieces.forEach((p, k) => {
      c.strokeStyle = '#B4235A'; c.lineWidth = 1; c.setLineDash([3, 3]); c.strokeRect(VX(v, p.b[0]), VY(v, p.b[1]), VX(v, p.b[2]) - VX(v, p.b[0]), VY(v, p.b[3]) - VY(v, p.b[1])); c.setLineDash([]);
      lab(VX(v, (p.b[0] + p.b[2]) / 2) - 60, VY(v, p.b[3]) + 4, (Gm.stroke ? 'outline' : 'unstroked') + ' piece ' + (k + 1) + ' of ' + Gm.pieces.length + ': ' + p.n + ' of ' + Gm.n + ' works');
    });
    const tp = tagPiece(Gm, fs);
    if (fs.tag) lab(fs.tag.x, fs.tag.y + fs.tag.h + 2, 'tag: ' + (tp >= 0 ? 'on piece ' + (tp + 1) : 'on no piece') + (tp === 0 ? ' (most works)' : ''));
    for (const u of ulAll(sc)) lab(VX(v, u.x) - 40, VY(v, u.y) + 12, 'what word: ' + (Gm.stroke ? (insideRings(Gm.rings, u.x, u.y) ? 'inside outline' : 'OUTSIDE outline') : 'phrase alone'));
  }
  const head = ['DEBUG  zoom ' + v.k.toFixed(2) + ' band ' + sc.band + ' size x' + sizeK(v.k).toFixed(2), sc.terms + ' words of ' + sc.placed + ' placed, ' + sc.regions + ' region names', int(sc.dots) + ' quiet dots, ' + (fs ? fs.on + ' focus dots strong' : 'no focus'),
    'invariants: ' + st.inv.filter((r) => r.pass === true).length + ' pass, ' + st.inv.filter((r) => r.pass === false).length + ' warn, ' + st.inv.filter((r) => r.pass === null).length + ' n/a',
    'sprites ' + sprites.size + ' on ' + spritePages.length + ' pages, frame ' + st.lastDrawMs.toFixed(1) + ' ms, trace ' + (traceCost.frames ? (1000 * traceCost.ms / traceCost.frames).toFixed(1) : '0') + ' us'];
  head.forEach((t, k) => lab(v.ins.l + 12, v.H - v.ins.b - 14 * (head.length - k) - 8, t, '#1E1E2E'));
  for (const [x, y, t, col] of labels) { const w = c.measureText(t).width; c.globalAlpha = 0.9; c.fillStyle = '#FFFDF6'; c.fillRect(x - 2, y - 1, w + 4, 13); c.globalAlpha = 1; c.fillStyle = col; c.fillText(t, x, y); }
  c.restore();
}
let dbgEl = null;
function paintDebugLog() {
  if (!st.debug) { if (dbgEl) dbgEl.hidden = true; return; }
  if (!dbgEl) { dbgEl = E('pre', { id: 'dbg-log', class: 'dbg-log', 'aria-hidden': 'true' }); mapEl.append(dbgEl); }
  dbgEl.hidden = false;
  const inv = st.inv.filter((r) => r.pass === false).map((r) => 'WARN ' + r.rule + ': ' + r.detail);
  dbgEl.textContent = (inv.length ? inv.join('\n') + '\n' : 'invariants clean\n') + '---\n' + window.atlasTrace.text(14);
}
function setDebug(on) { if (!!on !== !!st.debug) dropHover(on ? 'debug on' : 'debug off'); st.debug = !!on; trace('state', 'debug overlay ' + (st.debug ? 'on' : 'off'), 'Cmd+Shift+D, or ?debug=1'); paintDebugLog(); redraw(); }
