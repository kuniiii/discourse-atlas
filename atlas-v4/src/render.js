/* render.js: the map in one WebGL2 canvas (#gl), drawn only when something changed (redraw), and in this order:
   1. the ground: paper, fog and lean tint baked into one texture, contours drawn in the shader from the density grid
      (hairlines of constant width at any zoom)
   2. the dots that are not the focus's (one buffer; the window, lens and focus classes per dot are re-uploaded only when
      they change; the zoom only changes uniforms)
   3. words, region names and reading marks (sprites, labels.js)
   4. the focus: the dim outside its outline (a stencil of its rings) or the halo; its dots in the side colours; then
      the ops the focus, titles, compass and tools add (circles, lines, sprites), batched in their order
   A pan or a zoom changes uniforms and the sprites' positions; nothing is rastered again.
   Rare things go on #ov, a 2D canvas: the lens and the debug overlay.
   Exports: gl, redraw, drawNow, resizeGL, glOK, frames, glRead, glDataURL, dotSlot. */
const glc = $('gl'), ovc = $('ov'), ovx = ovc.getContext('2d');
let gl = null, glOK = false, G = null;
const frames = [];   // [t0, ms, kind, k] per frame (checks/bench.mjs reads it)
window.atlasFrames = frames;
const DIM = 0.8, DIM_IN = 0.55;

const VS_FULL = `#version 300 es
void main() { vec2 p = vec2[3](vec2(-1., -1.), vec2(3., -1.), vec2(-1., 3.))[gl_VertexID]; gl_Position = vec4(p, 0., 1.); }`;
const SH = {
  ground: [VS_FULL, `#version 300 es
precision highp float;
uniform vec3 uView; uniform float uH, uTPAD, uTSPAN, uLW; uniform int uNLev; uniform float uLev[40];
uniform vec3 uPaper, uCont; uniform sampler2D uGround, uDens;
out vec4 o;
void main() {
  vec2 p = vec2(gl_FragCoord.x, uH - gl_FragCoord.y), w = (p - uView.xy) / uView.z, u = (w + uTPAD) / uTSPAN;
  vec3 c = (u.x >= 0. && u.y >= 0. && u.x <= 1. && u.y <= 1.) ? texture(uGround, u).rgb : uPaper;
  if (uNLev > 0) { float d = texture(uDens, u).r, fw = fwidth(d);
    if (fw > 0.) for (int k = 0; k < 40; k++) { if (k >= uNLev) break; float dist = abs(d - uLev[k]) / fw; c = mix(c, uCont, 0.5 * clamp(uLW * 0.5 + 0.5 - dist, 0., 1.)); } }
  o = vec4(c, 1.);
}`],
  // the dots: pass 0 the quiet ones (not the focus's), 1 the focus's, 2 a disc behind or a ring round the focus's strong ones
  dots: [`#version 300 es
in vec2 aPos; in vec4 aF;
uniform vec3 uView; uniform vec2 uSize; uniform float uDpr, uR, uA, uFade, uRR, uMinA, uMaxA, uExtra, uRing; uniform int uPass; uniform vec3 uSide0, uSide1; uniform vec4 uCol;
out vec4 vCol; out float vR; out float vPS; out float vRing;
void main() {
  float side = aF.x, mode = aF.y, w = aF.z / 255., fc = aF.w, a = 0., r = 0.;
  if (uPass == 0) {
    if (fc < 0.5 && uFade >= 0.02) {
      if (mode < 0.5) { a = uA * uFade; r = uR; } else if (mode < 1.5) { a = 0.12 * uFade; r = 0.85 * uR; } else { a = uA * uFade * (0.12 + 0.88 * w); r = uR; }
    }
  } else if (fc > 0.5) {
    if (fc < 1.5) { a = 0.95; r = uRR; } else if (fc < 2.5) { a = 0.16; r = 0.8 * uRR; } else if (fc < 3.5) { a = 0.14; r = 0.7 * uRR; } else { a = 0.2 + 0.75 * w; r = uRR; }
  }
  a = floor(a * 20. + 0.5) / 20.;
  if (a < uMinA || a >= uMaxA) a = 0.;
  vec3 col = side > 0.5 ? uSide1 : uSide0;
  if (uPass == 2) { if (a < 0.5) a = 0.; else { r += uExtra; col = uCol.rgb; a = uCol.a; } }
  vec2 p = uView.xy + aPos * uView.z; float R = r * uDpr, ps = 2. * R + 2. + uRing * uDpr * 2.;
  gl_Position = a > 0. ? vec4(p.x / uSize.x * 2. - 1., 1. - p.y / uSize.y * 2., 0., 1.) : vec4(2., 2., 2., 1.);
  gl_PointSize = a > 0. ? ps : 0.; vR = R; vPS = ps; vCol = vec4(col, a); vRing = uRing * uDpr;
}`, `#version 300 es
precision mediump float;
in vec4 vCol; in float vR; in float vPS; in float vRing; out vec4 o;
void main() {
  float d = length(gl_PointCoord - 0.5) * vPS;
  float cov = vRing > 0. ? clamp(vRing * 0.5 + 0.5 - abs(d - vR), 0., 1.) : clamp(vR + 0.5 - d, 0., 1.);
  if (cov <= 0.) discard;
  float a = vCol.a * cov; o = vec4(vCol.rgb * a, a);
}`],
  fan: [`#version 300 es
in vec2 aPos; uniform vec3 uView; uniform vec2 uSize;
void main() { vec2 p = uView.xy + aPos * uView.z; gl_Position = vec4(p.x / uSize.x * 2. - 1., 1. - p.y / uSize.y * 2., 0., 1.); }`, `#version 300 es
precision mediump float; out vec4 o; void main() { o = vec4(0.); }`],
  fill: [VS_FULL, `#version 300 es
precision mediump float; uniform vec4 uCol; out vec4 o; void main() { o = uCol; }`],
  // lines: one quad per segment, antialiased across; world (the outline) or screen (leaders, underlines) end points
  lines: [`#version 300 es
in vec4 aAB; in vec2 aW; in vec4 aCol;
uniform vec3 uView; uniform vec2 uSize; uniform float uDpr; uniform int uWorld;
out float vD; out float vHW; out float vSoft; out vec4 vCol;
void main() {
  vec2 c = vec2[6](vec2(0., -1.), vec2(1., -1.), vec2(1., 1.), vec2(0., -1.), vec2(1., 1.), vec2(0., 1.))[gl_VertexID];
  vec2 a = uWorld == 1 ? uView.xy + aAB.xy * uView.z : aAB.xy * uDpr, b = uWorld == 1 ? uView.xy + aAB.zw * uView.z : aAB.zw * uDpr;
  vec2 d = b - a; float L = length(d); d = L > 0. ? d / L : vec2(1., 0.);
  float hw = aW.x * uDpr, soft = aW.y * uDpr, ext = hw + soft + 1.;
  vec2 n = vec2(-d.y, d.x), p = mix(a - d * (uWorld == 1 ? 0. : 0.), b, c.x) + n * c.y * ext;
  vD = c.y * ext; vHW = hw; vSoft = soft; vCol = aCol;
  gl_Position = vec4(p.x / uSize.x * 2. - 1., 1. - p.y / uSize.y * 2., 0., 1.);
}`, `#version 300 es
precision highp float; in float vD; in float vHW; in float vSoft; in vec4 vCol; out vec4 o;
void main() {
  float e = abs(vD), cov = vSoft > 0. ? exp(-max(0., e - vHW) * max(0., e - vHW) / (0.5 * vSoft * vSoft)) * clamp(vHW + vSoft - e, 0., 1.) : clamp(vHW + 0.5 - e, 0., 1.);
  float a = vCol.a * cov; o = vec4(vCol.rgb * a, a);
}`],
  // circles: a disc and or a ring (dashed or not), screen positions
  circ: [`#version 300 es
in vec4 aC; in vec4 aFill; in vec4 aStroke; in vec2 aDash;
uniform vec2 uSize; uniform float uDpr;
out vec2 vP; out float vR; out float vSW; out vec4 vFill; out vec4 vStroke; out vec2 vDash;
void main() {
  vec2 c = vec2[6](vec2(-1., -1.), vec2(1., -1.), vec2(1., 1.), vec2(-1., -1.), vec2(1., 1.), vec2(-1., 1.))[gl_VertexID];
  float R = aC.z * uDpr, sw = aC.w * uDpr, ext = R + sw + 2.;
  vec2 p = aC.xy * uDpr + c * ext;
  vP = c * ext; vR = R; vSW = sw; vFill = aFill; vStroke = aStroke; vDash = aDash * uDpr;
  gl_Position = vec4(p.x / uSize.x * 2. - 1., 1. - p.y / uSize.y * 2., 0., 1.);
}`, `#version 300 es
precision highp float; in vec2 vP; in float vR; in float vSW; in vec4 vFill; in vec4 vStroke; in vec2 vDash; out vec4 o;
void main() {
  float d = length(vP), f = clamp(vR + 0.5 - d, 0., 1.) * vFill.a, s = vSW > 0. ? clamp(vSW * 0.5 + 0.5 - abs(d - vR), 0., 1.) * vStroke.a : 0.;
  if (vDash.x > 0. && s > 0.) { float arc = (atan(vP.y, vP.x) + 3.14159265) * vR; if (mod(arc, vDash.x + vDash.y) > vDash.x) s = 0.; }
  vec3 col = vFill.rgb * f; float a = f;
  col = col * (1. - s) + vStroke.rgb * s; a = a * (1. - s) + s;
  if (a <= 0.) discard;
  o = vec4(col, a);
}`],
  // sprites: plain (premultiplied colour) or channel (red: the fill colour, green: the ground under it, blue: white)
  spr: [`#version 300 es
in vec4 aR; in vec4 aUV; in vec4 aCA; in float aMode;
uniform vec2 uSize;
out vec2 vUV; out vec4 vCA; out float vMode;
void main() {
  vec2 c = vec2[6](vec2(0., 0.), vec2(1., 0.), vec2(1., 1.), vec2(0., 0.), vec2(1., 1.), vec2(0., 1.))[gl_VertexID];
  vec2 p = mix(aR.xy, aR.zw, c); vUV = mix(aUV.xy, aUV.zw, c); vCA = aCA; vMode = aMode;
  gl_Position = vec4(p.x / uSize.x * 2. - 1., 1. - p.y / uSize.y * 2., 0., 1.);
}`, `#version 300 es
precision highp float;
uniform sampler2D uTex, uGround; uniform vec3 uView, uPaper; uniform float uH, uTPAD, uTSPAN;
in vec2 vUV; in vec4 vCA; in float vMode; out vec4 o;
void main() {
  vec4 t = texture(uTex, vUV);
  if (vMode < 0.5) { o = t * vCA.a; return; }
  vec2 p = vec2(gl_FragCoord.x, uH - gl_FragCoord.y), w = (p - uView.xy) / uView.z, u = (w + uTPAD) / uTSPAN;
  vec3 g = (u.x >= 0. && u.y >= 0. && u.x <= 1. && u.y <= 1.) ? texture(uGround, u).rgb : uPaper;
  o = vec4(vCA.rgb * t.r + g * t.g + vec3(t.b), t.a) * vCA.a;
}`],
};

function prog(vs, fs) {
  const mk = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s)); return s; };
  const p = gl.createProgram(); gl.attachShader(p, mk(gl.VERTEX_SHADER, vs)); gl.attachShader(p, mk(gl.FRAGMENT_SHADER, fs)); gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p));
  const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
  for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name.replace(/\[0\]$/, '')] = gl.getUniformLocation(p, a.name); }
  return { p, u };
}
function instAttrs(P, buf, spec, stride) {   // instanced float attributes [name, size, offset]
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  for (const [nm, n, off] of spec) { const l = gl.getAttribLocation(P.p, nm); if (l < 0) continue; gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, n, gl.FLOAT, false, stride, off); gl.vertexAttribDivisor(l, 1); }
}
/* the dots, in ORDER; slot[i] is a work's place in the buffers */
const ND = ORDER.length, dotSlot = new Int32Array(N).fill(-1);
ORDER.forEach((i, k) => { dotSlot[i] = k; });
const dotPos = new Float32Array(2 * ND), dotAttr = new Uint8Array(4 * ND);
ORDER.forEach((i, k) => { dotPos[2 * k] = M.X[i]; dotPos[2 * k + 1] = M.Y[i]; dotAttr[4 * k] = sideOf(i); });

function initGL() {
  gl = glc.getContext('webgl2', { antialias: false, stencil: true, alpha: false, depth: false, premultipliedAlpha: true, preserveDrawingBuffer: false, powerPreference: 'high-performance' });
  if (!gl) return false;
  AW = Math.min(AW_MAX, gl.getParameter(gl.MAX_TEXTURE_SIZE) || 2048);
  G = { P: {} };
  for (const [k, [vs, fs]] of Object.entries(SH)) G.P[k] = prog(vs, fs);
  G.empty = gl.createVertexArray();
  // dots
  G.dotVao = gl.createVertexArray(); gl.bindVertexArray(G.dotVao);
  G.dotPosBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, G.dotPosBuf); gl.bufferData(gl.ARRAY_BUFFER, dotPos, gl.STATIC_DRAW);
  let l = gl.getAttribLocation(G.P.dots.p, 'aPos'); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 0, 0);
  G.dotAttrBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, G.dotAttrBuf); gl.bufferData(gl.ARRAY_BUFFER, dotAttr, gl.DYNAMIC_DRAW);
  l = gl.getAttribLocation(G.P.dots.p, 'aF'); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 4, gl.UNSIGNED_BYTE, false, 0, 0);
  // the focus's fan (stencil) and outline (world lines)
  G.fanVao = gl.createVertexArray(); G.fanBuf = gl.createBuffer(); G.fanN = 0;
  gl.bindVertexArray(G.fanVao); gl.bindBuffer(gl.ARRAY_BUFFER, G.fanBuf); l = gl.getAttribLocation(G.P.fan.p, 'aPos'); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 0, 0);
  const lineVao = (buf) => { const vao = gl.createVertexArray(); gl.bindVertexArray(vao); instAttrs(G.P.lines, buf, [['aAB', 4, 0], ['aW', 2, 16], ['aCol', 4, 24]], 40); return vao; };
  G.segBuf = gl.createBuffer(); G.segVao = lineVao(G.segBuf); G.segN = 0;
  G.lineBuf = gl.createBuffer(); G.lineVao = lineVao(G.lineBuf);
  G.circBuf = gl.createBuffer(); G.circVao = gl.createVertexArray(); gl.bindVertexArray(G.circVao);
  instAttrs(G.P.circ, G.circBuf, [['aC', 4, 0], ['aFill', 4, 16], ['aStroke', 4, 32], ['aDash', 2, 48]], 56);
  G.sprBuf = gl.createBuffer(); G.sprVao = gl.createVertexArray(); gl.bindVertexArray(G.sprVao);
  instAttrs(G.P.spr, G.sprBuf, [['aR', 4, 0], ['aUV', 4, 16], ['aCA', 4, 32], ['aMode', 1, 48]], 52);
  gl.bindVertexArray(null);
  // textures: the ground (baked) and the density (contours)
  const tex = () => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); return t; };
  G.groundTex = tex(); G.densTex = tex(); G.tex = tex;
  for (const P of spritePages) { P.tex = null; P.dirty = [0, AW]; }
  dirty.ground = dirty.dots = dirty.focus = true; G.densKey = '';
  glOK = true;
  return true;
}
function resizeGL() { /* the canvas size is set by sizeCanvas; viewports follow it each frame */ }
glc.addEventListener('webglcontextlost', (e) => { e.preventDefault(); glOK = false; showGLNote('The map lost its graphics context (the GPU was busy or reset). It comes back by itself; reload if it does not.'); });
glc.addEventListener('webglcontextrestored', () => { try { initGL(); hideGLNote(); redraw(); } catch (err) { showGLNote('The map could not restore its graphics context: ' + (err && err.message || err) + '. Reload the page.'); } });
function showGLNote(text) { let n = $('glnote'); if (!n) { n = E('p', { class: 'nogl', id: 'glnote' }); mapEl.append(n); } n.textContent = text; n.hidden = false; }
function hideGLNote() { const n = $('glnote'); if (n) n.hidden = true; }

/* ---------- the ground, baked: paper, fog (bicubic once, 4 times its grid) and the lean tint, 2048 px ---------- */
function bakeGround() {
  const T = terrain(), lean = leanLayer(), GT = 2048, cv = document.createElement('canvas'); cv.width = cv.height = GT;
  const x = cv.getContext('2d'); x.fillStyle = COL.mapbg; x.fillRect(0, 0, GT, GT); x.imageSmoothingEnabled = true; x.imageSmoothingQuality = 'high';
  if (J.fog) {
    const fog = document.createElement('canvas'); fog.width = fog.height = TG; const fx = fog.getContext('2d'), img = fx.createImageData(TG, TG);
    for (let i = 0; i < T.fogA.length; i++) { img.data[4 * i] = COL.fog[0]; img.data[4 * i + 1] = COL.fog[1]; img.data[4 * i + 2] = COL.fog[2]; img.data[4 * i + 3] = T.fogA[i]; }
    fx.putImageData(img, 0, 0);
    const up = document.createElement('canvas'); up.width = up.height = TG * 4; const ux = up.getContext('2d'); ux.imageSmoothingEnabled = true; ux.imageSmoothingQuality = 'high'; ux.drawImage(fog, 0, 0, TG * 4, TG * 4);
    x.imageSmoothingQuality = 'low'; x.drawImage(up, 0, 0, GT, GT); x.imageSmoothingQuality = 'high';
  }
  if (lean) { const lc = document.createElement('canvas'); lc.width = lc.height = LG; lc.getContext('2d').putImageData(new ImageData(lean.data, LG, LG), 0, 0); x.drawImage(lc, 0, 0, GT, GT); }
  gl.bindTexture(gl.TEXTURE_2D, G.groundTex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, cv);
  if (G.densKey !== T.key.split('|')[0]) { gl.bindTexture(gl.TEXTURE_2D, G.densTex); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16F, TG, TG, 0, gl.RED, gl.FLOAT, T.grid); G.densKey = T.key.split('|')[0]; }
  G.levels = T.levels;
}
/* ---------- the dots' classes: per work, its side, how the window or a lens or decay draws it, its focus class ---------- */
function computeDots() {
  const fm = focusMask(), lm = lensMask(), mw = MW(), w = st.win;
  for (let k = 0; k < ND; k++) {
    const i = ORDER[k], o = 4 * k;
    let mode = 0, wt = 0, fc = 0;
    const lensOut = lm && !lm[i], inw = CA.dotInW(M, i, w);
    if (lensOut) mode = 1; else if (mw) { mode = 2; wt = Math.round(255 * mw[M.MP[i]]); } else if (!inw) mode = 1;
    if (fm && fm[i]) { fc = lensOut ? 3 : mw ? 4 : inw ? 1 : 2; }
    dotAttr[o + 1] = mode; dotAttr[o + 2] = wt; dotAttr[o + 3] = fc;
  }
  gl.bindBuffer(gl.ARRAY_BUFFER, G.dotAttrBuf); gl.bufferSubData(gl.ARRAY_BUFFER, 0, dotAttr);
}
/* the focus's rings as a stencil fan and as world lines */
function uploadFocusRings(rings) {
  const fan = [], seg = [];
  for (const R of rings || []) {
    for (let k = 2; k + 3 < R.length; k += 2) fan.push(R[0], R[1], R[k], R[k + 1], R[k + 2], R[k + 3]);
    for (let k = 0; k < R.length; k += 2) { const m = (k + 2) % R.length; seg.push(R[k], R[k + 1], R[m], R[m + 1], 0, 0, 0, 0, 0, 0); }
  }
  gl.bindBuffer(gl.ARRAY_BUFFER, G.fanBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(fan), gl.STATIC_DRAW); G.fanN = fan.length / 2;
  G.segData = new Float32Array(seg); G.segN = seg.length / 10;
}
function setSegStyle(hw, soft, col) {   // the outline's width and colour live in its instance data
  const d = G.segData; if (!d) return;
  for (let k = 0; k < G.segN; k++) { const o = 10 * k; d[o + 4] = hw; d[o + 5] = soft; d[o + 6] = col[0]; d[o + 7] = col[1]; d[o + 8] = col[2]; d[o + 9] = col[3]; }
  gl.bindBuffer(gl.ARRAY_BUFFER, G.segBuf); gl.bufferData(gl.ARRAY_BUFFER, d, gl.DYNAMIC_DRAW);
}
function uploadSprites() {
  for (const P of spritePages) {
    if (!P.tex) { P.tex = G.tex(); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, AW, AW); P.dirty = [0, Math.max(P.y + P.rowH + PADS, 1)]; }
    if (!P.dirty) continue;
    const y0 = Math.max(0, P.dirty[0]), y1 = Math.min(AW, P.dirty[1]);
    gl.bindTexture(gl.TEXTURE_2D, P.tex); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.pixelStorei(gl.UNPACK_SKIP_ROWS, y0);
    if (y1 > y0) gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, y0, AW, y1 - y0, gl.RGBA, gl.UNSIGNED_BYTE, P.cv);
    gl.pixelStorei(gl.UNPACK_SKIP_ROWS, 0); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    P.dirty = null;
  }
}
const hexf = (h) => hex3(h).map((x) => x / 255);
/* ---------- batches ---------- */
let sprData = new Float32Array(13 * 512), circData = new Float32Array(14 * 128), lineData = new Float32Array(10 * 128);
function drawSprites(list, U) {
  if (!list.length) return;
  const P = G.P.spr; gl.useProgram(P.p); gl.bindVertexArray(G.sprVao);
  gl.uniform2f(P.u.uSize, glc.width, glc.height); gl.uniform3fv(P.u.uView, U.view); gl.uniform1f(P.u.uH, glc.height);
  gl.uniform1f(P.u.uTPAD, TPAD); gl.uniform1f(P.u.uTSPAN, TSPAN); gl.uniform3fv(P.u.uPaper, hexf(COL.mapbg));
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, G.groundTex); gl.uniform1i(P.u.uGround, 1);
  gl.activeTexture(gl.TEXTURE0); gl.uniform1i(P.u.uTex, 0);
  if (sprData.length < list.length * 13) sprData = new Float32Array(list.length * 26);
  for (const Pg of spritePages) {
    let n = 0;
    for (const L of list) {
      const S = L.S; if (S.page !== Pg || S.gen !== spriteGen) continue;
      const sc = L.scale || 1, o = 13 * n++, x0 = Math.round(L.x * dpr - S.ax * sc), y0 = Math.round(L.y * dpr - S.ay * sc);
      sprData[o] = x0; sprData[o + 1] = y0; sprData[o + 2] = x0 + S.w * sc; sprData[o + 3] = y0 + S.h * sc;
      sprData[o + 4] = S.x / AW; sprData[o + 5] = S.y / AW; sprData[o + 6] = (S.x + S.w) / AW; sprData[o + 7] = (S.y + S.h) / AW;
      const c = L.col || INKF; sprData[o + 8] = c[0]; sprData[o + 9] = c[1]; sprData[o + 10] = c[2]; sprData[o + 11] = L.a == null ? 1 : L.a; sprData[o + 12] = S.mode;
    }
    if (!n) continue;
    gl.bindBuffer(gl.ARRAY_BUFFER, G.sprBuf); gl.bufferData(gl.ARRAY_BUFFER, sprData.subarray(0, 13 * n), gl.STREAM_DRAW);
    gl.bindTexture(gl.TEXTURE_2D, Pg.tex); gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, n);
  }
}
function drawCircles(list) {
  if (!list.length) return;
  const P = G.P.circ; gl.useProgram(P.p); gl.bindVertexArray(G.circVao);
  gl.uniform2f(P.u.uSize, glc.width, glc.height); gl.uniform1f(P.u.uDpr, dpr);
  if (circData.length < list.length * 14) circData = new Float32Array(list.length * 28);
  list.forEach((c, n) => {
    const o = 14 * n, f = c.fill || [0, 0, 0, 0], s = c.stroke || [0, 0, 0, 0];
    circData.set([c.x, c.y, c.r, c.sw || 0, f[0], f[1], f[2], f[3], s[0], s[1], s[2], s[3], c.dash ? c.dash[0] : 0, c.dash ? c.dash[1] : 0], o);
  });
  gl.bindBuffer(gl.ARRAY_BUFFER, G.circBuf); gl.bufferData(gl.ARRAY_BUFFER, circData.subarray(0, 14 * list.length), gl.STREAM_DRAW);
  gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, list.length);
}
function drawLines(list, U) {
  if (!list.length) return;
  const P = G.P.lines; gl.useProgram(P.p); gl.bindVertexArray(G.lineVao);
  gl.uniform2f(P.u.uSize, glc.width, glc.height); gl.uniform1f(P.u.uDpr, dpr); gl.uniform3fv(P.u.uView, U.view); gl.uniform1i(P.u.uWorld, 0);
  if (lineData.length < list.length * 10) lineData = new Float32Array(list.length * 20);
  list.forEach((l, n) => { const c = l.col; lineData.set([l.x0, l.y0, l.x1, l.y1, l.hw, l.soft || 0, c[0], c[1], c[2], c[3]], 10 * n); });
  gl.bindBuffer(gl.ARRAY_BUFFER, G.lineBuf); gl.bufferData(gl.ARRAY_BUFFER, lineData.subarray(0, 10 * list.length), gl.STREAM_DRAW);
  gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, list.length);
}
function drawOutline(U) {
  if (!G.segN) return;
  const P = G.P.lines; gl.useProgram(P.p); gl.bindVertexArray(G.segVao);
  gl.uniform2f(P.u.uSize, glc.width, glc.height); gl.uniform1f(P.u.uDpr, dpr); gl.uniform3fv(P.u.uView, U.view); gl.uniform1i(P.u.uWorld, 1);
  gl.drawArraysInstanced(gl.TRIANGLES, 0, 6, G.segN);
}
/* run an op list in order, batching neighbours of the same kind */
function runOps(ops, U) {
  let i = 0;
  while (i < ops.length) {
    const t = ops[i].t, run = [];
    while (i < ops.length && ops[i].t === t) run.push(ops[i++]);
    if (t === 's') drawSprites(run, U); else if (t === 'c') drawCircles(run); else if (t === 'l') drawLines(run, U);
    else for (const o of run) o.fn(U);
  }
}
function drawDots(U, pass, minA, maxA, extra) {
  const P = G.P.dots, u = P.u; gl.useProgram(P.p); gl.bindVertexArray(G.dotVao);
  gl.uniform3fv(u.uView, U.view); gl.uniform2f(u.uSize, glc.width, glc.height); gl.uniform1f(u.uDpr, dpr);
  gl.uniform1f(u.uR, dotRad(U.k)); gl.uniform1f(u.uA, dotAlpha(U.k)); gl.uniform1f(u.uFade, dotFade(U.k)); gl.uniform1f(u.uRR, Math.max(2.2, dotRad(U.k) + 0.9));
  gl.uniform3fv(u.uSide0, hexf(COL.side[0])); gl.uniform3fv(u.uSide1, hexf(COL.side[1]));
  gl.uniform1i(u.uPass, pass); gl.uniform1f(u.uMinA, minA); gl.uniform1f(u.uMaxA, maxA);
  gl.uniform1f(u.uExtra, extra ? extra.r : 0); gl.uniform1f(u.uRing, extra && extra.ring ? extra.ring : 0); gl.uniform4fv(u.uCol, extra ? extra.col : [0, 0, 0, 0]);
  gl.drawArrays(gl.POINTS, 0, ND);
}
function stencilFocus(U) {
  gl.enable(gl.STENCIL_TEST); gl.clearStencil(0); gl.clear(gl.STENCIL_BUFFER_BIT);
  gl.colorMask(false, false, false, false); gl.stencilFunc(gl.ALWAYS, 0, 1); gl.stencilOp(gl.KEEP, gl.KEEP, gl.INVERT); gl.stencilMask(1);
  const P = G.P.fan; gl.useProgram(P.p); gl.bindVertexArray(G.fanVao); gl.uniform3fv(P.u.uView, U.view); gl.uniform2f(P.u.uSize, glc.width, glc.height); gl.drawArrays(gl.TRIANGLES, 0, G.fanN);
  gl.colorMask(true, true, true, true); gl.stencilOp(gl.KEEP, gl.KEEP, gl.KEEP);
}
function fillWhere(stencilVal, col) {   // a full-screen fill where the stencil is stencilVal (-1: everywhere)
  if (stencilVal >= 0) gl.stencilFunc(gl.EQUAL, stencilVal, 1);
  const P = G.P.fill; gl.useProgram(P.p); gl.bindVertexArray(G.empty); gl.uniform4fv(P.u.uCol, col); gl.drawArrays(gl.TRIANGLES, 0, 3);
}

/* ---------- one frame ---------- */
const need = { gl: false };
let raf = 0, booted = false;
function redraw() { need.gl = true; if (!raf) raf = requestAnimationFrame(frame); }
function frame() { raf = 0; drawNow(booted ? 2.5 : 1e9); }
let Lnow = null;
function drawNow(budget) {
  if (!glOK || !st.view) return;
  const t0 = performance.now(), kinds = [];
  need.gl = false;
  const v = st.view, s = v.s0 * v.k, ox = v.ox - v.cx * s, oy = v.oy - v.cy * s, U = { view: [ox * dpr, oy * dpr, s * dpr], k: v.k, s, ox, oy };
  if (dirty.ground) { bakeGround(); dirty.ground = false; kinds.push('ground'); }
  if (dirty.dots) { computeDots(); dirty.dots = false; kinds.push('dots'); }
  if (dirty.focus) { const Gm = focusGeomNow(); uploadFocusRings(Gm && Gm.stroke ? Gm.rings : null); dirty.focus = false; }
  Lnow = labelFrame(t0, budget == null ? 2.5 : budget);
  st.drawn = Lnow.drawn;
  const sc = buildScene(v, U, Lnow);   // the focus, its marks, titles, compass, tools: an op list (focus.js scene)
  uploadSprites();
  // draw
  gl.viewport(0, 0, glc.width, glc.height); gl.disable(gl.BLEND); gl.disable(gl.STENCIL_TEST);
  { const P = G.P.ground, u = P.u; gl.useProgram(P.p); gl.bindVertexArray(G.empty);
    gl.uniform3fv(u.uView, U.view); gl.uniform1f(u.uH, glc.height); gl.uniform1f(u.uTPAD, TPAD); gl.uniform1f(u.uTSPAN, TSPAN); gl.uniform1f(u.uLW, 0.6 * dpr);
    const lev = J.lev >= 2 ? G.levels : []; gl.uniform1i(u.uNLev, lev.length); if (lev.length) gl.uniform1fv(u.uLev, lev);
    gl.uniform3fv(u.uPaper, hexf(COL.mapbg)); gl.uniform3fv(u.uCont, hexf(COL.cont));
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, G.groundTex); gl.uniform1i(u.uGround, 0);
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, G.densTex); gl.uniform1i(u.uDens, 1);
    gl.drawArrays(gl.TRIANGLES, 0, 3); }
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  drawDots(U, 0, 0.001, 0.3); drawDots(U, 0, 0.3, 9);
  drawSprites(Lnow.list, U);
  runOps(sc.ops, U);
  gl.disable(gl.STENCIL_TEST); gl.bindVertexArray(null);
  if (Lnow.rast) kinds.push('raster');
  if (Lnow.fading) kinds.push('fade');
  if (Lnow.fading || Lnow.rast) need.gl = true;
  // the DOM that follows the map, and the 2D overlay (only when it has something)
  placeHoverRing(); placePin();
  drawOverlay(v);
  sceneEnd(v, Lnow, sc);
  const deep = v.k >= DEEP_K; if (deep !== st.deep) onDeepZoom(deep, v);
  crumbSoon();
  const ms = performance.now() - t0;
  st.lastDrawMs = ms;
  frames.push([Math.round(t0), +ms.toFixed(2), kinds.join('+') || 'gl', +v.k.toFixed(3)]);
  if (frames.length > 3000) frames.splice(0, frames.length - 3000);
  if (need.gl && !raf) raf = requestAnimationFrame(frame);
  if (!st.drag && !fly && !st.glide) prefetchLabels();
}
let ovDrawn = false;
function drawOverlay(v) {
  const want = (st.tool === 'lens' && LP.on) || st.debug;
  if (!want && !ovDrawn) return;
  ovx.setTransform(1, 0, 0, 1, 0, 0); ovx.clearRect(0, 0, ovc.width, ovc.height); ovDrawn = false;
  if (LP.on) { drawLens(ovx, v); ovDrawn = true; }
  if (st.debug) { drawDebug(ovx, v); ovDrawn = true; }
}
/* for checks: draw now and read the pixels (the drawing buffer is read in the same task, before it is presented) */
function glRead() { drawNow(1e9); const w = glc.width, h = glc.height, px = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); return { w, h, px }; }
function glPixel(x, y) { const px = new Uint8Array(4); gl.readPixels(Math.round(x * dpr), glc.height - 1 - Math.round(y * dpr), 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); return px; }
function glDataURL(q) {
  drawNow(1e9);
  const c = document.createElement('canvas'); c.width = glc.width; c.height = glc.height;
  const x = c.getContext('2d'); x.drawImage(glc, 0, 0); x.drawImage(ovc, 0, 0);
  return c.toDataURL('image/jpeg', q || 0.72);
}
/* the closest zoom: a hook for concepts made elsewhere (atlasDeepZoom, the atlas:deepzoom event) */
function onDeepZoom(entering, view) {
  st.deep = entering; st.deepCalls++;
  try { if (typeof window.atlasDeepZoom === 'function') window.atlasDeepZoom(entering, { ...view }, window.atlasApi); } catch (e) { /* a broken hook never breaks the map */ }
  try { window.dispatchEvent(new CustomEvent('atlas:deepzoom', { detail: { entering, k: view.k, cx: view.cx, cy: view.cy } })); } catch (e) { /* old engines */ }
}
