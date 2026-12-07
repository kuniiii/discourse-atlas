/* jev.js: the Jev compass (jev-compass/'s module and data, copied next to index.html by build.py --compass), unchanged. It loads the
   first time the find field is used. A precompute term is a phrase what (its rings show in the panel and on the map);
   a live reading (a sentence asked on Enter, read by a Cloudflare Worker with a daily cap) or a term narrowed by fixed
   chips (a source, venue, show or year named in the words) is a set of works. The Worker's URL comes from the build
   (BUILD.worker; '' in a public build: no live readings, nothing leaves the page). Once the compass loads, the Worker's
   /status says whether it answers this page and has budget left today; if not, or if a live call fails, a sentence
   gets the nearest phrase with one calm line, never the raw error.
   Off in the default and launch builds: this module is still joined into the page, but BUILD.compass is null, so no
   tab shows and nothing here loads; build.py --compass turns it on.
   Exports: cx, compassCore, askCompass, hopTo, backTo, closeCompass, closeCompassQuiet, compassPause, compassOps,
   tipCompass, renderCompass, ringsSection, compassStatus, openCompassOn, cxCache, jevCompassHook, CMP_EX, tOfK, kOfT. */
const cx = { on: false, status: 'idle', q: '', res: null, t: -1, k: -1, pin: null, label: '', chips: [], hint: '', showAll: false, showHidden: false, hoverK: -1, error: '', lastRes: null };
/* BUILD.compass: the compass's files, or null when the build left it off (no tab, nothing loads, find stays on the
   page); BUILD.worker: the Worker for live readings, '' unless the build was asked for them */
const COMPASS = BUILD.compass || null;
const JEV_WORKER = COMPASS ? BUILD.worker || '' : '';
let liveOff = !JEV_WORKER;
const liveOn = () => !liveOff;
const LIVE_PAUSED = 'Live readings are paused here; this is the nearest phrase to your words.';
const liveLine = () => (liveOn() ? 'A sentence goes to Jev live when you press Enter.' : 'Live readings of whole sentences are off here; a sentence gets its nearest phrase.');
/* does the Worker answer this page, with budget left today? (GET /status; a refused origin fails the fetch) */
async function checkLive() {
  if (!JEV_WORKER) return;
  const ac = new AbortController(), t = setTimeout(() => ac.abort(), 5000);
  try {
    const r = await fetch(JEV_WORKER + '/status', { signal: ac.signal });
    const j = r.ok ? await r.json() : null;
    if (!j || (j.cap_usd != null && j.spent_usd >= j.cap_usd)) liveOff = true;
  } catch (e) { liveOff = true; } finally { clearTimeout(t); }
  if (liveOff) { trace('panel', 'live readings off', 'the Worker refused this page or its budget is spent'); if (st.tab === 'compass' || isEmpty(st.focus)) renderPanel(true); }
}
const CMP_CAP = [12, 20];
// 'agent memroy' is misspelt on purpose: it shows that the compass reads past typos
const CMP_EX = ['multiplayer agents', 'interfaces for agentic development environments', 'agent memory', 'what hacker news thinks of vibe coding', 'CHI 2026 trust in AI'];
let corePromise = null, core = null, KOF = null, askSeq = 0, pauseT = 0;
function compassCore() {
  if (!COMPASS) return Promise.reject(new Error('the compass is off in this build'));
  if (!corePromise) {
    if (!cx.on) cx.status = 'loading';
    corePromise = import(new URL(COMPASS.js, location.href).href).then(async (mod) => {
      const c = mod.default;
      await c.load(new URL(COMPASS.json, location.href).href, { worker: JEV_WORKER });
      KOF = new Map(c.data.phrases.map((p, k) => [p[0], k]));
      core = c;
      if (cx.status === 'loading') cx.status = 'idle';
      if (st.tab === 'compass') renderPanel(true);
      if (!st.selfTesting) checkLive();
      return c;
    });
    corePromise.catch((e) => { corePromise = null; cx.status = 'error'; cx.error = 'The compass could not load. Check the connection and try again.'; trace('panel', 'compass load failed', String(e && e.message || e)); if (st.tab === 'compass') renderPanel(true); });
  }
  return corePromise;
}
const tOfK = (k) => (core && k != null && k >= 0 && VKEY.has(core.data.phrases[k][0]) ? VKEY.get(core.data.phrases[k][0]) : -1);
const kOfT = (t) => (KOF && t >= 0 && KOF.has(VOC[t][0]) ? KOF.get(VOC[t][0]) : -1);
/* a fixed chip filters the works: the compass module's keepWork rule, on the atlas's own fields */
const CMP_LENS = ['talks', 'research', 'news', 'yc', 'podcasts'];
function keepItem(i, chips) {
  if (!chips || !chips.length) return true;
  const lens = CMP_LENS[M.L[i]], src = String(D.sources[IT.s[i]]), mon = MONTHS[M.MO[i]];
  const lenses = chips.filter((c) => c.lens && c.kind !== 'year').map((c) => c.lens), venues = chips.filter((c) => c.venue).map((c) => (c.venue === 'arXiv cs.HC' ? 'arXiv' : c.venue));
  const shows = chips.filter((c) => c.kind === 'show').map((c) => c.label), years = chips.filter((c) => c.year).map((c) => c.year);
  if (lenses.length && !lenses.includes(lens)) return false;
  if (venues.length && lens === 'research' && !venues.includes(src)) return false;
  if (shows.length && !shows.some((s) => src.startsWith(s))) return false;
  if (years.length && !years.some((y) => mon.startsWith(y))) return false;
  return true;
}
function compassWorks() {
  const r = cx.res, sides = [[], []];
  if (!r) return { sides, total: 0 };
  if (r.from === 'live') { const seen = new Set(); for (const w of r.works || []) { const i = toIndex(w.id); if (i >= 0 && !seen.has(i)) { seen.add(i); sides[sideOf(i)].push(i); } } }
  else if (cx.t >= 0) { const lm = litMembers('p:' + cx.t); for (let i = 0; i < N; i++) if (!M.TW[i] && CA.dotLit(M, lm, i) && keepItem(i, cx.chips)) sides[sideOf(i)].push(i); sides.forEach((a) => a.sort(byRank)); }
  return { sides, total: sides[0].length + sides[1].length };
}
function compassWhat(how) {
  const r = cx.res;
  if (r.from !== 'live' && cx.t >= 0 && !cx.chips.length) return { k: 'p', t: cx.t, cmp: true, how };
  const W = compassWorks(), m = new Uint8Array(N);
  for (const i of [...W.sides[0], ...W.sides[1]]) { m[i] = 1; if (M.TWON[i] >= 0) m[M.TWON[i]] = 1; }
  return newX(m, CA.clip(cx.label, 40) + (cx.chips.length ? ' · ' + cx.chips.map((c) => c.label).join(', ') : ''), true);
}
const cxCache = new Map();
const cxSnap = () => ({ res: cx.res, chips: cx.chips, label: cx.label, k: cx.k, t: cx.t, pin: cx.pin, hint: cx.hint });
function flyToCompass() {
  if (!cx.pin || st.focus.where) return;
  const [px, py] = cx.pin;
  let ex = 0.03, ey = 0.03;
  for (const e of cx.res.inner.slice(0, 8)) { const p = phrasePos(tOfK(e.id)); if (p && Math.hypot(p[0] - px, p[1] - py) < 0.2) { ex = Math.max(ex, Math.abs(p[0] - px) + 0.02); ey = Math.max(ey, Math.abs(p[1] - py) + 0.02); } }
  const to = fitTo([px - ex, py - ey, px + ex, py + ey], 0.8);
  stopFly(); flyTo(clampV({ ...to, k: Math.max(1.8, Math.min(6, to.k)), cx: px, cy: py }), 320);
}
/* the middle ring ("around it") is ordered by distance on the map from the term's place: Jev's weights there bunch */
function orderMiddle(r, pin) {
  if (!r || !r.middle || !pin) return;
  for (const e of r.middle) { const p = phrasePos(tOfK(e.id)); e.d = p ? Math.hypot(p[0] - pin[0], p[1] - pin[1]) : Infinity; }
  r.middle.sort((a, b) => a.d - b.d || b.w - a.w || a.rank - b.rank);
}
function showCompass(r, how) {
  how = how || {};
  cx.on = true; cx.res = r; cx.status = 'ready'; cx.error = ''; cx.showAll = false; cx.showHidden = false; cx.hoverK = -1; cx.hint = how.hint || '';
  if (r.chips) cx.chips = r.chips;
  cx.k = r.phrase && r.phrase.id != null ? r.phrase.id : -1;
  cx.t = tOfK(cx.k);
  cx.label = r.from === 'live' ? r.query : core.phraseLabel(cx.k);
  cx.pin = phrasePos(cx.t);
  orderMiddle(r, cx.pin);
  const wt = compassWhat(how.how || 'compass');
  if (how.pause) wt.preview = true;
  setWhat(wt, { replace: !!(st.focus.what && st.focus.what.preview), tab: 'focus' });
  cxCache.set(focusKey(st.focus), cxSnap());
  if (!how.keepScroll) scrollEl.scrollTop = 0;
  if (how.fly !== false) flyToCompass();
}
async function askCompass(text, opt) {
  opt = opt || {};
  const q = String(text || '').trim();
  if (!q) return;
  const seq = ++askSeq;
  cx.q = q; cx.error = '';
  let c;
  try { c = core || await compassCore(); } catch (e) { cx.on = true; cx.status = 'error'; cx.error = 'The compass could not load.'; setTab('focus'); return; }
  if (seq !== askSeq) return;
  const res = c.resolve(q), live = !res.confident && !opt.offline && !st.selfTesting && liveOn(), paused = !res.confident && !opt.offline && !live && !st.selfTesting;
  if (live) { cx.on = true; cx.res = null; cx.pin = null; cx.status = 'asking'; cx.chips = res.chips; if (!st.panel) setPanelOpen(true); setTab('focus'); redraw(); }
  let r;
  try { r = await c.ask(q, { offline: !live }); } catch (e) { trace('panel', 'compass ask failed', String(e && e.message || e)); r = { from: 'none', query: q, chips: res.chips, note: 'The compass could not read these words. Try again.' }; }
  if (seq !== askSeq) return;
  if (live && r.from !== 'live') {   // the live call failed: one calm line, and no more live calls this visit
    trace('panel', 'live reading failed', String(r.note || '')); liveOff = true;
    r = { ...r, note: r.inner ? LIVE_PAUSED : 'Live readings are paused here, and no phrase in the atlas matches these words.' };
  } else if (paused && r.inner) r = { ...r, note: JEV_WORKER ? LIVE_PAUSED : 'Live readings are off here; this is the nearest phrase to your words.' };
  if (!r.inner) { cx.on = true; cx.res = null; cx.pin = null; cx.status = 'none'; cx.error = r.note || 'Nothing in the atlas matches these words.'; cx.chips = r.chips || []; if (!st.panel) setPanelOpen(true); setTab('focus'); redraw(); return; }
  showCompass(r, { fly: opt.fly, hint: opt.hint, pause: opt.pause, how: opt.pause ? 'typing' : 'find' });
}
function hopTo(k) { if (!core || k == null || k < 0) return; ++askSeq; showCompass(core.hop(k, { chips: cx.chips }), {}); }
function backTo(n) { if (!core) return; const r = core.back(n); if (r) { ++askSeq; showCompass(r, {}); } }
function closeCompassQuiet() { cx.on = false; cx.res = null; cx.pin = null; cx.status = 'idle'; cx.hint = ''; ++askSeq; }
function closeCompass() { const mine = st.focus.what && st.focus.what.cmp; closeCompassQuiet(); if (mine) setWhat(null); else { renderPanel(true); redraw(); } }
/* a pause in typing: the best phrase from the precompute (free), never a live call; the map never moves */
function compassPause() {
  const q = findEl.value.trim();
  if (q.length < 3 || !core || q === cx.q) return;
  const res = core.resolve(q);
  if (!res.best || res.best.qcov < 0.5) return;
  const sentence = !res.confident && res.words.length >= 2;
  askCompass(q, { offline: true, fly: false, pause: true, hint: res.confident ? '' : sentence && liveOn() ? 'The nearest phrase to your words. Press Enter to ask Jev about the whole sentence.' : 'The nearest phrase to your words.' });
}
/* the rings on the map: a dot where each phrase sits, its name where there is room; the pin on the term */
function compassOps(v, ops, drawn) {
  if (!cx.on || !cx.res || !core) return;
  const r = cx.res, boxes = [], clash = (b) => boxes.some((o) => b.x < o.x + o.w && b.x + b.w > o.x && b.y < o.y + o.h && b.y + b.h > o.y);
  let pin = null;
  if (cx.pin) { pin = [VX(v, cx.pin[0]), VY(v, cx.pin[1])]; boxes.push({ x: pin[0] - 4, y: pin[1] - 33, w: 8, h: 22 }, { x: pin[0] - 11, y: pin[1] - 11, w: 22, h: 22 }); }
  const rings = [[cx.showAll ? r.inner : r.inner.slice(0, CMP_CAP[0]), 0], [cx.showAll ? r.middle : r.middle.slice(0, CMP_CAP[1]), 1]];
  for (const [list, ring] of rings) for (const e of list) {
    const p = phrasePos(tOfK(e.id));
    if (!p) continue;
    const x = VX(v, p[0]), y = VY(v, p[1]);
    if (x < v.ins.l - 20 || x > v.W - v.ins.r + 20 || y < -20 || y > v.H + 20) continue;
    const hot = cx.hoverK === e.id || (st.hover && st.hover.kind === 'cp' && st.hover.id === e.id), a = hot ? 1 : ring ? 0.75 : 0.55 + 0.45 * e.w;
    ops.push(ring ? { t: 'c', x, y, r: 2.6, sw: 1.2, stroke: inkA(a) } : { t: 'c', x, y, r: 3.4, fill: inkA(a) });
    const S = getSprite('cp|' + e.label + '|' + ring, () => rasterCompassName(e.label, ring)), b = { x: x + 5, y: y - 8, w: S.tw + 6, h: 16 };
    if (hot || !clash(b)) {
      boxes.push(b);
      ops.push({ t: 's', S, x: x + 7, y, a, col: ring && !hot ? rgbF(COL.muted2) : INK });
      if (hot) ops.push({ t: 'l', x0: x + 7, y0: y + 7.6, x1: x + 7 + S.tw, y1: y + 7.6, hw: 0.6, col: inkA(1) });
      drawn.push({ kind: 'cp', id: e.id, ring, w: e.w, box: { x: x - 5, y: y - 8, w: S.tw + 16, h: 16 } });
    } else drawn.push({ kind: 'cp', id: e.id, ring, w: e.w, box: { x: x - 5, y: y - 5, w: 10, h: 10 } });
  }
  if (pin) { const sel = rgbF(COL.sel); ops.push({ t: 'c', x: pin[0], y: pin[1], r: 8, sw: 2, fill: [sel[0], sel[1], sel[2], 1], stroke: inkA(1) }, { t: 'c', x: pin[0], y: pin[1], r: 2.6, fill: inkA(1) }); }
}
function tipCompass(id, L) {
  const t = tOfK(id), n = t >= 0 ? M.pn[t + 1] - M.pn[t] : 0;
  return [E('div', { style: { fontWeight: 600 }, text: core.phraseLabel(id) }),
    E('div', { class: 'tip-sub', text: (L && L.ring ? 'Around “' : 'Same topic as “') + CA.clip(cx.label, 40) + '”, as Jev reads it (' + (L ? L.w.toFixed(2) : '') + ').' }),
    E('div', { class: 'tip-sub', text: int(n) + ' items carry it. The dot is where its works crowd.' }), E('div', { class: 'tip-pin', text: 'Click to hop here' })];
}
function compassChip(e, cls) {
  return E('button', { type: 'button', class: 'cmp-chip ' + cls, style: { opacity: String(cls === 'hid' ? 0.85 : 0.5 + 0.5 * e.w) },
    title: (cls === 'in' ? 'Same topic' : cls === 'mid' ? 'Around it' : 'Unrelated') + ', as Jev reads it: ' + e.w.toFixed(2) + '. Click to hop.',
    onclick: () => hopTo(e.id), onmouseenter: () => { cx.hoverK = e.id; redraw(); }, onmouseleave: () => { cx.hoverK = -1; redraw(); },
    onfocus: () => { cx.hoverK = e.id; redraw(); }, onblur: () => { cx.hoverK = -1; redraw(); } }, E('span', { text: e.label }), E('span', { class: 'w', text: e.w.toFixed(2) }));
}
const compassSlot = E('div', { class: 'compass-slot', id: 'jev-compass-slot', dataset: { hook: 'jev-compass' } });
function renderCompass() {
  const kids = [], r = cx.res, loading = cx.status === 'loading' || (!core && corePromise);
  if (!cx.on) {
    kids.push(E('section', { class: 'sec' }, E('p', { class: 'eyebrow', text: 'Jev compass' }), E('h2', { class: 'ph-big', text: 'Find a topic' }),
      E('p', { class: 'small', text: 'Type in the find field above (⌘K). Rows appear as you type. Pause, and the compass pins the best phrase on the map and shows the phrases around it, as a model (Jev) reads them. Click one to hop. ' + liveLine() }),
      E('p', { class: 'small', text: 'A source, venue, show or year named in your words becomes a fixed filter. Code reads it, and it wins over the model.' }),
      cx.error ? E('p', { class: 'cmp-note', text: cx.error }) : null, loading ? E('p', { class: 'cmp-asking', text: 'Loading the compass' }) : null,
      E('div', { class: 'cmp-ex' }, E('span', { class: 'eyebrow', text: 'Try' }), CMP_EX.map((q) => E('button', { type: 'button', class: 'cmp-link', text: q, onclick: () => { findEl.value = q; askCompass(q); } })))));
    compassSlot.replaceChildren(...kids);
    return compassSlot;
  }
  const trailC = core ? core.trail : [];
  const head = E('section', { class: 'sec' }, E('div', { class: 'head-row' }, E('p', { class: 'eyebrow', text: 'Jev compass' }), E('button', { class: 'btn', type: 'button', text: 'Close', onclick: closeCompass })),
    trailC.length > 1 ? E('nav', { class: 'cmp-trail', 'aria-label': 'Trail' }, trailC.flatMap((cr, n) => (n === trailC.length - 1 ? [E('span', { class: 'now', text: cr.label })] : [E('button', { type: 'button', title: 'Back to ' + cr.label, text: cr.label, onclick: () => backTo(n) }), E('span', { 'aria-hidden': 'true', text: '›' })]))) : null,
    E('h2', { class: 'ph-big', id: 'cmp-term', text: r ? cx.label : cx.q }));
  const status = [];
  if (cx.status === 'asking') head.append(E('p', { class: 'cmp-asking', id: 'cmp-asking', text: 'Asking Jev about the whole sentence' }));
  if (r && r.from === 'precompute') status.push(E('span', { text: 'From the precompute' }));
  if (r && r.from === 'live') {
    status.push(E('span', null, 'Live: Jev read the sentence and scored ', E('span', { class: 'mono', text: int(r.candidates) }), ' nearby phrases', r.cached ? ' (a cached answer)' : [' (', E('span', { class: 'mono', text: String(r.usage.calls) }), ' calls, $', E('span', { class: 'mono', text: r.usage.usd.toFixed(4) }), ')']));
    if (r.reading && r.reading.region && r.reading.region.length) status.push(E('span', null, 'region read as ', E('b', { text: r.reading.region[0][0] })));
  }
  for (const ch of cx.chips || []) status.push(E('span', { class: 'cmp-fixed', title: 'Named in your words: a fixed filter that wins over the model', text: ch.label }));
  if (status.length) head.append(E('p', { class: 'cmp-status' }, status));
  if (cx.hint && r && r.from !== 'live') head.append(E('p', { class: 'cmp-note', text: cx.hint }));
  if (r && r.note) head.append(E('p', { class: 'cmp-note', id: 'cmp-fallback', text: r.note }));
  if (!r && cx.error) head.append(E('p', { class: 'cmp-note', id: 'cmp-error', text: cx.error }));
  kids.push(head);
  if (r) {
    const inner = cx.showAll ? r.inner : r.inner.slice(0, CMP_CAP[0]), middle = cx.showAll ? r.middle : r.middle.slice(0, CMP_CAP[1]), cut = r.inner.length > inner.length || r.middle.length > middle.length;
    kids.push(E('section', { class: 'sec', id: 'cmp-inner' }, E('h3', null, 'Same topic', E('span', { class: 'mono sub', text: int(r.inner.length) })),
      E('p', { class: 'small', text: 'Jev reads these as the same topic (p ≥ 0.5), strongest first. The map marks them with filled dots.' }),
      E('div', { class: 'cmp-chips' }, inner.length ? inner.map((e) => compassChip(e, 'in')) : E('span', { class: 'sub', text: 'None.' }))));
    kids.push(E('section', { class: 'sec', id: 'cmp-middle' }, E('h3', null, 'Around it', E('span', { class: 'mono sub', text: int(r.middle.length) })),
      E('p', { class: 'small', text: 'Near by meaning and not unrelated, as Jev reads them; nearest on the map first' + (r.middle.length > CMP_CAP[1] && !cx.showAll ? ', the ' + CMP_CAP[1] + ' nearest shown' : '') + '. Hollow dots on the map.' }),
      E('div', { class: 'cmp-chips' }, middle.length ? middle.map((e) => compassChip(e, 'mid')) : E('span', { class: 'sub', text: 'None.' })),
      cut || cx.showAll ? E('button', { type: 'button', class: 'cmp-link', id: 'cmp-all', text: cx.showAll ? 'Show fewer' : 'Show all ' + int(r.inner.length + r.middle.length), onclick: () => { cx.showAll = !cx.showAll; renderPanel(true); redraw(); } }) : null,
      E('button', { type: 'button', class: 'cmp-link', id: 'cmp-hidden', text: int(r.hidden.length) + ' hidden as unrelated, ' + (cx.showHidden ? 'hide' : 'show'), onclick: () => { cx.showHidden = !cx.showHidden; renderPanel(true); } }),
      cx.showHidden ? E('div', { class: 'cmp-chips' }, r.hidden.map((e) => compassChip(e, 'hid'))) : null));
    kids.push(E('section', { class: 'sec', id: 'cmp-works' }, E('p', { class: 'small' }, 'The term is the focus’s what: its works, its sides and its phrases are in the ', E('button', { type: 'button', class: 'cmp-link', text: 'Focus tab', onclick: () => setTab('focus') }), '.')));
    kids.push(E('section', { class: 'sec' }, E('p', { class: 'small', text: 'The rings are a model’s reading, not a fact. For each of ' + int(core.data.phrases.length) + ' phrases, Jev (' + core.data.model + ') scored its ' + int(core.data.pool[0].length / 2) + ' nearest phrases by meaning as same topic, around it or unrelated; that precompute cost $' + core.data.cost.usd.toFixed(2) + ' for ' + int(core.data.cost.calls) + ' calls. A sentence is read live by a Cloudflare Worker with a daily spending cap.' })));
  }
  compassSlot.replaceChildren(...kids);
  return compassSlot;
}
function ringsSection() {
  const r = cx.res;
  return E('section', { class: 'sec', id: 'fx-rings' }, E('h3', null, 'The compass’s rings', E('span', { class: 'mono sub', text: int(r.inner.length) + ' + ' + int(r.middle.length) })),
    E('p', { class: 'small', text: 'Same topic (filled dots on the map) and around it (hollow dots, nearest on the map first), as a model (Jev) reads them. Click one to hop: it replaces the phrase.' }),
    E('div', { class: 'cmp-chips' }, r.inner.slice(0, CMP_CAP[0]).map((e) => compassChip(e, 'in'))),
    E('div', { class: 'cmp-chips' }, r.middle.slice(0, CMP_CAP[1]).map((e) => compassChip(e, 'mid'))),
    E('button', { type: 'button', class: 'cmp-link', text: 'All rings, the trail and the method: the Compass tab', onclick: () => setTab('compass') }));
}
function compassStatus() {
  if (!cx.on) return null;
  if (cx.status === 'asking') return E('p', { class: 'cmp-asking', id: 'cmp-asking', text: 'Asking Jev about the whole sentence' });
  if ((cx.status === 'none' || cx.status === 'error') && cx.error) return E('p', { class: 'cmp-note', id: 'cmp-error', text: cx.error });
  const r = cx.res, bits = [];
  if (r && r.note) bits.push(E('p', { class: 'cmp-note', id: 'cmp-fallback', text: r.note }));
  if (cx.hint && r && r.from !== 'live') bits.push(E('p', { class: 'cmp-note', text: cx.hint }));
  return bits.length ? bits : null;
}
/* the rings for a phrase what that came from the address or the trail (no flight, no new step) */
function openCompassOn(t) {
  if (!COMPASS) return;
  compassCore().then(() => {
    const wt = st.focus.what, k = kOfT(t);
    if (!wt || wt.k !== 'p' || wt.t !== t || k < 0) return;
    const r = core.hop(k, {});
    Object.assign(cx, { on: true, res: r, status: 'ready', error: '', chips: [], k, t, label: core.phraseLabel(k), pin: phrasePos(t) }); orderMiddle(r, cx.pin);
    cxCache.set(focusKey(st.focus), cxSnap());
    renderPanel(true); redraw();
  }).catch(() => {});
}
/* the old contract, honoured if something outside sets window.JevCompass = { mount(slot, api), query(text, api) } */
function jevCompassHook(text) {
  if (!COMPASS) return;
  st.compassAsked = String(text || '');
  const C = window.JevCompass;
  if (C && typeof C.query === 'function') { try { C.query(st.compassAsked, window.atlasApi); } catch (e) { compassSlot.dataset.error = String(e && e.message || e); } }
  return askCompass(st.compassAsked);
}
function mountCompass() {
  const C = window.JevCompass;
  if (!C || typeof C.mount !== 'function' || compassSlot.dataset.mounted) return;
  compassSlot.dataset.mounted = '1';
  try { C.mount(compassSlot, window.atlasApi); } catch (e) { compassSlot.dataset.error = String(e && e.message || e); }
}
window.addEventListener('jevcompass:ready', mountCompass);
