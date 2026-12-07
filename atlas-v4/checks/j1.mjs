// The J1 test: "to get to a link that feels curated", in a real Chrome at 1280 x 800.
//   node atlas-v4/checks/j1.mjs [--url BASE] [--entry e|a|b|c] [--all]   ->  checks/j1.json, exit 1 on a failed check
// BASE: the atlas-v4 folder over http (ATLAS_URL; default http://localhost:8000/); it opens index.test.html (the page
// plus its test hands; atlasDo clicks with real pointer events). With no --entry it runs the page a visit opens: the
// start on the About tab ("start"). --entry opens one of the older starts of the Focus tab by its address (#entry=e
// for the echoes); --all runs the start and then e, a, b and c one after another.
//   1. cold open: at least 3 outbound links to works on screen within 2 s of the map being ready, with no click; the start
//      (About) shows three rising places, each a place link, a month line, its rise and one work with its link and source
//   2. one click on a place on the map (a region's name) and one on a place link of the start: within 1 s, 3 to 5 picks
//      with reasons above the fold, from 2 or more sources where the place has them
//   3. any dot: hover shows the work, a click pins the card with its link
//   4. each pick's reason is one line of plain words (no rank line, at most 140 characters)
//   5. word budgets: the start 60 to 100 words (for the start a visit opens on and for Echoes, entry e, the titles of
//      works do not count: their length changes with the data), the start panel at most 155 with every word counted
//      (Echoes: 100 with the titles left out); a place's panel at most 170 on its
//      first screen (the picks with one-line reasons, and the stats row under them when it is in view); the bar at most 16
//   6. every place's picks (78 places, the "Mixed:" ones out of the start): 3 to 5 (fewer only when the middle of the
//      place holds fewer works with a title, or one source only: the rule takes at most 2 per source), from 2 or more
//      sources where the middle has them (the works the picks rule may take: the central third of their cluster, half
//      their text neighbours there)
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const BASE = arg('--url', process.env.ATLAS_URL || 'http://localhost:8000/'), S = (process.env.ATLAS_SESSION || 'v4') + '-j1';
const ab = (...a) => execFileSync('agent-browser', ['--session', S, ...a], { encoding: 'utf8', maxBuffer: 64 << 20, timeout: 120000 });
const js = (code) => { const j = JSON.parse(execFileSync('agent-browser', ['--session', S, '--json', 'eval', '--stdin'], { input: code, encoding: 'utf8', maxBuffer: 64 << 20, timeout: 120000 })); if (j.success === false) throw new Error(j.error); const r = j.data && 'result' in j.data ? j.data.result : j.data; return typeof r === 'string' ? JSON.parse(r) : r; };

/* in the page: what a visitor sees. A link or a word counts when it is inside the window and inside every scrolling
   box around it (above the fold), and not hidden. */
const HELPERS = `
const seen = (el) => { if (!el || !el.getClientRects().length) return false; if (el.checkVisibility && !el.checkVisibility()) return false;   /* inside a closed part (details): not shown */
  let r = el.getBoundingClientRect(); if (r.bottom <= 0 || r.top >= innerHeight || r.right <= 0 || r.left >= innerWidth) return false;
  for (let p = el.parentElement; p; p = p.parentElement) { const cs = getComputedStyle(p); if (cs.display === 'none' || cs.visibility === 'hidden') return false; if (/(auto|scroll|hidden)/.test(cs.overflowY)) { const q = p.getBoundingClientRect(); if (r.top >= q.bottom - 2 || r.bottom <= q.top + 2) return false; } } return true; };
const workLinks = () => [...document.querySelectorAll('a[href^="http"]')].filter((a) => seen(a) && !a.closest('.topbar, #attrib'));   // the maker's line on the map is no work
const wordsIn = (root) => { const out = []; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); while (w.nextNode()) { const n = w.currentNode, el = n.parentElement; if (!el || !seen(el)) continue; const rg = document.createRange(); rg.selectNodeContents(n); const rs = [...rg.getClientRects()]; if (!rs.some((r) => r.bottom > 0 && r.top < Math.min(innerHeight, root.getBoundingClientRect().bottom))) continue; out.push(n.textContent); } return out.join(' ').split(/\\s+/).filter((x) => /[A-Za-z0-9]/.test(x)); };
const pickState = () => { const rows = [...document.querySelectorAll('#fx-picks-list .pick')]; const vis = rows.filter((li) => seen(li.querySelector('a')) && seen(li.querySelector('.pick-why')));
  const src = new Set(vis.map((li) => atlasApi.data.sources[atlasApi.data.items.s[atlasApi.indexOf(li.dataset.id)]] || '').map((s) => s)); const L = atlasApi.model.L;
  return { n: rows.length, visible: vis.length, sources: [...new Set(vis.map((li) => L[atlasApi.indexOf(li.dataset.id)]))].length, why: vis.map((li) => li.querySelector('.pick-why').textContent), titles: vis.map((li) => li.querySelector('a').textContent.slice(0, 70)) }; };
const placeSources = (kind, id) => { const M = atlasApi.model, s = new Set(); for (let i = 0; i < M.N; i++) if (!M.TW[i] && (kind === 'r' ? M.REGOF[M.C[i]] === id : M.C[i] === id)) s.add(M.L[i]); return s.size; };
const waitFor = async (f, ms) => { const t0 = performance.now(); for (;;) { const v = f(); if (v || performance.now() - t0 > ms) return { v, ms: Math.round(performance.now() - t0) }; await new Promise((r) => setTimeout(r, 25)); } };
`;
const out = { at: new Date().toISOString(), base: BASE, runs: [] };
let fails = 0;
function run(entry) {
  const res = { entry, checks: [] }, ok = (name, pass, detail) => { res.checks.push({ name, pass: !!pass, detail }); if (!pass) fails++; console.log((pass ? 'pass ' : 'FAIL ') + '[' + entry + '] ' + name + ' ' + JSON.stringify(detail).slice(0, 260)); };
  try { ab('close'); } catch (e) { /* none */ }
  execFileSync('sleep', ['1']);
  execFileSync('sleep', ['2']);
for (let k = 0; ; k++) { try { ab('open', 'about:blank'); break; } catch (e) { if (k > 4) throw e; execFileSync('sleep', ['3']); } }
ab('set', 'viewport', '1280', '800');
  ab('open', BASE + 'index.test.html?j1=' + Date.now() + (entry === 'start' ? '' : '#entry=' + entry));
  // 1. cold open
  const c = js(`(async () => { ${HELPERS} for (let k = 0; k < 400 && !window.atlasReady; k++) await new Promise((r) => setTimeout(r, 50));
    const w = await waitFor(() => workLinks().length >= 3, 2000);
    const panel = document.getElementById('scroll'), entry = document.getElementById('entry');
    return JSON.stringify({ ready: !!window.atlasReady, tab: atlasState().tab, kind: entry ? entry.dataset.entry : null, echoes: document.querySelectorAll('.echo-now, .echo-map').length, links: workLinks().length, ms: w.ms, titles: workLinks().slice(0, 8).map((a) => a.textContent.slice(0, 60)),
      rise: [...document.querySelectorAll('#entry .door.rise')].map((li) => { const a = li.querySelector('a.item-title'), pl = li.querySelector('.placelink'); return { place: pl ? pl.textContent : '', placeHref: pl ? pl.getAttribute('href') : '', placeSeen: !!pl && seen(pl), spark: li.querySelectorAll('.spark svg path.sp-now, .spark svg path.sp-was').length, line: (li.querySelector('.rise-line') || {}).textContent || '', work: a ? a.href : '', workSeen: !!a && seen(a), why: (li.querySelector('.door-why') || {}).textContent || '' }; }),
      panelWords: wordsIn(panel).length, entryWords: entry ? wordsIn(entry).length : null, titleWords: workLinks().filter((a) => panel.contains(a)).reduce((n, a) => n + wordsIn(a).length, 0), bar: wordsIn(document.querySelector('.topbar')).length + (document.getElementById('find').placeholder.split(/\\s+/).length) }); })()`);
  ok('cold open: 3 or more outbound links to works on screen within 2 s of the map being ready, no click', c.ready && c.links >= 3 && c.ms <= 2000, c);
  if (entry === 'start') ok('a visit opens on the About tab with the start in it, and no echoes', c.tab === 'about' && c.kind === 'start' && c.echoes === 0, { tab: c.tab, kind: c.kind, echoes: c.echoes });
  if (entry === 'start') ok('the start shows the places rising in the last months: three, each its name as a link that opens it, a month line, its rise in words, and one work with its link and its source, all on the first screen',
    c.rise.length === 3 && new Set(c.rise.map((r) => r.place)).size === 3 && c.rise.every((r) => r.place && /^#pl=c\w+$/.test(r.placeHref) && r.placeSeen && r.spark === 2 && /up from/.test(r.line) && /^https?:/.test(r.work) && r.workSeen && r.why.length > 3), c.rise);
  else ok('an address with #entry=' + entry + ' opens the Focus tab', c.tab === 'focus', { tab: c.tab, kind: c.kind });
  // Echoes shows whole titles that wrap (an early ellipsis cut the useful part). A title is the content, and its
  // length changes with every data refresh, so for Echoes the budgets count the words around the titles. The start of
  // the About tab: its own budget leaves its three titles out for the same reason; the panel's counts every word.
  const own = entry === 'e' ? c.panelWords - c.titleWords : c.panelWords, ownEntry = entry === 'e' || entry === 'start' ? c.entryWords - c.titleWords : c.entryWords;
  const what = entry === 'e' ? ' words, titles of works not counted' : ' words';
  ok('the panel’s first screen holds at most ' + (entry === 'e' ? 100 : 155) + what, own <= (entry === 'e' ? 100 : 155), { words: c.panelWords, titles: c.titleWords });
  if (entry === 'e' || entry === 'a' || entry === 'start') ok('the start (' + (entry === 'start' ? 'About' : 'entry ' + entry) + ') holds 60 to 100 words' + (entry === 'a' ? '' : ', titles of works not counted'), ownEntry >= 60 && ownEntry <= 100, { words: c.entryWords, titles: c.titleWords });
  ok('the bar holds at most 16 words', c.bar <= 16, c.bar);
  // 2a. a click on a place on the map: the name of the region that holds "Voice agents, speech and audio"
  const p = js(`(async () => { ${HELPERS} const D = atlasApi.data, c = D.clusters.find((x) => x.name === 'Voice agents, speech and audio'), r = D.regions[c.region];
    atlasViewAt(1); await new Promise((res) => setTimeout(res, 100));
    const L = atlasDrawn().find((q) => q.kind === 'r' && q.text === r.name); if (!L) return JSON.stringify({ error: 'region name not drawn: ' + r.name });
    const t0 = performance.now(); atlasDo.clickAt(L.x - document.getElementById('gl').getBoundingClientRect().left, L.y - document.getElementById('gl').getBoundingClientRect().top);
    const w = await waitFor(() => pickState().visible >= 3, 1000);
    return JSON.stringify({ place: r.name, focus: atlasApi.focus().key, ms: Math.round(performance.now() - t0), ...pickState(), has: placeSources('r', r.id), panelWords: wordsIn(document.getElementById('scroll')).length }); })()`);
  ok('a click on a place on the map (' + (p.place || '?') + '): within 1 s, 3 to 5 picks with reasons above the fold, from 2 or more sources', !p.error && p.visible >= 3 && p.visible <= 5 && p.ms <= 1000 && (p.sources >= 2 || p.has < 2), p);
  ok('… and the panel’s first screen holds at most 170 words', p.panelWords <= 170, p.panelWords);
  ok('each pick’s reason is one line of plain words', (p.why || []).every((t) => t.length > 10 && t.length <= 140 && !/#\d/.test(t)), p.why);
  // 2b. a click on a place link of the start (the About tab's start, entries a and c); a start with no place links (b,
  // and Echoes) opens the place through the API instead, and the step's name says so
  const q = js(`(async () => { ${HELPERS} atlasApi.setFocus('|'); await new Promise((res) => setTimeout(res, 150));
    if (${JSON.stringify(entry)} === 'start') { document.querySelector('.tab[data-tab="about"]').click(); await new Promise((res) => setTimeout(res, 150)); }
    const b = document.querySelector('#entry .placelink'); const t0 = performance.now(); let name;
    if (b) { name = b.textContent; b.click(); } else { const c = atlasApi.data.clusters.find((x) => x.name === 'Voice agents, speech and audio'); name = c.name + ', opened by the API: this start has no place links'; atlasApi.openPlace('c', c.id); }
    const w = await waitFor(() => pickState().visible >= 3, 1000); const f = atlasApi.focus().key, m = /^([rc])(\\d+)\\|/.exec(f);
    return JSON.stringify({ place: name, link: !!b, tab: atlasState().tab, focus: f, ms: Math.round(performance.now() - t0), ...pickState(), has: m ? placeSources(m[1], +m[2]) : 0, panelWords: wordsIn(document.getElementById('scroll')).length }); })()`);
  ok((q.link ? 'a click on a place link of the start (' : 'a place (') + q.place + '): within 1 s, 3 to 5 picks with reasons above the fold, from 2 or more sources', (entry !== 'start' || (q.link && q.tab === 'focus')) && q.visible >= 3 && q.visible <= 5 && q.ms <= 1000 && (q.sources >= 2 || q.has < 2), q);
  ok('… and the panel’s first screen holds at most 170 words', q.panelWords <= 170, q.panelWords);
  if (entry === 'start') {
    // the place the start links to is held to the word budget like any other (the line above). The place the older runs
    // measured, opened the same way as then, is measured too.
    const q2 = js(`(async () => { ${HELPERS} atlasApi.setFocus('|'); await new Promise((res) => setTimeout(res, 150));
      const c = atlasApi.data.clusters.find((x) => x.name === 'Voice agents, speech and audio'), name = c.name + ', opened by the API'; const t0 = performance.now(); atlasApi.openPlace('c', c.id);
      const w = await waitFor(() => pickState().visible >= 3, 1000); const f = atlasApi.focus().key, m = /^([rc])(\\d+)\\|/.exec(f);
      return JSON.stringify({ place: name, focus: f, ms: Math.round(performance.now() - t0), ...pickState(), has: m ? placeSources(m[1], +m[2]) : 0, panelWords: wordsIn(document.getElementById('scroll')).length }); })()`);
    ok('a place (' + q2.place + '): within 1 s, 3 to 5 picks with reasons above the fold, from 2 or more sources', q2.visible >= 3 && q2.visible <= 5 && q2.ms <= 1000 && (q2.sources >= 2 || q2.has < 2), q2);
    ok('… and the panel’s first screen holds at most 170 words', q2.panelWords <= 170, q2.panelWords);
  }
  // 2c. the Echoes start: a click on the first pair's "Show the two on the map" opens a box around the two works
  const em = js(`(async () => { atlasApi.setFocus('|'); await new Promise((res) => setTimeout(res, 150));
    const a = document.querySelector('#entry .echo-map'); if (!a) return JSON.stringify({ none: true });
    a.click(); await new Promise((res) => setTimeout(res, 500)); const f = atlasApi.focus();
    return JSON.stringify({ focus: f.key, n: f.n }); })()`);
  if (entry === 'e' || !em.none) ok('a click on the first echo’s “Show the two on the map” opens a box that holds both works', !em.none && /^b/.test(em.focus) && em.n >= 2, em);
  // 3. a dot: hover shows the work, a click pins its card with its link
  const d = js(`(async () => { atlasApi.setFocus('|'); atlasViewAt(4, 0.5, 0.5); await new Promise((res) => setTimeout(res, 150));
    const o = atlasDot(1)[0]; if (!o) return JSON.stringify({ error: 'no dot' }); const { i, x, y } = o;
    atlasDo.hoverAt(x + 1, y + 1); await new Promise((res) => setTimeout(res, 120)); const tip = document.querySelector('.tip'); const shown = !!tip && !tip.hidden && tip.textContent.includes(atlasApi.titleOf(i).slice(0, 30));
    atlasDo.clickAt(x + 1, y + 1); await new Promise((res) => setTimeout(res, 150)); const a = document.querySelector('#card a.item-title');
    return JSON.stringify({ id: atlasApi.idOf(i), hover: shown, pinned: !!a, href: a ? a.href : '' }); })()`);
  ok('a dot: hover shows the work, a click pins the card with its link', d.hover && d.pinned && /^https?:/.test(d.href), d);
  // 6. every place
  if (entry === 'start' || entry === 'e') {
    const all = js(`(() => { const D = atlasApi.data, out = [], bad = []; let pass = 0;
      for (const kind of ['r', 'c']) for (const g of kind === 'r' ? D.regions : D.clusters) {
        atlasApi.openPlace(kind, g.id); const P = [...document.querySelectorAll('#fx-picks-list .pick')].map((li) => atlasApi.model.L[atlasApi.indexOf(li.dataset.id)]);
        const has = atlasApi.coreSources(kind, g.id);   // the works that pass the on-topic test, the only ones the picks rule may take
        // the smaller group's share of the place: the rule gives it a pick of its own from a fifth up, so below that one group alone is right
        const M = atlasApi.model; let nAll = 0, nRes = 0;
        for (let v = 0; v < M.N; v++) if (!M.TW[v] && (kind === 'c' ? M.C[v] : M.REGOF[M.C[v]]) === g.id) { nAll++; if (M.L[v] === 1) nRes++; }
        const small = nAll ? Math.min(nRes, nAll - nRes) / nAll : 0;
        const good = P.length >= Math.min(3, has.works) && P.length <= 5 && (new Set(P).size >= 2 || small < 0.2);
        if (good) pass++; else bad.push({ place: kind + ':' + g.id, name: g.name, picks: P.length, groups: new Set(P).size, small: +small.toFixed(3), passing: has, mixed: /^Mixed/.test(g.name) });
      }
      atlasApi.setFocus('|'); return JSON.stringify({ pass, of: D.regions.length + D.clusters.length, bad }); })()`);
    const real = all.bad.filter((x) => !x.mixed);   // a "Mixed:" place is no door, and its picks may be thin
    ok('every place but the “Mixed:” ones: 3 to 5 picks, from researchers and AI builders where the smaller group holds a fifth of the place or more (' + all.pass + ' of ' + all.of + ')', !real.length, all);
    // no "Mixed:" place is a door from the start
    const mx = js(`(async () => { if (${JSON.stringify(entry)} === 'start') { document.querySelector('.tab[data-tab="about"]').click(); await new Promise((res) => setTimeout(res, 150)); }
      const all = [...document.querySelectorAll('#entry .placelink')].map((b) => b.textContent); return JSON.stringify({ doors: all.length, mixed: all.filter((t) => /^Mixed/.test(t)) }); })()`);
    ok('no “Mixed:” place is a door from the start', mx.mixed.length === 0 && (entry !== 'start' || mx.doors >= 3), mx);
  }
  try { const e = ab('errors'); if (e.trim()) ok('no page errors', false, e.slice(0, 400)); } catch (e) { /* */ }
  out.runs.push(res);
}
for (const e of argv.includes('--all') ? ['start', 'e', 'a', 'b', 'c'] : [arg('--entry', 'start')]) run(e);
try { ab('close'); } catch (e) { /* gone */ }
fs.writeFileSync(new URL('./j1.json', import.meta.url), JSON.stringify(out, null, 1));
console.log(fails ? fails + ' failed' : 'J1: all pass');
process.exit(fails ? 1 : 0);
