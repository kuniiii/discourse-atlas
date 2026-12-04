# Cluster Atlas: data and method review (2 Dec 2026)

Independent reviewer. I edited no page file; this report is the only file I wrote. I did not trust `notes.md` or
`atlas/checks/`: everything below was recomputed with my own code from `corpus/`.

## Verdict

The core numbers hold. Every count, share, lift, log-odds phrase, change ratio and timeline point I recomputed
matches the page's pure functions to 1e-9. The exceptions are one ordering rule (podcasts) and one text line (change).
Most of the rest is about the rule "a venue paper and its preprint count once, at the earlier date". Six
places count the pair twice or date it late. Three must-fixes, eleven should-fixes. No bands, no intervals, no
hidden points, every link from the data.

## What I ran

- `.venv/bin/python atlas/build.py`: every guard passes. Output is byte-identical to the files that were there
  (data.json 3.28 MB, index.html 3.47 MB), so the build is deterministic and nothing changed.
- My own Python from `corpus/` (items.jsonl, map.json, item_phrases.json). The scripts are in the session scratchpad,
  `/tmp/claude-1000/-home-pk-Development-ai-canon-atlas/4326fa90-9f98-4989-9e3f-e9c55cb68641/scratchpad/`
  (`indep.py`, `cells.py`, `once.py`, `mix.py`, `bite.py`, `apr.py`), which a reboot may clear. The page's pure block ran in node on the real data.json
  (`page_side.mjs`), and `compare.py` compared the two outputs.
- Result: 2,480 values compared, 2,470 equal, 10 differ. 9 are the podcast "top item" (must-fix 2). 1 is an exact
  z tie ("authoring system" and "image model", both z 3.10362272) that the two codes order differently. That one is
  not a bug.
- The test bites: dating venue papers at their own month instead of first appearance changes all 64 change values in
  both windows.
- Browser: agent-browser, Chrome, 1280 x 900, session `ca-review`, no screenshots, closed after. 0 console messages,
  0 page errors. `atlasSelfTest()` passed: 26 steps, 0 errors, first render 269 ms, presets 31 to 41 ms, a window
  change with box, lit current and Change on in 27 ms. Plain wheel does not zoom (page scrolls); Ctrl-wheel zooms
  (1.65); double click zooms (3.30). Shelf: `canon-cluster-atlas` "Cluster Atlas" is there; sketch B is "Cluster Atlas
  sketch".

## Recomputed and equal

| What | Cases | Result |
| --- | --- | --- |
| Totals per source | every row of counts.json: 6 venues, arXiv, HN, 5 shows, 14 talk labels, 8 YC batches (n, 2025, 2026) | equal, and equal to the corpus README table |
| Totals per month | 5 lenses x 23 months (the page's timeline), 6 streams x 23 months (`meta.stream_month`) | equal |
| Cluster timelines | 12b (research, 52 twins), 1a (Hacker News heavy), 9f (smallest, YC heavy): 23 arXiv and 23 HN rolling 3-month points (n, N) and 41 event dots (n, N, x) each | equal |
| Change shading | research and builders, Last 3 months (base Sep 2025 to Aug 2026) and 2025 Q2 (base Jan to Mar 2025): 64 log-ratios, 64 hatch flags, pooled totals | equal. Pooled totals: research 493.6 against 2,415.4 and 783.6 against 427.1; builders 591.5 against 2,602.4 and 847.4 against 360.8 |
| Box summary | boxes [0.1,0.55,0.3,0.75], [0.55,0.15,0.75,0.35], [0.3,0.3,0.7,0.7] x windows All, Last 3 months, 2025 Q2: counts per stream, denominators, shares, total, lift rows (n and lift), 10 phrases (count and z), top item per stream | equal, except podcast tops and one tie |
| Ranks | T5, R800, H100, T1300, R1020 | equal |
| Cell labels (Phrases level) | 6 cells at 12 x 12, 6 at 24 x 24 | equal |
| Lede | clusters within 1.3 times (7e, 10a: 2), 8 times or more (34) | equal |
| Small maps by quarter | box [0.55,0.15,0.75,0.35], 8 quarters x 2 sides: n, n in box, pooled share | equal (read in the browser) |
| Browser box | [0.55,0.15,0.75,0.35], Sep to Nov 2026: 112 items, rows 9/76, 25/338, 56/919, 20/825, 0/222, 2/30, lifts 7c 14.8, 7a 13.7, 7d 8.7 | equal to mine |
| Links | all 16,967 item URLs (prefix + suffix) against items.jsonl; 910 preprint links against the venue papers' `preprint_url` | 0 mismatches |

Twins in pooled sides: the change shading, the research against builders wash, the shade's comparison lines and the
small maps by quarter all use the earlier date and weigh the preprint 0. Correct.

## Must-fix

1. **The change text names the wrong base period.** `ratioText` (page.html 1463 to 1465) always says "the share it had
   in the 12 months before". For any window that starts before Jan 2026, the base is shorter. Browser, `#c=12b&w=2025-04.2025-06&s=ch:research`:
   the panel says "Research papers: about the share it had in the 12 months before". The key on the same screen says
   "Apr 2025 to Jun 2025 against Jan 2025 to Mar 2025". The same text shows in the cluster hover. Fix: build the
   sentence from `CA.baseWindow(w)` ("in Jan 2025 to Mar 2025"). The option label "Change: the window against the 12
   months before" (line 239) could say "the 12 months before, or fewer".

2. **Podcasts are ordered by YouTube views, but the page says "newest first".** `build.py` 416 gives podcasts their
   `views` as signal, and `byRank` (line 1077) sorts unranked items by signal before date. Only 74 of 184 episodes
   have views (Dive Club 40, Latent Space 34), so those two shows always come first. The box text (line 1915) says
   "arXiv, YC and podcasts have no rank and come newest first"; the lit list says "unranked sources come newest first". Example, box [0.55,0.15,0.75,0.35],
   Sep to Nov 2026: top podcast is P174 (Dive Club, 28 Oct 2026, 19,788 views); the newest is P177 (How I AI, 2 Nov 2026).
   The corpus README says views are not comparable across shows. Fix: no signal for podcasts in `byRank` (newest
   first, as the text says). Keep views on the card if wanted.

3. **Twins are dated late or counted twice in three pooled views.** The rule in SPEC: "counts in the research side
   and in pooled views once, at the earlier of the two dates".
   - **Cluster panel source mix bar** (line 1810). Its caption says "pooled ... a preprint of a venue paper counts
     once", but it dates the venue paper by its own month (`M.MO`), not its first appearance (`M.MP`). Venue papers in
     the bar against first appearance: 12b Last 6 months 19 against 11; 10a in 2026 73 against 57; 10a in 2025 48
     against 64. Fix: `M.MP[i]` in that loop.
   - **Phrase quarter lines** (`quarterCounts`, used for the cluster's top phrases and a current's core phrases).
     A venue paper and its preprint both count, at two dates. This is the co-movement feature, and the shapes change.
     12b "writing": page [9, 22, 9, 3, 14, 35, 16, 9], once per work [9, 18, 8, 2, 13, 28, 14, 5]; "writer" 2026 Q4:
     5 against 2. 9f "drug discovery" and "molecule" 2026 Q4: 1 against 0. Fix: skip preprints that have a venue
     paper, date the paper at `MP`, merge the preprint's phrases into it (as the item card already does).
   - **Main timeline under the map.** The research stack counts 9,226 items per month, but there are 8,316 works.
     Apr 2026's tooltip says "1,236 research papers"; only 858 works first appeared that month. 364 CHI 2026 papers
     dated April had their preprint counted in an earlier month already, and 43 preprints dated April are counted
     again as preprints. So the CHI spike, the first thing the time view shows, is 44% taller than the works behind it. Fix: one bar per work at its first appearance (the subtitle "each at its own
     date" then says "a paper with a preprint at its first appearance"). Or, if Peter prefers both appearances, say
     plainly that 910 works count twice.

## Should-fix

1. **Small maps by quarter show a pooled share next to a raw n.** Line 2048: "7.8% in box · 47" for research 2025 Q1,
   whose tooltip says "(47 of 825 items)". But 47 / 825 is 5.7%. Builders 2025 Q2: "8% in box · 81" of 1,168 (6.9%
   raw). Both numbers are right, but side by side they contradict each other. Show the pooled n (research 2025 Q1:
   33.2 of 427.1 pooled) or say "pooled share" on the dish.
2. **The box total and the box phrase test count twins twice.** Box [0.55,0.15,0.75,0.35], All: the headline says
   817 items, but there are 741 works. Phrase counts go up: "designer" 185 against 163, "image generation" 50 against
   39. One phrase in the top 10 changes ("image model" leaves, "layout" comes in). Box [0.3,0.3,0.7,0.7]: 4,386 items, 4,063 works. The
   arXiv list repeats titles that are also in the venue list. Count works in the headline and the phrase test. Keep
   the per-source rows as they are; that part is right.
3. **Lit counts count twins twice**: the tab number, "N items in window" and "Where it sits" (`litCountWin`, line
   826; line 1955).
4. **With names switched on, some model names show without a tag**: the box's over-represented list (1902), "Where
   it sits" (1958), the picker's options and the find field (1594 to 1596, 1639), and the region name in the cluster
   panel's eyebrow (1803). The map has the diamond and the switch says "by a model", so this is minor.
5. **Some numbers in the text are typed, not computed.** "A paper carries about ten phrases, a Hacker News title
   about one" (2136; true: venue papers 9.95, arXiv 10.39, HN titles 1.16 on average). "30 runs" (1934;
   `currents.json` consensus.runs is 30). "The 14 regions", "The 64 clusters" (1409) and "64 clusters" in the map's
   aria-label (249). "1.3 times" and "8 times" restate code constants. All are true today, but the foot says "every
   number on the page is computed from it by the page's code". Read them from data.json.
6. **The per-source monthly guard is per lens only.** `build.py` 340 to 341 sums counts.json's lens-month keys
   against counts.json's lens totals. I checked every source row (n, 2025, 2026) myself, and all match. Add the
   guard per source, as SPEC asks.
7. **The node check does not cover the non-pure code.** The source mix bar, the timeline totals, the lit counts and
   the quarter dish labels are computed outside the pure block, which is where the source mix bug in must-fix 3 hides. Move them in and
   add them to the cases.
8. **The first two points of each rolling line are 1- and 2-month shares** (Jan 2025: 175 arXiv papers; Jan to Feb:
   473), drawn like the rest. The hover says so. Either start the lines at Mar 2025 or draw those two lighter.
9. **The hatch says "under 8 items" but counts pooled weight** (line 1488). An arXiv paper weighs 0.28 there. Say
   "under 8 pooled items" or count items.
10. **Text nit:** the timeline tooltip lowercases names: "242 hacker news, 167 yc companies" (line 1579).
11. **"X25" and "X26"** (YC Spring batches) show as is in the chart hover. "YC Spring 2025" would read better.

## Data rules, item by item

| Rule | Status | Evidence |
| --- | --- | --- |
| Every number from corpus/ via build.py or pure functions | Mostly | Recomputed as above. Typed numbers: should-fix 5. Non-pure paths: should-fix 7 |
| Month = items.jsonl `month`, all in Jan 2025 to Nov 2026 | Yes | guard plus my check |
| Twin once, at the earlier date, in research side and pooled views; arXiv series at its own date | Partly | Sides, wash, quarter maps: yes. arXiv series: yes. Source mix, phrase lines, timeline: no (must-fix 3). Box total, lit counts: should-fix 2 and 3 |
| No bands, no intervals, no hiding minimum-n | Yes | none in code or page. All 87 chart points drawn; 6 hollow at N under 20 with "fewer than 20 items" on hover |
| HN shares as point values; recall once in the foot | Yes | 87% from `work/ai-audit-history.json` (0.871), stated once |
| Pooled sides use pool_weight (0.2753, 0.3194, twins 0) as B | Yes | pooled totals equal to mine |
| Model names tagged | Mostly | should-fix 4 |
| Every link from the data | Yes | 0 URL mismatches. The only typed links are the two shelf pages the SPEC names |
| Guards: B's, months, per-source sums, lit sets non-empty, data size, page under 6 MB | Yes, per-source sum per lens only | should-fix 6 |
| Plain text, no em dashes, no emojis | Yes | 0 em dashes, 0 emojis in the rendered text |

## Spec features 1 to 11

| # | Feature | Status |
| --- | --- | --- |
| 1 | Map: 16,057 dots, source colours, grounds and outlines, zoom (buttons, Ctrl-wheel, double click, keys), plain wheel scrolls, box by default, Pan mode, dots grow | Yes (pinch not tried: no touch at 1280) |
| 2 | Semantic zoom: Regions 14, Clusters 64, Phrases (12 x 12 then 24 x 24, log-odds), Titles; level clickable; names switch tagged; 0 overlaps, 0 crossings, 0 on the box line | Yes (cells recomputed equal) |
| 3 | Timeline: 23 months, stacked, brush, 5 presets, Play 3-month steps, dots fade; box, panel, small maps follow | Yes, but twins counted twice in the research stack (must-fix 3) |
| 4 | Shade: None, research against builders, any against any (24 groups and all), Change for a side or source, diverging, pooled weights | Yes, values equal. Base-period text wrong (must-fix 1) |
| 5 | Cluster panel: code, phrases, tagged name, source mix, comparison lines with numerators and denominators, central items, items lit first, timeline chart (lines and event dots, n of N, hollow under 20), phrase quarter lines | Yes, with the source mix date and phrase-line twins (must-fix 3) |
| 6 | Box summary: per-source counts and shares in the window, top item, lift (10 items, 1.5 times), log-odds phrases, own timeline, ranked items, Items / Zoom into it / Clear | Yes, values equal. Podcast order (must-fix 2), twins in total and phrases (should-fix 2) |
| 7 | Light up: regions, clusters, 52 currents, 24 sources, 4,177 phrases; dims without moving; lists filter; timelines for currents and phrases | Yes |
| 8 | Small maps by source (13, SPEC order) and by quarter (8, Q4 marked "Oct and Nov", builders and research rows); box and share with n; clicks | Yes. Quarter n against share (should-fix 1) |
| 9 | Item card: title, source, date, link, preprint link, signal, cluster, phrases | Yes (V1508: DOI and arXiv links) |
| 10 | Hash: cluster, window, lit, shade, box, zoom | Yes (round trip in the self-test and by hand) |
| 11 | Foot: what near means, UMAP and Ward on the capped set, model names tagged, 1,500 each, 87% recall, no bands, both shelf links, `#item=ID` | Yes |

## What would change this review

- If Peter decides that the main timeline should show both appearances of a paper, the timeline part of must-fix 3 becomes a labelling
  task.
- Any rebuild of the corpus means rerunning the comparison. The scripts take about 5 seconds in all.
