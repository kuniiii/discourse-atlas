/* graph.js: what goes with what, on a map that has a graph (graph.v1.json beside the page: docs/GRAPH.md,
   graph_file.py). Nothing is drawn until something is picked, and the file is fetched only then, or when the find
   field is used. A map with no graph has none of this: BUILD.graph is missing and every function here says nothing.
   A phrase, a word's spot or a named thing (a tool, a company, a model: a what { k: 'e', id }) is open: thin ink lines
   to the few it goes with most, their names at the far ends, and "Connected to" in the panel. A work is pinned: its
   card lists the works it is linked with under "Cited by", then "Cites" (then the rarer kinds), a few rows each, and
   one line of the names it carries; on a phone that list is the top of the sheet. Each listed work has a ring on its
   dot. A line runs to the row under the pointer and to the row a click keeps; "Show all lines" draws one to every
   listed row. The list decides: the lines and rings are its rows, no others.
   At a far end on the open map stands the name, in ink at its own place, as the map writes a phrase. One that is off
   the open map is a street sign where the line leaves it, as ring.js has them: a white plate means "that way". A
   linked work's label starts with its group's word, "cited by" or "cites", in mono.
   Exports: GX, graphReady, graphWhat, graphMask, gNodeOf, gLinks, gRefs, openNode, goWork, connectedSection, placesOfSection,
   namesChips, refGroups, refRow, refListed, refRelLine, cardGraph, pinSum, pinListSection, linesButton, kindWord, tipNode, gxLines, gxNames, gxHit. */
const GRAPH = { lines: 7, phone: 5, rows: 6, places: 4 };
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
  graphReady().then((g) => { if (!g) return; if (!isEmpty(st.focus) || st.picked >= 0 || st.peek >= 0 || st.tab === 'focus') { renderPanel(true); renderPin(true); pinRoom(); /* a phone too: the first card of a visit is drawn before the links arrive */ if (st.picked >= 0) dotClear(st.picked); redraw(); } });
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
st.lines = (() => { try { return localStorage.getItem(LINES_KEY) === '1'; } catch (e) { return false; } })();   // all of them off until a visitor asks: they cover the works beside it (a pinned work's row under the pointer, or kept, has its own line)
function setLines(on) {
  st.lines = !!on;
  try { localStorage.setItem(LINES_KEY, on ? '1' : '0'); } catch (e) { /* private mode: for this visit */ }
  for (const b of document.querySelectorAll('.lines-btn')) b.textContent = linesLabel();
  trace('input', 'the lines ' + (on ? 'shown' : 'hidden'), 'its switch'); redraw();
}
const linesLabel = () => (st.lines ? 'Hide the lines' : 'Show all lines');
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
/* the names a work carries as chips (the Preview tab's "It names"; the pinned card has one line of them: namesLine) */
function namesChips(i, max) {
  const l = GX && GX.of[i]; if (!l) return null;
  const more = l.length - max;
  return E('div', { class: 'chips names' }, l.slice(0, max).map((x) => { const nd = GX.nodes[x]; return E('button', { class: 'chip', type: 'button', title: 'Open this ' + kindWord(nd), onclick: () => openNode(nd) }, nd.name); }),
    more > 0 ? E('span', { class: 'sub', text: 'and ' + more + ' more' }) : null);
}
const cap1 = (s) => s.charAt(0).toUpperCase() + s.slice(1);
/* the groups of a work's links, in one order that never depends on their size: [kind, out, heading, what a row's work is to the pinned one].
   The heading in lower case is the word in front of a label at a line's far end */
const GREF = [['cites', false, 'Cited by', 'Cites the pinned work'], ['cites', true, 'Cites', 'Cited by the pinned work'], ['same', null, 'The same work', 'The same work as the pinned one'],
  ['links', true, 'Links to', 'Linked from the pinned work'], ['links', false, 'Linked from', 'Links to the pinned work'], ['about', true, 'About', 'Written about in the pinned work'], ['about', false, 'Written about in', 'About the pinned work'],
  ['next', false, 'Came before', 'Came before the pinned work'], ['next', true, 'Came after', 'Came after the pinned work']];
const GREL_ROW = new Map(GREF.map((g) => [g[2], g[3]]));
const gRefs = (i) => (GX && GX.refs.get(i)) || [];
/* a work's links by kind: [[heading, [rows]]], in GREF's order, each newest first (made once a work: the card, the map and the hover cards all ask) */
const refCache = new Map();
function refGroups(i) {
  if (refCache.has(i)) return refCache.get(i);
  const R = gRefs(i), out = [];
  for (const [kind, dir, head] of GREF) { const l = [...new Set(R.filter((r) => r.kind === kind && (dir === null || r.out === dir)).map((r) => r.o))]; if (l.length) out.push([head, l.sort((a, b) => (M.DT[a] < M.DT[b] ? 1 : M.DT[a] > M.DT[b] ? -1 : a - b))]); }
  if (GX) refCache.set(i, out);
  return out;
}
/* each linked work of a work and its first group (a work in two groups answers for the first) */
let relFor = -1, relMap = null;
function refRel(p) { if (relFor !== p) { relFor = p; relMap = new Map(); for (const [h, l] of refGroups(p)) for (const o of l) if (!relMap.has(o)) relMap.set(o, h); } return relMap; }
/* what a work is to the pinned one, for its hover card: "Cites the pinned work", or null */
function refRelLine(i) {
  if (!GX || st.picked < 0) return null;
  const p = CA.workOf(M, st.picked), h = p === i ? null : refRel(p).get(i);
  return h ? GREL_ROW.get(h) : null;
}
const tabHint = () => (touchy() ? '' : ' (' + (ON_MAC ? 'Cmd' : 'Ctrl') + '-click opens it in a new tab)');   // a phone has no such click: nothing there names one
const workLink = (o, title, go) => (hasUrl(o) ? E('a', { class: 'placelink', href: urlOf(o), rel: 'noopener', text: CA.clip(titleOf(o), 110), title: title + tabHint(), onclick: (e) => { if (e.metaKey || e.ctrlKey || e.shiftKey) return; e.preventDefault(); go(); } })
  : E('button', { type: 'button', class: 'placelink', text: CA.clip(titleOf(o), 110), title, onclick: go }));   // a work with a link is a real link: the browser's own Cmd-click, Ctrl-click and middle click open it in a new tab
const refRow = (o) => E('li', null, workLink(o, 'Show it on the map', () => goWork(o)), E('span', { class: 'sub', text: ' ' + [D.sources[IT.s[o]] || '', fmt.day(M.DT[o])].filter(Boolean).join(', ') }));   // the Preview tab's rows
const refSay = ([h, l]) => { const n = int(l.length) + (l.length === 1 ? ' work' : ' works'); return h === 'Cites' || h === 'Cited by' ? h + ' ' + n + ' on this map' : h + ': ' + n; };
/* ---------- the pinned work's list: on the card (a desktop), at the top of the sheet's Focus tab (a phone) ----------
   A group shows its first REF_FIRST rows; "N more" shows REF_STEP more in place. On the card a group of more than
   REF_CARD ends in "All N in the side panel" once that many show; the sheet has the room and goes on in REF_PAGE steps.
   The rows the list shows are the works the map rings, and the only ones it draws lines to (gxScene) */
const REF_FIRST = AREA.preview ? 10 : 4, REF_STEP = 8, REF_CARD = 12, REF_PAGE = 20;   // the Preview tab lists 10 of each kind, and has no card
st.refOpen = {}; st.gxRow = -1; st.gxAt = -1; st.gxBack = null; st.gxDock = 0;   // the rows each group shows past the first, and the names line; the row under the pointer; the row whose work a click went to, the view that was there before (Back), and whether the card waits where it stood
const refShown = (h, n) => Math.min(n, st.refOpen[h] || REF_FIRST);
/* the works the pinned work's list shows, each once, with its group */
function refListed(p) {
  const out = [], seen = new Set();
  for (const [h, l] of refGroups(p)) for (const o of l.slice(0, refShown(h, l.length))) if (!seen.has(o)) { seen.add(o); out.push({ i: o, h }); }
  return out;
}
/* a row: the source in bold and the title on one line, the date in mono, the link's arrow (a phone and the panel: the
   title on up to two lines, then source and date). Pointing at it marks its dot, line and label on the map; a click puts
   its work in the middle of the map and the row says Back, which a second click does; Cmd-click (Ctrl-click off a Mac)
   or a middle click opens the link in a new tab. No row moves the pin */
function refRowEl(o, h, tall) {
  const url = hasUrl(o) ? urlOf(o) : '', src = D.sources[IT.s[o]] || '', day = fmt.day(M.DT[o]), tab = (how) => openWorkTab(o, how);
  const main = E('button', { type: 'button', class: 'rr-main', title: (touchy() ? 'Tap' : 'Click') + ' to centre it on the map' + (url ? tabHint() : ''), 'aria-pressed': String(st.gxAt === o),
    onclick: (e) => { if (e.metaKey || e.ctrlKey) { e.preventDefault(); tab(ON_MAC ? 'Cmd-click on a row' : 'Ctrl-click on a row'); return; } visitRow(o); const li = e.currentTarget.parentNode; if (st.gxRow === o) rowHot(o, h, li); },   // the hover card says the next click goes back
    onmousedown: (e) => { if (e.button === 1) e.preventDefault(); },   // no scroll mode for the middle button
    onauxclick: (e) => { if (e.button === 1) { e.preventDefault(); tab('middle click on a row'); } } },
  tall || phone() ? [E('span', { class: 'rr-t', text: titleOf(o) }), E('span', { class: 'rr-s' }, [src, day].filter(Boolean).join(' · '), E('span', { class: 'rr-back', text: 'Back' }))]
    : [E('span', { class: 'rr-t' }, src ? [E('b', { text: src }), ' '] : null, titleOf(o)), E('span', { class: 'rr-d', text: day }), E('span', { class: 'rr-back', text: 'Back' })]);
  return E('li', { class: 'rr' + (st.gxAt === o ? ' is-at' : ''), dataset: { o: String(o), id: M.ID[o] },
    onpointerenter: (e) => { if (e.pointerType === 'mouse') rowHot(o, h, e.currentTarget); }, onpointerleave: () => { if (st.gxRow === o) rowHot(-1); } },
  main, url ? E('a', { class: 'rr-go', href: url, target: '_blank', rel: 'noopener', title: 'Open it in a new tab', 'aria-label': 'Open it in a new tab', text: '↗︎' }) : null);
}
function openWorkTab(o, how) {
  trace('input', how + ' ' + M.ID[o], hasUrl(o) ? 'opened its link in a new tab; the pin and the map stay' : 'it has no link: nothing opens');
  if (hasUrl(o)) window.open(urlOf(o), '_blank', 'noopener');
}
/* the row under the pointer: its dot, line and label marked on the map; its hover card beside the card, on the side
   away from the pinned dot (the lines start there), never over the row */
function rowHot(o, h, el) {
  st.gxRow = o;
  if (o < 0 || !el) { tip.hide(); redraw(); return; }
  const r = el.getBoundingClientRect(), card = el.closest('#card'), c = card ? card.getBoundingClientRect() : r; tip.show(tipItem(o, true), c.right - 6, r.top - 14);
  const t = tip.el(), a = t.getBoundingClientRect(), p = st.picked >= 0 ? CA.workOf(M, st.picked) : -1, dotX = p >= 0 ? glc.getBoundingClientRect().left + VX(st.view, M.X[p]) : -1e9;
  const left = c.left - a.width - 8, right = c.right + 8, fitL = left >= 8, fitR = right + a.width <= innerWidth - 8;
  t.style.left = ((card && dotX > (c.left + c.right) / 2 ? fitL : !fitR && fitL) ? left : fitR ? right : Math.max(8, left)) + 'px';
  trace('input', 'row hover ' + M.ID[o], 'its dot, line and label marked on the map (' + h + ')');
  redraw();
}
/* a click on a row: its work to the middle of the room beside the card; the pin stays and the card waits where it
   stands (cards.js placePin), so the list stays under the pointer. The first such click keeps the view it left; Back
   (the row's own word, a second click on it) flies there again and the card goes back beside its dot */
function visitRow(o) {
  if (st.gxAt === o) { backRow(); return; }
  const v = st.view, i = v.ins, s = v.s0 * v.k, card = document.getElementById('card');
  if (!st.gxBack) st.gxBack = { cx: v.cx, cy: v.cy, k: v.k };
  let to = clampV({ ...v, cx: M.X[o], cy: M.Y[o] });
  if (card && !card.hidden) {
    const c = card.getBoundingClientRect(), g = glc.getBoundingClientRect(), l = c.left - g.left, r = c.right - g.left, top = c.top - g.top;
    if (phone()) { if (top - i.t > 60) to = clampV({ ...v, cx: M.X[o], cy: M.Y[o] - ((i.t + top) / 2 - VY(to, M.Y[o])) / s }); }   // a phone's card is docked over the sheet: the middle of the map left above it
    else {
      const tx = v.W - i.r - r >= l - i.l ? (r + v.W - i.r) / 2 : (i.l + l) / 2;   // the wider side
      to = clampV({ ...v, cx: M.X[o] - (tx - VX(to, M.X[o])) / s, cy: M.Y[o] });
      st.gxDock = 1;
    }
  }
  st.gxAt = o; markRows();
  trace('input', 'row ' + M.ID[o], 'its work to the middle of the room beside the card; the pin stays, the card waits where it stands');
  setHover(null); stopFly(); flyTo(to, 420);
}
function backRow() {
  const b = st.gxBack; st.gxAt = -1; st.gxBack = null; st.gxDock = 0; markRows();
  trace('input', 'back', 'the view from before the first row was clicked');
  if (b) { stopFly(); flyTo(clampV({ ...st.view, cx: b.cx, cy: b.cy, k: b.k }), 420); } else redraw();
}
function markRows() { for (const li of document.querySelectorAll('.rr')) { const on = +li.dataset.o === st.gxAt; li.classList.toggle('is-at', on); li.firstChild.setAttribute('aria-pressed', String(on)); } }
/* the list grew ("N more", the names): drawn again where it stands, and the map's rings follow */
function refsChanged() { st.gxRow = -1; tip.hide(); renderPin(true); if (phone() && st.tab === 'focus') renderPanel(true); redraw(); }
/* the groups: a heading each ("Cited by 4 works on this map"), not a button; "Show all lines" at the end of the first */
function refGroupsEl(p, onCard) {
  const G = refGroups(p); if (!G.length) return null;
  return G.map(([h, l], k) => {
    const n = refShown(h, l.length), rest = l.length - n, step = !onCard && n >= REF_CARD ? REF_PAGE : REF_STEP;
    const last = rest <= 0 ? null : onCard && n >= REF_CARD ? E('button', { type: 'button', class: 'linkish rr-more', text: 'All ' + int(l.length) + ' in the side panel', onclick: () => refsOpen(p) })
      : E('button', { type: 'button', class: 'linkish rr-more', text: int(Math.min(step, rest)) + ' more', onclick: () => { st.refOpen[h] = n + step; trace('input', h + ': ' + Math.min(step, rest) + ' more rows', 'its "more" button'); refsChanged();
        const nx = document.querySelectorAll((onCard ? '#card' : '#fx-pin-refs') + ' .rr-grp[data-head="' + h + '"] .rr-main')[n]; if (nx) nx.focus({ preventScroll: true }); } });   // the keyboard goes on at the first new row
    return E('div', { class: 'rr-grp', dataset: { head: h } }, E('div', { class: 'rr-h' }, E('span', { text: refSay([h, l]) }), k === 0 ? linesButton() : null),
      E('ul', { class: 'rr-list' }, l.slice(0, n).map((o) => refRowEl(o, h))), last);
  });
}
/* the names line: up to three names, those the fewest works carry first, each with its number of works; "N more" the rest */
function namesLine(i) {
  const l = GX && GX.of[i]; if (!l || !l.length) return null;
  const all = l.map((x) => GX.nodes[x]).sort((a, b) => a.n - b.n), shown = st.refOpen.names ? all : all.slice(0, 3);
  return E('p', { class: 'pin-names', id: 'card-names' }, E('span', { class: 'sub', text: 'Names' }), ' ',
    shown.map((nd, k) => [k ? ' · ' : null, E('button', { type: 'button', class: 'linkish nm', title: 'Open this ' + kindWord(nd), text: nd.name, onclick: () => openNode(nd) }), ' ', E('span', { class: 'ct', text: int(nd.n) })]),
    all.length > shown.length ? [' · ', E('button', { type: 'button', class: 'linkish nm-more', text: int(all.length - shown.length) + ' more', onclick: () => { st.refOpen.names = true; refsChanged(); } })] : null);
}
/* the pinned card's part on a desktop: the groups, then the names. A phone's card has neither (pinSum; the sheet has the list) */
function cardGraph(i) {
  if (!GX || phone()) return null;
  const G = refGroupsEl(CA.workOf(M, i), true), names = namesLine(i);
  return G || names ? E('div', { class: 'card-graph' }, G, names) : null;
}
/* a phone's card with the sheet at its lowest stop: one line with the counts; a tap raises the sheet to the list */
function pinSum(i) {
  const G = GX ? refGroups(CA.workOf(M, i)) : []; if (!G.length) return null;
  const n = G[G.length - 1][1].length;
  return E('button', { type: 'button', class: 'pin-sum', id: 'card-sum', text: G.map(([h, l]) => h + ' ' + int(l.length)).join(' · ') + (n === 1 ? ' work' : ' works') + ' on this map',
    onclick: () => { setSheet(1); setTab('focus'); scrollEl.scrollTop = 0; } });
}
/* a phone: the sheet's Focus tab starts with the pinned work's groups, then its names */
function pinListSection() {
  if (!GX || st.picked < 0 || AREA.preview || !phone()) return null;
  const G = refGroupsEl(CA.workOf(M, st.picked), false), names = namesLine(st.picked);
  return G || names ? E('section', { class: 'sec pin-list', id: 'fx-pin-refs' }, G, names) : null;
}
/* the whole of a long group, in the Focus tab: asked for by its "All N in the side panel" (picking something else closes it) */
st.refsOf = -1;
function refsOpen(i) {
  st.refsOf = CA.workOf(M, i); st.open.refs = {};
  if (st.sheetMin) setSheet(1);
  setTab('focus'); scrollEl.scrollTop = 0;
}
function refsSection() {
  const i = st.refsOf; if (i < 0 || !GX) return null;
  const G = refGroups(i); if (!G.length) return null;
  return E('section', { class: 'sec', id: 'fx-refs' }, E('p', { class: 'fx-kick', text: 'Links between works' }), E('h2', { class: 'fx-title refs-title', text: CA.clip(titleOf(i), 120) }),
    G.map((g) => { const [h, l] = g, n = Math.min(l.length, (st.open.refs && st.open.refs[h]) || REF_PAGE);
      return [E('h3', { class: 'refs-h' }, refSay(g), l.length > 1 ? E('span', { class: 'mono sub', text: ' newest first' }) : null), E('ul', { class: 'rr-list' }, l.slice(0, n).map((o) => refRowEl(o, h, true))),
        l.length > n ? E('button', { class: 'btn more', type: 'button', text: l.length - n <= REF_PAGE ? 'Show the last ' + int(l.length - n) : 'Show ' + int(REF_PAGE) + ' more of ' + int(l.length - n), onclick: () => { (st.open.refs = st.open.refs || {})[h] = n + REF_PAGE; renderPanel(true); } }) : null]; }),
    E('p', { class: 'sub' }, E('button', { type: 'button', class: 'linkish', text: 'Close this list', onclick: () => { st.refsOf = -1; renderPanel(); } })));
}
/* of these works, the ones other works on the map cite most */
function citedSection(works) {
  if (!GX) return null;
  const n = (v) => gRefs(v).filter((r) => r.kind === 'cites' && !r.out).length;
  const top = [...new Set(works.map((v) => CA.workOf(M, v)))].map((v) => [v, n(v)]).filter((x) => x[1] > 1).sort((a, b) => b[1] - a[1] || byRank(a[0], b[0])).slice(0, 5);
  if (top.length < 2) return null;
  return E('section', { class: 'sec', id: 'fx-cited' }, E('h3', { text: 'Most cited by other works on this map' }),
    E('ul', { class: 'rows' }, top.map(([v, k]) => E('li', null, workLink(v, 'Pin it: its card lists what cites it', () => goWork(v)), E('span', { class: 'sub', text: ' cited by ' + int(k) })))),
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
/* what the lines run between: from a pinned work to the works its list shows (and the row under the pointer or kept,
   when that one is further down a long list), else from the open phrase or thing */
function gxScene() {
  if (st.picked >= 0 && gRefs(CA.workOf(M, st.picked)).length) {
    const p = CA.workOf(M, st.picked), L = refListed(p), have = new Set(L.map((e) => e.i)), rel = refRel(p);
    for (const o of [st.gxAt, st.gxRow]) if (o >= 0 && !have.has(o) && rel.has(o)) { have.add(o); L.push({ i: o, h: rel.get(o) }); }
    return { pick: true, x: M.X[p], y: M.Y[p], ends: L.map((e) => ({ i: e.i, w: e.h.toLowerCase(), x: M.X[e.i], y: M.Y[e.i] })) };
  }
  return remember('gx|' + focusKey(st.focus) + '|' + (phone() ? 1 : 0), () => {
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
/* the lines, under the titles in place; what stands at their ends is kept for gxNames. Both are asked for every frame.
   A pinned work's ends are all kept (gxNames rings them); only a lit one gets its line and its label */
function gxLines(v, ops, drawn) {
  st.gx = null;
  if (!GX || LP.on || (st.drag && st.drag.kind === 'box')) return;
  const G = gxScene(); if (!G || !G.ends.length || (!G.pick && !st.lines)) return;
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
  const lit = (e) => !G.pick || st.lines || e.i === st.gxRow || e.i === st.gxAt, hot = (e) => (e.node != null ? st.gxHot === e.node : e.i === st.gxRow || e.i === st.gxAt);   // hot: the row under the pointer and the row a click went to
  const titled = (st.titles || []).map((q) => [q.box.x, q.box.y, q.box.x + q.box.w, q.box.y + q.box.h]);
  let lines = 0;
  for (const e of [...G.ends].sort((a, b) => inked(a) - inked(b) || hot(b) - hot(a) || lit(b) - lit(a))) {   // the marked end, then the lit ones, take the room for their labels first
    const x = VX(v, e.x), y = VY(v, e.y), d = Math.hypot(x - fx, y - fy); if (d < 18) continue;
    const ux = (x - fx) / d, uy = (y - fy) / d, t0 = start(ux, uy), on = x > open[0] && x < open[2] && y > open[1] && y < open[3] && !(st.chipBoxes || []).some((q) => meets([x - 10, y - 10, x + 10, y + 10], q, 2)), o = { ...e, sx: x, sy: y, ux, uy, on, show: false, lit: lit(e), hot: hot(e) };
    if (!o.lit) { ends.push(o); continue; }   // a listed work with no line: its ring only
    let t1 = d;
    if (on && e.node != null) {
      const nd = GX.nodes[e.node], L = nd.t >= 0 ? word(nd.t) : null, whole = L && L.box.x >= open[0] - 8 && L.box.x + L.box.w <= open[2] + 8 && L.box.y >= open[1] - 4 && L.box.y + L.box.h <= open[3] + 6;
      if (whole) { o.word = L; o.box = [L.box.x, L.box.y, L.box.x + L.box.w, L.box.y + L.box.h]; o.cx = x; o.cy = y; }
      else { let fits = false; const S = o.S = gNameSprite(nd.name), hw = S.tw / 2 + 2; o.cx = Math.max(open[0] + hw, Math.min(open[2] - hw, x)); for (const dy of y < (open[1] + open[3]) / 2 ? [0, 18, -18, 36, 54] : [0, -18, 18, -36, -54]) { o.cy = y + dy; o.box = [o.cx - hw, o.cy - 9, o.cx + hw, o.cy + 9]; fits = o.box[1] >= open[1] - 4 && o.box[3] <= open[3] + 4 && !taken.some((b) => meets(o.box, b, 1)) && !obs.some((b) => meets(o.box, b, 0)); if (fits) break; }
        if (!fits && ends.length) continue; }   // no room for its name: the next one's is worth more than a line to nowhere
      t1 = d - boxExit((o.box[2] - o.box[0]) / 2 + 2, 10, ux, uy) * (Math.abs(o.cy - y) < 1 ? 1 : 0); o.show = true; taken.push(o.box);
      if (Math.abs(o.cy - y) >= 1) { t1 = d; o.dot = true; }
    } else if (on) {
      const r = Math.max(2.2, dotRad(v.k) + 0.9), R = r + 8; t1 = d - (r + 3);
      /* a listed work in view with its line lit: its label beside its ring, else over or under it (not where the map has
         set its title in place already). Asked in the ends' order, so the marked one chooses first, before the signs of
         the works out of view */
      if (e.i != null && o.lit && !(st.titles || []).some((q) => q.i === e.i)) {
        const lab = refLabel(e.i, e.w, o.hot), S = lab.S, w = S.wc, hh = S.hc / 2, th = S.hc + 2, up = lab.cap / 2, C = [];
        for (const sd of ux >= 0 ? [1, -1] : [-1, 1]) for (const dy of [0, th, -th]) C.push([sd > 0 ? x + R : x - R - w, y + dy - up]);   // the box level with the dot, its word over it
        C.push([x - w / 2, y - R - hh], [x - w / 2, y + R + hh]);
        for (const [x0, y0] of C) {
          const B = [x0, y0 - hh, x0 + w, y0 + hh];
          if (x0 < open[0] || x0 + w > open[2] || B[1] < open[1] || B[3] > open[3] || taken.some((q) => meets(B, q, 2)) || obs.some((q) => meets(B, q, 2)) || titled.some((q) => meets(B, q, 1))) continue;   // not under the card, the panel or the time bar
          o.S = S; o.cx = x0 + w / 2; o.cy = y0; o.box = B; o.text = lab.text; o.show = true; taken.push(B); break;
        }
      }
    }
    else {   // off the open map: a street sign on the line, as near its end as the open map allows
      const lab = e.node != null ? null : refLabel(e.i, e.w, o.hot), S = o.S = lab ? lab.S : gSignSprite(GX.nodes[e.node].name), hw = S.wc / 2, hh = S.hc / 2;
      o.text = lab ? lab.text : GX.nodes[e.node].name;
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
    if (t1 - t0 > 6) { ops.push({ t: 'l', x0: fx + ux * t0, y0: fy + uy * t0, x1: fx + ux * t1, y1: fy + uy * t1, hw: o.hot && G.pick ? 1 : 0.5, col: inkA(o.hot ? 1 : LINE_A) }); lines++; }
    ends.push(o);
  }
  st.gx = { pick: !!G.pick, from: G.nd ? G.nd.id : M.ID[st.picked], name, ends, lines };
}
/* the names at the far ends, over everything else the scene draws */
function gxNames(v, ops, drawn) {
  const X = st.gx; if (!X) return;
  if (X.name) ops.push({ t: 's', S: X.name.S, x: X.name.x, y: X.name.y, a: 1, col: INK });
  const r = Math.max(2.2, dotRad(v.k) + 0.9);
  for (const o of X.ends) {
    if (o.word) inkWord(o.word, ops, 0);
    else {
      if (o.on && o.i != null) {   // a listed work in view: its ring, heavier for the marked one
        ops.push({ t: 'c', x: o.sx, y: o.sy, r: r + (o.hot ? 4.5 : 3), sw: o.hot ? 2.5 : 1.25, stroke: inkA(o.hot ? 1 : 0.9) });
        drawn.push({ kind: 'wt', id: o.i, gx: true, box: { x: o.sx - r - 4, y: o.sy - r - 4, w: 2 * r + 8, h: 2 * r + 8 } });
      }
      if (o.show) { if (o.dot) ops.push({ t: 'c', x: o.sx, y: o.sy, r: 2, fill: inkA(0.9) }); ops.push({ t: 's', S: o.S, x: o.cx, y: o.cy, a: 1, col: INK }); }
    }
    if (o.box) drawn.push({ kind: o.node != null ? 'gn' : 'wt', id: o.node != null ? o.node : o.i, gx: o.node == null, box: { x: o.box[0], y: o.box[1], w: o.box[2] - o.box[0], h: o.box[3] - o.box[1] } });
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
  return best && (best.node != null ? { kind: 'gn', id: best.node } : { kind: 'wt', id: best.i, gx: true });   // gx: a click flies to it first when its dot is off the open map (input.js activate)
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
/* a street sign (ring.js): the white plate and its rule, for a name out of view */
function gSignSprite(text) {
  return getSprite('gs|' + text, () => {
    const z = ringShape(text, 1), w = z.w + 2 * RING_BOX.padX + 2, h = z.h + 2 * RING_BOX.padY + 2;
    return makeSprite(w, h, w / 2, h / 2, 0, (c) => {
      c.beginPath(); c.roundRect(-w / 2 + 1, -h / 2 + 1, w - 2, h - 2, 2); c.fillStyle = '#FFFFFF'; c.fill(); c.lineWidth = 1; c.strokeStyle = 'rgba(30,30,46,0.7)'; c.stroke();
      c.font = z.font; c.textAlign = 'center'; c.letterSpacing = z.tr + 'px'; c.fillStyle = COL.ink; c.fillText(text, z.tr / 2, 0.5); c.letterSpacing = '0px';
    });
  });
}
/* a linked work's label: a white box with the source in bold and the title on up to two lines, as the map sets a title
   in place. Its group's word ("cited by") stands over the box, small, on the paper: it says which way, the box says
   what. hot: the row under the pointer, or the row a click went to, in the selection colour */
const PRE_FONT = () => '400 ' + (phone() ? 10 : 10.5) + 'px ' + MONO;
function refLabel(i, pre, hot) {
  const head = titleHead(i), hw = measure(head + ' ', 'markB'), mw = (t) => measure(t, 'mark'), lines = wrapLines(titleOf(i), phone() ? 150 : 190, 2, mw, hw).lines;
  const cap = pre ? 13 : 0, S = getSprite('gl|' + (hot ? 1 : 0) + '|' + pre + '|' + head + '|' + lines.join('\n'), () => {
    const pw = pre ? measure(pre, PRE_FONT()) : 0, px = RING_BOX.padX, w = Math.max(hw + mw(lines[0]), ...lines.slice(1).map(mw), pw) + 2 * px + 2, ph = lines.length * TITLE_LH + 6, h = cap + ph + 2;
    return makeSprite(w, h, w / 2, h / 2, 0, (c) => {
      const x0 = -w / 2 + 1, top = -h / 2 + 1 + cap, y0 = top + 3 + TITLE_LH / 2 + 0.5;
      c.textAlign = 'left';
      if (pre) { c.globalAlpha = 0.92; c.fillStyle = COL.mapbg; c.fillRect(x0, -h / 2, pw + px + 4, cap + 1); c.globalAlpha = 1; c.font = PRE_FONT(); c.fillStyle = COL.muted2; c.fillText(pre, x0 + px, -h / 2 + cap / 2 + 1); }
      c.beginPath(); c.roundRect(x0, top, w - 2, ph, 2); c.fillStyle = hot ? COL.sel : COL.white; c.fill(); c.lineWidth = hot ? 1.5 : 1; c.strokeStyle = hot ? COL.ink : 'rgba(30,30,46,0.7)'; c.stroke();
      c.fillStyle = COL.ink; c.font = FONTS.markB; c.fillText(head + ' ', x0 + px, y0); c.font = FONTS.mark;
      lines.forEach((s, n) => c.fillText(s, x0 + px + (n ? 0 : hw), y0 + n * TITLE_LH));
    });
  });
  return { S, cap, text: (pre ? pre + ' ' : '') + head + ' ' + lines.join(' ') };
}
