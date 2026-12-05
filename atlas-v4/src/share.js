/* share.js: links to share (INTENT-AND-PLAN 3.5). A place's link is its own page, /p/<slug>/ (slug.js; the page carries
   the place's title, description and card image for X, LinkedIn and Hacker News, then opens the map there). A work's
   link is #it=<key>, the stable corpus key (keys.v1.json, fetched the first time a work's link is made or opened), so
   it survives a rebuild that renumbers the ids. "Copy link" sits in the place's head and on the pinned card.
   Exports: SLUGS, placeUrl, workUrl, keysReady, copyButton, openWorkKey. */
const SLUGS = SLUG.places(D);
const appBase = () => location.href.split('#')[0].replace(/[^/]*$/, '');
const PLACE_PAGES = true;   // build_site.py sets false for a build without p/: a place's link is then its address on the map
const placeUrl = (k, id) => (PLACE_PAGES ? appBase() + 'p/' + SLUGS.byKey.get(k + ':' + id) + '/'
  : appBase() + '#pl=' + (k === 'r' ? 'r' + REG[id].code : 'c' + CL[id].code));
let keysP = null, KEYS = null, KEY_INDEX = null;
function keysReady() {
  if (!keysP) keysP = fetch('keys.v1.json').then((r) => (r.ok ? r.json() : null)).then((k) => {
    if (!k || k.version !== 'keys.v1' || !String(k.atlas && k.atlas.sha256).startsWith(BUILD.data) || k.keys.length !== N) throw new Error('keys.v1.json is not for this data');
    KEYS = k.keys; KEY_INDEX = new Map(KEYS.map((x, i) => [x, i]));
    return KEYS;
  });
  return keysP;
}
const workUrl = async (i) => { await keysReady(); return appBase() + '#it=' + encodeURIComponent(KEYS[i]); };
/* a button that copies a link (the address is made when it is pressed) and says so for a moment */
function copyButton(id, label, make) {
  const b = E('button', { type: 'button', class: 'copylink', id, title: 'Copy a link to this', text: label });
  b.addEventListener('click', async () => {
    let url = '';
    try { url = await make(); await navigator.clipboard.writeText(url); b.textContent = 'Copied'; }
    catch (e) { b.textContent = url ? 'Copy failed' : 'No link'; }
    b.dataset.done = '1'; b.dataset.url = url;
    trace('input', 'copy link ' + url, 'a share button');
    setTimeout(() => { b.textContent = label; b.dataset.done = '0'; }, 1600);
  });
  return b;
}
/* #it=<key> from a shared link: the work flies into view with its card pinned */
async function openWorkKey(key) {
  try { await keysReady(); } catch (e) { return false; }
  const i = KEY_INDEX.get(key);
  if (i == null) return false;
  const v = CA.workOf(M, i);
  stopFly(); flyTo(clampV({ ...st.view, k: Math.max(st.view.k, 4), cx: M.X[v], cy: M.Y[v] }), 320); pick(v);
  return true;
}
