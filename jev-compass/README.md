# jev-compass

An optional free-text search for the map, called the compass. A visitor types a phrase or a sentence and gets rings
of related phrases with their works. The default page build leaves it out. Jev is a paid model API.

## What is in it

- `precompute.py`: for every phrase of the phrase map, the nearest 250 phrases by meaning and one Jev call that
  scores each of them (unrelated, neighbouring, same topic). It writes `compass.json`. The Jev calls cost money and
  run only with `--allow-paid` and a `JEV_API_KEY`. Its docstring lists the sub-commands.
- `compass.json`: the precomputed answers. The public repository does not carry it.
- `compass.js`: the compass in the browser. An ES module with no build step. It answers from `compass.json`.
- `worker/`: a small Cloudflare Worker that answers what the precompute cannot, a free sentence. `src/index.ts` is
  the Worker, `wrangler.jsonc` its config, `src/fixed.json` its vocabulary (written by `precompute.py fixed`; not
  in the public repository), `checks/live_test.py` the checks against a deployed Worker.
- `notes.md`: what was built and what was measured. Written while the project was private.
- `demo.html`, `index.html`, `demo-seed.png`: a demo page. Not in the public repository.

## What reads or runs it

- `atlas-v4/build.py --compass` copies `compass.js` and `compass.json` into the map page. Adding `--live` also turns
  on the Worker for whole sentences.
- `pipeline/parity.py` runs `precompute.py fixed --check` (part of `make check`). Without `compass.json` it says so
  and skips that step.

## Where to go next

- The trial this is based on: `research/jev-query/notes.md`.
- The page build and its flags: `atlas-v4/README.md`.
