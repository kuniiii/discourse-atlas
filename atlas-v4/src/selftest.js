/* selftest.js: the checks' hands and the self test, as v3's (same steps where the behaviour is the same, adapted where
   the renderer differs: pixels are read from the GPU; titles stay in place through a zoom; the lens is drawn on the 2D
   overlay). window.atlasSelfTest() drives the page the way a reader does and returns every step.
   Exports (window): atlasDo, atlasSelfTest, atlasStory, atlasState, atlasLabelCounts, atlasViewAt, atlasDrawn, atlasDot,
   atlasTraceBench. */
const frame2 = () => new Promise((res) => { let done = false; const f = () => { if (!done) { done = true; res(); } }; requestAnimationFrame(() => requestAnimationFrame(f)); setTimeout(f, 80); });
const wait = (ms) => new Promise((res) => setTimeout(res, ms));
const draw = () => drawNow(1e9);
const labelAt = (kind, text) => { const L = st.drawn.find((q) => q.kind === kind && (kind === 'r' ? REG[q.id].name : kind === 't' ? termText(q.id) : String(q.id)) === text); return L ? [L.box.x + L.box.w / 2, L.box.y + L.box.h / 2] : null; };
/* a dot in the open area, away from words, for the hover and click tests: the page's own data picks it */
function dotOnScreen() {
  const v = st.view, i0 = v.ins, cands = [];
  for (const i of ORDER) {
    const x = VX(v, M.X[i]), y = VY(v, M.Y[i]);
    if (x < i0.l + 60 || x > v.W - i0.r - 60 || y < i0.t + 40 || y > v.H - i0.b - 40) continue;
    if (st.drawn.some((L) => x >= L.box.x - 6 && x <= L.box.x + L.box.w + 6 && y >= L.box.y - 6 && y <= L.box.y + L.box.h + 6)) continue;
    cands.push([i, x, y]);
    if (cands.length > 400) break;
  }
  return cands.find(([i, x, y]) => { const h = hitAt(x + 1, y + 1); return h && h.kind === 'i' && h.id === i; }) || cands[0];
}
window.atlasDo = {
  regLook(o) { const r = regLook(o); draw(); return r; },   // the region names' setting, to compare others side by side
  /* a pan of 200 px each way at zoom 1 and 1.3 (as far as the map's margin lets it go): every region name drawn before
     and after moved by exactly the map's own move, ±0.5 px (they are fixed to the land, never slid to dodge) */
  async regPan() {
    const v0 = st.view, cases = [], bad = []; let compared = 0;
    for (const k of [1, 1.3]) for (const [dx, dy] of [[200, 0], [-200, 0], [0, 200], [0, -200]]) {
      const base = clampV({ ...homeView(v0.W, v0.H), k }), at = () => new Map(st.drawn.filter((L) => L.kind === 'r').map((L) => [L.id, [L.box.x + L.box.w / 2, L.box.y + L.box.h / 2]]));
      st.view = base; draw(); await frame2(); draw(); const A = at();
      const v1 = panPx(base, dx, dy); st.view = v1; draw(); await frame2(); draw(); const B = at();
      const ex = VX(v1, 0.5) - VX(base, 0.5), ey = VY(v1, 0.5) - VY(base, 0.5); let n = 0;
      for (const [id, p] of A) { const q = B.get(id); if (!q) continue; n++; const ux = q[0] - p[0] - ex, uy = q[1] - p[1] - ey; if (Math.abs(ux) > 0.5 || Math.abs(uy) > 0.5) bad.push('k ' + k + ' pan ' + dx + ',' + dy + ': ' + REG[id].name + ' off by ' + ux.toFixed(1) + ',' + uy.toFixed(1)); }
      compared += n; cases.push('k ' + k + ' ' + dx + ',' + dy + ': map ' + Math.round(ex) + ',' + Math.round(ey) + ' px, ' + n + ' of ' + A.size + ' names');
    }
    st.view = v0; draw(); await frame2(); draw();
    return { cases, bad, compared };
  },
  /* every region name drawn sits on its own region's land: at the whole map and at zoom 1.3, intro open and folded, the
     middle of each name's box, read back to the map, inside its region's outline and over the land (the fog's density
     above REG_LAND of its top: the paper has none). Returns each name with where it stands and the ones that fail */
  async regLand() {
    const v0 = st.view, intro0 = st.intro, rows = [], bad = [], fogAt = (x, y) => bspline(terrain().fogA, TG, 1, 0, (x + TPAD) / TSPAN, (y + TPAD) / TSPAN);
    for (const open of [true, false]) for (const k of [1, 1.3]) {
      if (st.intro !== open && $('intro-x')) { $('intro-x').click(); await frame2(); }
      st.view = clampV({ ...homeView(v0.W, v0.H), k }); draw(); await frame2(); draw();
      const v = st.view, at = (open ? 'intro open' : 'intro folded') + ', k ' + k;
      for (const L of st.drawn.filter((q) => q.kind === 'r')) {
        const px = L.box.x + L.box.w / 2, py = L.box.y + L.box.h / 2, x = WX(v, px), y = WY(v, py), g = REG[L.id];
        const inside = insideRings(g.rings || [], x * 1e4, y * 1e4), fog = fogAt(x, y), land = fog > 255 * 0.24 * REG_LAND;
        const over = REG.filter((q) => q.id !== L.id && insideRings(q.rings || [], x * 1e4, y * 1e4)).map((q) => q.name.slice(0, 14));
        const row = [at, g.name.slice(0, 24), inside ? 'in' : 'OUT', +fog.toFixed(1), Math.round(Math.hypot(VX(v, g.anchor[0]) - px, VY(v, g.anchor[1]) - py)) + ' px off anchor', over.join(',')];
        rows.push(row); if (!inside || !land) bad.push(row);
      }
    }
    if (st.intro !== intro0 && $('intro-x')) $('intro-x').click();
    st.view = v0; draw(); await frame2(); draw();
    return { n: rows.length, views: new Set(rows.map((r) => r[0])).size, bad, rows };
  },
  regWhy() {   // each region name: shown, placed but left out (and what covers it), or not placed in this band
    const v = st.view, P = placement(bandOf(v.k)), on = new Set(st.drawn.filter((L) => L.kind === 'r').map((L) => L.id)), meet = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
    const named = regObstacles(phone() ? st.ctl : null).map((B) => ['chrome', B]).concat(st.introBox ? [['intro', st.introBox]] : [], st.chipBoxes.map((B) => ['chip', B]), st.drawn.filter((L) => L.kind !== 'r').map((L) => [L.kind === 't' ? termText(L.id) : L.kind, [L.box.x, L.box.y, L.box.x + L.box.w, L.box.y + L.box.h]]), st.drawn.filter((L) => L.kind === 'r').map((L) => ['name ' + REG[L.id].name.slice(0, 10), [L.box.x - 6, L.box.y - 6, L.box.x + L.box.w + 6, L.box.y + L.box.h + 6]]));
    return REG.map((g, r) => { const R = P.regs.find((q) => q.id === r); if (!R) return [g.name.slice(0, 14), 'not placed']; const x = VX(v, R.x), y = VY(v, R.y), B = [x - R.sh.w / 2 - 3, y - R.sh.h / 2 - 2, x + R.sh.w / 2 + 3, y + R.sh.h / 2 + 2];
      return [g.name.slice(0, 14), on.has(r) ? 'shown' : 'left out', B.map(Math.round), on.has(r) ? [] : named.filter(([, o]) => meet(B, o)).map(([n]) => n)]; }); },
  debug(on) { setDebug(on); draw(); return st.debug; },
  boxes() { const r = glc.getBoundingClientRect(); return st.drawn.map((q) => ({ kind: q.kind, id: q.id, x: r.left + q.box.x + q.box.w / 2, y: r.top + q.box.y + q.box.h / 2 })); },
  clickAt(x, y) { pointerOn(glc, 'pointerdown', x, y); pointerOn(glc, 'pointerup', x, y); return focusKey(st.focus); },
  clickLabel(kind, text) { const p = labelAt(kind, text); if (!p) return false; return this.clickAt(p[0], p[1]); },
  hoverAt(x, y) { pointerOn(glc, 'pointermove', x, y, { buttons: 0 }); if (hoverRaf) { cancelAnimationFrame(hoverRaf); hoverRaf = 0; setHover(hitAt(x, y), glc.getBoundingClientRect().left + x, glc.getBoundingClientRect().top + y); } return true; },
  hoverLabel(kind, text) { const p = labelAt(kind, text); if (!p) return false; return this.hoverAt(p[0], p[1]); },
  unhover() { setHover(null); },
  hoverNearTag() {
    const t = st.tagRect; if (!t) return false;
    for (let dy = -36; dy <= -6; dy += 3) for (let dx = -50; dx <= t.w - 20; dx += 5) { const x = t.x + dx, y = t.y + dy, h = hitAt(x, y); if (h) { this.hoverAt(x, y); return h.kind + ':' + h.id; } }
    return false;
  },
  async find(text, lit) { try { await compassCore(); } catch (e) { /* a plain phrase then */ } if (lit && /^p:\D/.test(lit)) lit = 'p:' + VKEY.get(lit.slice(2)); findEl.value = text; openList(); const i = lit ? shownRows.findIndex((e) => e.lit === lit) : 0; if (i < 0) return false; choose(i); findEl.blur(); await frame2(); return focusKey(st.focus); },
  back() { goHist(-1); }, fwd() { goHist(1); },
  window(a, b) { setWindow([a == null ? 0 : a < 0 ? NM + a : a, b == null ? LASTM : b]); },
  cluster(code) { openPlace('c', codeToId.get(code), 'find'); return focusKey(st.focus); },
  hop(n) { const r = cx.res, e = r && (r.inner[n || 0] || r.middle[n || 0]); if (!e) return false; hopTo(e.id); return focusKey(st.focus); },
  sw(k, v) { setF(k, v); return { ...FJ }; },
  spots(text) { const out = []; for (let j = 0; j < TN; j++) if (termText(j) === text || VOC[TERMS[j][0]][0] === text) out.push({ j, code: CL[spotCluster(j)].code, n: spotWhere(j).ids.length, place: spotPlace(j) }); return out; },
  lens() { return { on: LP.on, held: LP.held, x: LP.x, y: LP.y, R: LP.R, stats: LP.stats, hits: LP.hits.map((h) => ({ id: M.ID[h.i], box: h.box })) }; },
  /* a finger at a zoom where the dots are not drawn yet: every word or name drawn, tapped at its middle, a dot of the
     focus tapped 1 px off its centre, and a word tapped TAP.slop - 3 px outside its box (where no dot is right there) */
  wordTaps() {
    const v = st.view, r = dotRad(v.k), s = v.s0 * v.k, fm = focusMask(), out = { hidden: dotFade(v.k) < 0.3, words: 0, wordWins: 0, dots: 0, dotWins: 0, near: 0, nearWins: 0, bad: [] };
    const dotAt = (px, py, d) => fm && nearestItem(WX(v, px), WY(v, py), (r + d) / s, (i) => fm[i] === 1) >= 0;
    for (const L of st.drawn) {
      if (L.kind !== 't' && L.kind !== 'r') continue;
      const b = L.box, cx = b.x + b.w / 2, cy = b.y + b.h / 2;
      if (cx < v.ins.l || cx > v.W - v.ins.r || cy < v.ins.t || cy > v.H - v.ins.b) continue;
      if (!dotAt(cx, cy, TAP.exact)) { out.words++; const h = hitAt(cx, cy, true); if (h && h.kind === L.kind && h.id === L.id) out.wordWins++; else out.bad.push(['word', L.kind, L.id, h && h.kind]); }
      const nx = b.x - (TAP.slop - 3), ny = cy;
      if (nx > v.ins.l && !dotAt(nx, ny, TAP.exact) && !labelUnder(nx, ny)) { out.near++; const h = hitAt(nx, ny, true); if (h && (h.kind === 't' || h.kind === 'r')) out.nearWins++; else out.bad.push(['near', L.kind, L.id, h && h.kind]); }
    }
    if (fm) for (let i = 0; i < N && out.dots < 12; i++) {
      if (fm[i] !== 1 || M.TW[i]) continue;
      const px = VX(v, M.X[i]) + 1, py = VY(v, M.Y[i]);
      if (px < v.ins.l || px > v.W - v.ins.r || py < v.ins.t || py > v.H - v.ins.b) continue;
      out.dots++; const h = hitAt(px, py, true); if (h && h.kind === 'i') out.dotWins++; else out.bad.push(['dot', M.ID[i], h && h.kind]);
    }
    out.bad = out.bad.slice(0, 6); return out;
  },
  hit(x, y, touch) { const h = hitAt(x, y, touch); return h && { kind: h.kind, id: h.kind === 'i' ? M.ID[h.id] : h.id }; },
  /* the boxes that stand on the open map, in page px, for the checks that nothing sits on anything else: the intro, the
     legend, the focus's tag, the time strip, the map's buttons, the chips (only what shows) */
  chrome() {
    const g = glc.getBoundingClientRect(), shows = (el) => el && !el.hidden && el.getClientRects().length && getComputedStyle(el).display !== 'none' && getComputedStyle(el).visibility !== 'hidden';
    const R = (el) => { const b = el.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; }, out = {};
    for (const id of ['intro', 'legend', 'time', 'zoomctl']) { const el = $(id); if (shows(el)) out[id] = R(el); }
    if (st.tagRect) out.tag = [g.left + st.tagRect.x, g.top + st.tagRect.y, g.left + st.tagRect.x + st.tagRect.w, g.top + st.tagRect.y + st.tagRect.h];
    out.chips = $('chips').hidden ? [] : [...$('chips').children].map(R);
    return out;
  },
  lensAt(x, y) { LP.x = x; LP.y = y; LP.held = true; drawOverlayNow(); return this.lens(); },
  /* minor heads and their items, as laid out now (for the checks): each group's head must stand farther from the rows
     above it than the rows of a group stand from each other, and closer to its own rows than to those above. Read from
     whatever is in the page: the About keys (opened for the reading, then put back), the start's picks, the legend's two
     blocks, and the Filters list with its three depths. A part that is not in the page is null */
  sepAudit() {
    const B = (el) => el.getBoundingClientRect(), gaps = (els) => els.slice(1).map((e, k) => B(e).top - B(els[k]).bottom), mx = (a) => (a.length ? Math.max(...a) : 0), r1 = (x) => Math.round(x * 10) / 10;
    const out = { keys: null, doors: null, legend: null, list: null };
    const kd = document.querySelector('#scroll #keys-h'), det = kd && kd.closest('details'), was = det && det.open;
    if (det) det.open = true;
    const k2 = det && det.querySelector('.keys2');
    if (k2 && k2.querySelector('.h')) {
      const groups = []; for (const e of k2.children) { if (e.classList.contains('h')) groups.push({ h: e, rows: [] }); else if (!e.classList.contains('k') && groups.length) groups[groups.length - 1].rows.push(e); }
      const within = mx(groups.flatMap((g) => gaps(g.rows))), above = groups.slice(1).map((g, k) => B(g.h).top - B(groups[k].rows[groups[k].rows.length - 1]).bottom), below = groups.map((g) => B(g.rows[0]).top - B(g.h).bottom);
      out.keys = { heads: groups.map((g) => g.h.textContent), within: r1(within), above: above.map(r1), below: below.map(r1), ok: groups.length >= 2 && above.every((a) => a > within + 4) && groups.slice(1).every((g, k) => above[k] > below[k + 1] + 4) };
    }
    if (det) det.open = was;
    const doors = [...document.querySelectorAll('#scroll #entry .door')];
    if (doors.length >= 2) {
      const within = mx(doors.flatMap((d) => gaps([...d.children]))), between = gaps(doors);
      out.doors = { within: r1(within), between: between.map(r1), labelToTitle: doors.map((d) => r1(B(d.children[1]).top - B(d.children[0]).bottom)), ok: Math.min(...between) > within + 8 };
    }
    { const lgEl = $('legend'), fold = lgEl.dataset.fold; lgEl.dataset.fold = '0';   // the legend unfolded for the reading (a fold hides its notes), then put back
      const lg = [...document.querySelectorAll('#legend .lg')].filter((e) => e.getClientRects().length && getComputedStyle(e).display !== 'none');
      if (lg.length === 2) {
        const within = mx(gaps([...lg[0].querySelectorAll('.sw')])), between = B(lg[1]).top - B(lg[0]).bottom, quiet = getComputedStyle(lg[1]).color !== getComputedStyle(lg[0]).color;
        out.legend = { within: r1(within), between: r1(between), notes: lg[1].classList.contains('lg-note'), quiet, ok: between > within + 6 && lg[1].classList.contains('lg-note') && quiet };
      }
      if (fold == null) delete lgEl.dataset.fold; else lgEl.dataset.fold = fold; }
    const L = document.querySelector('#scroll .srcl');
    if (L) {
      const kinds = [...L.querySelectorAll('.srcl-kind')], rows = (K) => [...K.querySelectorAll('.srcl-row')], lev = (r) => (r.classList.contains('srcl-l1') ? 1 : r.classList.contains('srcl-l2') ? 2 : r.classList.contains('srcl-l3') ? 3 : 0);
      const units = (r) => r.dataset.units.split(',').map(Number), sub = (a, b) => a.every((x) => b.includes(x)), cbx = (r) => B(r.querySelector('input')).left, nx = (r) => B(r.querySelector('.n')).right;
      const within = mx(kinds.flatMap((K) => gaps(rows(K)))), above = kinds.slice(1).map((K, k) => B(rows(K)[0]).top - B(rows(kinds[k]).pop()).bottom);
      const all = kinds.flatMap(rows), at = (n) => all.filter((r) => lev(r) === n).map(cbx), same = (a) => !a.length || Math.max(...a) - Math.min(...a) < 0.5, bad = [];
      for (const K of kinds) {
        const rs = rows(K), head = rs[0]; if (lev(head) !== 1 || rs.slice(1).some((r) => lev(r) === 1)) bad.push(K.dataset.kind + ': not one head first');
        let parent2 = null; const kids2 = [];
        for (const r of rs.slice(1)) {
          const n = lev(r);
          if (n === 2) { parent2 = r; kids2.push(r); if (!sub(units(r), units(head))) bad.push(r.textContent + ' not in its kind'); }
          else if (n === 3) { if (!parent2 || !sub(units(r), units(parent2)) || !(lev(r.previousElementSibling) >= 2)) bad.push(r.textContent + ' does not follow its source'); }
          else bad.push(r.textContent + ' has no depth');
        }
        const k1 = SRC_KINDS.find((q) => String(q.kind) === K.dataset.kind);
        if (!k1 || k1.units.length !== units(head).length) bad.push(K.dataset.kind + ': head is not its kind');
        else if (k1.units.length === 1 ? rs.length !== 1 : kids2.flatMap(units).sort((a, b) => a - b).join() !== units(head).slice().sort((a, b) => a - b).join()) bad.push(K.dataset.kind + ': its sources are not its rows');
      }
      const x1 = at(1), x2 = at(2), x3 = at(3), ns = all.map(nx);
      out.list = { kinds: kinds.length, dataKinds: SRC_KINDS.length, levels: [x1.length, x2.length, x3.length], x: [x1[0], x2[0], x3[0]].map((x) => (x == null ? null : r1(x))), within: r1(within), above: above.map(r1), countsRight: r1(Math.max(...ns) - Math.min(...ns)), minRowH: r1(Math.min(...all.map((r) => B(r).height))), bad,
        ok: kinds.length === SRC_KINDS.length && !bad.length && same(x1) && same(x2) && same(x3) && x2.length > 0 && x2[0] - x1[0] >= 12 && (!x3.length || x3[0] - x2[0] >= 12) && Math.max(...ns) - Math.min(...ns) < 0.5,
        sepOk: above.length > 0 && above.every((a) => a > within + 6) };
    }
    return out;
  },
  /* the lens as drawn, for the checks: the works inside its reach and its drawn circle, who is named, each label's side
     and its dot's, the leaders and how many pairs of them cross, the boxes it must keep clear of */
  lensAudit() {
    const v = st.view, lm = lensMask(), mw = MW(), named = new Set(LP.hits.map((h) => h.i)), all = [], P = phone();
    for (const i of ORDER) { if ((lm && !lm[i]) || (!mw && !CA.dotInW(M, i, st.win))) continue; const d = Math.hypot(VX(v, M.X[i]) - LP.x, VY(v, M.Y[i]) - LP.y); if (d <= LP.R) all.push([i, d]); }
    const far = Math.max(-1, ...all.filter(([i]) => named.has(i)).map(([, d]) => d)), ring = (d) => (P ? d : Math.floor(d / LOUPE_TIE));
    const nearer = all.filter(([i, d]) => !named.has(i) && ring(d) < ring(far)).length, inDrawn = all.filter(([, d]) => d <= LP.Rd);
    const segs = LP.hits.map((h) => h.lead || []), cross = (a, b, c, d) => { const o = (p, q, r) => (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]); const d1 = o(c, d, a), d2 = o(c, d, b), d3 = o(a, b, c), d4 = o(a, b, d); return ((d1 > 1e-6 && d2 < -1e-6) || (d1 < -1e-6 && d2 > 1e-6)) && ((d3 > 1e-6 && d4 < -1e-6) || (d3 < -1e-6 && d4 > 1e-6)); };
    let crossings = 0;
    for (let a = 0; a < segs.length; a++) for (let b = a + 1; b < segs.length; b++) for (let p = 0; p + 1 < segs[a].length; p++) for (let q = 0; q + 1 < segs[b].length; q++) if (cross(segs[a][p], segs[a][p + 1], segs[b][q], segs[b][q + 1])) crossings++;
    const g = glc.getBoundingClientRect(), R = (el) => { if (!el || el.hidden) return null; const r = el.getBoundingClientRect(); return r.width && r.height && getComputedStyle(el).visibility !== 'hidden' ? [r.left - g.left, r.top - g.top, r.right - g.left, r.bottom - g.top] : null; };
    const cardNeed = (() => { const c = document.createElement('canvas').getContext('2d'); c.font = FONTS.markB; return LP.stats && LP.stats.line ? Math.ceil(c.measureText(LP.stats.line).width) + 16 : 0; })();
    /* the ringed dots, as drawn: each listed work's dot has its ring, centred on that dot, and no other dot has one */
    const ringIds = new Set(LP.rings.map((q) => q.i)), ringsMatch = ringIds.size === named.size && LP.rings.length === named.size && [...named].every((i) => ringIds.has(i))
      && LP.rings.every((q) => Math.abs(q.x - VX(v, M.X[q.i])) < 0.5 && Math.abs(q.y - VY(v, M.Y[q.i])) < 0.5);
    return { phone: P, x: LP.x, y: LP.y, R: LP.R, Rd: LP.Rd, stats: LP.stats, cardNeed, ringed: LP.rings.length, ringsMatch, n: all.length, inDrawn: inDrawn.length, unnamedInDrawn: inDrawn.filter(([i]) => !named.has(i)).length, named: named.size, nearer,
      hits: LP.hits.map((h) => ({ id: M.ID[h.i], side: h.side, dotSide: h.dot ? (h.dot[0] < LP.x ? -1 : 1) : 0, box: [h.box.x, h.box.y, h.box.x + h.box.w, h.box.y + h.box.h], lines: h.lines.length, lead: h.lead || [] })), crossings,
      tag: st.tagRect && [st.tagRect.x, st.tagRect.y, st.tagRect.x + st.tagRect.w, st.tagRect.y + st.tagRect.h],
      regions: st.drawn.filter((L) => L.kind === 'r' && (L.a == null || L.a > 0.05)).map((L) => [L.box.x, L.box.y, L.box.x + L.box.w, L.box.y + L.box.h]),
      card: LP.box && [LP.box.x, LP.box.y, LP.box.x + LP.box.w, LP.box.y + LP.box.h], ctl: R($('zoomctl')), chips: $('chips').hidden ? [] : [...$('chips').children].map(R).filter(Boolean), find: R($('fbar')), sheet: R($('panel')), pin: R(document.getElementById('card')), time: R($('time')), top: v.ins.t, W: v.W, H: v.H, glTop: g.top };
  },
  /* the tap's hit test on a finger: its cost over n points of the open area (ms each, the mean and the slowest) */
  /* the open selection's shown works within the lens's reach of the lens's centre, and of the map's middle (where the
     lens opened before it looked for the selection) */
  lensFocus() {
    const v = st.view, fm = fMask(st.focus), lm = lensMask(), mw = MW(), R2 = LP.R * LP.R;
    const at = (x0, y0) => { let n = 0; if (fm) for (let i = 0; i < N; i++) { if (M.TW[i] || fm[i] !== 1 || (lm && !lm[i]) || (!mw && !CA.dotInW(M, i, st.win))) continue; const dx = VX(v, M.X[i]) - x0, dy = VY(v, M.Y[i]) - y0; if (dx * dx + dy * dy <= R2) n++; } return n; };
    return { atLens: at(LP.x, LP.y), atMiddle: at(v.ox, v.oy), titles: st.titles.length };
  },
  tapCost(n) {
    const v = st.view, i0 = v.ins, xs = []; let s = 7;
    const rnd = () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; };
    for (let k = 0; k < (n || 2000); k++) { const x = i0.l + rnd() * (v.W - i0.l - i0.r), y = i0.t + rnd() * (v.H - i0.t - i0.b), t0 = performance.now(); hitAt(x, y, true); xs.push(performance.now() - t0); }
    xs.sort((a, b) => a - b); return { n: xs.length, mean: xs.reduce((a, b) => a + b, 0) / xs.length, p99: xs[Math.floor(xs.length * 0.99)], max: xs[xs.length - 1] };
  },
  /* a faded work (outside the time range or the sources) and a work drawn in full 8 to 14 px from it, in the open
     area, with no word or name and no other dot near: the point 2 px from the faded one toward the other. Page px */
  fadePair() {
    const lm = lensMask(), mw = MW(), v = st.view, i0 = v.ins, g = glc.getBoundingClientRect(), s = v.s0 * v.k, sx = (i) => VX(v, M.X[i]), sy = (i) => VY(v, M.Y[i]);
    const shown = (i) => (!lm || !!lm[i]) && (!!mw || CA.dotInW(M, i, st.win)), okFn = dotFade(v.k) < 0.3 ? () => false : null;
    const inOpen = (x, y) => x > i0.l + 40 && x < v.W - i0.r - 70 && y > i0.t + 40 && y < v.H - i0.b - 40 && !(st.ctl && x > st.ctl.x0 - 30 && y > st.ctl.y0 - 30);
    if (okFn) return null;
    const vis = [], fad = []; for (const i of ORDER) { if (!inOpen(sx(i), sy(i))) continue; (shown(i) ? vis : fad).push(i); }
    for (const f of fad) for (const t of vis) {
      const dx = sx(t) - sx(f), dy = sy(t) - sy(f), d = Math.hypot(dx, dy); if (d < 8 || d > 14) continue;
      const px = sx(f) + dx / d * 2, py = sy(f) + dy / d * 2;
      if (labelUnder(px, py) || nearestItem(WX(v, px), WY(v, py), (d + 2) / s, (q) => q !== f && q !== t) >= 0) continue;
      const m = hitAt(px, py, false);
      return { faded: M.ID[f], shown: M.ID[t], d, x: g.left + px, y: g.top + py, mouse: m && m.kind === 'i' ? M.ID[m.id] : null };
    }
    return null;
  },
  /* a work the focus does not select with one it selects 8 to 14 px away and no other dot within 6 px, in the upper
     half of the open area (clear of a docked card); it is pinned. Page px of its dot */
  pinPair() {
    const fm = focusMask(), lm = lensMask(), mw = MW(), v = st.view, i0 = v.ins, g = glc.getBoundingClientRect(), s = v.s0 * v.k, sx = (i) => VX(v, M.X[i]), sy = (i) => VY(v, M.Y[i]);
    if (!fm) return null;
    const shown = (i) => (!lm || !!lm[i]) && (!!mw || CA.dotInW(M, i, st.win)), mid = (i0.t + v.H - i0.b) / 2;
    const inTop = (x, y) => x > i0.l + 40 && x < v.W - i0.r - 70 && y > i0.t + 40 && y < mid;
    for (const u of ORDER) {
      if (fm[u] === 1 || !shown(u) || !inTop(sx(u), sy(u)) || labelUnder(sx(u), sy(u))) continue;
      if (nearestItem(M.X[u], M.Y[u], 6 / s, (q) => q !== u) >= 0) continue;
      const t = nearestItem(M.X[u], M.Y[u], 14 / s, (q) => q !== u && fm[q] === 1 && shown(q)); if (t < 0) continue;
      const d = Math.hypot(sx(t) - sx(u), sy(t) - sy(u)); if (d < 8) continue;
      pick(u);
      return { pinned: M.ID[u], near: M.ID[t], d, x: g.left + sx(u), y: g.top + sy(u) };
    }
    return null;
  },
  /* two works for the tap check: a work the focus selects and one it does not, close together in the open area, with no
     word, name or other dot in the way; and a work the focus does not select with none that it does within 30 px. Page px */
  tapPair(k) {
    const fm = focusMask(), lm = lensMask(), mw = MW();
    if (!fm) return null;
    const shown = (i) => (!lm || !!lm[i]) && (!!mw || CA.dotInW(M, i, st.win)), centres = k ? ORDER.filter((i) => fm[i] === 1 && shown(i)).slice(0, 80) : [-1];
    let pair = null, lone = null, nSel = 0, nUn = 0;
    for (const c of centres) {
      if (c >= 0) { stopFly(); st.view = clampV({ ...st.view, k, cx: M.X[c], cy: M.Y[c] }); draw(); }
      const v = st.view, i0 = v.ins, g = glc.getBoundingClientRect(), s = v.s0 * v.k, sx = (i) => VX(v, M.X[i]), sy = (i) => VY(v, M.Y[i]);
      const inOpen = (x, y) => x > i0.l + 40 && x < v.W - i0.r - 70 && y > i0.t + 40 && y < v.H - i0.b - 40 && !(st.ctl && x > st.ctl.x0 - 30 && y > st.ctl.y0 - 30);
      const sel = [], un = [];
      for (const i of ORDER) { if (!shown(i)) continue; const x = sx(i), y = sy(i); if (!inOpen(x, y)) continue; (fm[i] === 1 ? sel : un).push(i); }
      nSel = sel.length; nUn = un.length; pair = null; lone = null;
      for (const u of un) {
        if (!pair) for (const t of sel) {
          const dx = sx(t) - sx(u), dy = sy(t) - sy(u), d = Math.hypot(dx, dy);
          if (d < 9 || d > 20) continue;
          const px = sx(u) + dx / d * 3, py = sy(u) + dy / d * 3;   // 3 px from the unselected dot, toward the selected one
          if (labelUnder(px, py) || nearestItem(WX(v, px), WY(v, py), 6 / s, (q) => q !== u) >= 0 || nearestItem(WX(v, px), WY(v, py), (d + 1) / s, (q) => q !== t && shown(q) && fm[q] === 1) >= 0) continue;
          pair = { sel: M.ID[t], un: M.ID[u], x: g.left + px, y: g.top + py, d, mouse: (() => { const h = hitAt(px, py, false); return h && h.kind === 'i' ? M.ID[h.id] : null; })() };
          break;
        }
        if (!lone && !labelUnder(sx(u), sy(u)) && nearestItem(M.X[u], M.Y[u], 30 / s, (q) => q !== u && shown(q) && fm[q] === 1) < 0) lone = { id: M.ID[u], x: g.left + sx(u), y: g.top + sy(u) };
        if (pair && lone) break;
      }
      if (pair && lone) break;
    }
    scheduleHash();
    return { pair, lone, nSel, nUn, k: st.view.k };
  },
  home() { stopFly(); st.view = homeView(st.view.W, st.view.H); draw(); scheduleHash(); },
  clickDot() { const d = dotOnScreen(); if (!d) return false; this.clickAt(d[1] + 0.5, d[2] + 0.5); return M.ID[d[0]]; },
  dot() { const d = dotOnScreen(); return d ? { id: M.ID[d[0]], x: d[1], y: d[2] } : null; },
  sheet: (n) => { setSheet(n); return st.sheet; },
  /* the ring now, audited against the map: each name's place in the map's own list for this band, off the open map, its
     phrase not labelled on the open map, its middle on the circle at the place's bearing (deg off; clamped ones apart) */
  ringLook(m) { return ringLook(m); },
  ring() { const R = ringState, v = st.view, g = ringGeom(v), P = new Set(placement(bandOf(v.k)).terms), on = ringOnMap(g);
    const sv = R.stepV; return { fresh: !!sv && sv[0] === v.cx && sv[1] === v.cy && sv[2] === v.k, drag: st.drag ? [st.drag.kind, Math.round(st.drag.moved), !!st.drag.long] : null, glide: !!st.glide, tool: st.tool, lens: !!LP.on, a: +R.a.toFixed(3), state: R.state, hand: R.hand, hl: R.hl, joins: R.joins, leaves: R.leaves, drops: R.drops, k: v.k, cx: v.cx, cy: v.cy, R: g.R, ox: g.cx, oy: g.cy, onMap: [...on],
      names: R.names.map((n) => { const sx = VX(v, n.x), sy = VY(v, n.y), tb = ringBearing(g, sx, sy), pb = n.p ? Math.atan2(n.p.cx - g.cx, -(n.p.cy - g.cy)) : 0, ex = n.p ? Math.hypot(n.p.cx - g.cx - Math.sin(n.ang) * g.R, n.p.cy - g.cy + Math.cos(n.ang) * g.R) : 0;
        return { key: n.key, j: n.j, t: n.txt, a: +n.a.toFixed(3), want: !!n.want, why: n.why, d: +ringDout(g, sx, sy).toFixed(3), placed: P.has(n.j), keyOn: on.has(n.key),
          err: +(Math.abs(ringWrap(tb - n.ang)) * 180 / Math.PI).toFixed(2), off: +(Math.abs(ringWrap(tb - pb)) * 180 / Math.PI).toFixed(2), clamped: ex > 0.5, box: n.p ? n.p.box.map((x) => +x.toFixed(1)) : null, x: n.x, y: n.y }; }) };
  },
  ringProbe() { const v = st.view, g = ringGeom(v, true), c = ringCands(v, g); return { k: v.k, band: bandOf(v.k), works: placement(bandOf(v.k)).terms.map((j) => TERMS[j][3]), cands: [...c.best.values()].map((q) => [termText(q.j), +q.d.toFixed(2), TERMS[q.j][3], TWT[q.j], +TONE[q.j].toFixed(3)]).sort((p, q) => p[1] - q[1]), on: [...c.on] }; },
  view(k, x, y) { stopFly(); st.view = clampV({ ...st.view, k, cx: x == null ? st.view.cx : x, cy: y == null ? st.view.cy : y }); draw(); scheduleHash(); },
  zoomFocus() { if (st.focus.where) flyToWhere(st.focus.where); },
  /* a word on the map, clicked with a real pointer where the hit test gives the word. When it is not drawn in the open
     area, the view moves to it first (the zoom where its level shows) */
  async clickWord(text, code) {
    const js = []; for (let j = 0; j < TN; j++) if (termText(j) === text || VOC[TERMS[j][0]][0] === text) js.push(j);
    const j = code ? js.find((x) => CL[spotCluster(x)].code === code) : js[0];
    if (j == null) return false;
    const findL = () => { const v = st.view, L = st.drawn.find((q) => q.kind === 't' && q.id === j); return L && L.box.x > v.ins.l + 4 && L.box.x + L.box.w < v.W - v.ins.r - 4 && L.box.y > v.ins.t + 4 && L.box.y + L.box.h < v.H - v.ins.b - 4 ? L : null; };
    let L = findL();
    for (let k = Math.max(st.view.k, BANDS[LV_BAND[TLV[j]]] * 1.05); !L && k <= K_MAX; k *= 1.4) { stopFly(); st.view = clampV({ ...st.view, k, cx: TERMS[j][1], cy: TERMS[j][2] }); draw(); await frame2(); draw(); L = findL(); }
    if (!L) return false;
    for (const fx of [0.5, 0.3, 0.7, 0.15, 0.85]) for (const fy of [0.5, 0.25, 0.75]) {
      const x = L.box.x + L.box.w * fx, y = L.box.y + L.box.h * fy, h = hitAt(x, y);
      if (h && h.kind === 't' && h.id === j) { this.clickAt(x, y); return { j, key: focusKey(st.focus) }; }
    }
    return false;
  },
  settle: async () => { await wait(420); await frame2(); draw(); await wait(90); clearTimeout(invT); checkInvariants(true); return st.inv; },
  jpg(q) { return glDataURL(q); },
  read: () => glRead(),
  pixel: (x, y) => { draw(); return Array.from(glPixel(x, y)); },
  loseContext: () => { const x = gl.getExtension('WEBGL_lose_context'); if (!x) return false; x.loseContext(); setTimeout(() => x.restoreContext(), 200); return true; },
};
window.atlasTraceBench = function (n) {
  n = n || 2000; const v = st.view, keep = st.invDue, keepSig = st.sceneSig, bak = traceBuf.slice(), ba = traceAt, bn = traceN;
  const Lf = { band: bandOf(v.k), P: placement(bandOf(v.k)) };
  let t0 = performance.now();
  for (let k = 0; k < n; k++) sceneEnd(v, Lf, null);
  const same = (performance.now() - t0) / n;
  t0 = performance.now();
  for (let k = 0; k < 200; k++) { st.sceneSig = ''; sceneEnd(v, Lf, null); }
  const changed = (performance.now() - t0) / 200;
  for (let k = 0; k < TRACE_N; k++) traceBuf[k] = bak[k]; traceAt = ba; traceN = bn;
  st.sceneSig = keepSig; st.invDue = keep; clearTimeout(invT);
  return { steadyMs: same, changedMs: changed, frameMs: st.lastDrawMs };
};
const countIn = (B, w) => { let n = 0; for (let v = 0; v < N; v++) if (!M.TW[v] && CA.dotInW(M, v, w) && CA.inBox(M.X[v], M.Y[v], B)) n++; return n; };
function pixSig() { const { px } = glRead(); let a = 0, b = 0; for (let i = 0; i < px.length; i += 4 * 97) { a = (a + px[i] * 3 + px[i + 1] * 5 + px[i + 2] * 7) % 1000000007; b += px[i] + px[i + 1] + px[i + 2]; } return a + ':' + b; }
function ovSig() { const d = ovx.getImageData(0, 0, ovc.width, ovc.height).data; let a = 0; for (let i = 3; i < d.length; i += 4 * 31) a += d[i]; return a; }
function pixCount(rgb, tol) {   // GPU pixels within tol of a colour, in the open area
  const v = st.view, { w, h, px } = glRead();
  const x0 = Math.round(v.ins.l * dpr), x1 = Math.round((v.W - v.ins.r) * dpr), y0 = Math.round(v.ins.t * dpr), y1 = Math.round((v.H - v.ins.b) * dpr);
  let n = 0;
  for (let y = y0; y < y1; y += 2) for (let x = x0; x < x1; x += 2) { const o = 4 * ((h - 1 - y) * w + x); if (Math.abs(px[o] - rgb[0]) <= tol && Math.abs(px[o + 1] - rgb[1]) <= tol && Math.abs(px[o + 2] - rgb[2]) <= tol) n++; }
  return n;
}
/* the story: the region "Design, creativity and generative images", "designers", the box that holds
   most of its designers, Back, Forward, a time lens */
const STORY = { region: 0, phrase: 'designer', box: [0.545, 0.68, 0.645, 0.78] };
const histWait = async () => { await wait(800); await frame2(); };
function rowOf(lit) { findEl.value = lit[0] === 'p' ? phDisp(+lit.slice(2)) : ''; openList(); return shownRows.findIndex((e) => e.lit === lit); }
window.atlasStory = async function () {
  const T = VKEY.get(STORY.phrase), steps = [], put = (name) => { draw(); steps.push({ step: name, title: focusTitle(st.focus), n: fStats().n, key: focusKey(st.focus), ask: !!st.ask, offer: !!st.offer, treat: st.treat.map((t) => t.of + ':' + t.kind), tag: st.fscene && st.fscene.tag ? st.fscene.tag.sub : '' }); };
  stopPlay(); setTimeMode('win'); setWindow([0, LASTM]); setSources([], 'self test'); pick(-1);
  commit({ where: null, what: null }, {}); stopFly(); st.view = homeView(st.view.W, st.view.H); await frame2(); put('01 the whole map');
  activate({ kind: 'r', id: STORY.region }); await frame2(); put('02 click the region');
  const i = rowOf('p:' + T); choose(i); findEl.blur(); await frame2(); put('03 find “designers”');
  if (st.ask) { $('fx-ask-replace').click(); await frame2(); put('03b answer: whole map'); }
  if (st.offer && $('fx-onlyin')) { $('fx-onlyin').click(); await frame2(); put('03c Only in the region'); }
  setBox(STORY.box, 'drawn'); await frame2(); put('04 the box');
  steps[steps.length - 1].boxAlone = fCount({ where: st.focus.where, what: null }).n;
  goHist(-1); await histWait(); put('05 Back');
  goHist(1); await histWait(); put('05b Forward');
  goHist(-1); await histWait();
  setWindow([NM - 6, LASTM]); await frame2(); put('06 lens Jun to Nov 2026');
  const s6 = steps[steps.length - 1];
  s6.region = fCount({ where: st.focus.where, what: null }).n; s6.phrase = fCount({ where: null, what: st.focus.what }).n;
  setWindow([0, LASTM]);
  return steps;
};
/* the story's counts come from checks/story.fixture.json (build.py puts it in BUILD.fixture, with the hash of the data
   it was made for). Other data: one step says the fixture is out of date, and the steps that pin counts are skipped. */
const ID_OF_VOICE = () => CL.findIndex((c) => c.name === 'Voice agents, speech and audio');
const FX = BUILD.fixture || {}, FX_OK = !!FX.data && FX.data === BUILD.data;
/* what a visitor reads: the visible text of the bar, the panel, the cards, the legend and the intro, without the
   works' own titles (a title may say anything) */
const VISITOR_BAD = (BUILD.compass ? [] : [/\bJev\b|\bcompass\b/i]).concat([/\b[ARHTVYNPCU]\d{2,6}\b/, /#\d/, /\b\d+ of \d[\d,]* (?:by|with)\b/, /WEIGHTED/, /NOTHING CHOSEN/, /\b[\w-]+\.(?:json|py|npy|mjs|jsonl)\b/, /ts\.net|workers\.dev|tail[0-9a-f]{6}/, /\bAtlas v4\b/, /\bAI Discourse Atlas\b/, /on-topic test|No count in this data|middle of its own place/]);
function visibleWords() {
  const parts = [];
  for (const el of [document.querySelector('.topbar'), $('scroll'), $('card'), tip.el(), $('legend'), $('intro'), $('crumb'), optsEl]) {
    if (!el || el.hidden) continue;
    const c = el.cloneNode(true);
    for (const t of c.querySelectorAll('.item-title, .tip-title, .opt .lab')) t.remove();
    if (el === tip.el() && c.firstElementChild) c.firstElementChild.remove();   // the hover card's first line is the work's title
    const w = document.createTreeWalker(c, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) parts.push(w.currentNode.textContent);
  }
  return parts.join(' \n ');
}
/* the chips in the row over the map that name the focus (the place or box, the phrase or question) */
const focusChips = () => document.querySelectorAll('#chips [data-chip="where"], #chips [data-chip="what"]').length;
/* the bar's words as a visitor reads them: visible text and the find field's placeholder */
function barWords() {
  const out = [], walk = (el) => { if (el.nodeType === 3) { out.push(el.textContent); return; } if (el.nodeType !== 1 || getComputedStyle(el).display === 'none' || el.hidden) return; if (el.tagName === 'INPUT') out.push(el.placeholder); for (const k of el.childNodes) walk(k); };
  walk(document.querySelector('.topbar'));
  const words = out.join(' ').split(/\s+/).filter((w) => /[A-Za-z0-9]/.test(w));
  return { n: words.length, words: words.join(' ') };
}
/* the maker line (the corner note that links to the maker's site): what a visitor reads in it, where it sits and what it
   touches. The open map is the stage without the jig and the panel; a chrome box counts 3 px wider for its hard shadow */
const ATTRIB_FORMS = ['Made by Peter Kun · Licences', 'Made by Peter Kun', 'Peter Kun'];
const ATTRIB_CHROME = ['.topbar', '#time', '#zoomctl', '#panel', '#jig', '#jig-tab', '#panel-tab', '#legend', '#intro', '#crumb', '#hint'];
function attribLook() {
  const at = $('attrib'), a = at && at.querySelector('a');
  if (!a) return { there: false, good: false, clear: false, shown: false, text: '' };
  const shows = (el) => { const cs = getComputedStyle(el), r = el.getBoundingClientRect(); return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
  const R = (el) => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }, rnd = (q) => q.map((v) => Math.round(v * 10) / 10);
  const cs = getComputedStyle(at), shown = shows(at), r = R(at), m = R(mapEl), i = insets(), ts = R($('time'));
  const text = shown ? at.innerText.replace(/\s+/g, ' ').trim() : '';
  const rel = (a.getAttribute('rel') || '').split(/\s+/);
  const link = /^https:\/\/peterkun\.com\/?$/.test(a.href) && a.getAttribute('href') === 'https://peterkun.com' && a.target === '_blank' && rel.includes('noopener') && rel.includes('author') && at.querySelector('a') === a;
  const quiet = at.tagName === 'P' && at.parentElement === mapEl && cs.pointerEvents === 'none' && getComputedStyle(a).pointerEvents === 'auto' && parseFloat(cs.fontSize) >= 10 && parseFloat(cs.fontSize) <= 12 && !/\bInter\b/.test(cs.fontFamily) && cs.fontFamily === getComputedStyle(document.body).fontFamily && cs.backgroundColor === 'rgba(0, 0, 0, 0)';
  const o = { there: true, shown, text, fit: at.dataset.fit, link, quiet, href: a.getAttribute('href'), box: rnd(r), room: Math.round(m[2] - 14 - (ts[2] + 3) - 8) };
  if (!shown) return { ...o, good: link && quiet, clear: true };
  o.form = ATTRIB_FORMS.includes(text) && !/\d/.test(text) && r[3] - r[1] <= 16;
  o.inside = r[0] >= m[0] + i.l && r[2] <= m[2] && r[1] >= m[1] && r[3] <= m[3];   // beside an open panel too: the screen's corner, under the panel (view.js)
  o.corner = phone() || (Math.abs(m[2] - 14 - r[2]) < 1 && Math.abs(m[3] - 10 - r[3]) < 1);
  o.touches = [];
  for (const sel of ATTRIB_CHROME) for (const el of document.querySelectorAll(sel)) { if (!shows(el)) continue; const q = R(el); if (r[0] < q[2] + 3 && r[2] > q[0] - 3 && r[1] < q[3] + 3 && r[3] > q[1] - 3) o.touches.push(sel); }
  const ar = R(a), top = document.elementFromPoint((ar[0] + ar[2]) / 2, (ar[1] + ar[3]) / 2), pre = at.querySelector('.at-pre');
  o.linkOnTop = top === a;
  /* beside the link the map takes the pointer: under the plain words, and just left of the line, lies the map's canvas */
  const under = (x, y) => { const el = document.elementFromPoint(x, y); return el === glc ? true : (el && (el.id || el.className)) || 'nothing'; };
  o.mapUnder = [under(r[0] - 3, (r[1] + r[3]) / 2), pre && shows(pre) ? under((R(pre)[0] + R(pre)[2]) / 2, (r[1] + r[3]) / 2) : true];
  o.clear = o.inside && !o.touches.length && o.linkOnTop && o.mapUnder.every((v) => v === true);
  o.good = link && quiet && o.form && o.corner && o.clear;
  return o;
}
window.atlasSelfTest = async function () {
  const linesWere = st.lines; st.lines = false;   // the older steps read the map without the lines of a graph (graph.js); their own steps, at the end, put them on
  const out = [], ok = (name, pass, detail) => { out.push({ name, pass: !!pass, detail }); };
  const okFx = (name, pass, detail) => { if (FX_OK) ok(name, pass, detail); };
  if (!FX_OK) ok('fixture out of date: checks/story.fixture.json was made for data ' + (FX.data || 'none') + ', this is ' + BUILD.data + ' (update its counts)', false, FX.made || '');
  window.atlasSelfTestSteps = out;
  const de = document.documentElement, loadKey = st.loadKey;
  // visitor mode (board 43), before the test opens the jig: closed and debug off unless the address asks; the bar
  const bar0 = barWords(), jigBtn0 = getComputedStyle($('jig-open')).display;
  // the start as the visit opened it, before the test changes the tab: the About tab, the start its first part
  const tab0 = st.tab, start0 = $('entry'), startKind0 = start0 ? start0.dataset.entry : '', startText0 = start0 ? start0.textContent : '', echo0 = document.querySelectorAll('.echo, #entry[data-entry="e"]').length;
  const fx0 = getComputedStyle($('f-x')).display, byline0 = document.querySelectorAll('.byline').length;
  ok('visitor mode: the jig closed, its button hidden and debug off when the address does not ask', st.loadJig === false && !/jig=1/.test(location.hash) && jigBtn0 === 'none' && st.loadDebug === false, [st.loadJig, jigBtn0, st.loadDebug]);
  /* the field only finds: what it shows is the input and the key hint, no chip of what is applied and no Sources pill
     (what is applied stands in the row of chips over the map, the sources list is the panel's Filters tab) */
  const fieldKids0 = [...$('fbar').children].filter((e) => e.getClientRects().length).map((e) => e.tagName + (e.className ? '.' + e.className : '')).join(' ');
  ok('visitor mode: the bar is the name, back and forward, the find field and one Method link, at most 16 words; the field holds the input and its key hint only (no chip, no Sources pill)', bar0.n <= 16 && $('method-link') && document.querySelectorAll('.topbar nav.about a').length === 1 && $('method-link').tagName === 'A'
    && fieldKids0 === 'INPUT SPAN.kbd' && !document.querySelector('.topbar .achip, .topbar .lchip, .topbar .fchip, #f-lenses, #f-chips, #f-pop') && !/\bSources\b/.test(bar0.words), [bar0, fieldKids0]);
  ok('visitor mode: the tab is called Discourse Atlas, with a description', document.title === 'Discourse Atlas' && (document.querySelector('meta[name=description]') || {}).content.length > 60, document.title);
  // the maker line on the first screen, before the test touches the layout (the jig closed, the panel open on the start)
  { const a0 = attribLook(), wide = innerWidth >= 1280 && !st.jig && st.panel;
    ok('the maker line on the first screen: one quiet line in the bottom right corner of the screen, under an open panel, its first link Peter Kun to https://peterkun.com in a new tab, on no other chrome, the map still under its plain words', a0.good && a0.shown && (!wide || a0.text.startsWith('Made by Peter Kun')), a0); }
  { const z = $('zoomctl').getBoundingClientRect(), pn = $('panel').getBoundingClientRect(), m = mapEl.getBoundingClientRect();
    if (!phone() && st.panel) ok('beside an open panel the map\u2019s buttons keep the screen\u2019s corner, in one row, and the panel ends above them (9 Dec 2026)', Math.abs(m.right - 14 - z.right) < 1 && z.top >= pn.bottom + 6 && z.height < 40, [Math.round(z.right), Math.round(z.top), Math.round(pn.bottom), Math.round(z.height)]); }
  setJigOpen(true); setPanelOpen(true); applyJ(JDEF); applyF(FDEF); forgetAsk(); pick(-1); setTimeMode('win'); setWindow([0, LASTM]); setSources([], 'self test');
  commit({ where: null, what: null }, {}); setTab('focus', true); st.treatMax = 0;
  st.noFade = true;
  st.view = homeView(st.view.W, st.view.H); draw(); await frame2();
  ok('opens on the whole map: no starting box, an empty bar, the About tab with the start in the panel; the Focus tab shows the whole map', loadKey === '|' && !$('chips').children.length && $('chips').hidden && tab0 === 'about' && (PK ? startKind0 === 'start' : true) && !$('entry') && $('fx-title') && $('fx-title').textContent === 'The whole map' && !st.treat.length, [loadKey, tab0, startKind0, !!$('entry')]);
  ok('no echoes on the page a visit opens: they stay behind #entry=e', echo0 === 0 && st.entry === ENTRY_DEF && ENTRY_DEF === 'b', [echo0, st.entry]);
  ok('a laptop: the find field has no back-out button (it is the phone\u2019s) and there is no byline anywhere (the maker line is the map\u2019s corner line and About\u2019s); with nothing applied there is no row of chips', fx0 === 'none' && byline0 === 0 && !$('chips').children.length && getComputedStyle($('chips')).display === 'none' && !document.body.classList.contains('chips-on') && !document.body.classList.contains('find-on'), [fx0, byline0, $('chips').children.length]);
  { // Esc on a laptop keeps its meaning: it never lifts the time range or the sources filter
    setWindow([NM - 6, LASTM]); setSources([0], 'self test'); await frame2();
    mapEl.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); await frame2();
    const kept = timeOn() && st.win[0] === NM - 6 && st.lens.src.length === 1, shown = getComputedStyle($('f-x')).display;
    /* the range and the filter stand as chips in the row over the map, the time first; the field holds none */
    const chipK = [...$('chips').children].map((c) => c.dataset.chip).join(','), chipsD = getComputedStyle($('chips')).display, inField = $('fbar').querySelectorAll('.achip, .lchip, .fchip').length;
    setWindow([0, LASTM]); setSources([], 'self test'); await frame2();
    ok('Esc on a laptop leaves the time range and the sources filter alone and no back-out button shows; the two stand as chips in the row over the map (time, sources), none in the field, and the row is away once both are off', kept && shown === 'none' && chipK === 'time,src' && chipsD === 'flex' && inField === 0 && $('chips').hidden && !$('chips').children.length, [kept, shown, chipK, chipsD, inField]); }
  { // a laptop's width: what is applied stands as chips in one centred row over the open map, under the bar, clear of the
    // intro, the legend, the panel, the jig, the time strip and the map's buttons, with no map name under a chip; one click
    // on a chip removes that one thing; the panel's Filters tab holds the sources list; the keyboard keeps its meaning
    const R = (el) => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }, meets = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
    const kinds = () => [...$('chips').children].map((c) => c.dataset.chip).join(',');
    commit({ where: { k: 'c', id: 3, how: 'map' }, what: null }, {}); setWindow([NM - 6, LASTM]); setSources([SRC.byKey.get('news')], 'self test'); draw(); await frame2(); draw(); await frame2();
    const fk = focusKey(st.focus), row = $('chips'), chips = [...row.children], i = st.view.ins, mid = i.l + (innerWidth - i.l - i.r) / 2, bar = R(document.querySelector('.topbar')), g = glc.getBoundingClientRect();
    const lines = new Map(); for (const c of chips) { const r = R(c), k = Math.round(r[1]); lines.set(k, [...(lines.get(k) || []), r]); }
    const centred = [...lines.values()].map((l) => Math.round(((l[0][0] + l[l.length - 1][2]) / 2 - mid) * 10) / 10);
    const others = ['intro', 'legend', 'panel', 'time', 'zoomctl', 'jig', 'attrib'].map((id) => [id, $(id)]).filter(([, el]) => el && el.getClientRects().length && getComputedStyle(el).display !== 'none' && getComputedStyle(el).visibility !== 'hidden');
    const hits = []; for (const c of chips) for (const [id, el] of others) if (meets(R(c), R(el))) hits.push(c.dataset.chip + ' on ' + id);
    const under = st.drawn.filter((L) => L.box && chips.some((c) => meets([g.left + L.box.x, g.top + L.box.y, g.left + L.box.x + L.box.w, g.top + L.box.y + L.box.h], R(c)))).map((L) => L.kind + ':' + L.id);
    const shape = chips.every((c) => c.tagName === 'BUTTON' && c.getAttribute('aria-label') === 'Remove ' + c.textContent && c.querySelectorAll('svg').length === 1 && R(c)[0] >= i.l + 17.5 && R(c)[2] <= innerWidth - i.r - 17.5 && R(c)[3] - R(c)[1] >= 29.5);
    const texts = chips.map((c) => c.textContent);
    ok('a laptop: a place, a time range and a sources filter stand as three chips (place, time, sources) in one row under the bar, each line centred over the open map within 2 px, each chip one labelled button inside the open map; none meets the intro, the legend, the panel, the jig, the time strip, the map’s buttons or the maker line, no map name is drawn under one, and the field holds none',
      kinds() === 'where,time,src' && centred.every((d) => Math.abs(d) <= 2) && !hits.length && !under.length && shape && R(row)[1] >= bar[3] + 4 && !$('fbar').querySelector('.achip') && texts[1] === winShort(st.win) && texts[2] === 'Hacker News only' && de.scrollWidth <= innerWidth,
      { texts, centred, hits, under, shape, row: R(row).map(Math.round), bar: bar[3] });
    // one click on a chip removes that one thing
    const click = (k) => { const c = $('chips').querySelector('[data-chip="' + k + '"]'); if (c) c.click(); return !!c; };
    const c1 = click('time'); await frame2(); const a1 = [kinds(), timeOn(), lensOn(), focusKey(st.focus) === fk];
    const c2 = click('src'); await frame2(); const a2 = [kinds(), timeOn(), lensOn(), focusKey(st.focus) === fk];
    const c3 = click('where'); await frame2(); const a3 = [kinds(), isEmpty(st.focus), $('chips').hidden];
    ok('a laptop: a click on a chip removes exactly its thing: the time chip the range (the place and the filter stay), the sources chip the filter (the place stays), the place chip the place; then the row is away',
      c1 && c2 && c3 && a1.join() === 'where,src,false,true,true' && a2.join() === 'where,false,false,true' && a3.join() === ',true,true', [a1, a2, a3]);
    // the Filters tab: the funnel, the sources list, the dot while a filter is on
    setSources([SRC.byKey.get('news')], 'self test'); $('tab-sources').click(); await frame2();
    const tb = $('tab-sources'), ic = tb.querySelector('svg.ic'), list = st.tab === 'sources' ? $('scroll').querySelector('.srcl') : null;
    const tabOn = tb.getClientRects().length > 0 && getComputedStyle(tb).display !== 'none', icOn = !!ic && getComputedStyle(ic).display !== 'none', dotOn = getComputedStyle(tb.querySelector('.num')).display !== 'none';
    const hnBox = list && list.querySelector('.srcl-row[data-units="' + SRC.byKey.get('news') + '"] input'), hnOn = !!hnBox && hnBox.checked;
    setSources([], 'self test'); await frame2(); const dotOff = getComputedStyle(tb.querySelector('.num')).display === 'none';
    ok('a laptop: the panel has the Filters tab with its funnel; a click on it opens the sources list (Hacker News checked while its filter is on); the tab’s dot shows while a sources filter is on and goes with it',
      tabOn && icOn && /^Filters/.test(tb.textContent.trim()) && !!list && list.querySelectorAll('.srcl-row').length > 5 && hnOn && dotOn && dotOff, [tabOn, icOn, !!list, hnOn, dotOn, dotOff]);
    setTab('focus', true); renderPanel();
    // the keyboard: Esc in the empty field closes the list, then the latest thing (the phrase); Backspace in the empty field takes off the place
    commit({ where: { k: 'c', id: 3, how: 'map' }, what: { k: 'p', t: VKEY.get('designer'), how: 'find' } }, {}); await frame2();
    const key = (k) => findEl.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true }));
    const k0 = kinds(); findEl.value = ''; findEl.focus(); if (!optsEl.hidden) key('Escape');
    key('Escape'); await frame2(); const k1 = [kinds(), !!st.focus.where, !!st.focus.what];
    findEl.focus(); findEl.value = ''; key('Backspace'); await frame2(); const k2 = [kinds(), isEmpty(st.focus)];
    findEl.blur(); closeList();
    ok('a laptop: the keyboard keeps its meaning: Esc in the empty find field takes off the phrase and keeps the place, Backspace in it then takes off the place; their chips go with them',
      k0 === 'where,what' && k1.join() === 'where,true,false' && k2.join() === ',true', [k0, k1, k2]);
    commit({ where: null, what: null }, {}); setWindow([0, LASTM]); setTab('focus', true); renderPanel(); await frame2(); }
  // the start (entry.js): the places rising in the last months, each with its name as a link and one new work with its link
  if (PK) {
    ok('first paint: the start was in the page as plain HTML before the script, word for word what the script draws', !!st.staticEntry && st.staticEntry === startText0 && (!$('poster') || $('poster').dataset.off === '1'), (() => { const a = st.staticEntry || '', b = startText0; let k = 0; while (k < a.length && a[k] === b[k]) k++; return [k, a.slice(k - 10, k + 40), b.slice(k - 10, k + 40), !$('poster')]; })());
    { const c = st.posterCheck, a = POSTER && POSTER.at, v = c && c.v, want = c && a ? [c.m.left + v.ox - v.s0 / 2 + a.x * v.s0, c.m.top + v.oy - v.s0 / 2 + a.y * v.s0, a.w * v.s0] : null;
      const css = placePoster.css;
      ok('first paint: the poster sat exactly where the map drew its first frame, by its CSS alone and after poster.js (within 1.5 px)', want && css && [c.r, css].every((r) => Math.abs(r.left - want[0]) < 1.5 && Math.abs(r.top - want[1]) < 1.5 && Math.abs(r.width - want[2]) < 1.5), c && [Math.round(c.r.left), Math.round(c.r.top), Math.round(c.r.width), css && [Math.round(css.left), Math.round(css.top), Math.round(css.width)], want && want.map(Math.round)]); }
    // the start (the first part of the About tab): what this is in one line, how to use it, then the places rising in
    // the last months (picks.v1.json rising), each its name as a link that opens it, its line, a month line and its work
    { setTab('about', true); renderPanel(); await frame2();
      const S = $('entry'), q = (s) => S && S.querySelector(s), rows = S ? [...S.querySelectorAll('.door.rise')] : [], all = S ? S.textContent : '';
      const R = PK.rising, want = R ? R.places.filter((p) => p.top && ID_INDEX.has(p.top.id) && !/^Mixed/.test(p.name)) : [];
      const sane = !!R && rows.length === want.length && rows.every((li, k) => { const w = want[k], i = ID_INDEX.get(w.top.id), a = li.querySelectorAll('a.item-title'), pl = li.querySelectorAll('.placelink'), sp = li.querySelector('.spark svg'), why = li.querySelector('.door-why');
        return li.dataset.place === w.place && pl.length === 1 && pl[0].textContent === w.name && pl[0].dataset.place === w.place && pl[0].getAttribute('href') === '#pl=c' + CL[+w.place.slice(2)].code
          && a.length === 1 && a[0].href === urlOf(i) && /^https?:/.test(a[0].href) && a[0].target === '_blank' && M.C[i] === +w.place.slice(2) && M.MP[i] >= NM - R.rule.RECENT
          && li.querySelector('.rise-line').textContent === w.line && /^1 in \d+ new works, up from 1 in \d+$|^[\d.]+% of new works, up from [\d.]+%$/.test(w.line)
          && !!sp && sp.querySelectorAll('path.sp-now').length === 1 && sp.querySelectorAll('path.sp-was').length === 1 && sp.querySelectorAll('path.sp-base').length === 1
          && w.months.rise.length === R.rule.BEFORE + 1 && Math.abs(w.months.rise[w.months.rise.length - 1] - w.rise) < 1e-3 && w.held === R.rule.RECENT
          && sp.outerHTML === (st.staticSparks || [])[k]
          && !!why && why.textContent === shortWhy(i); });
      const regs = new Set(want.map((w) => CL[+w.place.slice(2)].region));
      ok('the start: one line with the number of works from the data, one plain how-to, then the places rising in the last ' + (R ? R.rule.RECENT : '?') + ' months, each with its name as a link, its line and month line, and its newest strong work with its link; the first part of the About tab',
        S && S.dataset.entry === 'start' && S === $('scroll').querySelector('.sec') && (q('.entry-line') || {}).textContent === int(MT.works) + ' works by HCI researchers and AI builders, on one map.' && isEmpty(st.focus) && !timeOn() && MT.works === fStats().n   // the number in the line is the whole map's count
        && (q('.start-how') || {}).textContent === START_HOW && (q('.rise-head') || {}).textContent === RISE_HEAD && rows.length === 3 && regs.size === 3 && sane, [rows.length, want.length, (q('.entry-line') || {}).textContent, sane, regs.size, MT.works, fStats().n]);
      ok('the start in plain words: researchers and AI builders, never “side”, “Industry” or the old group words (Research, Builders), no long dash, at most 70 words before the first place', !/\bsides?\b/i.test(all) && !/\bindustry\b/i.test(all) && !/\bResearch\b|\bBuilders\b/.test(all) && !/[–—]/.test(all)
        && ((q('.entry-line') || {}).textContent + ' ' + (q('.start-how') || {}).textContent + ' ' + (q('.rise-head') || {}).textContent).split(/\s+/).length <= 70, all.slice(0, 160));
      const parts = [...document.querySelectorAll('#scroll details.about')];
      ok('About under the start: its parts are closed until asked for, each a heading that opens it', parts.length >= 4 && parts.every((d) => !d.open && d.querySelector('summary h3[id]') && d.querySelector('.about-body')), parts.map((d) => d.open));
      $('method-link').click(); await frame2();
      const how = $('how-h') && $('how-h').closest('details');
      ok('the Method link opens the About tab with \u201cHow this map is made\u201d open', st.tab === 'about' && !!how && how.open && [...document.querySelectorAll('#scroll details.about')].filter((d) => d.open).length === 1, [st.tab, how && how.open]);
      if (how) { how.open = false; aboutOpen['how-h'] = false; }
      const pl = q('.placelink') && $('entry').querySelector('.placelink'), key = pl ? pl.dataset.place : ''; if (pl) pl.click(); await frame2();
      ok('a place link in the start opens the place on the Focus tab', !!key && focusKey(st.focus) === key[0] + key.slice(2) + '|' && st.tab === 'focus' && !!$('fx-picks'), [key, focusKey(st.focus), st.tab]);
      commit({ where: null, what: null }, {}); setTab('focus', true); await frame2(); }
    // the echoes (#entry=e, kept to compare): each a recent work and an older one on the other side, both real links, months apart
    stopFly(); st.view = homeView(st.view.W, st.view.H);   // the starts are the whole map's
    st.entry = 'e'; commit({ where: null, what: null }, {}); await frame2();
    { const rows = [...document.querySelectorAll('#entry .echo')], shown = rows.filter((li) => !li.hidden), F = PK.fresh;
      const sane = rows.every((li, k) => { const p = ECHOES[k], a = li.querySelectorAll('a.item-title'); return a.length === 2 && a[0].href === p.now.url && a[1].href === p.then.url && /^https?:/.test(a[0].href) && /^https?:/.test(a[1].href)
        && M.MP[p.i] >= NM - F.rule.RECENT && M.MP[p.i] - M.MP[p.j] === p.gap && p.gap >= F.rule.GAP && (sideOf(p.i) === 0) !== (sideOf(p.j) === 0) && li.textContent.includes(p.gap + ' months earlier'); });
      ok('the echoes (#entry=e): ' + F.rule.SHOW + ' pairs on screen and the rest behind one button; each a recent work and the older work on the other side, both links, the gap in months as the data has it', st.entry === 'e' && shown.length === Math.min(F.rule.SHOW, ECHOES.length) && rows.length === ECHOES.length && sane, [shown.length, rows.length]);
      const ledeT = (document.querySelector('#entry .entry-lede') || {}).textContent || '';
      ok('the echoes say what an echo is in plain words: researchers or AI builders, never “side”, and near in text is not called a cause', /researchers or AI builders/.test(ledeT) && !/\bsides?\b/i.test(ledeT) && /does not mean/.test(ledeT), ledeT);
      const more = document.querySelector('#entry .echo-more'), moreT = more ? more.textContent : ''; if (more) more.click();
      ok('“Show N more” shows every pair', [...document.querySelectorAll('#entry .echo')].every((li) => !li.hidden) && !document.querySelector('#entry .echo-more') && (!more || /^Show \d+ more$/.test(moreT)), moreT);
      document.querySelector('#entry .echo-map').click(); await frame2();
      const p0 = ECHOES[0], f0 = st.focus.where, mk = whereMask(f0);
      ok('a pair’s pin frames both works on the map (a box around the two)', f0 && f0.k === 'b' && mk[p0.i] && mk[p0.j], f0 && f0.B);
      { const cw = calloutWorks(st.focus); ok('a pair’s box names its two works first on the map, ahead of the box’s picks', cw[0] === CA.workOf(M, p0.i) && cw[1] === CA.workOf(M, p0.j), cw.slice(0, 3)); }
      window.atlasDo.back(); await histWait(); }
    st.entry = 'a'; stopFly(); st.view = homeView(st.view.W, st.view.H); commit({ where: null, what: null }, {}); await histWait();   // the start is the whole map's: zoomed in, the Focus tab tells the view
    const fs = [...document.querySelectorAll('#entry .finding')], links = [...document.querySelectorAll('#entry a.item-title')];
    ok('the start a (#entry=a): three findings, each with three place links and its top pick’s link, no “Mixed:” place', fs.length === 3 && fs.every((d) => d.querySelectorAll('.placelink').length === 3 && d.querySelectorAll('a.item-title').length === 1) && links.every((a) => /^https?:/.test(a.href)) && ![...document.querySelectorAll('#entry .placelink')].some((b) => /^Mixed/.test(b.textContent)), fs.map((d) => d.dataset.finding));
    { // nothing open, zoomed in: the Focus tab tells the view and follows the map once it rests (9 Dec 2026)
      setTab('focus', true); stopFly(); st.view = clampV({ ...homeView(st.view.W, st.view.H), k: 40, cx: 0.6225, cy: 0.4425 }); commit({ where: null, what: null }, {}); draw(); await frame2(); renderPanel();
      const k0 = $('fx-kick') && $('fx-kick').textContent, t0 = $('fx-title') && $('fx-title').textContent, n0 = $('fx-count') && $('fx-count').textContent, rows = document.querySelectorAll('#fx-view-list li').length;
      st.view = clampV({ ...st.view, cx: st.view.cx + 0.03 }); draw(); await new Promise((r) => setTimeout(r, 450)); await frame2();
      const n1 = $('fx-count') && $('fx-count').textContent, all = $('scroll').textContent;
      ok('nothing open and zoomed in: the Focus tab says the view (In view, the place at the middle, its places each with a work) and follows the map once it rests; nothing in it is ranked by views, citations or points', k0 === 'In view' && !!t0 && rows > 0 && !!n1 && n0 !== n1 && !/most viewed|cited or upvoted/.test(all), [k0, t0, rows, n0, n1]);
      stopFly(); st.view = homeView(st.view.W, st.view.H); draw(); await frame2(); renderPanel(); }
    const pl = document.querySelector('#entry .placelink'), key = pl.dataset.place; writeHash(); await histWait(); pl.click(); await frame2();
    const P = picksOf(st.focus), rows = [...document.querySelectorAll('#fx-picks-list .pick')], sec = $('fx-picks'), head = $('fx-head');
    ok('a place link opens the place: its picks come first, 3 to 5 with a reason each, as picks.v1.json has them, and the long list waits behind one button', focusKey(st.focus) === key[0] + key.slice(2) + '|' && rows.length >= 3 && rows.length <= 5 && rows.every((li, k) => li.querySelector('.pick-why').textContent === PK.places[key].picks[k].reason && li.dataset.id === PK.places[key].picks[k].id) && head.nextElementSibling === sec && !!$('fx-all') && !$('fx-items'), [key, rows.length]);
    $('fx-all').click(); await frame2();
    ok('“All N works” opens the long list', !!$('fx-items') && $('fx-items').children.length === 8);
    const kA = focusKey(st.focus); window.atlasDo.back(); await histWait(); const backOk = isEmpty(st.focus) && !!$("entry"), bk = [location.hash, st.entry, st.tab, st.view.k]; goHist(1); await histWait();
    ok('Back from a place returns to the start; Forward to the place', backOk && focusKey(st.focus) === kA, [backOk, focusKey(st.focus), bk]);
    // live picks for a set that is not a place: a box, the same rule; still after the window moves
    commit({ where: { k: 'b', B: [0.44, 0.44, 0.56, 0.56], how: 'drawn' }, what: null }, {}); await frame2();
    const b1 = [...document.querySelectorAll('#fx-picks-list .pick')].map((li) => li.dataset.id).join();
    setWindow([NM - 6, LASTM]); await frame2(); const b2 = [...document.querySelectorAll('#fx-picks-list .pick')].map((li) => li.dataset.id).join(); setWindow([0, LASTM]);
    ok('a box gets live picks by the same rule (picks.js), and they stay still when the window moves', b1.split(',').length >= 3 && b1 === b2, b1);
    stopFly(); st.view = homeView(st.view.W, st.view.H);   // the starts are the whole map's
    commit({ where: null, what: null }, {}); await histWait(); st.entry = 'c'; renderPanel(); await frame2();   // the commit first: the browser's history must not keep this start
    const six = document.querySelectorAll('#entry .entry-six li').length; st.entry = 'b'; renderPanel(); const old = !$('entry') && !!$('fx-view-list'); st.entry = 'a'; renderPanel(); const fa = document.querySelectorAll('#entry .finding').length; st.entry = ENTRY_DEF; renderPanel();
    st.entry = 'e'; renderPanel(); const fe = !!$('entry') && $('entry').dataset.entry === 'e'; st.entry = ENTRY_DEF; renderPanel();
    ok('the four entries of the Focus tab for the comparison: b (the whole map, the default), e (echoes), a (findings), c (six places by signal)', ENTRY_DEF === 'b' && !$('entry') && !!$('fx-view-list') && fe && fa === 3 && six === 6 && old, [six, old, fa, fe]);
    commit({ where: null, what: null }, { fromHist: true }); writeHash();   // the address in the browser's history drops the start the comparison above left in it
    { // a place opened from the start on About: Back returns to the start there, not to an empty Focus tab
      setTab('about', true); renderPanel(); await frame2();
      const door = document.querySelector('#entry[data-entry="start"] .placelink'); let r = ['no place link on the start'];
      if (door) {
        await histWait(); door.click(); await frame2(); await histWait(); const k1 = focusKey(st.focus), t1 = st.tab;
        goHist(-1); await histWait(); const t2 = st.tab, e2 = $('entry') ? $('entry').dataset.entry : '', none2 = isEmpty(st.focus);
        goHist(1); await histWait(); const t3 = st.tab, k3 = focusKey(st.focus);
        goHist(-1); await histWait(); r = [k1, t1, t2, e2, none2, t3, k3];
      }
      ok('a place opened from the start on About: Back returns to the start on About, Forward to the place on Focus', !!door && /^[cr]\d+\|$/.test(r[0]) && r[1] === 'focus' && r[2] === 'about' && r[3] === 'start' && r[4] === true && r[5] === 'focus' && r[6] === r[0], r);
      setTab('focus', true); renderPanel(); await frame2();
    }
    { // the echoes stay reachable behind their address in a build with the tools; a public build ignores that part of an address
      writeHash(); const h0 = location.hash;
      applyHash('#in=0&entry=e'); await frame2(); const e1 = st.entry, t1 = st.tab, n1 = document.querySelectorAll('#entry[data-entry="e"] .echo').length;
      const was = BUILD.public; BUILD.public = true; let e2, n2;
      try { applyHash('#in=0&entry=e'); await frame2(); e2 = st.entry; n2 = document.querySelectorAll('.echo').length; } finally { BUILD.public = was; }
      applyHash(h0); setTab('focus', true); renderPanel(); await frame2();
      ok('an address with entry=e opens the echoes on the Focus tab; a public build ignores it', e1 === 'e' && t1 === 'focus' && n1 >= 3 && e2 === ENTRY_DEF && n2 === 0 && st.entry === ENTRY_DEF, [e1, t1, n1, e2, n2, st.entry, h0]);
    }
  }
  ok('the panel has no Box, Place or Found tab: Focus, ' + (COMPASS ? 'Compass, ' : '') + 'About and Filters (the sources list, at every width)', [...document.querySelectorAll('.tab')].filter((b) => getComputedStyle(b).display !== 'none').map((b) => b.dataset.tab).join() === (COMPASS ? 'focus,compass,about,sources' : 'focus,about,sources'));
  // the compass switch: off, nothing of it loads; on, nothing loads before the find field is used
  { const fetched = performance.getEntriesByType('resource').map((r) => r.name).filter((u) => /compass/.test(u));
    if (!COMPASS) { let rejected = false; try { await compassCore(); } catch (e) { rejected = true; } ok('the compass is off in this build: no tab, nothing fetched, it never loads', rejected && !corePromise && !core && !fetched.length && !document.querySelector('.tab[data-tab="compass"]'), fetched); }
    else ok('the compass is on: nothing of it fetched before the find field is used', !corePromise && !core && !fetched.length, fetched); }
  ok('the map is WebGL2, words are GPU sprites rastered once', !!gl && gl instanceof WebGL2RenderingContext && sprites.size > 0 && spritePages.length >= 1 && AW <= 4096, [sprites.size, spritePages.length]);
  // 1. layout
  const jr = $('jig').getBoundingClientRect(), pr = $('panel').getBoundingClientRect(), cr = glc.getBoundingClientRect();
  ok('no page scroll', de.scrollWidth <= innerWidth && de.scrollHeight <= innerHeight && document.body.scrollHeight <= innerHeight, [de.scrollWidth, de.scrollHeight, innerWidth, innerHeight]);
  ok('jig docked left, the panel an island on the right', jr.left === 0 && jr.width > 200 && Math.abs(pr.right - (innerWidth - 12)) < 1.5 && pr.width > 300, [jr.left, jr.width, pr.right, pr.width]);
  ok('map fills the stage under the bar', cr.left === 0 && Math.abs(cr.right - innerWidth) < 1 && cr.top <= 50 && Math.abs(cr.bottom - innerHeight) < 1, [cr.left, cr.top, cr.right, cr.bottom]);
  const fb = $('fbar').getBoundingClientRect(), jb = $('jig-open').getBoundingClientRect();
  ok('top bar at most 48 px; the find field ends before the Jig button and holds no chip', document.querySelector('.topbar').getBoundingClientRect().height <= 48.5 && fb.right <= jb.left && !$('fbar').querySelector('.achip, .lchip, .fchip'), [Math.round(fb.left), Math.round(fb.right), Math.round(jb.left)]);
  ok('the canvas backing store: dpr at most 2, within the pixel budget', dpr <= 2 && glc.width * glc.height <= PIXEL_BUDGET + 1, [dpr, glc.width, glc.height]);
  // 2. drag pans
  const v0 = st.view, x0 = v0.ox, y0 = v0.oy;
  pointerOn(glc, 'pointerdown', x0, y0); pointerOn(glc, 'pointermove', x0 + 60, y0 + 30); await wait(30); pointerOn(glc, 'pointermove', x0 + 120, y0 + 40); pointerOn(glc, 'pointerup', x0 + 120, y0 + 40);
  stopInertia(); await frame2();
  const dcx = (v0.cx - st.view.cx) * v0.s0 * v0.k;
  ok('drag pans the map', Math.abs(dcx - 120) < 2 && !st.drag, dcx);
  // 2a. a drag whose pointerup never reaches the map (a menu took it) ends on the next move with no button down
  { const va = st.view; pointerOn(glc, 'pointerdown', x0, y0); pointerOn(glc, 'pointermove', x0 + 40, y0 + 20); const dragging = !!st.drag;
    pointerOn(glc, 'pointermove', x0 + 90, y0 + 20, { buttons: 0 }); const ended = !st.drag, vb = st.view; pointerOn(glc, 'pointermove', x0 + 140, y0 + 20, { buttons: 0 });
    const still = st.view.cx === vb.cx; pointerOn(glc, 'pointerdown', x0, y0, ON_MAC ? { ctrlKey: true } : { button: 2, buttons: 2 }); const noCtrl = !st.drag;   // off a Mac Ctrl-click opens a new tab (input.js), so the right button itself pointerOn(glc, 'pointerup', x0, y0);
    stopInertia(); dropHover('self test'); st.view = va; draw(); await frame2();
    ok('a drag ends on a move with no button down, and a right click (Ctrl and click on a Mac) starts none', dragging && ended && still && noCtrl, [dragging, ended, still, noCtrl]); }
  // 2b. the ring of names (ring.js): zoomed in, while the map moves under the hand, the phrases the map labels at this
  // zoom that lie just off the open map, each on the circle at its place's bearing; the hand-over to the map's own
  // label; still at rest, gone after; a tap flies there
  { const va = st.view, R = ringState, gone = async () => { for (let k = 0; k < 60 && (R.a > 0 || R.state === 'up'); k++) await wait(50); return R.a === 0; };
    let px0 = 0, py0 = 0;
    const down = () => { px0 = st.view.ox; py0 = st.view.oy; pointerOn(glc, 'pointerdown', px0, py0); };
    const move = async (dx, dy, n) => { for (let k = 1; k <= n; k++) { px0 += dx / n; py0 += dy / n; pointerOn(glc, 'pointermove', px0, py0); await wait(30); } };
    const up = () => { pointerOn(glc, 'pointerup', px0, py0); stopInertia(); };
    const at = (k, cx, cy) => { stopFly(); stopInertia(); st.view = clampV({ ...va, k, cx, cy }); draw(); };
    const g = () => ringGeom(st.view), w0 = g().w;
    const audit = () => { const v = st.view, G = g(), P = new Set(placement(bandOf(v.k)).terms), on = ringOnMap(G), bad = [];
      const shown = R.names.filter((n) => n.want), boxes = shown.map((n) => n.p.box);
      for (const n of shown) { const sx = VX(v, n.x), sy = VY(v, n.y), d = ringDout(G, sx, sy), tb = ringBearing(G, sx, sy), pb = Math.atan2(n.p.cx - G.cx, -(n.p.cy - G.cy)), onC = Math.abs(Math.hypot(n.p.cx - G.cx, n.p.cy - G.cy) - G.R) < 0.5;
        if (!P.has(n.j)) bad.push(n.txt + ': not a label of this zoom'); if (!(d <= RING.out)) bad.push(n.txt + ': d ' + d.toFixed(2)); if (on.has(n.key)) bad.push(n.txt + ': labelled on the map');
        if (onC && Math.abs(ringWrap(tb - pb)) > 0.5 * Math.PI / 180) bad.push(n.txt + ': ' + (ringWrap(tb - pb) * 180 / Math.PI).toFixed(1) + ' deg off'); }
      if (!boxes.every((b, i) => boxes.every((q, j) => j <= i || !ringTouch(b, q, 0, 0)))) bad.push('overlap');
      if (!boxes.every((b) => b[0] >= G.l && b[2] <= G.r && b[1] >= G.t && b[3] <= G.b && !G.obs.some((o) => ringTouch(b, o, 0, 0)))) bad.push('off the open map or under chrome');
      return { n: shown.length, bad }; };
    at(1.5, 0.5, 0.5); await frame2(); await gone();
    down(); await move(-0.4 * w0, 0, 8); await wait(250); const outA = R.a; up();
    at(40, 0.6225, 0.4425); await frame2(); await gone();
    down(); await move(-6, 0, 3); await wait(300); const nudgeA = R.a; up(); await gone();
    down(); await move(-0.12 * w0, 0, 4); await wait(200); const upA = R.a > 0 && R.state === 'up';
    const audits = []; for (let k = 0; k < 12; k++) { await move(-0.04 * w0, (k % 4 - 1.5) * 6, 1); await frame2(); audits.push(audit()); }
    const nMin = Math.min(...audits.map((q) => q.n)), bad = audits.flatMap((q) => q.bad);
    ok('ring of names: none zoomed out or after a nudge; a pan zoomed in brings it up; every name is a phrase the map labels at this zoom, off the open map, not labelled on it, on the circle at its exact bearing, apart and off the chrome', outA === 0 && nudgeA === 0 && upA && nMin >= 1 && !bad.length, [outA, nudgeA, upA, nMin, bad.slice(0, 4)]);
    // the hand-over: drag towards the nearest name's place until it is on the open map; the name goes, the map labels it
    const n = R.names.filter((q) => q.want).sort((p, q) => p.d - q.d)[0];
    let handed = false, labelled = false;
    if (n) { for (let k = 0; k < 40 && !handed; k++) { const sx = VX(st.view, n.x), sy = VY(st.view, n.y), L = Math.hypot(sx - st.view.ox, sy - st.view.oy) || 1; await move((st.view.ox - sx) / L * 24, (st.view.oy - sy) / L * 24, 1); handed = !n.want && n.why === 'gone'; }
      await frame2(); await wait(LFADE + 50);
      labelled = ringOnMap(g()).has(n.key); }
    up(); await frame2();
    const snap = () => new Map(R.names.map((q) => [q.key, q.p && q.p.box.join(',') + (q.want ? '+' : '-')])), s0 = snap(); await wait(400); const s1 = snap();
    const still = R.state === 'up' && [...s1].every(([k2, b]) => !s0.has(k2) ? false : s0.get(k2) === b || b.endsWith('-'));   // nothing joins, nothing moves (a name may finish fading)
    const went = await gone();
    ok('ring of names: pan towards a name and, when its phrase comes on the open map, the name goes and the map labels it; at rest nothing moves; the ring goes after the map stops', !!n && handed && labelled && still && went, [n && n.txt, handed, labelled, still, went]);
    down(); await move(-0.3 * w0, 0, 8); up(); await wait(60);
    const m = R.names.find((q) => q.want && q.a > 0.5), k0 = st.view.k;
    if (m) { const b = m.p.box; pointerOn(glc, 'pointerdown', (b[0] + b[2]) / 2, (b[1] + b[3]) / 2); pointerOn(glc, 'pointerup', (b[0] + b[2]) / 2, (b[1] + b[3]) / 2); }
    const hl = R.hl; await frame2(); await frame2(); const others = !!m && R.names.filter((q) => q !== m).every((q) => !q.want); await wait(RING.flyMs + 250);
    const T = m && clampV({ ...st.view, cx: m.x, cy: m.y }), there = !!T && Math.abs(st.view.cx - T.cx) < 1e-6 && Math.abs(st.view.cy - T.cy) < 1e-6;
    ok('a tap on a ring name flies the map there at the same zoom, and the other names fade at once', !!m && hl === m.key && others && there && st.view.k === k0, [!!m, m && m.txt, hl, others, there, st.view.k]);
    await gone(); stopFly(); st.view = va; draw(); await frame2(); }
  // 3. the wheel zooms around the pointer
  st.view = homeView(st.view.W, st.view.H); draw();
  const px = st.view.ox + 80, py = st.view.oy - 50, wx0 = WX(st.view, px), wy0 = WY(st.view, py), k0 = st.view.k;
  glc.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, deltaY: -240, clientX: cr.left + px, clientY: cr.top + py }));
  await frame2();
  ok('wheel zooms toward the cursor', st.view.k > k0 * 1.3 && Math.abs(WX(st.view, px) - wx0) < 1e-9 && Math.abs(WY(st.view, py) - wy0) < 1e-9, [st.view.k, WX(st.view, px) - wx0]);
  // 3a. Safari's trackpad pinch comes as gesture events: the map zooms around the pointer and the page itself does not zoom
  { const vw = st.view; st.view = homeView(st.view.W, st.view.H); draw();
    const gev = (type, scale) => { const e = Object.assign(new Event(type, { bubbles: true, cancelable: true }), { scale, clientX: cr.left + px, clientY: cr.top + py }); glc.dispatchEvent(e); return e.defaultPrevented; };
    const stopped = gev('gesturestart', 1) && gev('gesturechange', 2), gz = st.view; gev('gestureend', 2);
    ok('a pinch in Safari (gesture events) zooms toward the pointer and keeps the page from zooming', stopped && Math.abs(gz.k - k0 * 2) < 1e-6 && Math.abs(WX(gz, px) - wx0) < 1e-9 && Math.abs(WY(gz, py) - wy0) < 1e-9, [gz.k / k0, stopped]);
    st.view = vw; draw(); await frame2(); }
  // 3b. label size B: a word grows as k^0.162 (1.4 times from zoom 1 to 8, then no more), the same during and after a gesture
  { const j0 = st.view; st.view = homeView(j0.W, j0.H); draw(); const wj = st.drawn.filter((q) => q.kind === 't').sort((p, q) => q.box.w - p.box.w)[0].id;
    const size = (k) => { st.view = clampV({ ...homeView(j0.W, j0.H), k, cx: TERMS[wj][1], cy: TERMS[wj][2] }); draw(); const L = st.drawn.find((q) => q.kind === 't' && q.id === wj); return L ? L.box.w - 4 : 0; };
    const s1 = size(1), s3 = size(3), s8 = size(8), s20 = size(20), r8 = s8 / s1, r3 = s3 / s1;
    ok('label size B: a word is 1.4 times as wide at zoom 8 as at zoom 1, 3^0.162 at zoom 3, and no wider after', Math.abs(r8 - 1.4) < 0.02 && Math.abs(r3 - Math.pow(3, 0.162)) < 0.02 && Math.abs(s20 - s8) < 0.5, [s1.toFixed(1), s3.toFixed(1), s8.toFixed(1), s20.toFixed(1)]);
    const sp = [...sprites.values()].filter((S) => S.tier).map((S) => S.tier), steps = new Set(sp);
    ok('a word is drawn from a raster at most 1/0.9 its size on screen (five size steps)', TIERS.every((t, k) => !k || t / TIERS[k - 1] <= 1.1001) && [...steps].every((t) => TIERS.includes(t)), [...steps].join(' '));
    st.view = j0; draw(); }
  // 4. hover on a dot shows the item; a click pins its card beside the dot; the focus stays
  st.view = clampV({ ...st.view, k: 4 }); draw(); await frame2();
  const d = dotOnScreen();
  window.atlasDo.hoverAt(d[1] + 1, d[2] + 1); await frame2();
  const tipEl = tip.el();
  ok('hover on a dot shows its tooltip and its ring (no map frame)', st.hover && st.hover.kind === 'i' && tipEl && !tipEl.hidden && tipEl.textContent.includes(titleOf(st.hover.id)) && /Click to pin/.test(tipEl.textContent) && !hoverRing.hidden, st.hover && M.ID[st.hover.id]);
  // the hover ring is concentric with its dot (it once sat off centre): the ring's centre as the browser
  // lays out its circle, against the dot's centre as the GPU drew it (the centroid of its pixels) and as the shader
  // places it (VX * dpr), in canvas (device) pixels, on an isolated dot at zoom 12
  { const vKeep = st.view; setHover(null); st.view = clampV({ ...st.view, k: 12 }); draw();
    const v = st.view, R = dotRad(v.k), i0 = v.ins, sep = (R + 8) / (v.s0 * v.k);
    let iso = null, seen = 0;
    for (const i of ORDER) {
      const x = VX(v, M.X[i]), y = VY(v, M.Y[i]);
      if (x < i0.l + 40 || x > v.W - i0.r - 40 || y < i0.t + 40 || y > v.H - i0.b - 40) continue;
      if (st.drawn.some((L) => x >= L.box.x - 10 && x <= L.box.x + L.box.w + 10 && y >= L.box.y - 10 && y <= L.box.y + L.box.h + 10)) continue;
      if (++seen > 300) break;
      let alone = true; for (const j of ORDER) if (j !== i && Math.abs(M.X[j] - M.X[i]) < sep && Math.abs(M.Y[j] - M.Y[i]) < sep) { alone = false; break; }
      if (alone) { iso = [i, x, y]; break; }
    }
    let det = null, good = false;
    if (iso) {
      window.atlasDo.hoverAt(iso[1], iso[2]); draw();
      const gr = glc.getBoundingClientRect(), cr2 = hoverCircle.getBoundingClientRect(), sx = glc.width / gr.width, sy = glc.height / gr.height;
      const ring = [(cr2.left + cr2.width / 2 - gr.left) * sx, (cr2.top + cr2.height / 2 - gr.top) * sy], shader = [VX(v, M.X[iso[0]]) * dpr, VY(v, M.Y[iso[0]]) * dpr];
      draw();
      const half = Math.ceil((R + 4) * dpr) + 2, n = 2 * half + 1, X0 = Math.round(shader[0]) - half, Y0 = Math.round(shader[1]) - half, px = new Uint8Array(n * n * 4);
      gl.readPixels(X0, glc.height - (Y0 + n), n, n, gl.RGBA, gl.UNSIGNED_BYTE, px);
      const at = (c, r) => (r * n + c) * 4, border = [[], [], []];
      for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) if (r === 0 || c === 0 || r === n - 1 || c === n - 1) for (let ch = 0; ch < 3; ch++) border[ch].push(px[at(c, r) + ch]);
      const bg = border.map((l) => l.sort((a, b) => a - b)[l.length >> 1]);
      let sw = 0, swx = 0, swy = 0;
      for (let r = 0; r < n; r++) for (let c = 0; c < n; c++) { const o = at(c, r), w = Math.max(0, Math.abs(px[o] - bg[0]) + Math.abs(px[o + 1] - bg[1]) + Math.abs(px[o + 2] - bg[2]) - 9); sw += w; swx += w * (X0 + c + 0.5); swy += w * (Y0 + n - 1 - r + 0.5); }
      const drawnC = sw ? [swx / sw, swy / sw] : [NaN, NaN], dR = Math.hypot(ring[0] - drawnC[0], ring[1] - drawnC[1]), dS = Math.hypot(ring[0] - shader[0], ring[1] - shader[1]);
      good = !hoverRing.hidden && dR <= 0.25 && dS <= 0.25;
      det = { id: M.ID[iso[0]], dpr: +dpr.toFixed(2), ring: ring.map((q) => +q.toFixed(2)), drawn: drawnC.map((q) => +q.toFixed(2)), shader: shader.map((q) => +q.toFixed(2)), dRingDrawn: +dR.toFixed(3), dRingShader: +dS.toFixed(3) };
    }
    ok('the hover ring is concentric with its dot: its centre within 0.25 device px of the dot as drawn and as placed', good, det || 'no isolated dot');
    setHover(null); st.view = vKeep; draw(); }
  // a new tool hides an unpinned hover card at once; a pinned card stays (a hover card once stuck on screen when
  // another tool, such as the lens, opened)
  { const key = (k, o) => mapEl.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true, ...(o || {}) }));
    const none = () => !st.hover && !tip.shown() && hoverRing.hidden;
    const dd = dotOnScreen(), hov = (q) => { window.atlasDo.hoverAt(q[1] + 1, q[2] + 1); return !!st.hover && tip.shown(); };
    glc.focus();
    const h1 = hov(dd); key('l'); const lensUp = LP.on, noL = none(); key('l'); const lensDown = !LP.on;
    ok('hover a dot, then L: the lens opens and no hover card or ring stays', h1 && lensUp && noL && lensDown, { hovered: h1, lensUp, noCard: noL, lensDown });
    const h2 = hov(dd); key('k', { metaKey: true }); const noK = none(), findUp = document.activeElement === findEl;
    closeList(); findEl.blur(); glc.focus(); await frame2();
    ok('hover a dot, then Cmd+K: find opens and no hover card or ring stays', h2 && noK && findUp, { hovered: h2, noCard: noK, findUp });
    pick(dd[0]); await frame2();
    const v = st.view, i0 = v.ins; let other = null;
    for (const i of ORDER) { if (i === dd[0]) continue; const x = VX(v, M.X[i]), y = VY(v, M.Y[i]); if (x < i0.l + 60 || x > v.W - i0.r - 60 || y < i0.t + 40 || y > v.H - i0.b - 40) continue; const h = hitAt(x + 1, y + 1); if (h && h.kind === 'i' && h.id === i) { other = [i, x, y]; break; } }
    const h3 = !!other && hov(other); key('l'); const pinKept = st.picked === dd[0] && !!$('card'), noP = none(); key('l');
    ok('a pinned card survives L (the hover card goes, the pinned one stays)', h3 && pinKept && noP && !LP.on, { hovered: h3, pinKept, noCard: noP });
    // Cmd-click (Ctrl-click off a Mac) and a middle click on another work's dot open its link in a new tab; the pinned
    // work stays pinned and its card stays. window.open is stubbed, so nothing opens
    let wl = null;
    for (const i of ORDER) { if (i === dd[0] || !hasUrl(i)) continue; const x = VX(v, M.X[i]), y = VY(v, M.Y[i]); if (x < i0.l + 60 || x > v.W - i0.r - 60 || y < i0.t + 40 || y > v.H - i0.b - 40) continue; const h = hitAt(x + 1, y + 1); if (h && h.kind === 'i' && h.id === i) { wl = [i, x, y]; break; } }
    const opened = [], realOpen = window.open, mod = ON_MAC ? { metaKey: true } : { ctrlKey: true }, fk0 = focusKey(st.focus), v0 = st.view;
    window.open = (...a) => { opened.push(a); return null; };
    try {
      if (wl) { pointerOn(glc, 'pointerdown', wl[1] + 1, wl[2] + 1, mod); pointerOn(glc, 'pointerup', wl[1] + 1, wl[2] + 1, mod); glc.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); }
      await frame2();
      const cmdOk = opened.length === 1 && opened[0][0] === urlOf(wl && wl[0]) && opened[0][1] === '_blank' && /noopener/.test(opened[0][2] || '') && st.picked === dd[0] && !!$('card') && focusKey(st.focus) === fk0 && st.view === v0;
      if (wl) { const r = glc.getBoundingClientRect(); glc.dispatchEvent(new MouseEvent('auxclick', { bubbles: true, cancelable: true, button: 1, buttons: 0, clientX: r.left + wl[1] + 1, clientY: r.top + wl[2] + 1 })); }
      await frame2();
      const midOk = opened.length === 2 && opened[1][0] === urlOf(wl && wl[0]) && st.picked === dd[0] && focusKey(st.focus) === fk0;
      ok((ON_MAC ? 'Cmd' : 'Ctrl') + '-click or a middle click on another dot while a work is pinned opens that work’s link in a new tab; the pin, its card and the focus stay', !!wl && cmdOk && midOk, { other: wl && M.ID[wl[0]], opened: opened.map((a) => a[0]), picked: M.ID[st.picked], cmdOk, midOk });
    } finally { window.open = realOpen; }
    pick(-1); setHover(null); await frame2(); }
  commit({ where: { k: 'r', id: STORY.region, how: 'map' }, what: null }, {}); const fkCard = focusKey(st.focus); draw(); const hA = hitAt(d[1] + 1, d[2] + 1), hidA = hA && (hA.kind === 'i' || hA.kind === 'wt') ? hA.id : -2;
  pointerOn(glc, 'pointerdown', d[1] + 1, d[2] + 1); pointerOn(glc, 'pointerup', d[1] + 1, d[2] + 1); await frame2();
  const card = $('card');
  ok('click a work: its card pinned on the map with its link, beside the dot; the focus stays', st.picked === hidA && card && !card.closest('#panel') && card.querySelector('a.item-title') && /^https?:/.test(card.querySelector('a.item-title').href) && Math.abs(card.getBoundingClientRect().top - (cr.top + d[2])) < 260 && focusKey(st.focus) === fkCard && $('fx-title'), [M.ID[st.picked], M.ID[hidA]]);
  mapEl.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); await frame2();
  ok('Esc closes the card and returns to the same focus', st.picked === -1 && !$('card') && focusKey(st.focus) === fkCard);
  setF('work', 'focus'); commit({ where: null, what: null }, {}); draw();
  const hB = hitAt(d[1] + 1, d[2] + 1), hidB = hB && hB.kind === 'i' ? hB.id : -2;
  pointerOn(glc, 'pointerdown', d[1] + 1, d[2] + 1); pointerOn(glc, 'pointerup', d[1] + 1, d[2] + 1); await frame2();
  const wn = st.focus.where;
  ok('click a work (becomes the focus): the work and its ' + NEIGH_K + ' nearest are the where', wn && wn.k === 'n' && wn.i === CA.workOf(M, hidB) && wn.ids.length === NEIGH_K + 1 && fStats().n === NEIGH_K + 1 && st.picked === -1 && /^A work and its \d+ nearest$/.test($('fx-kick').textContent) && st.treat.length === 1, wn && [M.ID[wn.i], fStats().n, hB && hB.kind, wn.i === CA.workOf(M, hidB), wn.ids.length, st.picked, $('fx-kick').textContent, st.treat.length]);
  setF('work', 'card'); commit({ where: null, what: null }, {});
  // 5. Shift-drag draws a box
  pointerOn(glc, 'pointerdown', st.view.ox - 60, st.view.oy - 50, { shiftKey: true }); pointerOn(glc, 'pointermove', st.view.ox + 40, st.view.oy + 30, { shiftKey: true });
  draw(); const dragTreat = st.treat.map((t) => t.of).join();
  pointerOn(glc, 'pointerup', st.view.ox + 40, st.view.oy + 30, { shiftKey: true });
  await frame2();
  const bw = st.focus.where;
  ok('Shift-drag draws a box: the where, counted the long way, the camera unmoved', bw && bw.k === 'b' && fStats().n === countIn(bw.B, st.win) && Math.abs(st.view.k - 4) < 1e-9 && dragTreat === 'drag', bw && [fStats().n, countIn(bw.B, st.win), dragTreat]);
  // 6. the story (the phrase narrows the place); its counts from the fixture
  st.selfTesting = true;
  if (COMPASS) { try { await compassCore(); } catch (e) { /* reported below */ }
    ok('the compass loads (its module and its data)', !!core && core.data.phrases.length > 3000, core && core.data.phrases.length); }
  setF('phr', 'narrow');
  const S1 = await window.atlasStory(), sn = (k) => S1.find((s) => s.step.startsWith(k));
  okFx('story: whole map ' + int(FX.whole) + '; the region ' + int(FX.region), sn('01').n === FX.whole && sn('02').n === FX.region && /^r0\|$/.test(sn('02').key), S1.map((s) => s.n).join(' '));
  okFx('story (narrow): “designers” in the region ' + FX.narrow + ', the title one sentence', sn('03').n === FX.narrow && sn('03').title === FX.title && !sn('03').ask, [sn('03').n, sn('03').title]);
  okFx('story: a box replaces the region, the phrase stays: ' + FX.box + ' of the box’s ' + FX.boxAlone, sn('04').n === FX.box && sn('04').boxAlone === FX.boxAlone && sn('04').key.startsWith('b') && /\|q|\|p/.test(sn('04').key), [sn('04').n, sn('04').boxAlone, sn('04').key]);
  okFx('story: Back undoes the box (' + FX.narrow + '), Forward brings it back (' + FX.box + ')', sn('05 ').n === FX.narrow && sn('05b').n === FX.box, [sn('05 ').n, sn('05b').n]);
  okFx('story: a time lens filters every count, never the focus: ' + FX.lens.join(', ') + ' in the last six months', sn('06').region === FX.lens[0] && sn('06').phrase === FX.lens[1] && sn('06').n === FX.lens[2] && sn('06').key === sn('05 ').key, [sn('06').region, sn('06').phrase, sn('06').n]);
  ok('story: with a time range on, the tag says how many of the focus\'s works fall in it (a bare “0 works” was confusing)', / of [\d,]+ works? in /.test(sn('06').tag) && !/ in /.test(sn('05 ').tag), [sn('05 ').tag, sn('06').tag]);
  ok('the tag count: none in the range says none of the whole, all in range or no range keeps the plain count', (() => { const keep = st.win.slice(); st.win[0] = Math.max(0, LASTM - 2); const a = tagCount({ n: 0, nAll: 14 }), b = tagCount({ n: 14, nAll: 14 }); st.win[0] = keep[0]; st.win[1] = keep[1]; return /^None of 14 works in /.test(a) && b === '14 works'; })(), '');
  ok('story: at most one focus treatment at every step, and one tag', S1.every((s) => s.treat.length <= 1) && S1.slice(1).every((s) => s.treat.length === 1), S1.map((s) => s.treat.join('+')).join(' '));
  setF('phr', 'replace'); const S2 = await window.atlasStory(), sr = (k) => S2.find((s) => s.step.startsWith(k));
  okFx('phrase switch, replace: the phrase on the whole map (' + FX.phrase + '), “Only in” offered, then ' + FX.narrow, sr('03 ').n === FX.phrase && sr('03 ').offer && sr('03 ').key.startsWith('|') && sr('03c').n === FX.narrow && sr('04').n === FX.box, S2.map((s) => s.step.slice(0, 3) + ' ' + s.n).join(', '));
  setF('phr', 'ask'); forgetAsk(); const S3 = await window.atlasStory(), sa = (k) => S3.find((s) => s.step.startsWith(k));
  const askedOnce = sa('03 ').ask && sa('03b') && sa('03b').n === FX.phrase && askRule === 'replace';
  commit({ where: { k: 'r', id: STORY.region, how: 'map' }, what: null }, {}); setWhat({ k: 'p', t: VKEY.get(STORY.phrase), how: 'find' }); await frame2();
  okFx('phrase switch, ask once: a question the first time, the answer kept for the session', askedOnce && !st.ask && !st.focus.where && fStats().n === FX.phrase && !!st.offer, [sa('03 ').ask, askRule, fStats().n]);
  forgetAsk(); setF('phr', FDEF.phr);
  // 8. three treatments, each one only; no pink, no yellow box
  const T = VKEY.get(STORY.phrase);
  commit({ where: { k: 'r', id: STORY.region, how: 'map' }, what: { k: 'p', t: T, how: 'find' } }, {}); st.view = clampV({ ...homeView(st.view.W, st.view.H), k: 2.2, cx: 0.61, cy: 0.66 }); draw(); await frame2();
  const sigs = {};
  for (const m of ['dim', 'outline', 'halo']) {
    setF('draw', m); draw(); sigs[m] = pixSig();
    ok('draw the focus, ' + m + ': one treatment, one tag, its dots in the side colours', st.treat.length === 1 && st.treat[0].kind === m && st.tagRect && st.focusDrawn > 0 && pixCount([234, 118, 203], 18) === 0 && pixCount([249, 226, 175], 6) === 0, [st.treat.map((t) => t.kind).join(), st.focusDrawn]);
  }
  ok('the three treatments draw differently', new Set(Object.values(sigs)).size === 3);
  commit({ where: null, what: { k: 'p', t: T, how: 'find' } }, {});
  for (const m of ['dim', 'outline', 'halo']) { setF('draw', m); draw(); }
  ok('a what alone: the dots themselves are the focus (no outline shape)', st.treat.length === 1 && st.treat[0].shape === 'dots' && st.focusDrawn > 0, st.treat);
  setF('draw', 'dim');
  ok('one focus only: at most one focus treatment was ever drawn', st.treatMax <= 1, st.treatMax);
  // 10. lenses filter, never focus
  commit({ where: { k: 'r', id: STORY.region, how: 'map' }, what: null }, {});
  const fk0 = focusKey(st.focus), atH = hist.at;
  const preset = (k) => SRC_PRESETS.find((p) => p.key === k).units;
  setSources(preset('research')); const nR = fStats().n; setSources([]);
  const chipText = (k) => { const c = $('chips').querySelector('[data-chip="' + k + '"]'); return c ? c.textContent : ''; };
  setSources([SRC.byKey.get('chi')]); const nC = fStats().n, chiChip = chipText('src'); setSources([]);
  setWindow([NM - 6, LASTM]); const chip = chipText('time'), strip = $('win-text').textContent; setWindow([0, LASTM]);
  /* the time chip names the strip's range in short words ("Jun to Nov 2026"); the strip spells it out ("Jun 2026 to Nov 2026 (6 months)") */
  okFx('lenses: research only ' + int(FX.research) + ' of ' + int(FX.region) + '; CHI only (its chip says so); the time chip names the strip\u2019s range; the focus and the trail unchanged', nR === FX.research && nC > 0 && nC < FX.region && chiChip === 'CHI only' && chip === winShort([NM - 6, LASTM]) && strip.startsWith(monthName(NM - 6)) && strip.includes(monthName(LASTM)) && focusKey(st.focus) === fk0 && hist.at === atH, [nR, nC, chiChip, chip, strip]);
  // 10b. the sources filter: any set of sources, every count recomputed the long way
  { commit({ where: null, what: null }, {}); setWindow([NM - 6, LASTM]);
    const names = ['CHI', 'UIST'], two = SRC.units.map((u, k) => k).filter((k) => names.includes(SRC.units[k].label));
    stopFly(); st.view = homeView(st.view.W, st.view.H); draw();   // the whole map: zoomed in, the Focus tab counts the view
    setSources(two, 'self test'); await frame2();
    /* the long way: an item whose source, year dropped, is CHI or UIST; a preprint counts as its paper; in the window
       when either of the two appeared in it */
    const nameOf = (i) => D.sources[IT.s[i]].replace(/\s+online$/, '').replace(/\s+\d{4}$/, ''), inWin = (i) => IT.mo[i] >= NM - 6;
    const lit = new Set(), win = new Set();
    for (let i = 0; i < N; i++) if (names.includes(nameOf(i))) { const v = M.TWOF[i] >= 0 ? M.TWOF[i] : i; lit.add(v); }
    for (const v of lit) if (inWin(v) || (M.TWON[v] >= 0 && inWin(M.TWON[v]))) win.add(v);
    const faded = (() => { let n = 0; for (let k = 0; k < ND; k++) if (dotAttr[4 * k + 1] === 1 && !lit.has(ORDER[k])) n++; return n; })(), outside = ORDER.filter((v) => !lit.has(v)).length;
    const fxCount = $('fx-count') ? $('fx-count').textContent : '';   // the Focus tab's count line, before the Filters tab takes the panel
    $('tab-sources').click(); await frame2();   // the sources list is the panel's Filters tab
    const pop = st.tab === 'sources' ? $('scroll').querySelector('.srcl') : null, rowN = (sel) => { const r = pop && pop.querySelector(sel); return r ? +r.querySelector('.n').textContent.replace(/,/g, '') : -1; };
    const chi = SRC.byKey.get('chi'), uist = SRC.byKey.get('uist'), papers = SRC_KINDS.find((K) => K.kind === 1).units;
    const longN = (units) => { const set = new Set(units.flatMap((k) => SRC.units[k].srcs)), out = new Set(); for (let i = 0; i < N; i++) if (set.has(IT.s[i])) { const v = M.TWOF[i] >= 0 ? M.TWOF[i] : i; if (inWin(v) || (M.TWON[v] >= 0 && inWin(M.TWON[v]))) out.add(v); } return out.size; };
    const checked = [...pop.querySelectorAll('.srcl-row')].filter((r) => r.querySelector('input').checked).map((r) => r.dataset.units).sort().join(' ');
    const half = [...pop.querySelectorAll('.srcl-row')].filter((r) => r.querySelector('input').indeterminate).map((r) => r.dataset.units);
    ok('sources: CHI and UIST only, ' + int(win.size) + ' works in the last six months, counted the long way; the chip, the count line, the list and the faded dots agree',
      fStats().n === win.size && fStats().mapN === win.size && chipText('src') === 'CHI and UIST only' && /CHI and UIST/.test($('legend').textContent) && new RegExp(int(win.size).replace(',', '\\,') + ' works').test(fxCount) &&
      rowN('[data-units="' + chi + '"]') === longN([chi]) && rowN('[data-units="' + uist + '"]') === longN([uist]) && rowN('[data-units="' + papers.join(',') + '"]') === longN(papers) &&
      checked === [String(chi), String(uist)].sort().join(' ') && half.slice().sort().join(' ') === [papers.join(','), normUnits(SRC_PRESETS.find((q) => q.key === 'venues').units).join(',')].sort().join(' ') && faded === outside,   // half checked: Papers and Venues, the two rows that hold CHI and UIST
      { n: fStats().n, long: win.size, chip: chipText('src'), chiRow: rowN('[data-units="' + chi + '"]'), papers: [rowN('[data-units="' + papers.join(',') + '"]'), longN(papers)], checked, half, faded, outside });
    // a checkbox adds a source; a kind's box takes all of it in, then out; a preset sets the list
    const hn = SRC.byKey.get('news'), cb = (units) => pop.querySelector('.srcl-row[data-units="' + units + '"] input');
    cb(String(hn)).click(); const three = srcWords(), n3 = fStats().n;
    cb(papers.join(',')).click(); const allPapers = srcIdx().filter((k) => papers.includes(k)).length;
    cb(papers.join(',')).click(); const noPapers = srcIdx().join(',');
    pop.querySelector('.srcp[data-preset="builders"]').click(); const pods = srcWords(), podOn = pop.querySelector('.srcp[data-preset="builders"]').getAttribute('aria-pressed');
    const pres = [...pop.querySelectorAll('.srcp')].map((x) => x.dataset.preset).join(',');
    ok('sources: a checkbox adds Hacker News, a kind takes all its sources in and out, a preset sets the list; the presets are one level (All, Researchers, AI builders)', three === 'CHI, UIST and Hacker News' && n3 === win.size + longN([hn]) && allPapers === papers.length && noPapers === String(hn) && pods === 'AI builders' && podOn === 'true' && pres === 'all,research,builders',
      [three, n3, win.size + longN([hn]), allPapers, noPapers, pods, podOn, pres]);
    /* the list was painted in place through all of it (the tab is not drawn again under the visitor's pointer) */
    ok('sources: the Filters tab kept the same list through the clicks, its boxes painted in place', $('scroll').querySelector('.srcl') === pop && st.tab === 'sources', st.tab);
    setTab('focus', true); renderPanel(); setWindow([0, LASTM]);
    // picks under the filter: every pick from the filter; a place with fewer than 3 says so
    setSources(two); let few = null, many = null;
    for (const c of CL) { const P = picksOf({ where: { k: 'c', id: c.id }, what: null }); if (!few && P.length < 3) few = c.id; if (!many && P.length >= 3) many = c.id; if (few != null && many != null) break; }
    commit({ where: { k: 'c', id: many, how: 'map' }, what: null }, {}); await frame2();
    const rows = [...document.querySelectorAll('#fx-picks-list .pick')].map((li) => ID_INDEX.get(li.dataset.id)), lm = lensMask();
    const headOk = /from CHI and UIST/.test(($('fx-picks') || {}).textContent || '');
    commit({ where: { k: 'c', id: few, how: 'map' }, what: null }, {}); await frame2();
    const fewEl = $('fx-picks-few'), fewN = document.querySelectorAll('#fx-picks-list .pick').length;
    ok('sources: a place picks again among CHI and UIST (3 to 5, all from them); one with fewer than 3 says so plainly, in one sentence that counts its picks', rows.length >= 3 && rows.length <= 5 && rows.every((i) => lm[i] && lit.has(i)) && headOk && few != null && !!fewEl && fewN < 3 && /^(Only \d+ picks?|No picks|No works) here from CHI and UIST\.$/.test(fewEl.textContent) && (fewN ? /^Only \d+/.test(fewEl.textContent) && +/\d+/.exec(fewEl.textContent)[0] === fewN : !/^Only/.test(fewEl.textContent)),
      [rows.length, headOk, few, fewEl && fewEl.textContent, fewN]);
    // one source alone: one pick per job, all from that source (the most upvoted first, then the closest and a new one)
    const hnC = new Float64Array(CL.length); for (const v of ORDER) if (M.STR[v] === 3) hnC[M.C[v]]++;
    const hnPlace = hnC.indexOf(Math.max(...hnC));
    setSources([hn]); commit({ where: { k: 'c', id: hnPlace, how: 'map' }, what: null }, {}); await frame2();
    const hnPicks = picksOf(st.focus);
    ok('sources: Hacker News alone: the place’s picks are Hacker News stories, one per job, the most upvoted first', hnPicks.length >= 2 && hnPicks.every((p) => M.STR[p.i] === 3) && hnPicks[0].job === 'most' && /^Most upvoted Hacker News story among these works: /.test(hnPicks[0].reason)
      && ['most', 'closest', 'new and strong', 'new here'].every((j) => hnPicks.filter((p) => p.job === j).length <= 1), hnPicks.map((p) => p.job + ': ' + p.reason));
    // find follows the filter: works from the filter only, and its counts
    setSources(two); findEl.value = 'CHI 2026'; openList(); const fw = shownRows.filter((e) => e.work != null);
    const hnT = titleOf(ORDER.find((v) => M.STR[v] === 3)).split(/\s+/).slice(0, 3).join(' '); findEl.value = hnT; openList(); const hnHits = shownRows.filter((e) => e.work != null && M.STR[e.work] === 3).length; closeList(); findEl.value = '';
    ok('sources: find lists works from the filter only', fw.length > 0 && fw.every((e) => lm[e.work]) && hnHits === 0, [fw.length, hnT, hnHits]);
    // the address: #src=chi,uist round trip; a group's key stands for its sources; an older side still opens
    const keep = { jig: st.jig, panel: st.panel, view: { ...st.view } };
    writeHash(); const hs = location.hash; setSources([]); applyHash(hs); await frame2(); const back = srcIdx().join(',');
    setSources(SRC.dishes.find((d) => d.key === 'aie').units); writeHash(); const haie = location.hash; setSources([]); applyHash(haie); const aieBack = srcIdx().length;
    applyHash('#in=0&sd=r'); const old = srcWords(); applyHash('#in=0&src=podcasts'); const podA = srcWords();
    setSources([]); commit({ where: null, what: null }, {}); setJigOpen(keep.jig); setPanelOpen(keep.panel); st.view = keep.view; draw();
    ok('sources: the address round trip (#src=chi,uist), a group key for all of a group (#src=aie), an older side (#sd=r)', /[#&]src=chi,uist(&|$)/.test(hs) && back === two.join(',') && /[#&]src=aie(&|$)/.test(haie) && aieBack === SRC.dishes.find((d) => d.key === 'aie').units.length && old === 'researchers' && podA === 'podcasts',
      [hs, back, haie, aieBack, old, podA]); }
  // 11. Back and Forward
  commit({ where: null, what: null }, {}); activate({ kind: 'r', id: 3 }); setWhat({ k: 'p', t: T, how: 'find' }); await frame2();
  const kA = focusKey(st.focus);
  $('f-back').click(); await histWait(); const kB = focusKey(st.focus);
  mapEl.dispatchEvent(new KeyboardEvent('keydown', { key: ']', bubbles: true })); await histWait(); const kC = focusKey(st.focus);
  history.back(); await histWait(); const kD = focusKey(st.focus);
  ok('Back and Forward: the button, the ] key and the browser’s Back walk every focus change', kB === 'r3|' && kC === kA && kD === 'r3|' && /pl=r/.test(location.hash), [kA, kB, kC, kD]);
  // 12. the deepest zoom
  commit({ where: null, what: null }, {}); stopFly();
  const dens = TERMS[0];
  st.view = clampV({ ...st.view, k: K_MAX, cx: dens[1], cy: dens[2] }); draw(); await frame2();
  const titles = new Set(); for (const i of ORDER) titles.add(titleOf(i));
  const drawnTexts = st.drawn.map((L) => (L.kind === 't' ? termText(L.id) : L.kind === 'r' ? REG[L.id].name : ''));
  // (titles beside their dots are on when zoomed in, the jig's ti; a title is never a word, and none shows with ti off)
  const ztN = st.drawn.filter((L) => L.kind === 'zt').length; setJ('ti', false); draw(); const ztOff = st.drawn.filter((L) => L.kind === 'zt').length; setJ('ti', true); draw();
  ok('at the deepest zoom without a place, titles come only beside their dots (the jig\u2019s titles when zoomed in), never as words; none with the switch off', st.drawn.every((L) => ['t', 'r', 'm', 'zt'].includes(L.kind)) && !drawnTexts.some((t) => t.length > 30 && titles.has(t)) && ztN > 0 && ztOff === 0, { drawn: st.drawn.length, ztN, ztOff });
  st.view = homeView(st.view.W, st.view.H); draw(); await frame2();
  // 13. every jig control changes the picture
  const ALT = { pal: 'blue', r: 2.4, emph: 0.1, smooth: 'strong', lean: true, leanS: 0.2, fog: false, lev: 8, ld: 0.3, marks: true, ti: false };
  for (const k of Object.keys(JDEF)) {
    st.view = ['emph', 'r', 'pal'].includes(k) ? clampV({ ...homeView(st.view.W, st.view.H), k: 4 }) : k === 'ti' ? clampV({ ...homeView(st.view.W, st.view.H), k: 16, cx: 0.62, cy: 0.45 }) : homeView(st.view.W, st.view.H);
    applyJ(k === 'leanS' ? { ...JDEF, lean: true } : JDEF); draw(); const a = pixSig();
    setJ(k, ALT[k] === JDEF[k] ? (typeof ALT[k] === 'boolean' ? !ALT[k] : ALT[k]) : ALT[k]); draw(); draw(); const b = pixSig();
    ok('jig: ' + k + ' changes the map', a !== b);
  }
  applyJ(JDEF);
  ok('six palettes', Object.keys(PALETTES).length === 6);
  ok('the jig: a Focus (to feel) section with four switches (no compare), sections fold', $('jig-focus') && !$('f-cmp') && ['wc', 'phr', 'work', 'draw'].every((k) => $('f-' + k) && $('f-' + k).children.length === FOK[k].length) && document.querySelectorAll('.jig-sec > h3 button[aria-expanded]').length >= 6);
  // 14. time modes
  setTM('tm', 'decay'); await frame2(); ok('decay mode (its chip says Recency)', /half-life/.test($('win-text').textContent) && !$('hl').hidden && /Recency/.test(($('chips').querySelector('[data-chip="time"]') || {}).textContent || ''));
  setTM('tm', 'q'); await frame2(); ok('quarters mode', !qsEl.hidden && qsEl.children.length === 8);
  setTM('tm', 'win'); setWindow([12, LASTM]); await frame2(); ok('window mode', $('win-text').textContent.startsWith('Jan 2026'));
  setWindow([0, LASTM]);
  // 15. a word click: place opens the cluster under the word, spot opens the works under it
  draw();
  const tj = st.drawn.find((L) => L.kind === 't');
  if (tj) {
    commit({ where: null, what: null }, {}); setF('wc', 'place');
    activate({ kind: 't', id: tj.id }); stopFly();
    const wc0 = wordCluster(tj.id);
    ok('wc=place: a word opens the cluster under it and sets no phrase', st.focus.where && st.focus.where.k === 'c' && st.focus.where.id === wc0.c && !st.focus.what && focusChips() === 1, [focusKey(st.focus), clusterName(wc0.c, 30)]);
    setF('wc', 'spot'); commit({ where: null, what: null }, {});
    activate({ kind: 't', id: tj.id }); stopFly();
    const on = st.focus.where && st.focus.where.k === 's' && st.focus.where.j === tj.id && !st.focus.what && fStats().nAll === spotWhere(tj.id).ids.length && focusChips() === 1;
    activate({ kind: 't', id: tj.id }); stopFly();
    ok('wc=spot (default): a word opens its spot (a chip in the row over the map); a second click closes it', on && isEmpty(st.focus), [termText(tj.id), spotWhere(tj.id).ids.length]);
  } else ok('wc=place and wc=spot: a click on a word', false, 'skipped: no word is drawn');
  let spotOff = 0; for (let j = 0; j < TN; j++) if (spotWhere(j).ids.length !== TERMS[j][3]) spotOff++;
  ok('a spot holds the works the tooltip counts (all ' + int(TN) + ' words, 1% may differ by rounding)', spotOff <= TN * 0.01, spotOff + ' differ');
  const jCT = TERMS.findIndex((q) => VOC[q[0]][0] === 'chain of thought'), c12b = codeToId.get('12b');
  st.view = homeView(st.view.W, st.view.H);
  setF('wc', 'spot'); commit({ where: { k: 'c', id: c12b, how: 'map' }, what: null }, {});
  activate({ kind: 't', id: jCT }); stopFly(); draw(); await frame2();
  const ctW = spotWhere(jCT).ids, ctT = $('fx-title') ? $('fx-title').textContent : '';
  okFx('wc=spot: “chain of thought” with 12b open opens the works under the word, named PHRASE near PLACE', st.focus.where.k === 's' && !st.focus.what && fStats().nAll === ctW.length && ctW.length === TERMS[jCT][3] && ctT === phDisp(TERMS[jCT][0]) + ' near ' + spotPlace(jCT) + ': ' + fmtW(fStats().n) + (fStats().n === 1 ? ' work' : ' works'), [ctT]);
  goHist(-1); await histWait();
  okFx('wc=spot: Back returns to 12b', focusKey(st.focus) === 'c' + c12b + '|', focusKey(st.focus));
  setF('wc', 'place'); commit({ where: { k: 'c', id: c12b, how: 'map' }, what: null }, {});
  activate({ kind: 't', id: jCT }); stopFly();
  const ctC = wordCluster(jCT).c;
  okFx('wc=place: “chain of thought” with 12b open opens the cluster under the word, no phrase', st.focus.where.k === 'c' && st.focus.where.id === ctC && ctC !== c12b && !st.focus.what, clusterName(ctC, 40));
  const jTR = TERMS.findIndex((q, j) => VOC[q[0]][0] === 'transparency' && CL[spotCluster(j)].code === '11c');
  setF('wc', 'spot'); commit({ where: null, what: null }, {}); st.view = homeView(st.view.W, st.view.H);
  activate({ kind: 't', id: jTR }); stopFly(); st.view = homeView(st.view.W, st.view.H); draw(); await frame2(); draw();
  const trO = otherSpots(st.focus.where), trChips = document.querySelectorAll('#fx-spots .chip').length;
  ok('wc=spot: “transparency” in Games and play lists its other spots and marks them on the map', jTR >= 0 && trO.length >= 1 && trChips === trO.length && /^[\d,]+ of the [\d,]+ works that say “transparency” (is|are) here\. It also comes up near:/.test($('fx-spots').textContent) && st.drawn.filter((L) => L.kind === 'sp').length >= 1, [trO.length, trChips, st.drawn.filter((L) => L.kind === 'sp').length]);
  const trTitles = st.titles.filter((t) => t.grp === 'focus').length, trN = Math.min(TITLE_N, calloutWorks(st.focus).length);
  activate({ kind: 'sp', id: trO[0] }); stopFly();
  ok('a dashed ring hops to that spot (it replaces the focus)', st.focus.where.k === 's' && st.focus.where.j === trO[0] && !st.focus.what, focusKey(st.focus));
  ok('titles in place for a spot of a few works: at most 5, the panel’s first', trTitles >= 1 && trTitles <= trN, [trTitles, trN]);
  const jBig = TERMS.findIndex((q) => q[3] >= 100);
  commit({ where: spotWhere(jBig, 'map'), what: null }, {}); st.view = fitTo(whereFrame(st.focus.where), 0.9); draw(); await frame2(); draw();
  const bigIv = window.atlasInv().find((r) => r.rule === 'titles in place');
  ok('a spot of ' + int(spotWhere(jBig).ids.length) + ' works: 1 to 5 titles of its own, clear of each other and the tag', st.titles.filter((t) => t.grp === 'focus').length >= 1 && st.titles.filter((t) => t.grp === 'focus').length <= TITLE_N && bigIv && bigIv.pass === true, [st.titles.length, bigIv && bigIv.detail]);
  // titles stay in place through a zoom (v3 hid them while the zoom moved; here they cost nothing): each keeps its side
  { const before = new Map(st.titles.map((t) => [t.i, t.side])); const v1 = st.view; let kept = true, n1 = 0;
    for (const f of [1.08, 1.08, 1 / 1.08]) { st.view = zoomAround(st.view, f, st.view.ox, st.view.oy); draw(); n1 += st.titles.length; for (const t of st.titles) if (before.has(t.i) && before.get(t.i) !== t.side) kept = false; }
    ok('titles stay through a zoom, each on its side (no frame drops them)', n1 >= 3 && kept, n1); st.view = v1; draw(); }
  setF('wc', FDEF.wc); commit({ where: null, what: null }, {}); st.view = homeView(st.view.W, st.view.H); draw();
  // 15f. the lens: the overlay only; Shift + scroll resizes it; a title pins its work; Esc closes the latest
  {
    commit({ where: null, what: null }, {}); st.view = clampV({ ...homeView(st.view.W, st.view.H), k: 4 }); draw(); await frame2();
    setTool('lens'); LP.held = false; await wait(400); const d2 = dotOnScreen(), f0 = frames.length;
    pointerOn(glc, 'pointermove', d2[1], d2[2], { buttons: 0 }); await frame2();
    const s1 = LP.stats, hits1 = LP.hits.length, r0 = LP.R, f1 = frames.length;
    glc.dispatchEvent(new WheelEvent('wheel', { deltaY: -120, shiftKey: true, bubbles: true, cancelable: true, clientX: cr.left + d2[1], clientY: cr.top + d2[2] }));
    const grew = LP.R > r0, kSame = Math.abs(st.view.k - 4) < 1e-9;
    const b = LP.hits[0] && LP.hits[0].box, want = LP.hits[0] && LP.hits[0].i, bx8 = b && (LP.hits[0].link && LP.hits[0].side < 0 ? b.x + b.w - 8 : b.x + 8);   // on the title, off its link mark (a left column's is at its left end)
    if (b) { pointerOn(glc, 'pointermove', bx8, b.y + b.h / 2, { buttons: 0 }); pointerOn(glc, 'pointerdown', bx8, b.y + b.h / 2); pointerOn(glc, 'pointerup', bx8, b.y + b.h / 2); await frame2(); }
    ok('the lens: lists the works under it, a count and split under the rim; Shift + scroll resizes it, not the map; moving it never draws the map; a title pins its work',
      s1 && s1.n >= 1 && hits1 >= 1 && grew && kSame && st.picked === want && f1 === f0 && ovSig() > 0, [s1 && s1.n, hits1, r0, LP.R, M.ID[want], M.ID[st.picked], f1 - f0]);
    // a rim title's link mark: a plain click opens that work's link in a new tab (window.open stubbed); the pinned work
    // and the lens stay as they were
    { await frame2(); const hl = LP.hits.find((h) => h.link && h.i !== want), opened = [], realOpen = window.open, held0 = LP.held, on0 = LP.on;
      window.open = (...a) => { opened.push(a); return null; };
      try { if (hl) { const L = hl.link, x = L.x + L.w / 2, y = L.y + L.h / 2; pointerOn(glc, 'pointermove', x, y, { buttons: 0 }); pointerOn(glc, 'pointerdown', x, y); pointerOn(glc, 'pointerup', x, y); glc.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); } await frame2(); } finally { window.open = realOpen; }
      ok('the lens: a click on a rim title’s link mark opens its link in a new tab; the pin and the lens stay', !!hl && opened.length === 1 && opened[0][0] === urlOf(hl.i) && /noopener/.test(opened[0][2] || '') && st.picked === want && LP.on === on0 && LP.held === held0,
        { mark: hl && M.ID[hl.i], opened: opened.map((a) => a[0]), picked: M.ID[st.picked], held: [held0, LP.held] }); }
    // with the lens up, Cmd-click (Ctrl-click off a Mac) on a dot that is not under one of its titles opens that dot's link too
    { let wd = null; const vv = st.view;
      for (const i of ORDER) { if (!hasUrl(i) || i === st.picked) continue; const x = VX(vv, M.X[i]), y = VY(vv, M.Y[i]); if (x < 60 || x > vv.W - 60 || y < 60 || y > vv.H - 60 || loupeHit(x + 1, y + 1) >= 0 || ringHit(x + 1, y + 1)) continue; const h = hitAt(x + 1, y + 1); if (h && h.kind === 'i' && h.id === i) { wd = [i, x, y]; break; } }
      const opened = [], realOpen = window.open, mod = ON_MAC ? { metaKey: true } : { ctrlKey: true }, pk0 = st.picked, held0 = LP.held;
      window.open = (...a) => { opened.push(a); return null; };
      try { if (wd) { pointerOn(glc, 'pointerdown', wd[1] + 1, wd[2] + 1, mod); pointerOn(glc, 'pointerup', wd[1] + 1, wd[2] + 1, mod); glc.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); } await frame2(); } finally { window.open = realOpen; }
      ok('the lens up: ' + (ON_MAC ? 'Cmd' : 'Ctrl') + '-click on a dot opens its link in a new tab; the pin and the lens stay', !!wd && opened.length === 1 && opened[0][0] === urlOf(wd[0]) && st.picked === pk0 && LP.on && LP.held === held0, { dot: wd && M.ID[wd[0]], opened: opened.map((a) => a[0]) }); }
    const esc = () => mapEl.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    esc(); const afterOne = [st.picked, LP.on]; esc(); const afterTwo = [st.picked, LP.on];
    ok('Esc closes the latest opened thing: the pinned card first, then the lens', afterOne[0] === -1 && afterOne[1] === true && afterTwo[1] === false, [afterOne, afterTwo]);
    setTool('lens'); const k1 = st.view.k;
    glc.dispatchEvent(new WheelEvent('wheel', { deltaY: -120, bubbles: true, cancelable: true, clientX: cr.left + d2[1], clientY: cr.top + d2[2] }));
    ok('with the lens open, a plain scroll zooms the map', st.view.k > k1, [k1, st.view.k]);
    pick(-1); setTool('pan'); stopFly(); draw();
  }
  // 16. the compass (a build with it on)
  if (COMPASS) {
  await jevCompassHook('agents that write code'); await frame2();
  ok('compass hook: the compass fills the what, its rings in the Focus panel', st.tab === 'focus' && cx.on && st.focus.what && st.focus.what.cmp && !!$('fx-rings') && compassSlot.dataset.hook === 'jev-compass', [st.tab, cx.on, cx.status, focusKey(st.focus)]);
  if (core) {
    commit({ where: null, what: null }, {});
    await askCompass('multiplayer agents'); st.view = homeView(st.view.W, st.view.H); stopFly(); flyToCompass(); await wait(420); draw();
    ok('compass: multiplayer agents is the what; rings, a pin, rings in the Focus panel', cx.on && cx.res && cx.res.inner.length > 0 && !!cx.pin && st.tab === 'focus' && st.focus.what && st.focus.what.cmp && !!$('fx-rings'), cx.res && [cx.res.from, cx.res.inner.length, cx.res.middle.length]);
    ok('compass: ring phrases marked on the map', st.drawn.some((L) => L.kind === 'cp'), st.drawn.filter((L) => L.kind === 'cp').length);
    const mid = cx.res.middle, near20 = new Set(mid.slice(0, CMP_CAP[1]).map((e) => e.id)), hol = st.drawn.filter((L) => L.kind === 'cp' && L.ring);
    ok('compass: the middle ring is ordered by distance on the map, nearest first', mid.length > 20 && mid.every((e, n) => !n || e.d >= mid[n - 1].d), mid.slice(0, 3).map((e) => e.label + ' ' + (e.d || 0).toFixed(3)));
    setTab('compass', true); renderPanel();
    ok('compass: the hollow dots on the map are the 20 nearest, as the panel', hol.length > 0 && hol.every((L) => near20.has(L.id)) && document.querySelectorAll('#cmp-middle .cmp-chip').length === 20, [hol.length, document.querySelectorAll('#cmp-middle .cmp-chip').length]);
    setTab('focus', true); renderPanel();
    const W0 = compassWorks();
    ok('compass: the focus is the works carrying the term (by side)', W0.total > 0 && W0.total === fStats().nAll && document.querySelectorAll('#fx-rings .cmp-chip.mid').length === 20, [W0.sides[0].length, W0.sides[1].length, fStats().nAll]);
    const kc0 = cx.k, hopK = cx.res.inner[0].id, at0 = hist.at;
    hopTo(hopK); await frame2();
    ok('compass: a hop replaces the phrase (pin moves, trail grows, one more step)', cx.k === hopK && hopK !== kc0 && core.trail.length === 2 && st.focus.what.t === tOfK(hopK) && hist.at === at0 + 1, core.trail.map((c) => c.label));
    goHist(-1); await histWait();
    ok('compass: Back brings the term and its rings back', cx.on && cx.k === kc0 && st.focus.what && st.focus.what.t === tOfK(kc0) && !!$('fx-rings'));
    backTo(0); await frame2();
    ok('compass: the compass trail steps back', cx.k === kc0 && core.trail.length === 1);
    await askCompass('hacker news vibe coding'); await frame2();
    const fmh = fMask(st.focus); let hnAll = true, hnN = 0; for (let v = 0; v < N; v++) if (fmh[v]) { hnN++; if (M.L[v] !== 2) hnAll = false; }
    ok('compass: a named source wins (fixed chip, only its works in the focus)', cx.chips.some((c) => c.label === 'Hacker News') && st.focus.what.k === 'x' && hnN > 0 && hnAll, [hnN, cx.label]);
    closeCompass(); await frame2(); draw();
    ok('compass: close takes the what off, the pin and the rings go', !cx.on && !cx.pin && !st.focus.what && !st.drawn.some((L) => L.kind === 'cp'));
    stopFly(); st.view = homeView(st.view.W, st.view.H); draw(); await frame2();
    const vk = { ...st.view }, h0 = hist.at;
    findEl.focus(); findEl.value = 'agent collab'; findEl.dispatchEvent(new Event('input', { bubbles: true })); await wait(700);
    findEl.value = 'agent collaboration'; findEl.dispatchEvent(new Event('input', { bubbles: true })); await wait(800);
    ok('typing in find: the pause preview fills the panel but the map stays, one step', cx.on && cx.label === 'agent collaboration' && !fly && st.view.k === vk.k && st.view.cx === vk.cx && hist.at === h0 + 1, [cx.label, st.view.k, hist.at - h0]);
    findEl.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true }));
    await wait(700);
    ok('typing in find: Enter flies the map to the term', cx.on && vk.k === 1 && st.view.k >= 1.8 && (st.view.cx !== vk.cx || st.view.cy !== vk.cy), [vk.k, st.view.k.toFixed(2), cx.label]);
    findEl.blur(); closeCompass(); st.view = homeView(st.view.W, st.view.H); draw(); await frame2();
  }
  }
  st.selfTesting = false;
  // 17. dots
  st.view = homeView(st.view.W, st.view.H); commit({ where: null, what: null }, {}); pick(-1); draw(); await frame2();
  ok('no dots at the whole map (only fog, contours and words)', st.dotsDrawn === 0, st.dotsDrawn);
  const anyDot = ORDER.find((i) => { const x = VX(st.view, M.X[i]), y = VY(st.view, M.Y[i]); return x > st.view.ins.l + 60 && x < st.view.W - st.view.ins.r - 60 && y > 80 && y < st.view.H - st.view.ins.b - 40 && !st.drawn.some((L) => x >= L.box.x - 4 && x <= L.box.x + L.box.w + 4 && y >= L.box.y - 4 && y <= L.box.y + L.box.h + 4); });
  const hh = hitAt(VX(st.view, M.X[anyDot]), VY(st.view, M.Y[anyDot]));
  ok('a hidden dot is not hoverable at the whole map', !hh || hh.kind !== 'i', hh && hh.kind);
  st.view = clampV({ ...st.view, k: 1.25 }); draw(); const midN = st.dotsDrawn, midA = dotAlpha(1.25) * dotFade(1.25);
  st.view = clampV({ ...st.view, k: 1.6 }); draw(); const oneN = st.dotsDrawn;
  ok('dots fade in over the first zoom step', midN > 0 && oneN > 0 && midA > 0 && midA < dotAlpha(1.6) * dotFade(1.6) && dotFade(1.6) === 1, [midN, oneN, midA.toFixed(2)]);
  ok('dots grow on zoom (the jig’s grow on zoom)', dotRad(4) > dotRad(1.6) && (() => { const e = J.emph; J.emph = 0; const same = dotRad(4) === dotRad(1.6); J.emph = e; return same; })(), [dotRad(1.6).toFixed(2), dotRad(4).toFixed(2)]);
  st.view = homeView(st.view.W, st.view.H);
  commit({ where: null, what: { k: 'p', t: TERMS[0][0], how: 'map' } }, {}); draw(); await frame2();
  let litIn = 0; { const fm = fMask(st.focus), vr = [WX(st.view, -8), WY(st.view, -8), WX(st.view, st.view.W + 8), WY(st.view, st.view.H + 8)]; for (const i of ORDER) if (fm[i] && M.X[i] >= vr[0] && M.X[i] <= vr[2] && M.Y[i] >= vr[1] && M.Y[i] <= vr[3]) litIn++; }
  ok('the focus’s works show as dots at the whole map', st.focusDrawn === litIn && litIn > 0 && st.dotsDrawn === 0, [st.focusDrawn, litIn]);
  commit({ where: null, what: null }, {}); draw();
  const near = () => { draw(); const x = VX(st.view, M.X[anyDot]), y = VY(st.view, M.Y[anyDot]); return Array.from(glPixel(x, y)).join(); };
  const sig0 = near(); pick(anyDot); st.view = homeView(st.view.W, st.view.H); await frame2();
  const hp = hitAt(VX(st.view, M.X[anyDot]), VY(st.view, M.Y[anyDot]));
  ok('the pinned dot shows and answers hover at the whole map', near() !== sig0 && hp && hp.kind === 'i' && hp.id === anyDot, [M.ID[anyDot], hp && hp.kind]);
  pick(-1); draw();
  // 18. words
  st.view = homeView(st.view.W, st.view.H); draw();
  const perBand = BANDS.map((k, b) => placement(b).terms.length);
  ok('more words are placed at every zoom band', perBand.every((n, b) => !b || n > perBand[b - 1]), perBand.join(' '));
  const dw = [TERMS[0][1], TERMS[0][2]], inView = (k) => { st.view = clampV({ ...homeView(st.view.W, st.view.H), k, cx: dw[0], cy: dw[1] }); draw(); draw(); const v = st.view; return st.drawn.filter((L) => L.kind === 't' && L.box.x > v.ins.l && L.box.x < v.W - v.ins.r && L.box.y > v.ins.t && L.box.y < v.H - v.ins.b).length; };
  const deepN = [5, 11.4, 26].map(inView), bandN = [5, 11.4, 26].map((k) => placement(bandOf(k)).terms.length - placement(bandOf(k) - 1).terms.length);
  ok('a zoomed-in view stays labelled (words in view at zoom 5, 11.4 and 26 around the densest word; words new at each band)', deepN.every((n) => n >= 15) && bandN.every((n) => n > 0), [deepN.join(' '), bandN.join(' ')]);
  st.noFade = false; st.view = clampV({ ...homeView(st.view.W, st.view.H), k: 3.0, cx: dw[0], cy: dw[1] }); draw(); await wait(LFADE + 80); draw();
  st.view = clampV({ ...st.view, k: 3.6 }); draw();
  const fresh = st.drawn.filter((L) => L.kind === 't' && L.a < 1).length;
  await wait(LFADE + 120); draw();
  const after = st.drawn.filter((L) => L.kind === 't' && L.a < 1).length;
  ok('words that join at a band fade in, never pop', fresh > 0 && after === 0, [fresh, after]);
  // a pan rasters nothing: every word sprite is made once and only moves
  { st.view = clampV({ ...st.view, k: 3.6 }); draw(); await wait(300); draw(); const made0 = spriteStats.made, f0 = frames.length;
    for (let k = 0; k < 12; k++) { st.view = panPx(st.view, 6, 2); drawNow(2.5); }
    ok('a pan draws no new raster: words are sprites made once that only move', spriteStats.made - made0 <= 2 && frames.slice(f0).every((f) => !/ground|dots/.test(f[2])), [spriteStats.made - made0, frames.slice(f0).map((f) => f[2]).join(' ')]); }
  st.noFade = true;
  const lum = (c) => { const f = (u) => { u /= 255; return u <= 0.04045 ? u / 12.92 : Math.pow((u + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]); };
  const ratio = (a, b) => { const x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
  const T0 = terrain(); let fmax = 0; for (const a of T0.fogA) if (a > fmax) fmax = a;
  const bg = hex3(COL.mapbg), darkest = bg.map((u, n) => u + (COL.fog[n] - u) * fmax / 255);
  const light = TCOL[TONE.indexOf(Math.min(...TONE))], heavy = TCOL[TONE.indexOf(Math.max(...TONE))];
  const crF = ratio(rgbOf(light), darkest);
  st.contrast = { smallest: light, largest: heavy, onDarkestFog: +crF.toFixed(2) };
  ok('the smallest word’s ink is 4.5:1 or more on the darkest ground', crF >= 4.5 && rgbOf(light).join() === '90,84,70' && rgbOf(heavy).join() === '30,30,46', st.contrast);
  st.view = homeView(st.view.W, st.view.H); applyJ({ ...JDEF, lev: 0 }); draw();
  { const { w, h, px: img } = glRead(), diffs = [];
    for (let n = 0; n < 400 && diffs.length < 40; n++) {
      const x = st.view.ins.l + 20 + ((n * 97) % (st.view.W - st.view.ins.l - st.view.ins.r - 40)), y = st.view.ins.t + 20 + ((n * 61) % (st.view.H - st.view.ins.t - st.view.ins.b - 40));
      if (st.drawn.some((L) => x >= L.box.x - 8 && x <= L.box.x + L.box.w + 8 && y >= L.box.y - 8 && y <= L.box.y + L.box.h + 8)) continue;
      const o = 4 * ((h - 1 - Math.round(y * dpr)) * w + Math.round(x * dpr)), g = groundRGB(WX(st.view, x), WY(st.view, y));
      diffs.push(Math.max(Math.abs(img[o] - g[0]), Math.abs(img[o + 1] - g[1]), Math.abs(img[o + 2] - g[2])));
    }
    diffs.sort((p, q) => p - q);
    ok('the ground the GPU paints is the ground the code computes (the halos take it per pixel)', diffs.length >= 20 && diffs[Math.floor(diffs.length * 0.9)] <= 3, [diffs.length, diffs[diffs.length >> 1], diffs[Math.floor(diffs.length * 0.9)]]); }
  applyJ(JDEF);
  window.atlasApi.lightWorks([M.ID[ORDER[0]], M.ID[ORDER[1]]], 'test set'); await frame2();
  ok('atlasApi.lightWorks: the set is the what', st.focus.what && st.focus.what.k === 'x' && fStats().nAll === 2 && /test set/.test($('chips').textContent));
  commit({ where: null, what: null }, {});
  // 19. the address
  setJ('pal', 'red'); setJ('lean', true); setTM('tm', 'decay'); setF('draw', 'halo'); setF('phr', 'replace'); setSources(SRC_PRESETS.find((p) => p.key === 'builders').units);
  commit({ where: { k: 'c', id: 3, how: 'map' }, what: { k: 'p', t: T, how: 'find' } }, {}); setJigOpen(false);
  writeHash(); const h = location.hash, kH = focusKey(st.focus);
  applyJ(JDEF); applyF(FDEF); setTM('tm', 'win'); setSources([]); commit({ where: null, what: null }, { fromHist: true }); setJigOpen(true);
  applyHash(h); await frame2();
  ok('address round trip: the focus, a lens, the switches, the jig', J.pal === 'red' && J.lean && TM.tm === 'decay' && focusKey(st.focus) === kH && srcWords() === 'AI builders' && /src=builders/.test(h) && FJ.draw === 'halo' && FJ.phr === 'replace' && !st.jig && /pl=c/.test(h) && /l=p%3Adesigner/.test(h), h);
  ok('no page scroll with the jig closed', de.scrollWidth <= innerWidth && de.scrollHeight <= innerHeight);
  applyJ(JDEF); applyF(FDEF); setTM('tm', 'win'); setSources([]); setJigOpen(true); commit({ where: null, what: null }, {});
  st.view = homeView(st.view.W, st.view.H); draw(); writeHash();
  ok('at most one focus treatment was drawn at any time', st.treatMax <= 1, st.treatMax);
  // the region names, set as atlases set area names (italic serif capitals, no box): phrases first, never in the
  // chrome, gone by zoom 1.8, hover draws the outline, a click opens the region
  { const jig0 = st.jig, intro0 = st.intro; setJigOpen(false); setHover(null); await frame2();
    const regs = () => st.drawn.filter((L) => L.kind === 'r'), words = () => new Set(st.drawn.filter((L) => L.kind === 't').map((L) => termText(L.id)));
    const meets = (b, o) => b.x < o.x1 && o.x0 < b.x + b.w && b.y < o.y1 && o.y0 < b.y + b.h;
    const chrome = () => ['intro', 'legend', 'crumb', 'time', 'zoomctl', 'attrib'].map((id) => [id, chromeBox(id)]).filter(([, b]) => b).concat(st.chipBoxes.map((B) => ['chip', { x0: B[0], y0: B[1], x1: B[2], y1: B[3] }]));
    const clash = [], missing = [], counts = [], lgClash = []; let lgSeen = 0;
    for (const open of [true, false]) for (const k of [1, 1.3, 1.5]) {
      if (st.intro !== open) $('intro-x').click();
      st.view = clampV({ ...homeView(st.view.W, st.view.H), k }); draw(); await frame2(); draw();
      const at = (open ? 'intro open' : 'intro folded') + ', k ' + k, W = st.drawn.filter((L) => L.kind === 't'), R = regs();
      counts.push(at + ': ' + R.length);
      { const lg = $('legend').dataset.fold !== '2' && chromeBox('legend'), cr = chromeBox('crumb'); if (lg) lgSeen++; for (const [nm, b] of [['legend', lg], ['crumb', cr]]) if (b) for (const T of W) if (meets(T.box, b)) lgClash.push(at + ': ' + termText(T.id) + ' x ' + nm); }
      for (const L of R) {
        for (const [id, b] of chrome()) if (meets(L.box, b)) clash.push(at + ': ' + REG[L.id].name + ' x ' + id);
        for (const T of W) if (bigTerm(T.id) && meets(L.box, { x0: T.box.x + 2, y0: T.box.y + 2, x1: T.box.x + T.box.w - 2, y1: T.box.y + T.box.h - 2 })) clash.push(at + ': ' + REG[L.id].name + ' x ' + termText(T.id));
        for (const M2 of R) if (M2 !== L && meets(L.box, { x0: M2.box.x, y0: M2.box.y, x1: M2.box.x + M2.box.w, y1: M2.box.y + M2.box.h })) clash.push(at + ': ' + REG[L.id].name + ' x ' + REG[M2.id].name);
      }
      if (k === 1) { const w = words(); for (const t of ['claude code', 'LLMs', 'mental health', 'designers']) if (!w.has(t)) missing.push(at + ': ' + t); if (!w.has('students') && !w.has('children')) missing.push(at + ': students or children'); if (R.length < 9) missing.push(at + ': only ' + R.length + ' region names'); }
    }
    ok('region names: in a laptop window at the whole map and at zoom 1.3 and 1.5, intro open or folded, none over the intro, the legend, the wayfinding line, the time strip, the buttons, the maker line or a chip, none over one of the biggest phrases or another name', !clash.length && counts.every((c) => +c.split(': ')[1] > 0), { clash: clash.slice(0, 8), counts });
    for (const k of [3, 5]) for (const [fx, fy] of [[0.5, 0.5], [0.7, 0.3], [0.3, 0.7]]) {   // closer in, where the words are many, the map centred on a few spots
      st.view = clampV({ ...homeView(st.view.W, st.view.H), k }); st.view = clampV({ ...st.view, cx: WX(st.view, st.view.W * fx), cy: WY(st.view, st.view.H * fy) }); draw(); await frame2(); await wait(120); draw();   // the wayfinding line is painted at most every 100 ms
      const lg = $('legend').dataset.fold !== '2' && chromeBox('legend'), cr = chromeBox('crumb'); if (lg) lgSeen++;
      for (const [nm, b] of [['legend', lg], ['crumb', cr]]) if (b) for (const T of st.drawn.filter((L) => L.kind === 't')) if (meets(T.box, b)) lgClash.push('k ' + k + ' at ' + fx + ',' + fy + ': ' + termText(T.id) + ' x ' + nm);
    }
    ok('the map’s words keep out of the legend’s text and the wayfinding line: at the whole map and at zoom 1.3, 1.5, 3 and 5, intro open or folded, no word stands on either', !lgClash.length && lgSeen >= 6, { seen: lgSeen, clash: lgClash.slice(0, 8) });
    ok('phrases first: at the whole map in a laptop window, “claude code”, “LLMs”, “mental health”, “designers” and “students” or “children” all show, with 9 or more region names', !missing.length, missing);
    { const P = await window.atlasDo.regLand();
      ok('region names on their own land: at the whole map and at zoom 1.3 in a laptop window, intro open and folded, every name drawn has the middle of its box inside its own region’s outline and over the land, never in the empty paper', !P.bad.length && P.n >= 24 && P.views === 4, P.bad.length ? P.bad : P.rows.slice(0, 6)); }
    { const P = await window.atlasDo.regPan();
      ok('region names ride with the land: panned 200 px each way at zoom 1 and 1.3 (as far as the margin lets the map go), every name drawn before and after moved by exactly the map’s move (±0.5 px), none slid or jumped', !P.bad.length && P.compared >= 30 && P.cases.every((c) => !/map 0,0 /.test(c)), P); }
    const regInst = () => Lnow.list.filter((I) => I.kind === 'r' && I.a > 0.001);
    st.view = clampV({ ...homeView(st.view.W, st.view.H), k: 1.4 }); draw(); const a14 = regInst().map((I) => I.a);
    st.view = clampV({ ...homeView(st.view.W, st.view.H), k: 1.6 }); draw(); const a16 = regInst().map((I) => I.a);
    st.view = clampV({ ...homeView(st.view.W, st.view.H), k: 1.8 }); draw(); await frame2(); draw(); const n18 = regInst().length + regs().length;
    ok('region names hand over on zoom: full at 1.4, fading at 1.6, gone at 1.8', a14.length > 0 && a14.every((a) => a > 0.99) && a16.length > 0 && a16.every((a) => a > 0.2 && a < 0.8) && n18 === 0, { a14: a14.length, a16: a16.map((a) => +a.toFixed(2)).slice(0, 3), n18 });
    st.view = homeView(st.view.W, st.view.H); draw(); await frame2(); draw();
    const L0 = regs().sort((p, q) => REG[q.id].n - REG[p.id].n)[0], nm = L0 ? REG[L0.id].name : '';
    let hov = null, clicked = '';
    if (L0) {
      window.atlasDo.hoverLabel('r', nm); draw();
      const I = Lnow.list.find((q) => q.kind === 'r' && q.id === L0.id), rings = (REG[L0.id].rings || []).reduce((n, R) => n + R.length / 2, 0);
      const lines = st.sceneOps ? st.sceneOps.filter((o) => o.t === 'l' && o.hw === 0.65).length : -1;
      hov = { kind: st.hover && st.hover.kind, hot: mapEl.classList.contains('is-hot'), cursor: getComputedStyle(glc).cursor, ink: !!I && I.col === regCol(true), lines, rings, hit: L0.hit && [L0.hit.w, L0.hit.h, L0.box.w, L0.box.h] };
      setHover(null); draw();
      clicked = window.atlasDo.clickLabel('r', nm); stopFly(); await frame2();
    }
    ok('a region name: the pointer is a hand over it, hovered it turns ink and its region’s outline is drawn as thin ink lines; a click opens the region', hov && hov.kind === 'r' && hov.hot && hov.cursor === 'pointer' && hov.ink && hov.lines > 0 && hov.lines === hov.rings && st.focus.where && st.focus.where.k === 'r' && st.focus.where.id === L0.id, { nm, hov, clicked });
    ok('the region names’ serif is in: Source Serif 4 Italic loaded, the names measured in it', document.fonts.check(SERIF_FACE) && !!L0 && regionShape(L0.id).S.font.includes('Source Serif 4'), document.fonts.check(SERIF_FACE));
    commit({ where: null, what: null }, {}); stopFly(); if (st.intro !== intro0) $('intro-x').click(); setJigOpen(jig0); st.view = homeView(st.view.W, st.view.H); draw(); await frame2(); draw(); }
  // 20. speed: frames are uniforms and positions
  commit({ where: { k: 'r', id: STORY.region, how: 'map' }, what: { k: 'p', t: T, how: 'find' } }, {}); draw();
  const t0 = performance.now(); for (let k = 0; k < 20; k++) { st.view = panPx(st.view, 3, 0); drawNow(2.5); } const ms = (performance.now() - t0) / 20;
  commit({ where: null, what: null }, {}); st.view = homeView(st.view.W, st.view.H); draw();
  ok('a frame draws in under 30 ms here (with a region and phrase focus; the box draws on its CPU)', ms < 30, ms.toFixed(1) + ' ms');
  // the trace, the invariants and the overlay agree, on a region with a phrase (“visualization” in Society)
  const hVZ = VKEY.get('visualization'), hSOC = REG.findIndex((g) => g.code === '9');
  commit({ where: { k: 'r', id: hSOC, how: 'address' }, what: { k: 'p', t: hVZ, how: 'address' } }, {}); st.view = homeView(st.view.W, st.view.H); draw(); await wait(90); draw();
  const hKinds = new Set(window.atlasTrace.entries().map((e) => e.kind));
  ok('the trace holds inputs, state changes, frames and panel renders', ['input', 'state', 'draw', 'panel'].every((k) => hKinds.has(k)) && window.atlasTrace.count > 0, [...hKinds]);
  const hIv = window.atlasInv(), hG = focusGeom(st.focus);
  ok('trace, invariants and overlay agree: every invariant holds on a region with a phrase', hIv.every((r) => r.pass !== false) && hIv.length >= 7, hIv.filter((r) => r.pass === false).map((r) => r.rule + ': ' + r.detail));
  ok('the outline is where the works are: 80% or more of the counted works inside, the tag on the piece that holds most', hG.share >= 0.8 && tagPiece(hG, st.scene.focus) === 0, [hG.n, hG.inside, hG.pieces.map((p) => p.n)]);
  ok('“visualizations” is not drawn as the focus’s word outside the outline', ulAll(st.scene).every((u) => insideRings(hG.rings, u.x, u.y)), ulAll(st.scene).length);
  const hWhy = window.atlasWhy();
  ok('atlasWhy names every layer and the rule behind it', ['Fog', 'Contours', 'Dots', 'Words', 'Region names', 'Focus', 'Outline', 'Tag', 'Focus dots'].every((x) => hWhy.some((l) => l.startsWith(x + ':'))), hWhy.length);
  const hNear = window.atlasDo.hoverNearTag(); await frame2();
  ok('a hover card never covers the focus tag', !hNear || hoverOverTag() === false, [hNear, hoverOverTag()]);
  setHover(null);
  draw(); const o0 = ovSig(); setDebug(true); draw(); const o1 = ovSig(), hLogText = ($('dbg-log') || {}).textContent || ''; setDebug(false); draw();
  ok('the debug overlay draws labels when on and nothing when off', o1 > 0 && o0 === 0 && ovSig() === 0 && /invariants/.test(hLogText), hLogText.slice(0, 60));
  const hBench = window.atlasTraceBench(1000);
  ok('the trace costs under 0.2 ms a frame', hBench.steadyMs < 0.2 && hBench.changedMs < 0.2, (hBench.steadyMs * 1000).toFixed(1) + ' us steady, ' + (hBench.changedMs * 1000).toFixed(1) + ' us on a change');
  // the GPU context: lost and restored, the map comes back
  commit({ where: null, what: null }, {}); draw(); const g0 = pixSig();
  if (window.atlasDo.loseContext()) { await wait(150); const lost = !glOK; await wait(500); await frame2(); draw(); await frame2(); ok('a lost GPU context is restored and the map draws the same again', lost && glOK && pixSig() === g0, [lost, glOK]); }
  else ok('a lost GPU context is restored and the map draws the same again', false, 'skipped: this browser cannot drop the context on request');
  // a double click on a word: one spot, one history step, then the zoom (its second click opens nothing)
  { stopFly(); commit({ where: null, what: null }, {}); setF('wc', 'spot'); st.view = homeView(st.view.W, st.view.H); draw(); await frame2(); draw();
    const L = st.drawn.find((q) => q.kind === 't'), r = glc.getBoundingClientRect(), h0 = hist.at, k0 = st.view.k;
    if (L) {
      const x = L.box.x + L.box.w / 2, y = L.box.y + L.box.h / 2, mouse = (type, detail) => glc.dispatchEvent(new MouseEvent(type, { bubbles: true, cancelable: true, clientX: r.left + x, clientY: r.top + y, detail, button: 0 }));
      for (const n of [1, 2]) { pointerOn(glc, 'pointerdown', x, y); mouse('mousedown', n); pointerOn(glc, 'pointerup', x, y); mouse('click', n); }
      mouse('dblclick', 2); await wait(320); await frame2();
    }
    ok('a double click on a word opens its spot once (one history step) and then zooms', !!L && st.focus.where && st.focus.where.k === 's' && st.focus.where.j === L.id && hist.at === h0 + 1 && st.view.k > k0 * 1.5, L && [termText(L.id), hist.at - h0, st.view.k.toFixed(2)]); }
  stopFly(); commit({ where: null, what: null }, {}); st.view = homeView(st.view.W, st.view.H); draw();
  // Esc from a link in the pinned card closes the card
  { const i = dotOnScreen(); pick(i ? i[0] : ORDER[0]); await frame2(); const a = document.querySelector('#card a');
    if (a) { a.focus(); a.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true })); await frame2(); }
    ok('Esc with the focus on a link in the pinned card closes the card', !!a && st.picked === -1, [!!a, st.picked]); pick(-1); glc.focus(); }
  // values from the address are made safe: the jig's ranges, a palette that exists, a box inside the map; spot links
  { applyJ({ lev: 1e9, pal: 'constructor', r: -5, smooth: 'constructor', ld: 'x' });
    const jOk = J.lev === 40 && J.pal === JDEF.pal && J.r === 0.5 && J.smooth === JDEF.smooth && J.ld === JDEF.ld && terrain().levels.length <= 40;
    const jSeen = { ...J }; applyJ(JDEF);
    const wb = whereFromUrl('b-50000,0,90000,20000', 'address');
    ok('address values are clamped: jig numbers to their range, unknown palette and smoothing to the default, a box to the map', jOk && wb && wb.B.every((v) => v >= 0 && v <= 1), [jSeen, wb && wb.B]);
    let jm = -1; for (let j = TN - 1; j >= 0 && jm < 0; j--) if (otherSpots({ j, t: TERMS[j][0] }).length) jm = j;
    const back = jm >= 0 ? whereFromUrl(spotUrl(jm), 'address') : null, old = whereFromUrl('s' + jm, 'address');
    ok('a spot link names its phrase and point, opens the same spot, and the old s<index> form still opens', back && back.j === jm && old && old.j === jm && spotUrl(jm).startsWith('s:' + VOC[TERMS[jm][0]][0] + '@'), [jm, spotUrl(jm)]); }
  // a tag whose count changes while a box is drawn is rastered in one slot: the sprite cache does not grow
  { draw(); const n0 = sprites.size, p0 = spritePages.length, x0 = st.view.ox - 80, y0 = st.view.oy - 60;
    pointerOn(glc, 'pointerdown', x0, y0, { shiftKey: true });
    const subs = new Set();
    for (let k = 1; k <= 12; k++) { pointerOn(glc, 'pointermove', x0 + 12 * k, y0 + 9 * k, { shiftKey: true }); draw(); if (st.fscene && st.fscene.tag) subs.add(st.fscene.tag.sub); }
    pointerOn(glc, 'pointercancel', x0 + 144, y0 + 108, { shiftKey: true }); draw();
    ok('a box being drawn changes its count without new sprites', subs.size >= 4 && sprites.size === n0 && spritePages.length === p0, [subs.size, sprites.size - n0, spritePages.length]); }
  // a full sprite atlas starts over at the start of a frame, and that frame still draws every label
  { stopFly(); st.view = clampV({ ...homeView(st.view.W, st.view.H), k: 2.6, cx: TERMS[0][1], cy: TERMS[0][2] }); st.noFade = true; draw(); draw();
    const want = st.drawn.length, g = spriteGen; spritesFull = true; draw();
    const got = Lnow.list.filter((q) => q.S && q.S.gen === spriteGen).length;
    ok('a full sprite atlas starts over between frames and no label blinks out', spriteGen === g + 1 && !spritesFull && st.drawn.length === want && got >= want, [want, st.drawn.length, got]);
    st.view = homeView(st.view.W, st.view.H); draw(); st.noFade = false; }   // back home with no word mid-fade
  // the memo keeps at most a few hundred keys, never dropping the lens, decay or where masks
  { lensMask(); for (let k = 0; k < 1000; k++) remember('zz|' + k, () => k);
    ok('the memo stays small and keeps the masks every frame reads', memo.size <= MEMO_MAX && memo.has('lens|' + lensKey()), memo.size); forget('zz|'); }
  // share links: a place's own page; a work by its stable key, there and back through the address
  { commit({ where: { k: 'c', id: ID_OF_VOICE(), how: 'find' }, what: null }, {}); await frame2();
    const u = placeUrl('c', ID_OF_VOICE()), btn = !!$('fx-copy');
    const i = ID_INDEX.get('H11011'); pick(i); renderPin(true); const cardBtn = !$('card-copy'); pick(-1);   // the card has no Copy link: the address bar carries the work's link
    let wu = '', back = false;
    try { wu = await workUrl(i); applyHash(wu.slice(wu.indexOf('#'))); for (let k = 0; k < 40 && st.picked !== i; k++) await wait(50); back = st.picked === i; } catch (e) { wu = String(e); }
    pick(-1); stopFly(); st.view = homeView(st.view.W, st.view.H); commit({ where: null, what: null }, {}); draw();
    okFx('share: a place copies its page (/p/voice-agents-speech-and-audio/); a work has its key (#it=hn:46886735) and no Copy link on its card, and that link opens the work with its card', btn && cardBtn && /\/p\/voice-agents-speech-and-audio\/$/.test(u) && /#it=hn:46886735$/.test(wu) && back, [u, wu, back]); }
  // find yourself: a title's first words put the work first; a venue and year lists 8 of its works, then a row for more
  { const i = ID_INDEX.get('H11011'), q = titleOf(i).split(/\s+/).slice(0, 3).join(' ');
    findEl.value = q; openList(); const first = shownRows[0];
    findEl.value = 'CHI 2026'; openList(); const w8 = shownRows.filter((e) => e.work != null).length, more = shownRows.findIndex((e) => e.more);
    choose(more); const w16 = shownRows.filter((e) => e.work != null).length; closeList(); findEl.value = '';
    ok('find: the first words of a title put the work first; “CHI 2026” lists 8 papers, then 8 more on request', first && first.work === i && w8 === 8 && more >= 0 && w16 === 16, [q, first && first.kind, w8, w16]); }
  // find counts works as the panel does (a paper and its preprint once): a row's number is the count its focus opens with
  { findEl.value = 'agent'; openList();
    const rows = shownRows.filter((e) => e.lit && /^[pc]:/.test(e.lit)).slice(0, 12);
    const off = rows.filter((e) => { const v = +e.lit.slice(2), f = e.lit[0] === 'c' ? { where: { k: 'c', id: v, how: 'find' }, what: null } : { where: null, what: { k: 'p', t: v, how: 'find' } }; return filteredN(e) !== fCount(f).nAll; });
    closeList(); findEl.value = '';
    ok('find: a phrase’s and a place’s number in the list is the works the panel counts for it', rows.length >= 2 && !off.length, [rows.length, off.slice(0, 3).map((e) => e.lit)]); }
  // Esc in the find field steps back as on the map: the list, then what was typed, then the latest card, and the field lets go
  { const i = ORDER.find((v) => !M.TW[v]), esc = () => findEl.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }));
    pick(i); findEl.focus(); findEl.value = 'agent'; openList();
    esc(); const shut = optsEl.hidden && findEl.value === 'agent' && st.picked === i;
    esc(); const cleared = findEl.value === '' && st.picked === i;
    esc(); await frame2();
    ok('find: Esc closes the list, then clears the field, then closes the pinned card', shut && cleared && st.picked < 0 && document.activeElement !== findEl, [shut, cleared, st.picked]);
    if (st.picked >= 0) pick(-1); findEl.blur(); closeList(); }
  // titles when zoomed in (the jig's ti): on by default, off hides them, clear of each other and of every label, in
  // priority order, stable under a pan, fading in, a title is its dot to the pointer, and the address keeps the switch
  { const keepV = st.view, keepW = st.win.slice(), zts = () => st.drawn.filter((L) => L.kind === 'zt');
    pick(-1); commit({ where: null, what: null }, {}); setWindow([0, LASTM]); applyJ(JDEF); st.noFade = true;
    const base = ztScale0(), kT = base / st.view.s0, spot = [0.62, 0.45];
    st.view = clampV({ ...homeView(st.view.W, st.view.H), k: kT * 0.9, cx: spot[0], cy: spot[1] }); draw(); draw(); const below = zts().length;
    st.view = clampV({ ...st.view, k: Math.min(K_MAX, kT * 1.3) }); draw(); draw(); const on = zts().length;
    const hashOn = stateHash();
    ok('titles when zoomed in: on by default from the zoom where the median dot spacing is a title line (zoom ' + kT.toFixed(1) + ' here), none before it, and the default writes nothing to the address',
      JDEF.ti === true && J.ti === true && below === 0 && on >= 10 && !/(^|[#&])j=/.test(hashOn), { kT: +kT.toFixed(2), medianNN: ztstats.medianNN, below, on, hash: hashOn.slice(0, 80) });
    // no overlaps: titles with titles, words, region names, marks, callouts, spot names, the tag
    const ovl = (a, b) => a.x < b.x + b.w - 0.5 && b.x < a.x + a.w - 0.5 && a.y < b.y + b.h - 0.5 && b.y < a.y + a.h - 0.5;
    const clash = () => { const T = zts(), O = st.drawn.filter((L) => L.kind !== 'zt' && (L.kind !== 't' || L.a == null || L.a > 0.05)), bad = [];
      T.forEach((A, n) => { for (const B of T.slice(n + 1)) if (ovl(A.box, B.box)) bad.push('title/title ' + A.id + ' ' + B.id); for (const B of O) if (ovl(A.box, B.box)) bad.push('title/' + B.kind + ' ' + A.id); if (st.tagRect && ovl(A.box, st.tagRect)) bad.push('title/tag ' + A.id); });
      return { n: T.length, bad }; };
    const cl = [];
    for (const [k, x, y] of [[kT * 1.3, spot[0], spot[1]], [kT * 2, 0.3, 0.55], [Math.min(K_MAX, kT * 3.5), TERMS[0][1], TERMS[0][2]]]) { st.view = clampV({ ...st.view, k, cx: x, cy: y }); draw(); draw(); cl.push(clash()); }
    commit({ where: { k: 'c', id: M.C[ztOrder().order[0]], how: 'map' }, what: null }, {}); st.view = fitTo(whereFrame(st.focus.where)); st.view = clampV({ ...st.view, k: Math.max(st.view.k, kT * 1.5) }); draw(); draw(); cl.push(clash());
    ok('titles when zoomed in: never over each other, a word, a region name, a callout or the tag (3 views and a place open)', cl.every((c) => !c.bad.length) && cl.filter((c) => c.n > 0).length >= 3, cl.map((c) => c.n + (c.bad.length ? ' ' + c.bad.slice(0, 3).join(', ') : '')));
    // no title covers a dot (a title once ran across the hovered dot): every title's box against
    // every drawn dot's disc (its radius now; the focus's dots the larger one), in 3 deep views
    { const dotHits = () => { const v = st.view, s = v.s0 * v.k, r0 = dotRad(v.k), r1 = Math.max(2.2, r0 + 0.9), fm = isEmpty(st.focus) ? null : fMask(st.focus), bad = [];
        const T = zts(); let pairs = 0;
        for (const L of T) { const b = L.box, x0 = WX(v, b.x - 6), x1 = WX(v, b.x + b.w + 6), y0 = WY(v, b.y - 6), y1 = WY(v, b.y + b.h + 6);
          for (const j of ORDER) { if (j === L.id || M.X[j] < x0 || M.X[j] > x1 || M.Y[j] < y0 || M.Y[j] > y1) continue;
            const x = VX(v, M.X[j]), y = VY(v, M.Y[j]), r = fm && fm[j] ? r1 : r0, dx = Math.max(b.x - x, 0, x - b.x - b.w), dy = Math.max(b.y - y, 0, y - b.y - b.h); pairs++;
            if (dx * dx + dy * dy < r * r - 1e-6) bad.push(M.ID[L.id] + '/' + M.ID[j]); } }
        return { n: T.length, near: pairs, bad }; };
      const dv = [], fk = st.focus, vK = st.view; commit({ where: null, what: null }, {});
      for (const [k, x, y] of [[kT * 1.3, spot[0], spot[1]], [kT * 2.4, 0.3, 0.55], [Math.min(K_MAX, kT * 4), TERMS[0][1], TERMS[0][2]]]) { st.view = clampV({ ...st.view, k, cx: x, cy: y }); draw(); draw(); dv.push(dotHits()); }
      commit(fk, {}); st.view = vK; draw();
      ok('titles when zoomed in: no title covers a dot (every title box against every drawn dot’s disc, 3 deep views)', dv.every((c) => !c.bad.length) && dv.filter((c) => c.n > 0).length === 3, dv.map((c) => c.n + ' titles, ' + c.near + ' dots near' + (c.bad.length ? ': ' + c.bad.slice(0, 4).join(', ') : ''))); }
    // priority: the candidates run focus, then in range, then out of range, each by rank in its group, then centrality;
    // and with a place open, its works in view carry titles at least as often as without it (since titles keep off
    // every dot, 5 Dec 2026, the dots bind before other titles do, so the counts may tie; the order above is the rule)
    const v = st.view, inV = (i) => { const x = VX(v, M.X[i]), y = VY(v, M.Y[i]); return x > v.ins.l && x < v.W - v.ins.r && y > v.ins.t && y < v.H - v.ins.b; };
    const placedIn = (test) => { draw(); const P = ztPlaced(v.s0 * v.k); let n = 0; if (P) for (const i of P.at.keys()) if (inV(i) && test(i)) n++; return n; };
    const fm0 = fMask(st.focus), inF = (i) => !!fm0[i], fWith = placedIn(inF);
    const fcKeep = st.focus; commit({ where: null, what: null }, {}); const fWithout = placedIn(inF); commit(fcKeep, {});
    setWindow([LASTM - 5, LASTM]); draw();
    const C = ztCands(), fm = fMask(st.focus), lm = lensMask(), cls = (i) => (fm && fm[i] ? 0 : ztInRange(i, lm, MW()) ? 1 : 2), Z = ztOrder();
    let mono = true, within = true;
    for (let n = 1; n < C.length; n++) { const a = cls(C[n - 1]), b = cls(C[n]); if (b < a) mono = false; else if (a === b && (Z.rk(C[n]) < Z.rk(C[n - 1]) - 1e-12 || (Z.rk(C[n]) === Z.rk(C[n - 1]) && Z.cen[C[n]] < Z.cen[C[n - 1]]))) within = false; }
    commit({ where: null, what: null }, {});
    const wN = st.win.slice(), inR = (i) => CA.dotInW(M, i, wN), rWith = placedIn(inR); setWindow([0, LASTM]); const rWithout = placedIn(inR); setWindow([LASTM - 5, LASTM]);
    ok('titles when zoomed in: priority is the focus’s works, then works in the window and sources, then rank in their group, then centrality (a place open titles more of its works; a window, more of its months)',
      mono && within && C.length === ORDER.length && fWith >= fWithout && rWith >= rWithout, { mono, within, focusWorksTitled: [fWith, fWithout], windowWorksTitled: [rWith, rWithout] });
    setWindow([0, LASTM]); commit({ where: null, what: null }, {});
    // a pan moves no title to another side of its dot
    st.view = clampV({ ...st.view, k: kT * 1.6, cx: spot[0], cy: spot[1] }); draw(); draw();
    const side0 = new Map(zts().map((L) => [L.id, L.side])); let same = 0, moved = 0;
    for (let n = 0; n < 10; n++) { st.view = panPx(st.view, 23, 9); draw(); for (const L of zts()) if (side0.has(L.id)) { if (side0.get(L.id) === L.side) same++; else moved++; } }
    ok('titles when zoomed in: a pan never moves a title to another side of its dot', same > 20 && moved === 0, { same, moved });
    // a title that joins fades in (zoom in by one step at rest), never pops
    st.noFade = false; st.view = clampV({ ...st.view, k: kT * 1.6, cx: spot[0], cy: spot[1] }); draw(); await wait(LFADE + 80); draw();
    st.view = clampV({ ...st.view, k: kT * 1.6 * ZT.F * 1.02 }); draw();
    const freshT = zts().filter((L) => L.a < 1).length;
    { let n = 0; while (n++ < 6 && zts().some((L) => L.a < 1)) { await wait(LFADE / 2 + 10); draw(); } }   // frames counted, not milliseconds: each pass adds at least half the fade however busy the machine is
    const afterT = zts().filter((L) => L.a < 1).length;
    ok('titles when zoomed in: titles that join at a step fade in, never pop', freshT > 0 && afterT === 0, [freshT, afterT]);
    st.noFade = true; draw();
    // the pointer: a title hovers and pins as its dot
    const T0 = zts().find((L) => L.box.x > v.ins.l + 20 && L.box.x + L.box.w < v.W - v.ins.r - 20);
    let hv = null, pk = -1;
    if (T0) { const x = T0.box.x + T0.box.w * 0.6, y = T0.box.y + T0.box.h / 2, h = hitAt(x, y); hv = h && h.kind + ':' + h.id; atlasDo.clickAt(x, y); pk = st.picked; }
    ok('titles when zoomed in: hovering a title is hovering its dot, a click pins its work', T0 && hv === 'i:' + T0.id && pk === T0.id, { title: T0 && T0.id, hit: hv, picked: pk });
    pick(-1);
    // the switch: off hides them all; the address keeps it and brings it back; on again shows them
    setJ('ti', false); draw(); const off = zts().length, hOff = stateHash();
    applyJ(JDEF); draw(); const back = zts().length;
    applyHash(hOff); draw(); const offAgain = J.ti === false && zts().length === 0;
    setJ('ti', true); draw(); const hOn = stateHash(), onAgain = zts().length;
    const jig = $('j-ti');
    ok('titles when zoomed in: the jig switch turns them off and on, and the address keeps the switch (j={"ti":false}) only when off',
      off === 0 && back > 0 && offAgain && onAgain > 0 && /%22ti%22%3Afalse|"ti":false/.test(hOff) && !/ti/.test(decodeURIComponent((hOn.match(/[#&]j=([^&]*)/) || ['', ''])[1])) && !!jig && jig.type === 'checkbox' && jig.checked,
      { off, back, offAgain, onAgain, hOff: hOff.slice(0, 120) });
    st.view = keepV; setWindow(keepW); st.noFade = true; draw(); }
  // long titles wrap (an early ellipsis cut off the useful part of a title): titles when zoomed in, the lens's
  // rim labels and the titles in place run to 2 lines (3 for a title when zoomed in) before any ellipsis; no line is wider than its max
  { const fitsIn = (t, W, L, mw, ind) => { const w = String(t).split(/\s+/).filter(Boolean); let n = 0, k = 0; while (k < w.length) { let line = w[k++]; if (mw(line) > W - (n ? 0 : ind || 0)) return false; while (k < w.length && mw(line + ' ' + w[k]) <= W - (n ? 0 : ind || 0)) line += ' ' + w[k++]; n++; } return n <= L; };
    const norm = (t) => String(t).split(/\s+/).filter(Boolean).join(' ');
    mctx.font = ZT_FONT; mctx.letterSpacing = '0px'; const mz = (t) => mctx.measureText(t).width;
    let wide = 0, earlyCut = 0, cut = 0, two = 0, n = 0;
    for (const i of ORDER.slice(0, 4000)) {
      const T = ztLines(i), full = titleOf(i); n++; mctx.font = ZT_FONT;
      if (T.lines.length > ZT.LINES || T.lines.some((l) => mz(l) > ZT.MAXW + 0.5)) wide++;
      if (T.lines.length >= 2) two++;
      if (T.clipped) cut++;
      if (fitsIn(full, ZT.MAXW, ZT.LINES, mz) && (T.clipped || /…$/.test(T.lines[T.lines.length - 1]) && !/…$/.test(full) || T.lines.join(' ') !== norm(full))) earlyCut++;
    }
    ok('titles when zoomed in wrap: at most ' + ZT.LINES + ' lines of ' + ZT.MAXW + ' px, and no ellipsis on a title that fits in them', n > 1000 && !wide && !earlyCut && two > 0, { n, wide, earlyCut, twoOrMore: two, clipped: cut });
    // the lens at a deep zoom: its rim labels in up to 2 lines, none wider than its column, no ellipsis on one that fits, the columns apart
    commit({ where: null, what: null }, {}); pick(-1); st.view = clampV({ ...homeView(st.view.W, st.view.H), k: 6, cx: TERMS[0][1], cy: TERMS[0][2] }); draw();
    setTool('lens', [st.view.ox, st.view.oy]); LP.R = 110; draw(); drawOverlay(st.view);
    const mm = (t) => measure(t, 'mark'), H = LP.hits, ovl = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
    let lw = 0, lcut = 0, lov = 0, l2 = 0;
    H.forEach((h, k) => { const hw = measure(h.head + ' ', 'markB'); if (h.lines.length > 2 || hw + mm(h.lines[0]) > h.maxW + 1 || h.lines.slice(1).some((l) => mm(l) > h.maxW + 1)) lw++; if (h.lines.length === 2) l2++;
      if (fitsIn(titleOf(h.i), h.maxW, 2, mm, hw) && h.lines.join(' ') !== norm(titleOf(h.i))) lcut++; for (const g of H.slice(k + 1)) if (ovl(h.box, g.box)) lov++; });
    const zClear = st.drawn.filter((L) => L.kind === 'zt').every((L) => !H.some((h) => ovl(L.box, h.box)));
    // who is named: the works nearest the centre (2 px rings, the better ranked first within one), here and with a
    // wide lens at a lower zoom that holds more works than it names (its card then says how many it names)
    const A1 = atlasDo.lensAudit(); LP.R = 220; st.view = clampV({ ...st.view, k: 2.5 }); draw(); drawOverlay(st.view); const A2 = atlasDo.lensAudit();
    ok('the lens names the works nearest its centre: no unnamed work in its circle sits nearer the centre than a named one (by 2 px rings); a wide lens that holds more than it names keeps its radius and its card says which: “N nearest the centre listed”',
      A1.named >= 4 && A1.nearer === 0 && A2.n > A2.named && A2.named >= 6 && A2.nearer === 0 && A2.R === 220 && A2.Rd === 220 && A2.stats.n === A2.n && A2.stats.line.endsWith(' · ' + A2.named + ' nearest the centre listed'),
      { one: [A1.n, A1.named, A1.nearer], wide: [A2.n, A2.named, A2.nearer, A2.Rd, A2.stats.line] });
    // the listed works are the ringed ones: every listed work's dot has a ring centred on it, and no other dot has one
    ok('the lens rings exactly the works it lists: one ring per listed work, on that work’s dot, none on a work it does not list (a narrow lens and a wide one)',
      A1.named >= 4 && A1.ringsMatch && A1.ringed === A1.named && A2.ringsMatch && A2.ringed === A2.named, { one: [A1.named, A1.ringed, A1.ringsMatch], wide: [A2.named, A2.ringed, A2.ringsMatch] });
    // the lens's titles end over the wayfinding line (the crumb over the time strip): lenses low on the map, a narrow and a wide one
    { const cr = [], seen = []; LP.held = true;
      for (const R0 of [110, 220]) for (const fy of [0.55, 0.7, 0.85]) for (const fx of [0.35, 0.5]) {
        LP.R = R0; LP.x = st.view.W * fx; LP.y = st.view.H * fy; draw(); drawOverlay(st.view); const c = chromeBox('crumb');
        if (!c) continue; seen.push(LP.hits.length);
        for (const h of LP.hits) if (h.box.x < c.x1 && c.x0 < h.box.x + h.box.w && h.box.y < c.y1 && c.y0 < h.box.y + h.box.h) cr.push([R0, fx, fy, h.head + ' ' + h.lines[0]].join(' '));
      }
      LP.R = 220; st.view = clampV({ ...st.view, k: 2.5 }); draw(); drawOverlay(st.view);
      ok('the lens’s titles keep clear of the wayfinding line over the time strip (lenses of 110 and 220 px low on the map)', seen.length >= 6 && seen.every((n) => n > 0) && !cr.length, { lenses: seen, clash: cr.slice(0, 6) }); }
    const SL = LP.stats;
    // how to resize the lens is in the Lens button's title (and the first-use hint), not on the card of every lens.
    // The card: the count and the share in one bold line, and, only when it lists fewer than it holds, a second line
    // that says which it lists (after a ring like the listed dots'); nothing else
    ok('the wide lens card: the count and the researchers’ share on its first line; when it lists fewer works than it holds, a second line “N nearest the centre listed” and nothing else; 46 px tall at most. The Lens button’s title says Shift + scroll resizes it',
      /^[\d,]+ works?( · (\d+% researchers|all researchers|all AI builders))?$/.test(SL.lines[0]) && (SL.n > SL.shown ? SL.lines.length === 2 && SL.lines[1] === SL.shown + ' nearest the centre listed' : SL.lines.length === 1)
      && SL.card.h <= (SL.lines.length === 2 ? 46 : 30) && SL.n > SL.shown
      && / Shift \+ scroll resizes it$/.test($('tool-lens').title), { lines: SL.lines, n: SL.n, shown: SL.shown, h: SL.card.h, title: $('tool-lens').title });
    setTool('pan'); draw();
    ok('the lens’s rim labels wrap to 2 lines: none wider than its column, no ellipsis on a title that fits, no two overlap', H.length >= 4 && !lw && !lcut && !lov && zClear, { labels: H.length, twoLines: l2, wide: lw, earlyCut: lcut, overlaps: lov, zClear });
    // titles in place: a place's picks beside their dots in up to 2 lines
    commit({ where: { k: 'r', id: STORY.region, how: 'map' }, what: null }, {}); st.view = fitTo(whereFrame(st.focus.where)); draw(); draw();
    const tl = st.titles.filter((t) => t.grp === 'focus'), tcut = tl.filter((t) => fitsIn(titleOf(t.i), TITLE_W, 2, mm, measure(t.head + ' ', 'markB')) && /…/.test(t.text) && !/…/.test(titleOf(t.i))).length;
    ok('titles in place wrap to 2 lines before an ellipsis', tl.length >= 1 && !tcut, { titles: tl.length, earlyCut: tcut, texts: tl.map((t) => t.text.slice(0, 50)) });
    commit({ where: null, what: null }, {}); draw(); }
  // the crumb with a place open (a wide screen: a phone has no crumb): while the view frames the place, only its region
  // and no count of works in view (the place's own count stands in the panel and on its tag); zoomed in past it, the
  // count again and never the open place's name; with no place open, as before
  if (!phone()) {
    const c = CL.find((g) => fitTo(whereFrame({ k: 'c', id: g.id })).k >= 2.2), crumb = $('crumb');
    const read = () => { paintCrumb(); return { hidden: crumb.hidden, buttons: [...crumb.querySelectorAll('button')].map((b) => b.textContent), wv: !!crumb.querySelector('.wv') }; };
    commit({ where: { k: 'c', id: c.id, how: 'map' }, what: null }, {}); st.view = fitTo(whereFrame(st.focus.where)); draw(); const framed = read();
    st.view = clampV({ ...st.view, k: st.view.k * 3 }); draw(); const closer = read();
    commit({ where: null, what: null }, {}); st.view = fitTo(whereFrame({ k: 'c', id: c.id })); draw(); const own = ownerAtWorld(st.view.cx, st.view.cy), none = read();
    ok('the crumb with a place open: framed, only the place’s region and no count of works in view; zoomed in, the count again and never the open place’s name; with no place open, region, place and count as before',
      !framed.hidden && framed.buttons.length === 1 && framed.buttons[0] === CA.clip(REG[c.region].name, 26) && !framed.wv
      && !closer.hidden && closer.wv && !closer.buttons.includes(CA.clip(c.name, 36)) && none.wv && none.buttons.length === (own >= 0 ? 2 : 0),
      { place: c.name, framed, closer, none });
    st.view = homeView(st.view.W, st.view.H); draw(); }
  // visitor mode: no internal word in what a visitor reads, over every kind of focus, the About tab, a card and a hover card
  { const seen = [], bad = [];
    const look = (label) => { const t = visibleWords(); seen.push(label); for (const re of VISITOR_BAD) { const m = t.match(re); if (m) bad.push(label + ': …' + t.slice(Math.max(0, m.index - 40), m.index + 20).replace(/\s+/g, ' ') + '…'); } };
    setTab('focus', true); commit({ where: null, what: null }, {}); look('whole map');
    commit({ where: { k: 'r', id: 0, how: 'map' }, what: null }, {}); look('region');
    commit({ where: { k: 'c', id: 3, how: 'map' }, what: null }, {}); look('place');
    { let j = 0; while (j < TN && !otherSpots({ j, t: TERMS[j][0] }).length) j++; openSpot(j, 'map'); look('words under a word'); }
    commit({ where: { k: 'b', B: [0.4, 0.4, 0.5, 0.5], how: 'drawn' }, what: null }, {}); look('box');
    { const i = ORDER.find((v) => M.TWON[v] >= 0); commit({ where: { k: 'n', i, ids: CA.nearestWorks(M, i, NEIGH_K), how: 'card' }, what: null }, {}); look('near a work'); pick(i); renderPin(true); look('pinned card');
      window.atlasDo.hoverAt(VX(st.view, M.X[i]), VY(st.view, M.Y[i])); look('hover card'); setHover(null); pick(-1); }
    commit({ where: null, what: { k: 'k', id: 0, how: 'find' } }, {}); look('theme');
    commit({ where: { k: 'c', id: 3, how: 'map' }, what: { k: 'p', t: TERMS[0][0], how: 'find' } }, {}); look('place and phrase');
    setTM('tm', 'decay'); look('newer weighs more'); setTM('tm', 'win'); setWindow([0, LASTM]);
    setTab('about', true); renderPanel(); look('about');
    { const q = (s) => document.querySelector('#scroll ' + s), mk = q('#about-maker a'), cd = q('#about-code a'), ln = q('#about-lens a'), lic = ((q('#about-code') || {}).textContent || '') + ' ' + ((q('#about-lic') || {}).textContent || ''), all = $('scroll').textContent;
      ok('About: the marks drawn with what each one is, the method as numbered steps, the maker’s name linked to his site, the code, the two licences and the Lens credit with its two sources; no dated build log, no “by a model” and no CODE or MODEL tags',
        (q('#onmap-h') ? q('#onmap-h').closest('details').querySelectorAll('.marks dd').length === (BUILD.graph ? 5 : 4) : false) && (q('#how-h') ? q('#how-h').closest('details').querySelectorAll('.steps li').length >= 5 : false)
        && !/by a model|named by|written by a model/i.test(all) && !document.querySelector('#scroll .who, #scroll .model-tag') && !!q('#about-lens a[href*="hcil/excentric"]') && mk && mk.getAttribute('href') === 'https://peterkun.com' && mk.textContent === 'Peter Kun' && /^Made by Peter Kun and his agent buddies\.$/.test(q('#about-maker').textContent)
        && cd && /^https:\/\/github\.com\//.test(cd.getAttribute('href')) && /Apache 2\.0/.test(lic) && /CC BY-NC 4\.0/.test(lic) && ln && /cond\.org\/guess/.test(ln.getAttribute('href')) && ln.textContent === 'GUESS'
        && !/\b\d{1,2} (?:Nov|Dec) 20\d\d\b/.test(all) && !/\bsides?\b/i.test(all), [lic, mk && mk.href]); }
    // minor heads stand apart from the rows above them: the About keys (Move, Look, Time) and the legend's notes
    { const S = atlasDo.sepAudit();
      ok('About’s keys: each head (Move, Look, Time) stands well clear of the rows above it (more than the rows stand apart, by over 4 px) and closer to its own rows; the legend’s notes on tint and fade stand apart from its key of marks (by over 6 px more than the key’s lines) in a quieter colour',
        !!S.keys && S.keys.ok && S.keys.heads.join() === 'Move,Look,Time' && !!S.legend && S.legend.ok, { keys: S.keys, legend: S.legend }); }
    // the Filters list in three depths, built from the data's kinds and sources
    { setTab('sources', true); renderPanel(); const S = atlasDo.sepAudit(); setTab('about', true); renderPanel();
      ok('the Filters list in three depths: each kind of the data a head with its sources one step in and AI Engineer’s events a step further (each step 12 px or more), every checkbox of a depth in one column, children right under their parent and inside it, a kind of one source alone; the counts in one column; each kind well clear of the kind above it',
        !!S.list && S.list.ok && S.list.sepOk && S.list.levels[2] > 0, S.list);
      const L = document.querySelector('#scroll .srcl') || srcListEl('test'), rows = [...L.querySelectorAll('.srcl-kind[data-kind="1"] .srcl-row')], ven = normUnits(SRC_PRESETS.find((q) => q.key === 'venues').units).join(','), arx = normUnits(SRC_PRESETS.find((q) => q.key === 'arxiv').units).join(',');
      const lv = (r) => (r.classList.contains('srcl-l1') ? 1 : r.classList.contains('srcl-l2') ? 2 : 3), vi = rows.findIndex((r) => r.dataset.units === ven), vk = ven.split(',');
      ok('papers in the Filters list: Venues a source of its own under Papers, its venues a step in under it, arXiv beside Venues; the presets over the list are All, Researchers and AI builders alone',
        vi === 1 && lv(rows[1]) === 2 && rows[1].textContent.startsWith('Venues') && rows.slice(2, 2 + vk.length).every((r) => lv(r) === 3) && rows.slice(2, 2 + vk.length).map((r) => r.dataset.units).sort().join() === vk.slice().sort().join() && rows.length === 3 + vk.length && lv(rows[2 + vk.length]) === 2 && rows[2 + vk.length].dataset.units === arx
        && [...L.querySelectorAll('.srcp')].map((b) => b.dataset.preset).join() === 'all,research,builders', rows.map((r) => lv(r) + ' ' + r.querySelector('.lab').textContent)); }
    { const it = $('intro'), sd = [...it.querySelectorAll('#intro-sides .sd b')].map((e) => e.textContent), lg = $('legend').textContent;
      ok('the intro: the map’s title, its time span under it, the two groups (AI builders, Researchers) with their colour, name and count from the data, the marks, the controls as keys; nothing says “by a model”, in it or in the legend',
        /^AI building × Human.Computer Interaction$/.test($('map-title').textContent) && $('map-when').textContent === monthName(0) + ' to ' + monthName(LASTM)
        && sd.join() === [int(SIDE_WORKS[1]), int(SIDE_WORKS[0])].join() && [...it.querySelectorAll('#intro-sides .sd .nm')].map((e) => e.textContent).join() === 'AI builders,Researchers' && document.querySelectorAll('#legend-key .sw').length === 3 && it.querySelectorAll('#how-to kbd').length >= 4
        && !/by a model|MAP 01/i.test(it.textContent + ' ' + lg), [$('map-title').textContent, $('map-when').textContent, sd, lg]); }
    setTab('focus', true);
    findEl.value = 'agent'; openList(); look('find list'); closeList(); findEl.value = '';
    commit({ where: null, what: null }, {}); renderPanel();
    ok('visitor mode: no internal ids, rank lines, WEIGHTED, file names or private hosts in ' + seen.length + ' views', !bad.length, bad.slice(0, 6)); }
  // the maker line through the layouts: a place open in the panel, the panel folded, the jig beside the panel, and with
  // the Licences link a build with the Method page adds (shown here by hand: the test build has no Method page)
  { const j0 = st.jig, p0 = st.panel, more = $('attrib-more'), h0 = more.hidden, wide = innerWidth >= 1280, at = async () => { await frame2(); return attribLook(); };
    pick(-1); setHover(null); setTab('focus', true); setJigOpen(false); setPanelOpen(true);
    commit({ where: { k: 'c', id: 3, how: 'map' }, what: null }, {}); const place = await at();
    setPanelOpen(false); const folded = await at();
    setJigOpen(true); setPanelOpen(true); const both = await at();
    ok('the maker line with a place open in the panel: in the corner of the open map, on no other chrome', place.good && place.shown && (!wide || place.text.startsWith('Made by Peter Kun')), place);
    ok('the maker line with the panel folded: it stays in the screen\u2019s corner, on no other chrome', folded.good && folded.shown && Math.abs(folded.box[2] - place.box[2]) < 1 && (!wide || folded.text.startsWith('Made by Peter Kun')), folded);
    ok('the maker line with the jig beside the panel: the longest form that fits, or nothing; never on the time strip or the zoom buttons', both.good && both.clear, both);
    more.hidden = false; setJigOpen(false); setPanelOpen(false); layoutOverlays(st.view.W); const full = await at();
    setPanelOpen(true); layoutOverlays(st.view.W); const part = await at();
    ok('the maker line with the Licences link: the whole line where it fits beside the time strip, a shorter form where it does not', full.good && part.good && (!wide || full.text === ATTRIB_FORMS[0]), { full, part });
    more.hidden = h0; setJigOpen(j0); setPanelOpen(p0); layoutOverlays(st.view.W); commit({ where: null, what: null }, {}); renderPanel(); await frame2(); }
  /* what goes with what (graph.js): on a map with no graph, no trace of it; with one, the lines, the names at their far
     ends, the list, the switch, the find field and a pinned work's links */
  if (!BUILD.graph) {
    commit({ where: null, what: { k: 'p', t: TERMS[0][0] } }, {}); draw(); await frame2();
    ok('no graph file: no list, no lines, no switch, nothing fetched', !$('fx-links') && !$('fx-where-list') && !document.querySelector('.lines-btn') && !st.gx && !graphP && !performance.getEntriesByType('resource').some((r) => /graph\.v1/.test(r.name)));
    commit({ where: null, what: null }, {});
  } else {
    ok('the graph loads', !!(await graphReady()), GX && GX.nodes.length);
    const home = homeView(st.view.W, st.view.H); st.lines = true;
    stopFly(); commit({ where: null, what: null }, {}); pick(-1); st.view = home; draw(); await frame2(); draw();
    ok('nothing picked: no lines', !st.gx);
    const most = GX.nodes.filter((x) => gLinks(x).length >= 3 && gPos(x)), tops = [...most.filter((x) => x.t >= 0).slice(0, 6), ...most.filter((x) => x.t < 0).slice(0, 6)];
    const bad = { open: [], list: [], lines: [], off: [], overlap: [], hit: [] }, ms = []; let ends = 0, named = 0, signs = 0;
    for (const nd of tops) for (const k of [1, 6]) {
      stopFly(); st.view = home; openNode(nd); stopFly(); const p = gPos(nd); st.view = clampV({ ...home, k, cx: k > 1 ? p[0] : 0.5, cy: k > 1 ? p[1] : 0.5 }); const t0 = performance.now(); draw(); ms.push(performance.now() - t0); await frame2(); draw();
      if (gNodeOf(st.focus) !== nd) bad.open.push(nd.name);
      if (!$('fx-links-list') || !$('fx-links-list').children.length) bad.list.push(nd.name);
      const X = st.gx, i = st.view.ins, B = [i.l, i.t - 8, st.view.W - i.r, st.view.H - i.b + 8], box = X ? X.ends.filter((o) => o.show) : [];
      if (!X || !X.ends.length || X.ends.length > GRAPH.lines) bad.lines.push(nd.name + ' ' + (X ? X.ends.length : 'none'));
      if (!X) continue;
      ends += X.ends.length; named += box.length; signs += box.filter((o) => !o.on).length;
      for (const o of box) if (o.box[0] < B[0] || o.box[1] < B[1] || o.box[2] > B[2] || o.box[3] > B[3]) bad.off.push(nd.name + ' to ' + GX.nodes[o.node].name);
      box.forEach((a, n) => box.slice(n + 1).forEach((b) => { if (!(a.word && b.word) && a.box[0] < b.box[2] - 1 && b.box[0] < a.box[2] - 1 && a.box[1] < b.box[3] - 1 && b.box[1] < a.box[3] - 1) bad.overlap.push(GX.nodes[a.node].name + ' on ' + GX.nodes[b.node].name); }));
      const o = box.find((q) => !q.on) || box[0]; if (o) { const h = hitAt((o.box[0] + o.box[2]) / 2, (o.box[1] + o.box[3]) / 2); if (!h || !(h.kind === 'gn' || h.kind === 'i')) bad.hit.push(GX.nodes[o.node].name + ': ' + (h ? h.kind : 'nothing')); }
    }
    ok('a phrase or a named thing opens with a list and 1 to ' + GRAPH.lines + ' lines', !bad.open.length && !bad.list.length && !bad.lines.length, bad);
    ok('… nearly every line has a name at its far end (90% or more)', named >= 0.9 * ends, { ends, named, signs });
    ok('… a name stands on the open map, never off it', !bad.off.length, bad.off.slice(0, 6));
    ok('… two names never stand on each other (one pair in twenty allowed)', bad.overlap.length <= Math.max(1, ends / 20), bad.overlap.slice(0, 6));
    ok('… a click on a name finds it', !bad.hit.length, bad.hit.slice(0, 6));
    ok('… a frame with lines stays under 50 ms of script', ms.sort((a, b) => a - b)[Math.floor(ms.length / 2)] < 50, ms.map(Math.round));
    { const b = document.querySelector('#fx-links .lines-btn'); b.click(); await frame2(); draw(); const gone = !st.gx && /Show/.test(b.textContent); b.click(); await frame2(); draw(); ok('the switch hides the lines and brings them back', gone && !!st.gx && /Hide/.test(b.textContent)); }
    const thing = tops.find((x) => x.t < 0);
    if (thing) { findEl.value = thing.name; openList(); const r = shownRows.findIndex((e) => e.lit === 'e:' + thing.id); ok('the find field has the named things', r >= 0, thing.name); if (r >= 0) choose(r); closeList(); findEl.value = ''; await frame2(); ok('… and one opens: its works lit, its name in the title, its address', st.focus.what && st.focus.what.k === 'e' && fStats().nAll > 0 && $('fx-title').textContent === thing.name && /l=e%3A/.test(stateHash()), focusKey(st.focus)); }
    commit({ where: null, what: null }, {});
    const w = [...GX.refs.keys()].find((i) => !M.TW[i]);
    if (w != null) { st.view = clampV({ ...home, k: 3, cx: M.X[w], cy: M.Y[w] }); pick(w); draw(); await frame2(); draw(); ok('a pinned work has lines to the works it is linked with, and its card says which', !!st.gx && st.gx.pick && st.gx.ends.length > 0 && (AREA.preview || !!document.querySelector(phone() ? '#fx-pin-refs .rr-grp' : '#card .rr-grp')), titleOf(w)); pick(-1); }
    /* the pinned card's citations (design round 5): the titles on the card under "Cited by", then "Cites"; a row's click
       keeps its line and leaves the pin and the map alone; Cmd-click opens its link; the labels say which way; the
       lines and the rings are the rows the list shows; all lines off until asked */
    const cw = AREA.preview || phone() ? null : [...GX.refs.keys()].filter((i) => !M.TW[i]).map((i) => [i, refGroups(i)]).find(([, G]) => G.length >= 2 && G[0][0] === 'Cited by' && G[1][0] === 'Cites' && G.some(([, l]) => l.length > 4));
    if (cw) {
      const [w2, G] = cw, view = () => { stopFly(); st.view = clampV({ ...home, k: 3, cx: M.X[w2], cy: M.Y[w2] }); };
      st.lines = false; view(); pick(w2); draw(); await frame2(); draw();
      const card = $('card'), grps = card ? [...card.querySelectorAll('.rr-grp')] : [], heads = grps.map((g) => g.dataset.head), rows = (g) => g.querySelectorAll('.rr').length;
      const big = grps.find((g) => G.find((x) => x[0] === g.dataset.head)[1].length > 4), more = big && big.querySelector('.rr-more');
      ok('the pinned card lists “Cited by” then “Cites”, at most four rows each, with a “more” control; no count buttons, no name pills and no Copy link', heads[0] === 'Cited by' && heads[1] === 'Cites' && grps.every((g) => rows(g) <= 4 && rows(g) === Math.min(4, G.find((x) => x[0] === g.dataset.head)[1].length)) && /^Cited by \d+ works? on this map$/.test(grps[0].querySelector('.rr-h span').textContent) && !!more && /^\d+ more$/.test(more.textContent) && !card.querySelector('.ref-btn, .chip') && !card.querySelector('#card-copy, .copylink'),
        { work: M.ID[w2], heads, rows: grps.map(rows), more: more && more.textContent });
      const sameSet = () => { const a = new Set([...$('card').querySelectorAll('.rr')].map((li) => +li.dataset.o)), b = new Set(gxScene().ends.map((e) => e.i)); return a.size === b.size && [...a].every((o) => b.has(o)); };
      const ringed0 = sameSet(), lines0 = st.gx ? st.gx.lines : -1, lit0 = st.gx ? st.gx.ends.filter((o) => o.lit).length : -1;
      ok('lines off until asked: a pinned work rings the dots its list shows and draws no line; the switch reads “Show all lines”', !!st.gx && st.gx.ends.length > 0 && lines0 === 0 && lit0 === 0 && ringed0 && /^Show all lines$/.test(($('card').querySelector('.lines-btn') || {}).textContent || ''), { ends: st.gx && st.gx.ends.length, lines0, lit0, ringed0 });
      if (more) { const h = big.dataset.head, n = G.find((x) => x[0] === h)[1].length; more.click(); await frame2(); draw(); const g2 = $('card').querySelector('.rr-grp[data-head="' + h + '"]');
        ok('“N more” shows up to 8 more rows in place, and the map rings exactly the rows listed', !!g2 && rows(g2) === Math.min(12, n) && st.picked === w2 && sameSet(), { head: h, n, rows: g2 && rows(g2) }); }
      /* the pointer on a row: its line and a hover card that says which way the citation runs; off the row, both go */
      { const r1 = $('card').querySelector('.rr'), o = r1 ? +r1.dataset.o : -1;
        if (r1) r1.dispatchEvent(new PointerEvent('pointerenter', { pointerType: 'mouse' })); draw();
        const on = st.gxRow === o && !!st.gx && st.gx.ends.some((x) => x.i === o && x.lit) && tip.shown() && /the pinned work/.test(tip.el().textContent);
        if (r1) r1.dispatchEvent(new PointerEvent('pointerleave', { pointerType: 'mouse' })); draw();
        ok('the pointer on a row draws its line and shows its hover card with “Cites the pinned work” or “Cited by the pinned work”; off the row both go', !!r1 && on && st.gxRow === -1 && !tip.shown() && st.gx && st.gx.lines === 0, { row: r1 && M.ID[o] }); }
      /* a plain click on a row: its work to the middle of the map, the pin stays; a second click (the row says Back) flies back */
      const li = [...$('card').querySelectorAll('.rr')].find((x) => { const o = +x.dataset.o; return Math.hypot(VX(st.view, M.X[o]) - VX(st.view, M.X[w2]), VY(st.view, M.Y[o]) - VY(st.view, M.Y[w2])) > 40; });
      if (li) {
        const o = +li.dataset.o, v0 = st.view, fk0 = focusKey(st.focus);
        li.querySelector('.rr-main').dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); await wait(700); draw(); await frame2(); draw();
        const e = st.gx && st.gx.ends.find((x) => x.i === o), at = $('card') && $('card').querySelector('.rr[data-o="' + o + '"]'), v1 = st.view, i = v1.ins, wx = VX(v1, M.X[o]), wy = VY(v1, M.Y[o]);
        const card = $('card'), cr = card && !card.hidden ? card.getBoundingClientRect() : null, gr = glc.getBoundingClientRect(), under = !!cr && wx + gr.left > cr.left && wx + gr.left < cr.right && wy + gr.top > cr.top && wy + gr.top < cr.bottom;
        ok('a plain click on a row puts its work on the open map, clear of the card, and marks the row, its line and its label; the pin and the focus stay, the card stays in view and the row says Back',
          st.gxAt === o && !!e && e.lit && e.hot && st.gx.lines === 1 && !!at && at.classList.contains('is-at') && getComputedStyle(at.querySelector('.rr-back')).display !== 'none' && st.picked === w2 && focusKey(st.focus) === fk0
          && wx > i.l + 20 && wx < v1.W - i.r - 20 && wy > i.t + 20 && wy < v1.H - i.b - 20 && !!cr && !under && !!st.gxBack && Math.abs(st.gxBack.cx - v0.cx) < 1e-9,
          { row: M.ID[o], at: st.gxAt, lines: st.gx && st.gx.lines, picked: M.ID[st.picked], wx: Math.round(wx), wy: Math.round(wy), card: !!cr, under, docked: !!st.gxDock, cardBox: cr && [cr.left - gr.left, cr.top - gr.top, cr.right - gr.left, cr.bottom - gr.top].map(Math.round), pin: [VX(v1, M.X[w2]), VY(v1, M.Y[w2])].map(Math.round), open: [i.l, i.t, v1.W - i.r, v1.H - i.b].map(Math.round) });
        ok('… the label at that line’s end has its group’s word, “cited by” or “cites”, then the source and the title', !!e && (e.show || !!e.box) && new RegExp('^' + e.w + ' ').test(e.text || '') && /^(cited by|cites) \S+ \S/.test(e.text || ''), e && { w: e.w, text: e.text });
        { const mb = [...$('card').querySelectorAll('.rr-more, .nm-more')].find((b) => /^\d+ more$/.test(b.textContent)), l0 = $('card').style.left, t0 = $('card').style.top;
          if (mb) mb.click(); else refsChanged(); await frame2(); draw(); await frame2();
          const c2 = $('card'), b2 = c2.getBoundingClientRect();
          ok('… the card drawn again while the map is at that work (“N more”): it stays where it stands, on the screen, the row still marked', !c2.hidden && !!l0 && c2.style.left === l0 && b2.bottom <= innerHeight && !!c2.querySelector('.rr.is-at') && st.gxAt === o && !!st.gxDock,
            { by: mb ? mb.textContent : 'a redraw', hidden: c2.hidden, left: [l0, c2.style.left], top: [t0, c2.style.top], bottom: Math.round(b2.bottom) }); }
        $('card').querySelector('.rr[data-o="' + o + '"] .rr-main').dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true })); await wait(700); draw(); await frame2(); draw();
        ok('… a second click on it goes back: the view from before, no row marked, no line', st.gxAt === -1 && !st.gxBack && st.gx && st.gx.lines === 0 && st.picked === w2 && Math.abs(st.view.cx - v0.cx) < 1e-6 && Math.abs(st.view.cy - v0.cy) < 1e-6 && Math.abs(st.view.k - v0.k) < 1e-6 && !$('card').hidden,
          { at: st.gxAt, lines: st.gx && st.gx.lines, dx: st.view.cx - v0.cx, dy: st.view.cy - v0.cy }); }
      /* Cmd-click (Ctrl-click off a Mac) on a row: the work's link in a new tab, nothing else */
      { const r2 = [...$('card').querySelectorAll('.rr')].find((x) => hasUrl(+x.dataset.o)), opened = [], realOpen = window.open, v0 = st.view;
        window.open = (...a) => { opened.push(a); return null; };
        try { if (r2) r2.querySelector('.rr-main').dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, ...(ON_MAC ? { metaKey: true } : { ctrlKey: true }) })); await frame2(); } finally { window.open = realOpen; }
        const o = r2 ? +r2.dataset.o : -1;
        ok((ON_MAC ? 'Cmd' : 'Ctrl') + '-click on a row opens the work’s link in a new tab; the pin and the view stay', !!r2 && opened.length === 1 && opened[0][0] === urlOf(o) && opened[0][1] === '_blank' && /noopener/.test(opened[0][2] || '') && st.picked === w2 && st.gxAt === -1 && st.view === v0,
          { row: r2 && M.ID[o], opened: opened.map((x) => x[0]) }); }
      /* every label at a far end, with all lines on, starts with its group's word */
      { st.lines = true; draw(); await frame2(); draw(); const lab = st.gx ? st.gx.ends.filter((o) => o.text) : [];
        ok('with all lines on, every line has a row and every label starts with “cited by”, “cites” or its group’s word', lab.length > 0 && lab.every((o) => o.text.startsWith(o.w + ' ')) && st.gx.lines > 0 && st.gx.ends.every((o) => o.lit) && sameSet(), lab.slice(0, 4).map((o) => o.text));
        /* a white label off the open map: a click pins that work and the map flies there first */
        const sign = st.gx && st.gx.ends.find((o) => !o.on && o.show && o.box);
        if (sign) { const h = hitAt((sign.box[0] + sign.box[2]) / 2, (sign.box[1] + sign.box[3]) / 2); activate(h); const to = fly && fly.to;
          ok('a click on a white label at a line’s end pins that work and flies to it, so its card shows', !!h && h.kind === 'wt' && st.picked === sign.i && !!to && VX(to, M.X[sign.i]) > to.ins.l && VX(to, M.X[sign.i]) < to.W - to.ins.r && VY(to, M.Y[sign.i]) > to.ins.t && VY(to, M.Y[sign.i]) < to.H - to.ins.b, { label: sign.text, hit: h && h.kind, picked: M.ID[st.picked] }); stopFly(); }
        st.lines = true; }
      pick(-1);
    }
    stopFly(); commit({ where: null, what: null }, {}); st.view = home; draw(); await frame2();
  }
  st.lines = linesWere;
  st.noFade = false;
  return { passed: out.filter((o) => o.pass).length, failed: out.filter((o) => !o.pass), steps: out };
};
window.atlasState = () => ({ view: { ...st.view, ins: undefined }, focus: focusKey(st.focus), title: focusTitle(st.focus), n: fStats().n, F: { ...FJ }, src: st.lens.src.slice(), ask: !!st.ask, offer: !!st.offer,
  treat: st.treat, hist: { at: hist.at, top: hist.top }, picked: st.picked, hover: st.hover && { kind: st.hover.kind, id: st.hover.id }, tab: st.tab, jig: st.jig, panel: st.panel, sheet: st.sheet, sheetMin: st.sheetMin, tag: st.fscene && st.fscene.tag ? [st.fscene.tag.name, st.fscene.tag.sub] : null,
  drawn: st.drawn.length, drawnKinds: [...new Set(st.drawn.map((L) => L.kind))], lastDrawMs: st.lastDrawMs, J: { ...J }, dpr, cw: glc.width, ch: glc.height,
  sprites: sprites.size, pages: spritePages.length, lstats: { ...lstats }, titles: st.titles.length, tool: st.tool, lens: { on: LP.on, held: LP.held, stats: LP.stats },
  compass: { on: cx.on, status: cx.status, label: cx.label, from: cx.res && cx.res.from, marked: st.drawn.filter((L) => L.kind === 'cp').length } });
window.atlasLabelCounts = (centres) => {
  const keep = st.view, out = [];
  st.noFade = true;
  const C = centres || [['middle', 0.5, 0.5], ['densest word', TERMS[0][1], TERMS[0][2]]];
  for (const [name, cxx, cyy] of C) for (let n = 0; n <= 7; n++) {
    const k = Math.pow(1.6, n);
    st.view = clampV({ ...homeView(keep.W, keep.H), k, cx: n ? cxx : 0.5, cy: n ? cyy : 0.5 }); draw(); draw();
    const v = st.view, i0 = v.ins, inside = (L) => { const x = L.box.x + L.box.w / 2, y = L.box.y + L.box.h / 2; return x > i0.l && x < v.W - i0.r && y > i0.t && y < v.H - i0.b; };
    out.push({ at: name, k: +k.toFixed(2), words: st.drawn.filter((L) => L.kind === 't' && inside(L)).length, regions: st.drawn.filter((L) => L.kind === 'r' && inside(L)).length });
  }
  st.noFade = false; st.view = keep; draw();
  return out;
};
/* first paint: where the poster sat (by CSS alone, after poster.js) and where the map drew its square */
window.atlasPoster = () => { const c = st.posterCheck, a = POSTER && POSTER.at, v = c && c.v; return { css: placePoster.css || null, js: c && { left: c.r.left, top: c.r.top, width: c.r.width }, want: c && a ? { left: c.m.left + v.ox - v.s0 / 2 + a.x * v.s0, top: c.m.top + v.oy - v.s0 / 2 + a.y * v.s0, width: a.w * v.s0 } : null }; };
window.atlasViewAt = (k, x, y) => { stopFly(); st.view = clampV({ ...st.view, k: k || 1, cx: x == null ? 0.5 : x, cy: y == null ? 0.5 : y }); draw(); return { k: st.view.k, cx: st.view.cx, cy: st.view.cy }; };
window.atlasDrawn = () => { const c = glc.getBoundingClientRect(); return st.drawn.map((L) => ({ kind: L.kind, id: L.id, text: L.kind === 't' ? termText(L.id) : L.kind === 'r' ? REG[L.id].name : '', x: c.left + L.box.x + L.box.w / 2, y: c.top + L.box.y + L.box.h / 2, w: L.box.w, h: L.box.h, tw: (L.hit || L.box).w, th: (L.hit || L.box).h })); };
window.atlasDot = (n) => { const v = st.view, out = [], c = glc.getBoundingClientRect(); for (const i of ORDER) { const x = VX(v, M.X[i]), y = VY(v, M.Y[i]); if (x > v.ins.l + 40 && x < v.W - v.ins.r - 40 && y > 60 && y < v.H - v.ins.b - 20) { out.push({ i, id: M.ID[i], title: titleOf(i), x, y, pageX: x + c.left, pageY: y + c.top }); if (out.length >= (n || 1)) break; } } return out; };
/* titles when zoomed in, for the checks: the threshold, and what one view at zoom k draws */
window.atlasZT = {
  base() { const t0 = performance.now(), b = ztScale0(), ms = performance.now() - t0; return { base: b, medianNN: ztstats.medianNN, line: ZT.LINE, s0: st.view.s0, kAt: b / st.view.s0, ms: +ms.toFixed(1) }; },
  at(k, x, y) {
    stopFly(); st.view = clampV({ ...st.view, k, cx: x == null ? st.view.cx : x, cy: y == null ? st.view.cy : y });
    const b0 = ztstats.buildMs, t0 = performance.now(); drawNow(1e9); const ms = performance.now() - t0; drawNow(1e9);
    const n = ztStepOf(st.view.s0 * st.view.k), P = n >= 0 ? zt.steps[n] : null;
    return { k: +st.view.k.toFixed(2), step: n, placed: P ? P.at.size : 0, shown: ztstats.shown, hidden: ztstats.hidden, drawn: st.drawn.filter((L) => L.kind === 'zt').length, buildMs: +(ztstats.buildMs - b0).toFixed(1), firstMs: +ms.toFixed(1), frameMs: +st.lastDrawMs.toFixed(1), titleMs: +ztstats.frameMs.toFixed(2) };
  },
  views() {   // the self test's 3 deep views: titles shown, hidden at the frame, placed in view, dots in view
    commit({ where: null, what: null }, {}); const kT = ztScale0() / st.view.s0, o = [];
    for (const [k, x, y] of [[kT * 1.3, 0.62, 0.45], [kT * 2.4, 0.3, 0.55], [Math.min(K_MAX, kT * 4), TERMS[0][1], TERMS[0][2]]]) {
      st.view = clampV({ ...st.view, k, cx: x, cy: y }); drawNow(1e9); drawNow(1e9);
      const v = st.view, inV = (i) => { const X = VX(v, M.X[i]), Y = VY(v, M.Y[i]); return X > v.ins.l && X < v.W - v.ins.r && Y > v.ins.t && Y < v.H - v.ins.b; };
      const P = ztPlaced(v.s0 * v.k); let pl = 0, dots = 0; if (P) for (const i of P.at.keys()) if (inV(i)) pl++; for (const i of ORDER) if (inV(i)) dots++;
      o.push({ k: +v.k.toFixed(1), step: ztStepOf(v.s0 * v.k), dots, placedInView: pl, shown: ztstats.shown, hidden: ztstats.hidden, words: st.drawn.filter((L) => L.kind === 't').length });
    }
    return o;
  },
  stats() { return { ...ztstats, sprites: sprites.size, pages: spritePages.length, steps: zt.steps.map((P) => P && P.at.size) }; },
  /* the frame's JS ms through a pan and a zoom at a deep view (real frames, drawNow(2.5)), titles on or off */
  async bench(on, k) {
    setJ('ti', !!on); stopFly(); st.view = clampV({ ...st.view, k: k || 18, cx: 0.62, cy: 0.45 }); drawNow(1e9); await wait(600);
    const rf = () => new Promise((r) => { requestAnimationFrame(r); setTimeout(r, 20); }), pan = [], zoom = [];
    for (let n = 0; n < 90; n++) { await rf(); st.view = panPx(st.view, n % 30 < 15 ? 9 : -9, 3); drawNow(2.5); pan.push(st.lastDrawMs); }
    for (let n = 0; n < 60; n++) { await rf(); st.view = zoomAround(st.view, n < 30 ? 1.025 : 1 / 1.025, st.view.ox, st.view.oy); drawNow(2.5); zoom.push(st.lastDrawMs); }
    const q = (a, p) => { const x = [...a].sort((u, w) => u - w); return +x[Math.floor(p * (x.length - 1))].toFixed(2); };
    setJ('ti', true);
    return { on: !!on, pan: { med: q(pan, 0.5), p90: q(pan, 0.9), max: q(pan, 1) }, zoom: { med: q(zoom, 0.5), p90: q(zoom, 0.9), max: q(zoom, 1) } };
  },
};
