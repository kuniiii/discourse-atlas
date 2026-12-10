/* view.js: the view (Google Maps style), the canvas size, flights and the glide after a flick.
   A view: W x H the stage (under the bar on a laptop, the whole screen on a phone); ins the insets of the open area (jig, panel, strip); (ox, oy) the open area's
   centre and (cx, cy) the map point drawn there; s0 pixels per map unit at zoom 1; k the zoom.
   Exports: VX, VY, WX, WY, K_MIN, K_MAX, phone, insets, homeView, clampV, zoomAround, panPx, visRect, fitTo,
   flyTo, stopFly, fly, glide, stopInertia, sizeCanvas, layoutOverlays, placeChips, fitLegend, chipsMoved, dpr, zoomT, dotRad, dotAlpha, dotFade. */
const K_MIN = 1, K_MAX = 40, MARGIN = 0.2, PIXEL_BUDGET = 8.3e6;
let dpr = 1;
const VX = (v, x) => v.ox + (x - v.cx) * v.s0 * v.k;
const VY = (v, y) => v.oy + (y - v.cy) * v.s0 * v.k;
const WX = (v, px) => v.cx + (px - v.ox) / (v.s0 * v.k);
const WY = (v, py) => v.cy + (py - v.oy) / (v.s0 * v.k);
const phone = () => innerWidth <= 700;
const mapEl = $('map');
/* what stands over the map's upper edge: the bar on a laptop (the stage starts under it); on a phone the stage runs
   to the top of the screen and the name and the find field float over it, so this is that row's lower edge */
const topRow = () => phone() ? document.querySelector('.topbar').offsetHeight : mapEl.offsetTop;
/* a phone's sheet has three stops (st.sheet: 0 peek, 1 half, 2 full); their heights, as page.html's --peek, --half and
   --full have them. The map and the overlays are laid out for the peek or the half stop: at full the sheet covers them. */
let safeB = 0;   // the bottom safe area, read from the sheet's scroll area at each layout
function sheetStops() {
  const H = innerHeight, full = Math.max(120, H - topRow() - 8);
  return [Math.min(48 + safeB, full), Math.min(Math.max(300, Math.min(0.47 * H, 440)), full), full];
}
/* a finger is the pointer: a phone, or any touch screen with the laptop layout */
const touchy = () => phone() || matchMedia('(pointer: coarse)').matches;
const sheetH = () => phone() ? sheetStops()[Math.min(st.sheet, 1)] : 0;
/* the row of chips for what is applied stands under the top row on a phone, and 10 px under the bar on a wider
   screen; it takes room at the open map's upper edge. The map's names, the focus tag, a flight's frame, the lens's
   names and (on a phone) the map's buttons keep clear of it; on a wider screen the intro and the legend move down
   under it. The map's home position does not count it, so the map never shifts or changes scale when a chip comes or goes */
const chipRoom = () => { const r = $('chips'); return r.hidden ? 0 : r.offsetHeight + (phone() ? 6 : 10); };
/* the time strip takes room on the map: always on a laptop; on a phone only while its button has it open, over the peek */
const stripUp = () => !phone() || (!!st.timeOpen && st.sheet === 0);
function insets() {
  const W = mapEl.clientWidth || 1280, P = phone();
  const l = P ? 0 : st.jig ? Math.min(W * 0.4, $('jig').offsetWidth || 256) : 0;
  const r = P ? 0 : st.panel ? Math.min(W * 0.5, ($('panel').offsetWidth || 372) + 12) : 0;
  const sheet = sheetH();
  /* a phone: the open area starts 6 px under the floating row, and under the chips when some stand there (labels,
     callouts and the lens list keep out from under them; the map itself draws to the top of the screen). The time
     strip, when open, stands 26 px over the peek */
  const chip = chipRoom();
  return { l, r, t: (P ? topRow() + 6 : 44) + chip, b: P ? (stripUp() ? ($('time').offsetHeight || 80) + 40 : 22) + sheet : ($('time').offsetHeight || 64) + 22 + sheet, chip };
}
function homeView(W, H) {
  const ins = insets(), top = ins.t - ins.chip, aw = Math.max(200, W - ins.l - ins.r), ah = Math.max(120, H - top - ins.b);
  return { W, H, s0: Math.min(aw - (phone() ? 16 : 110), ah - 16), k: 1, cx: 0.5, cy: 0.5, ox: ins.l + aw / 2, oy: top + ah / 2, ins };
}
/* the chip row came, went or wrapped to another line: the open area's upper edge moves with it. The map stays as it
   is (also one in flight); the names, the pinned card and the map's buttons are laid out again */
function chipsMoved() {
  if (!phone()) placeChips();
  markCtl();
  const v = st.view; if (!v) return;
  const ins = insets();
  if (ins.t !== v.ins.t) { st.view = { ...v, ins }; if (fly) fly.to.ins = ins; placePin(); }
  dirty.place = true; redraw();
}
function clampV(v) {
  const k = Math.max(K_MIN, Math.min(K_MAX, v.k));
  return { ...v, k, cx: Math.max(-MARGIN, Math.min(1 + MARGIN, v.cx)), cy: Math.max(-MARGIN, Math.min(1 + MARGIN, v.cy)) };
}
function zoomAround(v, f, px, py) {
  const k = Math.max(K_MIN, Math.min(K_MAX, v.k * f)), x = WX(v, px), y = WY(v, py);
  return clampV({ ...v, k, cx: x - (px - v.ox) / (v.s0 * k), cy: y - (py - v.oy) / (v.s0 * k) });
}
const panPx = (v, dx, dy) => clampV({ ...v, cx: v.cx - dx / (v.s0 * v.k), cy: v.cy - dy / (v.s0 * v.k) });
function visRect(v) { const i = v.ins; return [WX(v, i.l), WY(v, i.t), WX(v, v.W - i.r), WY(v, v.H - i.b)]; }
function fitTo(B, frac) {
  const v = st.view, i = v.ins, aw = v.W - i.l - i.r, ah = v.H - i.t - i.b, f = frac || 0.8;
  const k = Math.min(f * aw / Math.max(1e-6, (B[2] - B[0]) * v.s0), f * ah / Math.max(1e-6, (B[3] - B[1]) * v.s0));
  /* the frame's middle goes to the middle of the open area: half the chip row's room under the view's own middle */
  return clampV({ ...v, k, cx: (B[0] + B[2]) / 2, cy: (B[1] + B[3]) / 2 - (i.chip || 0) / 2 / (v.s0 * k) });
}
/* a short eased flight (log zoom, so it feels even); any gesture cancels it, and it cancels a glide */
let fly = null;
const REDUCED = window.matchMedia ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };   // the visitor asked the system for less motion: the view jumps, nothing flies or glides
function flyTo(to, ms) {
  stopInertia();
  const from = st.view, t0 = performance.now(), dur = REDUCED.matches ? 0 : ms == null ? 260 : ms;
  if (!dur) { fly = null; st.view = to; redraw(); scheduleHash(); return; }   // a jump also ends a flight still under way, or its next frame would pull the view back
  fly = { to };
  const step = (now) => {
    if (!fly || fly.to !== to) return;
    const t = Math.min(1, (now - t0) / dur), e = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
    const lk = Math.log(from.k) + (Math.log(to.k) - Math.log(from.k)) * e;
    st.view = { ...to, k: Math.exp(lk), cx: from.cx + (to.cx - from.cx) * e, cy: from.cy + (to.cy - from.cy) * e };
    redraw();
    if (t < 1) requestAnimationFrame(step); else { fly = null; st.view = to; redraw(); scheduleHash(); }
  };
  requestAnimationFrame(step);
}
const stopFly = () => { fly = null; };
/* a flick keeps the map gliding for a moment */
let inertia = 0;
const stopInertia = () => { cancelAnimationFrame(inertia); inertia = 0; st.glide = false; };
function glide(vx, vy) {
  if (REDUCED.matches) return;
  let last = performance.now();
  st.glide = true;
  const step = (now) => {
    const dt = Math.min(40, now - last); last = now;
    vx *= Math.pow(0.992, dt); vy *= Math.pow(0.992, dt);
    if (Math.hypot(vx, vy) < 0.02) { inertia = 0; st.glide = false; scheduleHash(); redraw(); return; }
    st.view = panPx(st.view, vx * dt, vy * dt); redraw();
    inertia = requestAnimationFrame(step);
  };
  inertia = requestAnimationFrame(step);
}
/* the canvas: the whole stage, at the device's pixel ratio up to 2 and within a pixel budget (a 4K screen's worth) */
function sizeCanvas() {
  const W = Math.max(280, Math.floor(mapEl.clientWidth || 1280)), H = Math.max(240, Math.floor(mapEl.clientHeight || 760));
  dpr = Math.min(2, window.devicePixelRatio || 1);
  if (phone()) safeB = parseFloat(getComputedStyle($('scroll')).paddingBottom) || 0;
  /* the stops in the stylesheet (vh or dvh) are the first paint; from here the script's numbers are the only ones, so
     the sheet's resting height and the map's open area cannot disagree (vh is the tall viewport where dvh is missing) */
  { const r = document.documentElement.style, S = phone() ? sheetStops() : null;
    ['--peek', '--half', '--full'].forEach((k, i) => (S ? r.setProperty(k, S[i] + 'px') : r.removeProperty(k))); }
  if (W * H * dpr * dpr > PIXEL_BUDGET) dpr = Math.sqrt(PIXEL_BUDGET / (W * H));
  for (const id of ['gl', 'ov']) { const c = $(id); c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); c.style.width = W + 'px'; c.style.height = H + 'px'; }
  layoutOverlays(W);
  const home = homeView(W, H);
  if (!st.view) st.view = home;
  else { const scale = st.view.s0 * st.view.k; st.view = clampV({ ...home, k: scale / home.s0, cx: st.view.cx, cy: st.view.cy }); }
  dirty.place = true;
}
/* the overlays sit in the open area: the intro top left, the legend top right, zoom bottom right, time bottom centre,
   and the maker line in the bottom right corner, under the zoom buttons (which stand ATTRIB_BAND higher for it) */
const ATTRIB_BAND = 18;
/* an element's box with whatever of it runs past its edges (a phone's line of keys is one line, wider than the intro) */
function inkRect(el) {
  const b = el.getBoundingClientRect(), o = [b.left, b.top, b.right, b.bottom];
  for (const e of el.querySelectorAll('*')) { const r = e.getBoundingClientRect(); if (r.width && r.height) { o[0] = Math.min(o[0], r.left); o[1] = Math.min(o[1], r.top); o[2] = Math.max(o[2], r.right); o[3] = Math.max(o[3], r.bottom); } }
  return { left: o[0], top: o[1], right: o[2], bottom: o[3] };
}
/* a phone: where the map's buttons stand, for the labels to keep out from under them (labels.js) */
function markCtl() {
  const s = mapEl.getBoundingClientRect();
  /* the chips for what is applied float on the map as the buttons do: each one's box, 3 px wider, for the map's words to keep out of */
  { const row = $('chips'); st.chipBoxes = row.hidden ? [] : [...row.children].map((c) => { const b = c.getBoundingClientRect(); return [b.left - s.left - 3, b.top - s.top - 3, b.right - s.left + 3, b.bottom - s.top + 3]; }); }
  /* a wider screen: the open intro (title, groups, key and keys) is a block of text on the map's upper left; the map's
     names and words keep out of it as they keep out of the chips */
  { const it = $('intro'), b = !phone() && it.getClientRects().length && getComputedStyle(it).display !== 'none' ? inkRect(it) : null;
    const was = st.introBox; st.introBox = b ? [b.left - s.left - 8, b.top - s.top - 8, b.right - s.left + 10, b.bottom - s.top + 8] : null;
    if (st.view && String(was) !== String(st.introBox)) redraw(); }   // it opened, folded or grew: the names are laid out again
  if (!phone()) { st.ctl = null; return; }
  const r = $('zoomctl').getBoundingClientRect(), was = st.ctl;
  /* the intro under the name, while it shows (until the first move), is text on the map's upper left: the map's names
     keep out of its corner. The name itself stands in the top row, which the open map starts under */
  { const it = $('intro'), b = it.getClientRects().length && getComputedStyle(it).display !== 'none' ? inkRect(it) : null;
    st.cornerBox = b ? [0, 0, b.right - s.left + 6, b.bottom - s.top + 6] : null; }
  /* the buttons need their own height between the chips and the sheet, above a docked card (cards.js sets --pin-h).
     Where they have none (a pinned card, or three lines of chips, on a short screen with the sheet at half) they give
     way: they never stand under the chips, under the find field or off the screen. The card has its own X and each
     chip its own, and the buttons are back as soon as the room is. Buttons that gave way take no room: the map's
     names may stand there */
  { const z = $('zoomctl'), card = parseFloat(document.body.style.getPropertyValue('--pin-h')) || 0;
    const zTop = innerHeight - (sheetH() + 26 + (stripUp() ? ($('time').offsetHeight || 80) + 10 : 0)) - z.offsetHeight - card;
    document.body.classList.toggle('ctl-away', st.sheet < 2 && zTop < topRow() + 8 + chipRoom()); }
  const now = st.ctl = r.width && !document.body.classList.contains('ctl-away') ? { x0: r.left - s.left, y0: r.top - s.top, x1: r.right - s.left, y1: r.bottom - s.top } : null;
  // the names and titles on the map keep clear of the buttons: when the buttons moved, they are laid out again
  if (st.view && (!was !== !now || (was && now && (Math.abs(was.y0 - now.y0) > 0.5 || Math.abs(was.x0 - now.x0) > 0.5 || Math.abs(was.y1 - now.y1) > 0.5)))) redraw();
}
/* a wider screen: the row of chips spans the open map between the jig and the panel (and clear of their tabs at the
   screen's edges when they are closed), its chips centred in it; the intro and the legend stand under it. A phone's
   row has its sides in page.html */
function placeChips() {
  const row = $('chips'), intro = $('intro'), legend = $('legend');
  if (phone()) { row.style.left = row.style.right = intro.style.top = legend.style.top = ''; return; }
  const i = insets(), tab = (id) => ($(id).offsetWidth ? $(id).offsetWidth + 8 : 0);
  row.style.left = (i.l + 18 + (i.l ? 0 : tab('jig-tab'))) + 'px';
  row.style.right = (i.r + 18 + (i.r ? 0 : tab('panel-tab'))) + 'px';
  const room = chipRoom();
  intro.style.top = (12 + room) + 'px'; legend.style.top = (16 + room) + 'px';
  /* a narrow or short open map (a tablet, a phone on its side): the intro, moved down under the chips, would run into
     the legend or the time strip. Something is applied, so the map is in use: the intro folds to its one line, as it
     does by itself on the first pan or zoom (a visitor who opened it again keeps it open) */
  if (room && st.intro && !st.gestured) {
    const ib = 12 + room + intro.offsetHeight, besideLegend = legend.offsetLeft < intro.offsetLeft + intro.offsetWidth + 12 && legend.offsetTop < ib;
    if (besideLegend || ib > $('time').offsetTop - 8) firstGesture();
  }
  fitLegend();
}
/* a wider screen: the legend folds to its key of dots (the notes under it go), or goes altogether, when it would meet
   the intro, the time strip, the map's buttons, a chip or the focus's tag (a tablet, a phone on its side, a laptop
   with much applied). The tag moves with the map: each frame may fold the legend further, and it opens again when the
   layout or what it says changes, so a pan does not make it blink */
function fitLegend(tagOnly) {
  const lg = $('legend');
  if (phone()) { delete lg.dataset.fold; return; }
  const R = (el) => { const b = el.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom]; }, meets = (a, b) => a[0] < b[2] + 6 && b[0] < a[2] + 6 && a[1] < b[3] + 6 && b[1] < a[3] + 6;
  const g = glc.getBoundingClientRect(), t = st.tagRect, tag = t && [g.left + t.x, g.top + t.y, g.left + t.x + t.w, g.top + t.y + t.h];
  const others = tagOnly ? [tag] : [tag].concat(['intro', 'time', 'zoomctl'].map((id) => $(id)).filter((el) => el.getClientRects().length && getComputedStyle(el).display !== 'none').map(R), [...$('chips').children].filter(() => !$('chips').hidden).map(R));
  let f = tagOnly ? +(lg.dataset.fold || 0) : 0;
  lg.dataset.fold = String(f);
  while (f < 2 && others.some((b) => b && meets(R(lg), b))) lg.dataset.fold = String(++f);
}
function layoutOverlays(W) {
  const i = insets(), aw = W - i.l - i.r, P = phone(), sheet = sheetH();
  $('intro').style.left = (i.l + 18) + 'px';
  /* the legend stands left of the panel, or, with the panel closed, left of its tab at the screen's edge (8 px clear) */
  { const tb = $('panel-tab'); $('legend').style.right = (i.r || !tb.offsetWidth ? i.r + 18 : tb.offsetWidth + 14) + 'px'; }
  placeChips();
  const ts = $('time'), z = $('zoomctl'), at = $('attrib');
  if (P) {
    const th = stripUp() ? (ts.offsetHeight || 80) + 10 : 0;
    ts.style.left = '8px'; ts.style.width = (W - 16) + 'px'; ts.style.bottom = (sheet + 26) + 'px';
    z.style.right = '10px'; z.style.bottom = (sheet + 26 + th) + 'px';   // 26: clear of the finger band over the sheet's handle
    at.hidden = true;   // a phone: the maker is in the sheet's foot and in About
    markCtl();
  } else {
    const tw = Math.max(260, Math.min(640, aw - 110));
    ts.style.left = (i.l + 16 + Math.max(0, (aw - 92 - tw) / 2)) + 'px'; ts.style.width = tw + 'px'; ts.style.bottom = '14px';
    /* the buttons and the maker line keep the screen's corner when the panel opens (9 Dec 2026: not pushed out
       with the panel): the buttons stand in a row there and the panel ends above them */
    const row = !!i.r; z.classList.toggle('row', row);
    z.style.right = '14px'; z.style.bottom = (14 + ATTRIB_BAND) + 'px';
    document.body.style.setProperty('--corner-h', row ? (ATTRIB_BAND + z.offsetHeight + 12) + 'px' : '0px');
    /* the maker line shares its band with the time strip: the longest form that fits between the strip's shadow (3 px)
       and the corner, 8 px clear, or nothing when even the name does not fit */
    const room = (W - 14) - (parseFloat(ts.style.left) + tw + 3) - 8;
    let fit = 2;
    at.hidden = false;
    for (; fit >= 0; fit--) { at.dataset.fit = fit; if (at.offsetWidth <= room) break; }
    at.hidden = fit < 0;
    at.style.right = '14px'; at.style.bottom = '10px';
    fitPresets();
  }
  $('crumb').style.left = (i.l + aw / 2) + 'px';
  $('crumb').style.bottom = ((ts.offsetHeight || 64) + 24) + 'px';
}
/* dots: none at the whole map; they fade in over the first zoom step, then grow and darken (the jig's grow on zoom) */
const zoomT = (k) => Math.min(1, Math.log(k) / Math.log(12));
const dotRad = (k) => J.r * (1 + 1.7 * zoomT(k) * J.emph);
const dotAlpha = (k) => 0.34 + 0.58 * zoomT(k) * J.emph;
const DOT_IN = AREA.preview ? [0.5, 0.9] : [1.02, 1.6];   // with a Preview tab the dots are there to be pointed at, at the whole map too
const dotFade = (k) => { const t = Math.log(k / DOT_IN[0]) / Math.log(DOT_IN[1] / DOT_IN[0]); return t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t); };
