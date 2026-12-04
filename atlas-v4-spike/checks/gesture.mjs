// One zoom-in gesture, recorded by laptop-browser (agent-browser's video recording, on the Mac's Chrome), v3 and the
// spike, then six frames of each into one strip.
//   LAPTOP_BROWSER_NAME=v4spike node atlas-v4-spike/checks/gesture.mjs --cdp 9343
// The wheel steps go to the recorded tab through CDP, 16 ms apart, as a trackpad pinch (ctrl + wheel) sends them.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { connect, cdp, sleep } from './cdp.mjs';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const PORT = arg('--cdp', '9343'), here = path.dirname(new URL(import.meta.url).pathname), OUT = path.join(here, 'gesture');
fs.mkdirSync(OUT, { recursive: true });
const SHELF = 'https://private-shelf.invalid/pages/';
const JJ = 'j=%7B%22pal%22%3A%22mauve%22%2C%22r%22%3A0.85%2C%22emph%22%3A1%2C%22smooth%22%3A%22none%22%2C%22lean%22%3Atrue%2C%22lev%22%3A10%2C%22ld%22%3A0.45%2C%22rbox%22%3Atrue%7D';
const STEPS = +arg('--steps', 100), DY = +arg('--dy', -2), GAP = +arg('--gap', 16);
const PAGES = [
  ['v3', SHELF + 'canon-atlas-v3/?g=' + Date.now() + '#' + JJ + '&in=0&jig=0&pn=0'],
  ['spike', SHELF + 'canon-atlas-v4-spike/?g=' + Date.now() + '#' + JJ + '&sv=830,900,467'],
];
const lb = (...a) => execFileSync('laptop-browser', a, { encoding: 'utf8', env: { ...process.env, LAPTOP_BROWSER_NAME: 'v4spike' } });
const at = [+arg('--x', 1054), +arg('--y', 290)];   // the pointer: over Health, care and AI companions at the whole map
for (const [name, url] of PAGES) {
  lb('set', 'viewport', '1800', '1038', arg('--dpr', '1'));   // dpr 1: at dpr 2 the recorder's encoder falls behind
  lb('open', url);
  await sleep(4500);
  const file = path.join(OUT, name + '.webm');
  lb('record', 'start', file);
  await sleep(800);
  const list = await (await fetch('http://127.0.0.1:' + PORT + '/json/list')).json();
  const t = list.find((x) => x.type === 'page' && x.url.includes(name === 'v3' ? 'canon-atlas-v3' : 'canon-atlas-v4-spike'));
  const P = cdp(t.webSocketDebuggerUrl); await P.ready;
  await P.send('Input.dispatchMouseEvent', { type: 'mouseMoved', x: at[0], y: at[1], button: 'none', buttons: 0, pointerType: 'mouse' });
  await sleep(300);
  const t0 = Date.now();
  for (let i = 0; i < STEPS; i++) { await P.send('Input.dispatchMouseEvent', { type: 'mouseWheel', x: at[0], y: at[1], deltaX: 0, deltaY: DY, modifiers: 2, pointerType: 'mouse' }); await sleep(GAP); }
  const dur = Date.now() - t0;
  await sleep(1500);
  P.close();
  lb('record', 'stop');
  fs.writeFileSync(path.join(OUT, name + '.json'), JSON.stringify({ gestureMs: dur, startAfterMs: 1100 }));
  console.log(name, 'gesture', dur, 'ms', file);
}
process.exit(0);
