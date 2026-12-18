/* ui.js: DOM helpers. Every string from the data goes in through textContent, never innerHTML.
   Exports: $, E, S, fmt, tip, showErrorNote, errArmed, ON_MAC. */
const $ = (id) => document.getElementById(id);
const ON_MAC = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);   // the same test as the find bar's key hint (main.js): Cmd on a Mac, Ctrl elsewhere
function E(tag, attrs, ...kids) {
  const n = document.createElement(tag);
  if (attrs) for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'class') n.className = v;
    else if (k === 'text') n.textContent = v;
    else if (k === 'style' && typeof v === 'object') { for (const [p, x] of Object.entries(v)) if (x != null) { if (p.startsWith('--')) n.style.setProperty(p, x); else n.style[p] = x; } }
    else if (k.startsWith('on') && typeof v === 'function') n.addEventListener(k.slice(2), v);
    else if (k === 'dataset') Object.assign(n.dataset, v);
    else n.setAttribute(k, v === true ? '' : v);
  }
  for (const k of kids.flat(3)) if (k != null && k !== false) n.append(k.nodeType ? k : document.createTextNode(String(k)));
  return n;
}
function S(tag, attrs) {
  const n = document.createElementNS('http://www.w3.org/2000/svg', tag);
  if (attrs) for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k === 'dataset') { for (const [dk, dv] of Object.entries(v)) n.dataset[dk] = dv; }
    else if (k === 'text') n.textContent = v;
    else n.setAttribute(k, v);
  }
  return n;
}
const fmt = {
  int: (n) => (n == null ? '' : Math.round(n).toLocaleString('en-US')),
  k: (n) => (n == null ? '' : n >= 1e6 ? (n / 1e6).toFixed(n >= 1e7 ? 0 : 1).replace(/\.0$/, '') + 'M' : n >= 1e3 ? (n / 1e3).toFixed(n >= 1e4 ? 0 : 1).replace(/\.0$/, '') + 'k' : String(n)),
  one: (x) => (Math.round(x * 10) / 10).toLocaleString('en-US', { maximumFractionDigits: 1 }),
  pct: (x) => { if (!(x > 0)) return '0%'; if (x < 0.005) return 'under 0.5%'; const p = 100 * x; return (p >= 10 ? p.toFixed(0) : p.toFixed(1)).replace(/\.0$/, '') + '%'; },
  pc: (x) => Math.round(100 * x) + '%',
  day: (s) => { if (!s) return ''; const [y, m, d] = s.split('-'); const M = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+m - 1]; return d ? `${+d} ${M} ${y}` : `${M} ${y}`; },
};
/* an error after the map is up: one fixed note with Reload and Copy details (the error and the last trace lines);
   later errors do not stack. Nothing is sent anywhere. */
let errShown = false, errArmed = false;
function showErrorNote(err) {
  if (errShown || !errArmed) return;
  errShown = true;
  const detail = () => String(err && (err.stack || err.message) || err) + '\n\n' + (window.atlasTrace ? window.atlasTrace.text(40) : '');
  const copy = E('button', { class: 'btn', type: 'button', text: 'Copy details' });
  copy.addEventListener('click', () => { const done = () => { copy.textContent = 'Copied'; }; try { navigator.clipboard.writeText(detail()).then(done, done); } catch (e) { done(); } });
  document.body.append(E('div', { class: 'errnote', role: 'alert' }, E('span', { text: 'The map hit an error. Reload the page.' }),
    E('button', { class: 'btn', type: 'button', text: 'Reload', onclick: () => location.reload() }), copy));
}
window.addEventListener('error', (e) => { if (e.error) showErrorNote(e.error); });   // a cross-origin "Script error." has no error object
window.addEventListener('unhandledrejection', (e) => showErrorNote(e.reason));
const tip = (() => {
  let node = null;
  return {
    el: () => node,
    show(content, x, y) {
      if (!node) { node = E('div', { class: 'tip', role: 'tooltip' }); document.body.append(node); }
      node.replaceChildren(...[].concat(content).flat().filter((c) => c != null && c !== false).map((c) => (c.nodeType ? c : document.createTextNode(String(c)))));
      node.hidden = false;
      const r = node.getBoundingClientRect(), pad = 14;
      let left = x + pad, top = y + pad;
      if (left + r.width > innerWidth - 8) left = x - r.width - pad;
      if (top + r.height > innerHeight - 8) top = y - r.height - pad;
      node.style.left = Math.max(8, left) + 'px'; node.style.top = Math.max(8, top) + 'px';
    },
    hide() { if (node) node.hidden = true; },
    shown: () => !!(node && !node.hidden),
  };
})();
