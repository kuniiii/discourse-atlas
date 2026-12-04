# Alternative E: only the granularity the data supports

2 Dec 2026. Every number here comes from code in this folder or the shared harness. Figures:
`stability-summary.png` (the whole picture), `stability-curve.png` (cosine and fuzzy graphs side by side),
`../../results/E-persistent-granularity-supported.png` and `-k14.png` (the groups on the current map).

## Answer first

- **No hard partition of this corpus reaches ARI 0.9 between runs, at any granularity.** I tried 2 to 92 groups,
  two graphs, Louvain and HDBSCAN. One Louvain fit per run never passes 0.73 against the reference, and the worst
  pair of runs never passes 0.55. Even the split into 2 groups agrees at only 0.47 to 0.60.
- **The best level is about 7 regions.** That is a Louvain ensemble (16 refits per fit) at resolution 0.6. Over all
  items its ARI is 0.72 to 0.86 across the suites, against 0.55 to 0.75 for the baseline's 14 regions. All 7 groups
  keep a partner at Jaccard 0.6 in at least 10 of 12 runs. Coarser levels (4 or 5 groups) are no more stable. The
  agreement curve has no plateau that marks a "natural" number of groups.
- **ARI 0.9 holds only for a confident core.** About two thirds of items (pool-weighted 0.61 to 0.71) have a
  membership of 0.5 or more in both runs. Among them the 7 regions agree at ARI 0.95 to 0.99 in every suite. The
  other third truly sits between regions: they change group when the fit changes.
- **Verdict:** E gives an honest picture: 7 broad regions, a stable core, and a measured band between them. It
  does not give 14 regions that keep their identity. It moves the problem rather than solving it: the cut is
  replaced by a resolution and a confidence threshold, and both are still choices. What E contributes is evidence:
  the data does not settle the boundaries, so a frame from outside the data (A or B) is the real fix for identity.
  E's 7 cores could seed that frame.

## The method in plain words

1. Link every fitted item (the capped draw of 8,912) to its 30 nearest fitted items by cosine, in the same
   centred embedding the map uses. That gives a graph. There is no UMAP and no 2D step.
2. Find communities in that graph with Louvain (networkx). One "resolution" number sets how fine they are, so the
   number of groups comes out of the fit rather than being fixed.
3. Do that 16 times: once on the whole graph and 15 times on random 90% subgraphs, each with its own seed. A
   left-out item takes the majority of its neighbours. The refit that agrees best with the others is the anchor.
4. Membership: in each refit, every item gets the weighted share of its 15 nearest fitted items' groups. The
   refits are aligned to the anchor, and the memberships are averaged. Mass in a refit group with no anchor
   partner (Jaccard under 0.5) goes to "none". So an item's vector says how often, and how strongly, the refits
   put it in each group. This is the co-assignment soft membership.
5. Levels: "supported" at resolution 0.6 (7 groups on the reference; 6 to 8 over the 13 fits, 7 in 11 of them).
   "k14" at resolution 1.0 for comparison (12 to 14 groups). "-persistent" versions drop every group that fails
   Jaccard 0.6 in 80% of the refits.

## Step 1: which granularity holds? (explore.py, explore_hdbscan.py, core_share.py)

These runs use one Louvain fit per run, at 16 resolutions. There are 11 runs against the reference: Louvain seeds
1 to 3, five other draws, and three 90% samples.

| Resolution | k ref | k range | ARI S1 / S2 / S3 | Pair ARI mean / min | Groups at J 0.6 in 80% of runs | Items with a stable home (90% of runs, pool-weighted) |
| ---: | ---: | --- | --- | --- | --- | ---: |
| 0.3 | 2 | 2 | 0.475 / 0.596 / 0.568 | 0.464 / -0.045 | 2 of 2 | 0.717 |
| 0.35 | 3 | 2-4 | 0.553 / 0.556 / 0.598 | 0.538 / 0.338 | 3 of 3 | 0.641 |
| 0.45 | 5 | 4-5 | 0.622 / 0.557 / 0.657 | 0.569 / 0.381 | 2 of 5 | 0.565 |
| 0.6 | 7 | 6-8 | 0.649 / 0.577 / 0.662 | 0.559 / 0.347 | 5 of 7 | 0.503 |
| 0.7 | 9 | 8-9 | 0.651 / 0.602 / 0.636 | 0.585 / 0.439 | 5 of 9 | 0.527 |
| 1.0 | 14 | 12-15 | 0.664 / 0.528 / 0.614 | 0.534 / 0.412 | 5 of 14 | 0.419 |
| 1.5 | 24 | 21-27 | 0.689 / 0.558 / 0.629 | 0.557 / 0.466 | 6 of 24 | 0.470 |
| 3.0 | 47 | 43-50 | 0.727 / 0.586 / 0.663 | 0.619 / 0.549 | 19 of 47 | 0.505 |
| 4.5 | 69 | 60-69 | 0.699 / 0.568 / 0.655 | 0.602 / 0.527 | 26 of 69 | 0.509 |

(The full table, 16 resolutions with every group's persistence and phrases, is `explore-cos.json`; stable homes
are in `core-cos.json`.)

- **Fuzzy graph** (UMAP's own locally scaled graph, `explore-fuzzy.json`): worse everywhere. ARI is 0.17 to 0.65,
  and at most 17 of 92 groups persist.
- **HDBSCAN on the baseline's 10D UMAP** (`explore_hdbscan.json`): it calls 34 to 46% of items noise. On the items
  both runs place, it agrees at 0.79 to 0.99 under the UMAP seed, but only 0.75 to 0.82 under another draw. The
  condensed tree at min cluster size 200 has 18 clusters and 10 leaves. sklearn has no membership vectors, so I
  rebuilt the tree from its private helper and computed stability by hand.
- **Groups that recur as persistent at most levels:** "virtual reality, gesture", "robot, vehicle", "llm, language model",
  "claude code, mcp", "patient, health", "student, education". At 47 groups, 19 persist. These are the islands.
  Everything else is a continuum that each fit cuts differently.
- **Louvain's own seed** on the same graph (S1) moves the partition about as much as UMAP's seed moves the
  baseline (0.66 against 0.675 at 14 groups). Most of the instability at a fixed granularity is the algorithm
  choosing among near-equal cuts of a continuum. That is why the ensemble helps.

## Step 2: the harness, next to the baseline

Means per suite (S4, S5, S5k are one run each). Baseline rows are from `results/baseline.json`. `tables.md` has
every variant.

**ARI (all items, top-1)**

| Method | k | S1 | S2 | S3 | S4 | S5 | S5k |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline, 14 regions | 14 | 0.675 | 0.546 | 0.624 | 0.746 | 0.613 | 0.630 |
| **E supported (res 0.6, ensemble)** | 7 | **0.831** | **0.721** | **0.785** | **0.861** | **0.733** | **0.760** |
| E k14 (res 1.0, ensemble) | 12 | 0.669 | 0.469 | 0.616 | 0.808 | 0.589 | 0.539 |
| E res 0.45, ensemble | 5 | 0.791 | 0.696 | 0.779 | 0.796 | 0.792 | 0.726 |
| E res 0.35, ensemble | 4 | 0.674 | 0.608 | 0.684 | 0.669 | 0.642 | 0.343 |
| E res 0.6, one Louvain | 7 | 0.678 | 0.581 | 0.657 | 0.924 | 0.484 | 0.699 |
| E supported, persistent cut | 1 | 0.128 | 0.060 | 0.127 | 0.359 | -0.117 | -0.128 |
| HDBSCAN eom 400 on UMAP 10D | 5 | 0.735 | 0.400 | 0.577 | 0.733 | 0.289 | 0.499 |
| HDBSCAN leaf 200 on UMAP 10D | 10 | 0.669 | 0.411 | 0.580 | 0.669 | 0.416 | 0.509 |
| Baseline, 64 clusters | 64 | 0.726 | 0.514 | 0.619 | 0.709 | 0.584 | 0.639 |

**NMI, TV, Jaccard 0.6** (supported against the baseline's 14 regions)

| Suite | NMI E / base | TV E / base | Jaccard 0.6 E / base |
| --- | --- | --- | --- |
| S1 seed | 0.809 / 0.790 | 0.127 / 0.236 | 1.000 / 0.643 |
| S2 draw | 0.691 / 0.651 | 0.208 / 0.323 | 0.812 / 0.476 |
| S3 90% | 0.762 / 0.731 | 0.169 / 0.266 | 1.000 / 0.643 |
| S4 version | 0.840 / 0.830 | 0.105 / 0.174 | 1.000 / 0.714 |
| S5 growth | 0.722 / 0.711 | 0.195 / 0.257 | 0.857 / 0.643 |
| S5k growth, draw kept | 0.727 / 0.745 | 0.161 / 0.265 | 1.000 / 0.571 |

At k14 (res 1.0) the ensemble gives NMI 0.624 to 0.841, TV 0.106 to 0.267 and Jaccard 0.6 from 0.613 to 0.800.
That is about the baseline on ARI, with lower TV. Move (Procrustes) is empty: E makes no 2D layout.

**Confident core and soft shape** (`analyze.py`; pool-weighted; core = top membership 0.5 or more in both runs,
"none" left out)

| Method | k | top ≥ 0.8 | 0.5 to 0.8 | under 0.5 | two groups ≥ 0.25 | core ARI S1 / S2 / S3 / S4 / S5 / S5k | core share | groups at J 0.6 in 75% of 12 runs |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |
| E supported | 7 | 0.244 | 0.494 | 0.263 | 0.185 | 0.987 / 0.951 / 0.974 / 0.990 / 0.978 / 0.982 | 0.61-0.71 | 7 of 7 |
| E k14 | 12 | 0.202 | 0.462 | 0.336 | 0.122 | 0.993 / 0.976 / 0.987 / 0.999 / 0.990 / 0.993 | 0.45-0.58 | 7 of 12 |
| E res 0.6, one Louvain | 7 | 0.706 | 0.262 | 0.032 | 0.084 | 0.714 / 0.637 / 0.700 / 0.935 / 0.515 / 0.735 | 0.95-0.96 | 5 of 7 |
| HDBSCAN leaf 200 | 10 | 0.610 | 0.348 | 0.042 | 0.013 | 0.991 / 0.832 / 0.910 / 0.998 / 0.704 / 0.802 | 0.43-0.49 | 5 of 10 |
| Baseline, 14 regions | 14 | 1.000 | 0 | 0 | 0 | same as its ARI (hard) | 1.00 | 6 of 14 |

- **One-sided check.** Take items confident in the reference only, whatever the other run says. For E supported,
  94 to 99% of them land in the matched group (ARI 0.89 to 0.98). So the core is not only selected for agreement
  after the fact.
- **Single fit against the ensemble.** A single Louvain fit with neighbour-vote membership calls 96% of items
  confident, but its core agrees at only 0.64 to 0.74. The ensemble's averaged co-assignment is what tells the
  wandering items apart.

## Quality (reference run)

| | E supported (7) | E k14 (12) | Baseline regions (14) |
| --- | ---: | ---: | ---: |
| distinct_median (z grows with group size) | 11.75 | 10.19 | 13.67 |
| top3_coverage_median | 0.311 | 0.295 | 0.349 |
| one_sided_max, pool-weighted | 0.576 (venue) | 0.580 (venue) | 0.75 (yc) |
| one_sided_max, unweighted | 0.601 (hn) | 0.768 (hn) | 0.886 (hn) |
| groups at 75% or more one stream | 0 | 0 | 1 |
| size_entropy | 0.920 | 0.939 | 0.974 |
| unclear (top under 0.5), items / pool-weighted | 0.288 / 0.263 | 0.367 / 0.336 | 0 |
| none_share (mean mass) / top is none | 0.160 / 0.003 | 0.214 / 0.168 | none |

The 7 regions are the following. Share is the pool-weighted top-1 share; runs is how many of 12 runs keep a
partner at Jaccard 0.6.

| Region | Share | Runs |
| --- | ---: | ---: |
| "ai agent, ai native" | 0.28 | 12 |
| "virtual reality, gesture" | 0.17 | 12 |
| "claude code, claude" | 0.16 | 11 |
| "chatbot, patient" | 0.14 | 10 |
| "llm, language model" | 0.13 | 11 |
| "generative ai, student" | 0.09 | 10 |
| "robot, vehicle" | 0.02 | 11 |

The biggest region is broad, and the names are less sharp than the baseline's (coverage 0.31 against 0.35). No
region is one-sided: the 89% Hacker News region is gone, because a broad region mixes streams.

At k14 two of the 12 groups are ghosts: "video, visualization" has 8 top-1 items and "voice agent, speech" has 0.
Their mass is spread across others, a sign that 12 to 14 is past what the data holds.

## What a reader would see on the map

- Seven broad regions, coloured by blended membership. See `results/E-persistent-granularity-supported.png`.
- **Boundaries are gradients, not lines.** About a quarter of items sit under 0.5 and show as pale, mixed colour.
  About 18% of items have two regions at 0.25 or more each, so they show as visibly shared.
- **"None" is never a place.** No item has half its mass in none at the chosen level. None shows as overall
  paleness. I did not measure where on the map that paleness sits; the PNG suggests the middle, between the
  agent, chatbot and LLM regions.
- **Dense islands stay saturated:** VR and sensing, robots, the LLM core, Claude Code and coding agents.
- **The page can say how sure it is:** "this item is 0.62 'llm, language model' and 0.28 'claude code'".
- E has no layout of its own. Positions still come from the current UMAP map, or from any other layout.

## Cost

- **Money:** none. No outside requests, no pip installs.
- **One fit (both levels, 16 refits each, 2 threads, nice 10):** 80 to 105 s; the reference took 104 s. The whole
  harness suite (13 fits) took about 20 minutes. The baseline needs 40 to 85 s per fit.
- **One Louvain fit at one resolution:** about 3.5 s. A fit with one Louvain per level: 10 to 12 s.
- **Exploration:** 12 runs at 16 resolutions, about 55 s per run per graph, 11 minutes for each graph.
- **HDBSCAN route:** about 20 to 40 s per fit (the UMAP 10D dominates).
- **Memory:** under the 4 GB cap throughout. The graph is sparse (8,912 nodes, 30 neighbours). No dense n x n
  matrix was built.

## When the corpus grows each month

- The resolution is fixed, so the number of regions is an outcome: 6 to 8 at 0.6 across all 13 fits. A new month
  can add or merge a region, and a dashboard has to be ready for that.
- **S5 (fit on items to September, compared with the fit on everything):** ARI 0.733 against the baseline's
  0.613, and the core agrees at 0.978. But "claude code, claude" lost its partner in S5 (best Jaccard 0.08). In the
  September-only fit that region did not exist as a separate group, because much of it arrived in October and
  November. That is real growth, and E reports it honestly. It also means that "grew this quarter" can become
  "appeared this quarter", and the region's name changes when that happens.
- **Identity across editions needs a matching step** (Hungarian on shared items, as the harness does) plus a rule
  for births and deaths. E itself has no identity beyond "the group that overlaps most".

## What it cannot do

- It cannot give 14 (or 64) trusted regions. Past about 7, groups thin out into ghosts and the core shrinks to half.
- It cannot fix boundaries. A third of items move between runs, and that is a property of the data, not of the
  method.
- Persistence thresholds bring the cliff back. Dissolving groups that fail "Jaccard 0.6 in 80% of refits"
  produced 1 of 7 survivors in one fit and 4 of 7 in another. The ARI of that variant fell to between -0.13 and 0.36.
- It makes no layout and does not touch the 2D question.
- The resolution (0.6) was chosen after seeing the curve. It is the peak of a curve with no plateau, so it is still
  a choice and should be presented as one.
- Names are model labels (top phrases). The broad "ai agent, ai native" region is harder to name than a 14-way cut.

## Verdict against BRIEF.md's first principles

1. **Identity: partly.** The 7 regions persist (7 of 7 at Jaccard 0.6 in at least 75% of runs, against 6 of 14
   for the baseline), and the confident core is stable at 0.95 to 0.99. Whole-item ARI is still 0.72 to 0.86.
   Growth can create a region (Claude Code), and identity across editions still needs matching. Better than the
   baseline, but not identity by definition.
2. **Nameable: weaker.** Fewer, broader groups; coverage 0.31 against 0.35.
3. **Graded membership: yes, and it means something.** The co-assignment vector separates the wandering third
   from the stable two thirds. Neighbour-vote soft membership on a single fit does not.
4. **Honest choice: half.** E can say "the data holds about 7 regions and a third of items between them", which
   is a true and useful sentence for an opinionated map. But the resolution and the 0.5 threshold are choices, and
   no level is singled out by the data.

So E mostly moves the problem. Its lasting value is the measurement. It shows that the boundaries at 14 are not in
the data, which supports fixing the frame outside the data (A or B). E's 7 regions, or its persistent islands at
finer levels, would be good candidates to write that frame from, with E's co-assignment as a check on each edition.

## What I did not test

- **Leiden:** igraph and leidenalg are not installed, and I did not install them. Leiden guarantees connected
  communities and might cut S1 noise further. Louvain from networkx was enough to answer the question.
- **HDBSCAN soft clustering:** the hdbscan package's membership vectors and GLOSH are not available in sklearn.
  The HDBSCAN route's soft membership is a neighbour vote with noise as "none".
- **Persistence across resolutions:** I did not try a multi-scale hierarchy that keeps each group at its own most
  stable resolution (HDBSCAN's idea, applied to Louvain levels).
- **Sample size:** only 3 replicates per suite, and the exploration used 11 runs. The S4, S5 and S5k numbers are
  single runs.
- **Ensemble size:** I did not tune the number of refits (16) or the subgraph share (90%).
- **Pool weights:** the exploration's Jaccard and the harness's Jaccard are unweighted. analyze.py's persistence
  is pool-weighted. These differ slightly (for example, robot/vehicle has min_all 0.11 unweighted, but a partner
  in 11 of 12 runs weighted).
- **Earlier crashed run:** `common.py`, `method.py` and `explore_hdbscan.py` came from it and were reused after
  reading. Its labels were lost, and the exploration was rerun with checkpoints (work/explore/). Its log is
  work/explore-crashed-run.log.

## Files

- `common.py`: the graph, Louvain, neighbour placement and alignment.
- `explore.py`, `explore_hdbscan.py`, `core_share.py`: step 1. Outputs: `explore-cos.json`, `explore-fuzzy.json`,
  `explore_hdbscan.json`, `core-cos.json`.
- `method.py`: the harness method. Set the levels with `E_LEVELS`; `E_REFITS=1` gives the single-fit variant.
  `method_hdbscan.py` is the HDBSCAN route.
- `analyze.py`: core agreement, soft shape and weighted persistence. Outputs: `analyze-*.json`.
- `tables.py`, which writes `tables.md`.
- `plot_explore.py` (stability-curve.png) and `plot_summary.py` (stability-summary.png).
- Results:
  - `../../results/E-persistent-granularity.json` with PNGs for supported, k14 and both persistent levels.
  - Variants: `-coarse`, `-single` and `-hdbscan`, each a JSON with PNGs.
  - Runs are saved in `../../results/runs/E-persistent-granularity*/`.
- Logs: work/*.log.
