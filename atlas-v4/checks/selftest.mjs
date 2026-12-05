// Runs window.atlasSelfTest() in a fresh agent-browser session at 1280 x 800 (the box's Chrome, WebGL on SwiftShader),
// polls its progress, writes checks/selftest.json and prints the failures. It opens index.test.html (build.py writes it).
//   node atlas-v4/checks/selftest.mjs [--url BASE]   (BASE: the atlas-v4 folder served over http; ATLAS_URL works too;
//   default http://localhost:8000/, as `python3 -m http.server` in atlas-v4 serves it)
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const S = process.env.ATLAS_SESSION || 'v4-selftest', BASE = arg('--url', process.env.ATLAS_URL || 'http://localhost:8000/');
const ab = (...a) => execFileSync('agent-browser', ['--session', S, ...a], { encoding: 'utf8', maxBuffer: 64 << 20, timeout: 120000 });
const js = (code) => { const j = JSON.parse(execFileSync('agent-browser', ['--session', S, '--json', 'eval', '--stdin'], { input: code, encoding: 'utf8', maxBuffer: 64 << 20, timeout: 120000 })); if (j.success === false) throw new Error(j.error); const r = j.data && 'result' in j.data ? j.data.result : j.data; return typeof r === 'string' ? JSON.parse(r) : r; };
try { ab('close'); } catch (e) { /* none */ }
execFileSync('sleep', ['2']);
for (let k = 0; ; k++) { try { ab('open', 'about:blank'); break; } catch (e) { if (k > 4) throw e; execFileSync('sleep', ['2']); } } ab('set', 'viewport', '1280', '800');
ab('open', BASE + 'index.test.html?st=' + Date.now() + '#in=0');
js(`(async () => { for (let k = 0; k < 200 && !window.atlasReady; k++) await new Promise((r) => setTimeout(r, 100)); window.__st = null; window.__err = null; atlasSelfTest().then((r) => { window.__st = r; }, (e) => { window.__err = String(e && e.stack || e); }); return true; })()`);
const t0 = Date.now();
let res = null, broke = '';   // broke: why the run did not finish
for (;;) {
  execFileSync('sleep', ['3']);
  const p = js(`JSON.stringify({ n: (window.atlasSelfTestSteps || []).length, done: !!window.__st, err: window.__err })`);
  if (p.err) { console.log('ERROR', p.err); broke = 'the self test threw: ' + p.err; break; }
  if (p.done) { res = js(`JSON.stringify(window.__st)`); break; }
  if (Date.now() - t0 > 400000) { console.log('timeout at step', p.n, JSON.stringify(js(`JSON.stringify((window.atlasSelfTestSteps||[]).slice(-2))`))); broke = 'timeout at step ' + p.n; break; }
}
/* a run that broke writes its own red result, so an older green file never stands in for it */
if (!res) fs.writeFileSync(new URL('./selftest.json', import.meta.url), JSON.stringify({ passed: 0, steps: [], failed: [{ name: 'the run did not finish', detail: broke }] }, null, 1));
if (res) {
  fs.writeFileSync(new URL('./selftest.json', import.meta.url), JSON.stringify(res, null, 1));
  console.log(`self test: ${res.passed} of ${res.steps.length} pass in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
  for (const f of res.failed) console.log("FAIL", f.name, String(JSON.stringify(f.detail)).slice(0, 300));
}
let pageErrors = '';
try { pageErrors = ab('errors').trim(); if (/no errors/i.test(pageErrors)) pageErrors = ''; if (pageErrors) console.log('page errors:', pageErrors.slice(0, 1500)); } catch (e) { /* */ }

try { ab('close'); } catch (e) { /* gone */ }
process.exit(res && !res.failed.length && !pageErrors ? 0 : 1);
