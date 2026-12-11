/* preview.js: the Preview tab, only in an area whose area.yaml says page.preview: on (docs/AREAS-PAGE.md). It shows what
   a work says: pointing at a dot shows it, a click keeps it, and with nothing pointed at or kept, the newest works. The
   text comes from small files beside the page (preview/<k>.json, AREA.preview.per works each), fetched when a work is
   shown and never before. It is written in simple Markdown and built as elements by mdNodes: every character of it goes
   in as text, so nothing in it can run, and no picture in it is loaded.
   In such an area the kept work has no card on the map (cards.js renderPin): this tab is the card. On a phone a tap on
   a dot brings the sheet to its half stop.
   Exports: mdNodes, previewOf, pvItem, pvShow, pvStep, pvOrder. */
const PREVIEW = AREA.preview, PV = { files: new Map(), read: new Map(), at: -1, key: '', el: null, t: 0, newKey: '' };
const PV_NEW = 8, PV_NEAR = 5;
/* the dots are there to be pointed at: drawn at the whole map too, and a little larger */
DOT_IN[0] = 0.5; DOT_IN[1] = 0.9; JDEF.r = J.r = 1.3;
/* ---------- Markdown, the simple parts: headings, lists, quotes, code, tables, rules, paragraphs ---------- */
const MD_URL = /^https?:\/\/[^\s<>"]+$/i;
function mdInline(t, deep) {
  const out = [], add = (x) => { if (typeof x === 'string' && typeof out[out.length - 1] === 'string') out[out.length - 1] += x; else if (x !== '') out.push(x); };
  const kids = (x) => ((deep || 0) > 5 ? [x] : mdInline(x, (deep || 0) + 1));
  const link = (href, inner) => (MD_URL.test(href) ? E('a', { href, target: '_blank', rel: 'noopener noreferrer' }, inner) : E('span', null, inner));
  let i = 0;
  while (i < t.length) {
    const c = t[i], rest = t.slice(i, i + 4000); let m;
    if (c === '\\' && /[\\`*_{}[\]()#+\-.!|~<>]/.test(t[i + 1] || '')) { add(t[i + 1]); i += 2; continue; }
    if (c === '`' && (m = /^(`+)([\s\S]*?[^`])\1(?!`)/.exec(rest))) { add(E('code', { text: m[2].replace(/^ (.+) $/, '$1') })); i += m[0].length; continue; }
    if ((c === '[' || (c === '!' && t[i + 1] === '[')) && (m = /^!?\[((?:[^[\]\\]|\\.|\[[^[\]]*\])*)\]\(\s*<?([^\s()<>]*(?:\([^\s()]*\)[^\s()<>]*)*)>?(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)/.exec(rest))) { add(link(m[2], kids(m[1] || m[2]))); i += m[0].length; continue; }
    if (c === '<' && (m = /^<(https?:\/\/[^\s<>]+)>/i.exec(rest))) { add(link(m[1], [m[1]])); i += m[0].length; continue; }
    if ((c === 'h' || c === 'H') && !/[\w/]/.test(t[i - 1] || '') && (m = /^https?:\/\/[^\s<>"'`\]]*[^\s<>"'`\].,;:!?)*_]/i.exec(rest))) { add(link(m[0], [m[0].replace(/^https?:\/\/(www\.)?/i, '')])); i += m[0].length; continue; }
    if ((c === '*' || c === '_') && t[i + 1] === c && (m = (c === '*' ? /^\*\*(?=\S)([\s\S]*?\S)\*\*/ : /^__(?=\S)([\s\S]*?\S)__(?!\w)/).exec(rest)) && (c === '*' || !/\w/.test(t[i - 1] || ''))) { add(E('strong', null, kids(m[1]))); i += m[0].length; continue; }
    if ((c === '*' || c === '_') && (m = (c === '*' ? /^\*(?=[^\s*])([^*]*[^\s*])\*(?!\*)/ : /^_(?=[^\s_])([^_]*[^\s_])_(?!\w)/).exec(rest)) && (c === '*' || !/\w/.test(t[i - 1] || ''))) { add(E('em', null, kids(m[1]))); i += m[0].length; continue; }
    if (c === '~' && (m = /^~~(?=\S)([\s\S]*?\S)~~/.exec(rest))) { add(E('del', null, kids(m[1]))); i += m[0].length; continue; }
    if (c === '\n') { if (/ {2}$/.test(typeof out[out.length - 1] === 'string' ? out[out.length - 1] : '') || t[i - 1] === '\\') add(E('br')); else add(' '); i++; continue; }
    add(c); i++;
  }
  return out;
}
function mdNodes(src, deep) {
  const L = String(src || '').replace(/\r\n?/g, '\n').replace(/\t/g, '    ').split('\n'), out = [], level = deep || 0;
  const BULLET = /^( *)(?:[-*+]|(\d{1,6})[.)]) +(.*)$/, FENCE = /^ {0,3}(`{3,}|~{3,})(.*)$/, RULE = /^ {0,3}([-*_])(?: *\1){2,} *$/, HEAD = /^ {0,3}(#{1,6}) +(.*?)(?: +#+)? *$/, ROW = /^ {0,3}\|.*\|? *$/;
  const starts = (x) => FENCE.test(x) || RULE.test(x) || HEAD.test(x) || /^ {0,3}>/.test(x) || BULLET.test(x);
  let i = 0;
  while (i < L.length) {
    const l = L[i]; let m;
    if (!l.trim()) { i++; continue; }
    if ((m = FENCE.exec(l)) && !(m[1][0] === '`' && m[2].includes('`'))) {
      const end = new RegExp('^ {0,3}' + m[1][0] + '{' + m[1].length + ',} *$'), code = [];
      for (i++; i < L.length && !end.test(L[i]); i++) code.push(L[i]);
      i++; out.push(E('pre', { tabindex: '0' }, E('code', { text: code.join('\n') }))); continue;
    }
    if (RULE.test(l)) { out.push(E('hr')); i++; continue; }
    if ((m = HEAD.exec(l))) { out.push(E(m[1].length < 3 ? 'h3' : m[1].length === 3 ? 'h4' : 'h5', null, mdInline(m[2]))); i++; continue; }
    if (/^ {0,3}>/.test(l) && level < 5) {
      const q = [];
      for (; i < L.length && L[i].trim() && (/^ {0,3}>/.test(L[i]) || !starts(L[i])); i++) q.push(L[i].replace(/^ {0,3}> ?/, ''));
      out.push(E('blockquote', null, mdNodes(q.join('\n'), level + 1))); continue;
    }
    if (ROW.test(l) && /^ {0,3}\|?(?: *:?-+:? *\|)+ *:?-* *:? *\|? *$/.test(L[i + 1] || '')) {
      const cells = (x) => x.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map((y) => y.trim()), head = cells(l), rows = [];
      for (i += 2; i < L.length && ROW.test(L[i]); i++) rows.push(cells(L[i]));
      out.push(E('div', { class: 'tw' }, E('table', null, E('thead', null, E('tr', null, head.map((x) => E('th', null, mdInline(x))))), E('tbody', null, rows.map((r) => E('tr', null, head.map((_, k) => E('td', null, mdInline(r[k] || '')))))))));
      continue;
    }
    if ((m = BULLET.exec(l)) && level < 8) {
      const num = m[2] != null, base = m[1].length, items = [];
      while (i < L.length) {
        const b = BULLET.exec(L[i]);
        if (b && b[1].length <= base + 1 && (b[2] != null) === num && !RULE.test(L[i])) { items.push([b[3]]); i++; continue; }
        if (b && b[1].length <= base + 1) break;
        if (!L[i].trim()) {   // a blank line: the list goes on when what follows is in it
          let k = i; while (k < L.length && !L[k].trim()) k++;
          const n = k < L.length ? BULLET.exec(L[k]) : null;
          if (k >= L.length || !(/^ {2,}/.test(L[k]) && /^ */.exec(L[k])[0].length > base || (n && n[1].length <= base + 1 && (n[2] != null) === num))) break;
          items[items.length - 1].push(''); i = k; continue;
        }
        const ind = /^ */.exec(L[i])[0].length;
        if (ind <= base && starts(L[i])) break;
        items[items.length - 1].push(L[i].slice(Math.min(ind, base + (num ? 3 : 2)))); i++;
      }
      out.push(E(num ? 'ol' : 'ul', num && +m[2] !== 1 ? { start: m[2] } : null, items.map((x) => {
        const todo = /^\[([ xX])\] +(.*)$/.exec(x[0]); if (todo) x[0] = (todo[1] === ' ' ? '☐ ' : '☑ ') + todo[2];
        const nodes = mdNodes(x.join('\n'), level + 1);
        return E('li', todo ? { class: 'todo' } : null, nodes.length && nodes[0].tagName === 'P' ? [[...nodes[0].childNodes], nodes.slice(1)] : nodes);
      })));
      continue;
    }
    const p = [];
    do { p.push(L[i]); i++; } while (i < L.length && L[i].trim() && !starts(L[i]));
    out.push(E('p', null, mdInline(p.map((x) => x.replace(/^ +/, '')).join('\n').trim())));
  }
  return out;
}
/* ---------- the files ---------- */
/* a work's preview: the object, null when it has none, undefined while its file is on the way */
function previewOf(i) {
  const k = Math.floor(i / PREVIEW.per);
  if (!PREVIEW.files) return null;
  if (!PV.files.has(k)) {
    PV.files.set(k, undefined);
    fetch('preview/' + k + '.json').then((r) => (r.ok ? r.json() : r.status === 404 ? {} : Promise.reject(new Error('HTTP ' + r.status)))).then((d) => { PV.files.set(k, d || {}); pvAgain(k); }, () => { PV.files.set(k, 'failed'); pvAgain(k); });
  }
  const f = PV.files.get(k);
  return f === undefined ? undefined : f === 'failed' ? { failed: true } : f[M.ID[i]] || null;
}
const pvAgain = (k) => { if (st.tab === 'preview' && PV.at >= 0 && Math.floor(PV.at / PREVIEW.per) === k) renderPanel(true); };
/* ---------- which work ---------- */
const pvItem = () => (st.picked >= 0 ? st.picked : st.peek);
/* the works in view, newest first: of the open place or phrase, the time range and the sources kept */
function pvOrder() {
  const v = st.view, r = visRect(v);
  return remember('pv|' + focusKey(st.focus) + '|' + lensKey() + '|' + wkey() + '|' + (v.k <= 1.02 ? 'all' : r.map((x) => x.toFixed(4)).join()), () => {
    const fm = fMask(st.focus), lm = lensMask(), out = [];
    for (const i of ORDER) if ((!fm || fm[i]) && (!lm || lm[i]) && (weighted() || CA.dotInW(M, i, st.win)) && (v.k <= 1.02 || (M.X[i] >= r[0] && M.X[i] <= r[2] && M.Y[i] >= r[1] && M.Y[i] <= r[3]))) out.push(i);
    return out.sort((a, b) => (M.DT[a] < M.DT[b] ? 1 : M.DT[a] > M.DT[b] ? -1 : a - b));
  });
}
function pvStep(d) {
  const l = pvOrder(), at = l.indexOf(pvItem()), to = at < 0 ? 0 : at + d;
  if (to < 0 || to >= l.length) return false;
  pick(l[to]); return true;
}
/* shown by a click, a tap, a key or a row: kept, with the panel open on it */
HOOK.pick = (i) => {
  st.peek = -1; clearTimeout(PV.t);
  if (i < 0) { if (st.tab === 'preview') renderPanel(); return; }
  if (!phone() && !st.panel) setPanelOpen(true);
  if (phone() && st.sheet === 0) setSheet(1);
  setTab('preview', true); renderPanel(); pvClear(i);
};
/* pointing at a dot: once the pointer rests on it, and never over a kept one. It stays when the pointer moves off, so
   the way to the panel does not lose it */
HOOK.hover = (h) => {
  clearTimeout(PV.t);
  if (st.tab !== 'preview' || st.picked >= 0 || !h || !(h.kind === 'i' || h.kind === 'wt')) return;
  PV.t = setTimeout(() => { if (st.hover === h && st.picked < 0 && st.peek !== h.id) { st.peek = h.id; renderPanel(); } }, 110);
};
/* the map moved: the newest list follows what is in view, and so does "3 of 42 in view" */
HOOK.view = () => {
  if (st.tab !== 'preview' || (!phone() && !st.panel)) return;
  const k = st.view.k <= 1.02 ? 'all' : visRect(st.view).map((x) => x.toFixed(3)).join();
  if (k === PV.newKey) return;
  PV.newKey = k; clearTimeout(HOOK.view.t);
  HOOK.view.t = setTimeout(() => { if (st.tab === 'preview') renderPanel(true); }, 250);
};
HOOK.scroll = () => (PV.at >= 0 ? PV.read.get(PV.at) || 0 : 0);
scrollEl.addEventListener('scroll', () => { if (st.tab === 'preview' && PV.at >= 0 && pvItem() === PV.at) PV.read.set(PV.at, scrollEl.scrollTop); }, { passive: true });
/* a phone: the tapped dot must not end up behind the sheet */
function pvClear(i) {
  const v = (fly && fly.to) || st.view; if (!phone() || !v) return;
  const y = VY(v, M.Y[i]), bot = v.H - v.ins.b;
  if (y < bot - 24 && y > v.ins.t + 10) return;
  flyTo(clampV({ ...v, cy: v.cy + (y - (v.ins.t + bot) / 2) / (v.s0 * v.k) }), 260);
}
/* left and right: the next and the one before, when a work is kept or pointed at (else the arrows pan the map) */
document.addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey || e.shiftKey || (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight')) return;
  const t = e.target; if (st.tab !== 'preview' || pvItem() < 0 || (t && (/INPUT|SELECT|TEXTAREA/.test(t.tagName) || (t.closest && t.closest('pre, .tw, #time'))))) return;
  e.preventDefault(); e.stopImmediatePropagation(); pvStep(e.key === 'ArrowRight' ? 1 : -1);
});
/* Esc lets go of a work that was only pointed at too */
document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && st.tab === 'preview' && st.picked < 0 && st.peek >= 0 && document.activeElement !== findEl) { e.stopImmediatePropagation(); st.peek = -1; renderPanel(); } });
/* ---------- what it shows ---------- */
const pvIcon = (d) => { const s = S('svg', { class: 'ic', viewBox: '0 0 18 18', 'aria-hidden': 'true' }); s.append(S('path', { d })); return s; };
/* the bar over the text: the one before, the next, where that is among the works in view, and the way back to the list */
function pvBar(i) {
  const l = pvOrder(), at = l.indexOf(i), b = (id, label, d, fn, off) => E('button', { type: 'button', id, 'aria-label': label, title: label, disabled: off, onclick: () => { fn(); const n = $(id); if (n) n.focus({ preventScroll: true }); } }, pvIcon(d));
  return E('div', { class: 'pv-bar', id: 'pv-bar' }, E('span', { class: 'grow', text: at < 0 ? 'Not in view' : int(at + 1) + ' of ' + int(l.length) + (st.view.k <= 1.02 ? '' : ' in view') + ', newest first' }),
    b('pv-prev', 'Previous (left arrow)', 'M11 4.5L6.5 9l4.5 4.5', () => pvStep(-1), at === 0 || !l.length), b('pv-next', 'Next (right arrow)', 'M7 4.5L11.5 9 7 13.5', () => pvStep(1), at === l.length - 1),
    b('pv-x', 'Back to the newest (Esc)', 'M4.75 4.75l8.5 8.5M13.25 4.75l-8.5 8.5', () => { if (st.picked >= 0) pick(-1); else { st.peek = -1; renderPanel(); } }));
}
function pvArticle(i, P) {
  const s = STREAM[M.STR[i]], meta = (P && P.meta) || [], said = (w) => (meta.find((x) => x[0].toLowerCase() === w) || [])[1], c = M.C[i], links = ((P && P.links) || []).filter((x) => MD_URL.test(x[1]));
  const dd = (k, v) => [E('dt', { text: k }), E('dd', null, v)];
  return E('article', { class: 'pv', dataset: { id: M.ID[i] } },
    E('p', { class: 'pv-kind' }, (P && P.kind) || cap1(s.one), ' · ', said('when') || said('date') || fmt.day(M.DT[i]), c >= 0 ? [' · ', E('button', { type: 'button', class: 'linkbtn', text: CL[c].name, title: 'Open the place', onclick: () => openPlace('c', c, 'preview') })] : null),
    E('h2', { class: 'pv-title' }, titleLink(i, null, titleOf(i))),
    E('div', { class: 'pv-text' }, P === undefined ? E('p', { class: 'pv-note', text: 'Loading the text.' }) : P && P.failed ? E('p', { class: 'pv-note' }, 'The text did not load. ', E('button', { type: 'button', class: 'linkish', text: 'Try again', onclick: () => { PV.files.delete(Math.floor(i / PREVIEW.per)); renderPanel(true); } }))
      : P && P.md ? mdNodes(P.md) : E('p', { class: 'pv-note', text: 'No text is kept for this one.' })),
    links.length ? E('ul', { class: 'rows pv-links' }, links.map(([t, u]) => E('li', null, E('a', { href: u, target: '_blank', rel: 'noopener noreferrer', text: t })))) : null,
    E('dl', { class: 'pv-meta' }, meta.filter((x) => !/^(when|date)$/i.test(x[0])).map(([k, v]) => dd(k, v)), said('where') || !refOf(i) ? null : dd('Where', refOf(i)), dd('Link', copyButton('pv-copy', 'Copy link', () => workUrl(i)))));
}
function pvAround(i) {
  const out = [], chips = namesChips(i, 14), near = CA.nearestWorks(M, CA.workOf(M, i), PV_NEAR + 1).filter((v) => v !== CA.workOf(M, i)).slice(0, PV_NEAR);
  if (chips) out.push(E('section', { class: 'sec', id: 'pv-names' }, E('h3', { text: 'It names' }), chips));
  const G = refGroups(i);
  if (G.length) out.push(E('section', { class: 'sec', id: 'pv-refs' }, E('h3', { class: 'h-row' }, E('span', { text: 'Connected to' }), linesButton()), G.map(([h, l]) => [E('p', { class: 'sub', text: h }), E('ul', { class: 'rows' }, l.slice(0, 10).map(refRow)), l.length > 10 ? E('p', { class: 'sub', text: 'and ' + (l.length - 10) + ' more' }) : null])));
  out.push(E('section', { class: 'sec', id: 'pv-near' }, E('h3', { text: 'Nearest on the map' }), E('ul', { class: 'rows' }, near.map(refRow))));
  return out;
}
/* the newest few, of what is in view */
function pvNewest() {
  const l = pvOrder(), whole = st.view.k <= 1.02, f = st.focus;
  return [E('section', { class: 'sec', id: 'pv-newest' }, E('h3', { text: 'Newest ' + (isEmpty(f) ? (whole ? 'on the map' : 'in view') : 'of ' + CA.clip(focusName(f), 60) + (whole ? '' : ', in view')) }),
    E('p', { class: 'small', text: touchy() ? 'Tap a dot to read it here.' : 'Point at a dot to read it here. A click keeps it.' }),
    l.length ? E('ul', { class: 'pv-new' }, l.slice(0, PV_NEW).map((i) => E('li', null, E('button', { type: 'button', dataset: { id: M.ID[i] }, onclick: () => goWork(i) }, E('span', { class: 't', text: titleOf(i) }), E('span', { class: 'm', text: [cap1(STREAM[M.STR[i]].one), fmt.day(M.DT[i])].join(' · ') }))))) : E('p', { class: 'empty', text: 'Nothing here' + (filtWords() ? ' with ' + filtWords() : '') + '.' }))];
}
HOOK.parts = () => {
  const i = pvItem();
  if (i < 0) { PV.at = -1; PV.el = null; return pvNewest(); }
  const P = previewOf(i), key = i + '|' + (P === undefined ? 'wait' : P && P.failed ? 'failed' : 'in') + '|' + (GX ? 1 : 0);
  if (key !== PV.key || !PV.el) { PV.key = key; PV.el = [pvArticle(i, P), ...pvAround(i)]; }
  if (PV.at !== i) { PV.at = i; graphWant(); }
  const sc = $('scroll'); let h = $('pv-head');   // the bar stands above the scrolling text, so it stays (page.html hides it on the other tabs)
  if (!h) { h = E('div', { id: 'pv-head' }); sc.before(h); }
  h.replaceChildren(pvBar(i));
  return PV.el;
};
