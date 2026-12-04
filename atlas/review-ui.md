# Cluster Atlas: interaction and design review

2 Dec 2026. Reviewer who did not build it. Real Chrome at 1280 x 900 (agent-browser), page served from the project
root on 127.0.0.1:8771. No screenshots. Everything below comes from the DOM, getBoundingClientRect, the console, and a
recorder on the map canvas that logs every fillText, leader line and dot the page paints. Label rectangles are
measured from what was painted, not from the page's own label list.

## Verdict

It works, and it keeps 06's label quality. Every spec feature responds to real pointer and keyboard input. 0 console
errors and 0 page errors, at load and after every step. `window.atlasSelfTest()`: ok, 26 steps, 0 errors.

Two things fall short of Peter's "round 1 was nicer": the box summary no longer follows a drag, and the region labels
on the first screen split two-word phrases across lines, so they read as single words.

## What I ran, and what came back

- **Self-test.** ok true, 26 steps, 0 errors. First render 571 ms. Presets 22 to 28 ms. Busy window change 32 ms.
- **Load.** First contentful paint 48 to 52 ms. DOMContentLoaded 313 to 318 ms warm, 657 ms on the first load.
  3.47 MB transferred. Under the 2 s budget.
- **Window change, timed by me.** Handler 36 to 52 ms, which includes the canvas draw (16 to 18 ms). Next painted
  frame 89 to 104 ms at rest, 70 to 100 ms with a box, a lit current and Change on. See should-fix 8.
- **Labels, my own count from the paint.** Regions 14 labels (41 text runs, 4 leaders). Clusters 84 text runs,
  11 leaders. Phrases 14 to 28 runs. Titles 29 to 41 runs. Reached by the level buttons, by + eight times
  (k 1.6 to 43), by the + and - keys, by 0, and by 1 to 4. Same with "Names by a model" on. Every step: 0 overlapping
  text rectangles, 0 text outside the canvas, 0 leader crossings, 0 leaders through text. One exception: the box tag
  sits under the Labels control (should-fix 9).
- **Pointer.** A real mouse box drag gave 1,696 items and opened Box. Pan mode moved the centre from 0.5 to 0.4897.
  Space-drag panned (0.5723, 0.5408) and drew no box. Double click zoomed to k 2. Ctrl-wheel zoomed 2 to 3.3 and a
  plain wheel showed "Hold Ctrl or ⌘ and scroll to zoom, or use + and −" and scrolled the page. (The tool cannot hold
  Ctrl during a wheel, so both wheel checks used dispatched WheelEvents on the canvas.)
- **Light up, by keyboard (type, ArrowDown, Enter).** Region 3: 1,320 lit. 6a: 434, opens its Cluster tab. Current
  "mental health, chatbots, AI companions": 1,571, Lit tab with its chart. UIST: 457. "vibe coding": 91, with its
  chart. Hovering the Region 3 label previews it: 14,761 of 16,084 painted dots turn grey, none move.
- **Timeline.** A real brush from Apr 2025 updates live (Apr to Jun at mid-drag, Apr to Sep on release). One click
  sets one month. A right-to-left drag works. Each preset by real click: box counts 250, 326, 160, 70, 576.
- **Play.** Jan to Mar 2025, Feb to Apr, Mar to May, Apr to Jun in 3.7 s. The label turns to Pause and back, and
  aria-pressed follows.
- **Shade.** All four modes through the real select. Change with a window that starts in Jan 2025 says "No months
  before Jan 2025: the corpus starts in Jan 2025. Move the window later to see change."
- **Cluster chart, hovered with the real mouse.** 87 points. "Hacker News, Jun 2025 to Aug 2025: 50 of 549 (9.1%)",
  "World's Fair 2025: 16 of 304 (5.3%)", "CHI 2026: 46 of 880 (5.2%)", "Hatch 2025: 0 of 13 (0%), fewer than 20 items".
- **Small maps.** 13 by source, 16 by quarter. The UIST map lights UIST (Lit 457). Research 2026 Q1 sets the window
  to Jan to Mar 2026.
- **Item card.** A real click on an isolated dot pinned H13956: its HN link, 150 points, "#4,675 of 4,696 by points",
  a 10c button and a phrase chip.
- **Address.** I built a view (names on, CHI against HN, last 6 months, "vibe coding" lit, a drawn box, Phrases zoom,
  quarter strip), copied the address, opened about:blank, then the address. All parts came back. The hash is written
  250 ms after the last change, so a copy made faster than that misses the last step.
- **Tab order.** Brand link, Draw a box, Pan, Light up, (the option list, see should-fix 4), Phrases by code, Names,
  Shade, the map, the four levels, minus, plus, Fit, the five presets, Play, Cluster tab, Box tab, the panel. Every
  stop shows a focus ring.
- **Fit at 1280.** No element wider than the viewport. No clipped text in a scan of every element with overflow hidden
  or an ellipsis.

## Must fix

1. **Region labels split phrases across lines on the first screen.** At rest, 9 of 14 region labels break a phrase:
   "chatbots, mental / health", "claude code, software / factory", "LLMs, language / models", "students, generative /
   AI", "social media, / recommender / systems", "virtual reality, eye / tracking", "designers, image / generation",
   "AI natives, coding / assistants", "robots, autonomous / vehicles". Read down, each becomes single words, the thing
   Peter called useless. Fix: wrap only at the comma (one phrase per line), or treat each phrase as one unbreakable
   unit in `wrap()`. Add a self-test check that no label line ends inside a phrase.

2. **The box summary no longer follows a drag.** In 06 the panel shows the box while you drag (real mouse on 06: "139
   items", then "668 items", before release). Here the panel stays on Cluster 10a during the drag (mid-drag: selected
   tab "Cluster 10a", while the Box tab's label already reads "Box 496"). It switches to Box only on release
   (`endDrag` calls `setTab('box')`). Drawing a box is round 1's main move. Fix: call `setTab('box')` in the
   pointermove handler when `d.kind` turns into `'box'`, so the summary, its phrases and the small maps follow live.

## Should fix

1. **The page opens with no real item in view.** Default tab is Cluster 10a. Its first item link sits 1,654 px down
   the panel's scroller, after the source mix, the comparison, the chart and the phrases. 06 opened on its starting box
   with the top talk, paper and news item at y 636. The Box tab already explains the starting box ("Around the label
   of 10a, the largest cluster where research and builders, pooled, are within 1.3 times..."). Open on Box, or put one
   line of the best item per source at the top of the Cluster tab.

2. **The phrase lines mostly show the cluster's own volume, not phrases moving together.** Each line counts items per
   quarter, each on its own scale. Cluster 10a has 85, 125, 92, 75, 110, 175, 116, 73 items per quarter (bursts at
   World's Fair and CHI). Correlation of the top 8 phrase lines with the cluster's own total: median 0.70 in 10a, 0.58
   in 6a, 0.89 in 2f, 0.88 in 3a. So nearly every pair of phrases appears to move together. The last point also holds
   only Oct and Nov. The spec asked for counts; the counts are the problem. Fix: draw each phrase as its share of the
   cluster's items in that quarter (n of N on hover, hollow under 20), or keep counts and add the cluster total as a
   grey line on each.

3. **Two shade modes push the map and the timeline down.** "One source against another" and "Change" wrap the second
   control row (33 to 59 px). The map's top moves from y 256 to 282, and the timeline's bottom from 893 to 919, past
   the 900 px fold. The timeline's own instruction ("Drag across months to set the window") is at y 902 even at rest.
   Fix: give `#ca-key` its own line in every mode, so the map never moves; lift the instruction into the timeline head.

4. **The Light up list stays open after focus leaves.** Focusing `#ca-find` opens 48 options in a 416 x 340 px list at
   x 286, y 212, over the map's top left and the Labels control. Tab moves focus into `ul#ca-opts` (Chrome makes a
   scrollable list a Tab stop), then to "Phrases, by code" with the list still open. Fix: close on focusout of the
   combo; set `tabindex="-1"` on the list.

5. **The lede is hard to read at a glance.** "Grounds are shaded by research against builders: only 2 clusters, 10a
   among them, are within 1.3 times; 34 lean 8 times or more one way." "Grounds" is not explained, the ratios need the
   method, and the lede never says you can drag a box. 06 said it in one line: "Each dot is a talk, paper or news item,
   placed near items with similar words. Drag a box to see what a region holds; zoom in for themes, words and
   titles." Suggested: "Each dot is a talk, paper, Hacker News story, YC company or podcast episode, placed near items
   with similar wording. The colour behind the dots shows where research or builders are more common. Drag a box to
   see what an area holds; set a window on the timeline to see it change."

6. **Pooled counts show decimals.** Cluster panel: "Research papers, pooled, Jan 2025 to Nov 2026: 196.7 of 4,367.1
   (4.5%)" and "Builder sources, pooled ...: 175.4 of 4,544.9 (3.9%)". Designers will read that as an error. Round to
   whole items and say "weighted" once, or show only the per-source lines and the ratio.

7. **Points crowd in the cluster chart.** 87 points in 340 x 176 px. 20 pairs sit within 4 px of each other. Zero
   shares pile up on the baseline: hovering YC S25 (page 1004, 519) shows "C&C 2025: 0 of 60 (0%)". Fix: a taller
   chart (the panel holds 3,827 px of content anyway), and the hover picks the nearest point of the nearest series.

8. **A window change paints in about 100 ms, and the self-test does not see it.** By real click: handler 36 to 52 ms,
   first painted frame 89 to 104 ms at rest (3 of 5 presets at 101 to 104 ms in one run), 70 to 100 ms with box, lit
   and Change. The self-test's 22 to 43 ms times only the handler. The rest is likely the panel rebuild (about 218
   nodes) and 13 to 16 small-map canvases. Fix: time to the next frame in the self-test; while brushing or playing,
   update the counts at once and rebuild the panel and strip a frame later. This box had 2.7 GB free when measured, so
   a laptop will likely be faster.

9. **The box tag hides under the Labels control.** At every Titles step (k 10.5 to 43), the "576 items" tag paints at
   canvas x 109 to 168, y 7 to 15, under `#ca-levels` (x 10 to 292, y 10 to 42). 06 has the same overlap. Fix: keep the
   tag out of the overlay rectangles (`reservedBoxes()`), or put it at the box's visible bottom left.

10. **The Phrases level shows single words and repeats them.** At k 5.06, "LLMs" labels 3 cells and "language models"
    2; also "SLMs", "games", "wikipedia", "charts", "linting". In data.json, 25 of 105 cells at 12 x 12 and 40 of 268 at
    24 x 24 lead with a single word. Fix: prefer the best phrase of two or more words when one passes z >= 1.96, and
    skip a phrase already shown in a neighbouring cell.

11. **Focus is lost after Clear.** Box tab, Clear: focus falls to the body. Move it to "Bring back the starting box".

12. **The picker is thin to browse.** With an empty field it lists 14 regions, 24 sources and 10 of the 52 currents,
    and no clusters. 06's select listed all 15 currents, 59 themes and 17 sources. Typed results rank 3-item prefix
    matches ("agents framework", "agents.md files") above "AI agents" (1,039). Fix: rank by item count within a kind;
    on an empty field, show every current and cluster under kind headings.

13. **A small-map click lights a map the reader cannot see.** The strip starts at y 1050. Clicking UIST there lights
    the big map off screen. Add a line by the strip ("UIST lit on the map above: 457 items"), or scroll the map into
    view.

14. **Small words.** "The band is the window" (both charts) clashes with the page's own "no bands" rule: say "The
    shaded months are the window." "A phrase found by code (type: topic)": drop "type: topic". Hatch (23 items) gets
    no "few items" note on its small map, as 06 gave under 100.

15. **Invisible characters in a title.** P141 "Podcast Crossover: AIE, AGI, frontier lab strategy with ​ ⁨@matthew_berman⁩
    and @swyxtv" carries U+200B, U+2068 and U+2069. Strip them in build.py.

## What 06 does that this page does not, or does worse

| 06 The Field by Meaning | Cluster Atlas |
|---|---|
| The panel follows the drag live. | Only on release (must-fix 2). |
| Opens on the starting box: why it is there, counts, the top talk, paper and news item (first link at y 636). | Opens on Cluster 10a; first item link 1,654 px down the panel (should-fix 1). |
| The panel fits the first screen (y 291 to 897). | The panel runs to y 1017 at 900 high and does not stick. |
| One-line lede: what a dot is, and drag a box. | Three sentences with "grounds" and ratios (should-fix 5). |
| Light up lists every group to browse. | Type-ahead (better for search), thin to browse (should-fix 12). |
| With fewer than 5 lit items in the box, lists the top 5 lit items outside it, linked. | Says "2 of its 54 items in the window are in the box; the lists below show only those", no links. The Lit tab has them. |
| Small maps under 100 items say "few items". | No note (Hatch 23). |
| Dots 3.8 px at full view. | 1.9 px for 16,057 dots; the build notes say the centre crowds. |
| Foot credits "Inspired by" with opened links (WizMap, Activation Atlas, NeurIPS posters map, Stefaner, Whitelaw). | No credits. |
| Each box summary says how much the colours mix (53 to 71% of random). | No mixing figure anywhere. |

Kept from 06: semantic zoom with the clickable level, leaders that never cross, hover preview of a group, the
`[` `]` and Enter keys, Items / Zoom into it / Clear, ranks within each group, small maps with the box on each.
Added: real time (timeline, presets, Play, Change, everything follows the window), one picker for five kinds, three
panel tabs, a chart per cluster and per lit set, the item card, the address, the names switch.

## Gaps in the self-test

- It drives synthetic events and calls `setTab` directly, so it misses must-fix 2 and should-fix 4.
- It counts overlaps on its own label list and ignores the HTML overlays (should-fix 9).
- It times the window change without the paint (should-fix 8).
- It does not try Pan mode, Space-drag or Ctrl-wheel. All three work.

## Notes on the run

- Another agent's navigation landed in my first session, "ca-review" (its address moved to port 60887), so the rest
  ran in "ca-uirev-q7". I closed both. A session named ca-review still shows in the list; it is likely the other
  agent's.
- agent-browser sends an empty key for "Space" and cannot hold Ctrl during a wheel. Space-drag used a literal space;
  the wheel checks used dispatched events.
