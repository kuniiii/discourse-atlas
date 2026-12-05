// A contact sheet of 12 share images beside the live map on the same place, to see that a card shows what the page
// shows: the live view is read from the map's own canvas (atlasDo.jpg, the self test's GPU read), never a screenshot.
//   node scripts/launch/og_sheet.mjs --url BASE --og public-pages/og --out FILE.png [--places home,c:11,...]
// BASE serves atlas-v4/ (index.test.html). Needs the agent-browser CLI on the PATH. Composes the sheet with Pillow
// (scripts/launch/og_sheet.py), run by $PYTHON, else this repo's .venv/bin/python, else python3.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url)), VENV = path.join(HERE, '..', '..', '.venv', 'bin', 'python');
const PYTHON = process.env.PYTHON || (fs.existsSync(VENV) ? VENV : 'python3');
const args = process.argv.slice(2), opt = (k, d) => (args.includes(k) ? args[args.indexOf(k) + 1] : d);
const BASE = opt('--url', 'http://localhost:8000/'), OG = path.resolve(opt('--og', 'public-pages/og')), OUT = path.resolve(opt('--out', 'og-sheet.png'));
const PLACES = opt('--places', 'home,c:11,r:0,c:2,c:15,c:61,c:45,c:43,c:22,c:47,c:54,r:5').split(',');
const S = (process.env.ATLAS_SESSION || 'v4') + '-og';
const ab = (...a) => execFileSync('agent-browser', ['--session', S, ...a], { encoding: 'utf8', maxBuffer: 256 << 20, timeout: 180000 });
const js = (code) => { const j = JSON.parse(execFileSync('agent-browser', ['--session', S, '--json', 'eval', '--stdin'], { input: code, encoding: 'utf8', maxBuffer: 256 << 20, timeout: 180000 })); if (j.success === false) throw new Error(j.error); const r = j.data && 'result' in j.data ? j.data.result : j.data; return typeof r === 'string' ? JSON.parse(r) : r; };
try { ab('close'); } catch (e) { /* none */ }
execFileSync('sleep', ['2']);
for (let k = 0; ; k++) { try { ab('open', 'about:blank'); break; } catch (e) { if (k > 4) throw e; execFileSync('sleep', ['3']); } }
ab('set', 'viewport', '1280', '800');
ab('open', BASE + 'index.test.html?sheet=' + Date.now() + '#in=0&pn=0');
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'ogsheet-'));
const index = JSON.parse(fs.readFileSync(path.join(OG, 'index.json'), 'utf8')), rows = [];
for (const key of PLACES) {
  const r = js(`(async () => { for (let k = 0; k < 400 && !window.atlasReady; k++) await new Promise((res) => setTimeout(res, 50));
    const key = ${JSON.stringify(key)};
    if (key === 'home') { atlasApi.setFocus('|'); atlasViewAt(1); } else atlasApi.openPlace(key[0], +key.slice(2));
    await new Promise((res) => setTimeout(res, 900));
    return JSON.stringify({ name: key === 'home' ? 'The whole map' : atlasApi.focus().title, jpg: atlasDo.jpg(0.85) }); })()`);
  const live = path.join(tmp, key.replace(':', '') + '.jpg');
  fs.writeFileSync(live, Buffer.from(r.jpg.split(',')[1], 'base64'));
  rows.push({ key, name: r.name, og: path.join(OG, index[key]), live });
}
try { ab('close'); } catch (e) { /* gone */ }
fs.writeFileSync(path.join(tmp, 'rows.json'), JSON.stringify(rows));
execFileSync(PYTHON, [path.join(HERE, 'og_sheet.py'), path.join(tmp, 'rows.json'), OUT], { stdio: 'inherit' });
