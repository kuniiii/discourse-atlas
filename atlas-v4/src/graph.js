/* graph.js: what goes with what, on a map that has a graph (graph.v1.json beside the page: docs/GRAPH.md,
   graph_file.py). Nothing is drawn until something is picked, and the file is fetched only then, or when the find
   field is used. A map with no graph has none of this: BUILD.graph is missing and every function here says nothing.
   A phrase, a word's spot or a named thing (a tool, a company, a model: a what { k: 'e', id }) is open: thin ink lines
   to the few it goes with most, their names at the far ends, and "Connected to" in the panel. A work is pinned: lines
   to the works it cites, links to or is cited by, and the things it names on its card.
   At a far end on the open map stands the name, in ink at its own place, as the map writes a phrase. One that is off
   the open map is a street sign where the line leaves it, as ring.js has them: a white plate means "that way".
   Exports: GX, graphReady, graphWhat, graphMask, gNodeOf, gLinks, gRefs, openNode, goWork, connectedSection, placesOfSection,
   namesChips, refGroups, refRow, cardGraph, linesButton, kindWord, tipNode, gxLines, gxNames, gxHit. */
const GRAPH = { lines: 7, phone: 5, rows: 6, refs: 8, names: 6, places: 4 };
const GKIND = { concept: 'idea', org: 'company or lab', tool: 'tool or product', model: 'model', method: 'method', dataset: 'dataset', standard: 'standard', venue: 'venue', project: 'project' };
let GX = null, graphP = null;
/* the graph, fetched once; a file that is missing or made for other data leaves the map without one */
function graphReady() {
  if (!BUILD.graph) return Promise.resolve(null);
  if (!graphP) graphP = fetch('graph.v1.json').then((r) => (r.ok ? r.json() : null)).then((g) => {
    if (!g || g.version !== 'graph.v1' || !String(BUILD.data).startsWith(g.data) || g.m.length !== N) return null;
    GX = graphLoad(g); graphFind();
    trace('state', 'the graph is in', int(GX.nodes.length) + ' names, ' + int(g.e.length) + ' connections, ' + int(g.r.length) + ' links between works');
    return GX;
  }).catch(() => null);
  return graphP;
}
/* something was picked: fetch the graph if this map has one, then show what it adds */
function graphWant() {
  if (!BUILD.graph || GX) return;
  graphReady().then((g) => { if (!g) return; if (!isEmpty(st.focus) || st.picked >= 0 || st.peek >= 0 || st.tab === 'focus') { renderPanel(true); if (!phone()) { renderPin(true); pinRoom(); } /* on a phone the open card keeps its height */ if (st.picked >= 0) dotClear(st.picked); redraw(); } });
}
function graphLoad(g) {
  const H = g.nodes, n = H.id.length, works = Array.from({ length: n }, () => []), adj = Array.from({ length: n }, () => new Map()), refs = new Map();
  const nodes = H.id.map((id, i) => ({ i, id: id || 'p:' + H.p[i], name: H.name[i], kind: g.kinds[H.k[i]], n: H.n[i], t: H.p[i], also: H.also[i] || [] }));
  g.m.forEach((xs, row) => { if (xs) for (const x of xs) works[x].push(row); });
  for (const nd of nodes) if (nd.t >= 0) works[nd.i] = [...new Set([...works[nd.i], ...M.pitems.subarray(M.pn[nd.t], M.pn[nd.t + 1])])];   // a phrase's works are the map's own; of its mentions the file keeps the strongest
  for (const nd of nodes) nd.n = new Set(works[nd.i].map((r) => CA.workOf(M, r))).size;   // a paper and its preprint are one work
  const put = (a, b, w, c, rel, why) => { let L = adj[a].get(b); if (!L) adj[a].set(b, L = { o: b, w: 0, n: 0, rel: '', why: -1 }); L.w = Math.max(L.w, w); L.n = Math.max(L.n, c); if (rel) { L.rel = rel; L.why = why == null ? -1 : CA.workOf(M, why); } };
  for (const [a, b, k, w, c, why] of g.e) { const rel = k ? g.edges[k] : ''; put(a, b, k ? 0 : w / 100, c, rel && '>' + rel, why); put(b, a, k ? 0 : w / 100, c, rel && '<' + rel, why); }
  const ref = (a, b, kind, out) => { if (!refs.has(a)) refs.set(a, []); const l = refs.get(a); if (!l.some((r) => r.o === b && r.kind === kind)) l.push({ o: b, kind, out }); };
  for (const [a0, b0, k] of g.r) { const a = CA.workOf(M, a0), b = CA.workOf(M, b0); if (a !== b) { ref(a, b, g.refs[k], true); ref(b, a, g.refs[k], false); } }
  return { nodes, works, adj, refs, of: g.m, byId: new Map(nodes.map((x) => [x.id, x])), byPhrase: new Map(nodes.filter((x) => x.t >= 0).map((x) => [x.t, x])), links: new Map() };
}
const kindWord = (nd) => (nd.kind === 'concept' && nd.t >= 0 ? 'phrase' : GKIND[nd.kind] || '');
/* a node as a what: one of the map's phrases opens as that phrase, anything else as a named thing */
const nodeWhat = (nd, how) => (nd.t >= 0 ? { k: 'p', t: nd.t, how } : { k: 'e', id: nd.id, name: nd.name, how });
function graphWhat(id, how) { const nd = GX && GX.byId.get(id); return nd ? nodeWhat(nd, how) : null; }
function graphMask(id) { const m = new Uint8Array(N), nd = GX && GX.byId.get(id); if (nd) for (const r of GX.works[nd.i]) m[r] = 1; return m; }
/* the node a focus is about: its phrase or its named thing, or the phrase of a word's spot */
function gNodeOf(f) {
  if (!GX || !f) return null;
  const w = f.what, t = w ? (w.k === 'p' ? w.t : -1) : f.where && f.where.k === 's' ? f.where.t : -1;
  return w && w.k === 'e' ? GX.byId.get(w.id) || null : t >= 0 ? GX.byPhrase.get(t) || null : null;
}
/* what a node goes with, strongest first: more often together than chance, and in more works. A named thing says more
   than an idea, a phrase more than one common word, and what is named all over the map says least */
const GREL = 0.6;   // how strong "a part of" or "a kind of" counts beside the works that hold both
const gSays = (o) => { const nd = GX.nodes[o]; return (nd.kind !== 'concept' ? 1.5 : /[ -]/.test(nd.name) ? 1 : 0.7) / Math.sqrt(Math.log2(4 + GX.works[o].length)); };
function gLinks(nd) {
  if (!GX.links.has(nd.i)) GX.links.set(nd.i, [...GX.adj[nd.i].values()].map((L) => ({ ...L, s: Math.max(L.w, L.rel ? GREL : 0) * Math.sqrt(1 + L.n) * gSays(L.o) })).sort((a, b) => b.s - a.s || a.o - b.o));
  return GX.links.get(nd.i);
}
/* one work that names both: of those where both stand high among what it names, the first in the page's own order (the
   most upvoted, cited or viewed of its group, else the newest) */
function gOne(a, b, used) {
  const B = new Set(GX.works[b]); let best = -1, bs = 1e9;
  for (const r of GX.works[a]) {
    if (!B.has(r)) continue;
    const v = CA.workOf(M, r), l = GX.of[r] || [], at = (x) => { const k = l.indexOf(x); return k < 0 ? 12 : k; }, x = at(a) + at(b), s = x < 2 ? 0 : x < 6 ? 1 : 2;
    if (!IT.t[v] || (used && used.has(v)) || s > bs || (s === bs && best >= 0 && byRank(v, best) >= 0)) continue;
    best = v; bs = s;
  }
  return best;
}
/* where a node sits on the map: its phrase's place, else where its works crowd */
const gPlaces = new Map();
function gPos(nd) {
  if (nd.t >= 0) return phrasePos(nd.t);
  if (!gPlaces.has(nd.i)) gPlaces.set(nd.i, crowdOf(GX.works[nd.i]));
  return gPlaces.get(nd.i);
}
/* ---------- going there ---------- */
const onOpenMap = (x, y, m) => { const v = st.view, i = v.ins, px = VX(v, x), py = VY(v, y); return px > i.l + m && px < v.W - i.r - m && py > i.t + m && py < v.H - i.b - m; };
function openNode(nd) {
  const p = gPos(nd);
  commit({ where: null, what: nodeWhat(nd, 'graph') }, {});
  if (p && !onOpenMap(p[0], p[1], 40)) { setHover(null); stopFly(); flyTo(clampV({ ...st.view, cx: p[0], cy: p[1] }), 420); }
}
function goWork(i) {
  if (!onOpenMap(M.X[i], M.Y[i], 40)) { setHover(null); stopFly(); flyTo(clampV({ ...st.view, cx: M.X[i], cy: M.Y[i] }), 420); }
  pick(i);
}
/* ---------- the switch ---------- */
const LINES_KEY = 'atlas.v4.lines';
st.gx = null; st.gxHot = -1;   // what the last frame drew, and the connection under the pointer in the panel
st.lines = (() => { try { return localStorage.getItem(LINES_KEY) === '1'; } catch (e) { return false; } })();   // off until a visitor asks for them on a pinned card: they cover the works beside it
function setLines(on) {
  st.lines = !!on;
  try { localStorage.setItem(LINES_KEY, on ? '1' : '0'); } catch (e) { /* private mode: for this visit */ }
  for (const b of document.querySelectorAll('.lines-btn')) b.textContent = linesLabel();
  trace('input', 'the lines ' + (on ? 'shown' : 'hidden'), 'its switch'); redraw();
}
const linesLabel = () => (st.lines ? 'Hide the lines' : 'Show the lines');
const linesButton = () => E('button', { type: 'button', class: 'lines-btn linkish', text: linesLabel(), onclick: () => setLines(!st.lines) });
/* ---------- the panel ---------- */
/* the kinds of connection that say what a thing is, read from either end */
const GRELW = { '>made-by': 'its maker', '<made-by': 'made by it', '>part-of': 'what it is part of', '<part-of': 'part of it', '>kind-of': 'what it is a kind of', '<kind-of': 'a kind of it', '>version-of': 'what it is a version of', '<version-of': 'a version of it' };
function linkRow(nd, L, used) {
  const o = GX.nodes[L.o], one = L.why >= 0 && IT.t[L.why] ? L.why : gOne(nd.i, L.o, used), rel = GRELW[L.rel] || '';
  if (used && one >= 0) used.add(one);   // each row its own example
  const hot = (on) => { st.gxHot = on ? L.o : -1; redraw(); };
  return E('li', { class: 'item pick view-place link-row', dataset: { node: o.id }, onpointerenter: (e) => { if (e.pointerType === 'mouse') hot(true); }, onpointerleave: () => { if (st.gxHot === L.o) hot(false); } },
    E('button', { type: 'button', class: 'vp-name', title: 'Open ' + o.name, onclick: () => openNode(o) }, E('span', { text: o.name }), E('span', { class: 'sub', text: kindWord(o) })),
    one >= 0 ? [E('span', { class: 'side-dot', style: { background: COL.side[sideOf(one)] }, title: SIDE_NAME[sideOf(one)] }), titleLink(one, null, CA.clip(titleOf(one), 90))] : null,
    E('div', { class: 'pick-why', text: [rel, L.n ? int(L.n) + (L.n === 1 ? ' work names both' : ' works name both') : ''].filter(Boolean).join(' · ') }));
}
function connectedSection(f) {
  const nd = gNodeOf(f); if (!nd) return null;
  const L = gLinks(nd); if (!L.length) return null;
  const shown = Math.min(L.length, st.open.links || GRAPH.rows), used = new Set();
  return E('section', { class: 'sec picks', id: 'fx-links' }, E('h3', { class: 'h-row' }, E('span', { text: 'Connected to' }), linesButton()),
    E('ul', { class: 'items', id: 'fx-links-list' }, L.slice(0, shown).map((x) => linkRow(nd, x, used))),
    L.length > shown ? E('button', { class: 'btn more', type: 'button', id: 'fx-links-more', text: 'Show ' + int(Math.min(12, L.length - shown)) + ' more', onclick: () => { st.open.links = shown + 12; renderPanel(true); } }) : null,
    E('p', { class: 'small', text: 'Named in the same works more often than chance, each with one of those works. A work counts here when it names both anywhere in its text, so there can be more than are lit on the map.' + allNote() }));
}
/* where a phrase or a named thing comes up: the places with most of its works */
function placesOfSection(f) {
  if (!GX || !f.what || f.where || !(f.what.k === 'p' || f.what.k === 'e')) return null;
  const by = new Map();
  for (const i of countedWorks(f)) { const c = M.C[i]; if (c >= 0) by.set(c, (by.get(c) || 0) + 1); }
  const top = [...by].sort((a, b) => b[1] - a[1] || a[0] - b[0]).slice(0, GRAPH.places);
  if (!top.length) return null;
  return E('section', { class: 'sec', id: 'fx-where-list' }, E('h3', { text: 'Where on the map' }),
    E('ul', { class: 'rows' }, top.map(([c, n]) => E('li', null, E('button', { type: 'button', class: 'placelink', text: CL[c].name, title: 'Only its works in this place', onclick: () => { const wh = { k: 'c', id: c, how: 'panel' }; commit({ where: wh, what: st.focus.what }, {}); flyToWhere(wh); } }), E('span', { class: 'mono sub', text: int(n) })))));
}
/* ---------- a work: what it names, and the works it is linked with ---------- */
function namesChips(i, max) {
  const l = GX && GX.of[i]; if (!l) return null;
  const more = l.length - max;
  return E('div', { class: 'chips names' }, l.slice(0, max).map((x) => { const nd = GX.nodes[x]; return E('button', { class: 'chip', type: 'button', title: 'Open this ' + kindWord(nd), onclick: () => openNode(nd) }, nd.name); }),
    more > 0 ? E('span', { class: 'sub', text: 'and ' + more + ' more' }) : null);
}
const cap1 = (s) => s.charAt(0).toUpperCase() + s.slice(1);
const GREF = [['cites', true, 'Cites'], ['links', true, 'Links to'], ['about', true, 'About'], ['same', null, 'The same work'], ['next', false, 'Came before'], ['next', true, 'Came after'], ['cites', false, 'Cited by'], ['links', false, 'Linked from'], ['about', false, 'Written about in']];
const gRefs = (i) => (GX && GX.refs.get(i)) || [];
/* a work's links by kind: [[heading, [rows]]], in a fixed order */
function refGroups(i) {
  const R = gRefs(i), out = [];
  for (const [kind, dir, head] of GREF) { const l = R.filter((r) => r.kind === kind && (dir === null || r.out === dir)).map((r) => r.o); if (l.length) out.push([head, l.sort((a, b) => (M.DT[a] < M.DT[b] ? 1 : -1))]); }
  return out;
}
const tabHint = () => ' (' + (ON_MAC ? 'Cmd' : 'Ctrl') + '-click opens it in a new tab)';
const workLink = (o, title, go) => (hasUrl(o) ? E('a', { class: 'placelink', href: urlOf(o), rel: 'noopener', text: CA.clip(titleOf(o), 110), title: title + tabHint(), onclick: (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); go(); } })
  : E('button', { type: 'button', class: 'placelink', text: CA.clip(titleOf(o), 110), title, onclick: go }));   // a work with a link is a real link: the browser's own Cmd-click, Ctrl-click and middle click open it in a new tab
const refRow = (o) => E('li', null, workLink(o, 'Show it on the map', () => goWork(o)), E('span', { class: 'sub', text: ' ' + [D.sources[IT.s[o]] || '', fmt.day(M.DT[o])].filter(Boolean).join(', ') }));
/* the pinned card's part: what it is linked with, a button each that lists those works in the panel, and the names */
const refSay = ([h, l]) => { const n = int(l.length) + (l.length === 1 ? ' work' : ' works'); return h === 'Cites' || h === 'Cited by' ? h + ' ' + n + ' on this map' : h + ': ' + n; };
function cardGraph(i) {
  if (!GX || (phone() && innerHeight < 700)) return null;   // nor has a small phone's card room for the rest
  const G = refGroups(CA.workOf(M, i)), chips = phone() ? null : namesChips(i, GRAPH.names);   // a phone's card has no room for the names
  if (!G.length && !chips) return null;
  const rows = G.length ? E('div', { class: 'card-refs' }, [...G].sort((a, b) => b[1].length - a[1].length).map((g) => E('button', { type: 'button', class: 'ref-btn', title: 'List them in the panel', onclick: () => refsOpen(i) }, E('b', { text: refSay(g) })))) : null;
  return E('div', { class: 'card-graph' }, rows ? E('div', { class: 'card-row' }, rows, linesButton()) : null, chips ? E('div', { class: 'card-names' }, E('span', { class: 'sub', text: 'Names' }), chips) : null);
}
/* those works, listed in the Focus tab (a work's links are asked for by its card's button; picking something else closes them) */
st.refsOf = -1;
function refsOpen(i) {
  st.refsOf = CA.workOf(M, i); st.open.refs = {};
  if (st.sheetMin) setSheet(1);
  setTab('focus'); scrollEl.scrollTop = 0;
}
function refsSection() {
  const i = st.refsOf; if (i < 0 || !GX) return null;
  const G = refGroups(i).sort((a, b) => b[1].length - a[1].length); if (!G.length) return null;
  return E('section', { class: 'sec', id: 'fx-refs' }, E('p', { class: 'fx-kick', text: 'Links between works' }), E('h2', { class: 'fx-title refs-title', text: CA.clip(titleOf(i), 120) }),
    G.map((g) => { const [h, l] = g, n = Math.min(l.length, (st.open.refs && st.open.refs[h]) || 8);
      return [E('h3', { class: 'refs-h' }, refSay(g), l.length > 1 ? E('span', { class: 'mono sub', text: ' newest first' }) : null), E('ul', { class: 'rows' }, l.slice(0, n).map(refRow)),
        l.length > n ? E('button', { class: 'btn more', type: 'button', text: 'Show ' + int(Math.min(20, l.length - n)) + ' more of ' + int(l.length - n), onclick: () => { (st.open.refs = st.open.refs || {})[h] = n + 20; renderPanel(true); } }) : null]; }),
    E('p', {}, E('button', { type: 'button', class: 'linkish', text: 'Close this list', onclick: () => { st.refsOf = -1; renderPanel(); } })));
}
/* of these works, the ones other works on the map cite most */
function citedSection(works) {
  if (!GX) return null;
  const n = (v) => gRefs(v).filter((r) => r.kind === 'cites' && !r.out).length;
  const top = [...new Set(works.map((v) => CA.workOf(M, v)))].map((v) => [v, n(v)]).filter((x) => x[1] > 1).sort((a, b) => b[1] - a[1] || byRank(a[0], b[0])).slice(0, 5);
  if (top.length < 2) return null;
  return E('section', { class: 'sec', id: 'fx-cited' }, E('h3', { text: 'Most cited by other works on this map' }),
    E('ul', { class: 'rows' }, top.map(([v, k]) => E('li', null, workLink(v, 'Show it and what cites it', () => { goWork(v); refsOpen(v); }), E('span', { class: 'sub', text: ' cited by ' + int(k) })))),
    E('p', { class: 'small', text: 'Pick one to see which works cite it.' }));
}
/* ---------- the find field: the named things (a phrase of the map is there already) ---------- */
function graphFind() {
  KO.Thing = 3.5; KPL.Thing = 'Named in the works';
  for (const nd of GX.nodes) if (nd.t < 0) ENTRIES.push({ lit: 'e:' + nd.id, kind: 'Thing', n: nd.n, what: kindWord(nd), label: () => nd.name, s: (nd.name + ' ' + nd.also.join(' ')).toLowerCase(), exact: [nd.name.toLowerCase(), ...nd.also.map((x) => x.toLowerCase())] });
  if (document.activeElement === findEl && !optsEl.hidden) openList();
}
/* ---------- the map ---------- */
function tipNode(x) {
  const nd = GX.nodes[x], me = gNodeOf(st.focus), L = me && GX.adj[me.i].get(x);
  return [E('div', { style: { fontWeight: 600 }, text: nd.name }), E('div', { class: 'tip-sub', text: cap1(kindWord(nd)) + '.' + (L && L.n ? ' ' + int(L.n) + (L.n === 1 ? ' work names' : ' works name') + ' it and ' + me.name + '.' : '') }),
    E('div', { class: 'tip-pin', text: 'Click to open it' })];
}
/* what the lines run between: from a pinned work to its linked works, else from the open phrase or thing */
function gxScene() {
  return remember('gx|' + st.picked + '|' + focusKey(st.focus) + '|' + (phone() ? 1 : 0), () => {
    const R = st.picked >= 0 ? gRefs(CA.workOf(M, st.picked)) : [];
    if (R.length) {   // both ways, what it rests on first; of many, the ones a reader is likeliest to know
      const i = CA.workOf(M, st.picked), way = (out) => [...new Set(R.filter((r) => r.out === out).map((r) => r.o))].sort(byRank), to = way(true), from = way(false).filter((o) => !to.includes(o));
      const n = Math.max(GRAPH.refs - from.length, 5), ends = [...to.slice(0, n), ...from.slice(0, GRAPH.refs - Math.min(n, to.length))].map((o) => ({ i: o, x: M.X[o], y: M.Y[o] }));
      return { pick: true, x: M.X[i], y: M.Y[i], ends };
    }
    const f = st.focus, nd = gNodeOf(f); if (!nd) return null;
    const spot = !f.what && f.where && f.where.k === 's' ? f.where : null, p = spot ? [spot.x, spot.y] : gPos(nd); if (!p) return null;
    const ends = [];
    for (const L of gLinks(nd)) { if (ends.length >= (phone() ? GRAPH.phone : GRAPH.lines)) break; const q = gPos(GX.nodes[L.o]); if (q && Math.hypot(q[0] - p[0], q[1] - p[1]) > 0.012) ends.push({ node: L.o, x: q[0], y: q[1] }); }
    return { nd, spot, x: p[0], y: p[1], ends };
  });
}
const boxExit = (hw, hh, ux, uy) => Math.min(Math.abs(ux) > 1e-6 ? hw / Math.abs(ux) : 1e9, Math.abs(uy) > 1e-6 ? hh / Math.abs(uy) : 1e9);
const meets = (a, b, g) => a[0] < b[2] + g && b[0] - g < a[2] && a[1] < b[3] + g && b[1] - g < a[3];
const LINE_A = 0.5;
/* the lines, under the titles in place; what stands at their ends is kept for gxNames. Both are asked for every frame */
function gxLines(v, ops, drawn) {
  st.gx = null;
  if (!GX || !st.lines || LP.on || (st.drag && st.drag.kind === 'box')) return;
  const G = gxScene(); if (!G || !G.ends.length) return;
  const s = v.s0 * v.k, fx = VX(v, G.x), fy = VY(v, G.y), i = v.ins, open = [i.l + 8, i.t + 4, v.W - i.r - 8, v.H - i.b - 6];
  const word = (t) => drawn.find((L) => L.kind === 't' && L.a > 0.5 && L.id === TERM_OF.get(t));
  const card = chromeBox('card'), obs = regObstacles(phone() ? st.ctl : null).concat(st.chipBoxes || [], card ? [[card.x0, card.y0, card.x1, card.y1]] : [], st.tagRect ? [[st.tagRect.x, st.tagRect.y, st.tagRect.x + st.tagRect.w, st.tagRect.y + st.tagRect.h]] : []), taken = [], ends = [];
  /* where the lines start: at the edge of the word, of the spot's circle, or a little off the dot */
  const own = !G.pick && !G.spot && (G.nd.t >= 0 ? word(G.nd.t) : null);
  let name = null;
  if (!G.pick && !G.spot && !own && !st.tagRect && fx > open[0] && fx < open[2] && fy > open[1] && fy < open[3]) { const S = gNameSprite(G.nd.name); name = { S, x: fx, y: fy, box: [fx - S.tw / 2 - 3, fy - 10, fx + S.tw / 2 + 3, fy + 10] }; taken.push(name.box); }
  const start = (ux, uy) => (own ? boxExit(own.box.w / 2 + 3, own.box.h / 2 + 3, ux, uy) : name ? boxExit(name.S.tw / 2 + 4, 11, ux, uy) : G.spot ? Math.max(6, G.spot.r * s) : G.pick ? dotRad(v.k) + 5 : 6);
  if (own) taken.push([own.box.x, own.box.y, own.box.x + own.box.w, own.box.y + own.box.h]);
  const inked = (e) => (e.node != null && GX.nodes[e.node].t >= 0 && word(GX.nodes[e.node].t) ? 0 : 1);   // the words the map shows first: no name is set where one stands
  for (const e of [...G.ends].sort((a, b) => inked(a) - inked(b))) {
    const x = VX(v, e.x), y = VY(v, e.y), d = Math.hypot(x - fx, y - fy); if (d < 18) continue;
    const ux = (x - fx) / d, uy = (y - fy) / d, t0 = start(ux, uy), on = x > open[0] && x < open[2] && y > open[1] && y < open[3] && !(st.chipBoxes || []).some((q) => meets([x - 10, y - 10, x + 10, y + 10], q, 2)), o = { ...e, sx: x, sy: y, ux, uy, on, show: false };
    let t1 = d;
    if (on && e.node != null) {
      const nd = GX.nodes[e.node], L = nd.t >= 0 ? word(nd.t) : null, whole = L && L.box.x >= open[0] - 8 && L.box.x + L.box.w <= open[2] + 8 && L.box.y >= open[1] - 4 && L.box.y + L.box.h <= open[3] + 6;
      if (whole) { o.word = L; o.box = [L.box.x, L.box.y, L.box.x + L.box.w, L.box.y + L.box.h]; o.cx = x; o.cy = y; }
      else { let fits = false; const S = o.S = gNameSprite(nd.name), hw = S.tw / 2 + 2; o.cx = Math.max(open[0] + hw, Math.min(open[2] - hw, x)); for (const dy of y < (open[1] + open[3]) / 2 ? [0, 18, -18, 36, 54] : [0, -18, 18, -36, -54]) { o.cy = y + dy; o.box = [o.cx - hw, o.cy - 9, o.cx + hw, o.cy + 9]; fits = o.box[1] >= open[1] - 4 && o.box[3] <= open[3] + 4 && !taken.some((b) => meets(o.box, b, 1)) && !obs.some((b) => meets(o.box, b, 0)); if (fits) break; }
        if (!fits && ends.length) continue; }   // no room for its name: the next one's is worth more than a line to nowhere
      t1 = d - boxExit((o.box[2] - o.box[0]) / 2 + 2, 10, ux, uy) * (Math.abs(o.cy - y) < 1 ? 1 : 0); o.show = true; taken.push(o.box);
      if (Math.abs(o.cy - y) >= 1) { t1 = d; o.dot = true; }
    } else if (on) t1 = d - (Math.max(2.2, dotRad(v.k) + 0.9) + 3);
    else {   // off the open map: a street sign on the line, as near its end as the open map allows
      const S = o.S = gSignSprite(e.node != null ? GX.nodes[e.node].name : CA.clip(titleOf(e.i), phone() ? 22 : 30)), hw = S.wc / 2, hh = S.hc / 2;
      let a = 0, b = d;
      for (const [p, u, lo, hi] of [[fx, ux, open[0] + hw, open[2] - hw], [fy, uy, open[1] + hh, open[3] - hh]]) {
        if (Math.abs(u) < 1e-6) { if (p < lo || p > hi) b = -1; continue; }
        const q0 = (lo - p) / u, q1 = (hi - p) / u; a = Math.max(a, Math.min(q0, q1)); b = Math.min(b, Math.max(q0, q1));
      }
      if (b <= a) continue;   // the line does not cross the open map
      for (let t = b; t > a + (b - a) * 0.45; t -= 8) {
        const cx = fx + ux * t, cy = fy + uy * t, B = [cx - hw, cy - hh, cx + hw, cy + hh];
        if (taken.some((q) => meets(B, q, 4)) || obs.some((q) => meets(B, q, 2)) || meets(B, [fx - 8, fy - 8, fx + 8, fy + 8], 2)) continue;
        o.cx = cx; o.cy = cy; o.box = B; o.show = true; t1 = t - boxExit(hw, hh, ux, uy); taken.push(B); break;
      }
      if (!o.show) t1 = d;
    }
    if (t1 - t0 > 6) ops.push({ t: 'l', x0: fx + ux * t0, y0: fy + uy * t0, x1: fx + ux * t1, y1: fy + uy * t1, hw: 0.5, col: inkA(st.gxHot === e.node && e.node != null ? 1 : LINE_A) });
    ends.push(o);
  }
  st.gx = { pick: !!G.pick, from: G.nd ? G.nd.id : M.ID[st.picked], name, ends };
}
/* the names at the far ends, over everything else the scene draws */
function gxNames(v, ops, drawn) {
  const X = st.gx; if (!X) return;
  if (X.name) ops.push({ t: 's', S: X.name.S, x: X.name.x, y: X.name.y, a: 1, col: INK });
  const r = Math.max(2.2, dotRad(v.k) + 0.9), busy = (st.titles || []).map((q) => [q.box.x, q.box.y, q.box.x + q.box.w, q.box.y + q.box.h]).concat(X.ends.filter((o) => o.box).map((o) => o.box), st.chipBoxes || []);
  for (const o of X.ends) {
    if (o.word) inkWord(o.word, ops, 0);
    else if (o.show) { if (o.dot) ops.push({ t: 'c', x: o.sx, y: o.sy, r: 2, fill: inkA(0.9) }); ops.push({ t: 's', S: o.S, x: o.cx, y: o.cy, a: 1, col: INK }); }
    else if (o.on && o.i != null && !st.titles.some((q) => q.i === o.i)) {   // a linked work in view: its ring, and its title where there is room
      ops.push({ t: 'c', x: o.sx, y: o.sy, r: r + 3, sw: 1.25, stroke: inkA(0.9) });
      const head = titleHead(o.i), hw = measure(head + ' ', 'markB'), mw = (t) => measure(t, 'mark'), lines = wrapLines(titleOf(o.i), phone() ? 150 : 190, 2, mw, hw).lines;
      const w = Math.max(hw + mw(lines[0]), ...lines.slice(1).map(mw)) + 2, th = TITLE_H + (lines.length - 1) * TITLE_LH, lo = v.ins.l + 6, hi = v.W - v.ins.r - 6;
      for (const [side, dy] of o.ux >= 0 ? [[1, 0], [1, th], [1, -th], [-1, th], [-1, -th]] : [[-1, 0], [-1, th], [-1, -th], [1, th], [1, -th]]) {
        const x0 = side > 0 ? o.sx + r + 8 : o.sx - r - 8 - w, y0 = o.sy + dy, B = [x0 - 4, y0 - th / 2, x0 + w + 4, y0 + th / 2];
        if (x0 < lo || x0 + w > hi || busy.some((q) => meets(B, q, 1))) continue;
        busy.push(B); o.box = B;
        ops.push({ t: 's', S: getSprite('tt|' + head + '|' + lines.join('\n'), () => rasterTitle(head, lines)), x: x0, y: y0, a: 1 });
        break;
      }
      drawn.push({ kind: 'wt', id: o.i, box: { x: o.sx - r - 4, y: o.sy - r - 4, w: 2 * r + 8, h: 2 * r + 8 } });
    }
    if (o.box) drawn.push({ kind: o.node != null ? 'gn' : 'wt', id: o.node != null ? o.node : o.i, box: { x: o.box[0], y: o.box[1], w: o.box[2] - o.box[0], h: o.box[3] - o.box[1] } });
  }
}
/* a name at a far end under the pointer, before what lies under it (a finger's box is at least 40 px each way) */
function gxHit(px, py, touch) {
  let best = null, bd = 1e9;
  if (st.picked >= 0) { const w = CA.workOf(M, st.picked); if (Math.hypot(px - VX(st.view, M.X[w]), py - VY(st.view, M.Y[w])) < 12) return null; }   // the pinned dot's own
  for (const o of st.gx ? st.gx.ends : []) {
    if (!o.box) continue;
    const [x0, y0, x1, y1] = o.box, ex = touch ? Math.max(0, (40 - x1 + x0) / 2) : 0, ey = touch ? Math.max(0, (40 - y1 + y0) / 2) : 0;
    if (px < x0 - ex || px > x1 + ex || py < y0 - ey || py > y1 + ey) continue;
    const d = Math.hypot(px - (x0 + x1) / 2, py - (y0 + y1) / 2); if (d < bd) { bd = d; best = o; }
  }
  return best && (best.node != null ? { kind: 'gn', id: best.node } : { kind: 'wt', id: best.i });
}
/* a name at a far end, as the map writes a phrase: spaced, in ink on its halo */
function gNameSprite(text) {
  return getSprite('gn|' + text, () => {
    const z = phone() ? 12 : 12.5, font = '500 ' + z + 'px ' + SANS, tr = PH_TRACK * z;
    mctx.font = font; mctx.letterSpacing = tr + 'px'; const w = mctx.measureText(text).width - tr; mctx.letterSpacing = '0px';
    const s = makeSprite(w + HALO + 6, 24, (w + HALO + 6) / 2, 12, 1, (c) => {
      c.font = font; c.textAlign = 'center'; c.letterSpacing = tr + 'px'; c.lineWidth = HALO; c.strokeStyle = GREEN; c.strokeText(text, tr / 2, 0); c.fillStyle = RED; c.fillText(text, tr / 2, 0); c.letterSpacing = '0px';
    });
    s.tw = w; return s;
  });
}
/* a street sign (ring.js): the white plate and its rule */
function gSignSprite(text) {
  return getSprite('gs|' + text, () => {
    const z = ringShape(text, 1), w = z.w + 2 * RING_BOX.padX + 2, h = z.h + 2 * RING_BOX.padY + 2;
    return makeSprite(w, h, w / 2, h / 2, 0, (c) => {
      c.beginPath(); c.roundRect(-w / 2 + 1, -h / 2 + 1, w - 2, h - 2, 2); c.fillStyle = '#FFFFFF'; c.fill(); c.lineWidth = 1; c.strokeStyle = 'rgba(30,30,46,0.7)'; c.stroke();
      c.font = z.font; c.textAlign = 'center'; c.letterSpacing = z.tr + 'px'; c.fillStyle = COL.ink; c.fillText(text, z.tr / 2, 0.5); c.letterSpacing = '0px';
    });
  });
}
