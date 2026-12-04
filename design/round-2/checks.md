# Checks, design round 2 (2 Dec 2026, night)

No screenshots were taken (the session's budget is spent and the Mac is asleep). The boards were checked in three ways.

## 1. Every picture looked at

All 30 PNGs in `canvas/project/img/` were rendered by `render.py` from the real data and read back as images
(directly, or on a contact sheet for the small ones). Fixed after looking:

- Plate: the first version coloured each pixel by its top region, which made a hard patchwork with pixel steps on the
  borders and lost 4 region names off the edges or under other labels. Now the tints blend by membership (power 2.5),
  labels wrap to two lines, are pulled inside the frame and try nine nearby positions before they are dropped: all 14
  names placed.
- What Moved: the up and down markers sat outside the label boxes and touched the next label; they now sit inside.
- Sure and Unsure: dots too faint to read and ragged contours; larger dots, a wider blur, a pale fill inside the 80% core.
- The Words Map: region names drawn underneath the phrases made both unreadable; region names now go first in small
  capitals and phrases avoid them (14 of 14 names, 114 phrases placed; method phrases such as "thematic analysis" left out).
- Neighbourhoods: region names were placed at the mean of all a region's tiles, which put some on another region's
  ground; now at the heart of each region's largest patch.
- Eight Quarters: one shared scale made 2025 Q1 nearly white; each quarter is now its own share, so shapes compare.
- Region and phrase charts: end labels overlapped; spread apart. Event streams (talks, venue papers, YC, podcasts) are
  points, steady streams (Hacker News, arXiv) are lines; hollow under 20 works (the atlas rule).

Largest PNG 1.01 MB, the contour map (limit 1.5 MB); the whole canvas 8.4 MB (limit 30 MB).

## 2. DOM checks in a real browser

`make_checks.py` writes a plain copy of each board to `check/` (support.js line and dc script stripped, helmet style in
the head, the Google Fonts link dropped because the same families are installed on the box, phone boards wrapped in a
390 px column because the browser guard blocks phone widths). `check/run.sh` serves the project on 127.0.0.1, opens
each copy in agent-browser (session `canon-design-round`, closed after) and evaluates `check/dom-check.js`.
`check/summary.py` reads the results; `check/summary.txt` and `check/summary.json` hold the last run.

| Check | 1440 x 900 | 1280 x 900 |
| --- | --- | --- |
| Boards | 16 (Main checked at 2400, its frame width) | 16 |
| Horizontal overflow | 0 | 0 |
| Text runs that overlap another element's text | 0 of 1,092 | 0 |
| Text under 11 px | 0 | 0 |
| Images that failed to load (32 image slots, 30 files) | 0 | 0 |
| Images without alt text | 0 | 0 |
| Controls without a name | 0 | 0 |
| Text contrast under 4.5:1 (every text run, against its painted background) | 0; lowest 4.89 (the shaded cells of the quarter table) | 0 |

All 49 board and width runs pass. Main at 2400 x 900: no overflow, no overlap, lowest contrast 5.7.

Markup: every element closed, every attribute quoted, one support.js line per file, no `{{` holes, no script in the
markup, no emoji. One em dash appears, inside a real Config talk title ("AI will upend your process—for the better").

## 3. Every number traced

`build_numbers.py` recomputes every number and every data-derived string the boards show into `numbers.json`
(83 keys, each with the rule that made it). `build_boards.py` writes boards only from that file. `check/summary.py`
pulls every number out of each board's visible text (765 at 1440 plus Main) and checks it against `numbers.json`:
0 unknown. The rule constants written in the copy (1.6 and 0.62 for the word colours, a minimum weight of 15, tiles of
10 or more, hollow under 20, the 50% and 80% contours, the HN bar's thresholds) are listed under `constants`; the
pooling cap (1,500), the Hacker News floor (150 points) and the membership thresholds (0.7, 0.8) are read from the
corpus and the codebook build. Item titles that contain numbers count as data. The check is lenient in one way: a number
that happens to appear inside any title would pass.

## 4. The lead's claim tested

`robustness.py`: the What Moved lists recomputed for windows ending Sep, Oct and Nov 2026 and minimum weights 10, 15
and 25 (9 runs). 11 of 16 rising and 6 of 9 falling phrases stay in their list in at least 5 runs; the six headline
phrases stay in 6 or more. Written into options.md.

## Not checked

- How the boards look (no screenshots): the page layouts were never seen, only measured.
- The real Claude Design canvas rendering (support.js, the canvas viewer): the lead publishes and looks.
- Phone boards at a real phone width: checked as a 390 px column inside a laptop viewport.
- Web fonts: the check used the installed copies of the same families, not Google Fonts.
