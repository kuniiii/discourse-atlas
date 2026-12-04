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
  const stage = $('stage'), glc = $('gl'), statEl = $('stat');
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
  // a word's one size (Peter, 5 Dec: words should not resize with the zoom): v3's size at zoom FIXK, set by its works
  const FIXK = +(X0.fk || 2.25), TFIX = TSIZE.map((t) => Math.min(t * Math.pow(FIXK, 0.3), t + 9));
  const termFS = (j) => TFIX[j];   // v3's placement() reads this: its boxes are these sizes at each band's zoom
  function homeView(W, H) {
    const ins = { l: 0, r: 0, t: 44, b: 86 }, aw = W, ah = Math.max(160, H - ins.t - ins.b);
    return { W, H, s0: Math.min(aw - 110, ah - 16), k: 1, cx: 0.5, cy: 0.5, ox: aw / 2, oy: ins.t + ah / 2, ins };
  }
  function size() {
    W = Math.max(320, stage.clientWidth); H = Math.max(240, stage.clientHeight);
    dpr = Math.min(2, window.devicePixelRatio || 1);
    glc.width = Math.round(W * dpr); glc.height = Math.round(H * dpr); glc.style.width = W + 'px'; glc.style.height = H + 'px';
    const lcv = $('labels'); if (lcv) { if (EX.has('c2d')) { lcv.width = glc.width; lcv.height = glc.height; lcv.style.width = W + 'px'; lcv.style.height = H + 'px'; lcv.style.left = lcv.style.top = '0px'; } else lcv.remove(); }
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

  let Lnow = null;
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
    if (LMODE === 'gl' && Lnow) drawSprites(Lnow.under);   // the words, under the dim as in v3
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
      if (LMODE === 'gl' && Lnow && Lnow.tag) drawSprites([Lnow.tag]);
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
    ask({ gl: true });
  }

  /* ---------- layer 2: words, region names and the tag as sprites (the Mapbox / Google Maps label model) ----------
     Peter, 5 Dec: "what is a bit uncomfortable is how the labels are resizing at different zoom levels". Each word is
     rastered once, with v3's halo, at one fixed size set by its works (v3's TSIZE at zoom FIXK, as termFS), never by
     the zoom. Every frame draws the sprites 1:1 at their anchors' new screen positions, on whole device pixels: text
     only moves. The zoom changes which words show (v3's placement per band, with these fixed sizes); a word that joins,
     leaves, or would overlap a word placed before it fades over FADE ms, during a gesture too.
     LMODE gl: sprites as instanced quads in the WebGL pass, under the dim like v3's words. LMODE c2d (ex=c2d): the
     same sprites copied with drawImage onto a 2D canvas over the map each frame. */
  const LMODE = EX.has('c2d') ? 'c2d' : 'gl', FADE = +(X0.fade || 200);
  const AW = 4096, PADS = 2, atlases = [];
  function newAtlas() {
    const cv = document.createElement('canvas'); cv.width = cv.height = AW;
    const A = { cv, c: cv.getContext('2d'), tex: null, x: PADS, y: PADS, rowH: 0, dirty: null, n: atlases.length };
    if (LMODE === 'gl') {
      A.tex = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, A.tex); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, AW, AW);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    }
    atlases.push(A); return A;
  }
  function alloc(w, h) {
    let A = atlases[atlases.length - 1] || newAtlas();
    if (A.x + w + PADS > AW) { A.y += A.rowH + PADS; A.x = PADS; A.rowH = 0; }
    if (A.y + h + PADS > AW) { A = newAtlas(); }
    const r = { a: A, x: A.x, y: A.y, w, h };
    A.x += w + PADS; A.rowH = Math.max(A.rowH, h);
    A.dirty = A.dirty ? [Math.min(A.dirty[0], r.y), Math.max(A.dirty[1], r.y + h)] : [r.y, r.y + h];
    return r;
  }
  function upload() {   // the rows rastered since the last upload, into each atlas's texture
    if (LMODE !== 'gl') { for (const A of atlases) A.dirty = null; return; }
    for (const A of atlases) {
      if (!A.dirty) continue;
      gl.bindTexture(gl.TEXTURE_2D, A.tex); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, A.dirty[0]);
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, A.dirty[0], AW, A.dirty[1] - A.dirty[0], gl.RGBA, gl.UNSIGNED_BYTE, A.cv);
      gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
      A.dirty = null;
    }
  }
  const sprites = new Map();   // 'w' + j, 'r' + id, 'tag' -> { a, x, y, w, h, ax, ay } (device px; ax, ay the anchor in it)
  function spriteBox(w, h, ax, ay, draw) {
    const r = alloc(w, h), c = r.a.c, prev = ctx;
    c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(r.x, r.y, w, h); c.beginPath(); c.rect(r.x, r.y, w, h); c.clip();
    c.setTransform(dpr, 0, 0, dpr, r.x + ax, r.y + ay);
    ctx = c;   // v3's halo() makes its gradient on ctx
    try { draw(c); } finally { ctx = prev; c.restore(); }
    return { ...r, ax, ay };
  }
  function rasterWord(j) {
    const fs = termFS(j), tw = termW10(j) * fs / 10, w = Math.ceil((tw + HALO + 6) * dpr), h = Math.ceil((fs * 1.4 + HALO + 4) * dpr), q = TERMS[j];
    const vv = { ox: 0, oy: 0, cx: q[1], cy: q[2], s0: st.view.s0, k: st.view.k };   // the word's own ground, for its halo
    return spriteBox(w, h, Math.round(w / 2), Math.round(h / 2), (c) => {
      c.font = TWT[j] + ' ' + fs.toFixed(1) + 'px ' + SANS; c.letterSpacing = '0px'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round';
      c.lineWidth = HALO; c.strokeStyle = halo(vv, -tw / 2, tw / 2, 0); c.strokeText(termText(j), 0, 0);
      c.fillStyle = TCOL[j]; c.fillText(termText(j), 0, 0);
    });
  }
  function rasterRegion(r) {   // v3's region name: uppercase, tracked, in a white box with an ink shadow (J.rbox)
    const sh = regionShape(r), wc = sh.w + 12 + 3 + 6, hc = sh.h + 8 + 3 + 6, w = Math.ceil(wc * dpr), h = Math.ceil(hc * dpr);
    return spriteBox(w, h, Math.round((3 + sh.w / 2 + 6) * dpr), Math.round((3 + sh.h / 2 + 4) * dpr), (c) => {
      const bx = { x: -sh.w / 2 - 6, y: -sh.h / 2 - 4, w: sh.w + 12, h: sh.h + 8 };
      if (J.rbox) {
        c.fillStyle = COL.ink; c.fillRect(bx.x + 3, bx.y + 3, bx.w, bx.h);
        c.fillStyle = COL.white; c.fillRect(bx.x, bx.y, bx.w, bx.h);
        c.lineWidth = 1.5; c.strokeStyle = COL.ink; c.strokeRect(bx.x + 0.75, bx.y + 0.75, bx.w - 1.5, bx.h - 1.5);
      }
      c.font = FONTS.reg; c.letterSpacing = REG_TRACK + 'px'; c.textAlign = 'center'; c.textBaseline = 'middle'; c.lineJoin = 'round';
      const g = REG[r].anchor, vv = { ox: 0, oy: 0, cx: g[0], cy: g[1], s0: st.view.s0, k: st.view.k };
      sh.lines.forEach((t, k) => {
        const yy = -sh.h / 2 + LINE.reg * (k + 0.5);
        if (!J.rbox) { c.lineWidth = HALO; c.strokeStyle = halo(vv, -sh.w / 2, sh.w / 2, yy); c.strokeText(t, 0, yy); }
        c.fillStyle = J.rbox ? COL.ink : COL.region; c.fillText(t, 0, yy);
      });
    });
  }
  function rasterTag(name, sub) {   // v3's drawTag, drawn at 0, 0 of its sprite
    const m = mctx; m.letterSpacing = '0px';
    m.font = '600 12.5px ' + SANS; const nw = m.measureText(name).width; m.font = '400 11px ' + MONO; const sw = sub ? m.measureText(sub).width + 8 : 0;
    const wc = nw + sw + 18, w = Math.ceil((wc + 4) * dpr), h = Math.ceil(28 * dpr);
    const s = spriteBox(w, h, 2 * dpr, 2 * dpr, (c) => drawTag(c, { W: 1e6, H: 1e6, ins: { l: -1e6, r: 0, t: -1e6, b: 0 } }, 0, 0, name, sub, 'l'));
    s.wc = wc; return s;
  }
  // per label: its alpha now and whether it should show; a word's box on screen (css px) for the collision test
  const lst = new Map();
  const lstats = { frames: 0, collideFrames: 0, collisions: 0, fadingFrames: 0, raster: 0, rasterMs: 0, shown: 0 };
  let lastLabelT = 0, tagKey = '', lastTerms = new Set(), lastRegs = false;
  function labelFrame(now, budgetMs) {
    const v = st.view, band = bandOf(v.k), P = placement(band), dt = lastLabelT ? Math.min(100, now - lastLabelT) : 1e9;
    lastLabelT = now;
    const regA = v.k <= REG_OFF[0] ? 1 : Math.max(0, (REG_OFF[1] - v.k) / (REG_OFF[1] - REG_OFF[0]));
    for (const e of lst.values()) e.want = 0;
    const cand = [];   // in placement order: region names first, then the words (kept words of the band before, then new)
    const sh2 = (R) => R.sh.w / 2 + 6;
    if (regA > 0) for (const R of P.regs) {
      const x = Math.max(v.ins.l + sh2(R) + 6, Math.min(v.W - v.ins.r - sh2(R) - 6, VX(v, R.x))), y = VY(v, R.y);
      cand.push({ key: 'r' + R.id, x, y, hw: R.sh.w / 2 + 6, hh: R.sh.h / 2 + 4, mul: regA, reg: R.id });
    }
    for (const j of P.terms) {
      const q = TERMS[j], x = VX(v, q[1]), y = VY(v, q[2]), fs = termFS(j), hw = termW10(j) * fs / 20 + 1.5, hh = fs * 0.475;
      if (x + hw < -200 || x - hw > v.W + 200 || y + hh < -120 || y - hh > v.H + 120) continue;   // a margin, so a pan brings words in already shown
      cand.push({ key: 'w' + j, x, y, hw, hh, mul: 1, j });
    }
    // collision: a label that would overlap one placed before it in this frame does not show (it fades out)
    const CELL = 64, grid = new Map(), placed = [];
    let coll = 0;
    for (const c of cand) {
      const B = [c.x - c.hw, c.y - c.hh, c.x + c.hw, c.y + c.hh];
      let hit = false;
      for (let gx = Math.floor(B[0] / CELL); gx <= Math.floor(B[2] / CELL) && !hit; gx++) for (let gy = Math.floor(B[1] / CELL); gy <= Math.floor(B[3] / CELL) && !hit; gy++) {
        const l = grid.get(gx * 10007 + gy); if (l) for (const o of l) if (B[0] < o[2] && o[0] < B[2] && B[1] < o[3] && o[1] < B[3]) { hit = true; break; }
      }
      if (hit) { coll++; continue; }
      for (let gx = Math.floor(B[0] / CELL); gx <= Math.floor(B[2] / CELL); gx++) for (let gy = Math.floor(B[1] / CELL); gy <= Math.floor(B[3] / CELL); gy++) { const k2 = gx * 10007 + gy; if (!grid.has(k2)) grid.set(k2, []); grid.get(k2).push(B); }
      let e = lst.get(c.key);
      // a word the band already had (it came in by a pan) shows at once; one the band adds fades in
      if (!e) { e = { a: !lstats.frames || (c.j != null ? lastTerms.has(c.j) : lastRegs) ? 1 : 0, want: 1 }; lst.set(c.key, e); }
      e.want = 1; e.c = c; placed.push(c);
    }
    lastTerms = new Set(P.terms); lastRegs = regA > 0;
    lstats.frames++; if (coll) { lstats.collideFrames++; lstats.collisions += coll; }
    // sprites for what shows, within a time budget (a word joins by fading in, so a frame or two late is not seen)
    const t0 = performance.now();
    let rast = 0;
    for (const c of placed) {
      if (sprites.has(c.key)) continue;
      if (rast && performance.now() - t0 > budgetMs) break;
      sprites.set(c.key, c.reg != null ? rasterRegion(c.reg) : rasterWord(c.j)); rast++;
    }
    let tag = null;
    if (st.focus >= 0 && focusTag) {
      const key = focusTag.name + '|' + focusTag.sub;
      if (key !== tagKey) { sprites.set('tag', rasterTag(focusTag.name, focusTag.sub)); tagKey = key; rast++; }
      const S = sprites.get('tag'), b = focusTag.b, x = b ? VX(v, (b[0] + b[2]) / 2) : v.ox, y = b ? VY(v, b[1]) - 30 : v.ins.t + 8, i0 = v.ins;
      const x0 = Math.max(i0.l + 8, Math.min(v.W - i0.r - S.wc - 8, x - S.wc / 2)), y0 = Math.max(i0.t + 2, Math.min(v.H - i0.b - 24 - 6, y));
      tag = { S, dx: Math.round(x0 * dpr) - S.ax, dy: Math.round(y0 * dpr) - S.ay, a: 1 };
    }
    if (rast) { upload(); lstats.raster += rast; lstats.rasterMs += performance.now() - t0; }
    // fades: toward 1 when it should show, toward 0 when not; words without a sprite yet wait at 0
    let fading = false;
    const under = [];
    for (const [key, e] of lst) {
      const target = e.want && sprites.has(key) ? 1 : 0;
      if (e.a !== target) { e.a = target > e.a ? Math.min(1, e.a + dt / FADE) : Math.max(0, e.a - dt / FADE); if (e.a !== target) fading = true; }
      if (e.a <= 0 && !e.want) { lst.delete(key); continue; }
      if (e.a <= 0) continue;
      const S = sprites.get(key), c = e.c;
      if (!S) continue;
      if (!e.want) { c.x = key[0] === 'w' ? VX(v, TERMS[+key.slice(1)][1]) : c.x; c.y = key[0] === 'w' ? VY(v, TERMS[+key.slice(1)][2]) : c.y; }   // a word fading out keeps moving with the map
      under.push({ S, dx: Math.round(c.x * dpr) - S.ax, dy: Math.round(c.y * dpr) - S.ay, a: e.a * c.mul, reg: key[0] === 'r' });
    }
    under.sort((p, q2) => (p.reg - q2.reg));   // words first, region names on top (v3's order)
    if (fading) lstats.fadingFrames++;
    lstats.shown = under.length;
    return { under, tag, fading, rast, coll };
  }
  // in idle time, at rest: sprites for the words the next bands in and out would add near the view, so a zoom finds
  // them ready (each idle slice up to 6 ms)
  let preT = 0;
  function prefetch() {
    if (preT || gesture || EX.has('noprefetch')) return;
    const run = (dl) => {
      preT = 0;
      if (gesture) return;
      const v = st.view, b0 = bandOf(v.k), t0 = performance.now(), lim = () => (dl && dl.timeRemaining ? dl.timeRemaining() > 2 : performance.now() - t0 < 6);
      let n = 0, left = false;
      for (const b of [b0 + 1, b0 - 1, b0 + 2]) {
        if (b < 0 || b >= BANDS.length) continue;
        const P = placement(b), k = Math.max(BANDS[b], 1);
        for (const j of P.terms) {
          if (sprites.has('w' + j)) continue;
          const x = v.ox + (TERMS[j][1] - v.cx) * v.s0 * k, y = v.oy + (TERMS[j][2] - v.cy) * v.s0 * k;   // where it sits at that band's zoom, round the same middle
          if (x < -300 || x > v.W + 300 || y < -200 || y > v.H + 200) continue;
          if (!lim()) { left = true; break; }
          sprites.set('w' + j, rasterWord(j)); n++;
        }
        if (left) break;
      }
      if (n) { upload(); lstats.prefetched = (lstats.prefetched || 0) + n; }
      if (left) prefetch();
    };
    preT = window.requestIdleCallback ? requestIdleCallback(run, { timeout: 500 }) : setTimeout(run, 50);
  }
  // WebGL: the sprites as quads, one draw per atlas
  const LBLP = prog(`#version 300 es
  in vec4 aR; in vec4 aUV; in float aA; uniform vec2 uSize; out vec2 vUV; out float vA;
  void main() {
    vec2 c = vec2[6](vec2(0., 0.), vec2(1., 0.), vec2(1., 1.), vec2(0., 0.), vec2(1., 1.), vec2(0., 1.))[gl_VertexID];
    vec2 p = mix(aR.xy, aR.zw, c); vUV = mix(aUV.xy, aUV.zw, c); vA = aA;
    gl_Position = vec4(p.x / uSize.x * 2. - 1., 1. - p.y / uSize.y * 2., 0., 1.);
  }`, `#version 300 es
  precision highp float; uniform sampler2D uTex; in vec2 vUV; in float vA; out vec4 o;
  void main() { o = texture(uTex, vUV) * vA; }`);
  const lblVao = gl.createVertexArray(), lblBuf = gl.createBuffer();
  gl.bindVertexArray(lblVao); gl.bindBuffer(gl.ARRAY_BUFFER, lblBuf);
  for (const [nm, n, off] of [['aR', 4, 0], ['aUV', 4, 16], ['aA', 1, 32]]) { const l = gl.getAttribLocation(LBLP.p, nm); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, n, gl.FLOAT, false, 36, off); gl.vertexAttribDivisor(l, 1); }
  gl.bindVertexArray(null);
  let lblData = new Float32Array(9 * 512);
  function drawSprites(list) {
    if (!list.length) return;
    gl.useProgram(LBLP.p); gl.bindVertexArray(lblVao); gl.uniform2f(LBLP.u.uSize, glc.width, glc.height); gl.activeTexture(gl.TEXTURE0); gl.uniform1i(LBLP.u.uTex, 0);
    gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    for (const A of atlases) {
      let n = 0;
      if (lblData.length < list.length * 9) lblData = new Float32Array(list.length * 9 * 2);
      for (const L of list) {
        if (L.S.a !== A) continue;
        const S = L.S, o = 9 * n++;
        lblData[o] = L.dx; lblData[o + 1] = L.dy; lblData[o + 2] = L.dx + S.w; lblData[o + 3] = L.dy + S.h;
        lblData[o + 4] = S.x / AW; lblData[o + 5] = S.y / AW; lblData[o + 6] = (S.x + S.w) / AW; lblData[o + 7] = (S.y + S.h) / AW; lblData[o + 8] = L.a;
      }
      if (!n) continue;
      gl.bindBuffer(gl.ARRAY_BUFFER, lblBuf); gl.bufferData(gl.ARRAY_BUFFER, lblData.subarray(0, 9 * n), gl.STREAM_DRAW);
      gl.bindTexture(gl.TEXTURE_2D, A.tex); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, n);
    }
  }
  // Canvas2D: the same sprites copied onto a canvas over the map (ex=c2d), the dim applied to them as v3 does
  const lc = LMODE === 'c2d' ? $('labels') : null, lcx = lc ? lc.getContext('2d') : null;
  function paintC2D(L) {
    const c = lcx, v = st.view;
    c.setTransform(1, 0, 0, 1, 0, 0); c.globalCompositeOperation = 'source-over'; c.clearRect(0, 0, lc.width, lc.height);
    const blit = (l) => { c.globalAlpha = l.a; c.drawImage(l.S.a.cv, l.S.x, l.S.y, l.S.w, l.S.h, l.dx, l.dy, l.S.w, l.S.h); };
    for (const l of L.under) blit(l);
    c.globalAlpha = 1;
    if (st.focus >= 0 && focusPath) {
      const { s, ox, oy } = geo(v);
      c.save(); c.setTransform(dpr * s, 0, 0, dpr * s, dpr * ox, dpr * oy);
      const p = new Path2D(), x0 = WX(v, -2), y0 = WY(v, -2), x1 = WX(v, v.W + 2), y1 = WY(v, v.H + 2);
      p.rect(x0, y0, x1 - x0, y1 - y0); p.addPath(focusPath);
      c.globalCompositeOperation = 'destination-out'; c.globalAlpha = DIM; c.fill(p, 'evenodd'); c.restore();
    }
    if (L.tag) blit(L.tag);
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
  let booted = false;
  function frame() {
    raf = 0;
    const t0 = performance.now(), kinds = [], want = { ...need };
    need.gl = need.labels = need.lite = need.hover = false;   // cleared first, so a frame can ask for the next one (fades)
    if (want.gl && booted) {
      Lnow = labelFrame(t0, booted === true ? 2.5 : 1e9);
      drawGL(); kinds.push('gl'); placeRing(pickRing, st.picked, 4);
      if (LMODE === 'c2d') paintC2D(Lnow);
      if (Lnow.rast) kinds.push('raster');
      if (Lnow.fading) kinds.push('fade');
      if (Lnow.fading || Lnow.rast) ask({ gl: true });
    } else if (want.gl) { Lnow = null; drawGL(); kinds.push('gl'); }
    if (want.hover) { paintHover(); kinds.push('hover'); }
    const ms = performance.now() - t0;
    frames.push([Math.round(t0), +ms.toFixed(2), kinds.join('+') || 'none', +st.view.k.toFixed(3)]);
    if (frames.length > 3000) frames.splice(0, frames.length - 3000);
    if (!gesture && !(Lnow && Lnow.fading)) statEl.textContent = 'zoom ' + st.view.k.toFixed(2) + ' · ' + ND.toLocaleString('en-US') + ' dots · ' + lstats.shown + ' labels · ' + LMODE + ' sprites';
  }
  function settle(ms) {
    clearTimeout(settleT);
    settleT = setTimeout(() => { settleT = 0; gesture = false; ask({ gl: true, hover: true }); prefetch(); }, ms);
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
  window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { size(); ask({ gl: true }); }, 100); });

  /* ---------- start ---------- */
  size();
  const pl = X0.pl && X0.pl[0] === 'r' ? REG.findIndex((g) => g.code === X0.pl.slice(1)) : -1;   // v3's pl=r<code>
  if (pl >= 0) setFocus(pl);
  ask({ gl: true });
  const fontsReady = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
  fontsReady.then(() => { mcache.clear(); tw10.clear(); tplace.key = ''; groundFrame(T, LEAN); booted = 'boot'; ask({ gl: true }); requestAnimationFrame(() => { booted = true; prefetch(); }); requestAnimationFrame(() => { window.spikeReady = true; }); });
  window.spike = {
    state: () => ({ ex: [...EX], lmode: LMODE, fixk: FIXK, lstats: { ...lstats }, atlases: atlases.length, sprites: sprites.size, view: { ...st.view }, focus: st.focus, hover: st.hover, picked: st.picked, dpr, cw: glc.width, ch: glc.height, labels: lstats.shown, win: st.win.slice(), J: { ...J } }),
    setFocus, setView: (o) => { st.view = { ...st.view, ...o }; ask({ gl: true }); },
  };
})();
