// A small CDP client for the Mac's headless Chrome (laptop-browser), as in atlas-v3/checks/focus-bench.mjs.
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
export function cdp(wsUrl) {
  const ws = new WebSocket(wsUrl);
  let id = 0;
  const pending = new Map(), listeners = [];
  ws.onmessage = (m) => {
    const j = JSON.parse(m.data);
    if (j.id && pending.has(j.id)) { const p = pending.get(j.id); pending.delete(j.id); j.error ? p.rej(new Error(p.method + ': ' + j.error.message)) : p.res(j.result); return; }
    for (const l of listeners) l(j);
  };
  const ready = new Promise((r, e) => { ws.onopen = r; ws.onerror = e; });
  const send = (method, params = {}, sessionId) => new Promise((res, rej) => { const k = ++id; pending.set(k, { res, rej, method }); ws.send(JSON.stringify({ id: k, method, params, sessionId })); });
  return { ready, send, on: (f) => listeners.push(f), off: (f) => { const i = listeners.indexOf(f); if (i >= 0) listeners.splice(i, 1); }, close: () => ws.close() };
}
export async function connect(port) {
  const wsUrl = (await (await fetch('http://127.0.0.1:' + port + '/json/version')).json()).webSocketDebuggerUrl;
  const B = cdp(wsUrl); await B.ready; return B;
}
// a fresh tab at W x H, dpr; returns helpers bound to it
export async function openTab(B, url, { W = 1800, H = 1038, DPR = 2, ready = 'true', errors = null } = {}) {
  const { targetId } = await B.send('Target.createTarget', { url: 'about:blank' });
  const { sessionId: S } = await B.send('Target.attachToTarget', { targetId, flatten: true });
  const send = (m, p) => B.send(m, p, S);
  const ev = async (expr) => { const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(expr.slice(0, 80) + ': ' + JSON.stringify(r.exceptionDetails).slice(0, 400)); return r.result.value; };
  if (errors) B.on((m) => {
    if (m.sessionId !== S) return;
    if (m.method === 'Runtime.exceptionThrown') { const d = m.params.exceptionDetails; errors.push('exception: ' + ((d.exception && d.exception.description) || d.text).slice(0, 600) + ' @' + d.lineNumber); }
    if (m.method === 'Runtime.consoleAPICalled' && (m.params.type === 'error' || m.params.type === 'warning')) errors.push(m.params.type + ': ' + m.params.args.map((a) => a.value || a.description).join(' ').slice(0, 300));
  });
  await send('Page.enable'); await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: DPR, mobile: false });
  await send('Emulation.setFocusEmulationEnabled', { enabled: true });
  await send('Page.bringToFront');
  await send('Page.navigate', { url });
  let ok = false;
  for (let k = 0; k < 150; k++) { await sleep(200); try { if (await ev('!!(' + ready + ')')) { ok = true; break; } } catch (e) { /* loading */ } }
  return { S, send, ev, targetId, ok, close: () => B.send('Target.closeTarget', { targetId }) };
}
