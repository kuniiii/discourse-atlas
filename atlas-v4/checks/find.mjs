// Find yourself (advisor/INTENT-AND-PLAN.md 3.10): 30 random titles per source, the first three words typed into the
// find bar (atlasApi.find, the list a visitor sees); the right work must be in the first 3 rows for 95% or more.
//   node atlas-v4/checks/find.mjs [--url BASE] [--seed N]   ->  checks/find.json, exit 1 under 95%
// Also: a venue and year ("CHI 2026") lists that venue's papers; Enter on a work flies to it, pins its card and puts it
// in the address.
import fs from 'node:fs';
import { execFileSync } from 'node:child_process';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const BASE = arg('--url', process.env.ATLAS_URL || 'http://localhost:8000/'), SEED = +arg('--seed', '20261205'), S = (process.env.ATLAS_SESSION || 'v4') + '-find';
const ab = (...a) => execFileSync('agent-browser', ['--session', S, ...a], { encoding: 'utf8', maxBuffer: 64 << 20, timeout: 180000 });
const js = (code) => { const j = JSON.parse(execFileSync('agent-browser', ['--session', S, '--json', 'eval', '--stdin'], { input: code, encoding: 'utf8', maxBuffer: 64 << 20, timeout: 180000 })); if (j.success === false) throw new Error(j.error); const r = j.data && 'result' in j.data ? j.data.result : j.data; return typeof r === 'string' ? JSON.parse(r) : r; };
try { ab('close'); } catch (e) { /* none */ }
execFileSync('sleep', ['2']);
for (let k = 0; ; k++) { try { ab('open', 'about:blank'); break; } catch (e) { if (k > 4) throw e; execFileSync('sleep', ['3']); } }
ab('set', 'viewport', '1280', '800');
ab('open', BASE + 'index.test.html?find=' + Date.now() + '#in=0');
const r = js(`(async () => { for (let k = 0; k < 400 && !window.atlasReady; k++) await new Promise((res) => setTimeout(res, 50));
  const A = atlasApi, M = A.model, D = A.data, SRC = ['talk', 'venue paper', 'arXiv preprint', 'Hacker News story', 'YC company', 'podcast episode'];
  let s = ${SEED}; const rnd = () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; };
  const per = {}, misses = [];
  for (let src = 0; src < 6; src++) {
    const pool = []; for (let i = 0; i < M.N; i++) if (!M.TW[i] && M.STR[i] === src && (D.items.t[i] || '').trim()) pool.push(i);
    const pickN = Math.min(30, pool.length), got = [];
    for (let k = 0; k < pickN; k++) { const j = Math.floor(rnd() * pool.length); got.push(pool.splice(j, 1)[0]); }
    let hit = 0;
    for (const i of got) {
      const q = D.items.t[i].trim().split(/\\s+/).slice(0, 3).join(' '), rows = A.find(q), at = rows.findIndex((x) => x.id === M.ID[i]);
      if (at >= 0 && at < 3) hit++; else misses.push({ src: SRC[src], q, title: D.items.t[i].slice(0, 90), at, first: rows.slice(0, 3).map((x) => x.kind + ': ' + String(x.label).slice(0, 50)) });
    }
    per[SRC[src]] = [hit, got.length];
  }
  const venue = A.find('CHI 2026'), vWorks = venue.filter((x) => x.kind === 'Work' && x.id);
  const vOk = vWorks.length === 8 && vWorks.every((x) => D.items.s[A.indexOf(x.id)] === D.sources.indexOf('CHI') && M.MO[A.indexOf(x.id)] >= 12) && venue.some((x) => /more works match/.test(x.label));
  // Enter on a work: it flies there and pins it; the address holds it
  const t = D.items.t[A.indexOf('H11011')]; const f = document.getElementById('find'); f.value = t; f.dispatchEvent(new Event('input')); f.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
  await new Promise((res) => setTimeout(res, 700));
  const enter = { picked: atlasState().picked === A.indexOf('H11011'), card: !!document.querySelector('#card a.item-title'), hash: /it=(H11011|hn(:|%3A)46886735)(&|$)/.test(location.hash) };
  return JSON.stringify({ per, misses, venue: { ok: vOk, rows: venue.slice(0, 10).map((x) => x.kind + ': ' + String(x.label).slice(0, 50)) }, enter }); })()`);
try { ab('close'); } catch (e) { /* gone */ }
const tot = Object.values(r.per).reduce((a, [h, n]) => [a[0] + h, a[1] + n], [0, 0]), share = tot[0] / tot[1];
console.log('first three words of a title: the work in the first 3 rows for ' + tot[0] + ' of ' + tot[1] + ' (' + (100 * share).toFixed(1) + '%)');
for (const [k, [h, n]] of Object.entries(r.per)) console.log('  ' + k + ': ' + h + ' of ' + n);
for (const m of r.misses.slice(0, 12)) console.log('  miss [' + m.src + '] "' + m.q + '" -> row ' + m.at + ' | ' + m.first.join(' | '));
console.log((r.venue.ok ? 'pass' : 'FAIL') + ' CHI 2026 lists 8 CHI 2026 papers and a row for the rest: ' + r.venue.rows.slice(0, 3).join(' | '));
console.log((r.enter.picked && r.enter.card && r.enter.hash ? 'pass' : 'FAIL') + ' Enter on a work pins its card and puts it in the address ' + JSON.stringify(r.enter));
fs.writeFileSync(new URL('./find.json', import.meta.url), JSON.stringify({ at: new Date().toISOString(), seed: SEED, share, ...r }, null, 1));
process.exit(share >= 0.95 && r.venue.ok && r.enter.picked && r.enter.card && r.enter.hash ? 0 : 1);
