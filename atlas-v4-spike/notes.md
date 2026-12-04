# Atlas, renderer spike (atlas-v4-spike, 4 Dec 2026)

A speed spike for a possible rebuild of "Atlas, open map" (atlas-v3). Question: can a layered renderer make pan,
zoom and hover cost near nothing on Peter's Mac, with the same picture? Shelf: `:8443/pages/canon-atlas-v4-spike/`.

## What it is
- `build.py` reads `atlas-v3/data.json` and pulls v3's own code from `atlas-v3/src/page.html` at build time (the pure
  block plus 81 named declarations: word placement, sizes, tones, halos, palettes, dot sizes, lean tint, ownShape, the
  tag). Nothing in atlas-v3 is edited. `src/spike.js` is the new renderer, about 450 lines.
- Layer 1, WebGL2: paper, fog and lean tint baked once into one texture; contours drawn in the shader from the density
  grid (constant 0.6 px lines at any zoom); 16,057 dots as points; a region's dim by stencil, its outline as quads.
  Pan and zoom change one uniform.
- Layer 2, Canvas2D words: drawn when a gesture settles (120 ms after the last wheel, or on release). During a
  gesture the canvas is moved and scaled by a CSS transform. A pan past the 160 px margin redraws it at once (same
  sizes). `ex=lite` adds v3-style mid-zoom redraws without halos.
- Layer 3, DOM: hover ring and card, pinned ring and card.
- Address: v3's `z`, `w`, `pl`, `j`, plus `sv=s0,ox,oy` (take v3's exact view) and `ex=` experiments
  (nocont, noground, nodots, nomove, lite, nohalo, flathalo, qsize, alpha, desync).

## Measure
`LAPTOP_BROWSER_NAME=v4spike laptop-browser open about:blank`, then
`node atlas-v4-spike/checks/bench.mjs --cdp PORT --reps 3 --name final` and `python3 atlas-v4-spike/checks/sheet.py final`.
Results: `checks/perf/final/` (bench.json, and final.log). Pictures: `checks/v3-vs-spike.png`, `-detail.png`.

## Not done
Titles in place, the fly to a region, word fades between bands, hover on words and region names, spots, the panel,
jig, time strip, compass, search, self test. Focus dots sit under the words (v3 draws them over).

## Numbers (medians of 3 runs, ms per frame, M4 Pro, Chrome 158 headless, 1800 x 1038 at dpr 2)
| state | op | GPU-incl med v3 / spike | GPU-incl p95 v3 / spike | worst frame v3 / spike | GPU process per frame v3 / spike | main thread per frame v3 / spike | frame after the gesture v3 / spike |
|---|---|---|---|---|---|---|---|
| no focus | pan | 5.5 / 5.5 | 12.9 / 12.1 | 22.4 / 19.8 | 2.4 / 3.2 | 3.8 / 4 | 2.8 / 9.8 |
| no focus | zoom | 2.4 / 5.6 | 43 / 10.3 | 61.1 / 50.4 | 2.2 / 2.2 | 3.2 / 3 | 45 / 15.7 |
| no focus | hover | None / 1.9 | None / 4.3 | 0 / 8.2 | 0.3 / 1.4 | 0.8 / 2.1 | 0 / 0 |
| region open | pan | 8.6 / 6.5 | 13.9 / 12.2 | 22.4 / 26 | 3 / 3.7 | 5.2 / 4.5 | 5.6 / 10.9 |
| region open | zoom | 2.2 / 7 | 43.2 / 12.5 | 59 / 47.2 | 2.6 / 2.4 | 3.6 / 3.2 | 37 / 35.7 |
| region open | hover | None / 2 | None / 3.2 | 0 / 5.5 | 0.4 / 1.4 | 0.9 / 2.1 | 0 / 0 |

v3 here is the page as of 23:25, 4 Dec, which already has the hover layer (attempt 12 E): its hover draws no map frame.
