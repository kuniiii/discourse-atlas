# Atlas v4: how it came to be

The decisions behind the rebuild, for readers of the code. What the page is and how to build it: README.md.

v4 rebuilds "Atlas, open map" (atlas-v3, Canvas2D) on a WebGL2 renderer first tried in a spike (atlas-v4-spike).
atlas-v3 is left as it was.

## Why

By December 2026, v3 had grown through many quick rounds and carried dead code and choices made while iterating.
Neither its speed nor the feel of its labels was good enough: words that resized with every zoom step were
uncomfortable to read. v4 starts again from the spike's renderer and keeps everything v3 had settled, with one label
rule chosen from the options tried: sizing B, a gentle ramp with the zoom, as map apps use.

## What it is

- **The same page as v3**, everything v3 had settled: one focus (where and what), regions and clusters (named by a model,
  labelled so), spots (a word click opens its spot, "PHRASE near REGION", other spots as dashed rings with their top
  work), phrase replaces the place, titles in place as two-column callouts on paper plates, a clicked work's card
  beside its dot, the panel as a floating island, the lens, Esc closes the latest, the jig (` alone), the debug overlay
  (Cmd or Ctrl + Shift + D), the time strip with play, ⌘K find, the Jev compass (unchanged), Back and Forward, the
  address (v3's keys: a v3 link opens the same view), dim / outline / halo, the jig's defaults. The compare and the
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

## The launch review (5 Dec 2026)

A review before publishing fixed what strangers would meet first: a double click acted twice, the sprite atlas could
blank every label for a few frames, the data was cached for good, the About tab linked a private host, the fonts came
from Google, the self test shipped to every visitor. The branch v4-launch-fixes holds those fixes; README.md describes
the page as it is after them.
