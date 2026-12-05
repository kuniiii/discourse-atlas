// The frontend's verification loop, as atlas-v3's; its states come from atlas-v3/checks/cases.json (read only).
//   node atlas-v4/checks/verify.mjs [--run NAME] [--only LABEL,LABEL] [--url BASE]
// BASE: the atlas-v4 folder over http (or ATLAS_URL; default http://localhost:8000/); it opens index.test.html.
// Walks a list of states in a real Chrome at 1280 x 800 (agent-browser, its own session), each through the page's own
// handlers (window.atlasDo: real pointer events for clicks and hovers, the find field for phrases), and saves into
// checks/runs/<run>/<label>/: trace.json (window.atlasTrace), why.txt (window.atlasWhy()), inv.json (the invariants),
// state.json, map.jpg (the canvas) and map-debug.jpg (the canvas with the debug overlay). Prints a one-screen table.
// Exit 1 when an invariant warns. Pictures come from canvas.toDataURL, so no screenshot budget is spent.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const RUN = arg('--run', 'latest'), ONLY = arg('--only', ''), BASE = arg('--url', process.env.ATLAS_URL || 'http://localhost:8000/') + 'index.test.html';
const SESSION = process.env.ATLAS_SESSION ? process.env.ATLAS_SESSION + '-verify' : 'v4-verify';
const OUT = path.join(here, 'runs', RUN);
const ab = (...a) => execFileSync('agent-browser', ['--session', SESSION, ...a], { encoding: 'utf8', maxBuffer: 64 << 20, timeout: 120000 });
function js(code) {
  const out = execFileSync('agent-browser', ['--session', SESSION, '--json', 'eval', '--stdin'], { input: code, encoding: 'utf8', maxBuffer: 64 << 20, timeout: 120000 });
  const j = JSON.parse(out);
  if (j.success === false) throw new Error(j.error || out.slice(0, 300));
  let r = j.data && 'result' in j.data ? j.data.result : j.data;
  return typeof r === 'string' ? JSON.parse(r) : r;
}
const PETER = '#c=7b&w=2025-01.2026-11&l=p%3Avisualization&s=none&b=none&z=1.000,0.5233,0.3845&t=focus&pl=r9&in=0';
// each step: a fresh load (open) and/or actions (do, the body of an async function in the page)
const STEPS = [
  { label: '01-peter', open: PETER },
  { label: '02-peter-hover', do: `atlasDo.hoverLabel('r', 'Inference, open models, search and data')` },
  { label: '02b-peter-hover-at-tag', do: `atlasDo.unhover(); atlasDo.hoverNearTag()` },
  { label: '03-peter-zoomed', do: `atlasDo.unhover(); atlasDo.zoomFocus()` },
  { label: '04-story-whole-map', open: '#in=0' },
  { label: '05-story-region', do: `atlasDo.clickLabel('r', 'Design, creativity and generative images')` },
  { label: '06-story-designers', do: `await atlasDo.find('designers', 'p:designer')` },
  { label: '07-story-box', do: `atlasApi.setBox([0.545, 0.68, 0.645, 0.78])` },
  { label: '08-story-back', do: `atlasDo.back()` },
  { label: '09-story-jun-nov', do: `atlasDo.window(-6)` },
  { label: '10-cluster-3a', do: `atlasDo.window(0); atlasDo.cluster('3a')` },
  { label: '11-compass-designers', do: `atlasApi.setFocus('|'); await atlasDo.find('designers', 'p:designer')` },
  { label: '12-compass-hop', do: `atlasDo.hop(0)` },
  { label: '13-phrase-alone', open: '#in=0&l=p%3Avisualization' },
  { label: '14-switch-outline', open: PETER + '&fd=outline' },
  { label: '15-switch-halo', open: PETER + '&fd=halo' },
  { label: '16-switch-work-focus', open: '#in=0&fw=focus&pl=r1', do: `atlasDo.zoomFocus(); await new Promise((r) => setTimeout(r, 500)); atlasDo.clickDot()` },
  { label: '17-switch-replace', open: '#in=0&fp=replace&pl=r1', do: `await atlasDo.find('designers', 'p:designer')` },
  { label: '19-region-alone-r12', open: '#in=0&pl=r12' },
  { label: '20-cluster-small', open: '#in=0&pl=c9c' },
  // board 44's word clicks (5 Dec 2026): the states live in cases.json ("verify"). That file sits in atlas-v3 because
  // the pure check (pure.mjs) reads the same cases there: one list for both versions
  ...JSON.parse(fs.readFileSync(path.join(here, '..', '..', 'atlas-v3', 'checks', 'cases.json'), 'utf8')).verify || [],
  // titles when zoomed in (5 Dec 2026): deep views with no focus, a cluster open, a spot open, and the lens over titles
  { label: '32-zoom-titles', open: '#in=0&z=16.000,0.6200,0.4500' },
  { label: '33-zoom-titles-cluster', open: '#in=0&pl=c9c&z=18.084,0.8921,0.2659' },
  { label: '34-zoom-titles-spot', open: '#in=0&z=14.000,0.3000,0.5500', do: `const b = atlasDo.boxes().find((q) => q.kind === 't'); if (!b) window.verifyMissed = 'no word is drawn to click, so no spot is open in this state'; else atlasDo.clickAt(b.x - document.getElementById('gl').getBoundingClientRect().left, b.y - document.getElementById('gl').getBoundingClientRect().top)` },
].filter((s) => !ONLY || ONLY.split(',').some((o) => s.label.startsWith(o)));

const COLLECT = `
  const inv = await atlasDo.settle();
  /* a step whose own click found nothing to click warns, so its picture is not read as the state it names */
  if (window.verifyMissed) { inv.push({ rule: 'the step did what its name says', pass: false, detail: window.verifyMissed }); window.verifyMissed = ''; }
  const why = atlasWhy(), state = atlasState(), trace = atlasTrace.entries(120), cost = atlasTrace.cost(), invs = atlasTrace.inv();
  const jpg = atlasDo.jpg(); atlasDo.debug(true); const jpgDebug = atlasDo.jpg(); const log = (document.getElementById('dbg-log') || {}).textContent || ''; atlasDo.debug(false);
  const tip = document.querySelector('.atlas-tip');
  return JSON.stringify({ inv, why, state: { focus: state.focus, title: state.title, n: state.n, F: state.F, view: { k: state.view.k } }, trace, cost, invs, jpg, jpgDebug, log,
    tip: tip && !tip.hidden ? tip.textContent.slice(0, 120) : '', drawMs: window.atlasState().drawMs, bench: atlasTraceBench(1000) });`;

fs.mkdirSync(OUT, { recursive: true });
// a fresh browser for every run (the box's Chrome keeper kills pages over about 800 MB)
try { ab('close'); } catch (e) { /* no session yet */ }
execFileSync('sleep', ['1.5']);
for (let k = 0; ; k++) { try { ab('open', 'about:blank'); break; } catch (e) { if (k > 4) throw e; execFileSync('sleep', ['2']); } }
ab('set', 'viewport', '1280', '800');
const rows = [];
let warns = 0, opens = 0;
for (const s of STEPS) {
  process.stderr.write(s.label + ' ');
  if (s.open) {
    // a query per step: a fresh load, not a same-page hash change. A load that times out (the box's Chrome keeper, or a
    // tab grown over many loads) gets a fresh browser and one more try (5 Dec 2026: 26 states, the 21st load hung)
    // A fresh browser every 9 loads too: one tab past about 20 loads of this 4 MB page got killed or hung.
    const fresh = () => { try { ab('close'); } catch (e2) { /* gone */ } execFileSync('sleep', ['2']); ab('open', 'about:blank'); ab('set', 'viewport', '1280', '800'); };
    if (++opens % 9 === 0) fresh();
    try { ab('open', BASE + '?step=' + s.label + s.open); }
    catch (e) { fresh(); ab('open', BASE + '?step=' + s.label + s.open); }
    const ready = () => js(`(async () => { for (let k = 0; k < 100 && !(window.atlasDo && window.atlasState); k++) await new Promise((r) => setTimeout(r, 100)); await new Promise((r) => setTimeout(r, 400)); return true; })()`);
    try { ready(); } catch (e) { process.stderr.write('(a fresh browser) '); fresh(); ab('open', BASE + '?step=' + s.label + s.open); ready(); }   // a load that hangs on the box's software GPU: once more in a fresh browser
  }
  const t0 = Date.now();
  const r = js(`(async () => { ${s.do || ''}; ${COLLECT} })()`);
  const dir = path.join(OUT, s.label);
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, 'map.jpg'), Buffer.from(r.jpg.split(',')[1], 'base64'));
  fs.writeFileSync(path.join(dir, 'map-debug.jpg'), Buffer.from(r.jpgDebug.split(',')[1], 'base64'));
  fs.writeFileSync(path.join(dir, 'why.txt'), r.why.join('\n') + '\n');
  fs.writeFileSync(path.join(dir, 'inv.json'), JSON.stringify(r.inv, null, 1));
  fs.writeFileSync(path.join(dir, 'trace.json'), JSON.stringify(r.trace, null, 1));
  fs.writeFileSync(path.join(dir, 'state.json'), JSON.stringify({ ...r.state, cost: r.cost, invs: r.invs, bench: r.bench, tip: r.tip, log: r.log, ms: Date.now() - t0 }, null, 1));
  const by = Object.fromEntries(r.inv.map((x) => [x.rule, x]));
  const cell = (rule, f) => { const x = by[rule]; if (!x) return '-'; const t = f ? f(x.detail) : ''; return (x.pass === true ? 'ok' : x.pass === false ? 'WARN' : 'n/a') + (t ? ' ' + t : ''); };
  const w = r.inv.filter((x) => x.pass === false).length; warns += w;
  rows.push([s.label, (r.state.focus === '|' ? 'none' : r.state.focus) + ' ' + r.state.n,
    cell('tag on the main piece, in view', (d) => (d.match(/piece (\d+|0) of (\d+)/) || ['', ''])[0].replace('piece ', 'p').replace(' of ', '/')),
    cell('80% inside the outline', (d) => (d.match(/\((\d+)%\)/) || ['', ''])[1] ? d.match(/\((\d+)%\)/)[1] + '%' : ''),
    cell('drawn = counted (in view)'), cell('what word among its works'), cell('no layer from an earlier focus'), cell('hover card clear of the tag'), cell('panel = tag = bar'),
    cell('word click opened its own', (d) => (d.match(/^“[^”]+” (spot|place)/) || ['', ''])[1]), cell('titles in place', (d) => (d.match(/^(\d+) of (\d+)/) || [''])[0].replace(' of ', '/')), cell('zoom titles clear', (d) => (d.match(/^(\d+) titles/) || ['', ''])[1]), String(w)]);
}
const head = ['step', 'focus n', 'tag', 'inside', 'drawn=cnt', 'word', 'stale', 'hover', 'panel=tag', 'click', 'titles', 'zoom titles', 'warns'];
const width = head.map((h, k) => Math.max(h.length, ...rows.map((r) => String(r[k]).length)));
const line = (r) => r.map((c, k) => String(c).padEnd(width[k])).join('  ');
const table = [line(head), line(width.map((n) => '-'.repeat(n))), ...rows.map(line)].join('\n');
const bench = JSON.parse(fs.readFileSync(path.join(OUT, rows[0][0], 'state.json'), 'utf8')).bench;
const summary = table + `\n\n${rows.length} states, ${warns} warns. Trace cost per frame: ${(bench.steadyMs * 1000).toFixed(1)} us steady, ${(bench.changedMs * 1000).toFixed(1)} us when the scene changes (frame ${bench.frameMs.toFixed(1)} ms). Saved in ${OUT}`;
fs.writeFileSync(path.join(OUT, 'summary.txt'), summary + '\n');
console.log(summary);
try { ab('close'); } catch (e) { /* gone */ }   // the box keeps at most 3 browsers
process.exit(warns ? 1 : 0);
