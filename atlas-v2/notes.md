# Atlas, converged (atlas-v2)

Shelf: https://private-shelf.invalid/pages/canon-atlas-v2/ (title "Atlas, converged").
Built 3 Dec 2026 as a copy of `atlas/` (Cluster Atlas), which is untouched.

## Why

Peter converged on a design (board 22, `design/round-2/canvas/project/22-converged.dc.html`) and wants to judge the
open questions in a real build, not as sketches. Later the same day he asked for the look's parameters as a jig: "build
the new version of the frontend, and expose these parameters that we are tweaking as a jig, a debug panel, to play
with it". He picked five source colours for the dots and found every colour wash under the map ugly.

## What is built

- **The converged look.** Warm ground #E6E1D2, map panel #EEEAE0, white for labels, cards and controls, ink #1E1E2E
  with 1.5px borders and hard 3px offset shadows, no blur shadows. Schibsted Grotesk for everything, Spline Sans Mono
  for numbers only (Google Fonts; no Inter anywhere: the build fails if the page's code names it). Left rail with
  "2025 TO 2026", top bar "AI Discourse Atlas" with Method, Data, About and a Jig button, the title "What the field
  is saying" tagged as a placeholder, the lede, Region ↓, Source ↓, Phrase ↓, Reading marks, the find field with ⌘K.
  A crumb over the map ("All regions › region › cluster", works in view when zoomed).
- **Map.** Terrain: density contours of the works (15 levels, density quantiles 0.08 to 0.98, every fifth heavier,
  #D2C6AC and #A8946E), region outlines in ink, no region fills. Dots: five source colours (Latte deep) by default.
  Region names in white boxes, semibold, with a 4px source-mix strip (five Mocha segments by the region's works per
  source, ink outline) and the works count in mono; place names (each cell's distinctive phrase) regular and sized by
  works; cluster names semibold; work titles italic at the deepest zoom. Halos in the panel colour. atlas/'s
  placement rules hold: 0 overlaps, 0 crossed leaders, nothing on the box line or under the controls, every region
  named. Semantic zoom is unchanged (Regions, Clusters, Phrases, Titles).
- **Reading marks** found by code in build.py with render.py's rules: middle, densest knot, edge, bridge
  "human-ai team" (41 works: 21 in one region, 15 in another), gap. Board 22's symbols and direct labels; a hover says
  how each was found; a click on the knot or edge opens its cluster, on the bridge finds its works.
- **The jig** (docked right, open by default; ` key or the Jig button). Every control applies live; the address
  keeps the settings (`j=` holds what differs from the defaults); "copy settings" gives JSON; "reset"; four presets
  (Soft glow, Crisp dots, Wash, Ink + strips). Sections:
  - Dots: mode (five colours, ink, one source), the one source, radius, opacity, draw order (random, by source),
    palette (Latte deep, Mocha pastel).
  - Smoothing (glow): radius 0 to 60 px (0 = crisp dots), strength, colour by (blend of shares, who leads), per-source
    normalisation, minimum works (support), dots on top, palette.
  - Terrain: contours on/off, levels (3 to 30), heavier every N, line and heavy colours, line width, region line width.
  - Labels: region boxes, source strip, number of place names, smallest place-name size, the zoom at which cluster
    names replace regions, work titles.
  - Open questions: click opens (panel beside, page per place), reading marks (switch, first visit, tour), time
    (window, decay with half-life 3, 6 or 12 months, quarters), box finding (on, off).
- **Click opens.** Panel beside the map, or a page per region or cluster (its own view and address `pl=..&pg=1`, a
  locator map, a back link to the map at the same zoom). Both show the same content: the name and summary (tagged as a
  model's), source chips (Mocha) with counts, the source mix rows, top phrases by code, quarters when that switch is on,
  a cluster's over-time chart and phrase lines, and its works ranked.
- **Reading marks.** Switch: on, the checkbox hides them. First visit: shown once, remembered in localStorage (inside
  try/catch); "Forget my visit" resets it. Tour: five steps, one mark at a time, Back, Next, Done, Skip.
- **Time.** Window: atlas/'s brush, presets and Play. Decay: each work weighs 2^(−age / h), age in months before Nov
  2026, h = 3, 6 or 12; dot opacity follows the weight and every count in the panel, the box and the finding is
  weighted and tagged WEIGHTED; the timeline draws the weight curve. Quarters: a scrubber Q1 2025 to Q4 2026 (Q4 marked
  partial, Oct and Nov only), each cell with a bar per source against that source's own busiest quarter, so bursts
  show; the panel and the box get a grid of each source's share of its own quarter total (dash when the source had no
  items that quarter, grey under 20).
- **Box finding.** One to three sentences at the top of the box summary, filled from computed numbers by templates (no
  model): which source is over-represented and by how much against the map (pooled rule), the phrase that sets the box
  apart most (works here against elsewhere), whether its pooled share of the map rose or fell from 2025 to 2026, and a
  bridge phrase it shares with another region. "The numbers it came from" opens the table.

## How things are computed

- `atlas-v2/build.py` is atlas/'s build plus: each region's top phrases, works and works per source (`wlens`); the
  density grid for the terrain (320 x 320, Gaussian sigma 3 cells, quantised to 16 bits; the page runs marching
  squares at the jig's levels); the reading marks (render.py `reading_marks()` on this map's works); its own assembly
  (the shared system CSS and JS with Schibsted Grotesk and Spline Sans Mono). Guards: atlas/'s, plus the strip's counts
  sum to each region's works, the terrain grid is non-trivial, no Inter in the page's code. data.json 3.6 MB, page 3.84 MB.
- **Glow, in the browser.** Each source's drawn dots (in the window, or weighted by decay; only found ones when
  something is found) are binned on a grid of cells blur/5 px wide, blurred with three box passes (close to a Gaussian),
  divided by the source's total when per-source is on, faded where the leading source has fewer than "minimum works"
  times the peak one work leaves after the blur, paler where the place is thin (density against the 60th percentile
  of occupied cells, square root). Blend mixes the five colours by (share x support)^3; who leads takes the leading
  source's colour at clip((top share − 0.2) / 0.45). About 5 ms per redraw at radius 40; cached per view and setting.
- **Pooled rule** (pool_weight: arXiv and Hacker News at 1,500 works each, a preprint of a venue paper 0) wherever a
  share of the map is compared: the finding's over-representation and its 2025 to 2026 trend.
- Pure functions (between PURE START and PURE END), checked in node against an independent Python recomputation from
  corpus/: atlas/'s cases plus decay box stats (half-lives 6 and 3), the quarter grid for four clusters, and the box
  finding for six box-window cases.

## Checks (3 Dec 2026)

- `.venv/bin/python atlas-v2/build.py`: every guard passes.
- `.venv/bin/python atlas-v2/checks/recompute.py`: 8,947 values, 0 differences.
- Real browser (agent-browser, Chrome, 1280 x 900): 0 page errors, 0 console errors; no horizontal scroll with the
  jig open or closed; no "null", "undefined" or "NaN" in the text. `window.atlasSelfTest()`: 21 steps
  (`checks/selftest-browser.json`), covering every label level, the box drag, the finding on and off, pan and wheel,
  every jig control (each one must change the map's pixels), contour levels, the cluster threshold, titles, the four
  presets, copy settings, reset, the ` key, dots ink and five, the pills and the find list, panel and page (back keeps
  the zoom; the page's address reopens it), marks in all three modes and every tour step, window presets, brush, Play,
  decay at 6 and 12 months against the pure function, quarters against the pure function, the item card, the address
  round trip with every switch changed, keys, a busy window change.
- `presets-sheet.png`: the four presets side by side, from the map canvas (the browser guard's screenshot budget was
  spent, so the sheet is the canvas's own pixels).

## Decisions taken on my own

- Model names are on by default (board 22 shows them); the page says once that regions, clusters and their names are
  a model's, and the panel tags each name. atlas/'s "names by a model" switch is gone.
- atlas/'s shade (research against builders, change) is not on this page: Peter dropped washes. Its pure functions stay
  and are still checked.
- The map is square in meaning, so it takes most of a screen's height (560 px or more) rather than squashing to fit
  one screen with the title. With the jig open the panel moves under the map.
- Zoom buttons moved to the top right of the map: at the bottom right they covered the edge mark.
- Label placement: the five marks are placed first, then the 14 regions, then place names; a mark or region that
  finds no spot gets one more look up to 400 px away on a leader (every region and mark is named at rest).
- Random draw order runs in eight interleaved batches (a batch per colour per run), not dot by dot: true dot-level
  shuffling would need 16,057 separate fills.

## Not done or open

- The board's search state (⌘K with "terms around") is not built; a separate effort is redesigning search, so the find
  field is atlas/'s light-up picker, restyled.
- Zoom is unchanged (Peter: later).
- Never looked at on a phone (the guard blocks phone widths) or in a dark theme (the design is a light one).
- The glow is screen-space: its radius is in pixels, so zooming in shows finer structure. A map-unit radius would be
  another switch.
- The two-colour research and builders mode was dropped (Peter picked five colours).
- A region placed by the far fallback can hang on a long leader (at 1280 x 720 with the jig open, Society, social media,
  law and governance sits well away from its anchor). Fewer place names or a narrower region box would shorten it.
- The self-test takes about 13 s (it drives every control); run it with `atlasSelfTest().then(...)` rather than a
  blocking eval.
