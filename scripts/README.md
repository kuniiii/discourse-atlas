# scripts

The code that makes the data and the site. `corpus/` is the pipeline. `launch/` turns the map page into the public
site and checks it. The `Makefile` at the root runs both.

## corpus/: the pipeline, one script per stage (53 files)

- Fetch (`make fetch`, `make enrich`): `fetch_history.py`, `fetch_venues.py`, `fetch.py`, `fetch_podcasts.py`,
  `fetch_hn_text.py`. `fetch_spoken.py` runs only by hand (root `README.md`, section "Talks"). The `parse_*.py`
  files hold the parsing and touch no network.
- Build (`make build`, in order): `build_corpus.py`, `counts.py`, `build_phrases.py`, `embed_rich.py` (with the text
  from `rich_text.py`), `make_space.py`, `build_map.py`, `fix_stranded.py`, `build_currents.py`,
  `podcast_segments.py`. `phrase_candidates.py` and `phrase_review_prep.py` prepare the phrase review.
- Update (`make update`): `place_new.py` places new items on the frozen map.
- Guards: `names_guard.py`, `labels_check.py`, `idkeys.py`, `leak_guard.py`, `preflight.py`.
- Area config: `paths.py`, `sources.py`, `topic.py`, `window.py`, `sampling.py`, `adapters.py`. `stages.py` holds
  the generic stages that `make demo` runs.
- Paid steps (`make paid ALLOW_PAID=1`): `jev.py` (the client), `jev_ai_test.py`, `jev_contribution.py`.
- The rest are studies and audits that a build does not need. `corpus/README.md` lists the scripts with what each
  writes.

## launch/: the site and its checks (55 files)

- Site build: `build_site.py` (the whole site), `build_pages.mjs` (a page per place), `check_pages.py`, `scan.py`
  with `scan-waivers.json`, `netcheck.mjs`, `report.py`, and the files the site copies from `static/` and `fonts/`.
- Method page: `build_method.py` builds the page in `method/`, with pictures from `method_svg.py` and data from
  `method_figures.py`, `seed_stability.py` and `codebook_study.py`. `check_method.py` recomputes its facts with
  separate code.
- Picks and keys: `build_picks.mjs` writes `atlas-v4/picks.v1.json`, `build_keys.py` writes `atlas-v4/keys.v1.json`.
  `atlas_node.mjs` loads the page's model in Node for the `.mjs` scripts. `name_fit.mjs` scores each place's name.
- Share images and poster: `og.py` (the share cards), `poster.mjs` (the map's poster pictures), `check_poster.mjs`
  (`make poster-check`).
- Data checks: `check_links.py`, `check_repeats.py`, `check_stranded_after.py`, `check_pick_evidence.py`,
  `names_sample.py`, `data_date.py`, `data_checks_report.py`, `figure.py`, sharing `common.py`. They write into
  `launch-checks/` (local only).
- Tests: `picks.test.mjs`, `test_public_build.py`, `test_release.py`, `test_data_checks.py`. `make launch-check`
  runs them with the poster check, `atlas-v4/checks/recompute.py`, `check_method.py` and, when the site is built,
  `check_pages.py`.
- Release scan: `build_release.py`, `release_fields.py`, `release_scan.py` with `release-scan-waivers.json`,
  `repo_dryrun.py` with `repo-allowlist.txt`, `build_data_page.py`.

## The rest

- `net/polite.py`: the rate limiter every fetch goes through. Per-host gaps, a hard stop on 403.
- `context/`: `context_feed.py` and its prompt write the notes in `context/`. Local only.
- `assemble.py`: a helper that `atlas-v3/build.py` imports when it assembles its page.
- `export_public.py`: `make export DEST=...`. A narrow copy of the tree from an allow list, with a leak scan.

Where to go next: the root `README.md`, section "Run", for the order and the cost of each step.
