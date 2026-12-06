/* poster.js: the first paint. Before the data is in, the shell already shows the title, the
   lede, the start's echoes with their links (build.py writes them as plain HTML into the panel) and a poster
   of the whole map (poster.webp, scripts/launch/poster.mjs: the map's own first frame read from its canvas). This
   module runs before the data is fetched: it puts the poster over the square the map will draw at home, by the same
   rule as view.js's homeView and insets (repeated here because those need the state that comes after the data), and
   main.js fades it out under the first real frame. Without WebGL2, or when the data fails, the poster and the links
   stay. A link with its own view (z=) gets no poster. Exports: placePoster, dropPoster. */
const POSTER = BUILD.poster || null;
function placePoster() {
  const img = document.getElementById('poster'), map = document.getElementById('map');
  if (!img || !POSTER || !map) return;
  const h = location.hash, has = (k, v) => new RegExp('(^|[#&])' + k + '=' + v + '(&|$)').test(h);
  if (/(^|[#&])z=/.test(h)) { img.hidden = true; return; }
  const W = map.clientWidth, H = map.clientHeight, P = innerWidth <= 700, panelOn = !has('pn', '0');
  const l = !P && has('jig', '1') ? Math.min(W * 0.4, document.getElementById('jig').offsetWidth || 256) : 0;
  const r = P ? 0 : panelOn ? Math.min(W * 0.5, (document.getElementById('panel').offsetWidth || 372) + 12) : 0;
  /* a phone: the sheet is up at half from the first paint, or at its peek when the address closes the panel and names no focus */
  if (P && (!panelOn || innerHeight < 480) && !/(^|[#&])(pl|nb|b|l)=/.test(h)) document.body.classList.add('sheet-min');
  const th = document.getElementById('time').offsetHeight;   // a phone's strip is closed at the start: no height
  /* a phone: the open area starts 6 px under the row that floats over the map (the name and the find field) */
  const t = P ? document.querySelector('.topbar').offsetHeight + 6 : 44, b = P ? (th ? th + 40 : 22) + document.getElementById('panel').offsetHeight : (th || 64) + 22;
  const aw = Math.max(200, W - l - r), ah = Math.max(120, H - t - b), s0 = Math.min(aw - (P ? 16 : 110), ah - 16);
  const x = l + aw / 2 - s0 / 2, y = t + ah / 2 - s0 / 2, a = POSTER.at;
  if (!placePoster.css) { const q = img.getBoundingClientRect(); placePoster.css = { left: q.left, top: q.top, width: q.width, height: q.height }; }   // where the CSS alone put it (the self test compares)
  Object.assign(img.style, { left: (x + a.x * s0).toFixed(1) + 'px', top: (y + a.y * s0).toFixed(1) + 'px', width: (a.w * s0).toFixed(1) + 'px', height: (a.h * s0).toFixed(1) + 'px' });
  img.hidden = false;
}
function dropPoster() {
  const img = document.getElementById('poster');
  if (!img || img.dataset.off) return;
  img.dataset.off = '1';
  setTimeout(() => img.remove(), 600);
}
placePoster();
if (document.getElementById('poster')) window.addEventListener('resize', placePoster);
