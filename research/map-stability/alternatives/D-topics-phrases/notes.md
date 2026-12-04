# D. Mixed membership over phrases (2 Dec 2026)

Every number here comes from code in this folder or the harness, run on the box. Results:
`results/D-topics-phrases.json` and its PNGs (main), plus the variants `-binary`, `-lda`, `-draw`, `-randinit`,
`-umap`. Extras: `analysis.json`, `s4_inputs.json`, `frozen_growth2.json`, `reader_view.json`,
`runs/layout-region.png`, `runs/layout-cluster.png`.

## Method in plain words

- Take the items by usable-phrase matrix (4,104 kept phrases, binary), weight it by tf-idf (idf pool-weighted), make
  each row unit length.
- Fit NMF (NNDSVD init, coordinate descent, no shuffling) with 14 topics, and separately with 64. Every item with a
  pool weight above 0 is in the fit, each row weighted by its pool weight. No random draw is needed.
- A topic is a weighted phrase set (a row of H). An item's membership is the share of its phrase mass each topic
  explains. Items are mixtures by construction.
- Thin items: the own membership is blended with the similarity-weighted mean of its 30 embedding neighbours,
  own weight n / (n + 2) for n usable phrases. Items with no phrase take only the neighbours. A preprint takes its
  venue paper's membership.
- 2D: one anchor per topic (classical MDS then stress majorisation on the topics' embedding centroids, deterministic).
  An item sits at the membership-weighted mean of anchors plus a small offset from its own embedding.
- Variants: binary weighting instead of tf-idf; LDA (sklearn, batch, 40 iterations); fit on the capped draw (for a
  fair S2); random init (for a fair S1); UMAP of the mixtures as the layout.

## Suite, next to the baseline (mean of runs)

| Level | Suite | Baseline ARI | D ARI | D binary ARI | D LDA ARI | Baseline TV | D TV | Baseline Jacc 0.6 | D Jacc 0.6 | Baseline move | D move |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 14 | S1 seed | 0.675 | 0.906 (1.000, 0.718, 1.000) | 1.000 | 0.171 | 0.236 | 0.041 | 0.643 | 0.952 | 0.029 | 0.020 |
| 14 | S2 draw | 0.546 | 1.000 (no draw used) | | | 0.323 | 0.000 | 0.476 | 1.000 | 0.068 | 0.000 |
| 14 | S2 draw, D fitted on the draw | 0.546 | 0.630 | | | 0.323 | 0.195 | 0.476 | 0.714 | 0.068 | 0.115 |
| 14 | S3 90% | 0.624 | 0.809 | 0.852 | 0.224 | 0.266 | 0.090 | 0.643 | 0.905 | 0.050 | 0.071 |
| 14 | S4 version | 0.746 | 0.712 | 0.619 | 0.168 | 0.174 | 0.148 | 0.714 | 0.786 | 0.021 | 0.105 |
| 14 | S5 growth | 0.613 | 0.917 | 0.883 | 0.262 | 0.257 | 0.035 | 0.643 | 1.000 | 0.051 | 0.013 |
| 14 | S5k growth, draw kept | 0.630 | 0.703 | | | 0.265 | 0.136 | 0.571 | 0.857 | 0.063 | 0.059 |
| 64 | S1 seed | 0.726 | 0.730 | 0.821 | 0.159 | 0.214 | 0.095 | 0.661 | 0.896 | 0.029 | 0.040 |
| 64 | S2 draw | 0.514 | 1.000 (no draw used) | | | 0.368 | 0.000 | 0.333 | 1.000 | 0.068 | 0.000 |
| 64 | S2, D fitted on the draw | 0.514 | 0.554 | | | 0.368 | 0.198 | 0.333 | 0.609 | 0.068 | 0.144 |
| 64 | S3 90% | 0.619 | 0.687 | 0.730 | 0.151 | 0.291 | 0.137 | 0.479 | 0.849 | 0.050 | 0.066 |
| 64 | S4 version | 0.709 | 0.698 | 0.663 | 0.130 | 0.203 | 0.112 | 0.688 | 0.875 | 0.021 | 0.064 |
| 64 | S5 growth | 0.584 | 0.660 | 0.676 | 0.163 | 0.308 | 0.141 | 0.453 | 0.812 | 0.051 | 0.125 |
| 64 | S5k | 0.639 | 0.726 | | | 0.285 | 0.105 | 0.516 | 0.891 | 0.063 | 0.119 |

- Random init instead of NNDSVD (S1): regions ARI 0.723 (0.888, 0.777, 0.504), clusters 0.667.
- UMAP of the mixtures as layout (regions): move S1 0.039, S3 0.069, S4 0.156, S5 0.045. Worse than anchors.
- Persistence (Jaccard 0.6 in every run): D 7 of 14 regions and 33 of 64 clusters; baseline 3 of 14 and 8 of 64.
  D binary 11 of 14 and 43 of 64 (it ran S1, S3, S4, S5 only, so fewer runs to fail).
- Topics as phrase sets: matched H rows keep cosine 0.998 to 1.0 (median) in every run; median top-10-phrase
  Jaccard 0.67 to 1.0 for regions.

Read TV with care: soft memberships lower TV by themselves (a diffuse item can only move so far). ARI on top-1 and
Jaccard on top-1 members are the fairer comparison.

### Two findings that change the reading

1. **NNDSVD is not deterministic in sklearn 1.9.1.** It calls a randomized SVD seeded by `random_state`. Seeds 1
   and 3 land on the reference solution, seed 2 on another (ARI 0.718). So the tf-idf NMF has near-tied optima.
   Binary weighting landed on one optimum for all three seeds (ARI 1.000).
2. **S4 is a real input change for a phrase method.** The chapter fix changed the usable-phrase set of 916 matched
   items (669 talks; 9.1% of pool weight), and 80 phrases left the kept set. Refitting on that moves the regions
   (ARI 0.712). Freezing the topics instead (fit on the snapshot, place now's items with the snapshot's H and idf):
   ARI 0.981, TV 0.010, 151 items change top region (clusters 0.969, 339 items).

### Growth with a frozen frame

Topics and idf fitted once on items up to 2026-09, then old items placed before and after Oct and Nov arrive:
regions ARI 0.958, TV 0.020 (99th percentile 0.24), 285 of 15,520 items change top region; clusters ARI 0.945, 497
items. The only paths are the neighbour blend and preprints whose venue paper arrived. Of Oct and Nov phrase links,
2.9% fall on 154 phrases below the floor in September; 207 of 1,447 new items carry one.

## Quality (reference run)

| | Baseline 14 | D 14 | D binary 14 | D LDA 14 | Baseline 64 | D 64 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| distinct median (min) | 13.67 (8.33) | 11.68 (7.87) | 12.10 (8.78) | 10.41 (5.26) | 9.91 (2.48) | 9.23 (4.15) |
| top-3 coverage median (min) | 0.349 (0.203) | 0.496 (0.313) | 0.489 (0.347) | 0.258 (0.14) | 0.425 (0.048) | 0.542 (0.335) |
| NPMI of top-10 log-odds phrases, median | 0.071 | 0.119 | 0.087 | 0.150 | 0.047 | 0.131 |
| one-sided max, pool-weighted | 0.75 YC | 0.631 YC | 0.569 venue | 0.547 venue | 0.894 HN | 0.727 YC |
| one-sided max, unweighted | 0.886 HN | 0.784 HN | 0.718 HN | 0.522 arXiv | 0.964 HN | 0.825 HN |
| groups 75%+ one stream | 1 | 0 | 0 | 0 | 6 | 0 |
| size entropy | 0.974 | 0.843 | 0.964 | 0.988 | 0.968 | 0.981 |
| largest group's mass | 0.107 | 0.265 | 0.164 | 0.117 | 0.038 | 0.050 |
| top membership under 0.5 | 0 (hard) | 0.491 | 0.641 | 0.678 | 0 | 0.882 |

- Two catch-all topics hold 47% of the mass in D 14: "interview, trust" (26.5%, the HCI-study vocabulary) and
  "engineer, infrastructure" (20.9%, the builder-talk vocabulary). Binary weighting softens this (largest 16.4%).
- Nesting: D's 64 do not sit inside its 14. Median share of a cluster's mass in one region 0.36; 0 clusters at 80%.
  The baseline nests by construction (64 of 64).

## Items with too few phrases

- No usable phrase: 1,725 items (10.2%; 6.7% pool-weighted). 1,660 of them are HN (of 4,696 HN items).
- One or two phrases: 3,289 (19.4%; 15.2% pool-weighted), 2,767 of them HN.
- Three or more: 11,953 (70.5%; 78.2% pool-weighted). Mean own weight 0.64.
- The fallback is the 30 embedding neighbours. It works (thin items are not less stable than the rest in D: S4 top-1
  kept 87% with no phrase, 81% with 3+), but it means most of HN is placed by the embedding, not by phrases.

## What a reader would see

- Regions as phrase lists the reader can open: each region is its top weighted phrases, the same list that defines it.
- Boundaries are gradients, not lines. 8% of items have one topic at 0.8 or more, 43% between 0.5 and 0.8, 49% under
  0.5. A third of items (33%) have a second topic at 0.25 or more. At 64 topics 88% sit under 0.5: the fine level is
  a haze of mixtures, not places.
- Overlaps: the strongest pairs all run through the catch-all "interview, trust" (with "engineer, infrastructure",
  "language model", "learning", "generative ai").
- "None": there is no none column. Items with no phrase could be drawn as hollow rings placed by neighbours
  (`runs/layout-region.png` does this). A real "none" would need a rule (for example top membership under 0.3).
- Layout: anchors place the two catch-alls as two big blobs on opposite sides, small sharp topics at the edge, mixed
  items in the middle. Readable, but the middle is mush.

## Cost

- Money: 0. No API, no pip install, no outside request.
- Time, measured on the shared box: a 14-topic NMF fits in 0.5 to 2 s; a 64-topic NMF in about 20 to 125 s (the
  high end with five jobs running). A whole S5 run (both levels, memberships, layout) took 27 s alone. LDA took 40 s
  per level and 751 s for its 9 runs. Peak memory under 1.0 GB (the reuse run that refitted S5 and S5k).

## Monthly growth

- Refit monthly: S5 ARI 0.917 (regions) and 0.660 (clusters) for old items; better than the baseline (0.613, 0.584)
  but not stable at 64, and one run per suite.
- Freeze monthly (fit once, place new items with the fixed H and idf): old items keep ARI 0.958 and TV 0.020.
  New phrases are invisible to a frozen frame until a new edition (2.9% of Oct and Nov phrase links).

## What it cannot do

- It cannot place an item that has no phrases; 10% of items (mostly HN) borrow from the embedding.
- It does not give a hierarchy: 14 and 64 are separate fits that do not nest.
- It makes catch-all topics from generic vocabulary (research-method words, engineering words) unless the vocabulary is
  curated or reweighted.
- It does not say "none of these".
- Refitting is still a non-convex fit with near-tied optima (seed 2, S4): identity under refit is better, not solved.
- LDA in this form fails (ARI about 0.17, no group persists). I did not tune its priors or iterations.

## Not tested

- k other than 14 and 64; phrase types beyond topic, product and method; curated stop phrases.
- An exact (non-random) SVD for NNDSVD; multi-start NMF; a consensus over NMF fits.
- Position stability of a frozen anchor layout (only memberships were measured frozen).
- Only 3 replicates per suite, 1 run for S4 and S5. Quality only on the reference.

## Verdict, in BRIEF.md's terms

- **Identity:** better than the baseline on seed, draw, resample and growth, not on the data fix (S4 0.712 against
  0.746). Refitting still flips between near-equal solutions. What really holds identity is freezing the topics
  (S4 0.981, growth 0.958), which is alternative B with a phrase frame. So D alone moves the problem; D frozen
  resolves it the way a codebook does.
- **Nameable:** yes and inspectable: a region is its phrase list, members carry the top phrases more often (0.50
  against 0.35), coherence is higher (NPMI 0.12 against 0.07). But two catch-alls hold 47% of the mass and are not
  places a reader would name.
- **Graded membership:** yes by construction, too much so: half the items have no topic above 0.5, and at 64 almost
  none do.
- **Honest choice:** good. k, weighting and vocabulary are visible choices, and the frame can be printed as a list.

Recommendation: do not ship D as the map's regions. Use it as a generator for a frame: fit once (binary weighting,
about 14 topics), drop or split the catch-alls, name the rest, freeze them as an edition, and place items against
that frame (as B or A would). Its phrase lists are a good first draft of a codebook.
