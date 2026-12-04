/* AI canon atlas: small shared helpers for all nine proposals. No dependencies.
   Every string from the data goes in through textContent (Atlas.el), never innerHTML. */
(function () {
  const LENS = {
    'industry-talk': { key: 'talk', name: 'Talks', long: 'AI Engineer talks' },
    'research': { key: 'research', name: 'Research', long: 'HCI research papers' },
    'industry-news': { key: 'news', name: 'News', long: 'News, last 90 days' },
  };
  const ALIAS = { talk: 'talk', talks: 'talk', research: 'research', papers: 'research', news: 'news', yc: 'yc', podcasts: 'pod', podcast: 'pod', pod: 'pod' };
  const lensKey = (l) => (LENS[l] ? LENS[l].key : (ALIAS[l] || 'other'));
  const lensName = (l) => ({ talk: 'Talks', research: 'Research', news: 'News', yc: 'YC companies', pod: 'Podcasts' })[lensKey(l)] || l;

  function el(tag, attrs, ...kids) {
    const n = document.createElement(tag);
    if (attrs) for (const [k, v] of Object.entries(attrs)) {
      if (v == null || v === false) continue;
      if (k === 'class') n.className = v;
      else if (k === 'text') n.textContent = v;
      else if (k === 'style' && typeof v === 'object') setStyle(n, v);
      else if (k.startsWith('on') && typeof v === 'function') n.addEventListener(k.slice(2), v);
      else if (k === 'dataset') Object.assign(n.dataset, v);
      else n.setAttribute(k, v === true ? '' : v);
    }
    for (const k of kids.flat()) if (k != null && k !== false) n.append(k.nodeType ? k : document.createTextNode(String(k)));
    return n;
  }
  /* style objects: custom properties ('--x') need setProperty, the rest can be assigned */
  function setStyle(n, v) {
    for (const [p, val] of Object.entries(v)) {
      if (val == null) continue;
      if (p.startsWith('--')) n.style.setProperty(p, val); else n.style[p] = val;
    }
  }
  const svg = (tag, attrs) => {
    const n = document.createElementNS('http://www.w3.org/2000/svg', tag);
    if (attrs) for (const [k, v] of Object.entries(attrs)) {
      if (v == null || v === false) continue;
      if (k === 'dataset' && typeof v === 'object') { for (const [dk, dv] of Object.entries(v)) n.dataset[dk] = dv; }
      else if (k === 'style' && typeof v === 'object') setStyle(n, v);
      else if (k === 'text') n.textContent = v;
      else if (k === 'class') n.setAttribute('class', v);
      else n.setAttribute(k, v);
    }
    return n;
  };

  const fmt = {
    int: (n) => (n == null ? '' : Math.round(n).toLocaleString('en-US')),
    k: (n) => (n == null ? '' : n >= 1e6 ? (n / 1e6).toFixed(n >= 1e7 ? 0 : 1).replace(/\.0$/, '') + 'M'
      : n >= 1e3 ? (n / 1e3).toFixed(n >= 1e4 ? 0 : 1).replace(/\.0$/, '') + 'k' : String(n)),
    pct: (x, d = 0) => (x == null ? '' : (x * 100).toFixed(d) + '%'),
    month: (s) => { if (!s) return ''; const [y, m, d] = s.split('-');
      const M = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+m - 1];
      return d ? `${+d} ${M} ${y}` : `${M} ${y}`; },
  };

  /* signal: the popularity number each lens has, with its unit spelled out */
  function signal(it) {
    if (it.views != null) return fmt.k(it.views) + ' views';
    if (it.cites != null) return fmt.int(it.cites) + (it.cites === 1 ? ' citation' : ' citations');
    if (it.hn_points != null) return fmt.int(it.hn_points) + ' points';
    return '';
  }

  /* one item row: lens dot, title linked to the source, then id, source, date, signal */
  function itemRow(it, opts = {}) {
    const lk = lensKey(it.lens);
    const title = it.clean_title || it.title;
    return el('li', { class: 'item', dataset: { id: it.id } },
      el('span', { class: 'lens-dot', dataset: { lens: lk }, title: lensName(it.lens) }),
      el('a', { class: 'item-title', href: it.url, target: '_blank', rel: 'noopener', text: title }),
      el('div', { class: 'item-meta' },
        el('span', { class: 'mono', text: it.id }),
        el('span', { text: it.source_label || it.source_short || it.source || '' }),
        el('span', { text: fmt.month(it.date) }),
        signal(it) ? el('span', { text: signal(it) }) : null,
        opts.extra || null),
      opts.abstract ? el('p', { class: 'item-abstract', text: opts.abstract }) : null);
  }

  /* one tooltip per page */
  let tipNode = null;
  const tip = {
    show(content, x, y) {
      if (!tipNode) { tipNode = el('div', { class: 'atlas-tip', role: 'tooltip' }); document.body.append(tipNode); }
      tipNode.replaceChildren(...[].concat(content).flat().filter(c => c != null && c !== false)
        .map(c => (c.nodeType ? c : document.createTextNode(String(c)))));
      tipNode.hidden = false;
      const r = tipNode.getBoundingClientRect(), pad = 14;
      let left = x + pad, top = y + pad;
      if (left + r.width > innerWidth - 8) left = x - r.width - pad;
      if (top + r.height > innerHeight - 8) top = y - r.height - pad;
      tipNode.style.left = Math.max(8, left) + 'px'; tipNode.style.top = Math.max(8, top) + 'px';
    },
    hide() { if (tipNode) tipNode.hidden = true; },
  };

  /* theme-aware colour lookups for canvas drawing */
  const cssVar = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const lensColor = (l) => cssVar('--' + lensKey(l));

  /* Inside the Claude artifact frame a link without a target would load its page into the frame, and claude.ai refuses
     to be framed. So off the shelf, every outbound link opens in a new tab, whether written in HTML or built by script. */
  const onShelf = /\.ts\.net$|^127\.0\.0\.1$|^localhost$/.test(location.hostname);
  if (!onShelf) document.addEventListener('click', (e) => {
    const a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a || a.target || !/^https?:/i.test(a.getAttribute('href') || '')) return;
    a.target = '_blank'; a.rel = 'noopener';
  }, true);

  window.Atlas = { LENS, lensKey, lensName, el, svg, fmt, signal, itemRow, tip, cssVar, lensColor, onShelf };
})();
