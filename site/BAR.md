# The bar for every proposal

Set on 30 Nov 2026 after the pilot, 01 Two Vocabularies, was seen in a real browser at 1280 x 900 and compared
with the page "AI currents" (the source project).

**"AI currents"** is a 17,000 px text report: five stat tiles, a paragraph on how the field moved, then cards of
paragraphs per current. It reads well and says a lot, but there is no picture: you cannot see a pattern at once,
and you cannot move from a pattern to the items.

**The pilot** shows the pattern in the first screen: 111 real words placed by their share of talk titles and paper
titles, builders' words lower right, researchers' words upper left, a labelled band for words both use, hatched
bands for words one side never uses. A side panel is already open on one word ("agents": 1 in 3 talk titles,
455 of 1,339; 1 in 8 paper titles, 320 of 2,591) with its titles linked to their sources. Its self-test drives
every interaction in a real browser (0 label overlaps in all four pairs). That is the bar.

## 1. Data truth
- Every number shown is computed by code (build.py, or the page's JS from data.json), and build.py asserts its key
  counts against the source files. A critic who did not build the page recomputes them from `data/` and they match.
- Counts are given with their n in plain words ("1 in 3 talk titles, 455 of 1,339"), not as bare percentages.
- Comparisons over time use shares within a lens and period with the denominator in words. Small denominators are
  flagged on the chart. No raw count per period is drawn as a trend.
- Themes and currents carry "grouped by a model". Talks are never described beyond their titles.
- The page's main caveat sits next to the chart in one plain sentence (the pilot: "Paper titles are longer ..."),
  not only in the foot.
- Every link comes from the data or from research/inspiration.md.

## 2. Legible in 30 seconds
- The first screen at 1280 x 900 holds the name, the question, a one or two sentence lede, and the overview itself
  with real data, its legend, and plain-word annotations inside the plot (the pilot's corner captions and band
  labels). The reader can say what the page shows without clicking.
- The page opens with a selection already made, so the detail view is filled with real items on load.
- Labels sit on the marks where they fit, with a collision pass; nothing overlaps or clips at 1280.

## 3. Interaction that earns its place
- The main interaction answers the question better than a static picture would. If removing it loses nothing, it goes.
- It responds at once, its state is visible (what is selected, how many items match), and it can be undone.
- Every mark leads to its items, and every item to its source, in at most two clicks. Hover gives the value first.
- Keyboard reachable with visible focus (the pilot: one tab stop into the chart, arrow keys between marks, Enter opens).
- `window.atlasSelfTest()` drives the real controls and passes.

## 4. Looks designed
- The shared system (site/DESIGN.md): lens colours on marks only, ink for text, Bricolage for titles and the few
  large words, Plex Sans for text, Plex Mono for ids and numbers, hairlines, both themes.
- One loud thing per page (the pilot: type as the material of the chart), everything around it quiet.
- Specific to this corpus: real names, real ids, real numbers in the first view. No rows of KPI tiles, no card soup,
  no generic dashboard.
- Sound at phone width by construction (panels stack, charts scale or scroll inside their own box).

## 5. Honest about its limits
- The foot says how it was made (files, method, script, and any stop lists or thresholds printed), what it cannot
  show (specific to this page, with numbers where they help), and what inspired it (linked).
