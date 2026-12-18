/* input.js: pointer, touch, wheel and keys. Drag pans (a flick glides), the wheel and a pinch zoom around the
   pointer, a double click zooms in (Shift: out), Shift-drag draws a box, a click or tap opens what it hits: a dot (a
   dot right under the pointer wins), then a label, then the nearest dot within 8 px (14 on touch); open ground at zoom
   2.6 or more opens its cluster. A long press on touch opens a held lens there. A hover changes the DOM card and ring;
   a word or name hovered asks for one frame. A double click acts once: its second click opens nothing (the browser's
   own click count says which click it is), then the dblclick zooms.
   A new tool or view (the lens, a box drag, find, the jig, debug) or the pointer leaving the map hides an unpinned
   hover card at once (dropHover); the pinned card stays.
   Cmd-click on a Mac (Ctrl-click elsewhere) or a middle click on what a click would pin (a dot, a title on the map, a
   title the lens names) opens the work's link in a new tab and changes nothing else: one pinned work, its neighbours
   read one by one.
   Exports: hitAt, setHover, dropHover, activate, hint, zoomBy, fitHome, pointerOn, openTabAt. */
const local = (e) => { const r = glc.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
const pointers = new Map();
let hoverQ = null, hoverRaf = 0, lastPointerType = 'mouse', outside = true;
/* how far a tap reaches, in CSS px: right under the finger; the reach for a work the focus selects (a tap goes to it
   before any other dot); the plain reach when nothing is selected or faded */
const TAP = { under: 6, favour: 22, near: 14, exact: 2, slop: 10 };   // exact: past a dot's own radius, when the dots are not drawn yet; slop: a word or name that near a finger is hit
function hitAt(px, py, touch) {
  const named = gxHit(px, py, touch); if (named) return named;   // the name of something connected (graph.js)
  const v = st.view, x = WX(v, px), y = WY(v, py), s = v.s0 * v.k, r = dotRad(v.k);
  // a dot you cannot see is not under the pointer: at the whole map only the focus's works and the pinned dot are
  const fm = dotFade(v.k) < 0.3 ? focusMask() : null;
  const okFn = dotFade(v.k) < 0.3 ? (i) => i === st.picked || (!!fm && fm[i] === 1) : null;
  /* a finger at a zoom where the dots are not drawn yet: the words and names win. A dot still drawn there (the focus's,
     the pinned one) wins only right on it (its own radius and TAP.exact more); else a word or name within TAP.slop of
     the finger. Then the rules below */
  if (touch && okFn) {
    const on = nearestItem(x, y, (r + TAP.exact) / s, okFn); if (on >= 0) return { kind: 'i', id: on };
    const L = labelUnder(px, py) || labelNear(px, py, TAP.slop); if (L) return L;
  }
  if (touch) { const h = tapHit(px, py, x, y, s, r, okFn); if (h !== undefined) return h; }
  const close = nearestItem(x, y, Math.max(touch ? TAP.under : 3, r + 1) / s, okFn);
  if (close >= 0) return { kind: 'i', id: close };
  const L = labelUnder(px, py); if (L) return L;
  const it = nearestItem(x, y, Math.max(touch ? TAP.near : 8, r + 4) / s, okFn);
  return it >= 0 ? { kind: 'i', id: it } : null;
}
/* the word or name nearest the point whose box is within d px of it (a finger's slop), or null */
function labelNear(px, py, d) {
  let best = null, bd = d;
  for (const L of st.drawn) {
    if (L.kind === 'zt' || L.kind === 'wt') continue;
    const b = L.box, dx = Math.max(b.x - px, 0, px - b.x - b.w), dy = Math.max(b.y - py, 0, py - b.y - b.h), e = Math.hypot(dx, dy);
    if (e <= bd) { bd = e; best = L; }
  }
  return best && { kind: best.kind, id: best.id, label: best };
}
function labelUnder(px, py) {   // a label's own box first, then a region name's finger box (labels.js: at least REG_TAP each way)
  for (const k of ['box', 'hit']) for (let i = st.drawn.length - 1; i >= 0; i--) {
    const L = st.drawn[i], b = L[k];
    if (b && px >= b.x && px <= b.x + b.w && py >= b.y && py <= b.y + b.h) return L.kind === 'zt' ? { kind: 'i', id: L.id, label: L } : { kind: L.kind, id: L.id, label: L };   // a title when zoomed in is its dot
  }
  return null;
}
/* a finger favours what is selected. While a focus is open or a filter fades works, a tap goes, in this order, to: the
   pinned work's own dot; a selected work right under the finger; a word or name under it; the nearest selected work
   within TAP.favour; any work still drawn in full right under the finger; a faded work right under it. A faded work
   (outside the time range or the sources) never wins over one drawn in full. This is a nearest search on the hover
   grid in tiers, each tier a few grid cells, not a Voronoi diagram: a diagram would have to be built again for every
   focus and filter, and the tiers give the same answer for a tap. Returns undefined when nothing is selected or faded
   (the plain rules then hold) */
function tapHit(px, py, x, y, s, r, okFn) {
  const fm = focusMask(), lm = lensMask(), mw = MW(), allTime = st.win[0] === 0 && st.win[1] === LASTM;
  if (!fm && !lm && (mw || allTime)) return undefined;
  const shown = (i) => (!lm || !!lm[i]) && (!!mw || CA.dotInW(M, i, st.win)), chosen = (i) => (!fm || fm[i] === 1) && shown(i);
  const and = (f) => (okFn ? (i) => okFn(i) && f(i) : f), under = Math.max(TAP.under, r + 1) / s, got = (i) => (i >= 0 ? { kind: 'i', id: i } : null);
  if (st.picked >= 0 && !M.TW[st.picked] && (M.X[st.picked] - x) ** 2 + (M.Y[st.picked] - y) ** 2 <= under * under) return got(st.picked);
  return got(nearestItem(x, y, under, and(chosen))) || labelUnder(px, py) || got(nearestItem(x, y, Math.max(TAP.favour, r + 4) / s, and(chosen)))
    || got(nearestItem(x, y, under, and(shown))) || got(nearestItem(x, y, under, okFn));
}
const HOV_KIND = { i: 'a dot', t: 'a word', r: 'a region name', m: 'a mark', cp: 'a compass mark', sp: 'another spot of the word', wt: 'a title in place', gn: 'a connected name' };
function setHover(h, cx0, cy0) {
  const was = st.hover;
  st.hover = h;
  const same = (was ? was.kind + ':' + was.id : '') === (h ? h.kind + ':' + h.id : '');
  mapEl.classList.toggle('is-hot', !!h);
  if (h && !((h.kind === 'i' || h.kind === 'wt') && h.id === st.picked)) { tip.show(tipFor(h), cx0, cy0); tipOffTag(cx0, cy0); } else tip.hide();
  if (!same) {
    trace('input', 'hover ' + (h ? h.kind + ':' + h.id : 'none'), h ? 'hit test: ' + (HOV_KIND[h.kind] || h.kind) + ' under the pointer' : 'nothing under the pointer');
    const word = (q) => q && (q.kind === 't' || q.kind === 'r' || q.kind === 'cp');
    if (word(h) || word(was)) redraw();   // a word or name is redrawn in ink: one frame
    placeHoverRing();                    // a dot: only the ring moves
    if (HOOK.hover) HOOK.hover(h);
  }
}
function queueHover(px, py, cx0, cy0) {
  hoverQ = [px, py, cx0, cy0];
  if (!hoverRaf) hoverRaf = requestAnimationFrame(() => { hoverRaf = 0; const q = hoverQ; if (q && !st.drag && !outside && !(LP.on && !LP.held)) setHover(hitAt(q[0], q[1]), q[2], q[3]); });   // a free lens has no map hover
}
/* hide the hover card and ring now, and drop a hover still queued for the next frame (a pinned card is not a hover
   card: it stays). Without it a hover card stayed on while a new tool came up */
function dropHover(why) {
  cancelAnimationFrame(hoverRaf); hoverRaf = 0; hoverQ = null;
  const had = !!st.hover || tip.shown();
  if (st.hover) setHover(null);
  tip.hide();
  if (had) trace('input', 'hover card hidden', why);
}
function activate(h, px, py) {
  if (!h) { const v = st.view, o = px == null ? -1 : ownerAtWorld(WX(v, px), WY(v, py)); return o >= 0 && st.view.k >= 2.6 ? openPlace('c', o, 'map') : undefined; }
  if (h.kind === 'wt' && (h.gx || (h.label && h.label.gx))) goWork(h.id);   // a listed work's ring or label (graph.js): a dot off the open map is flown to first, so its card shows
  else if (h.kind === 'i' || h.kind === 'wt') clickWork(h.id);
  else if (h.kind === 't') wordClick(h.id);
  else if (h.kind === 'sp') openSpot(h.id, 'spot');
  else if (h.kind === 'r') openPlace('r', h.id, 'map');
  else if (h.kind === 'gn') openNode(GX.nodes[h.id]);
  else if (h.kind === 'cp') hopTo(h.id);
  else if (h.kind === 'm') { const m = MARKS[h.id]; if (m.key === 'knot') openPlace('c', MK.knot_cluster, 'mark'); else if (m.key === 'edge') openPlace('c', MK.edge_cluster, 'mark'); else if (m.key === 'bridge') setWhat({ k: 'p', t: MK.bridge_phrase, how: 'mark' }); }
}
/* the work a plain click at the point would pin, or -1: a title the lens names (with the lens up nothing else on the map
   takes a click), else nothing when a ring name is there (it comes first), else a dot or a title on the map */
function workAt(px, py) {
  if (LP.on) { const k = loupeHit(px, py); if (k >= 0) return LP.hits[k].i; }   // the lens's titles first; a dot beside the lens (or under it) answers as without it
  if (ringHit(px, py)) return -1;
  const h = hitAt(px, py, false); return h && (h.kind === 'i' || h.kind === 'wt') ? h.id : -1;
}
/* Cmd-click, Ctrl-click or a middle click: that work's link in a new tab; the pin, a held lens and the panels stay */
let tabSoon = null;   // [link, when]: the link the click after this pointerup opens. A click is what every browser's pop-up blocker lets through; a pointerup is not that everywhere
function openTabAt(px, py, how, soon) {
  const i = workAt(px, py), url = i >= 0 && hasUrl(i) ? urlOf(i) : '';
  trace('input', how + ' at ' + Math.round(px) + ',' + Math.round(py), i < 0 ? 'no work there: nothing opens' : url ? 'opened ' + M.ID[i] + ' in a new tab' : M.ID[i] + ' has no link: nothing opens');
  if (url && soon) tabSoon = [url, performance.now()]; else if (url) window.open(url, '_blank', 'noopener');
}
glc.addEventListener('click', () => { const t = tabSoon; tabSoon = null; if (t && performance.now() - t[1] < 700) window.open(t[0], '_blank', 'noopener'); });
/* the intro folds away by itself on the first pan or zoom */
function firstGesture() { if (st.intro && !st.gestured) { st.gestured = true; st.intro = false; $('intro').dataset.open = '0'; $('intro-x').textContent = 'Show'; $('intro-x').setAttribute('aria-expanded', 'false'); scheduleHash(); markCtl(); redraw(); } }
glc.addEventListener('pointerdown', (e) => {
  if ((e.button !== 0 || (e.ctrlKey && ON_MAC)) && e.pointerType === 'mouse') return;   // Ctrl and click is the Mac's right click: its menu takes the pointerup, so no drag starts. Elsewhere Ctrl-click opens a new tab (openTabAt)
  lastPointerType = e.pointerType || 'mouse'; outside = false;
  const prevFly = fly;
  if (!(e.pointerType === 'mouse' && (ON_MAC ? e.metaKey : e.ctrlKey))) { stopFly(); stopInertia(); }   // Cmd-click (Ctrl-click) opens a tab and changes nothing else: a flight under way goes on
  const [px, py] = local(e);
  if (st.drag && st.drag.kind === 'pinch') { pointers.set(e.pointerId, [px, py]); return; }   // a third finger changes nothing
  pointers.set(e.pointerId, [px, py]);
  if (pointers.size === 2) {   // two fingers: pinch to zoom around their middle (and pan with it)
    const [a, b] = [...pointers.values()];
    if (st.drag && st.drag.longT) clearTimeout(st.drag.longT);
    st.drag = { kind: 'pinch', d0: Math.hypot(a[0] - b[0], a[1] - b[1]) || 1, view: st.view, mid: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], moved: 99 };
    return;
  }
  const box = e.shiftKey && e.pointerType === 'mouse';
  st.drag = { kind: box ? 'box' : 'pan', x0: px, y0: py, view: st.view, moved: 0, trail: [[performance.now(), px, py]], touch: e.pointerType !== 'mouse', prevFly, tab: e.pointerType === 'mouse' && (ON_MAC ? e.metaKey : e.ctrlKey) };   // tab: Cmd (Ctrl) held, a click opens a new tab
  if (st.drag.touch) st.drag.longT = setTimeout(() => { const d = st.drag; if (d && d.kind === 'pan' && d.moved < 6) { d.long = true; setTool('lens', [px, py]); trace('input', 'long press', 'a held lens'); } }, 520);
  try { glc.setPointerCapture(e.pointerId); } catch (err) { /* synthetic events */ }
  if (box) { mapEl.classList.add('is-boxing'); dropHover('a box drag started'); }
  tip.hide();
});
/* the mouse event after a pointerdown carries the click count: a second click is the half of a double click. It opens
   nothing, and the flight the first click started goes on (the dblclick that follows replaces it with a zoom). */
glc.addEventListener('mousedown', (e) => {
  const d = st.drag;
  if (!d || e.detail < 2 || d.kind !== 'pan') return;
  d.dbl = true;
  if (d.prevFly && !fly) { fly = d.prevFly; requestAnimationFrame(() => redraw()); }
});
glc.addEventListener('pointermove', (e) => {
  outside = false;
  const [px, py] = local(e), d = st.drag, v = st.view;
  if (pointers.has(e.pointerId)) pointers.set(e.pointerId, [px, py]);
  if (!d && LP.on && e.pointerType === 'mouse') { if (loupeMove(px, py, e.clientX, e.clientY)) queueHover(px, py, e.clientX, e.clientY); return; }
  if (!d) { if (e.pointerType === 'mouse' && !ringHover(px, py)) queueHover(px, py, e.clientX, e.clientY); return; }
  if (e.pointerType === 'mouse' && e.buttons === 0 && d.kind !== 'pinch') { endDrag(e, true); return; }   // the button came up where no pointerup reached the map (a menu, another window): the drag ends here
  if (d.kind === 'pinch') {
    if (pointers.size < 2) return;
    const [a, b] = [...pointers.values()], dd = Math.hypot(a[0] - b[0], a[1] - b[1]), mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    st.view = panPx(zoomAround(d.view, dd / d.d0, d.mid[0], d.mid[1]), mid[0] - d.mid[0], mid[1] - d.mid[1]); firstGesture(); redraw(); return;
  }
  d.moved = Math.max(d.moved, Math.hypot(px - d.x0, py - d.y0));
  if (d.long) return;
  if (d.kind === 'pan') {
    if (d.moved > 3) { if (d.longT && d.moved > 6) { clearTimeout(d.longT); d.longT = 0; } mapEl.classList.add('is-panning'); if (st.hover) setHover(null); firstGesture(); }
    st.view = panPx(d.view, px - d.x0, py - d.y0);
    d.trail.push([performance.now(), px, py]); if (d.trail.length > 6) d.trail.shift();
    redraw(); return;
  }
  if (d.kind === 'box' && d.moved > 4) {
    if (!d.box) dirty.dots = true;   // the focus's dots are drawn as the rest while a box is drawn
    d.box = CA.normBox([WX(v, d.x0), WY(v, d.y0)], [WX(v, px), WY(v, py)]).map((x) => Math.round(x * 10000) / 10000);
    d.n = dragCount(d.box);
    redraw();
  }
});
function endDrag(e, cancel) {
  pointers.delete(e.pointerId);
  const d = st.drag;
  if (!d) return;
  if (d.longT) clearTimeout(d.longT);
  if (d.kind === 'pinch') {
    if (pointers.size === 1) {   // one finger stays after a pinch: it pans, and its lift is never a tap
      const [q] = [...pointers.values()];
      st.drag = { kind: 'pan', x0: q[0], y0: q[1], view: st.view, moved: 99, trail: [], touch: true };
    } else if (pointers.size === 0) { st.drag = null; mapEl.classList.remove('is-panning'); scheduleHash(); redraw(); }
    return;
  }
  st.drag = null;
  mapEl.classList.remove('is-panning', 'is-boxing');
  if (d.long) { redraw(); return; }
  const [px, py] = local(e);
  if (!cancel && d.tab && d.moved <= 4) { if (!d.dbl) openTabAt(px, py, ON_MAC ? 'Cmd-click' : 'Ctrl-click', true); return; }   // before the lens: a held lens stays held. A drag with Cmd still pans
  if (!cancel && d.moved <= (d.touch ? 8 : 4) && LP.on) {
    const k = loupeHit(px, py); if (d.touch) tapDone = [performance.now(), e.clientX, e.clientY];
    if (k >= 0 && loupeOnLink(k, px, py)) { const i = LP.hits[k].i; trace('input', 'lens link mark click', 'opened ' + M.ID[i] + ' in a new tab; nothing pinned'); tabSoon = [urlOf(i), performance.now()]; }   // the mark is drawn only on a title with a link
    else if (k >= 0) { trace('input', 'lens title click', M.ID[LP.hits[k].i]); clickWork(LP.hits[k].i); }
    else if (d.touch) { LP.x = px; LP.y = py; LP.held = true; trace('input', 'lens moved', 'a tap'); drawOverlayNow(); }
    else { LP.held = !LP.held; if (!LP.held) { LP.x = px; LP.y = py; } trace('input', 'lens ' + (LP.held ? 'held' : 'free'), 'a click'); drawOverlayNow(); }
    return;
  }
  if (!cancel && d.dbl && d.moved <= 4) { trace('input', 'second click of a double click', 'nothing opens; the dblclick zooms'); return; }
  if (!cancel && d.moved <= (d.touch ? 8 : 4)) { const rn = ringHit(px, py); if (rn) { if (d.touch) tapDone = [performance.now(), e.clientX, e.clientY]; ringGo(rn); return; } }   // a ring name (ring.js) comes before what lies under it
  if (!cancel && d.moved <= (d.touch ? 8 : 4)) { const h = hitAt(px, py, d.touch); if (d.touch) tapDone = [performance.now(), e.clientX, e.clientY];
    if (phone() && st.picked >= 0 && !h) { trace('input', 'tap on open ground', 'the docked card closes first'); pick(-1); return; } trace('input', 'click at ' + Math.round(px) + ',' + Math.round(py), h ? 'hit ' + h.kind + ':' + h.id : 'open ground'); activate(h, px, py); return; }
  trace('input', d.kind === 'box' ? 'box drag end' : 'pan end', 'moved ' + Math.round(d.moved) + ' px');
  if (d.kind === 'box') { dirty.dots = true; if (!cancel && d.box && Math.abs(px - d.x0) >= 6 && Math.abs(py - d.y0) >= 6) setBox(d.box, 'drawn'); }
  else if (!cancel && d.trail.length >= 2) {
    const a = d.trail[0], b = d.trail[d.trail.length - 1], dt = b[0] - a[0];
    if (dt > 0 && dt < 120 && performance.now() - b[0] < 60) { const vx = (b[1] - a[1]) / dt, vy = (b[2] - a[2]) / dt; if (Math.hypot(vx, vy) > 0.35) glide(vx, vy); }
  }
  scheduleHash(); redraw();
}
glc.addEventListener('pointerup', (e) => endDrag(e, false));
/* a tap's own click comes after its pointerup, at the same point. When the tap opened a card there (a work's card
   docks low on a phone), that click would land on the card's place link and open the place: it is dropped */
let tapDone = null;
document.addEventListener('click', (e) => {
  const t = tapDone; tapDone = null;
  if (t && performance.now() - t[0] < 600 && Math.hypot(e.clientX - t[1], e.clientY - t[2]) < 12 && !glc.contains(e.target)) { e.preventDefault(); e.stopPropagation(); trace('input', 'a tap’s click dropped', 'it fell on what the tap opened'); }
}, true);
glc.addEventListener('pointercancel', (e) => endDrag(e, true));
/* the middle button: a new tab, as on a link. Its press starts no drag (pointerdown takes the left button only); its
   mousedown default is stopped so Windows starts no autoscroll and Linux pastes nothing */
glc.addEventListener('mousedown', (e) => { if (e.button === 1) e.preventDefault(); });
glc.addEventListener('auxclick', (e) => { if (e.button !== 1) return; e.preventDefault(); const [px, py] = local(e); openTabAt(px, py, 'middle click'); });
glc.addEventListener('pointerleave', (e) => {
  if (e.pointerType !== 'mouse') return;
  outside = true; clearTimeout(wheelT);
  dropHover('the pointer left the map');
});
glc.addEventListener('pointerenter', () => { outside = false; });
glc.addEventListener('contextmenu', (e) => { if (lastPointerType !== 'mouse') e.preventDefault(); });
glc.addEventListener('dblclick', (e) => { e.preventDefault(); const [px, py] = local(e); zoomBy(e.shiftKey ? 0.5 : 2, px, py, true); });
let wheelT = 0;
glc.addEventListener('wheel', (e) => {
  e.preventDefault();
  if (LP.on && e.shiftKey && !e.ctrlKey) {
    const unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? (st.view.H || 800) : 1, dd = Math.abs(e.deltaY) >= Math.abs(e.deltaX) ? e.deltaY : e.deltaX;
    LP.R = Math.max(LOUPE_R[0], Math.min(LOUPE_R[1], LP.R * Math.exp(-dd * unit * 0.004)));
    drawOverlayNow(); return;
  }
  stopFly(); stopInertia(); firstGesture();
  const [px, py] = local(e), unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? (st.view.H || 800) : 1;
  const f = Math.exp(-e.deltaY * unit * (e.ctrlKey ? 0.01 : 0.0022));
  st.view = zoomAround(st.view, Math.max(0.5, Math.min(2, f)), px, py);
  redraw();
  outside = false;
  clearTimeout(wheelT); wheelT = setTimeout(() => { trace('input', 'wheel end', 'zoom ' + st.view.k.toFixed(2)); scheduleHash(); if (!outside) queueHover(px, py, e.clientX, e.clientY); }, 140);
  if (st.hover) setHover(null);
}, { passive: false });
/* Safari sends a trackpad pinch as gesture events, not as a wheel with Ctrl: zoom around the pointer, and keep the
   page itself from zooming. Two fingers on a touch screen fire them too; the pointers above handle those. */
let pinch0 = null;
glc.addEventListener('gesturestart', (e) => { e.preventDefault(); if (pointers.size) return; stopFly(); stopInertia(); firstGesture(); pinch0 = st.view; if (st.hover) setHover(null); });
glc.addEventListener('gesturechange', (e) => { e.preventDefault(); if (!pinch0 || !(e.scale > 0)) return; const [px, py] = local(e); st.view = zoomAround(pinch0, e.scale, px, py); redraw(); });
glc.addEventListener('gestureend', (e) => { e.preventDefault(); if (!pinch0) return; pinch0 = null; trace('input', 'pinch end', 'zoom ' + st.view.k.toFixed(2)); scheduleHash(); });
/* the page itself never zooms: a pinch that starts on the name, the find field, a chip or the sheet would zoom the whole
   page in Safari (it does not honour touch-action there), and a page zoomed in or out leaves the map's own zoom broken
   (seen on an iPhone, 9 Dec 2026). Safari's gesture events and a second finger's touchmove are stopped everywhere;
   the map keeps its own pinch (pointers above, gesture events on the canvas) */
for (const ty of ['gesturestart', 'gesturechange', 'gestureend']) document.addEventListener(ty, (e) => { if (e.target !== glc) e.preventDefault(); }, { passive: false });
document.addEventListener('touchmove', (e) => { if (e.touches.length > 1 && e.target !== glc) e.preventDefault(); }, { passive: false });
function zoomBy(f, px, py, smooth) {
  const v = st.view, to = zoomAround(v, f, px == null ? v.ox : px, py == null ? v.oy : py);
  setHover(null);
  if (smooth) flyTo(to, 220); else { stopInertia(); st.view = to; redraw(); scheduleHash(); }
}
const fitHome = () => { flyTo(homeView(st.view.W, st.view.H), 280); };
let hintT = 0;
function hint(text) { const h = $('hint'); h.textContent = text; h.hidden = false; clearTimeout(hintT); hintT = setTimeout(() => { h.hidden = true; }, 1800); }
$('zoomctl').addEventListener('click', (e) => {
  const b = e.target.closest('button[data-z]');
  if (!b) return;
  if (b.dataset.z === 'in') zoomBy(1.6, null, null, true); else if (b.dataset.z === 'out') zoomBy(1 / 1.6, null, null, true); else fitHome();
});
document.addEventListener('keydown', (e) => { if (e.key === 'Shift') mapEl.classList.add('is-shift'); });
document.addEventListener('keyup', (e) => { if (e.key === 'Shift') mapEl.classList.remove('is-shift'); });
window.addEventListener('blur', () => mapEl.classList.remove('is-shift'));
/* keys on the map, or anywhere outside a field */
function mapKey(e) {
  const v = st.view, step = 90, pan = { ArrowLeft: [1, 0], ArrowRight: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key];
  if (pan) { e.preventDefault(); flyTo(panPx(v, pan[0] * step, pan[1] * step), 120); }
  else if (e.key === '+' || e.key === '=') { e.preventDefault(); zoomBy(1.5, null, null, true); }
  else if (e.key === '-' || e.key === '_') { e.preventDefault(); zoomBy(1 / 1.5, null, null, true); }
  else if (e.key === '0') { e.preventDefault(); fitHome(); }
  else if (e.key === ',' || e.key === '.') { e.preventDefault(); shiftWindow(e.key === '.' ? 1 : -1); }
  else if (e.key === 'p' || e.key === 'P') { e.preventDefault(); togglePlay(); }
  else if (e.key === 'l' || e.key === 'L') { e.preventDefault(); setTool(st.tool === 'lens' ? 'pan' : 'lens'); }
  else if (e.key === 'b' || e.key === 'B') { e.preventDefault(); const r = visRect(v), dx = (r[2] - r[0]) / 4, dy = (r[3] - r[1]) / 4; setBox([r[0] + dx, r[1] + dy, r[2] - dx, r[3] - dy], 'key'); }
  else if (e.key === 'Enter' && (e.target === glc || e.target === mapEl)) { e.preventDefault(); const it = nearestItem(v.cx, v.cy, 30 / (v.s0 * v.k)); if (it >= 0) clickWork(it); }
  else if (e.key === '[') { e.preventDefault(); goHist(-1); }
  else if (e.key === ']') { e.preventDefault(); goHist(1); }
}
/* Esc closes the latest thing from anywhere but a field (a link or a button in the panel or a card too); [ and ]
   also work on a link; the other keys only on the map or the page itself */
document.addEventListener('keydown', (e) => {
  if (e.metaKey || e.ctrlKey || e.altKey) return;
  const t = e.target, tag = (t && t.tagName) || '';
  if (/INPUT|SELECT|TEXTAREA/.test(tag) && !(e.key === 'Escape' && t.type === 'checkbox')) return;   // Esc on the sources list's boxes closes it
  if (e.key === 'Escape' && $('maps') && $('maps').matches(':popover-open')) return;   // the map menu is open: the browser closes it, and the map keeps its place
  if (e.key === 'Escape') { trace('input', 'key Escape', tag === 'MAIN' || tag === 'CANVAS' ? 'on the map' : 'on ' + tag.toLowerCase()); escape(); tip.hide(); return; }
  if (tag === 'A' && (e.key === '[' || e.key === ']')) { e.preventDefault(); goHist(e.key === ']' ? 1 : -1); return; }
  if (tag === 'BUTTON' && t !== mapEl) return;
  if (t !== mapEl && t !== document.body && !(t && t.closest && t.closest('#map'))) return;
  trace('input', 'key ' + e.key, 'on the map');
  mapKey(e);
});
$('intro-x').addEventListener('click', () => { st.intro = !st.intro; $('intro').dataset.open = st.intro ? '1' : '0'; $('intro-x').textContent = st.intro ? 'Hide' : 'Show'; $('intro-x').setAttribute('aria-expanded', String(st.intro)); relayout(); });
/* the Method link: the Method page when the public build has it (build_site.py sets METHOD_PAGE), else the About tab */
const METHOD_PAGE = '';
/* the maker line's Licences link: the Method page's licences and credits, in a build that has that page */
if (METHOD_PAGE && AREA.maker) { $('attrib-lic').href = METHOD_PAGE + '#rights'; $('attrib-more').hidden = false; }
for (const b of document.querySelectorAll('.topbar nav.about a[data-about]')) if (METHOD_PAGE) b.href = METHOD_PAGE;   // a plain link: a new tab and Copy link work on it
else b.addEventListener('click', (e) => {
  e.preventDefault(); setPanelOpen(true); showAbout(b.dataset.about);
});
/* a synthetic pointer event at a point of the map (the self test's and the verify loop's hands) */
function pointerOn(el, type, x, y, extra) {
  const r = el.getBoundingClientRect();
  const o = { bubbles: true, cancelable: true, clientX: r.left + x, clientY: r.top + y, button: 0, buttons: type === 'pointerup' ? 0 : 1, pointerId: 7, pointerType: 'mouse', isPrimary: true, ...(extra || {}) };
  el.dispatchEvent(new PointerEvent(type, o));
}
