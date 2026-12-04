// DOM check for one board (run with agent-browser eval). Reports horizontal overflow, text elements that overlap,
// text under 11 px, images that failed, the contrast of every text run against its painted background, the page
// height and the visible text (for the numbers check).
(() => {
  const parse = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const lin = (x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); };
  const L = (c) => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
  const over = (top, bot) => ({ r: top.r * top.a + bot.r * (1 - top.a), g: top.g * top.a + bot.g * (1 - top.a), b: top.b * top.a + bot.b * (1 - top.a), a: 1 });
  function bgOf(el) {
    const stack = [];
    for (let e = el; e; e = e.parentElement) {
      const c = parse(getComputedStyle(e).backgroundColor);
      if (c && c.a > 0) { stack.push(c); if (c.a >= 1) break; }
    }
    let base = { r: 255, g: 255, b: 255, a: 1 };
    for (let i = stack.length - 1; i >= 0; i--) base = over(stack[i], base);
    return base;
  }
  const out = { url: location.pathname, vw: innerWidth };
  out.scrollWidth = document.documentElement.scrollWidth;
  out.overflowX = document.documentElement.scrollWidth > innerWidth + 1;
  out.height = Math.ceil(document.documentElement.scrollHeight);
  // text runs: one per text node, with its line boxes
  const runs = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, { acceptNode: (n) => n.textContent.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT });
  let n;
  while ((n = walker.nextNode())) {
    const el = n.parentElement;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none') continue;
    const rg = document.createRange(); rg.selectNodeContents(n);
    const rects = [...rg.getClientRects()].filter((r) => r.width > 0.5 && r.height > 0.5);
    if (!rects.length) continue;
    runs.push({ el, text: n.textContent.trim().slice(0, 60), rects, size: parseFloat(cs.fontSize), color: parse(cs.color), weight: cs.fontWeight });
  }
  // inputs: placeholder and value are text a visitor reads
  for (const inp of document.querySelectorAll('input')) {
    const cs = getComputedStyle(inp);
    const r = inp.getBoundingClientRect();
    runs.push({ el: inp, text: (inp.value || inp.placeholder || '').slice(0, 60), rects: [r], size: parseFloat(cs.fontSize), color: parse(cs.color), weight: cs.fontWeight, input: true });
  }
  out.textRuns = runs.length;
  out.small = runs.filter((r) => r.size < 11).map((r) => `${r.size}px "${r.text}"`);
  // overlaps between text runs of different elements (not ancestor and descendant)
  const ov = [];
  for (let i = 0; i < runs.length; i++) for (let j = i + 1; j < runs.length; j++) {
    const a = runs[i], b = runs[j];
    if (a.el === b.el || a.el.contains(b.el) || b.el.contains(a.el)) continue;
    let hit = false;
    for (const p of a.rects) { for (const q of b.rects) {
      const w = Math.min(p.right, q.right) - Math.max(p.left, q.left), h = Math.min(p.bottom, q.bottom) - Math.max(p.top, q.top);
      if (w > 1 && h > 1) { hit = true; break; } } if (hit) break; }
    if (hit) ov.push(`"${a.text}" x "${b.text}"`);
  }
  out.overlaps = ov;
  // contrast
  const low = []; let minC = 99;
  for (const r of runs) {
    if (!r.color) continue;
    const bg = bgOf(r.el);
    const fg = r.color.a < 1 ? over(r.color, bg) : r.color;
    const l1 = L(fg), l2 = L(bg);
    const c = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    minC = Math.min(minC, c);
    if (c < 4.5) low.push(`${c.toFixed(2)} "${r.text}"`);
  }
  out.minContrast = +minC.toFixed(2);
  out.lowContrast = low;
  // images
  const imgs = [...document.images];
  out.images = imgs.length;
  out.brokenImages = imgs.filter((i) => !(i.complete && i.naturalWidth > 0)).map((i) => i.getAttribute('src'));
  out.imgNoAlt = imgs.filter((i) => !i.getAttribute('alt')).length;
  // controls without names
  out.unnamed = [...document.querySelectorAll('button,a,input,select')].filter((e) => !(e.textContent.trim() || e.getAttribute('aria-label') || (e.labels && e.labels.length) || e.getAttribute('placeholder'))).length;
  out.text = document.body.innerText;
  return JSON.stringify(out);
})()
