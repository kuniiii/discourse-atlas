// Where the browser checks open the atlas page.
//   --url URL           a page served elsewhere (for example the deployed site)
//   ATLAS_BASE_URL      the same, from the environment
//   otherwise           a small static server on atlas-v3/ at http://127.0.0.1:PORT/ (PORT from --port or ATLAS_PORT,
//                       default 8765; Node's own http module, no dependency). It runs as a child process, because the
//                       checks block their own event loop while they wait for the browser. When the port serves this
//                       atlas already (another check's server) it is reused; a port taken by another program is skipped.
//   node atlas-v3/checks/base.mjs --serve [PORT]   the server alone, for a manual look
import { spawn } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const self = fileURLToPath(import.meta.url);
const root = path.resolve(path.dirname(self), '..');   // atlas-v3/
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.txt': 'text/plain' };

export function argOf(argv, k, d) { const i = argv.indexOf(k); return i > 0 ? argv[i + 1] : d; }

function serve(port) {
  http.createServer((req, res) => {
    let p = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    if (p.endsWith('/')) p += 'index.html';
    const file = path.resolve(root, '.' + p);
    if (!file.startsWith(root + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) { res.writeHead(404); res.end('not found'); return; }
    res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
    fs.createReadStream(file).pipe(res);
  }).listen(port, '127.0.0.1', () => console.log(`serving ${root} at http://127.0.0.1:${port}/`));
}

async function answers(url) {   // 'atlas': our server; 'other': the port is taken by something else; '': free
  try {
    const r = await fetch(url + 'checks/base.mjs', { method: 'HEAD' });
    return r.ok ? 'atlas' : 'other';
  } catch (e) { return ''; }
}

export async function pageBase(argv = process.argv, flag = '--url') {
  const given = argOf(argv, flag, '') || process.env.ATLAS_BASE_URL || '';
  if (given) return { base: given.endsWith('/') ? given : given + '/', close: () => {} };
  let port = +(argOf(argv, '--port', '') || process.env.ATLAS_PORT || 8765);
  for (let k = 0; k < 20; k++, port++) {   // a port taken by another program is skipped
    const base = `http://127.0.0.1:${port}/`, now = await answers(base);
    if (now === 'atlas') return { base, close: () => {} };
    if (now === 'other') continue;
    const child = spawn(process.execPath, [self, '--serve', String(port)], { stdio: 'ignore' });
    const close = () => { try { child.kill(); } catch (e) { /* gone */ } };
    process.on('exit', close);
    for (let t = 0; t < 50 && (await answers(base)) !== 'atlas'; t++) await new Promise((r) => setTimeout(r, 100));
    return { base, close };
  }
  throw new Error('no free port for the atlas page server; pass --url or --port');
}

if (process.argv[1] === self && process.argv.includes('--serve')) serve(+(argOf(process.argv, '--serve', '') || 8765) || 8765);
