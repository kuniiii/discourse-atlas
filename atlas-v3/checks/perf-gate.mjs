// The gate every speed attempt must pass (4 Dec 2026).
//   node atlas-v3/checks/perf-gate.mjs [--look base] [--skip look,verify,self,recompute] [--url BASE | --port 8765]
// Runs, one after the other: the page's self test (fresh Chrome at 1280 x 800, polled), recompute.py, the
// verify loop (checks/verify.mjs --run perf-gate), and the look compare (perf-look.mjs --compare NAME).
// Prints one line per check and exits 1 when any fails.
import { execFileSync, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { pageBase } from './base.mjs';

const here = path.dirname(fileURLToPath(import.meta.url)), root = path.resolve(here, '..', '..');
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const LOOK = arg('--look', 'r16-stranded');   // base saved 5 Dec 2026 after 388 stranded works moved
const SKIP = arg('--skip', '').split(',');
const { base: URL, close: closeServer } = await pageBase();   // --url, ATLAS_BASE_URL, or atlas-v3/ on 127.0.0.1
const lines = [];
let bad = 0;

if (!SKIP.includes('self')) {
  const S = 'p-self', ab = (...a) => execFileSync('agent-browser', ['--session', S, ...a], { encoding: 'utf8', timeout: 120000 });
  const js = (c) => { const j = JSON.parse(execFileSync('agent-browser', ['--session', S, '--json', 'eval', '--stdin'], { input: c, encoding: 'utf8', timeout: 120000, maxBuffer: 64 << 20 })); const r = j.data && 'result' in j.data ? j.data.result : j.data; return typeof r === 'string' && r[0] === '{' ? JSON.parse(r) : r; };
  try { ab('close'); } catch (e) { /* none */ }
  for (let k = 0; ; k++) { execFileSync('sleep', ['1.5']); try { ab('open', 'about:blank'); break; } catch (e) { if (k > 4) throw e; } }
  ab('set', 'viewport', '1280', '800');
  ab('open', URL + '?gate=' + Date.now());
  js(`(async () => { for (let k = 0; k < 100 && !window.atlasSelfTest; k++) await new Promise((r) => setTimeout(r, 100)); window.__st = null; atlasSelfTest().then((r) => { window.__st = r; }); return 1; })()`);
  let r = null;
  for (let k = 0; k < 120 && !r; k++) { execFileSync('sleep', ['1']); r = js(`window.__st ? JSON.stringify({ passed: window.__st.passed, n: window.__st.steps.length, failed: window.__st.failed.map((f) => f.name + ' ' + JSON.stringify(f.detail || '').slice(0, 160)) }) : ''`) || null; }
  const errs = js(`JSON.stringify({ e: 0 })`);
  try { ab('close'); } catch (e) { /* closed */ }
  const ok = r && r.passed === r.n;
  if (!ok) bad++;
  lines.push(`self test: ${r ? r.passed + ' of ' + r.n : 'no answer'}${r && r.failed.length ? '\n  failed: ' + r.failed.join('\n  failed: ') : ''}`);
}
if (!SKIP.includes('recompute')) {
  const p = spawnSync(path.join(root, '.venv/bin/python'), [path.join(here, 'recompute.py')], { cwd: root, encoding: 'utf8' });
  const tail = (p.stdout + p.stderr).trim().split('\n').slice(-1)[0];
  if (p.status !== 0) bad++;
  lines.push('recompute: exit ' + p.status + ', ' + tail);
}
if (!SKIP.includes('verify')) {
  const p = spawnSync('node', [path.join(here, 'verify.mjs'), '--run', 'perf-gate', '--url', URL], { cwd: root, encoding: 'utf8', timeout: 300000 });
  const sum = fs.existsSync(path.join(here, 'runs', 'perf-gate', 'summary.txt')) ? fs.readFileSync(path.join(here, 'runs', 'perf-gate', 'summary.txt'), 'utf8').trim().split('\n').slice(-1)[0] : '';
  if (p.status !== 0) bad++;
  lines.push('verify loop: exit ' + p.status + ' ' + sum + (p.status !== 0 ? '\n  ' + ((p.stderr || '') + (p.error ? ' ' + p.error.message : '')).trim().split('\n').filter((l) => /Error|✗|timed out/.test(l)).slice(0, 3).join('\n  ') : ''));
}
if (!SKIP.includes('look')) {
  const p = spawnSync('node', [path.join(here, 'perf-look.mjs'), '--compare', LOOK, '--url', URL], { cwd: root, encoding: 'utf8', timeout: 300000 });
  lines.push('look against ' + LOOK + ':\n  ' + p.stdout.trim().split('\n').filter((l) => /over 8/.test(l)).join('\n  '));
}
console.log(lines.join('\n'));
closeServer();
process.exit(bad ? 1 : 0);
