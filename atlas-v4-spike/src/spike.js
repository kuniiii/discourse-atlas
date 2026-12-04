/* Atlas, renderer spike (atlas-v4-spike). Three layers:
   1. WebGL2 (#gl): paper, fog, lean tint and contours in one full-screen pass from textures made once; the dots as
      points from one buffer; an open region's dim (a stencil of its outline) and its outline (segment quads). A pan or
      a zoom changes one uniform and draws again: no path is built, no text is drawn.
   2. Canvas2D (#labels): the words, region names and the focus tag, drawn only when the gesture settles (or when a
      gesture has moved it too far, as a 'lite' frame without halos, like v3's). During a gesture the canvas is moved
      and scaled by a CSS transform (the "css hack").
   3. DOM: the hover ring and card, the pinned ring and card.
   v3's own code (atlas-v3/src/page.html) is pulled in at build time for the data model, word placement, colours,
   dot sizes, lean tint, halos, the tag and the outline (ownShape): see build.py PULL. */
(function () {
  'use strict';
  const D = window.DATA, MT = D.meta;
/*{{V3_PURE}}*/
  const M = CA.model(D), N = M.N, NM = M.NM, IT = D.items, CL = D.clusters, REG = D.regions, VOC = D.vocab;
  const phDisp = (t) => VOC[t][1] || VOC[t][0];
  const MONTHS = MT.months, LASTM = NM - 1;
  const st = { view: null, win: [0, LASTM], focus: -1, hover: -1, picked: -1, drag: null };
  const MW = () => null, wkey = () => st.win.join('.');
  const MARKS = [], val = (x) => (typeof x === 'function' ? x() : x);
  let COL = {}, ctx = null;   // ctx: the label layer (v3's halo() makes its gradients on `ctx`)
  /* ---- pulled from atlas-v3/src/page.html at build time ---- */
/*{{V3_PULL}}*/
  /* ---- end of the pulled code ---- */

  const $ = (id) => document.getElementById(id);
  const stage = $('stage'), glc = $('gl'), lc = $('labels'), statEl = $('stat');
  ctx = lc.getContext('2d');
  for (let i = 0; i < N; i++) {   // v3's hover grid (its fill loop is not a declaration, so it is not pulled)
    if (M.TW[i]) continue;
    const k = Math.floor(M.X[i] * GI) * 1000 + Math.floor(M.Y[i] * GI);
    if (!grid.has(k)) grid.set(k, []);
    grid.get(k).push(i);
  }
  const sideOf = (i) => (M.L[i] === 1 ? 0 : 1);
  function readColours() {
    const p = PALETTES[J.pal] || PALETTES.mauve;
    COL = { ink: '#1E1E2E', ink2: '#3B372F', white: '#FFFFFF', mapbg: '#EEEAE0', cont: '#A89F8A', fog: [112, 110, 104], region: '#3B372F', side: [p.r, p.b] };
    COL.sideRgb = COL.side.map(hex3); COL.mapRgb = hex3('#EEEAE0');
  }

  /* ---------- the address: v3's (z, w, pl, j), plus sv=s0,ox,oy to take v3's exact view for a comparison ---------- */
  const H0 = CA.decodeHash(location.hash), X0 = H0.x || {};
  const EX = new Set((X0.ex || '').split('.').filter(Boolean));   // experiments for the bench: nocont, noground, nodots, nomove
  if (X0.j) { try { const jo = JSON.parse(X0.j); for (const k of Object.keys(JDEF)) if (k in jo) J[k] = jo[k]; } catch (e) { /* a broken address */ } }
  if (H0.w) { const a = MONTHS.indexOf(H0.w[0]), b = MONTHS.indexOf(H0.w[1]); if (a >= 0 && b >= 0) st.win = [Math.min(a, b), Math.max(a, b)]; }
  readColours();

  /* ---------- the view (v3's model: screen x = ox + (x - cx) * s0 * k) ---------- */
  let dpr = 1, W = 0, H = 0;
  const LM = +(X0.lm || 160);   // the label canvas reaches this far past the view on every side, so a pan shows words at the edges
  function homeView(W, H) {
    const ins = { l: 0, r: 0, t: 44, b: 86 }, aw = W, ah = Math.max(160, H - ins.t - ins.b);
    return { W, H, s0: Math.min(aw - 110, ah - 16), k: 1, cx: 0.5, cy: 0.5, ox: aw / 2, oy: ins.t + ah / 2, ins };
  }
  function size() {
    W = Math.max(320, stage.clientWidth); H = Math.max(240, stage.clientHeight);
    dpr = Math.min(2, window.devicePixelRatio || 1);
    glc.width = Math.round(W * dpr); glc.height = Math.round(H * dpr); glc.style.width = W + 'px'; glc.style.height = H + 'px';
    lc.width = Math.round((W + 2 * LM) * dpr); lc.height = Math.round((H + 2 * LM) * dpr);
    lc.style.width = (W + 2 * LM) + 'px'; lc.style.height = (H + 2 * LM) + 'px'; lc.style.left = -LM + 'px'; lc.style.top = -LM + 'px';
    const home = homeView(W, H);
    if (!st.view) {
      st.view = home;
      if (H0.z) st.view = clampV({ ...home, k: H0.z.k, cx: H0.z.cx, cy: H0.z.cy });
      if (X0.sv) { const a = X0.sv.split(',').map(Number); if (a.length === 3 && a.every(isFinite)) st.view = { ...st.view, s0: a[0], ox: a[1], oy: a[2] }; }
    } else st.view = { ...st.view, W, H };
  }
  const geo = (v) => { const s = v.s0 * v.k; return { s, ox: v.ox - v.cx * s, oy: v.oy - v.cy * s }; };

  /* ---------- terrain: v3's grid, fog and contour levels (atlas-v3 terrain()), made once as textures ---------- */
  let ter = null;
  function terrain() {
    if (ter) return ter;
    const g = TBASE.slice(), r = SMOOTH_R[J.smooth] || 0;
    if (r) { const tmp = new Float32Array(g.length); blur3(g, TG, TG, r, tmp); let mx = 0; for (const v of g) if (v > mx) mx = v; for (let i = 0; i < g.length; i++) g[i] /= mx || 1; }
    const sorted = (() => { const a = []; for (const v of g) if (v > 0.01) a.push(v); return Float32Array.from(a).sort(); })();
    const q97 = sorted[Math.floor(0.97 * (sorted.length - 1))] || 1;
    const fogA = new Uint8ClampedArray(TG * TG);
    for (let i = 0; i < g.length; i++) fogA[i] = Math.round(255 * 0.24 * Math.pow(Math.min(1, g[i] / q97), 0.7));
    const fog = document.createElement('canvas'); fog.width = fog.height = TG;
    const fx = fog.getContext('2d'), img = fx.createImageData(TG, TG);
    for (let i = 0; i < g.length; i++) { img.data[4 * i] = COL.fog[0]; img.data[4 * i + 1] = COL.fog[1]; img.data[4 * i + 2] = COL.fog[2]; img.data[4 * i + 3] = fogA[i]; }
    fx.putImageData(img, 0, 0);
    const up = document.createElement('canvas'); up.width = up.height = TG * 4;   // v3's fogUp: bicubic once, bilinear after
    const ux = up.getContext('2d'); ux.imageSmoothingEnabled = true; ux.imageSmoothingQuality = 'high'; ux.drawImage(fog, 0, 0, TG * 4, TG * 4);
    const L = Math.max(2, J.lev | 0), levels = [];
    if (J.lev >= 2) for (let k = 0; k < L; k++) { const q = 0.06 + 0.925 * k / (L - 1); levels.push(sorted[Math.min(sorted.length - 1, Math.floor(q * (sorted.length - 1)))]); }
    ter = { grid: g, fogA, fog, fogUp: up, levels };
    return ter;
  }

  /* ---------- WebGL2 ---------- */
  const gl = glc.getContext('webgl2', { antialias: false, stencil: true, alpha: EX.has('alpha'), desynchronized: EX.has('desync'), depth: false, premultipliedAlpha: true, preserveDrawingBuffer: false, powerPreference: 'high-performance' });
  if (!gl) { stage.insertAdjacentHTML('beforeend', '<p class="nogl">This spike needs WebGL2.</p>'); return; }
  function prog(vs, fs) {
    const mk = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
    const p = gl.createProgram(); gl.attachShader(p, mk(gl.VERTEX_SHADER, vs)); gl.attachShader(p, mk(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i), nm = a.name.replace(/\[0\]$/, ''); u[nm] = gl.getUniformLocation(p, a.name); }
    return { p, u };
  }
  const FULL_VS = `#version 300 es
  void main() { vec2 p = vec2[3](vec2(-1., -1.), vec2(3., -1.), vec2(-1., 3.))[gl_VertexID]; gl_Position = vec4(p, 0., 1.); }`;
  // the ground: paper, fog (premultiplied texture), lean tint, then the contours of the density grid (bilinear, exact
  // texel reads) as lines of constant screen width (fwidth), so they stay hairlines at any zoom
  const GROUND = prog(FULL_VS, `#version 300 es
  precision highp float;
  uniform vec3 uView; uniform float uH, uTPAD, uTSPAN, uLW; uniform int uNLev; uniform float uLev[40];
  uniform vec3 uPaper, uCont; uniform sampler2D uGround, uDens;
  out vec4 o;
  void main() {
    vec2 p = vec2(gl_FragCoord.x, uH - gl_FragCoord.y), w = (p - uView.xy) / uView.z, u = (w + uTPAD) / uTSPAN;
    float d = texture(uDens, u).r, fw = fwidth(d);
    vec3 c = (u.x >= 0. && u.y >= 0. && u.x <= 1. && u.y <= 1.) ? texture(uGround, u).rgb : uPaper;
    if (fw > 0.) for (int k = 0; k < 40; k++) { if (k >= uNLev) break; float dist = abs(d - uLev[k]) / fw; c = mix(c, uCont, 0.5 * clamp(uLW * 0.5 + 0.5 - dist, 0., 1.)); }
    o = vec4(c, 1.);
  }`);
  // dots: one point per work; pass 0 the works that are not the focus's (v3's baseDots), pass 1 the focus's (drawFocus)
  const DOTS = prog(`#version 300 es
  in vec2 aPos; in vec4 aF;
  uniform vec3 uView; uniform vec2 uSize; uniform float uDpr, uR, uA, uFade; uniform int uPass; uniform vec3 uSide0, uSide1;
  out vec4 vCol; out float vR; out float vPS;
  void main() {
    bool foc = aF.z > 0.5, inw = aF.y > 0.5; float a = 0., rr = 0.;
    if (uPass == 0) { if (!foc) { if (inw) { a = uA * uFade; rr = uR; } else { a = 0.12 * uFade; rr = uR * 0.85; } } }
    else if (foc) { rr = max(2.2, uR + 0.9); if (inw) a = 0.95; else { a = 0.16; rr *= 0.8; } }
    a = floor(a * 20. + 0.5) / 20.;
    vec2 p = uView.xy + aPos * uView.z; float R = rr * uDpr, ps = 2. * R + 2.;
    gl_Position = a > 0. ? vec4(p.x / uSize.x * 2. - 1., 1. - p.y / uSize.y * 2., 0., 1.) : vec4(2., 2., 2., 1.);
    gl_PointSize = a > 0. ? ps : 0.; vR = R; vPS = ps; vCol = vec4(aF.x > 0.5 ? uSide1 : uSide0, a);
  }`, `#version 300 es
  precision mediump float;
  in vec4 vCol; in float vR; in float vPS; out vec4 o;
  void main() { float d = length(gl_PointCoord - 0.5) * vPS, cov = clamp(vR + 0.5 - d, 0., 1.); if (cov <= 0.) discard; float a = vCol.a * cov; o = vec4(vCol.rgb * a, a); }`);
  // the focus: its outline's fan into the stencil (even-odd by bit flips), then paper at DIM where the stencil is 0
  const FAN = prog(`#version 300 es
  in vec2 aPos; uniform vec3 uView; uniform vec2 uSize;
  void main() { vec2 p = uView.xy + aPos * uView.z; gl_Position = vec4(p.x / uSize.x * 2. - 1., 1. - p.y / uSize.y * 2., 0., 1.); }`, `#version 300 es
  precision mediump float; out vec4 o; void main() { o = vec4(0.); }`);
  const FILL = prog(FULL_VS, `#version 300 es
  precision mediump float; uniform vec4 uCol; out vec4 o; void main() { o = uCol; }`);
  // the outline: one quad per segment, antialiased across
  const SEG = prog(`#version 300 es
  in vec2 aA; in vec2 aB; uniform vec3 uView; uniform vec2 uSize; uniform float uHW; out float vD;
  void main() {
    vec2 c = vec2[6](vec2(0., -1.), vec2(1., -1.), vec2(1., 1.), vec2(0., -1.), vec2(1., 1.), vec2(0., 1.))[gl_VertexID];
    vec2 a = uView.xy + aA * uView.z, b = uView.xy + aB * uView.z, d = b - a; float L = length(d); d = L > 0. ? d / L : vec2(1., 0.);
    vec2 n = vec2(-d.y, d.x), p = mix(a, b, c.x) + n * c.y * (uHW + 1.);
    vD = c.y * (uHW + 1.); gl_Position = vec4(p.x / uSize.x * 2. - 1., 1. - p.y / uSize.y * 2., 0., 1.);
  }`, `#version 300 es
  precision highp float; uniform float uHW; uniform vec4 uCol; in float vD; out vec4 o;
  void main() { float cov = clamp(uHW + 0.5 - abs(vD), 0., 1.); o = uCol * cov; }`);

  const hexf = (h) => hex3(h).map((x) => x / 255);
  function texFromCanvas(cv) {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  }
  const T = terrain(), LEAN = leanLayer();
  // the ground baked once: paper, the fog (v3's fogUp, bicubic once) and the lean tint (bicubic), 2048 px over the
  // terrain square; the density grid as a half-float texture the GPU interpolates (the contours' input)
  const GT = 2048, gcv = document.createElement('canvas'); gcv.width = gcv.height = GT;
  { const x = gcv.getContext('2d'); x.fillStyle = COL.mapbg; x.fillRect(0, 0, GT, GT); x.imageSmoothingEnabled = true;
    if (J.fog) { x.imageSmoothingQuality = 'low'; x.drawImage(T.fogUp, 0, 0, GT, GT); }
    if (LEAN) { x.imageSmoothingQuality = 'high'; x.drawImage(LEAN.cv, 0, 0, GT, GT); } }
  const groundTex = texFromCanvas(gcv);
  const densTex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, densTex);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16F, TG, TG, 0, gl.RED, gl.FLOAT, T.grid);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

  // the dots, in v3's paint order: faded before in-window, research (side 0) before industry; ORDER for the rest
  const DOTI = ORDER.slice().sort((a, b) => (CA.dotInW(M, a, st.win) - CA.dotInW(M, b, st.win)) || (sideOf(a) - sideOf(b)));
  const ND = DOTI.length, pos = new Float32Array(2 * ND), flags = new Uint8Array(4 * ND), slot = new Int32Array(N).fill(-1);
  DOTI.forEach((i, k) => { pos[2 * k] = M.X[i]; pos[2 * k + 1] = M.Y[i]; flags[4 * k] = sideOf(i); flags[4 * k + 1] = CA.dotInW(M, i, st.win) ? 1 : 0; slot[i] = k; });
  const dotVao = gl.createVertexArray(); gl.bindVertexArray(dotVao);
  const posBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, posBuf); gl.bufferData(gl.ARRAY_BUFFER, pos, gl.STATIC_DRAW);
  let loc = gl.getAttribLocation(DOTS.p, 'aPos'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  const flagBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, flagBuf); gl.bufferData(gl.ARRAY_BUFFER, flags, gl.DYNAMIC_DRAW);
  loc = gl.getAttribLocation(DOTS.p, 'aF'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 4, gl.UNSIGNED_BYTE, false, 0, 0);
  const fanVao = gl.createVertexArray(), fanBuf = gl.createBuffer(); let fanN = 0;
  gl.bindVertexArray(fanVao); gl.bindBuffer(gl.ARRAY_BUFFER, fanBuf); loc = gl.getAttribLocation(FAN.p, 'aPos'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  const segVao = gl.createVertexArray(), segBuf = gl.createBuffer(); let segN = 0;
  gl.bindVertexArray(segVao); gl.bindBuffer(gl.ARRAY_BUFFER, segBuf);
  loc = gl.getAttribLocation(SEG.p, 'aA'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 16, 0); gl.vertexAttribDivisor(loc, 1);
  loc = gl.getAttribLocation(SEG.p, 'aB'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 16, 8); gl.vertexAttribDivisor(loc, 1);
  gl.bindVertexArray(null);
  const empty = gl.createVertexArray();

  function drawGL() {
    const v = st.view, { s, ox, oy } = geo(v), cw = glc.width, ch = glc.height, view = [ox * dpr, oy * dpr, s * dpr];
    gl.viewport(0, 0, cw, ch); gl.disable(gl.BLEND); gl.disable(gl.STENCIL_TEST);
    // 1. the ground
    gl.useProgram(GROUND.p); gl.bindVertexArray(empty);
    const U = GROUND.u;
    gl.uniform3fv(U.uView, view); gl.uniform1f(U.uH, ch); gl.uniform1f(U.uTPAD, TPAD); gl.uniform1f(U.uTSPAN, TSPAN);
    gl.uniform1f(U.uLW, 0.6 * dpr);
    gl.uniform1i(U.uNLev, EX.has('nocont') ? 0 : T.levels.length); if (T.levels.length) gl.uniform1fv(U.uLev, T.levels);
    gl.uniform3fv(U.uPaper, hexf(COL.mapbg)); gl.uniform3fv(U.uCont, hexf(COL.cont));
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, groundTex); gl.uniform1i(U.uGround, 0);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, densTex); gl.uniform1i(U.uDens, 1);
    if (EX.has('noground')) { gl.clearColor(0.93, 0.92, 0.88, 1); gl.clear(gl.COLOR_BUFFER_BIT); } else gl.drawArrays(gl.TRIANGLES, 0, 3);
    // 2. the dots that are not the focus's
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.useProgram(DOTS.p); gl.bindVertexArray(dotVao);
    const D2 = DOTS.u;
    gl.uniform3fv(D2.uView, view); gl.uniform2f(D2.uSize, cw, ch); gl.uniform1f(D2.uDpr, dpr); gl.uniform1f(D2.uR, dotRad(v.k)); gl.uniform1f(D2.uA, dotAlpha(v.k)); gl.uniform1f(D2.uFade, dotFade(v.k));
    gl.uniform3fv(D2.uSide0, hexf(COL.side[0])); gl.uniform3fv(D2.uSide1, hexf(COL.side[1]));
    gl.uniform1i(D2.uPass, 0); if (!EX.has('nodots')) gl.drawArrays(gl.POINTS, 0, ND);
    if (st.focus >= 0) {
      // 3. the dim outside the outline (v3's drawFocus, mode 'dim'), by the stencil
      gl.enable(gl.STENCIL_TEST); gl.clearStencil(0); gl.clear(gl.STENCIL_BUFFER_BIT);
      gl.colorMask(false, false, false, false); gl.stencilFunc(gl.ALWAYS, 0, 1); gl.stencilOp(gl.KEEP, gl.KEEP, gl.INVERT); gl.stencilMask(1);
      gl.useProgram(FAN.p); gl.bindVertexArray(fanVao); gl.uniform3fv(FAN.u.uView, view); gl.uniform2f(FAN.u.uSize, cw, ch); gl.drawArrays(gl.TRIANGLES, 0, fanN);
      gl.colorMask(true, true, true, true); gl.stencilFunc(gl.EQUAL, 0, 1); gl.stencilOp(gl.KEEP, gl.KEEP, gl.KEEP);
      gl.useProgram(FILL.p); gl.bindVertexArray(empty); const pc = hexf(COL.mapbg); gl.uniform4f(FILL.u.uCol, pc[0] * DIM, pc[1] * DIM, pc[2] * DIM, DIM);
      gl.drawArrays(gl.TRIANGLES, 0, 3); gl.disable(gl.STENCIL_TEST);
      // 4. the focus's works on top, 5. one ink outline
      gl.useProgram(DOTS.p); gl.bindVertexArray(dotVao); gl.uniform1i(D2.uPass, 1); gl.drawArrays(gl.POINTS, 0, ND);
      gl.useProgram(SEG.p); gl.bindVertexArray(segVao); gl.uniform3fv(SEG.u.uView, view); gl.uniform2f(SEG.u.uSize, cw, ch);
      const ic = hexf(COL.ink); gl.uniform1f(SEG.u.uHW, 0.8 * dpr); gl.uniform4f(SEG.u.uCol, ic[0] * 0.9, ic[1] * 0.9, ic[2] * 0.9, 0.9);
      gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, segN);
    }
    gl.bindVertexArray(null);
  }

  /* ---------- the focus: a region, as v3 draws it (its counted works' own shape, the dim, the outline, the tag) ---------- */
  let focusRings = null, focusTag = null, focusPath = null;
  function setFocus(r) {
    st.focus = r;
    for (let k = 0; k < ND; k++) flags[4 * k + 2] = 0;
    focusRings = null; focusTag = null; focusPath = null;
    if (r >= 0) {
      const fm = CA.focusWorks(M, CA.whereItems(M, { k: 'r', id: r }), null), works = [], all = [];
      for (let i = 0; i < N; i++) if (fm[i]) { flags[4 * slot[i] + 2] = 1; all.push(i); if (CA.dotInW(M, i, st.win)) works.push(i); }
      const sh = ownShape(works.length ? works : all), rings = sh ? sh.rings : [];
      focusRings = rings;
      const fan = [], seg = [];
      for (const R of rings) {
        for (let k = 2; k + 3 < R.length; k += 2) fan.push(R[0], R[1], R[k], R[k + 1], R[k + 2], R[k + 3]);
        for (let k = 0; k < R.length; k += 2) { const m = (k + 2) % R.length; seg.push(R[k], R[k + 1], R[m], R[m + 1]); }
      }
      gl.bindBuffer(gl.ARRAY_BUFFER, fanBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(fan), gl.STATIC_DRAW); fanN = fan.length / 2;
      gl.bindBuffer(gl.ARRAY_BUFFER, segBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(seg), gl.STATIC_DRAW); segN = seg.length / 4;
      const ps = pieceStats(rings, works), p0 = ps.pieces[0], S = CA.focusCount(M, fm, st.win, null, null);
      focusTag = { name: CA.clip(REG[r].name, 44), sub: Math.round(S.n).toLocaleString('en-US') + (S.n === 1 ? ' work' : ' works'), b: p0 ? p0.b : null };
      focusPath = new Path2D(); for (const R of rings) { focusPath.moveTo(R[0], R[1]); for (let k = 2; k < R.length; k += 2) focusPath.lineTo(R[k], R[k + 1]); focusPath.closePath(); }
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, flagBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, flags);
    ask({ gl: true, labels: true });
  }

  /* ---------- layer 2: the words (v3's drawFull text part, its placement, sizes, tones and halos) ---------- */
  const lab = { s: 0, ox: 0, oy: 0, k: 0, ms: 0, n: 0 };
  function drawLabels(lite) {
    const v = st.view, { s, ox, oy } = geo(v), c = ctx;
    c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, lc.width, lc.height);
    c.setTransform(dpr, 0, 0, dpr, LM * dpr, LM * dpr);
    groundFrame(T, LEAN);
    const band = bandOf(v.k), P = placement(band);
    c.textBaseline = 'middle'; c.lineJoin = 'round';
    let n = 0;
    for (const j of P.terms) {
      const q = TERMS[j], x = VX(v, q[1]), y = VY(v, q[2]);
      if (x < -LM - 200 || x > v.W + LM + 200 || y < -LM - 40 || y > v.H + LM + 40) continue;
      const fs = lite || EX.has('qsize') ? Math.round(termFS(j, v.k) * 2) / 2 : termFS(j, v.k), text = termText(j);
      c.font = TWT[j] + ' ' + fs.toFixed(1) + 'px ' + SANS; c.letterSpacing = '0px'; c.textAlign = 'center'; c.globalAlpha = 1;
      const tw = termW10(j) * fs / 10;
      if (!lite && !EX.has('nohalo')) { c.lineWidth = HALO; c.strokeStyle = EX.has('flathalo') ? COL.mapbg : halo(v, x - tw / 2, x + tw / 2, y); c.strokeText(text, x, y); }
      c.fillStyle = TCOL[j]; c.fillText(text, x, y); n++;
    }
    const regA = v.k <= REG_OFF[0] ? 1 : Math.max(0, (REG_OFF[1] - v.k) / (REG_OFF[1] - REG_OFF[0]));
    const sh2 = (R) => R.sh.w / 2 + 6;
    if (regA > 0) for (const R of P.regs) {
      const x = Math.max(v.ins.l + sh2(R) + 6, Math.min(v.W - v.ins.r - sh2(R) - 6, VX(v, R.x))), y = VY(v, R.y), sh = R.sh;
      const bx = { x: x - sh.w / 2 - 6, y: y - sh.h / 2 - 4, w: sh.w + 12, h: sh.h + 8 };
      c.globalAlpha = regA;
      if (J.rbox) {
        c.fillStyle = COL.ink; c.fillRect(bx.x + 3, bx.y + 3, bx.w, bx.h);
        c.fillStyle = COL.white; c.fillRect(bx.x, bx.y, bx.w, bx.h);
        c.lineWidth = 1.5; c.strokeStyle = COL.ink; c.strokeRect(bx.x + 0.75, bx.y + 0.75, bx.w - 1.5, bx.h - 1.5);
      }
      c.font = FONTS.reg; c.letterSpacing = REG_TRACK + 'px'; c.textAlign = 'center';
      sh.lines.forEach((t, k) => {
        const yy = y - sh.h / 2 + LINE.reg * (k + 0.5);
        if (!J.rbox && !lite) { c.lineWidth = HALO; c.strokeStyle = halo(v, x - sh.w / 2, x + sh.w / 2, yy); c.strokeText(t, x, yy); }
        c.fillStyle = J.rbox ? COL.ink : COL.region; c.fillText(t, x, yy);
      });
      c.letterSpacing = '0px'; n++;
    }
    c.globalAlpha = 1;
    if (st.focus >= 0 && focusPath) {
      // the dim over the words: v3 lays the paper over everything outside the outline; here the words outside lose the
      // same share of their opacity (destination-out), so they read the same over the dimmed ground of layer 1
      c.save(); c.setTransform(dpr * s, 0, 0, dpr * s, dpr * (ox + LM), dpr * (oy + LM));
      const p = new Path2D(), x0 = WX(v, -LM - 2), y0 = WY(v, -LM - 2), x1 = WX(v, v.W + LM + 2), y1 = WY(v, v.H + LM + 2);
      p.rect(x0, y0, x1 - x0, y1 - y0); p.addPath(focusPath);
      c.globalCompositeOperation = 'destination-out'; c.globalAlpha = DIM; c.fillStyle = '#000'; c.fill(p, 'evenodd');
      c.restore();
      if (focusTag) {
        const b = focusTag.b, tx = b ? VX(v, (b[0] + b[2]) / 2) : v.ox, ty = b ? VY(v, b[1]) - 30 : v.ins.t + 8;
        drawTag(c, v, tx, ty, focusTag.name, focusTag.sub, 'c');
      }
    }
    Object.assign(lab, { s, ox, oy, k: v.k, n, lite: !!lite });
    lc.style.transform = 'none';
  }
  // during a gesture: the label canvas drawn for an earlier view, moved and scaled to the view now
  function moveLabels() {
    const { s, ox, oy } = geo(st.view), a = s / lab.s;
    const tx = ox + LM - (LM + lab.ox) * a, ty = oy + LM - (LM + lab.oy) * a;
    lc.style.transform = 'translate(' + tx.toFixed(2) + 'px,' + ty.toFixed(2) + 'px) scale(' + a.toFixed(5) + ')';
    return { a, tx, ty };
  }

  /* ---------- layer 3: rings and cards ---------- */
  const hoverRing = $('hoverring'), pickRing = $('pickring'), card = $('card'), pin = $('pin');
  const SNAME = ['Talks', 'Venue papers', 'arXiv preprints', 'Hacker News', 'YC companies', 'Podcasts'];
  const titleOf = (i) => IT.t[i] || (M.TWOF[i] >= 0 ? IT.t[M.TWOF[i]] : '') || 'Untitled';
  const urlOf = (i) => D.url_prefixes[IT.p[i]] + IT.u[i];
  const monthName = (s) => { const m = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']; return s ? m[+s.slice(5, 7) - 1] + ' ' + s.slice(0, 4) : ''; };
  function cardHTML(i, pinned) {
    const esc = (t) => String(t).replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[ch]);
    const src = D.sources[IT.s[i]] || SNAME[M.STR[i]], g = CL[M.C[i]];
    const t = pinned ? '<a href="' + esc(urlOf(i)) + '" target="_blank" rel="noopener">' + esc(titleOf(i)) + '</a>' : esc(titleOf(i));
    return '<div class="t">' + t + '</div><div class="sub"><span class="sw" style="background:' + COL.side[sideOf(i)] + '"></span>' + esc(SNAME[M.STR[i]]) +
      (src && src !== SNAME[M.STR[i]] ? ' · ' + esc(src) : '') + ' · ' + esc(monthName(IT.d[i])) + '</div><div class="sub">Cluster ' + esc(g.code) + ': ' + esc(g.name) + ' (named by a model)</div>' +
      (pinned ? '<button type="button" id="unpin">Close</button>' : '');
  }
  function placeRing(el, i, extra) {
    if (i < 0) { el.hidden = true; return; }
    const v = st.view, r = (st.focus >= 0 && flags[4 * slot[i] + 2] ? Math.max(2.2, dotRad(v.k) + 0.9) : dotRad(v.k)) + extra, x = VX(v, M.X[i]), y = VY(v, M.Y[i]);
    el.hidden = false; el.style.width = el.style.height = (2 * r) + 'px';
    el.style.transform = 'translate(' + (x - r).toFixed(1) + 'px,' + (y - r).toFixed(1) + 'px)';
  }
  let pointer = null;
  function hitAt(px, py) {
    const v = st.view, s = v.s0 * v.k, x = WX(v, px), y = WY(v, py), r = dotRad(v.k);
    const okFn = dotFade(v.k) < 0.3 ? (i) => i === st.picked || (st.focus >= 0 && flags[4 * slot[i] + 2] === 1) : null;
    const close = nearestItem(x, y, Math.max(3, r + 1) / s, okFn);
    return close >= 0 ? close : nearestItem(x, y, Math.max(8, r + 4) / s, okFn);
  }
  function paintHover() {
    if (!pointer || st.drag) return;
    const h = hitAt(pointer.x, pointer.y);
    if (h !== st.hover) {
      st.hover = h;
      if (h >= 0 && h !== st.picked) { card.innerHTML = cardHTML(h, false); card.hidden = false; } else card.hidden = true;
    }
    placeRing(hoverRing, st.hover !== st.picked ? st.hover : -1, 3);
    if (!card.hidden) card.style.transform = 'translate(' + Math.min(pointer.x + 16, W - 350) + 'px,' + (pointer.y + 18) + 'px)';
  }
  function setPicked(i) {
    st.picked = i;
    if (i >= 0) { pin.innerHTML = cardHTML(i, true); pin.hidden = false; $('unpin').onclick = () => setPicked(-1); } else pin.hidden = true;
    if (i >= 0 && st.hover === i) card.hidden = true;
    placeRing(pickRing, i, 4); ask({ hover: true });
  }

  /* ---------- frames ---------- */
  const frames = [];
  window.atlasFrames = frames;
  const need = { gl: false, labels: false, lite: false, hover: false };
  let raf = 0, gesture = false, settleT = 0;
  function ask(o) { Object.assign(need, o); if (!raf) raf = requestAnimationFrame(frame); }
  function frame() {
    raf = 0;
    const t0 = performance.now(), kinds = [];
    if (need.gl) { drawGL(); kinds.push('gl'); placeRing(pickRing, st.picked, 4); }
    if (need.labels) { drawLabels(false); kinds.push('labels'); }
    else if (need.gl && lab.s && !EX.has('nomove')) {
      const m = moveLabels();
      // past the margin: draw the words again now (ex=lite: also when a zoom has scaled them past 0.8x or 1.4x, without halos, as v3's 'lite')
      const far = m.a > 1.4 || m.a < 0.8 || Math.abs(m.tx) > LM * 0.9 * m.a + 1 || Math.abs(m.ty) > LM * 0.9 * m.a + 1;
      if (far && Math.abs(m.a - 1) < 1e-6) { drawLabels(false); kinds.push('relabel'); }   // a pan past the margin: same sizes, so cached glyphs
      else if (far && EX.has('lite')) { drawLabels(true); kinds.push('lite'); }   // a zoom: by default the moved copy rides until the gesture settles
    }
    if (need.hover) { paintHover(); kinds.push('hover'); }
    need.gl = need.labels = need.lite = need.hover = false;
    const ms = performance.now() - t0;
    if (kinds.includes('labels')) lab.ms = ms;
    frames.push([Math.round(t0), +ms.toFixed(2), kinds.join('+') || 'none', +st.view.k.toFixed(3)]);
    if (frames.length > 600) frames.splice(0, frames.length - 600);
    if (!gesture && kinds.includes('labels')) statEl.textContent = 'zoom ' + st.view.k.toFixed(2) + ' · ' + ND.toLocaleString('en-US') + ' dots · ' + lab.n + ' labels · last label draw ' + lab.ms.toFixed(1) + ' ms (main thread)';
  }
  function settle(ms) {
    clearTimeout(settleT);
    settleT = setTimeout(() => { settleT = 0; gesture = false; ask({ labels: true, gl: true, hover: true }); }, ms);
  }

  /* ---------- input ---------- */
  const local = (e) => { const r = stage.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  stage.addEventListener('pointerdown', (e) => {
    if (e.button !== 0 || e.target.closest('#pin')) return;
    const [x, y] = local(e);
    st.drag = { x0: x, y0: y, x, y, moved: false, id: e.pointerId };
    try { stage.setPointerCapture(e.pointerId); } catch (err) { /* synthetic pointer */ }
  });
  stage.addEventListener('pointermove', (e) => {
    const [x, y] = local(e);
    pointer = { x, y };
    const d = st.drag;
    if (d) {
      if (!d.moved && Math.hypot(x - d.x0, y - d.y0) < 3) return;
      if (!d.moved) { d.moved = true; gesture = true; stage.classList.add('is-panning'); clearTimeout(settleT); st.hover = -1; hoverRing.hidden = true; card.hidden = true; }
      st.view = panPx(st.view, x - d.x, y - d.y); d.x = x; d.y = y;
      ask({ gl: true });
      return;
    }
    if (!gesture) ask({ hover: true });
  });
  const endDrag = (e) => {
    const d = st.drag; if (!d) return;
    st.drag = null; stage.classList.remove('is-panning');
    if (d.moved) { settle(0); return; }
    // a click: a dot pins it; open ground opens its region (again closes it)
    const [x, y] = local(e), h = hitAt(x, y);
    if (h >= 0) { setPicked(h); return; }
    const v = st.view, c = ownerAtWorld(WX(v, x), WY(v, y)), r = c >= 0 ? M.REGOF[c] : -1;
    setFocus(r === st.focus ? -1 : r);
  };
  stage.addEventListener('pointerup', endDrag);
  stage.addEventListener('pointercancel', () => { if (st.drag) { st.drag = null; settle(0); } });
  stage.addEventListener('wheel', (e) => {
    e.preventDefault();
    const [px, py] = local(e), unit = e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? (st.view.H || 800) : 1;
    const dy = e.deltaY * unit, f = Math.exp(-dy * (e.ctrlKey ? 0.01 : 0.0022));   // v3's wheel and pinch steps
    st.view = zoomAround(st.view, Math.max(0.5, Math.min(2, f)), px, py);
    if (!gesture) { gesture = true; st.hover = -1; hoverRing.hidden = true; card.hidden = true; }
    ask({ gl: true });
    settle(120);
  }, { passive: false });
  window.addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (st.picked >= 0) setPicked(-1); else if (st.focus >= 0) setFocus(-1); } });
  stage.addEventListener('pointerleave', () => { pointer = null; st.hover = -1; hoverRing.hidden = true; card.hidden = true; });
  let rt = 0;
  window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { size(); ask({ gl: true, labels: true }); }, 100); });

  /* ---------- start ---------- */
  size();
  const pl = X0.pl && X0.pl[0] === 'r' ? REG.findIndex((g) => g.code === X0.pl.slice(1)) : -1;   // v3's pl=r<code>
  if (pl >= 0) setFocus(pl);
  ask({ gl: true });
  const fontsReady = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
  fontsReady.then(() => { mcache.clear(); tw10.clear(); tplace.key = ''; ask({ gl: true, labels: true }); requestAnimationFrame(() => { window.spikeReady = true; }); });
  window.spike = {
    state: () => ({ ex: [...EX], lm: LM, view: { ...st.view }, focus: st.focus, hover: st.hover, picked: st.picked, dpr, cw: glc.width, ch: glc.height, labels: lab.n, labelMs: lab.ms, win: st.win.slice(), J: { ...J } }),
    setFocus, setView: (o) => { st.view = { ...st.view, ...o }; ask({ gl: true, labels: true }); },
  };
})();
