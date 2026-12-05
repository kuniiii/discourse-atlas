/* jig.js: the jig (left), a tuning panel for the map's look, live: palette, lean tint and strength, dot size and growth,
   smoothing, fog, contour lines, word density, region boxes, reading marks, time; the focus switches; presets; copy,
   link and reset. Each control maps onto the renderer: a texture to bake again (ground), a placement to redo (place),
   or only uniforms.
   Exports: buildJig, paintJig, setJ, applyJ, jDiff, setF, applyF, setJigOpen, readColours, PRESETS_J. */
const JSPEC = [
  ['COLOUR: RESEARCH AGAINST INDUSTRY', [['pal', 'pal', 'palette'], ['lean', 'bool', 'lean tint'], ['leanS', 'range', 'tint strength', 0, 1, 0.05]]],
  ['DOTS', [['r', 'range', 'dot size', 0.5, 3, 0.05], ['emph', 'range', 'grow on zoom', 0, 1, 0.05]]],
  ['GROUND', [['smooth', 'seg', 'smoothing', [['none', 'none'], ['soft', 'soft'], ['strong', 'strong']]], ['fog', 'bool', 'fog'], ['lev', 'range', 'contour lines', 0, 40, 1]]],
  ['LABELS', [['ld', 'range', 'word density', 0.1, 1, 0.05], ['rbox', 'bool', 'region boxes'], ['marks', 'bool', 'reading marks'], ['ti', 'bool', 'titles when zoomed in']]],
  ['TIME', [['tm', 'time', 'time', [['win', 'window'], ['decay', 'decay'], ['q', 'quarters']]]]],
];
const JNOTE = { lean: 'a soft tint where a place leans 2 times or more to one side, with enough works', leanS: 'how strong the tint is', r: 'dot radius in px at the whole map',
  emph: 'how much dots grow and darken as you zoom in', smooth: 'extra blur on the fog, the contours and the tint', ld: 'share of the words of each level that may show',
  rbox: 'white boxes behind the region names', marks: 'the five reading marks (middle, knot, edge, bridge, gap)', ti: 'works’ titles beside their dots once the dots stand a line apart', tm: 'a window of months, recency decay, or quarters' };
const PRESETS_J = { 'Open map': {}, 'Lean': { lean: true, leanS: 0.7, r: 0.9, emph: 0.5 }, 'Dots': { fog: false, lev: 0, r: 1.7, emph: 1, ld: 0.45 }, 'Ink': { pal: 'ink', fog: false, lev: 34, rbox: true, marks: true } };
const GROUND_KEYS = new Set(['pal', 'smooth', 'fog', 'lev', 'lean', 'leanS']);
function readColours() {
  const p = PALETTES[J.pal] || PALETTES.mauve;
  COL.side = [p.r, p.b];
  document.documentElement.style.setProperty('--side-r', p.r); document.documentElement.style.setProperty('--side-b', p.b);
}
const jctl = new Map(), fctl = new Map();
let jT = 0;
function jigChanged(k) {
  trace('state', 'jig ' + k + ' = ' + J[k], 'jig control');
  if (k === 'pal') { readColours(); renderTimeline(); renderPanel(true); renderPin(true); }
  if (GROUND_KEYS.has(k)) dirty.ground = true;
  if (k === 'ld' || k === 'marks' || k === 'rbox') dirty.place = true;
  paintLegend(); paintJig(); redraw();
  clearTimeout(jT); jT = setTimeout(scheduleHash, 200);
}
/* a value from a control or from the address, made safe: numbers within their control's range, a palette or a
   smoothing that exists (own keys only), anything else back to its default */
const JRANGE = Object.fromEntries(JSPEC.flatMap(([, ctls]) => ctls.filter((c) => c[1] === 'range').map((c) => [c[0], [c[3], c[4]]])));
const SMOOTHS = { none: 1, soft: 1, strong: 1 };
/* Object.hasOwn needs Safari 15.4; this runs on every address with a hash, so older phones stopped at the start */
const hasKey = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
function jValue(k, v) {
  const d = JDEF[k];
  if (typeof d === 'number') { const x = +v, R = JRANGE[k]; return !Number.isFinite(x) ? d : R ? Math.min(R[1], Math.max(R[0], x)) : x; }
  if (typeof d === 'boolean') return !!v;
  const s = String(v);
  if (k === 'pal') return hasKey(PALETTES, s) ? s : d;
  if (k === 'smooth') return hasKey(SMOOTHS, s) ? s : d;
  return s;
}
function setJ(k, v) { if (!hasKey(JDEF, k)) return; J[k] = jValue(k, v); jigChanged(k); }
function applyJ(o) {
  for (const k of Object.keys(JDEF)) J[k] = o && hasKey(o, k) ? jValue(k, o[k]) : JDEF[k];
  readColours(); dirty.ground = dirty.place = true;
  paintJig(); paintLegend(); renderTimeline(); redraw();
}
const jDiff = () => { const d = {}; for (const k of Object.keys(JDEF)) if (J[k] !== JDEF[k]) d[k] = J[k]; return d; };
const FSPEC = [
  ['wc', 'Clicking a word', [['spot', 'opens its spot'], ['place', 'opens the place']]],
  ['phr', 'Phrase while a place is open', [['narrow', 'narrow'], ['replace', 'replace'], ['ask', 'ask once']]],
  ['work', 'Clicking a work', [['card', 'card'], ['focus', 'becomes the focus']]],
  ['draw', 'How the map draws the focus', [['dim', 'dim outside'], ['outline', 'outline only'], ['halo', 'halo']]],
];
const FNOTE = {
  wc: { spot: 'A: the works under the word, within its radius, replace the focus. The other spots of the same phrase are marked to hop to.', place: 'C: the words are street names. A click opens the cluster under the word. Hover still explains the word.' },
  phr: { narrow: 'The phrase narrows the place: “designers” in a region is the works of the region that say it.', replace: 'The phrase replaces the place: it shows on the whole map, and the panel offers “Only in <place>”.', ask: 'The first time, the panel asks; the answer holds for this session.' },
  work: { card: 'A card beside the dot; the focus stays. Esc or × closes it.', focus: 'The work and its ' + NEIGH_K + ' nearest works on the map become the where.' },
  draw: { dim: 'The rest of the map under the paper at ' + Math.round(DIM * 100) + '%, one ink outline at 90%.', outline: 'One ink outline; the what’s dots get a hairline ring.', halo: 'A soft light round the focus; the rest untouched.' },
};
function setF(k, v) {
  if (!FOK[k] || !FOK[k].includes(v)) return;
  FJ[k] = v;
  trace('state', 'focus switch ' + k + ' = ' + v, 'jig');
  if (k === 'phr') { st.ask = null; st.offer = null; }
  if (k === 'wc') st.lastClick = null;
  paintJig(); renderPanel(true); dirty.focus = true; redraw();
  clearTimeout(jT); jT = setTimeout(scheduleHash, 200);
}
function applyF(o) { for (const k of Object.keys(FDEF)) FJ[k] = o && FOK[k].includes(o[k]) ? o[k] : FDEF[k]; paintJig(); }
const JCLOSED = 'atlas.v4.jig-closed';
const jigClosed = (() => { try { const v = JSON.parse(localStorage.getItem(JCLOSED) || 'null'); return Array.isArray(v) ? new Set(v) : null; } catch (e) { return null; } })() || new Set(['DOTS', 'GROUND', 'LABELS']);
function foldable(title, sec) {
  const b = E('button', { type: 'button', 'aria-expanded': String(!jigClosed.has(title)), text: title, onclick: () => {
    if (jigClosed.has(title)) jigClosed.delete(title); else jigClosed.add(title);
    sec.dataset.closed = jigClosed.has(title) ? '1' : '0'; b.setAttribute('aria-expanded', String(!jigClosed.has(title)));
    try { localStorage.setItem(JCLOSED, JSON.stringify([...jigClosed])); } catch (e) { /* a convenience */ }
  } });
  sec.dataset.closed = jigClosed.has(title) ? '1' : '0';
  return E('h3', null, b);
}
function buildJig() {
  const secs = [], fsec = E('div', { class: 'jig-sec focus-sec', id: 'jig-focus' });
  fsec.append(foldable('FOCUS (TO FEEL)', fsec));
  for (const [k, label, vals] of FSPEC) {
    const ctl = E('span', { class: 'seg', id: 'f-' + k, role: 'group', 'aria-label': label }, vals.map(([v, t]) => E('button', { type: 'button', dataset: { v }, text: t, onclick: () => setF(k, v) })));
    const note = E('p', { class: 'jig-note', id: 'f-' + k + '-note' });
    fctl.set(k, { ctl, note });
    fsec.append(E('div', { class: 'jrow stack' }, E('label', { for: 'f-' + k, text: label }), ctl, note));
  }
  secs.push(fsec);
  for (const [title, rows] of JSPEC) {
    const sec = E('div', { class: 'jig-sec' });
    sec.append(foldable(title, sec));
    for (const [k, type, label, ...o] of rows) {
      let ctl, val = E('span', { class: 'jv' });
      if (type === 'range') { ctl = E('input', { type: 'range', min: o[0], max: o[1], step: o[2], id: 'j-' + k, 'aria-label': label }); ctl.addEventListener('input', () => setJ(k, ctl.value)); }
      else if (type === 'bool') { ctl = E('input', { type: 'checkbox', id: 'j-' + k, 'aria-label': label }); ctl.addEventListener('change', () => setJ(k, ctl.checked)); }
      else if (type === 'pal') ctl = E('div', { class: 'pals', id: 'j-' + k, role: 'group', 'aria-label': label }, Object.entries(PALETTES).map(([key, p]) => E('button', { type: 'button', dataset: { v: key }, title: p.name + ': research ' + p.r + ', industry ' + p.b, onclick: () => setJ('pal', key) }, E('i', { style: { background: p.r } }), E('i', { style: { background: p.b } }), E('span', { text: p.name }))));
      else ctl = E('span', { class: 'seg', id: 'j-' + k, role: 'group', 'aria-label': label }, o[0].map(([v, t]) => E('button', { type: 'button', dataset: { v }, text: t, onclick: () => (type === 'time' ? setTM('tm', v) : setJ(k, v)) })));
      jctl.set(k, { ctl, val, type });
      const segr = type === 'seg' || type === 'time';
      sec.append(type === 'pal' ? E('div', { class: 'jrow wide', title: JNOTE[k] || '' }, ctl) : E('div', { class: 'jrow' + (segr ? ' segrow' : ''), title: JNOTE[k] || '' }, E('label', { for: 'j-' + k, text: label }), segr ? E('span', null, ctl) : ctl, segr ? null : val));
    }
    secs.push(sec);
  }
  $('jig-body').replaceChildren(...secs);
  $('jig-presets').replaceChildren(...Object.keys(PRESETS_J).map((name) => E('button', { type: 'button', dataset: { p: name }, text: name, onclick: () => { applyJ({ ...JDEF, ...PRESETS_J[name] }); scheduleHash(); } })));
  paintJig();
}
function paintJig() {
  for (const [k, { ctl, val, type }] of jctl) {
    if (type === 'range') { ctl.value = J[k]; val.textContent = String(J[k]); }
    else if (type === 'bool') ctl.checked = J[k];
    else if (type === 'time') for (const b of ctl.querySelectorAll('button')) b.setAttribute('aria-pressed', String(b.dataset.v === TM.tm));
    else for (const b of ctl.querySelectorAll('button')) b.setAttribute('aria-pressed', String(b.dataset.v === J[k]));
  }
  for (const [k, { ctl, note }] of fctl) {
    for (const b of ctl.querySelectorAll('button')) b.setAttribute('aria-pressed', String(b.dataset.v === FJ[k]));
    note.replaceChildren(FNOTE[k][FJ[k]]);
    if (k === 'phr' && FJ.phr === 'ask') note.append(' ', askRule ? E('span', null, 'Answered: ', E('b', { text: askRule === 'narrow' ? 'keep it to the place' : 'the whole map' }), '. ', E('button', { type: 'button', id: 'f-forget', text: 'Forget the answer', onclick: forgetAsk })) : 'Not answered yet.');
  }
  for (const b of $('jig-presets').children) b.setAttribute('aria-pressed', String(JSON.stringify(J) === JSON.stringify({ ...JDEF, ...PRESETS_J[b.dataset.p] })));
}
function setJigOpen(on) { if (!!on !== !!st.jig) dropHover(on ? 'the jig opened' : 'the jig closed'); st.jig = !!on; if (st.jig) document.body.classList.add('jig-avail'); document.body.classList.toggle('jig-on', st.jig); $('jig-open').setAttribute('aria-pressed', String(st.jig)); relayout(); }
$('jig-open').addEventListener('click', () => setJigOpen(!st.jig));
$('jig-tab').addEventListener('click', () => setJigOpen(true));
$('jig-close').addEventListener('click', () => setJigOpen(false));
$('jig-reset').addEventListener('click', () => { applyJ(JDEF); applyF(FDEF); renderPanel(true); redraw(); scheduleHash(); });
$('jig-copy').addEventListener('click', () => {
  const text = JSON.stringify({ jig: { ...J }, focus: { ...FJ }, time: { ...TM } }, null, 1), b = $('jig-copy');
  const done = () => { b.textContent = 'copied'; setTimeout(() => { b.textContent = 'copy'; }, 1200); };
  try { navigator.clipboard.writeText(text).then(done, done); } catch (e) { done(); }
});
$('jig-link').addEventListener('click', () => {
  writeHash();
  const done = () => { const b = $('jig-link'); b.textContent = 'copied'; setTimeout(() => { b.textContent = 'link'; }, 1200); };
  try { navigator.clipboard.writeText(location.href).then(done, done); } catch (e) { done(); }
});
/* the jig: ` alone (never with Cmd, Ctrl or Alt: Cmd+` switches windows on a Mac); debug: Cmd+Shift+D (Ctrl elsewhere) */
document.addEventListener('keydown', (e) => { if (!BUILD.public && e.key === '`' && !e.metaKey && !e.ctrlKey && !e.altKey && !/INPUT|SELECT|TEXTAREA/.test((e.target && e.target.tagName) || '')) { e.preventDefault(); setJigOpen(!st.jig); } });
document.addEventListener('keydown', (e) => { if ((e.metaKey || e.ctrlKey) && e.shiftKey && (e.key === 'd' || e.key === 'D')) { e.preventDefault(); setDebug(!st.debug); setJigOpen(st.debug); } });   // Cmd+Shift+D opens the jig with the debug view and closes both, in every build (Peter, 5 Dec 2026: "make sure the jig opens with debug"); ` still toggles the jig alone where it exists
