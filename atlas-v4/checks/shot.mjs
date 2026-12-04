// Canvas pictures from the box's Chrome (GPU readback, no screenshot budget): node shot.mjs OUT.jpg [--hash H] [--do JS]
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
const argv = process.argv.slice(2), arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const out = argv[0], code = `(async () => { ${arg('--do', '')}; await new Promise((r) => setTimeout(r, 500)); return atlasDo.jpg(0.85); })()`;
const r = execFileSync('node', [new URL('./ab.mjs', import.meta.url).pathname, '--hash', arg('--hash', '#in=0'), ...(argv.includes('--no-open') ? ['--no-open'] : [])], { input: code, encoding: 'utf8', maxBuffer: 64 << 20 });
const m = r.match(/data:image\/jpeg;base64,([A-Za-z0-9+/=]+)/);
if (!m) { console.log(r.slice(0, 2000)); process.exit(1); }
fs.writeFileSync(out, Buffer.from(m[1], 'base64'));
console.log('wrote', out, r.replace(/"data:[^"]+"/, '').slice(0, 800));
