# Atlas, open map (atlas-v3)

Shelf: https://private-shelf.invalid/pages/canon-atlas-v3/ (title "Atlas, open map").
Built 4 Dec 2026 as a copy of `atlas-v2/` (Atlas, converged), which is untouched for comparison.

## Why

Peter, 4 Dec, after using atlas-v2: State of Neuroscience's term map is "infinitely nicer than ours"; go with what they
did and layer in a bit more of our detail. Five source colours are "just too much however we blur them". atlas-v2 is
"a box in a box in a box"; the map is the main point; no width limit; Google Maps gestures by default, because content
under the map makes him scroll. What was below the map goes right, the jig goes left. Colour by academia against
industry. Cut the fiddly jig. No titles on the map. Hover on a dot shows the item.

The brief taken from State of Neuroscience: the page is the map (full bleed, fog for an edge); words are the marks
(size = works, grey value = weight); one colour means one thing, soft and mostly neutral; quiet terrain (grey density
cloud, hairline contours); very few controls, the interaction is hover; soft ink, no shadows on the map.

## What changed against v2, and why

- **Layout.** The map fills everything under a 48 px top bar (name, Method / Data / About, find with ⌘K, Jig). No rail,
  no frame, no max-width, no page scroll. The jig docks left (256 px), the panel docks right (372 px); each closes to a
  slim tab. The map fits the open area between them; opening or closing a side keeps the map's scale and the point
  in the middle. The title and lede are a quiet overlay top left that folds away on the first pan or zoom (Show brings
  it back). Two small legends top right (dot colour with work counts; word size with three sample sizes). Zoom
  buttons and a Box tool bottom right. Time is a compact strip at the bottom of the open area.
- **Panel (right).** Tabs Box, Place, Found, Compass, About. Box holds the box finding, summary, clusters more here,
  phrases and items (v2's code, unchanged). Place is v2's region or cluster panel. Found is v2's lit panel. About holds
  v2's foot (how it is made, what it cannot show, method and data) plus what is on the map and the keys. A pinned dot's
  card sits on top of any tab. Method / Data / About in the bar open the About tab at that section.
- **Navigation, Google Maps style, on by default.** Drag pans (with a short glide after a flick); the wheel and a
  trackpad pinch zoom around the pointer; double click zooms in (Shift: out); +, −, Fit; arrows, + and −, 0. Flights
  (buttons, keys, Zoom into it) ease over about 0.25 s in log zoom. Drawing is in requestAnimationFrame, one draw per
  frame; a full frame takes about 5 ms at 1280 x 800. Box: Shift-drag, or the Box button then drag. The Box/Pan toggle
  and v2's "hold Ctrl to zoom" are gone.
- **Hover on a dot shows the item** (the Cluster Atlas's tooltip): title, the source with its side's colour dot, venue
  or show, month, signal, its rank, a preprint note, the cluster code and name, "Click to pin". A 64 x 64 grid over the
  map finds the nearest dot: a dot right under the pointer (radius + 1 px) wins, then a word or region name, then the
  nearest dot within 8 px. Click pins it into the panel with its link.
- **The map after the brief.** Grey density fog (alpha rises with density and fades into the paper at the edge),
  24 hairline contours at low contrast, words as the main marks, region names as small uppercase tracked labels with no
  box (a jig switch brings v2's boxes back), dots small and quiet at the whole map that grow and darken as you zoom.
  No work titles at any zoom; v2's label levels (Regions, Clusters, Phrases, Titles) are gone.
- **Colour: two sides.** Research (venue papers and arXiv preprints, 8,316 dots) against industry and builders (talks,
  Hacker News, YC, podcasts, 7,741 dots). Six palettes in the jig. A lean tint, off by default. The five-source dot
  mode, the five-source glow and the source strip on region labels are gone from the map; source detail stays in the
  hover, the panel's rows, chips and charts.
- **Jig cut to 13 controls**: palette, lean tint, tint strength, dot size, grow on zoom, smoothing (none / soft /
  strong), fog, contours, contour lines, word density, region boxes, reading marks, time (window / decay / quarters).
  Address state, copy (JSON), link, reset and four presets stay: Open map (default), Lean, Dots, Ink.
- **Wayfinding.** Once zoomed in (zoom 1.8 or more), a quiet line above the time strip names the region and cluster
  at the middle of the open area (each opens on click) and the works in view.

## Dropped, and why

- Page per place: it needs its own layout and the panel already shows the same sections; not cheap. Dropped.
- The small maps ("The same map, many times") and the two cards under the map: nothing goes below the map now. The
  reading guide moved into About (when reading marks are on).
- Reading marks tour and first-visit modes: marks are one jig switch, off by default.
- v2's label placement with leaders, cluster-name level and work titles.
- The jig's colour pickers, line widths, glow radius and normalisation, draw order, place-name count and size,
  cluster threshold.
- Box finding on/off: the finding is always on.

## Two-side palettes (dataviz validator, light mode, surface #EEEAE0, the map ground)

`node validate_palette.js "R,B" --mode light --surface "#EEEAE0"` (research first, industry second):

| Palette | Research | Industry | Result |
|---|---|---|---|
| Iris and ember (default; close to State of Neuroscience's purple against orange) | #7C5CC4 | #D25A14 | all pass; CVD ΔE 25.8, normal ΔE 27.1, both ≥ 3:1 |
| Latte blue and peach | #1E66F5 | #E2580A | all pass; CVD ΔE 32.3, normal ΔE 39.5 |
| Latte mauve and peach | #8839EF | #E2580A | all pass; CVD ΔE 33.1, normal ΔE 35.8 |
| Latte blue and red | #1E66F5 | #D20F39 | all pass; CVD ΔE 29.8, normal ΔE 37.8 |
| Latte green and mauve | #2F8A1F | #8839EF | all pass; CVD ΔE 30.7 (tritan 12.7), normal ΔE 40.7 |
| Ink, no colour | #1E1E2E | #9C968A | fails lightness band and chroma floor by design (it is the no-colour option); CVD ΔE 43.0; #9C968A is 2.45:1 on the ground (warn) |

Latte peach #FE640B itself warns on contrast (2.48:1), so the peach is darkened to #E2580A; Catppuccin orange
#E0661A warned too (2.87:1), so the default's orange is #D25A14. Latte teal and Mocha pastels failed (chroma, lightness).

## How things are computed

- `atlas-v3/build.py` is atlas-v2's build plus **terms**: every phrase carried by 8 or more works (a paper and its
  preprint once, with both items' phrases) goes to the peak of its works' density (64 x 64 grid, Gaussian sigma 1.2
  cells), then to the mean of its works within 0.035 of that peak, counted again there. It is kept when 6 or more of its
  works sit within 0.035 and its share of the works there is 2.5 or more times its share of the map. Biggest first; a
  phrase whose word stems are all in (or contain all of) a stronger term within 0.07 is left out; at most 700 (1,019
  pass; 700 kept, 6 to 227 works there). Sizes on the page: 5.5 px to 18.5 px at the whole map, by the square root of
  works there, growing as zoom^0.4 (at most 14 px more); grey value from #ADA899 to #33354A by the same weight;
  weight 400, 500 or 600.
- **Word placement**, in the browser: greedy, biggest first, per zoom band (1, 1.5, 2.25, 3.4, 5, 7.6, 11.4, 17, 26,
  40). A band keeps every word of the band before (they cannot collide, because words grow slower than the map) and
  adds what now fits. Region names are placed first while they show (fading out between zoom 1.9 and 2.6), then
  reading marks, then words.
- **Fog and contours** from build.py's density grid (320 x 320, sigma 3 cells). Smoothing adds three box passes of 2
  (soft) or 5 (strong) cells. Fog alpha = 0.24 x min(1, density / 97th percentile)^0.7 in grey (112, 110, 104).
  Contours: marching squares at the jig's count, density quantiles 0.06 to 0.985, 0.6 px, 50% of #A89F8A. Map units,
  drawn with the canvas transform, so panning never rebuilds them.
- **Lean tint** (off by default): works in the window (or weighted by decay) on a 128 x 128 grid, research and industry
  apart with pooled weights, blurred (2, 4 or 7 cells by smoothing). log2 of research's share of all research against
  industry's share of all industry; neutral under 2 times, full at about 5.7 times; faded where under about five pooled
  works sit close; side colours mixed 50% toward the paper, at most 40% opaque times the strength, and faded with the
  works' density against its median so the tint has no edge of its own.
- Dots: radius = size x (1 + 1.7 t x grow), alpha = 0.34 + 0.58 t x grow, t = min(1, ln zoom / ln 12). Outside the
  window 0.12; under decay x (0.12 + 0.88 x weight); found works in #EA76CB, the rest ghost grey.
- Everything else (box stats, finding, quarters, decay, lit counts, charts) is v2's pure block, unchanged.

## Hooks left for other agents

- **Jev compass.** Slot: `#jev-compass-slot` (`data-hook="jev-compass"`), shown in the panel's Compass tab; empty, it
  says "not wired in yet". Hook: `jevCompassHook(text)` in `src/page.html` under the comment `==== JEV COMPASS HOOK ====`.
  The find field (⌘K) always ends its list with "Ask the Jev compass: <query>", which calls the hook. Contract:
  `window.JevCompass = { mount(slotEl, api), query(text, api) }`; mount runs once when it exists (at load, or on the
  window event `jevcompass:ready`). `api` is `window.atlasApi`: `lightWorks(ids, name)`, `clearLight()`, `setBox(B)`,
  `openPlace(kind, id)`, `pick(id)`, `flyToWorks(ids)`, `openTab(t)`, `indexOf`, `idOf`, `titleOf`, `urlOf`, `view()`,
  `slot()`, `asked()`, `data`, `model`. Ids may be item ids (`R792`) or indexes.
- **Closest zoom.** `onDeepZoom(entering, view)` under `==== CLOSEST-ZOOM HOOK ====`, called once each time the zoom
  passes `DEEP_K = 14` inwards and back out (max zoom 40). It calls `window.atlasDeepZoom(entering, view, atlasApi)`
  when set and fires the window event `atlas:deepzoom`. Not designed; concepts are made separately.

## Checks (4 Dec 2026)

- `.venv/bin/python atlas-v3/build.py`: every guard passes (index.html 3.82 MB).
- `.venv/bin/python atlas-v3/checks/recompute.py`: 8,947 values, 0 differences (the pure block is v2's).
- Real browser, agent-browser, Chrome at 1280 x 800 (sessions `v3-build`, then fresh `v3-build-b` and `v3-build-c`
  for a clean error count, since `errors --clear` did not clear the first session's log of early broken builds):
  0 page errors, 0 console messages. `window.atlasSelfTest()`: 34 of 34 steps pass in 2.7 s
  (`checks/v3-selftest.json`): no page scroll (jig open and closed), jig at x 0, panel at the right edge, the canvas
  fills the stage, bar ≤ 48 px; drag pans by exactly the drag; the wheel zooms with the map point under the cursor
  fixed (to 1e-9); hover on a dot shows its tooltip with title and "Click to pin"; a click pins it with an http link;
  Shift-drag draws a box whose count matches a count the long way; at zoom 40 only words, region names and marks are
  drawn, none of them a title; the closest-zoom hook fires in and out; each of the 12 jig settings changes the
  canvas pixels; decay, quarters and window modes; a word click finds its works; the compass hook opens its slot;
  `atlasApi.lightWorks` lights 2 works; the address round trip; a frame draws in about 5 ms.
- Real mouse (agent-browser `mouse move/down/up`): a 120 px drag moved the map by 120 px; moving onto a dot read
  from the page's own data (`atlasDot()`, H12701 at the whole map and A3959 at zoom 5) showed its tooltip; down and up
  pinned it with its link. `mouse wheel` in agent-browser fires at (0, 0) on the top bar, whatever the pointer, so
  the wheel was checked with a dispatched WheelEvent at a point (same handler) instead.
- Pictures: `checks/v3-default.png` (the default look), `checks/v3-zoom-hover.png` (zoom 5, lean tint on, a dot's
  tooltip), `checks/v3-sheet.png` (canvas pixels: the four presets, zoom 3.4 with another palette and the tint, zoom 14).
  Two early drafts are in `checks/drafts/`; v2's own sheet and self-test result in `checks/v2-copied/`.

## Known issues and open

- At the whole map about 76 words (plus the 14 region names) fit at 1280 x 800 with both sides open (State of Neuroscience shows hundreds,
  smaller). More show as you zoom. Word density in the jig only lowers the count; a smaller floor size or allowing
  slight overlap would raise it. Words are placed on all months; the window does not move them.
- Region names near the map's left edge are nudged into the open area at the whole map, so a name can sit a little
  off its anchor.
- The panel keeps v2's five source colours in its charts, chips and list dots (with their keys), so colour on the map
  and in the panel do not mean the same thing. A two-side panel would be a next step.
- The closest zoom is not designed (hook only). At zoom 14 and up a view holds only a few words.
- Not looked at on a phone (the guard blocks phone widths) or in dark mode.
- The intro folds itself on the first pan or zoom; it is my call (it covers the map's top left otherwise).

## The Jev compass, wired in, and the check of every ask (agent D, 4 Dec 2026)

### What was integrated

- **Files.** `build.py` copies `jev-compass/compass.js` and `compass.json` (4.7 MB) next to `index.html` and checks that
  every compass phrase is in the page's vocabulary (3,475 of 3,475) and every compass work is on the map (16,057).
  `build.py --page` assembles the page only (no data rebuild). The page imports `compass.js` with a dynamic import
  the first time the find field gets focus, so the map's own load is unchanged.
- **Find field (⌘K).** Typing gives the atlas's own rows at once, plus up to 6 typo-tolerant phrase rows from
  `compass.resolve` ("agent memroy" finds agent memory). On a 420 ms pause the compass opens for the best phrase, from
  the precompute only (free). A free sentence (not resolved with confidence, two words or more, or a named source)
  puts "Ask the Jev compass: ..., live" first, so Enter asks the Worker; the panel shows "Asking Jev about the whole
  sentence" until it answers. A phrase row opens the compass on that phrase. Regions, clusters and sources keep
  their old behaviour.
- **Map.** A pin (selection fill, ink ring) on the term with its name above it; the term's works light in
  #EA76CB; the strongest 12 same-topic phrases as filled ink dots and the strongest 18 around-it phrases as hollow
  dots, each where its works crowd (its term's place, else the peak of its works), with its name where there is
  room. Hover one: "Same topic as ..., as Jev reads it (0.85)", "Click to hop here". The view flies to the pin
  (zoom 1.8 to 6, wide enough for the near same-topic dots).
- **Panel, Compass tab.** Trail (each crumb steps back), the term, the source (precompute, or live with calls and
  cost, or "a cached answer", and the region Jev read), fixed chips for named sources, venues, shows and years,
  then Same topic and Around it as chips weighted by probability (opacity and the number), "Show all N",
  "N hidden as unrelated, show". Clicking a chip hops (pin moves, rings recompute, trail grows). Then the works
  carrying the term, grouped Research / Industry and builders (side colour dots, counts, ranked as the box lists),
  filtered by the fixed chips. A live reading lists the map's nearest works to its strongest phrases.
- **Failure.** A 429 or an unreachable Worker falls back to the nearest phrase from the precompute and says why
  (tested by replacing fetch in the page: "over its daily cap ... Showing the nearest phrase", and "Live reading
  unavailable (Failed to fetch) ...").
- **Any other find** (a word click, a region, the × in the field) closes the compass's pin and light.
- `window.JevCompass` (the old contract) is still honoured if something outside ever sets it.

### Fixed while checking

- The trail rendered "[object HTMLButtonElement]" (nested arrays); fixed.
- The panel's five source colours: now two families, research sources in shades of the research colour, the four
  industry sources in shades of the industry colour (CSS `color-mix` from `--side-r` and `--side-b`, so they follow
  the palette). Colour now means the same on the map and in the panel.
- The jig had 13 controls: the contours switch folded into contour lines (0 hides them). 12 now: palette, lean tint,
  tint strength, dot size, grow on zoom, smoothing, fog, contour lines, word density, region boxes, reading marks, time.
- The top inset depended on the intro, so the first gesture (which folds the intro) moved the map 7 px down and the
  first wheel zoom was not exactly around the cursor. The inset is now fixed at 44 px.

### Check table (agent-browser session `v3-verify` at 1280 x 800 on the box; screenshots on the Mac's headless Chrome
because the box's screenshot budget was spent)

| Ask | Result | How checked |
|---|---|---|
| Map full width, no page scroll | pass | canvas 0,48 1280 x 752; scrollWidth 1280, scrollHeight 800; nothing below the fold |
| Jig left | pass | jig rect x 0, width 256 |
| Panel right with all former below-map content | pass | panel x 908, width 372; tabs Box, Place, Found, Compass, About; Box holds the finding, clusters, phrases, items |
| Drag pans | pass | real mouse drag of 120 x 40 px moved the map 120.0 x 40.0 px |
| Wheel zooms around the cursor | pass (dispatched) | agent-browser's wheel fires at (0,0); a WheelEvent at a point keeps that map point fixed to 1e-9 (self test, fresh load) |
| Shift-drag draws a box | pass | self test (Shift pointer events, count matches the long way); real mouse with the Box tool drew a 865-work box |
| Hover on a dot shows the item | pass | real mouse onto T30: tooltip with title, side, show, date, rank, cluster, "Click to pin"; click pinned it with its link |
| No work titles on the map at any zoom | pass | fillText recorded at zoom 1 to 40 in 5 places: 283 texts, all terms or region names; the one equal to a title ("AI coding") is a term |
| Two-sided colour, several palettes, no five-colour mode | pass after fix | 6 palettes in the jig; the map uses two side colours; the panel now uses two families |
| Jig about 12 controls or fewer | pass after fix | 12 rows |
| Default is the quiet SoN-like look | pass, judgment open | fog, hairlines, grey words, uppercase region names, small two-side dots; dots are still visible at the whole map, where SoN shows none |
| Compass rings for "multiplayer agents" | pass | precompute: 34 same topic, 154 around it, 22 marked on the map, 7 works |
| Compass for the seed sentence | pass | live: "Asking Jev" shown, 250 candidates, 24 same topic, 207 around it, region "Agent products, browsers and sandboxes"; "multiplayer agents" is in the middle ring at place 172 of 207 |
| A hop works | pass | chip click and a click on a ring name on the map; trail steps back |
| A named source wins | pass | "what hacker news thinks of vibe coding": fixed chip Hacker News, 23 works, all HN |
| 0 console errors | pass | 0 errors, 0 console messages on the box and on the Mac |
| Shelf URL loads | pass | index.html, compass.js, compass.json all 200 from :8443/pages/canon-atlas-v3/ |
| Self test | 41 of 41 | `checks/v3-selftest.json` (7 new compass steps; the self test never calls the live Worker) |
| Recompute | 0 fails | `checks/recompute.py` |

Pictures: `checks/v3c-1-default.png` (before the panel colour fix), `v3c-2-compass-hover.png`, `v3c-3-seed-live.png`,
`v3c-4-default-two-sides.png`, and the sheet of all four, `v3c-sheet.png`.

### Still open

- The middle ring is large (154 to 207 phrases) and its weights bunch at 0.95 to 1.00, so its order says little:
  for the seed, "multiplayer agents" sits at 172 of 207, behind "Show all".
- Live works are the embedding's nearest to the strongest phrases (at most 24), not the works carrying a term.
- Industry sources in the panel's line charts are now shades of one hue; their keys name them, but four close lines
  are harder to tell apart.
- The overview still shows dots (quiet, two colours); the SoN brief has none at the overview.
- The pause preview flies the map while the reader is still typing; a reader who types slowly sees it move.

## Four fixes from Peter (agent v3-fix, 4 Dec 2026)

### What changed

1. **Compass middle ring ("around it") ordered by the map.** Jev's weights there bunch at 0.95 to 1.00, so the ring is
   now sorted by distance on the map from the term's place (`orderMiddle` in `src/page.html`; each phrase where the map
   marks it, `phrasePos`). Only phrases Jev already marks "around it" are in the ring (as before). The panel shows the
   20 nearest (`CMP_CAP = [12, 20]`) and the map's hollow dots are the same 20; "Show all N" is kept (its toggle now
   says "Show fewer"). For a live sentence the place is the pin, the strongest same-topic phrase's place.
   - Seed "interfaces for agentic development environments" (live, the Worker's cached answer, $0): "multiplayer agents"
     is in the middle ring at **141 of 207** (was 172 by weight), 0.19 map units from the pin at (0.16, 0.75) in the AI
     coding area; the 20th nearest is 0.055 away. Still not in the top 20.
   - "agent collaboration" (precompute): "multiplayer agents" is **not in the middle ring**; Jev puts it in the inner
     ring (same topic) at **14 of 64**, behind "Show all" (the inner ring shows 12, ordered by Jev's weight). On the map
     it sits 0.06 from the pin.
2. **No dots at the whole map.** Only fog, contours and words, as State of Neuroscience. Dots fade in between zoom 1.02
   and 1.6 (the + button's step, `DOT_IN`) and then grow and darken as before (the jig's "grow on zoom" still works).
   Found works and the pinned dot show at any zoom. A dot you cannot see does not answer hover.
3. **Typing in ⌘K never moves the map.** The 420 ms pause still fills the panel and the list and marks the term on the
   map (pin and lit works), but does not fly. The map flies on Enter, or on a click of a row or chip.
4. **More words as you zoom, darker ink, halos.**
   - `build.py` adds three finer levels of words after the 700 of level 0 (unchanged): the same rule at radius 0.018,
     0.009 and 0.0045 with 5, 3 and 2 works there, where a phrase may sit in several local peaks of its works, at most 6
     places per phrase and 0.12 apart (a broad phrase like "AI agents" passed at 23 places before the cap). 547, 488 and
     761 places; 2,496 in all (`term_levels` in data.json). A level joins the placement from zoom 2.25, 5 and 11.4.
   - Words grow as zoom^0.3, at most 9 px more (was zoom^0.4, 14 px), so a zoomed-in view has room.
   - A word that joins (or leaves) as the zoom passes a band fades over 320 ms (`FADE_MS`), so nothing pops.
   - Ink tones: #5A5446 (smallest) to #1E1E2E (largest), from pale #ADA899 to #33354A before. Region names #3B372F
     (was #5C5A66). The smallest tone is **4.71:1 on the darkest fog** (208, 204, 195) and 6.26:1 on the paper,
     computed in the self test from the page's own colours.
   - Every label (words, region names, marks, compass labels, the box count) has a 3 px halo (lineWidth 6) in the
     ground the page paints under it: paper plus fog (plus the lean tint when on), read from the same grids that paint
     them and laid along the word as a gradient. A first try copied the canvas as a pattern (exact) but cost 12 to 55 ms
     a frame on the box; sampling costs nothing measurable.

Labels in the open area (between jig and panel, 1280 x 800) per + step, before and after (`window.atlasLabelCounts()`):

| centre | zoom 1 | 1.6 | 2.56 | 4.1 | 6.55 | 10.5 | 16.8 | 26.8 |
|---|---|---|---|---|---|---|---|---|
| middle (0.5, 0.5), before | 76 | 87 | 55 | 30 | 10 | 4 | 1 | 0 |
| middle, after | 74 | 86 | 80 | 49 | 26 | 10 | 3 | 2 |
| densest word, before | 76 | 32 | 20 | 11 | 9 | 9 | 9 | 13 |
| densest word, after | 74 | 32 | 24 | 14 | 19 | 25 | 26 | 34 |
| starting box, before | 76 | 46 | 27 | 12 | 4 | 4 | 3 | 5 |
| starting box, after | 74 | 45 | 35 | 16 | 11 | 10 | 13 | 24 |
| human-AI teams (0.4, 0.62), before | 76 | 77 | 54 | 24 | 12 | 8 | 3 | 3 |
| human-AI teams, after | 74 | 76 | 75 | 40 | 18 | 12 | 9 | 4 |

Words placed on the whole map per band: 74, 118, 228, 325, 497, 600, 978, 1,162, 1,374, 1,562 (rising at every band).

### Checks

- `build.py` (full, under systemd-run): every guard passes, index.html 3.93 MB. `recompute.py`: 8,947 values, 0 fails.
- Self test 56 of 56 in a fresh Chrome at 1280 x 800 (`checks/v3-selftest.json`). New steps: middle ring ordered by map
  distance; hollow dots are the panel's 20; typing pauses without moving the map, Enter flies; no dots at the whole
  map; hidden dots do not answer hover; dots fade in over the first step and grow; found works and the pin show at the
  whole map; more words placed at every band; a zoomed-in view stays labelled (25, 36 and 33 words in view at zoom 5,
  11.4 and 26 around the densest word); words fade in; the smallest ink is 4.5:1 or more on the darkest ground; the
  halo colour matches the canvas pixels of the ground (90th percentile difference under 1 of 255). The pixel checks
  now run with fades off, and the dot size and palette checks at zoom 4 (no dots at the whole map).
- 0 page errors, 0 console messages after typing in ⌘K, Enter, wheel zooms in and out. The shelf URL serves the new
  index.html byte for byte; compass.js and compass.json 200.
- Pictures (canvas reads, no screenshot budget used): `checks/v3d-1-whole-map.jpg`, `v3d-2-zoom-3.4.jpg`,
  `v3d-3-zoom-10.5.jpg`.
- Note for the next agent: the box's chromekeeper kills a page that grows past 800 MB; the self test peaks about
  400 MB, so two runs or several reloads in one tab can get the page killed (CDP then times out). Start a fresh browser
  (`agent-browser close`) before each self-test run, and run it in the background and poll `window.atlasSelfTestSteps`.
- Check helpers on the page: `atlasLabelCounts(centres)`, `atlasViewAt(k, x, y)`; `atlasState().compass.middleD`.

### Still open

- "multiplayer agents" is still far down for the seed (141 of 207): it sits at (0.32, 0.64) on the map,
  0.19 from the pin in the AI coding area. For "agent collaboration" it is same topic at 14 of 64, behind "Show all";
  ordering the inner ring by the map too (or showing 16) would bring it up. Not done, as it was not asked.
- Sparse places stay sparse when zoomed in (middle of the map: 3 words at zoom 16.8): few works there share a phrase.
  Some clumps, often industry ones, have no word at any zoom.
- At the whole map halos show as light patches where contours are dense, as asked (they cut the contours).
- A Fit from deep zoom fades many words out over 320 ms, so they overlap briefly while fading.
- Draws at mid zoom take 5 to 17 ms on the box (software rendering), up from about 5 ms: more words and gradients.

## One focus, not four (agent v3-focus, 4 Dec 2026)

Peter on atlas-v3: a box, a clicked place and pink search hits all showed at once and nothing said which one was in
focus; "it should be just one"; Box / Place / Found needed a full cleanup. Built board 41's model (design/round-2/canvas
boards 36 to 41), with each open choice as a live jig switch, because of board 41's "choices that are yours": "that
would make sense for the jig. I need to see how they feel."

### The model (board 41's rules), as built

1. **One focus = a where plus an optional what.** Where: the whole map, a region, a cluster, a box, or (with the work
   switch) a work and its 40 nearest works. What: a phrase, a compass term, a current, or a set handed over (a live
   compass reading, `atlasApi.lightWorks`). State: `st.focus = { where, what }`; key `whereKey|whatKey` (`r0|q12`).
2. **Same kind replaces, the other kind combines.** A box replaces a region; a phrase replaces a phrase (a compass hop
   too); a where and a what AND together. The ⌘K bar shows the focus as at most two chips that read as one sentence
   (IN Design, creativity and generative images × SAYS designers ×); Backspace in the empty field takes the last chip.
3. **Lenses** (time, side, source) are chips at the right of the bar, each a small menu with × when set. They filter
   the map (dots outside fade to 12 to 16%) and every count, never the focus or the trail. The time strip stays; its
   chip says what the strip says. A source picked in ⌘K sets the source lens.
4. **One focus treatment, one tag.** No starting box (the page opens on the whole map), no pink found layer, no yellow
   region box, no box wash. The focus's works are drawn on top in the two side colours, emphasised, at any zoom; the
   what's own word is redrawn in ink, underlined. The tag is a white label with the sentence and the count.
5. **One panel template** (tabs Focus, Compass, About): the trail with Back and Forward, how it was made (the kicker),
   the sentence, the count, the sides bar with a tick for the whole map in the same window, the finding (by code:
   elsewhere, the window, the lean by board 41's 5-point rule, the box finding for a plain box), buttons (Whole map,
   Whole box / All of the place, Only in, Pin as A, Zoom into it), the compass rings when the what came from the
   compass, phrases that set it apart, and the works ranked within their own group. The Compass tab keeps the trail,
   all rings, the hidden ones and the method. About unchanged. A clicked work's card sits over the focus.
6. **Back and Forward** walk every change of where or what: the ‹ › buttons by the bar and in the panel, [ and ], and
   the browser's own Back (each step is a `history.pushState`; the view of a step comes back with it). A typing pause
   is one step, replaced while typing. The address keeps the focus: `pl` (region or cluster by code), `b` (a box),
   `nb` (a work's neighbourhood by id), `l` (`p:<phrase key>` or `k:<current>`), `cq=1` (opened in the compass), the
   lenses `sd` and `src`, a pinned compare `A=<where>~<what>`.

### The jig's "Focus (to feel)" switches (defaults first; address keys in brackets, only when not the default)

| Switch | Values | What it does |
|---|---|---|
| Phrase while a place is open (`fp`) | narrow / replace / ask | narrow: the phrase in this place. replace: the phrase on the whole map, "Only in <place> (n)" offered. ask: an inline question the first time ("In <place> (273)" / "Whole map (535)"), kept in sessionStorage for the session; the jig shows the answer and "Forget the answer" |
| Clicking a work (`fw`) | card / focus | card: a card over the focus; Esc or × returns; the focus stays. focus: the work and its 40 nearest works on the map become the where (`NEIGH_K = 40`; drawn as a circle through the farthest, the work ringed) |
| How the map draws the focus (`fd`) | dim / outline / halo | dim: the paper over the rest at 80% (and over the where at 55% when a what narrows it), one ink outline 1.6 px at 90%. outline: one 2.2 px outline, the what's dots ringed. halo: a soft white glow on the edge, the inside lifted 20%, a soft light behind the what's dots, the rest untouched. For a box the outline is the box, for a region or cluster its shape, for a what alone the dots |
| Compare (`fc`) | later / now | now: "Pin as A" in the panel; each new focus is B; the panel shows A and B side by side (count, research share, four phrases) with their overlap; the map draws A dashed on top of B's treatment |

Example: `.../canon-atlas-v3/#pl=r1&l=p%3Adesigner&fd=halo&fp=ask&fc=now`. The jig's sections fold (DOTS, GROUND,
LABELS folded at first; remembered per browser). Reset also resets the focus switches; presets leave them.

### The story of board 41 in the real page, under every switch setting

`window.atlasStory()` walks it through the page's own handlers: the region by its name on the map, "designers" by its
⌘K row (it opens the compass), the board's 0.10 box `[0.545, 0.68, 0.645, 0.78]` by `setBox`, Back, Forward, Back, then
the Last 6 mo window. Also walked with a real mouse and keyboard (agent-browser: a click on the region's name, typing
"designers", Enter, the ‹ button, ], the panel's Back, the time chip's menu).

| Step | Board (data_v10.json) | narrow (default) | replace | ask once | outline | halo | work: focus | compare now |
|---|---|---|---|---|---|---|---|---|
| Whole map | 16,057 | 16,057 | 16,057 | 16,057 | 16,057 | 16,057 | 16,057 | 16,057 |
| The region | 1,350 | 1,350 | 1,350 | 1,350 | 1,350 | 1,350 | 1,350 | 1,350 |
| "designers" | 273 in the region (535 on the map) | 273 | 535, then Only in: 273 | 273 and the question; "Whole map": 535; Only in: 273 | 273 | 273 | 273 | 273 |
| The box | 322; 167 with designers | 167 (box alone 322) | 167 (322) | 167 (322) | 167 (322) | 167 (322) | 167 (322) | 167 (322) |
| Back / Forward | 273 / 167 | 273 / 167 | 273 / 167 | 273 / 167 | 273 / 167 | 273 / 167 | 273 / 167 | 273 / 167 |
| Jun to Nov 2026 | 463, 155, 89 | 463, 155, 89 | same | same | same | same | same | same |

Every count is the same as the boards. Also the same: the region's sides (850 research), "designers" in the region
(175 research, 64% against 52%), the box (145 research) and the box with designers (93), Jun to Nov 2026 (60
research, 67% against 45%), "262 more say designers elsewhere (XR, sensing… 45, Robots, vehicles… 33, AI at work… 29)",
and the phrases that set "designers in the region" apart (product designer 21, professional designers 17, ideation
28, design tools 21, design teams 13, UX designers 11). Compare with the replace switch (board 39's story): A the region
1,350, B "designers" 535, they share 273; with Jun to Nov 2026, 463, 155, sharing 89 (board: 89). `checks/focus-story.mjs`
checks the same 32 numbers in node with the page's own pure block (all the same).

Differences, with their reason:
- The region alone lists "designers" first among its phrases (273); board 41 shows creativity, generative AI, image
  generation, artists, design systems, creativity support, because render_v10.py left "designers" out for the region
  too. The page leaves a phrase out only when it is the focus's own what. With designers left out, the list is the
  board's exactly (node check).
- The works lists rank within each work's own group (the page's rule since v2); render_v10.py ranked by percentile
  within the lens, so the first three titles can differ. Counts are unaffected.
- Region names in the "elsewhere" sentence are clipped by code to 17 characters; the boards used hand-made short names.

### What went

The Box, Place and Found tabs and their renderers; the starting box (and "Bring back the starting box"); the pink
found colour (#EA76CB on the map) and the dimming of other words; the yellow box on an open region's name; the box
wash; the legend's found line (the legend has one line per lens instead); v2's charts in the panel (share over time,
phrase sparklines, the box's own timeline, the quarter grid, clusters more here). The box finding's sentences stay in
the finding for a plain box.

### Checks (4 Dec 2026)

- `build.py --page`: index.html 3.98 MB, every guard. `recompute.py`: 8,947 values, 0 fails (the pure block only
  gained functions: whereItems, focusWorks, lensWorks, focusCount, nearestWorks). `checks/focus-story.mjs`: 32 of 32
  the same as data_v10.json.
- Self test **80 of 80** in a fresh Chrome at 1280 x 800 (`checks/v3-selftest.json`, 14 s). Old steps kept or moved
  onto the model; new: opens on the whole map with no starting box; tabs Focus, Compass, About; the bar fits with its
  lens chips; a card over the focus and Esc back to it; a work as the focus (41 works); Shift-drag draws a where with
  the drag preview as the only treatment; the story under narrow, replace and ask (counts above); each of dim,
  outline and halo draws one treatment and one tag, with 0 pink pixels and 0 yellow-box pixels, and the three differ;
  a what alone draws its dots as the focus; compare later has no Pin as A, now pins A and shows A, B and the overlap
  (273); lenses (850 research of 1,350, CHI only) never change the focus or the trail; Back and Forward by the button,
  the ] key and the browser's Back; compass hop is one step and Back brings its rings back; the typing preview is one
  step; at most one focus treatment drawn at any time (`st.treatMax`); a frame in 1.8 ms with a focus.
- 0 page errors, 0 console messages at 1280 x 800 after the self test and after the real-input walk. The shelf URL
  serves the new index.html byte for byte.
- Pictures (canvas reads, no screenshot budget): `checks/v3f-sheet.jpg` and `checks/focus/v3f-1` to `v3f-8` (whole
  map, region dim, designers in the region dim, outline, halo, the box, compare A and B, a work as the focus).
- Check helpers on the page: `atlasStory()`, `atlasDrawn()`, `atlasApi.focus()`, `atlasApi.setFocus(key)`,
  `atlasState()` (focus, title, n, switches, lenses, treat, hist).

### Open

- The panel itself has not been looked at as a picture (no screenshot budget); it was checked by DOM text and layout
  numbers only. The bar fits at 1280 with the longest lens labels (a 157 px where chip, an 80 px field).
- After a reload, Back still works through the browser's history, but the ‹ › buttons start disabled (the in-page trail
  is not rebuilt from the browser's entries).
- Hovering a region name or word does not preview its outline (board 40's "Hover" note); not asked for.
- With the halo, a what's dots get a soft light each; at a dense spot the lights merge into one patch.
- Compare's A is not part of Back and Forward (pinning is not a focus change).

## Debugging (agent H, 4 Dec 2026)

Peter, on "visualizations" in Society, social media, law and governance (22 works): "i don't understand what shows up
for what reason now, it makes no sense compared to what you write." The page now says why everything is drawn, checks
itself after every change, and a loop walks 21 states in a real Chrome.

### The trace

`window.atlasTrace` is always on: a ring buffer of the last 500 entries `{ t, kind, what, why, data }` (t in ms since
load). Kinds:

- `input`: a click (with what the hit test found), a key on the map, a wheel's end, a hover target change, a pick in
  the find field (⌘K), the end of a pan or a box drag.
- `state`: the focus (old key to new key, and how it was made), a lens, the time window, a zoom band passed, a jig
  control, a focus switch, the debug overlay.
- `draw`: a frame whose scene differs from the last one: zoom band, words, region names, marks, compass marks, the
  focus key, treatment, shape and tag text, the underlined word, the hover target. Panning inside a band adds nothing.
- `panel`: each panel render, with its title and count line.
- `warn`: an invariant that failed (once per focus and detail).

Read it: `atlasTrace.text(40)` (one line each), `atlasTrace.entries()`, `atlasTrace.cost()` (the per-frame part, mean
and max), `atlasTrace.inv()` (runs and warns by rule). `atlasWhy()` returns the scene now as a list: every layer, its
count and the rule that put it there (fog, contours, dots, words, region names, the focus, the treatment, the outline
and each of its pieces with the works it holds, the tag and which piece it sits on, the focus dots drawn against
counted, the what's word inside or outside the outline, compass marks, the hover card, a pinned card). `atlasInv()`
runs the invariants now.

Cost: `atlasTraceBench()` runs the per-frame part 1,000 times: 2 to 4 microseconds a frame, 4 to 6 when the scene
changes (the budget was 200). Over the self test's 1,517 frames the mean was 5 microseconds.

### The invariants (after every state change and when the view settles; a failure is looked at again 300 ms later,
since the panel renders late after a window change)

1. The tag sits on the piece of the focus that holds most of its counted works, and inside the open area.
2. Every focus work drawn strong is counted, and every counted work in view is drawn strong (n/a under decay).
3. At least 80% of the counted works sit inside the drawn outline.
4. The what's word, where it is drawn as the focus's (ink, underlined), sits inside the outline (or, for a phrase
   alone, among 3 of its works).
5. Nothing is left from an earlier focus: the tag's focus key, compass marks only for a compass what, an underlined
   word only of the current phrase, at most one treatment.
6. A hover card never covers the focus tag.
7. The panel's count = the tag's count = the focus's count; the bar has one chip for the where and one for the what.

They run only against a frame drawn after the last state change, so a frame not yet drawn is never judged.

### The overlay

`?debug=1` in the address (before or after the #), or `d` with the jig open. On the map: each outline piece boxed and
labelled ("outline piece 1 of 2: 18 of 22 works"), the tag ("tag: on piece 1 (most works)"), the what's word
("what word: inside outline"), the hover card, and a block bottom left (zoom, band, words placed, dots, invariants,
trace cost). A log panel bottom left of the map shows failing invariants and the last 14 trace lines. Off by default;
when off, draw() does not call it.

### The loop

    node atlas-v3/checks/verify.mjs [--run NAME] [--only 01,05]

It opens a fresh agent-browser session (`h-verify`, 1280 x 800), walks 21 states through the page's own handlers
(`window.atlasDo`: real pointer events for clicks and hovers, the find field for phrases): Peter's URL, a hover on
"Inference, open models…", a hover just above the tag, Zoom into it; board 41's story (whole map, a click on the region
name "Design, creativity and generative images", "designers" from ⌘K, the box, Back, Jun to Nov 2026); cluster 3a;
the compass on "designers" and a hop; "visualizations" alone; outline, halo, a work as the focus, replace, compare; a
large region (12) and a small cluster (9c). Each state goes to `checks/runs/<run>/<label>/`: `trace.json`, `why.txt`,
`inv.json`, `state.json` (with the debug log and the trace bench), `map.jpg` and `map-debug.jpg` (canvas reads, no
screenshot budget). It prints a one-screen table and writes `summary.txt`; exit 1 on any warn. About 25 s.

Before (`checks/runs/before`, 20 states): 22 warns. Peter's state: the tag on piece 2 of 3 (that piece holds 2 of 22),
13 of 22 inside the outline (59%), "visualizations" underlined at its whole-map spot outside the region. The same in
outline and halo. Designers in the region, the box, Back and Jun to Nov: a second "designers" underlined outside. Cluster
3a with designers: the tag on the wrong piece. Region 12: tag on piece 8 of 9. Cluster 9c: 69% inside.
After (`checks/runs/after`, 21 states): 0 warns. Contact sheet: `checks/runs/sheet-before-after.jpg` (Peter's state
before and after, zoomed, the phrase alone, halo, a small cluster; all with the overlay).

### What was fixed, and why

- **The outline is where the works are** (ruling, 4 Dec): a region or cluster, alone or narrowed by a what, is now a
  density contour of its counted works (`ownShape`: a 168 x 168 grid, three box blurs about a Gaussian of sigma
  0.03 x (n / 200)^-0.2 map units, clamped to 0.025 to 0.05, the contour at the density the 90th percentile work sits
  at, so about nine in ten fall inside). Why: a model's clusters do not sit in one blob. Measured over 77 places and 83
  phrase-in-place focuses: the region's ground (the cells its clusters own) held under 80% for 20 of 77 places and 5
  of 83 narrowed focuses (Peter's: 59%); the own contour holds 90% in all 160, with 1.2 to 1.3 pieces on average, at
  most 3. A box is still the box and a work's neighbourhood its circle (exact). A phrase alone is still its dots, no
  outline; its unstroked contour only places the tag. Cost: 5 to 20 ms once per focus and window (memoised).
  `focusGeom(f)` holds the rule; switching back to ground pieces is one branch there.
- **The tag goes on the piece that holds most of the counted works**, centred above it. Before, it went above the top
  left corner of the bounding box of all pieces, which landed on another piece than the one with most works in about 50 of 160 focuses (node check, taking the piece
  with the topmost point).
- **The what's word is the focus's only inside the focus.** A phrase can be placed in several spots; before, every
  placed instance was drawn in ink and underlined, including its whole-map crowd far from the region. Now an instance
  outside the outline is drawn as an ordinary word (under the dim).
- **A hover card moves off the focus tag** (below it, to the pointer's other side, or above it).
- Kept as is: the "named by a model" tag under the bar and the compass marks (both part of the UX review).

### Still open

- Zoom into it flies to the where's own frame, not to the focus's outline: for "visualizations" in Society it stops
  at zoom 1.4 with the whole region in view.
- The outline follows the counted works, so it changes shape when the time window moves (Play redraws it per step).
- A focus's works outside the outline (about one in ten) are drawn and counted but not marked as such.
- The box's Chrome killed the page twice (out of memory in its scope) after many reloads in one session; the loop
  opens a fresh session each run, and the self test passes in a fresh one (88 of 88).


## Performance (agent P, 4 Dec 2026)

Peter: "the frontend is sluggish like hell now, especially compared to previous versions" (v2). Measured, found,
fixed one step at a time; every attempt, kept or not, is in `checks/perf/log.md`, old code in `checks/perf/attempts/`.

### How to measure
- `node atlas-v3/checks/perf.mjs [--runs 3] [--only v2,v3b,v3,v3fb,v3f] [--prof] [--name NAME]` (from the project
  root, about 20 s a target and run). A fresh headless Chrome at 1280 x 800 (agent-browser session `p-perf`), a fresh
  tab per run, the same input through Chrome's own input pipeline for every page: load, pan (60 frames of drag), zoom
  (24 wheel steps in and 24 out around one point), the same zoom again, focus (a click on the region name nearest the
  middle), type (after a 4 s pause, Cmd-K and "designers" key by key), hover (90 moves over the dots). Per phase, from
  a Chrome trace: main-thread work per frame (all frames, and the frames that drew), frame interval, longest task,
  frames over 16.7 ms, dropped frames, JS heap, and the GPU process's work. `--prof` adds a V8 profile per phase (self
  time by function, and what the longest stretches are made of). Results: `checks/perf/NAME/` (`summary.txt`).
  Targets: `v2` (Peter's v2 link), `v3` (whole map), `v3f` (Peter's focus state), `v3b` / `v3fb` (the page before this
  work, built into `checks/perf/v3-before/`).
- `--cdp 9340 --dpr 2` runs it on Peter's Mac instead (start `laptop-browser open about:blank` first; the port is in
  `~/.local/state/laptop-browser.json`): Chrome 158 on the M4 Pro with a GPU canvas, closest to what Peter sees. The
  box has no GPU for Chrome, so there every drawing call is paid on the main thread.
- `--exp CODE` runs code in the page before its own (an experiment: `CanvasRenderingContext2D.prototype.strokeText =
  function () {}` turns the halos off).
- `node atlas-v3/checks/perf-ops.mjs [--hash H]`: one frame's canvas time by drawing call, at 7 zooms.
- `node atlas-v3/checks/perf-look.mjs --compare base`: the canvas at 6 fixed views against the pictures saved before
  the work (`checks/perf/look/base/`), pixel by pixel, with diff pictures.
- `node atlas-v3/checks/perf-gate.mjs`: self test, `recompute.py`, the verify loop and the look compare in one go.

### What was slow
- Zoom, on the Mac: every word changes font size on every wheel step (`TSIZE * k^0.3`), and a word with a halo is a
  stroked word, drawn from glyph outlines that Chrome makes again for each new size: 9 of the 16 ms of a zoom frame.
- Zoom, pan and hover, on a CPU-drawn canvas: a bicubic upscale of the fog grid (12 ms), thousands of dots as circles
  (10 ms), 24 contour paths (5 ms), all drawn again on every frame, even when only the hover changed.
- The crumb under the bar counted every work and rebuilt its buttons on every frame from zoom 1.8.
- The first Cmd-K loaded and indexed the compass (4.7 MB) inside the keystroke.

### What changed (all in `src/page.html`)
- `termPx`, `zoomMotion`: while the zoom moves, words are drawn at half-pixel sizes (so the glyphs are reused); 160 ms
  after it stops one frame draws the exact sizes. The map at rest is unchanged.
- `terrain()`: the fog is also drawn once at 4 times its grid (bicubic), 300 ms after load; frames draw that one
  bilinear (at most 2 levels of 255 differ).
- `paintBase`, `paintGround`, `baseDots`, `baseSoon`, `baseBuild`: paper, fog, contours and the dots that are not the
  focus's are drawn, when the page is idle and the map at rest, into a canvas 200 px larger than the view; a pan or a
  hover frame copies it (shifted by whole device pixels) and draws only the words, the focus and the hover on top.
  The key (`baseKey`) is everything those layers depend on. `window.atlasNoBaseCache = true` turns it off.
- Dots are bucketed by number, not by a string per dot.
- `crumbSoon`: the crumb at most every 100 ms.
- After 3 s without input, in idle time, the compass and the lowercased titles are made ahead of the first Cmd-K.

### Before and after (medians of 3 runs; draw med / p95 in ms of main-thread work in the frames that drew)

| phase | box v2 | box v3 before | box v3 after | Mac v2 | Mac v3 before | Mac v3 after |
|---|---|---|---|---|---|---|
| load: first paint / interactive | 154 / 891 | 142 / 533 | 140 / 512 | 357 / 512 | 418 / 543 | 348 / 459 |
| pan | 48.0 / 51.8 | 13.1 / 15.3 | 3.9 / 5.1 | 3.9 / 5.4 | 1.4 / 3.4 | 3.2 / 4.7 |
| zoom | 35.5 / 63.6 | 56.6 / 76.1 | 28.3 / 52.9 | 11.3 / 20.4 | 15.3 / 25.7 | 8.1 / 13.2 |
| zoom again | 28.7 / 56.7 | 40.2 / 72.7 | 23.9 / 53.3 | 10.4 / 18.2 | 13.6 / 23.2 | 6.7 / 11.6 |
| focus (the fly) | no fly | 34.5 / 112.5 | 30.4 / 70.6 | no fly | 10.9 / 23.1 | 6.6 / 17.1 |
| focus, longest task | 67.9 | 137.3 | 81.7 | 18.4 | 26.1 | 22.5 |
| hover | 19.8 / 34.5 | 23.5 / 25.7 | 4.6 / 6.0 | 5.9 / 13.1 | 3.0 / 5.2 | 3.2 / 6.4 |
| type, longest task | 51.7 | 83.4 | 38.2 | 19.5 | 53.2 | 23.4 |

Box: i7-10700T, Chrome 156 headless, dpr 1, CPU canvas. Mac: M4 Pro, Chrome 158 headless, dpr 2, GPU canvas.
Read the numbers as relative. Checks after the work: self test 88 of 88, `recompute.py` 0 fails, verify loop 21
states 0 warns, look: at most 16 of 963,000 pixels differ by more than 8 levels at the 6 views, no page errors.

### Still slow
- Zoom on a CPU-drawn canvas: 24 to 28 ms a frame (v2 29 to 36). The rest is drawing that changes with every step
  (dots, contours, words, fog); cheaper means a different picture while moving. On the Mac: 8.1 / 13.2.
- The fly to a focus is a zoom (box 30 ms frames, Mac 6.6).
- Mac pan: main thread 1.4 -> 3.2 ms (the copy), GPU work halved. Both far under a frame.
- The verify loop's Chrome grows to about 940 MB over its reloads (before and after), near the box's 800 MB cap.

## Clicking a word: two models to feel (5 Dec 2026, board 44)

Peter clicked "chain of thought" with 12b open and got 1 work, while the 9 works under the word sat in 12a. A click on
a word used to keep the open place and add the phrase everywhere (place AND phrase). That crossing is gone for word
clicks. The jig's "Focus (to feel)" has a new first row, "Clicking a word", kept in the address as `wc`:

- **opens its spot** (`wc=spot`, model A). The works that say the phrase within the word's own radius of the word
  (the tooltip's "N of its M works sit here": `term_levels[level][0]`, the same rule build.py counts with; 2,496 of
  2,496 words match the tooltip's count, the self test allows 1%). It replaces the focus. A new where, `{ k: 's', j }`,
  key `s<j>`, address `pl=s<j>` (j is the word mark's index in `data.json` terms). The outline is the circle of the
  radius, exact like the box; the tag sits on top of it (the word itself is where its works crowd: a first try with the tag
  on the word covered some of transparency's 6 dots). The word stays in ink. The panel: "chain of thought, here: 9 works", the phrase in all
  ("360 works say it in all; 46 of them sit under one of its 6 words"), "Also in 5 other spots" as chips, a button for
  every work that says it. The other spots are dashed rings on the map with the word and its count; a click hops.
  The camera zooms in only when the spot is small on screen (never out). A second click on the same word closes it.
- **opens the place** (`wc=place`, model C, the default). Words are street names: hover still explains them, a click
  opens the cluster whose ground holds the word (off the ground: the cluster of most works under the word). No phrase.

Default: place (a ruling, logged 5 Dec 2026). Cmd-K still sets a phrase as before (the "Phrase while a place is open"
row); a dashed ring, a chip or the address are the other ways into a spot.

### Titles in place (both models, any open place)

With a place open (spot, cluster, region, box, a work's neighbours) the map writes the titles of the panel's first 5
works next to their dots, in the reading marks' style: the source in bold, the title clipped to 40 characters, an ink
ring on the dot and a leader line. Placement: the nearest free spot on 14 directions at 12 to 180 px, clear of the
words, names, marks, the tag and the other titles (a grid hash of screen boxes, as the word placement's). Three
passes: label and leader clear of everything; then the leader may cross words; then (when the map dims outside) the
label may cover words and names under the paper, never one inside the outline. A title with no spot is left out and
says so in `atlasWhy`. The rest stay lit dots. For a spot the non-spot works inside the circle go under the paper too
(DIM_IN), so the lit dots read.

While the zoom moves the titles are not drawn: when a zoom starts on a picture with titles, its first frame is a
'lite' full frame (no titles, no halos) and that is the picture the snapshot scales. 90 ms after the zoom stops a full
frame brings them back. A pan draws them each frame.

### Checks
- `atlasWhy()` has "Click:" (the word, its mark and level, the rule, the focus before and after), "Other spots:" and
  "Titles:" lines. Two new invariants: "word click opened its own" and "titles in place" (at most 5, the panel's first,
  no overlap with a label or the tag; words under the paper excepted). The verify table has two new columns.
- Verify states 21 to 26 live in `checks/cases.json` under "verify": chain of thought with 12b open (spot, place),
  transparency in Games and play with region 11 open (spot, place), EEG (118 works) clicked at the whole map, and
  students (227) from the address. `atlasDo.clickWord(text, clusterCode)` clicks a word with a real pointer, moving
  the view to it first when it is not drawn. The loop now opens a fresh browser every 9 loads (the 21st load of one
  tab hung).
- Self test steps: both models on the first drawn word, the spot rule for all words, chain of thought with 12b under
  both (Back returns to 12b), transparency's other spots and a hop, a 100+ spot's titles, and titles hidden in a zoom.
- Gate after the work (`node atlas-v3/checks/perf-gate.mjs`): self test 98 of 98, recompute exit 0, verify 27 states
  0 warns, look: the three views without a focus as before (0, 9 and 16 pixels over 8 levels); the two with Peter's
  focus differ by about 1% of pixels, the titles now drawn.
- Speed (`perf.mjs --only v3,v3f --runs 2 --name wc-after`, the box): zoom work median 5.4 ms without a focus and 5.4
  with Peter's focus and its titles (p95 33.4 and 34.5); pan 3.9 without, 5.7 with (5.0 before the titles).

### Still reads wrong
- At the whole map a spot of a few works is a knot: 5 rings on dots 2 to 5 px apart, titles round it.
- A big spot zoomed out (students, 227 works) sits on its region name; the name under the paper is unreadable.
- The panel's ranking puts the same Figma keynote twice in Design's first 5 (Config 2025, Config India 2026).
- "students", the densest word, is not drawn until zoom 26 at its own place (the placement keeps the words of earlier
  levels first); "chain of thought" shows from zoom 5, the Games and play "transparency" from zoom 7.6.
- Leaders up to 180 px in a crowded place; a title may cover a faint word outside the outline.

## Round 16 (4 Dec 2026, Peter's notes on spots)

- Defaults are Peter's jig settings: Latte mauve and peach, lean tint, dot size 0.85, grow on zoom 1, no smoothing,
  fog, 10 contour lines, word density 0.45, region boxes. A word click opens its spot (A); a phrase replaces the place.
- The jig's Compare is gone ("the compare is bullshit").
- A spot is named "PHRASE near REGION" (the region holding most of its works). When two spots of one phrase sit in the
  same region, the cluster names them instead. Same name on the map, the tag, the panel and the hover card.
- Titles in place are callouts in two columns, left and right of the spot's ring (or beside each dot for a wide
  place). Side and order come from the works' places, which zoom and pan keep, so a label slides with its dot and
  never jumps. Labels sit on a paper plate above dots and words and avoid each other, the tag, the spot's word and the
  other spots' names. Each other spot in view also shows its first work.
- A clicked work pins its card on the map beside its dot (link, cluster, ×). The panel no longer holds a work card or
  its phrase tags. The panel floats as an island.
- Word density 0.45 hides some words (chain of thought) at every zoom; the verify cases 21 to 24 set ld 0.8.
