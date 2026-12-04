# Map stability harness

One shared test for every alternative in `../BRIEF.md`. A method gives each item a membership over its groups; the
harness runs it through five perturbations, compares each run with a reference run, measures the groups' quality,
and writes `../results/NAME.json` and a PNG per level. Read-only on `corpus/`; everything it writes is under
`research/map-stability/`.

## Run

From the project folder, one heavy process at a time:

```
export OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2
nice -n 10 .venv/bin/python -I research/map-stability/harness/keys.py            # stable keys -> results/keys.json
nice -n 10 .venv/bin/python -I research/map-stability/harness/cache_inputs.py    # cached inputs for both versions
nice -n 10 .venv/bin/python -I research/map-stability/harness/run.py METHOD.py [--reps 3] [--suites S1,S2,S3,S4,S5] [--reuse] [--name NAME] [--no-plot]
nice -n 10 .venv/bin/python -I research/map-stability/harness/check_baseline.py  # baseline against map.json -> results/baseline_check.json
```

Each run is saved as `results/runs/NAME/RUN.npz` (keys, memberships, positions, time). `--reuse` loads saved runs
instead of fitting again, so you can change the metrics and rerun in seconds. `--suites none` runs only the
reference.

## Method interface

A method is one Python file:

```python
NAME = "short-name"                          # results/NAME.json
SUITES = ("S1", "S2", "S3", "S4", "S5")      # optional; a method with no fitting step can list ("S4", "S5")

def fit(ctx, seed, fit_ids):
    from harness.api import Result
    ...
    return {"region": Result(M=M, labels=None, none=None, xy=None)}   # or one Result (level "main")
```

- `ctx` is a `harness.data.Context`: the items to place, one row each (below).
- `seed` is an int: 42 for the reference, 1, 2, 3 in S1.
- `fit_ids` is an int array of the rows the method may fit on: the capped draw (every source, 1,500 arXiv papers,
  1,500 Hacker News stories, no preprints of venue papers). A method that fits on everything or does not fit may
  ignore it. S2 changes only this.
- `Result.M`: n x k float array, rows sum to 1 (the runner checks), one-hot for a hard method, row order = ctx rows.
- `Result.none`: the column index of a "none of these" group, if the method has one.
- `Result.labels`: k strings, optional; where None the runner labels each group by its top two phrases.
- `Result.xy`: n x 2 positions, optional; any scale (compared after Procrustes).

`methods/baseline.py` is a full example.

### What a Context holds

Per row: `ids` (corpus ids, which are NOT stable), `keys` (stable keys), `lens`, `stream` (talks, venue, arxiv, hn,
yc, podcasts), `source`, `source_group`, `venue`, `month` (YYYY-MM), `quarter`, `title`, `twin` (row of the venue
paper this preprint belongs to, -1 if none), `in_fit` (the capped draw), `pool_weight` (1,500 / stream size for
arXiv and HN, 0 for a preprint of a venue paper, 1 otherwise).

Inputs, computed once and cached in `cache/` for the two full versions (subsets compute them in memory in seconds):

| Name | What |
| --- | --- |
| `ctx.raw()` | bge-base-en-v1.5 vectors of the items' one line (float32), aligned to the rows |
| `ctx.embedding(fit)` | centred by lens on the fitted rows, then normalised, float64: the same arithmetic as `build_map.py --centre`. Pass `fit_ids` to follow a redraw |
| `ctx.emb` | `embedding(in_fit)` as float32: the canonical space |
| `ctx.pca50` | PCA-50 of `emb` (fitted on the `in_fit` rows) |
| `ctx.knn` | `(idx, sim)`: each row's 30 nearest rows by cosine on `emb`, self left out, nearest first |
| `ctx.knn_graph()` | the same as a symmetric scipy CSR matrix of cosine similarities |
| `ctx.X` | CSR, rows x kept phrases (binary); `ctx.phrase_keys`, `ctx.phrase_type`, `ctx.phrase_df`; `ctx.usable` marks topic, product and method phrases (build_map.py's "usable") |

`ctx.subset(rows, redraw=False)` gives a context of some rows only; `ctx.redraw(tag)` gives another capped draw.

## Stable keys (`data.stable_key`)

HN objectID (`hn:`), arXiv id (`arxiv:`), DOI lower-cased (`doi:`, venue papers including UIST, whose DOI is in
the url), YouTube id (`yt:`, talks), YC slug (`yc:`), podcast guid from the raw feed, matched by the episode's feed
title (`pod:`); the url only as a last resort (no item needs it). `keys.py` checks they are unique in both versions
and reports how items match.

## The suite

The reference run: now, seed 42, the corpus's own draw. Every other run is compared with it on the items both hold.

| Suite | Runs | What changes |
| --- | --- | --- |
| S1 seed | 3 | the method's seed: 1, 2, 3 |
| S2 draw | 3 | another 1,500 arXiv and 1,500 HN for the fit: `build_corpus.py`'s draw (quarter-balanced, largest remainder, seeded per stream and quarter) with seed strings `cap|STREAM|QUARTER|d1` (d2, d3) instead of `cap|STREAM|QUARTER`. Other items and the centring set stay; `ctx.embedding(fit_ids)` follows the draw |
| S3 resample | 3 | a random 90% of all items (numpy seeds 101 to 103); the fit set is the corpus's draw within the sample; the rest do not exist |
| S4 version | 1 | the snapshot before the chapter fix (`corpus/work/attic-2026-12-02/`): its items, vectors, phrases and draw |
| S5 growth | 1 | only items up to 2026-09 (15,520), with the draw made again on them as `build_corpus.py` would have on 30 Sep (a preprint whose venue paper is not yet in stands alone); the reference is the build on everything, so the comparison shows how much old items change when Oct and Nov arrive |
| S5k growth, draw kept | 1 | optional: the same items, keeping the corpus's draw within them (fewer than 1,500 per stream); separates growth from the redraw |

A method with no fitting step still runs S4 and S5.

## What each number means

Stability (`compare(A, B)` in `metrics.py`; A is the reference):

- `ari`, `nmi`: agreement of top-1 groups (argmax of the memberships), adjusted Rand index and normalised mutual
  information. 1 = the same partition.
- `tv`: groups of B are matched to A's by the Hungarian method on soft overlap (the sum over items of
  `M_A[i, g] * M_B[i, h]`). Then the mean over items of the total-variation distance between the two aligned
  membership vectors: 0 = every item has the same membership, 1 = no shared mass. An unmatched group keeps its own
  column, so mass in it counts as disagreement; "none" is matched to "none".
- `hungarian_overlap`: the matched soft overlap as a share of items.
- `jaccard06`: share of groups (A's and B's together, "none" left out) whose best partner on the other side holds
  60% or more of the same top-1 members (Jaccard on member sets). This is the rule the names guard uses to keep a
  name. `jaccard06_a`, `jaccard06_b`: each side alone.
- `disp_median`, `disp_p90`: positions only. B is aligned to A by Procrustes (shift, rotation or reflection,
  uniform scale); the median and 90th percentile distance an item moved, as a share of A's map width.
- `n_shared`: items both runs hold, matched by stable key.

Per suite the JSON keeps every run and the mean. `persistence` lists each reference group's best Jaccard partner,
averaged per suite, and the lowest over all runs: which groups hold and which do not.

Quality (`quality(run, ctx)`, on the reference run):

- `phrases` per group: top phrases by build_map.py's log-odds z (flat prior 0.5), on soft counts weighted by
  pool weight (`c[g, p] = sum_i M[i, g] * w_i * X[i, p]`), usable phrases with a count of 3 or more.
- `distinct_median`, `distinct_min`: per group the mean z of its top 5 phrases, median and lowest over groups.
  z grows with group size, so compare it between methods with similar k.
- `top3_coverage_median`, `_min`: per group the share of its weighted members that carry at least one of its top 3
  phrases. A rough "can a reader say what they share" number.
- `one_sided_max` and its stream: the largest share one source stream (talks, venue, arxiv, hn, yc, podcasts) holds
  in any group, pool-weighted (arXiv and HN count as 1,500 items each). `groups_75pct_one_stream` counts groups at
  75% or more. `one_sided_max_unweighted`: the same counting every work once, as `corpus/work/map_cap_check.json`
  does (that is where "89% Hacker News" comes from).
- `size_entropy`: entropy of the pool-weighted group masses over log k (1 = equal sizes); `size_min_share`,
  `size_max_share`.
- `unclear`: share of items whose top membership is under 0.5 (`unclear_w` pool-weighted). 0 for a hard method.
- `none_share`: mean membership in "none of these", and `none_top_share`, the share of items whose top is "none".

The PNG (`results/NAME-LEVEL.png`): the reference run's groups on the current map positions (`corpus/map.json`),
each item coloured by the membership-weighted mix of its groups' colours, each group labelled at its members'
median position; on the right, each item's top membership. It is a file for reading the result, not a page.

## Checks made

- `keys.py`: keys unique in both versions; `data.draw()` reproduces the corpus's `in_fit` and `pool_weight`
  exactly in both.
- `check_baseline.py`: the baseline with seed 42 and the corpus's draw reproduces `corpus/map.json`.
- `compare()` on synthetic runs: relabelled, reordered and rotated copies give ARI 1, TV 0, displacement 0; a
  0.7/0.3 soft copy of a hard run gives TV 0.3; a 0.2 "none" column gives TV 0.2.
- A throwaway soft method with a "none" column (similarity to six phrase anchors) ran through S4 and S5 and drew its
  PNG; its outputs were moved out of `results/`.

Installed in the venv and usable by methods: numpy, scipy, scikit-learn (with `sklearn.cluster.HDBSCAN`), umap-learn,
pynndescent, networkx (with Louvain), matplotlib, contourpy. Not installed: igraph, leidenalg, the hdbscan package,
pandas.

For hard groups `jaccard06_a` always equals `jaccard06_b`: at 0.6 a partner is the only one above 0.5 on either
side. They can differ for soft methods only through the top-1 sets.

## Baseline (2 Dec 2026, `results/baseline.json`)

`check_baseline.py`: with seed 42 and the corpus's draw, the baseline reproduces `corpus/map.json` (ARI 1.0, the
same group numbers, positions identical to 4 decimals, regions and clusters), and on the snapshot it reproduces the
snapshot's `map.json` the same way. Its S4 run against the reference gives region ARI 0.746 and cluster ARI 0.709,
the figures recorded for the chapter fix (`corpus/work/chapter-fix-2026-12-02/map_sensitivity.json`).

Means over the runs of each suite (S4, S5, S5k are one run each):

| Level | Suite | ARI | NMI | TV | Jaccard 0.6 | Median move | Runs (ARI) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 14 regions | S1 seed | 0.675 | 0.790 | 0.236 | 0.643 | 0.030 | 0.669, 0.704, 0.653 |
| | S2 draw | 0.546 | 0.651 | 0.323 | 0.476 | 0.068 | 0.601, 0.499, 0.538 |
| | S3 90% | 0.624 | 0.731 | 0.266 | 0.643 | 0.050 | 0.555, 0.674, 0.642 |
| | S4 version | 0.746 | 0.830 | 0.174 | 0.714 | 0.021 | |
| | S5 growth | 0.613 | 0.711 | 0.257 | 0.643 | 0.051 | |
| | S5k growth, draw kept | 0.630 | 0.745 | 0.265 | 0.571 | 0.063 | |
| 64 clusters | S1 seed | 0.726 | 0.866 | 0.214 | 0.662 | 0.030 | 0.731, 0.726, 0.721 |
| | S2 draw | 0.514 | 0.724 | 0.368 | 0.333 | 0.068 | 0.537, 0.508, 0.497 |
| | S3 90% | 0.619 | 0.802 | 0.291 | 0.479 | 0.050 | 0.638, 0.606, 0.612 |
| | S4 version | 0.709 | 0.862 | 0.203 | 0.688 | 0.021 | |
| | S5 growth | 0.584 | 0.781 | 0.308 | 0.453 | 0.051 | |
| | S5k growth, draw kept | 0.639 | 0.811 | 0.285 | 0.516 | 0.063 | |

Median move is the 2D layout (the same for both levels). Quality of the reference: regions distinct_median 13.67,
top3_coverage_median 0.349, one_sided_max 0.75 (YC, pool-weighted) and 0.886 unweighted (HN, the "89%"), size
entropy 0.974, unclear 0 (hard). Clusters: distinct_median 9.91, top3_coverage_median 0.425 (min 0.048),
one_sided_max 0.894 (HN), 6 clusters 75% or more one stream, size entropy 0.968.

Persistence: 3 of 14 regions ("ai agent, coding agent", "virtual reality, gesture", "robot, vehicle") and 8 of 64
clusters keep a partner at Jaccard 0.6 in every one of the 12 runs. Region 3 ("ai native, law firm", 357 items) is
the least stable (mean best Jaccard 0.19 under S1).

Between the snapshot and now, the inputs to the map differ in 13 fitted rows: 11 podcast vectors changed and 2
podcasts were swapped; no matched item changed its `in_fit` (the 17 Hacker News id shifts kept the sort order
within each quarter, so the seeded draw picked the same stories). The seed alone (S1, region ARI 0.65 to 0.70)
moves the regions more than that version change did (0.746).

Run times (one fit, regions and clusters together, 2 threads, nice 10, shared box): 85 s for the first, then 40 to
73 s; the whole suite (12 fits after the reference, 572 s of fitting) took 9 min 45 s of wall time.
