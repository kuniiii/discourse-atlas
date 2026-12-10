# Discourse Atlas, the map (atlas-v4)

![An earlier build of the map: region names in boxes, phrases where their works crowd, the fog of density with its contours](screenshot.jpg)

The picture is from an earlier build (5 Dec 2026), taken before the last two data rebuilds: one region has a new name
since. The live map is at https://discourse-atlas.peterkun.com.

One page that places 16,338 works (papers, talks, Hacker News stories, YC companies and podcast episodes, Jan 2025 to
Nov 2026) on a map by what they say: near means similar text. The words on the map are phrases found by code where
their works crowd. Click a phrase, a region or a dot (one work) to open it; draw a box with Shift and drag; the strip
at the bottom sets the time range; the Sources chip keeps any set of sources (CHI and UIST, Hacker News, two
podcasts); ⌘K finds a place, a phrase or a work. Code finds the regions and the places; their names are a model's, and
the page says so. Every count on the page is computed from the data by the page's own code.

In the code a place is a `cluster`, a phrase on the map is a `term`, and the kind of source is a `lens` (the round
inspection tool, the lens, lives in `lens.js`).

The page is static: one HTML file with the script inline, a data file and two fonts. No npm, no bundler, no server code.

## Run it

```
python3 build.py                 # writes index.html, index.test.html and _headers
python3 -m http.server 8000      # in this folder, then open http://localhost:8000/ (any static file server will do)
```

The build needs Python 3 and Node (it runs `node --check` on the joined script) and nothing outside this folder.

The default build has the Jev compass off: no Compass tab, no compass files, nothing sent anywhere but the page's own
host; find matches places, phrases and works on the page. `build.py --compass` turns it on (its rings from the
precompute, loaded the first time the find field is used); `--compass --live` adds live readings by the Jev Worker.
`build.py --data` remakes `atlas.v1.json` from the corpus first (it imports `../atlas-v3/build.py`'s data code).

## Files

| file | what it is |
|---|---|
| `src/page.html` | markup and CSS; build.py puts the fonts block, the computed loading line and the script in it |
| `src/*.js` | the modules (below), joined in order into one script |
| `atlas.v1.json` | the data: `{"version": "atlas.v1", ...}`, fetched by the page |
| `area.json` | the words and the shape of the AI discourse area: its title, its two sides, what one item of each kind is called and what its counts count. Another area's come from its `area.yaml` |
| `graph.v1.json`, `graph_file.py` | what goes with what (`../docs/GRAPH.md`): the page's small copy of `runs/ai-discourse-graph/graph.json`, made by `build.py` when that file is there. The page fetches it only when something is picked or the find field is used. Without it the page has no trace of a graph; to leave it out, remove the file |
| `area_words.py`, `build_area.py` | the page of any other area: `python3 build_area.py --run RUN_DIR --area-dir AREA_DIR --out SITE_DIR` (`../docs/AREAS-PAGE.md`) |
| `picks.v1.json` | the picks of every place, the three findings and the echoes of the start (`scripts/launch/build_picks.mjs`), fetched beside the data |
| `keys.v1.json` | the stable corpus key of every work (`scripts/launch/build_keys.py`), fetched only to make or open a link to one work |
| `favicon.svg` | the tab's icon |
| `index.html` | the built page, written by `build.py` (the public repository does not carry it: build it first) |
| `index.test.html` | the built page plus `src/selftest.js`, for the checks (not in git) |
| `_headers` | Content-Security-Policy with the inline script's hash, nosniff, a referrer policy (for a static host) |
| `fonts/` | Schibsted Grotesk and Spline Sans Mono, woff2, OFL 1.1 (licences beside them) |
| `compass.js`, `compass.json` | the Jev compass, copied from `../jev-compass/` by `build.py --compass` (not in git) |
| `checks/` | the checks (below) |
| `HISTORY.md` | why v4 exists and the decisions behind it |

## How the modules fit together

There are no imports. build.py joins the modules **in the order of `MODULES`** into one `async` function, so they
share one scope: each module sees every top-level name declared by the modules before it, and a name may be declared
only once (build.py checks). A function can call a name declared later, because it runs after everything is loaded.
`data.js` awaits the data, so everything after it can use it at once. A `BUILD` constant comes first:
`{worker, test, data, compass, poster, area}` (the Jev Worker's URL or empty, whether this is the test page, a hash of
the data, the compass's two files or null when it is off, where the first paint's poster sits, the words of `area.json`).

| module | what it holds |
|---|---|
| model.js | the data model and every number (pure, no DOM; tested in node) |
| picks.js | the picks of a set of works, each with its reason (pure; build_picks.mjs runs it in node) |
| slug.js | a place's page address, /p/<slug>/ (pure; build_pages.mjs runs it in node) |
| ui.js | DOM helpers (`E`, `S`, `fmt`, the tooltip) and the error note |
| poster.js | the first paint: a poster of the whole map over the square the map will draw in, before the data is in (`poster.webp`; main.js fades it out under the first real frame) |
| data.js | fetching atlas.v1.json; names, the words and their sizes, the grids, the dot order |
| state.js | the state in one place (`st`, `J`, `FJ`, `TM`), the memo, what is dirty |
| view.js | the view, the canvas size, where the overlays sit (the maker line in the map's corner among them), flights, the glide |
| geom.js | terrain, lean tint, rings, pieces, the outline of a set of works |
| sprites.js | the sprite atlas on the GPU and every raster of text |
| labels.js | label placement per zoom band, the per-frame layout, fades |
| render.js | WebGL2: shaders, buffers, the frame |
| focus.js | the focus (a where plus a what): keys, masks, counts, spots, word clicks |
| scene.js | what the map draws over the words for the focus: treatment, dots, tag, titles |
| cards.js | item rows, hover cards, the pinned card, the legend |
| panel.js | the panel: Focus and About tabs (Compass when the build has it; Sources on a phone) |
| entry.js | the start (echoes: recent works beside their nearest older work by text in the other group; #entry=a, b and c for the earlier starts) and every focus's picks |
| graph.js | what goes with what, on a map with a graph: the lines from an open phrase or named thing, or from a pinned work, the names at their far ends, "Connected to" in the panel, the names on a work's card, the named things in the find field, the switch that hides the lines. A named thing is a what: `{ k: 'e', id }`, `#l=e:<id>` in the address |
| preview.js | the Preview tab, joined in only for a private area that asks for it (`../docs/AREAS-PAGE.md`): what a work says, its small Markdown reader, next and previous. It hangs on `HOOK` (state.js), so the other modules work without it |
| share.js | Copy link: a place's page, a work's #it=<key> link and opening one |
| jev.js | the Jev compass (phrase rings, live readings when a Worker is set). Off in the default and launch builds: the module is still joined into the page, but `BUILD.compass` is null, so no tab shows and nothing of it loads; `build.py --compass` turns it on |
| sources.js | the Sources filter: the data's sources by kind, presets, counts in the window, the list (bar and phone sheet), #src= |
| find.js | the find bar: the focus chips, the find field (⌘K), the time and sources chips; on a phone, the row of chips under the top row for what is applied (one tap removes one) |
| time.js | the time strip, play, quarters, decay |
| jig.js | the jig, a tuning panel for the map's look (key `) |
| lens.js | the lens (key L) |
| ring.js | street signs when zoomed in: while the hand moves the map, the phrases the map labels at this zoom that lie just off the open map (up to 1.5 screens), each named on a circle at its true bearing, as a street sign (one white plate, its letters and rule from grey to ink with the place's works, an ink point aimed at the phrase); a name leaves when the map labels its phrase on screen; a tap flies there |
| input.js | pointer, touch, wheel, keys, the hit test |
| debug.js | `atlasTrace`, `atlasWhy`, the invariants, the debug overlay (`?debug=1`, or Cmd/Ctrl+Shift+D, which opens and closes the jig with it) |
| address.js | Back and Forward, and the address (the view and the focus live in the URL hash) |
| selftest.js | test page only: `atlasSelfTest` and the check hands (`atlasDo`, `atlasState`) |
| main.js | start |

### Short names

| name | meaning |
|---|---|
| `D` | the data as loaded; `MT` its `meta` |
| `CA` | the pure model functions (model.js) |
| `M` | the decoded model: per-item columns `X`, `Y` (place), `C` (cluster), `L` (lens), `MO` (month), `TW` (a preprint folded into its paper), ... (each field is commented in model.js) |
| `N`, `NM`, `LASTM` | items, months, the last month's index |
| `IT` | the item columns as in the data (titles `t`, URLs `u`, sources `s`) |
| `CL`, `REG`, `CUR`, `GR`, `VOC` | clusters, regions, currents, groups, the phrase vocabulary |
| `TERMS`, `TN` | the words placed on the map: `[phrase, x, y, works, ...]`, and how many |
| `ORDER` | the drawing order of the dots (a fixed shuffle; preprints left out) |
| `st` | the page state: `view`, `focus {where, what}`, `win` (the window), `lens.src` (the sources kept), `picked`, `hover`, `drag`, panels |
| `J`, `FJ`, `TM` | the look (jig), the focus switches, the time mode |
| `dirty` | what the next frame rebuilds (dots, ground, focus, place) |
| `memo`, `remember` | derived values by key (a small LRU) |
| `cx`, `core` | the compass state; the loaded compass |
| `hist` | the trail for Back and Forward |
| `LP` | the lens |
| `GX` | the graph, once it is in (`graph.js`): its nodes, the works each is named in, what it goes with, the links between works |
| `HOOK` | what a module that is not in every build listens to |
| `SRC` | the sources a visitor can filter to (`CA.sourceUnits`: units, dishes, each item's unit) |
| `gl`, `G` | the WebGL2 context; its programs and buffers |
| `sprites`, `spritePages` | the sprite cache and its GPU pages |
| `BUILD` | build constants (above) |

## Checks

| command | needs | what it checks |
|---|---|---|
| `python3 build.py` | Python 3, node | bundles; names declared once; `node --check`; no private hosts, no Google fonts, no Inter |
| `node checks/windows.mjs` | node | how window counts treat a paper and its preprint (see the About tab) |
| `JSDOM_AT=DIR node checks/boot.mjs SITE_DIR` | node, jsdom under DIR | starts a built page without a browser (no WebGL, so not its look) and walks every place, theme, filter and time range, what things are connected to on a map with a graph, and the Preview tab where there is one; `--same OTHER_DIR` compares two builds word for word |
| `node checks/pure.mjs` | node, `../atlas-v3/checks/cases.json` | prints the model's numbers for fixed cases |
| `node checks/markdown.mjs` | node | the Preview tab's Markdown: what each form comes out as, and that nothing in a text can run |
| `python3 checks/recompute.py` | the same | recomputes those numbers another way and compares (0 fails expected); the sources per window and a CHI and UIST filter from the corpus's own fields |
| `node checks/selftest.mjs --url http://localhost:8000/` | the agent-browser CLI | the self test in a real Chrome at 1280 x 800 (`index.test.html`) |
| `node checks/verify.mjs --url http://localhost:8000/` | agent-browser | 34 states, each with its trace, invariants and a picture |
| `node checks/phone.mjs --cdp PORT --url ... [--no-shots]` | a Chrome with `--remote-debugging-port` (agent-browser's: `get cdp-url`) | 390 x 844, touch: pan, pinch, tap, lens, sheet, the chips for what is applied |
| `node checks/j1.mjs --url ... [--entry e\|a\|b\|c] [--all]` | agent-browser | the J1 test: links on a cold open, picks after one click, a dot's card, word budgets, every place's picks |
| `node checks/find.mjs --url ...` | agent-browser | finding yourself: 30 titles per source by their first three words, a venue and year, Enter pins |

`--url` can also come from `ATLAS_URL`. The self test's story counts live in `checks/story.fixture.json` with a hash
of the data they belong to; after a data change the self test says the fixture is out of date instead of failing.
Run results (`checks/runs/`, `checks/shots/`, `checks/*.json` results) stay out of git.

## The public build and the share pages

```
node scripts/launch/poster.mjs --url BASE [--cdp PORT]   # atlas-v4/poster.webp and og-map.webp, from the page's first frame
node scripts/launch/check_poster.mjs                 # fails when the data or the drawing code changed after poster.mjs ran
.venv/bin/python scripts/launch/og.py                 # public-pages/og/: a 1200 x 630 card per place and the home card
node scripts/launch/build_pages.mjs --site https://discourse-atlas.peterkun.com   # public-pages/p/<slug>/ (78), home tags, _redirects
python3 scripts/launch/build_site.py --plugins public-pages  # public-site/: the shell, hashed assets, p/, og/, method/
python3 scripts/launch/check_pages.py                 # every page's tags, every image's size, the picks as links
```

A place page carries its own title, description, og and twitter tags and its picks as plain links; in a browser with
WebGL2 it goes straight to the place on the map. `--site` is the public address, https://discourse-atlas.peterkun.com
for the live site. Without it the pages point at a placeholder under `.invalid`, a reserved name that resolves nowhere.

The build for the live address: `build_pages.mjs --site https://discourse-atlas.peterkun.com`, then
`build_site.py --plugins public-pages --launch` (robots.txt lets the card crawlers in, noindex goes unless
`--keep-noindex`, the address cannot open the jig, its settings, the start variants or `?debug=1`), then
`check_pages.py --launch`. Both fail on a `.invalid` address, a `Disallow: /`, a missing p/, og/, method/ or
_redirects, and a Method page placeholder (`check_method.py --public` lists them).
