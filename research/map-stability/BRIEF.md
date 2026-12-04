# Map stability: what would really resolve it (brief, 2 Dec 2026)

## Peter's words

> if we are classifying with jev, it does return probabilities, can't we use them as soft boundaries for different
> region grouping? before trying with 1), investigate at least 4 alternatives following a first principles thinking
> what would *really* resolve this, instead of a hotfix/hack?
> i don't want 3). i would brand the map as opinionated, and let the reader make up their mind about it. i don't have
> a clear boundary in my head what would be the criteria either, so this is very early.

(1 was "fit the map many times and keep what holds", 3 was a flag for interfaces, products and design: not wanted.)

## The problem, as measured

After the chapter fix (2 Dec), the 14 regions kept 75% of their grouping (ARI 0.75) and the 64 clusters 0.71. Most
of the move came not from the fix but from fit noise: 17 Hacker News stories got new ids, which changed the seeded
draw of 1,500 stories the map is fitted on. One phrase crossing the floor turned 48 currents into 49. One region is
89% Hacker News despite the cap. Records: research/spoken.md ("Automatic chapters left", "Review fixes"),
corpus/work/chapter-fix-2026-12-02/, corpus/work/map_cap_check.json, corpus/work/currents_stability.json.

## First principles

What is a region for? A reader uses named neighbourhoods to find their way and to talk about change ("voice agents
grew this quarter"). So a region must:

1. **Keep its identity** across rebuilds, data fixes and monthly growth. Otherwise "grew" means nothing, links break,
   and names drift (44 names changed in one rebuild).
2. **Be nameable**: its members share something a reader can say in a few words.
3. **Have graded membership**: an item at an edge belongs to both sides, and the page can say how much.
4. **Be honest about being a choice.** Peter will brand the map as opinionated; the reader decides.

Why the current regions fail (1): they are defined implicitly, as the output of a pipeline (seeded draw, then UMAP,
then Ward, then a cut at 14) that is a discontinuous function of its inputs. If the data is a continuum at this
granularity, any hard cut is arbitrary, and tiny changes flip it. Better seeds or more fits only average the
arbitrariness. So there are two kinds of real fix:

- **Fix the frame outside the data**: decide the regions (a codebook), and measure each item's membership against
  them (soft, with probabilities). Identity is then fixed by definition; the opinion is explicit; growth adds items
  without moving others. Cost: someone writes the codebook, and the measurement must be checked.
- **Find only the structure the data really has**: the granularities and groups that persist under perturbation,
  with soft membership, and fewer regions if that is what the data supports. Identity then rests on that persistence.

The 2D layout is a second, separate question: positions can follow from the frame (anchored) or from a projection.

## Alternatives to investigate (each on the real corpus, with the shared harness)

A. **Codebook frame, soft membership by Jev** (Peter's idea): regions written as options of one choice question; Jev's
   probabilities are the membership. Free twin: similarity of each item's embedding to each region's description.
B. **Discover once, then freeze as a frame**: find regions from the data (consensus over many fits), name them, then
   assign every item, now and later, with a fixed classifier (Jev with those definitions, or a model trained on the
   consensus), so identity is frozen in versioned editions.
C. **Consensus clustering**: many fits over draws, resamples and seeds; co-assignment matrix; cluster that; soft
   membership from co-assignment. Is the consensus itself stable between two independent ensembles?
D. **Mixed membership over phrases**: a topic model (NMF with deterministic init, or LDA) on the item by phrase matrix;
   items are mixtures by construction; regions are phrase sets.
E. **Granularity the data supports**: multi-resolution graph clustering (Leiden on the kNN graph across resolutions,
   or HDBSCAN's condensed tree with soft clustering), keeping only levels and groups that persist under bootstrap.

## Shared test (research/map-stability/harness/)

Every method returns, for every item, a membership vector over its groups (one-hot if hard), and optionally 2D
positions. The harness compares two runs on the items they share (matched by a stable source key, not by corpus id),
after aligning groups by Hungarian matching on overlap:

- Perturbations: S1 seed (3), S2 another arXiv and HN draw (3), S3 90% resample (3), S4 corpus version (the snapshot
  before the chapter fix in corpus/work/attic-2026-12-02/ against now), S5 growth (fit on Jan 2025 to Sep 2026, then
  add Oct and Nov: how much do old items change?). Methods with no fitting step still run S4 and S5.
- Stability: ARI and NMI of top-1; mean total-variation distance between aligned membership vectors; share of groups
  that find a partner at Jaccard 0.6 or more; for positions, median displacement after Procrustes, as a share of the
  map's width.
- Quality: how distinct each group's top phrases are (log-odds); the most one-sided source share per group, with
  pool weights; size balance; share of items with no clear home (top membership under 0.5); for codebooks, the share
  left in "none of these".
- Baseline: the current pipeline (UMAP 10D, Ward, 14) through the same suite.
