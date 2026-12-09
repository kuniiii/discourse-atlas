# Archive

Earlier rounds of the page and finished one-off experiments are not in the working tree. They are still in the git
history. This file says what left, when, and how to get a file back.

The live parts are listed in `README.md`.

## Left on 9 Dec 2026 (222 files)

| Was at | Files | What it was |
|---|---|---|
| `atlas/` | 15 | The round-1 page: builder, source, checks, review notes |
| `atlas-v2/` | 10 | The round-2 page: builder, source, checks, notes |
| `site/` | 9 | The round-1 start page with its builder and design notes. `site/system/` moved, see below |
| `attic/code/` | 102 | Code set aside on 4 Dec: the round-1 scripts (14), their checks in `scripts/verify/` (9), the map-stability study code (77), two earlier copies of pipeline scripts |
| `corpus/page/` | 6 | The round-1 corpus page and its builder |
| `deploy/public/` | 4 | The build script of the first preview site. That site showed the round-1 page |
| `morning/` | 1 | One status page from 3 Dec |
| `NOTES-round1.md` | 1 | Working notes of round 1 |
| `atlas-v3/checks/` | 6 | Speed and zoom benchmarks (`perf.mjs`, `perf-ops.mjs`, `focus-bench.mjs`, `focus-story.mjs`, `zoom-bench.html`) and one stored self-test result |
| `research/` | 40 | Study files whose results are written up elsewhere: `data-profile.md`, `directions.md`, `hackertube.md`, `inspiration.md`, `selection.md`, `selection.json`, two link-check tables, `podcasts-2026-12-05/` (13), the scripts and outputs in `podcast-segments/` (11), `map-stability/BRIEF.md`, `map-stability/alternatives/` (5), `map-stability/harness/README.md` |
| `scripts/` | 4 | `common.py`, `lint_page.py`, `sheet.py`, `check_research_links.py`: helpers that only the round-1 pages used |
| `scripts/launch/` | 11 | One-off helpers and their outputs: `fresh_candidates.mjs`, `fresh_pairs_eval.mjs`, `og_sheet.mjs`, `og_sheet.py`, `perf.mjs`, `perf-log.json`, `picks_preview.mjs`, `picks-preview/`, `reader_sample.mjs`, `reader-test.json`, `serve.mjs` |

Moved, not archived: `site/system/atlas.css` and `site/system/atlas.js` are now in `atlas-v3/system/`. The round-3
builder reads them, and that builder still makes the page data.

The notes of the studies stay in `research/`: `podcast-segments/notes.md`, `podcasts-2026-12-05.md`,
`map-stability/codebook/`. The rich-space study (the text model and transform tests the Methodology page cites) is back in
`research/rich-space/` with its scripts and results.

## Left on 8 Dec 2026 (1,257 files)

| Was at | Files | What it was |
|---|---|---|
| `design/` | 280 | Design rounds: boards, mockups, pictures |
| `proposals/` | 92 | Earlier page proposals |
| `sketches/` | 24 | Early sketches |
| `atlas-v4-spike/` | 36 | The first trial of the round-4 renderer |
| `atlas-v3/checks/` | 423 | Stored speed runs (399 files in `perf/`), screenshots, drafts |
| `research/` | 402 | Pictures, built pages and one-off scripts in nine study subfolders. The notes stayed |

## Get a file back

In any clone, find the commit that removed a path and take the path from the commit before it:

```sh
git log --diff-filter=D --format=%H -1 -- atlas/build.py
git checkout <that commit>^ -- atlas/build.py
```

This works for a folder too (`-- atlas/`). To see everything that ever left the tree:

```sh
git log --diff-filter=D --name-only --format='%h %ad %s' --date=short
```

The maintainer's working repository also has two tags, set just before each move: `archive-2026-12-08` and
`archive-2026-12-09`. With a tag at hand:

```sh
git ls-tree -r --name-only archive-2026-12-09 -- atlas/
git checkout archive-2026-12-09 -- atlas/
```

The tags are not in the public repository. Some archived files were never in it either: built pages, page data
files, pictures, `corpus/page/`, `deploy/public/`, `morning/` and `NOTES-round1.md`. Those are only in the tagged
trees.
