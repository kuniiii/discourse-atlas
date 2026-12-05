// The network check of the public build (advisor brief public-build): open the built site cold in a real Chrome, wait
// for the map and 8 s of idle (the page's own 3 s idle loaders included), and write what it fetched to netcheck.json:
// every request by host, failures, bytes over the wire, and whether the content security policy blocks an inline script.
//   node scripts/launch/netcheck.mjs URL OUT.json [--session S] [--size 1280x800]
// Uses agent-browser (the box) or, with AB=laptop-browser, the Mac's Chrome. Never sends anything anywhere else.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';

const argv = process.argv.slice(2);
const arg = (k, d) => { const i = argv.indexOf(k); return i >= 0 ? argv[i + 1] : d; };
const [URL0, OUT] = argv;
if (!URL0 || !OUT) { console.error('usage: node netcheck.mjs URL OUT.json [--session S] [--size WxH]'); process.exit(2); }
const S = arg('--session', 'pubbuild'), [W, H] = arg('--size', '1280x800').split('x');
const AB = process.env.AB || 'agent-browser';
const ab = (...a) => execFileSync(AB, AB === 'agent-browser' ? ['--session', S, ...a] : a, { encoding: 'utf8', maxBuffer: 64 << 20, timeout: 120000 });
const run = (code) => {
  const j = JSON.parse(execFileSync(AB, [...(AB === 'agent-browser' ? ['--session', S] : []), '--json', 'eval', '--stdin'], { input: code, encoding: 'utf8', maxBuffer: 64 << 20, timeout: 120000 }));
  if (j.success === false) throw new Error(j.error);
  const r = j.data && 'result' in j.data ? j.data.result : j.data;
  return typeof r === 'string' ? JSON.parse(r) : r;
};

try { ab('set', 'viewport', W, H); } catch (e) { ab('open', 'about:blank'); ab('set', 'viewport', W, H); }
ab('network', 'requests', '--clear');
const url = URL0 + (URL0.includes('?') ? '&' : '?') + 't=' + Date.now();
const t0 = Date.now();
ab('open', url);
ab('wait', '--fn', 'window.atlasReady === true');
const readyMs = Date.now() - t0;
ab('wait', '8000');
const page = run(`(async () => {
  const v = [];
  document.addEventListener('securitypolicyviolation', (e) => v.push(e.violatedDirective));
  const s = document.createElement('script'); s.textContent = 'window.__inl = 1'; document.head.appendChild(s);
  await new Promise((r) => setTimeout(r, 300));
  const n = performance.getEntriesByType('navigation')[0];
  const res = performance.getEntriesByType('resource').map((e) => ({ name: e.name, wire: e.transferSize, body: e.encodedBodySize, raw: e.decodedBodySize }));
  return JSON.stringify({ csp_blocks_inline: !window.__inl, violations: v,
    doc: { wire: n.transferSize, body: n.encodedBodySize, raw: n.decodedBodySize }, res,
    fonts: [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family + ' ' + f.style) });
})()`);
const lines = ab('network', 'requests').split('\n').filter((l) => /\b(GET|POST|PUT|HEAD|OPTIONS)\b/.test(l));
const reqs = lines.map((l) => { const m = l.match(/\b(GET|POST|PUT|HEAD|OPTIONS) (\S+) \(([^)]*)\) (\d+|\S+)/); return m && { method: m[1], url: m[2], type: m[3], status: m[4] }; }).filter(Boolean);
const self = new URL(URL0).host;
const hosts = {};
for (const r of reqs) { const h = new URL(r.url).host; hosts[h] = (hosts[h] || 0) + 1; }
const out = {
  how: `Cold load of ${URL0} in Chrome (${AB}) at ${W} x ${H}, map ready, then 8 s idle. Requests from the browser's own log. ` +
       `Bytes over the wire from the page's resource timing; the review server's compression is not Cloudflare's.`,
  measured: new Date().toISOString(), ready_ms: readyMs, hosts,
  other_hosts: Object.keys(hosts).filter((h) => h !== self),
  failed: reqs.filter((r) => !/^2|^3/.test(r.status)).map((r) => `${r.status} ${r.url.replace(/^https?:\/\/[^/]+/, '')}`),
  wire_bytes: page.doc.wire + page.res.reduce((a, r) => a + r.wire, 0),
  raw_bytes: page.doc.raw + page.res.reduce((a, r) => a + r.raw, 0),
  csp_blocks_inline: page.csp_blocks_inline, violations: page.violations, fonts: page.fonts, requests: reqs,
};
out.notes = [
  `Map ready ${out.ready_ms} ms after open (includes the agent's own command overhead).`,
  `${out.wire_bytes.toLocaleString('en')} bytes over the wire, ${out.raw_bytes.toLocaleString('en')} unpacked.`,
  `Requests to other hosts: ${out.other_hosts.length ? out.other_hosts.join(', ') : 'none'}.`,
  `Failed: ${out.failed.length ? out.failed.join('; ') : 'none'}.`,
  `The content security policy ${out.csp_blocks_inline ? 'blocked' : 'did NOT block'} an injected inline script.`,
  `Fonts loaded: ${out.fonts.join(', ') || 'none'}.`,
];
fs.writeFileSync(OUT, JSON.stringify(out, null, 1));
console.log(out.notes.join('\n'));
