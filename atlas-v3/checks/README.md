# atlas-v3 checks

## The gates

A change to the page or its data is done when these pass.

| Check | What it proves | Run |
|---|---|---|
| `recompute.py` | Every number the page shows, recomputed in Python from `corpus/` and compared with what the page's own code computes: it runs `pure.mjs` (the page's pure block, between `PURE START` and `PURE END` in `src/page.html`, on `data.json` and the fixed cases in `cases.json`). `pipeline/parity.py` runs it. | `.venv/bin/python atlas-v3/checks/recompute.py` |
| `verify.mjs` | The page in a real Chrome at 1280 x 800: a list of states, each with its invariants (tag on the main piece, drawn = counted, no stale layer, ...). Exit 1 on any warning. | `node atlas-v3/checks/verify.mjs` |

`perf-gate.mjs` runs the page's self test, `recompute.py`, `verify.mjs` and the look compare in one go. The look
compare needs a saved look (below); `--skip look` leaves it out.

## Benchmarks (not gates)

`perf-look.mjs` (pixel compare against a saved look). `--save NAME` writes a look into `perf/look/NAME/` and
`--compare NAME` compares with it. No saved look is in the tree, so save one first. The other benchmarks (frame
times, canvas time, focus, zoom) and their results left the tree; `ARCHIVE.md` at the root lists them.

## Where the page comes from

Every browser check opens the page at `--url URL`, or `ATLAS_BASE_URL`, or else serves `atlas-v3/` itself on
`http://127.0.0.1:8765/` (`base.mjs`; the next free port when 8765 is taken). A Chrome on another machine
(`--cdp PORT`) needs a `--url` it can reach.

## Requirements

- Node 22 or later.
- agent-browser on the PATH (the npm package; the checks were run with 0.39.2, pinned in `package.json`); it
  drives a headless Chrome. `recompute.py` needs only the project's Python environment.

The screenshots and drafts of earlier rounds that `notes.md` links are not in this folder any more; `ARCHIVE.md` at
the root says how to get them back.
