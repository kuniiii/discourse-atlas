# HN Bar: what front-page quality means for the atlas

2 Dec 2026. Peter: "my goal for this AI discourse atlas is now to make it to the level that it could go to hackernews front page. define what that means for quality and expectations and let's target it."

The page: HN Bar on the shelf (research/hn-bar/index.html). Evidence: research/hn-bar/evidence.json (44 stories, 47 verbatim coded comments from 17 threads, the Show HN and news guidelines, Show HN 2026 counts). Today's atlas measured in research/hn-bar/measured.json.

## What front-page quality means here

HN rewards maps of a body of text when four things hold, and attacks them when they do not:

1. **A visitor gets it in one look** and can find something of their own in it (a paper, a company, a story).
2. **A sceptic can check it**: method on the page, data and code to download, denominators everywhere, model labels tagged, and the map's arbitrary parts admitted ("those are more a result of a particular UMAP run than inherent in the data", https://news.ycombinator.com/item?id=41499015).
3. **It reads as written by a person.** Generated prose and pipeline leftovers get called out at once ("The prose is, of course, LLM-generated.", https://news.ycombinator.com/item?id=48952585), and HN's guidelines forbid generated text in posts and comments.
4. **It does not break under the traffic**, on a laptop or a phone.

Base rate: 480 of 46,319 Show HN posts in Jan to Nov 2026 reached 150 points (1.04%).

## The first 10 seconds

What a visitor sees and understands before touching anything.

| # | Check | Threshold | How to measure | Today | Evidence |
|---|---|---|---|---|---|
| A1 | Says what it is at a glance | The first screen answers three things in plain words: what a dot is, what near means, where the data comes from. Name and title say what it is. No term that needs the method to decode. | Read the first screen at 1280 x 800; list every term a newcomer cannot decode. | **Partial**: The question and the lede are good: "Each dot is a talk, paper, Hacker News story, YC company or podcast episode, placed near items with similar wording." But the name is "Cluster Atlas" under the brand "AI canon atlas", and the controls above the map read "Phrases, by code", "Research against builders", "full at 8 times", "under 8 weighted items". | [42523437](https://news.ycombinator.com/item?id=42523437), [49853282](https://news.ycombinator.com/item?id=49853282), [41491096](https://news.ycombinator.com/item?id=41491096) |
| A2 | Map and time in the first screen | At 1280 x 800 the map and the whole timeline are visible without scrolling. | Element positions in a real browser at 1280 x 800. | **Partial**: Map at 262 to 702 px. Timeline at 702 to 851 px: its last 51 px are below the fold. 106 px of controls sit between the lede and the map. | [49853282](https://news.ycombinator.com/item?id=49853282), measured.json `layout_1280x800` |
| A3 | Position, axes and colour explained in view | The map itself says what position means, that axes mean nothing, and what each colour is. | Read the map's own notes and keys. | **Pass**: "Near means similar wording. The axes, and distances between far regions, mean nothing." sits on the map; the source colours are keyed in the top bar; the shade has its own key. | [10623244](https://news.ycombinator.com/item?id=10623244), [42516102](https://news.ycombinator.com/item?id=42516102), [42523437](https://news.ycombinator.com/item?id=42523437) |
| A4 | A finding up front | The page opens on two or three findings computed by code, each worded narrowly, each one click from the items behind it (a saved view), with numerator and denominator. | Read the page at rest. | **Fail**: The page opens on a starting box around cluster 11a ("LLMs, knowledge graph, chain of thought"). It states no finding. | [41491096](https://news.ycombinator.com/item?id=41491096), [46570547](https://news.ycombinator.com/item?id=46570547), [story 46512881](https://news.ycombinator.com/item?id=46512881), [story 50121179](https://news.ycombinator.com/item?id=50121179) |
| A5 | Find yourself | Typing part of a title (a paper, a talk, a company, an HN story) finds the item and opens its card in under 100 ms. | Type a title into the picker. | **Fail**: The Light up picker covers 14 regions, 64 clusters, 48 currents, 24 sources and 4,104 phrases, but no titles. | [49852594](https://news.ycombinator.com/item?id=49852594), [42429842](https://news.ycombinator.com/item?id=42429842) |

## Method credibility

What is shown, what is labelled, what a sceptic can check.

| # | Check | Threshold | How to measure | Today | Evidence |
|---|---|---|---|---|---|
| B1 | Method on the page | Embedding model, layout and its parameters, clustering, and who named what, stated on the page. | Read the foot. | **Pass**: The foot names bge-base-en-v1.5, UMAP 2D (cosine, n_neighbors 30, min_dist 0.08, seed 42), UMAP 10D then Ward at 14 and 64, and tags model names. | [35933502](https://news.ycombinator.com/item?id=35933502) |
| B2 | What is in, what is out | Each source has a one-line inclusion rule and its count; what is left out is named (for example, HN stories the about-AI flag misses). | Read the page for the inclusion rules. | **Partial**: Counts per source and the HN flag's recall ("about 87%") are on the page. Why these talk channels, venues, YC batches and podcasts, and what each rule keeps out, is not. | [43001696](https://news.ycombinator.com/item?id=43001696), [31698144](https://news.ycombinator.com/item?id=31698144) |
| B3 | Stability stated | The page says how much the regions move when the map is refitted, as a number, or uses regions that do not move (a written codebook with measured membership). | Read the page; compare with the project's own stability runs. | **Fail**: Not on the page. The project's own runs (research/map-stability/results/baseline.json): region grouping agrees at ARI 0.65 to 0.70 across three UMAP seeds and 0.50 to 0.60 across three draws of the capped arXiv and HN sets. | [41499015](https://news.ycombinator.com/item?id=41499015), [39788951](https://news.ycombinator.com/item?id=39788951), measured.json `stability_from_project` |
| B4 | Model labels tagged and measured | Every label a model made is tagged; labels by code are the default; any classifier that assigns items shows its measured error on a hand-checked sample. | Read the labels and the foot. | **Partial**: Pass on tagging: code labels by default, model names behind a switch and tagged "named by a model", a checker pass is described. No error rate is shown, and the coming codebook classifier will need one. | [49854448](https://news.ycombinator.com/item?id=49854448), [43002967](https://news.ycombinator.com/item?id=43002967), [46570568](https://news.ycombinator.com/item?id=46570568) |
| B5 | Shares with denominators | Every comparison is a share of its own total, with n of N visible. | Read the box and cluster panels. | **Pass**: "136 HN stories, 2.9% of 4,696"; charts give n of N on hover; points under 20 items are hollow. | [48674995](https://news.ycombinator.com/item?id=48674995), [43003108](https://news.ycombinator.com/item?id=43003108) |
| B6 | Constants explained | Each tuning constant has one line on why, and the default view is shown to hold under a reasonable change of it. | List the constants on the page; look for a reason and a sensitivity note. | **Partial**: Stated, not justified: arXiv and HN pooled at 1,500 each, the wash full at 8 times, clusters listed at 1.5 times and 10 items, hollow under 20 items. | [46514302](https://news.ycombinator.com/item?id=46514302), [50122012](https://news.ycombinator.com/item?id=50122012) |
| B7 | Limits stated | A short "what it cannot show" in plain words. | Read the foot. | **Pass**: "What it cannot show" names borders (3,519 of 16,057 dots outside their cluster's outline), levels across sources, what a talk said, rises between events. | [42427028](https://news.ycombinator.com/item?id=42427028) |

## Honesty and anti-slop

Copy, labels and look: written for a reader, not left over from a pipeline.

| # | Check | Threshold | How to measure | Today | Evidence |
|---|---|---|---|---|---|
| C1 | No pipeline diary in public copy | Every sentence on the page is written for a visitor. Process logs, run dates and file paths live in the method notes. | Read every visible string. | **Fail**: The foot carries the naming log: "Names of regions and clusters: Claude (Opus), 2 Dec 2026 night, after the venues were taken whole: one namer per set ..." with paths like work/naming-run-2026-12-02-chapters.json and scripts/corpus/names_guard.py (one paragraph of 291 words). | [48952585](https://news.ycombinator.com/item?id=48952585), [46569769](https://news.ycombinator.com/item?id=46569769), [newsguidelines.html](https://news.ycombinator.com/newsguidelines.html) |
| C2 | No internal ids or jargon | 0 internal ids in visitor text; controls named in words a newcomer uses. | Count id-like strings in the page text at rest. | **Fail**: 25 item ids visible at rest (T635, R819, H3347, Y1346 ...). Cluster codes like 11a and 4b lead labels. Terms: "by code", "pooled", "weighted items", "lens". | [42426703](https://news.ycombinator.com/item?id=42426703), measured.json `text_at_rest` |
| C3 | Every number from data, spot-checkable | Every number is computed by code with guards, and a reader can click from a number to the items behind it. | Build guards, the page self-test, click-through from counts. | **Pass**: build.py guards and the page self-test pass (31 steps, 0 errors); box counts open their items; item cards link the source. | [50124003](https://news.ycombinator.com/item?id=50124003), measured.json `self_test` |
| C4 | No AI-generated look | No stock gradients, glow, emoji, filler icons or decorative charts; every mark carries data. | Read the CSS and the page text (no screenshot this run: the session's screenshot budget was used). | **Pass**: A quiet custom system (site/system), real fonts, no emojis, every visual is data. Judged from code and text. | [48951088](https://news.ycombinator.com/item?id=48951088), [story 49167113](https://news.ycombinator.com/item?id=49167113) |
| C5 | Who made it, with what | One line: who made it, with which tools (including Claude Code), any affiliation with the sources. | Read the page. | **Fail**: No maker, date of build or affiliation line on the page. | [31694976](https://news.ycombinator.com/item?id=31694976), [showhn.html](https://news.ycombinator.com/showhn.html) |

## Performance

Budgets for payload, first map, interaction, frame rate, phone.

| # | Check | Threshold | How to measure | Today | Evidence |
|---|---|---|---|---|---|
| D1 | First-visit transfer at most 1.5 MB | All bytes over the wire on a first visit, compressed: at most 1.5 MB. | Navigation and resource timing in Chrome. | **Fail**: The page is 1.12 MB over the wire (3.49 MB decoded), within budget. But /favicon.ico has no file and Cloudflare answers with the whole page again: 2.25 MB per first visit. | measured.json `payload` |
| D2 | First map under 1.5 s on a laptop | Map drawn within 1.5 s of navigation on a laptop, cold; within 3 s on a mid-range phone. | The page's own firstRender mark, cold and warm. | **Pass**: 1,119 ms cold, 353 to 383 ms warm (desktop CPU, fast network). Phone not measured. | [42429231](https://news.ycombinator.com/item?id=42429231), measured.json `load_cold` |
| D3 | Layout does not jump | Cumulative layout shift at most 0.1. | Layout-shift entries in Chrome. | **Fail**: CLS 0.336: one shift of the main block at 370 ms, when the page fills in. | measured.json `cls` |
| D4 | Interactions under 100 ms | Window change, light-up and typing in the picker paint within 100 ms. | Timed in the page. | **Pass**: Window change painted in 43 to 48 ms; light-up 32 ms; picker typing 5 to 18 ms. | measured.json `window_change_ms` |
| D5 | Smooth pan and zoom | 95th percentile frame at most 20 ms (about 50 fps or better) while panning and zooming. | requestAnimationFrame intervals during scripted pan and Ctrl-wheel zoom. | **Partial**: Pan: p95 16.7 ms, 0 slow frames. Zoom: p95 33.3 ms, 8 of 170 frames over 33 ms, average 52 fps. | [41493071](https://news.ycombinator.com/item?id=41493071), measured.json `zoom` |
| D6 | Quiet when idle | 0 long tasks and no heap growth while the page sits idle. | Long-task observer and heap over 10 s idle. | **Pass**: 0 long tasks; heap 18 MB at start and end. | [41491096](https://news.ycombinator.com/item?id=41491096), measured.json `idle_10s` |
| D7 | Survives the front page | Static files on a CDN; no server or API on the critical path. | Read the deploy. | **Pass**: One static file on Cloudflare Pages; nothing to time out. | [48674588](https://news.ycombinator.com/item?id=48674588) |
| D8 | Works on a phone | At 375 px: one column, readable controls (12 px text or more), map usable by touch, a tapped card closes, first map within 3 s. | Real phone. Here only the CSS and layout code could be read: the browser guard blocks phone widths. | **Not measured**: From the code: one breakpoint (960 px) stacks the panel under the map; under 600 px the map is near square (340 to 520 px); touch scrolls the page until a mode is picked, then pinch zooms. Risks: chart text at 10 to 11 px, a 3.49 MB page to parse, 56 buttons. | [39789149](https://news.ycombinator.com/item?id=39789149), [42512782](https://news.ycombinator.com/item?id=42512782), [40312573](https://news.ycombinator.com/item?id=40312573) |
| D9 | No console errors | 0 errors in the console on load and through the self-test. | Browser console. | **Pass**: 0 errors. | measured.json `self_test` |

## Openness

Data, code, method and the rights of the sources.

| # | Check | Threshold | How to measure | Today | Evidence |
|---|---|---|---|---|---|
| E1 | Data download | One click from the page: the items with position, cluster, region, phrases, month, source and link, as CSV and Parquet, with a licence per field. | Look for a download; request /data.json. | **Fail**: No download. /data.json returns the page. | [40308147](https://news.ycombinator.com/item?id=40308147), [43005408](https://news.ycombinator.com/item?id=43005408) |
| E2 | Code public | A public repository with the build (corpus to map) and the page, linked from the page. | Look for a link. | **Fail**: No repository link. The foot names atlas/build.py, which a visitor cannot open. | [42430255](https://news.ycombinator.com/item?id=42430255), [10622740](https://news.ycombinator.com/item?id=10622740) |
| E3 | Method page public | A public write-up: sources and rules, pipeline, stability, labels, limits, with figures. | Follow the method link. | **Fail**: "The method notes and the full corpus table are not public yet." | [39788673](https://news.ycombinator.com/item?id=39788673), [39788951](https://news.ycombinator.com/item?id=39788951) |
| E4 | Credits and rights of the sources | A credits line on the page (arXiv's requested thanks, ACM licences, channels and shows named) and only short quotes where the terms allow no more (research/rights.md). | Read the page; compare with research/rights.md. | **Fail**: No credits line. research/rights.md asked for one on every page. | [46575783](https://news.ycombinator.com/item?id=46575783) |
| E5 | No personal data | No usernames, emails or profiles of individuals beyond the public item itself. | Read the fields in data.json. | **Pass**: Items carry title, link, date, source and signal; no authors or usernames. | [41079536](https://news.ycombinator.com/item?id=41079536) |
| E6 | Every view is a link | The address holds the view, so a comment can link to exactly what it means. | Change the view and read the address. | **Pass**: The hash holds cluster, window, lit set, shade, box, zoom and tab. | [42429842](https://news.ycombinator.com/item?id=42429842) |

## The submission

Title, first comment, timing, launch hygiene.

| # | Check | Threshold | How to measure | Today | Evidence |
|---|---|---|---|---|---|
| F1 | Title | Plain, says what it is, no "I", no hype, no gratuitous number, no site name; matches the page ("atlas" only if it is a map). | Against the HN guidelines. | **To do**: Not written. Draft: "Show HN: A map of what AI builders and HCI researchers talk about, month by month". | [newsguidelines.html](https://news.ycombinator.com/newsguidelines.html), [newsguidelines.html](https://news.ycombinator.com/newsguidelines.html), [40315346](https://news.ycombinator.com/item?id=40315346), [49853282](https://news.ycombinator.com/item?id=49853282) |
| F2 | Fits Show HN | Try it with no signup; non-trivial; made by the poster, who is there to answer. | Against showhn.html. | **Partial**: No signup, static, non-trivial. The "how and why" has to come from Peter himself in the first comment. | [showhn.html](https://news.ycombinator.com/showhn.html), [showhn.html](https://news.ycombinator.com/showhn.html), [showhn.html](https://news.ycombinator.com/showhn.html) |
| F3 | First comment in Peter's own words | Written by Peter, not generated: why he made it, what is in it, what is opinionated, what it cannot show, links to data, code and method, the feedback he wants. | Against newsguidelines.html. | **To do**: Not written. | [newsguidelines.html](https://news.ycombinator.com/newsguidelines.html), [story 47340079](https://news.ycombinator.com/item?id=47340079) |
| F4 | Timing and presence | Post on a weekday around 13 to 17 UTC and stay to answer for at least 3 hours. | Show HN 2026 posts with 150+ points by posting hour (counts, not rates). | **To do**: Of 46,319 Show HN posts from Jan to Nov 2026, 480 (1.04%) reached 150 points. Most of those were posted at 15 UTC (51) and 16 UTC (54). | [showhn.html](https://news.ycombinator.com/showhn.html) |
| F5 | Launch hygiene | Indexing on, a real favicon, a 404 page, og title, description and image. | Read the head tags and request /favicon.ico. | **Fail**: noindex (right for the friends preview), no favicon, no description, 0 og tags. | measured.json `head_tags` |

## Slop, defined for this page

Slop, for this page: anything a visitor sees that was produced for the pipeline rather than written for them, or that sounds written by a model. It is measurable: count it.

| Kind | What it is | On today's atlas |
|---|---|---|
| Process diary | Run dates, namer and checker passes, file paths in visitor copy. | "Names of regions and clusters: Claude (Opus), 2 Dec 2026 night, after the venues were taken whole: one namer per set, then a checker who sampled 15 or more items per group and corrected 15 of the 78 map names." |
| Internal ids | Database keys next to titles. | "T635", "R819", "H3347", "Y1346" (25 at rest) |
| Jargon that needs the method | Terms a newcomer cannot decode. | "Phrases, by code", "full at 8 times", "under 8 weighted items", "Each against its own total" |
| Labels that say little | Top phrases so generic they could head any cluster. | "LLMs, knowledge graph, chain of thought" (the starting cluster 11a) |
| Model voice | Tapestry, delve, landscape, navigating; padded triads; claims without numbers. | None found in the 14 region and 64 cluster names ("AI labs and their products", "Voice, speech and emotion"). |
| Unbacked numbers | A number with no denominator, or not computed from the data. | None found: every count has its total, and the self-test checks them. |

## Ranked gaps

| # | Gap | Severity | Effort | Fix |
|---|---|---|---|---|
| 1 | Nothing to check it with: no data download, no code, no public method page, no credits line. (E1, E2, E3, E4) | Blocker | M | Publish a repository (build and page) and a data release (items with x, y, cluster, region, phrases, month, source, link; CSV and Parquet; licence per field, short quotes only where rights.md says so). Make the method page public. Link all three and a credits line from the header and the foot. |
| 2 | No finding: the page opens on an arbitrary box, so the first question is "so what?". (A4) | High | M | Open on two or three findings computed by code (for example the largest rises in the Change shade, research against builders), each a saved view with its n of N, worded no wider than the data. Keep the free map one click away. |
| 3 | Regions are an artefact of one fit, and the page does not say so. (B3, B4) | High | L | Ship the codebook regions with soft membership (research/map-stability). Show the classifier's error on a hand-checked sample and one line on how much the map moves when refitted. Until then, state the ARI numbers in "What it cannot show". |
| 4 | Pipeline left in the copy: 25 item ids at rest, cluster codes first, jargon controls, a 291-word naming log with file paths in the foot. (C1, C2, A1) | High | S | Hide item ids (keep them in the address and the card). Rename controls in plain words ("Labels: top phrases / names a model wrote"; "Colour: where research or builders are more common"). Move the naming log to the method page; keep the foot to what a visitor needs. Rename the page for what it shows; drop "canon" and "Cluster". |
| 5 | You cannot find your own paper, talk, company or story. (A5) | High | S | Add titles to the picker (16,967 items, prefix index built at load), Enter opens the item card and centres the map on it. |
| 6 | Phone untested. (D8) | Medium | M | Peter checks it on his phone. Below 600 px, consider a static map with the findings first and the interactive map on tap (the Australian law map did this and was thanked for it). |
| 7 | Layout jumps (CLS 0.336) and every first visit downloads the page twice (favicon fallback). (D3, D1, F5) | Medium | S | Reserve the heights of the lede, map and panel before the data is parsed. Add favicon.ico, a 404.html, a description and og tags. |
| 8 | Selection and constants not argued: why these sources, why 1,500, why 8 times. (B2, B6) | Medium | S | A "What is in it" block: each source, its rule, its count, what it leaves out. One line per constant on why, and a computed check of whether the default shade holds at 1,000 and 2,000 per side, stated either way. |
| 9 | No maker or disclosure line. (C5) | Medium | S | One line: who made it, when, with which tools (Claude Code included), no affiliation with the sources. Peter's call on the wording. |
| 10 | Zoom drops frames; timeline 51 px below the fold; the canvas map has no text alternative. (D5, A2) | Low | S | Cache the dot layer during a zoom gesture; trim the controls row above the map; give the map canvas an aria-label that points to the item lists. |

## The submission, drafted as checks

- Title: plain, what it is, no "I", no hype. Draft: "Show HN: A map of what AI builders and HCI researchers talk about, month by month".
- First comment: Peter writes it himself. Why he made it, what is in it, what is opinionated (the regions), what it cannot show, links to data, code and method, the feedback he wants.
- Timing: Show HN posts that reached 150 points in 2026 were most often posted at 15 UTC (51) and 16 UTC (54) (counts, not rates). Stay for 3 hours or more.

## What could not be measured

- Phone: layout, touch, readability and load time at 375 px (the browser guard blocks phone widths). Judged from CSS only.
- Slow devices and networks: no CPU or network throttling was available; all timings are from the box on a fast connection.
- Screenshots: the session's screenshot budget was used before this run, so the look (check C4) is judged from code and text.
- Total blocking time on load: the long-task observer saw one 92 ms task, but buffered entries can miss the HTML parse.
- Success rate by posting hour: only the hours of Show HN posts that reached 150 points were counted, not all posts per hour.
- Whether HN would upvote it: the evidence shows what was praised and attacked on kin pages, not a forecast.

Rebuild: `python3 research/hn-bar/scripts/build_evidence.py && python3 research/hn-bar/scripts/build_page.py`.
