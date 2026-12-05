// A small driver for agent-browser on the box: open v4 at 1280 x 800 (or W x H), wait for it, run JS, print the result
// and the page's errors.   node atlas-v4/checks/ab.mjs [--url BASE] [--session S] [--hash H] [--fresh] [--size 1280x800] [--no-open] < code.js
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const S = arg('--session', 'v4'), HASH = arg('--hash', '#in=0'), [W, H] = arg('--size', '1280x800').split('x');
const BASE = arg('--url', process.env.ATLAS_URL || 'http://localhost:8000/') + 'index.test.html';
const ab = (...a) => execFileSync('agent-browser', ['--session', S, ...a], { encoding: 'utf8', maxBuffer: 64 << 20, timeout: 300000 });
export function js(code) {
  const out = execFileSync('agent-browser', ['--session', S, '--json', 'eval', '--stdin'], { input: code, encoding: 'utf8', maxBuffer: 64 << 20, timeout: 300000 });
  const j = JSON.parse(out);
  if (j.success === false) throw new Error(j.error || out.slice(0, 300));
  const r = j.data && 'result' in j.data ? j.data.result : j.data;
  return typeof r === 'string' ? (() => { try { return JSON.parse(r); } catch (e) { return r; } })() : r;
}
if (argv.includes('--fresh')) { try { ab('close'); } catch (e) { /* none */ } }
if (!argv.includes('--no-open')) {
  try { ab('set', 'viewport', W, H); } catch (e) { ab('open', 'about:blank'); ab('set', 'viewport', W, H); }
  ab('open', BASE + '?t=' + Date.now() + HASH);
  js(`(async () => { window.__errs = window.__errs || []; for (let k = 0; k < 150 && !window.atlasReady; k++) await new Promise((r) => setTimeout(r, 100)); return !!window.atlasReady; })()`);
}
const code = fs.readFileSync(0, 'utf8');
if (code.trim()) { const r = js(code); console.log(typeof r === 'string' ? r : JSON.stringify(r, null, 1)); }
try { const e = ab('errors'); if (e.trim() && !/no errors/i.test(e)) console.log('ERRORS:\n' + e.slice(0, 3000)); } catch (e) { console.log('errors cmd failed: ' + e.message.slice(0, 200)); }
