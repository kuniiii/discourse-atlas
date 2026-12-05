# Atlas v4 (atlas-v4, 5 Dec 2026)

Shelf: https://private-shelf.invalid/pages/canon-atlas-v4/ (title "Atlas v4").
The rebuild of "Atlas, open map" (atlas-v3) on the spike's layered renderer (atlas-v4-spike). atlas-v3 is untouched.

## Why

Peter, 4 and 5 Dec 2026: "i'm not sure if we made a big fucking mess and should build from scratch to get rid of dead
code, poor architecture choices while iterating. i'm still not satisfied neither with the performance nor the
experience". The labels resizing with the zoom felt uncomfortable. He said yes to "spike-based v4" and chose label
sizing B (a gentle ramp, as map apps do).

## What it is

- **The same page as v3**, everything Peter settled: one focus (where and what), regions and clusters (named by a model,
  labelled so), spots (a word click opens its spot, "PHRASE near REGION", other spots as dashed rings with their top
  work), phrase replaces the place, titles in place as two-column callouts on paper plates, a clicked work's card
  beside its dot, the panel as a floating island, the lens, Esc closes the latest, the jig (` alone), the debug overlay
  (Cmd or Ctrl + Shift + D), the time strip with play, ⌘K find, the Jev compass (unchanged), Back and Forward, the
  address (v3's keys: a v3 link opens the same view), dim / outline / halo, Peter's jig defaults. The compare and the
  work card in the panel stay gone.
- **The renderer.** One WebGL2 canvas draws the ground (paper, fog and lean tint composed in the shader from their grids,
  sampled bicubic; contours from the density grid as hairlines of constant width), the dots (one buffer; the window,
  lens and focus classes are re-uploaded only when they change), every word, region name, reading mark, spot name,
  tag, title and compass name (sprites), the focus's dim (a stencil of its rings), outline (world-space lines), rings,
  leaders and pins. A pan or a zoom changes uniforms and sprite positions; nothing is rastered again. The lens and the
  debug overlay are on one 2D canvas over it; cards, panel, jig and strip are DOM. A hover on a dot moves a DOM ring and
  never draws the map; a word hovered draws one frame.
- **Label size, choice B.** A word's size = its base size (by its works, the spike's: v3's at zoom 2.25) x k^0.162, at
  most 1.4 (zoom 8 and in), set every frame from the zoom. Each word is rastered once per size step (1, 1.1, 1.2, 1.3,
  1.4 of its base) and drawn on whole device pixels from the nearest larger step, never more than 10% smaller than its
  raster, so it stays sharp; the size follows the zoom smoothly, the step only picks the raster (ruling). Placement is
  v3's per band with these sizes; each frame a screen test fades out a word that would overlap one placed before it.
  Region names keep one size and always show (ruling).
- **Sprites, two kinds.** Channel sprites (words, names, marks): red is the fill, green the halo, blue white; the shader
  colours the fill and paints the halo with the ground under each pixel, so a halo never needs a new raster when the
  palette, the window or the tint changes. Plain sprites (the tag, title plates): premultiplied colour. Pages are GPU
  textures of at most 2048 x 2048 (up to 6; full, they start over); each sprite is drawn on a small scratch canvas and
  copied into its page at once.
- **Devices.** The backing store is dpr up to 2 within a pixel budget of 8.3 million pixels (a 4K screen). A lost GPU
  context is restored (tested); leaving the page frees it (a software GPU otherwise held the next page's context up).
  Without WebGL2 the page says so. On a phone (width 700 or less): the jig closed, the panel a bottom sheet folded to a
  44 px handle with its tabs (ruling), touch pan, pinch, a tap pins a dot's card (never over its dot), the lens from its
  button or a long press, held where the finger is, its titles in one column on the side with room.
- **Data.** `atlas.v1.json` (`{"version": "atlas.v1", ...}`), fetched by the page: the contract the new data pipeline
  will write. `build.py --data` makes it with atlas-v3/build.py's own data code (imported, never edited; it reads
  corpus/, with the 388 stranded works fix_stranded.py moved); today it equals v3's data.json key for key.

## Modules (src/, bundled by build.py into one index.html, 367 kB; no npm)

| module | what it holds |
|---|---|
| model.js | the data model and every number (pure, no DOM; tested in node) |
| ui.js | DOM helpers: E, S, fmt, the tooltip |
| data.js | atlas.v1.json, the model, names, the words and their sizes, the grids, the dot order |
| state.js | the state in one place (st, J, FJ, TM), memo, what is dirty |
| view.js | the view, the canvas size, flights, the glide |
| geom.js | terrain, lean tint, the ground at a point, rings, pieces, the outline of a set of works |
| sprites.js | the sprite pages and every raster (word, name, mark, tag, title, compass name) |
| labels.js | placement per band, the per-frame label layout, fades, idle prefetch |
| render.js | WebGL2: shaders, buffers, the frame |
| focus.js | the focus model: keys, masks, counts, names, the shape, commit, spots, word clicks |
| scene.js | what the map draws over the words: treatment, focus dots, ink words, other spots, tag, titles, picked, hover |
| cards.js | item rows, hover cards, the pinned card, the hover ring, the legend, the wayfinding line |
| panel.js | the panel: tabs, the focus template, About |
| jev.js | the Jev compass |
| find.js | the bar: chips, lenses, ⌘K |
| time.js | the time strip, play, quarters, decay |
| jig.js | the jig |
| lens.js | the lens |
| input.js | pointer, touch, wheel, keys, the hit test |
| debug.js | trace, atlasWhy, invariants, the overlay |
| address.js | history and the address |
| selftest.js | atlasDo, atlasSelfTest, atlasStory and the other check hands |
| main.js | start |

## Checks

- `python3 atlas-v4/build.py` (and `--data`): bundles, checks every module's top-level names are unique, `node --check`,
  no Inter.
- `node atlas-v4/checks/selftest.mjs`: v3's self test ported (same steps where the behaviour is the same; pixels read
  from the GPU; titles stay through a zoom; the lens on the 2D overlay; new steps for label size B, size steps, a pan
  that rasters nothing, the canvas budget, a lost and restored GPU context). Box, headless Chrome, SwiftShader: **106 of
  106**.
- `node atlas-v4/checks/verify.mjs --run NAME`: v3's verify loop (21 states plus cases.json's 10) on v4. **31 states, 0
  warns.**
- `.venv/bin/python atlas-v4/checks/recompute.py`: v3's recompute on v4's model and atlas.v1.json. **1,438 checks, 0
  fails**; v2-only sections skipped (ruling).
- `node atlas-v4/checks/phone.mjs --cdp PORT`: 390 x 844, dpr 3, touch through Chrome's input pipeline. 12 of 12 on the
  box's Chrome.
- `node atlas-v4/checks/bench.mjs --cdp PORT`, `shots.mjs`, `sheet.py`: the Mac's speed, the pictures, the contact sheet.
