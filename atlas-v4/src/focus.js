/* focus.js: one focus = a where plus an optional what. Same kind replaces, the other kind combines.
   where: null (the whole map), a region { k: 'r', id }, a cluster { k: 'c', id }, a box { k: 'b', B }, a work and its
   NEIGH_K nearest { k: 'n', i, ids }, a spot { k: 's', j } (the works under the word j). what: a phrase { k: 'p', t, cmp },
   a current { k: 'k', id }, a set handed over { k: 'x', id, name, cmp }. Lenses (time, side, source) filter every
   count but never change the focus. Every change of where or what is a step Back and Forward walk (address.js).
   Exports: focusKey, whereKey, whatKey, isEmpty, fMask, focusMask, fCount, fStats, fWorks, panelWorks, focusGeom,
   focusGeomNow, whereName, whatName, focusTitle, commit, setWhere, setWhat, openPlace, setBox, openSpot, wordClick,
   clickWork, pick, escape, spotWhere, spotPlace, spotCluster, otherSpots, wordCluster, wordInFocus, phrasePos ... */
const NEIGH_K = 40;
/* what a module that is not in every build listens to (preview.js): hover(h), pick(i), view(), scroll(), parts() */
const HOOK = {};
st.peek = -1;   // the work pointed at, where a Preview tab shows it
const xSets = new Map();
let xSeq = 0;
const litMemo = new Map();
function litMembers(lit) { if (!lit) return null; if (!litMemo.has(lit)) litMemo.set(lit, lit[0] === 'e' ? graphMask(lit.slice(2)) : CA.litSet(M, lit)); return litMemo.get(lit); }
function newX(mask, name, cmpFlag) { const id = ++xSeq; litMemo.set('x:' + id, mask); xSets.set(id, { name, cmp: !!cmpFlag }); return { k: 'x', id, name, cmp: !!cmpFlag }; }
const whatLit = (wt) => (!wt ? '' : wt.k === 'p' ? 'p:' + wt.t : wt.k === 'k' || wt.k === 'e' ? wt.k + ':' + wt.id : 'x:' + wt.id);
const whereKey = (wh) => (!wh ? '' : wh.k === 'r' || wh.k === 'c' ? wh.k + wh.id : wh.k === 'b' ? 'b' + wh.B.map((x) => Math.round(x * 1e4)).join(',') : wh.k === 's' ? 's' + wh.j : 'n' + wh.i);
const whatKey = (wt) => (!wt ? '' : wt.k === 'p' ? (wt.cmp ? 'q' : 'p') + wt.t : wt.k === 'k' || wt.k === 'e' ? wt.k + wt.id : 'x' + wt.id);
const focusKey = (f) => whereKey(f.where) + '|' + whatKey(f.what);
const isEmpty = (f) => !f || (!f.where && !f.what);
/* a spot as a where: the word mark j (D.terms), its phrase, place, radius and works */
const spotMemo = new Map();
function spotWhere(j, how) {
  if (!(j >= 0 && j < TN)) return null;
  let o = spotMemo.get(j);
  if (!o) { const q = TERMS[j], r = termR(j); o = { t: q[0], x: q[1], y: q[2], r, ids: CA.spotWorks(M, q[0], q[1], q[2], r) }; spotMemo.set(j, o); }
  return { k: 's', j, t: o.t, x: o.x, y: o.y, r: o.r, ids: o.ids, how };
}
function whereFromKey(s, how) {
  if (!s) return null;
  const k = s[0], v = s.slice(1);
  if (k === 'r' && REG[+v]) return { k, id: +v, how };
  if (k === 'c' && CL[+v]) return { k, id: +v, how };
  if (k === 'b') { const B = v.split(',').map((x) => +x / 1e4); return B.length === 4 && B.every(isFinite) ? { k, B, how } : null; }
  if (k === 'n' && +v >= 0 && +v < N) return { k, i: +v, ids: CA.nearestWorks(M, +v, NEIGH_K), how };
  if (k === 's' && /^\d+$/.test(v)) return spotWhere(+v, how);
  return null;
}
function whatFromKey(s, how) {
  if (!s) return null;
  const k = s[0], v = +s.slice(1);
  if ((k === 'p' || k === 'q') && VOC[v]) return { k: 'p', t: v, cmp: k === 'q', how };
  if (k === 'k' && CUR[v]) return { k: 'k', id: v, how };
  if (k === 'e') return graphWhat(s.slice(1), how);
  if (k === 'x' && xSets.has(v)) return { k: 'x', id: v, name: xSets.get(v).name, cmp: xSets.get(v).cmp, how };
  return null;
}
function focusFromKey(fk, how) { const j = fk.indexOf('|'); return { where: whereFromKey(fk.slice(0, j), how), what: whatFromKey(fk.slice(j + 1), how) }; }
const whereMask = (wh) => (wh ? remember('wh|' + whereKey(wh), () => CA.whereItems(M, wh)) : null);
const fMask = (f) => (isEmpty(f) ? null : remember('fm|' + focusKey(f), () => CA.focusWorks(M, whereMask(f.where), f.what ? litMembers(whatLit(f.what)) : null)));
/* the mask the dots are drawn by: the focus's, except while a box is being drawn (its preview is the only treatment) */
const focusMask = () => (st.drag && st.drag.kind === 'box' && st.drag.box ? null : fMask(st.focus));
const fCount = (f) => remember('fc|' + focusKey(f) + '|' + lensKey() + '|' + wkey(), () => CA.focusCount(M, fMask(f), st.win, MW(), lensMask()));
const fStats = () => fCount(st.focus);
function fWorks(f, allMonths) {
  const fm = fMask(f), lm = lensMask(), out = [];
  for (let v = 0; v < N; v++) if (!M.TW[v] && (!fm || fm[v]) && (!lm || lm[v]) && (allMonths || weighted() || CA.dotInW(M, v, st.win))) out.push(v);
  return out;
}
const panelWorks = (f) => remember('fwl|' + focusKey(f) + '|' + lensKey() + '|' + wkey(), () => fWorks(f, false).sort(byRank));
const countedWorks = (f) => remember('cw|' + focusKey(f) + '|' + lensKey() + '|' + wkey(), () => fWorks(f, false));
const clusterName = (c, short) => (c >= 0 ? CA.clip(CL[c].name, short || 60) : 'none');   // a visitor sees names, never codes
function whereName(wh, short) {
  if (!wh) return 'the whole map';
  if (wh.k === 'r') return short ? CA.clip(REG[wh.id].name, short) : REG[wh.id].name;
  if (wh.k === 'c') { const t = CL[wh.id].name; return short ? CA.clip(t, short) : t; }
  if (wh.k === 'b') return 'this box';
  if (wh.k === 's') { const t = phDisp(wh.t) + ' near ' + spotPlace(wh.j); return short ? CA.clip(t, short) : t; }
  return 'near “' + CA.clip(titleOf(wh.i), short || 60) + '”';
}
function whatName(wt, short) {
  const t = wt.k === 'p' ? phDisp(wt.t) : wt.k === 'k' ? CUR[wt.id].name : wt.name;
  return short ? CA.clip(t, short) : t;
}
/* a what inside a sentence: a phrase in quotes, a named thing (graph.js) by its name */
const said = (wt, short) => (wt.k === 'e' ? whatName(wt, short) : '“' + whatName(wt, short) + '”');
/* the focus as one sentence: “designers” in Design, creativity… */
/* the tag on the map asks for a short title. On a phone every part of the focus has its chip under the top row, with
   its whole name: the tag there carries the count alone, so no name stands on the screen twice */
function focusTitle(f, short) {
  return short && phone() ? '' : focusName(f, short);
}
function focusName(f, short) {
  if (isEmpty(f)) return 'The whole map';
  const wh = f.where, wt = f.what;
  if (!wt) return wh.k === 'b' ? 'This box' : wh.k === 'n' ? 'A work and its ' + NEIGH_K + ' nearest' : whereName(wh, short);
  const q = said(wt, short ? Math.max(short, 30) : 0);
  if (!wh) return q;
  return q + (wh.k === 'n' ? ' near a work' : ' in ' + whereName(wh, short || 20));
}

/* ---------- the shape the map draws for a focus, with the rule that made it ----------
   a box is the box, a work's neighbourhood its circle, a spot its word's circle (exact); a region or a cluster, alone
   or narrowed by a what, is outlined where its counted works are (ownShape); a what alone is its dots (an unstroked
   contour of them only places the tag). The tag goes on the piece that holds most of the counted works. */
function whereRings(wh) {
  if (wh.k === 'b') { const B = wh.B; return [[B[0], B[1], B[2], B[1], B[2], B[3], B[0], B[3]]]; }
  if (wh.k === 's') return remember('sring|' + wh.j, () => [circleRing(wh.x, wh.y, wh.r, 96)]);
  return remember('nring|' + wh.i, () => { const x = M.X[wh.i], y = M.Y[wh.i]; let rr = 0; for (const u of wh.ids) rr = Math.max(rr, Math.hypot(M.X[u] - x, M.Y[u] - y)); return [circleRing(x, y, rr * 1.06 + 0.002, 64)]; });
}
function focusGeom(f) {
  return remember('geo|' + focusKey(f) + '|' + lensKey() + '|' + wkey(), () => {
    const works = countedWorks(f), wh = f.where;
    let rings = [], rule = '', stroke = true;
    if (wh && (wh.k === 'b' || wh.k === 'n' || wh.k === 's')) { rings = whereRings(wh); rule = wh.k === 'b' ? 'the box' : wh.k === 's' ? 'the word’s circle: its radius, ' + fmt.one(100 * wh.r) + '% of the map’s width, round the word (exact)' : 'a circle round the work through the farthest of its ' + NEIGH_K + ' nearest'; }
    else {
      const base = works.length ? works : fWorks(f, true), o = ownShape(base);
      rings = o ? o.rings : [];
      if (wh) rule = 'where the counted works are: a density contour of the ' + int(base.length) + (works.length ? '' : ' (all months)') + ' works, drawn at the density the 90th percentile work sits at (sigma ' + (o ? o.sigma.toFixed(3) : '-') + ')';
      else { stroke = false; rule = 'not drawn: a what alone is its dots; an unstroked contour of them places the tag'; }
    }
    const ps = pieceStats(rings, works), bx = rings.map(ringBox);
    const b = bx.length ? [Math.min(...bx.map((q) => q[0])), Math.min(...bx.map((q) => q[1])), Math.max(...bx.map((q) => q[2])), Math.max(...bx.map((q) => q[3]))] : null;
    return { rings, rule, stroke, works, b, ...ps };
  });
}
const focusGeomNow = () => (isEmpty(st.focus) ? null : focusGeom(st.focus));
/* the what's word is the focus's (ink, underlined) only inside the focus (or, for a phrase alone, among 3 of its works) */
function wordInFocus(j) {
  const f = st.focus; if (!f.what || f.what.k !== 'p' || TERMS[j][0] !== f.what.t) return false;
  const G = focusGeom(f); if (G.stroke) return insideRings(G.rings, TERMS[j][1], TERMS[j][2]);
  let k = 0; const x = TERMS[j][1], y = TERMS[j][2], need = Math.min(3, G.n);
  for (const i of G.works) if (Math.hypot(M.X[i] - x, M.Y[i] - y) < 0.03 && ++k >= need) return true;
  return false;
}
/* where a phrase sits: its term's place when it is a word on the map, else the peak of its works */
const posMemo = new Map();
function phrasePos(t) {
  if (t == null || t < 0) return null;
  if (posMemo.has(t)) return posMemo.get(t);
  let p = null;
  if (TERM_OF.has(t)) { const q = TERMS[TERM_OF.get(t)]; p = [q[1], q[2]]; }
  else {
    p = crowdOf(M.pitems.subarray(M.pn[t], M.pn[t + 1]));
  }
  posMemo.set(t, p);
  return p;
}
/* where a list of works crowds: the middle of the works round their densest spot (null for none) */
function crowdOf(list) {
  let p = null;
  const Gd = 48, cnt = new Float32Array(Gd * Gd), xs = [], ys = [];
  for (const i of list) { const x = M.X[i], y = M.Y[i]; if (!(x >= 0 && x <= 1 && y >= 0 && y <= 1)) continue; xs.push(x); ys.push(y); cnt[Math.min(Gd - 1, Math.floor(y * Gd)) * Gd + Math.min(Gd - 1, Math.floor(x * Gd))]++; }
  if (xs.length) {
    let best = -1, bx = 0, by = 0;
    for (let gy = 0; gy < Gd; gy++) for (let gx = 0; gx < Gd; gx++) { let s = 0; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const a = gx + dx, b = gy + dy; if (a >= 0 && b >= 0 && a < Gd && b < Gd) s += cnt[b * Gd + a]; } if (s > best) { best = s; bx = (gx + 0.5) / Gd; by = (gy + 0.5) / Gd; } }
    let sx = 0, sy = 0, n = 0; for (let k = 0; k < xs.length; k++) if (Math.hypot(xs[k] - bx, ys[k] - by) < 0.04) { sx += xs[k]; sy += ys[k]; n++; }
    p = n ? [sx / n, sy / n] : [bx, by];
  }
  return p;
}

/* ---------- spots: a word's place on the map, the works under it within its radius ---------- */
function spotCluster(j) {
  const by = new Map(); for (const v of spotWhere(j).ids) by.set(M.C[v], (by.get(M.C[v]) || 0) + 1);
  let best = -1, bn = 0; for (const [c, n] of by) if (n > bn || (n === bn && c < best)) { best = c; bn = n; }
  return best;
}
function spotRegion(j) { const c = spotCluster(j); return c >= 0 ? M.REGOF[c] : -1; }
/* a spot's name: "PHRASE near REGION" (the region holding most of its works); when another spot of the phrase is in the
   same region, the cluster names it instead */
function spotPlace(j) {
  return remember('splace|' + j, () => {
    const r = spotRegion(j), t = TERMS[j][0];
    if (r < 0) return 'here';
    for (let k = 0; k < TN; k++) if (k !== j && TERMS[k][0] === t && spotRegion(k) === r) return CL[spotCluster(j)].name;
    return REG[r].name;
  });
}
function otherSpots(wh) { return remember('osp|' + wh.j, () => { const out = []; for (let j = 0; j < TN; j++) if (j !== wh.j && TERMS[j][0] === wh.t) out.push(j); return out.sort((a, b) => spotWhere(b).ids.length - spotWhere(a).ids.length || a - b); }); }
/* the smallest place under a word: the cluster whose ground holds it, else the cluster of most works under it */
function wordCluster(j) {
  const q = TERMS[j], o = ownerAtWorld(q[1], q[2]);
  if (o >= 0) return { c: o, rule: 'the cluster whose ground holds the word' };
  const c = spotCluster(j);
  if (c >= 0) return { c, rule: 'off the ground: the cluster of most works under the word' };
  const i = nearestItem(q[1], q[2], 1, null);
  return { c: i >= 0 ? M.C[i] : -1, rule: 'off the ground: the cluster of the nearest work' };
}

/* ---------- changing the focus ---------- */
const HOW = { map: 'clicked on the map', find: 'from the find bar', drawn: 'drawn on the map', key: 'from the B key', panel: 'from the panel',
  card: 'from a work’s card', compass: 'from the compass', typing: 'while typing', mark: 'from a reading mark', wayfinding: 'from the line at the bottom',
  work: 'a clicked work', word: 'a word clicked on the map', spot: 'where the same word crowds again', address: 'from the address', api: 'handed over', entry: 'from the start', hist: 'back in the trail' };
const ASK_KEY = 'atlas.v4.phraseRule';
let askRule = (() => { try { return sessionStorage.getItem(ASK_KEY) || ''; } catch (e) { return ''; } })();
function commit(nf, o) {
  o = o || {};
  const before = focusKey(st.focus), was = st.focus, what = nf.what || null;
  if (!(what && what.cmp) && cx.on) closeCompassQuiet();   // the compass's rings belong to a compass what
  st.focus = { where: nf.where || null, what };
  st.ask = o.ask || null; st.offer = o.offer || null; st.open = {};
  if (!o.fromHist && (focusKey(st.focus) !== before || o.replace)) histStep(!!o.replace);
  const how = (st.focus.what || st.focus.where || {}).how;
  trace('state', 'focus ' + (before === '|' ? 'none' : before) + ' to ' + (focusKey(st.focus) === '|' ? 'none' : focusKey(st.focus)), (HOW[how] || how || '') + (o.fromHist ? ', back in the trail' : ''), { title: focusTitle(st.focus), n: fStats().n });
  /* a part of the focus that is new or another one than before: what the Focus tab's mark is for. Not a part that was
     only taken away (a chip's tap), and not a step in the trail (Back and Forward show what the visitor has seen) */
  const grew = !o.fromHist && ((!!st.focus.where && whereKey(st.focus.where) !== whereKey(was.where)) || (!!what && whatKey(what) !== whatKey(was.what)));
  focusChanged({ ...o, grew });
}
function focusChanged(o) {
  o = o || {};
  dirty.dots = dirty.focus = true;
  paintBar(); paintWindow(); paintLegend();
  /* a focus opened from the About tab (the start) goes back there when it is left: Back in the browser, Esc or the X
     show the start again, not the whole map's panel on Focus */
  const none = isEmpty(st.focus), back = none && !o.tab && st.fromAbout;
  if (!none && o.tab !== false) st.fromAbout = st.fromAbout || (st.tab === 'about' || st.tab === 'preview' ? st.tab : false);   // the tab to come back to
  if (none) st.fromAbout = false;
  if (o.tab !== false) setTab(back || o.tab || 'focus', true);
  if (!st.panel && o.open !== false && !phone()) setPanelOpen(true);
  /* a phone: the sheet stays at the stop the visitor left it at, whatever was tapped. A focus that is opened or
     changed while it stands at its lowest stop marks the Focus tab's count instead (page.html: .tab.is-new); the mark
     goes when the sheet comes up (sheetMark), when a part is taken away and on a step in the trail */
  { const t = $('tab-focus'); t.classList.remove('is-new'); if (phone() && st.sheet === 0 && !none && o.grew) { void t.offsetWidth; t.classList.add('is-new'); } }
  renderPanel(); const p = $('scroll'); if (p && !o.keepScroll) p.scrollTop = 0;
  graphWant();
  redraw(); scheduleHash();
  $('live').textContent = 'Focus: ' + focusTitle(st.focus) + ', ' + fmtW(fStats().n) + ' works.';
}
/* lenses and the window change counts and dots, not the focus */
function countsChanged() { dirty.dots = dirty.focus = true; dirty.ground = dirty.ground || J.lean; redraw(); }
function setWhere(wh, o) { o = o || {}; commit({ where: wh, what: st.focus.what }, o); if (o.fly && wh) flyToWhere(wh); }
function setWhat(wt, o) {
  o = o || {};
  const f = st.focus;
  if (!wt || !f.where || o.keepWhere) return commit({ where: f.where, what: wt }, o);
  const rule = FJ.phr === 'ask' ? askRule : FJ.phr;
  if (rule === 'replace') return commit({ where: null, what: wt }, { ...o, offer: f.where });
  if (!rule) return commit({ where: f.where, what: wt }, { ...o, ask: { where: f.where, what: wt } });
  return commit({ where: f.where, what: wt }, o);
}
function answerAsk(rule) {
  const a = st.ask;
  askRule = rule;
  try { sessionStorage.setItem(ASK_KEY, rule); } catch (e) { /* private mode: in memory only */ }
  paintJig();
  if (a && rule === 'replace') commit({ where: null, what: a.what }, { replace: true, offer: a.where });
  else { st.ask = null; renderPanel(true); }
}
function forgetAsk() { askRule = ''; try { sessionStorage.removeItem(ASK_KEY); } catch (e) { /* nothing kept */ } paintJig(); }
function onlyIn() { if (st.offer) commit({ where: st.offer, what: st.focus.what }, {}); }
function setBox(B, how) { if (!B) { setWhere(null); return; } setWhere({ k: 'b', B: B.map((x) => Math.round(x * 10000) / 10000), how: how || 'drawn' }); }
function openPlace(k, id, how) { setWhere({ k, id, how: how || 'map' }, { fly: true }); }
/* the works a box being drawn holds, under the lenses and the what */
function dragCount(B) {
  const wm = st.focus.what ? litMembers(whatLit(st.focus.what)) : null, lm = lensMask(), mw = MW();
  let n = 0;
  for (let v = 0; v < N; v++) {
    if (M.TW[v] || !CA.inBox(M.X[v], M.Y[v], B) || (lm && !lm[v]) || (wm && !CA.dotLit(M, wm, v))) continue;
    if (mw) n += mw[M.MP[v]]; else if (CA.dotInW(M, v, st.win)) n++;
  }
  return n;
}
function whereFrame(wh) {
  if (wh.k === 'b') return wh.B;
  if (wh.k === 's') { const sd = Math.max(8 * wh.r, 0.07) / 2; return [wh.x - sd, wh.y - sd, wh.x + sd, wh.y + sd]; }
  if (wh.k === 'n') return ringBox(whereRings(wh)[0]);
  const xs = [], ys = [], wm = whereMask(wh);
  for (let v = 0; v < N; v++) if (!M.TW[v] && CA.dotLit(M, wm, v)) { xs.push(M.X[v]); ys.push(M.Y[v]); }
  xs.sort((a, b) => a - b); ys.sort((a, b) => a - b);
  const q = (a, f) => a[Math.floor(f * (a.length - 1))];
  return [q(xs, 0.03), q(ys, 0.03), q(xs, 0.97), q(ys, 0.97)];
}
function flyToWhere(wh) { setHover(null); stopFly(); flyTo(fitTo(whereFrame(wh)), 320); }
const zoomToPlace = () => { if (st.focus.where) flyToWhere(st.focus.where); };
function openSpot(j, how) { const wh = spotWhere(j, how); if (!wh) return; commit({ where: wh, what: null }, {}); flyToSpot(wh); }
/* the camera moves only to bring a spot close enough to read its titles (never out) */
function flyToSpot(wh) {
  const v = st.view, side = Math.max(8 * wh.r, 0.07), to = fitTo([wh.x - side / 2, wh.y - side / 2, wh.x + side / 2, wh.y + side / 2], 0.9);
  if (to.k > v.k * 1.15) { setHover(null); stopFly(); flyTo(to, 320); }
}
/* a word click: spot (default) opens the works under the word, a second click closes it; place opens the cluster */
function wordClick(j) {
  const before = focusKey(st.focus), mode = FJ.wc;
  let rule = '';
  if (mode === 'spot') {
    const f = st.focus;
    if (f.where && f.where.k === 's' && f.where.j === j && !f.what) { commit({ where: null, what: null }, {}); rule = 'the same spot again: closed'; }
    else { openSpot(j, 'word'); rule = 'the works under the word (within ' + fmt.one(100 * termR(j)) + '% of the map’s width), replacing the focus'; }
  } else { const w = wordCluster(j); if (w.c >= 0) openPlace('c', w.c, 'word'); rule = w.rule; }
  st.lastClick = { j, word: termText(j), level: TLV[j], mode, before, after: focusKey(st.focus), rule, n: fStats().n };
  trace('input', 'word click “' + termText(j) + '” (mark ' + j + ')', 'wc=' + mode + ': ' + rule + '; opened ' + (focusKey(st.focus) === '|' ? 'nothing' : focusKey(st.focus)));
}
function pick(i) {
  const was = st.picked;
  st.picked = i; if (i >= 0) st.pinAt = performance.now();
  if (i !== was) { st.refOpen = {}; st.gxAt = -1; st.gxBack = null; st.gxDock = 0; st.gxRow = -1; }   // a new pin's list starts short, with no row gone to and no view to go back to
  const closed = i >= 0 && st.refsOf >= 0 && st.refsOf !== CA.workOf(M, i); if (closed) st.refsOf = -1;
  renderPin(); if (i >= 0) pinRoom(); if (HOOK.pick) HOOK.pick(i); if (i >= 0) graphWant(); redraw(); scheduleHash();
  /* the Focus tab: a long list of another work's links goes; on a phone the tab starts with the pinned work's list */
  if (i !== was && GX && st.tab === 'focus' && (closed || (phone() && !AREA.preview))) { renderPanel(i < 0); if (i >= 0 && phone()) scrollEl.scrollTop = 0; }
  if (i >= 0) $('live').textContent = 'Pinned: ' + titleOf(i) + '.';   // the card opens beside the dot without moving the keyboard focus: say so
  if (i >= 0 && !KEYS) keysReady().then(() => { if (st.picked >= 0) scheduleHash(); }, () => { /* the id stays */ });
}
/* a clicked work: its card pinned beside its dot (the focus stays), or with the jig's other switch the work and its
   NEIGH_K nearest become the where */
function clickWork(i, how) {
  if (FJ.work === 'focus') { const v = CA.workOf(M, i); st.picked = -1; renderPin(); setWhere({ k: 'n', i: v, ids: CA.nearestWorks(M, v, NEIGH_K), how: how || 'work' }); }
  else pick(i);
}
/* Esc closes the latest opened thing: the lens or the pinned card (whichever opened last), then the question, then
   the what, then the where */
function escape() {
  const lensAt = LP.on ? LP.at : -1, pinAt = st.picked >= 0 ? (st.pinAt || 0) : -1;
  if (lensAt >= 0 || pinAt >= 0) { if (lensAt > pinAt) setTool('pan'); else pick(-1); return; }
  if (st.ask) { st.ask = null; renderPanel(true); return; }
  if (st.focus.what) setWhat(null); else if (st.focus.where) setWhere(null);
}
