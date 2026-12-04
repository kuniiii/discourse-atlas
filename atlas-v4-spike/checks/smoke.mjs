// Open the spike (and v3) on the Mac's Chrome, print errors and state. node atlas-v4-spike/checks/smoke.mjs --cdp PORT [--hash H]
import { connect, openTab, sleep } from './cdp.mjs';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const B = await connect(arg('--cdp', '9343'));
const SHELF = 'https://private-shelf.invalid/pages/';
const hash = arg('--hash', '');
const errors = [];
const P = await openTab(B, SHELF + 'canon-atlas-v4-spike/?t=' + Date.now() + hash, { ready: 'window.spikeReady', errors });
await sleep(800);
console.log('ready', P.ok, 'errors', errors);
if (P.ok) console.log(JSON.stringify(await P.ev('spike.state()')));
const extra = arg('--eval', '');
if (extra) console.log(JSON.stringify(await P.ev(extra)));
await P.close();
B.close();
process.exit(0);
