# atlas-v3

The page before `atlas-v4/`. It is not the app any more. It stays because its code still makes the page data and its
checks still recompute the numbers.

## What is in it

- `build.py`: reads the files in `corpus/` and the names in `areas/ai-discourse/labels/`. It computes what the page
  shows (positions, outlines, labels, time series, currents), checks every count against `corpus/counts.json`, and
  writes `data.json` and `index.html` here.
- `src/page.html`: the source of the v3 page. `build.py` assembles it with `system/atlas.css` and `system/atlas.js`
  into `index.html`.
- `checks/`: `recompute.py` recomputes every number the page shows with separate code, `cases.json` holds the fixed
  cases, `verify.mjs` holds the browser checks. See `checks/README.md`.
- `notes.md`: the working notes of this round. They were written while the project was private, so they use older
  names and describe states that no longer hold.
- `data.json`, `index.html`: built files. The public repository does not carry them; a full rebuild writes them.

## What runs it

- `make check`, `make page` and `make parity` run `pipeline/parity.py`. It runs `build.py`, then
  `checks/recompute.py`.
- `atlas-v4/build.py --data` imports `build.py` to make `atlas-v4/atlas.v1.json`.
- `make demo` runs `build.py` for another area (the `export` stage in `scripts/corpus/stages.py`).
- `make browser-check` runs `checks/verify.mjs`.
- The checks in `atlas-v4/checks/` read `checks/cases.json`.
- `tests/test_log_odds.py` tests the phrase log-odds functions in `build.py`.

## Where to go next

- The app: `atlas-v4/README.md`.
- The rounds before this one: `ARCHIVE.md` at the root.
