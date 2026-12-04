# AI canon atlas

Nine interactive design proposals over one corpus (1,359 AI Engineer talks, 2,591 HCI papers, 957 news items,
themes and currents grouped by a model), and a small site that gathers them. Built 30 Nov to 1 Dec 2026 from
`BRIEF.md`.

- Site on the shelf: https://private-shelf.invalid/pages/canon-atlas/
- Site as a Claude artifact (private): https://claude.ai/artifact/L5d4Us6gPbNtiZY63BLZc2
- The nine: shelf `canon-atlas-01` to `canon-atlas-09`; artifact links in `site/links.json`.

## How it was made

1. `research/`: inspiration (83 works, every link opened, log in `links-checked.tsv`), a data profile with the
   traps (`data-profile.md`), 20 directions, and the judge panel's pick of nine (`selection.md`, `selection.json`).
2. `data/derived/`: free local computation (TF-IDF, UMAP map, neighbours, terms, current shares), see its README.
3. The pilot (01) set the bar (`site/BAR.md`); the shared visual system is `site/system/` and `site/DESIGN.md`.
4. Each proposal: a builder, then a critic who did not build it (`review.md`, `scripts/verify/verify_NN.py`,
   `verify.txt`, `links-checked.tsv`), then a fixer. All nine verify with 0 mismatches.

## Rebuild one page

```
.venv/bin/python proposals/NN-slug/build.py
python3 scripts/assemble.py proposals/NN-slug     # writes index.html (shelf) and artifact.html (publish)
python3 scripts/lint_page.py proposals/NN-slug
.venv/bin/python scripts/verify/verify_NN.py      # independent recount from data/
```

The site: `.venv/bin/python site/build.py && python3 scripts/assemble.py site`. Screenshots come from a contact
sheet (`scripts/sheet.py`), because the box's browser guard allows 12 screenshots per session.
After changing a page, republish its `artifact.html` to the same artifact (pass its url from `site/links.json`).
