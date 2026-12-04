# B. Discover once, then freeze as a frame

Run on 2 Dec 2026. All numbers below come from the code in this folder and the shared harness. Results:
`results/B-discover-freeze.json` and four PNGs (`B-discover-freeze-region.png`, `-region_vote.png`, `-cluster.png`,
`-cluster_vote.png`). Working files: `work/` (146 MB, mostly the 80 saved fits).

## Outcome in one paragraph

Freezing works as designed. Inside an edition, nothing moves: old items do not change when new ones arrive (S5: ARI
1.0, TV 0.0), and after the chapter fix only the 11 podcasts whose text changed move (S4: ARI 0.9996). But the
discovery step is still noisy. A second edition built the same way from scratch keeps 10 or 11 of the 14 regions
(Jaccard 0.6), the same share the current pipeline keeps after the chapter fix. Twenty fits only lift rediscovery from
ARI 0.55 (one fit against one fit) to 0.78. So B turns the instability into a dated, visible event (a new edition with
a crosswalk), but it does not remove it. It moves the problem; it does not resolve it.

## The method in plain words

1. **Ensemble.** Fit the current pipeline (UMAP 10D, Ward, cut at 14 regions and 64 clusters) 20 times: 5 capped
   draws (the corpus's draw and 4 others) times 4 seeds. No 2D layout. (`ensemble.py`)
2. **Consensus.** On the 8,912 items of the corpus's draw, count how often each pair of items lands together. Ward on
   that co-assignment, cut at 14 and 64. Graded membership for every item: how often its fit group holds each
   consensus region's members (regions), or the mix of consensus groups in its fit group (clusters). (`consensus.py`,
   rule chosen in `soft_compare.py`)
3. **Name.** Each region gets its top three phrases (the harness's log-odds).
4. **Freeze.** The frame is the 8,912 anchor vectors with their consensus memberships, the lens means used for
   centring, a calibration power and the names. Any item, now or later, is placed by its 10 most similar anchors
   (cosine, weighted). Two readouts: **soft** averages the anchors' consensus shares (graded membership); **vote**
   counts the anchors' consensus regions (the chance that the consensus would put the item there). Both are
   calibrated held out. An item's place depends only on its own vector and the frame. (`frame.py`, `method_B.py`)
5. **Positions** are frozen too: anchors keep their place on `corpus/map.json`; other items sit at the
   similarity-weighted mean of their 10 nearest anchors.

Why a nearest-anchor model and not logistic regression: held out on the anchors (5-fold), the best linear model
matches the consensus regions on 78.1% of items, the 10-anchor vote on 90.6% (`model_select.py`). The consensus
regions are not linear in the embedding. Logged as a ruling.

## Suite numbers next to the baseline

The frame has no fitting step, so S1, S2 and S3 are identical by construction and were not run. Their real
counterpart is the edition-to-edition test further down.

**Regions (14)**

| Suite | Method | ARI | NMI | TV | Jaccard 0.6 | Move |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| S4 version | baseline | 0.746 | 0.830 | 0.174 | 0.714 | 0.021 |
| | B soft | 0.9996 | 0.9994 | 0.0001 | 1.0 | 0.0 |
| | B vote | 0.9997 | 0.9996 | 0.0001 | 1.0 | 0.0 |
| S5 growth | baseline (redraw) | 0.613 | 0.711 | 0.257 | 0.643 | 0.051 |
| | B soft | 1.0 | 1.0 | 0.0 | 1.0 | 0.0 |
| | B vote | 1.0 | 1.0 | 0.0 | 1.0 | 0.0 |

**Clusters (64)**

| Suite | Method | ARI | NMI | TV | Jaccard 0.6 | Move |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| S4 version | baseline | 0.709 | 0.862 | 0.203 | 0.688 | 0.021 |
| | B soft | 0.9995 | 0.9995 | 0.0002 | 1.0 | 0.0 |
| | B vote | 0.9996 | 0.9996 | 0.0003 | 1.0 | 0.0 |
| S5 growth | baseline (redraw) | 0.584 | 0.781 | 0.308 | 0.453 | 0.051 |
| | B soft | 1.0 | 1.0 | 0.0 | 1.0 | 0.0 |
| | B vote | 1.0 | 1.0 | 0.0 | 1.0 | 0.0 |

Shared items: 16,965 in S4, 15,520 in S5.

**Items whose text changed (S4).** 16,965 items match between the snapshot and now. Of the 16,954 whose vector did not
change, none moved at all (max TV 0, no top-1 flips). The 11 podcasts with new text moved: region TV mean 0.200
(from 0.020 to 0.552), 3 of 11 changed their top region; cluster TV mean 0.355, 5 of 11 changed cluster. That is the
right behaviour: an item moves only when its own text changes.

## Quality of the frozen model against the consensus

Held out on the anchors (5-fold), then on the 8,055 items outside the draw:

| Level | Readout | Top-1 agrees, held out | Outside the draw | TV to soft consensus | Calibration |
| --- | --- | ---: | ---: | ---: | --- |
| region | vote | 0.906 | 0.868 | 0.313 | ECE 0.044 (hard labels) |
| region | soft | 0.875 (0.894 vs the soft top-1) | 0.884 | 0.173 | soft ECE 0.083 |
| cluster | vote | 0.832 | 0.805 | 0.329 | ECE 0.101 |
| cluster | soft | 0.802 | 0.821 | 0.251 | soft ECE 0.101 |

- Region vote, reliability held out: items at 0.9 to 1.0 confidence are right 99.5% of the time (5,382 items); at 0.7
  to 0.9, 90.6%; at 0.5 to 0.7, 67.5%; at 0.3 to 0.5, 51.9%.
- Linear models for comparison (regions, held out): logistic regression C 1, 8, 64 reach 0.777, 0.781, 0.757.
  Nearest centroid 0.680.
- Soft ECE is my own measure: every (item, region) pair binned by predicted share; per bin the gap between mean
  predicted share and mean consensus share, summed over regions.
- The consensus itself: its soft top-1 agrees with its hard labels on 94.1% of the anchors (regions); it agrees with
  each of its own 20 member fits at ARI 0.659 on average (min 0.585).

## Map quality (harness `quality`, reference run), next to the baseline

| Level | Readout | distinct median (min) | top-3 coverage | one-sided max (stream) | unweighted | groups 75%+ one stream | size entropy | unclear |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| region | baseline | 13.67 (8.33) | 0.349 | 0.75 (yc) | 0.886 (hn) | 1 | 0.974 | 0 |
| region | B soft | 10.09 (5.73) | 0.286 | 0.632 (venue) | 0.691 | 0 | 0.986 | 0.323 |
| region | B vote | 13.56 (9.19) | 0.358 | 0.643 (venue) | 0.692 | 0 | 0.956 | 0.037 |
| cluster | baseline | 9.91 (2.48) | 0.425 | 0.894 (hn) | 0.964 | 6 | 0.968 | 0 |
| cluster | B soft | 8.73 (0.0) | 0.356 | 0.835 (hn) | 0.936 | 4 | 0.970 | 0.456 |
| cluster | B vote | 9.93 (0.0) | 0.446 | 0.895 (hn) | 0.962 | 5 | 0.973 | 0.128 |

- The 89% Hacker News region is gone: the most one-sided region is 69% one stream unweighted. My reading: averaging
  over 5 draws removes regions that only one draw's Hacker News sample creates. I did not test that reading.
- Soft distinct scores are lower because soft counts blur phrases across neighbours. Compare vote with the baseline.
- One cluster (63, 192 top-1 items) has no phrase with a count of 3 under the soft readout, so its name is empty and
  distinct_min is 0.

The 14 frozen regions (soft readout, top-1 items, top stream):

| # | Name (top phrases) | Top-1 items | Top stream |
| --- | --- | ---: | --- |
| 0 | claude code, claude, vibe coding | 2,100 | hn 44% |
| 1 | ai agent, coding agent, harness | 1,396 | talks 38% |
| 2 | virtual reality, gesture, sensing | 1,918 | venue 63% |
| 3 | patient, chatbot, mental health | 1,494 | venue 49% |
| 4 | llm, language model, llm interaction | 1,895 | venue 34% |
| 5 | generative ai, student, education | 1,700 | venue 57% |
| 6 | designer, animation, image generation | 1,113 | venue 43% |
| 7 | ai native, ai agent, law firm | 1,190 | yc 35% |
| 8 | artificial intelligence, decision-making, explainable ai | 1,028 | venue 51% |
| 9 | ai agent, ai native, engineer | 655 | yc 30% |
| 10 | social media, social media platform, misinformation | 757 | venue 57% |
| 11 | robot, vehicle, robotics | 560 | yc 32% |
| 12 | gpu, token, compute | 754 | hn 35% |
| 13 | voice agent, speech, voice | 407 | venue 43% |

Regions 7 and 9 share "ai agent" and "ai native" in their names. A reader cannot tell them apart from the names.

## Rediscovery: what would a new edition keep?

Each edition is a full rebuild (20 fits, consensus, frame). Both frames are applied to the corpus now and compared
with the harness's `compare` (top-1 Jaccard 0.6 for "kept").

| Pair | What changed | Regions kept (soft / vote) | Region ARI (soft / vote) | Clusters kept (soft / vote) |
| --- | --- | --- | --- | --- |
| reseed: now-b vs now-a | other draws and seeds, same data | 10 / 10 of 14 | 0.788 / 0.774 | 0.750 / 0.719 |
| version: snap vs now-a | the chapter fix, same draws and seeds | 11 / 11 of 14 | 0.790 / 0.762 | 0.906 / 0.875 |
| growth: Sep edition vs Nov edition | 2 more months, draw made again | 10 / 9 of 14 | 0.696 / 0.659 | 0.719 / 0.672 |

Compare with the single-fit baseline: S1 seed kept 0.643 of regions (ARI 0.675), S2 draw 0.476 (0.546), S4 version
0.714 (0.746), S5 growth 0.643 (0.613).

- **Seven regions are kept in all three pairs**: claude code; ai agent and coding agent; virtual reality and gesture;
  patient and chatbot; llm and language model; designer and animation; robot and vehicle. 35 of 64 clusters are
  kept in all three.
- **The least stable**: gpu and compute (Jaccard 0.21 in two pairs, it merges into claude code), social media (0.38
  under reseed, it merges with decision-making), generative ai and education (0.52 to 0.60), voice (0.52 to 0.69),
  "ai agent, ai native, engineer" (0.44 to 0.74).
- **The chapter fix alone**: the snapshot edition used the very same draws and seeds, and only 13 of 8,912 fitted
  rows differ. Its consensus still differs from now's at ARI 0.78 and keeps 11 or 12 of 14 regions. UMAP and Ward
  amplify tiny input changes; 20 fits damp that, they do not remove it.
- **More fits help slowly** (regions, consensus of n fits from now-a against n fits from now-b, 3 pairs each):

  | Fits per edition | ARI | Jaccard 0.6 |
  | ---: | ---: | ---: |
  | 1 | 0.547 | 0.43 |
  | 5 | 0.646 | 0.57 |
  | 10 | 0.718 | 0.64 |
  | 20 | 0.778 | 0.71 |

- **How many regions the ensemble supports.** Average linkage on the co-assignment has its longest-lived cuts at 11
  (now-a), 12 (now-b), 8 (snapshot) and 8 (September) groups, never 14. The data does not insist on 14.

## What a reader would see on the map

- **Positions** never move between rebuilds within an edition. New items appear near their nearest anchors.
- **Boundaries**: the soft readout gives wide blended borders. 32% of items have no region above 0.5. The blur sits
  in the middle of the map, between decision-making, social media, generative ai and llm, and around the two "ai
  agent" regions. Coding, VR, robots, patients and the claude code islands stay crisp (see the right panel of
  `B-discover-freeze-region.png`). The vote readout looks almost hard: 3.7% under 0.5.
- **Overlaps**: an item at an edge shows two or three regions with shares such as 0.45 / 0.35 / 0.2. Soft shares
  mean "how often the 20 fits put items like this with that region's members". Vote shares mean "how sure the frame
  is about the consensus home".
- **"None"**: there is no none. Every item goes somewhere. A novelty score (similarity to the nearest anchor) can mark
  items that fit poorly, but it is a flag, not a region.
- **Names**: fixed for the life of an edition, so they never drift. Two of them overlap (regions 7 and 9).

## Cost

- Money: none. No outside requests, no paid APIs, no pip installs.
- One edition (2 threads, nice 10): 20 fits took 9 to 21 min of fitting (now-a 898 s, now-b 1,230 s, snapshot 682 s,
  September 539 s), then consensus about 40 s, frame about 22 s.
- Placing all 16,967 items with a frozen frame, with positions: about 20 s. A monthly batch of about 700 items: well
  under a second of voting.
- Memory: an ensemble fit about 630 MB RSS. Everything ran under a 4 GB cap, one heavy job at a time.
- Storage: the frame is 8,912 x 768 float32 anchors (27 MB) plus labels and names.

## Monthly growth

- Old items never move. New items are placed in under a second.
- Seen through a September edition, October and November look like the past: 32.6% unclear against 30.9% for older
  items, and 6.2% of new items are "novel" (below the 5th percentile of old items' nearest-anchor similarity)
  against 5.0% for older items outside the anchors.
- The frame can report growth honestly, because the yardstick is fixed. Pool-weighted share of new against old
  items: "virtual reality, gesture" 9.7% to 19.2% (probably the UIST season; not checked), "designer,
  visualization" 7.4% to 12.6%, "claude code" 14.0% to 16.2%. Shrank: "patient, chatbot" 7.5% to 4.7%, "ai native,
  law firm" 5.8% to 3.2%.
- The cost is the other side of that: a new topic is forced into old regions until the next edition.

## Versioning rule I propose

1. **An edition is a dated frame**: anchors, lens means, calibration, names, an id such as `2026-12`. Every page says
   which edition it shows.
2. **Between editions nothing is refit.** New items are placed by the frame. Text fixes move only the fixed items.
3. **Refreeze only when one of these holds** (each checked monthly by code):
   - the embedding model or the one-line text recipe changes (the frame is tied to its vector space; refreeze is
     required);
   - novelty: more than twice the base rate of new items fall below the old 5th-percentile anchor similarity, for two
     months in a row (now: 6.2% against 5.0%, not triggered);
   - unclear: the new items' share under 0.5 exceeds the old items' by 10 points, for two months (now 1.7 points);
   - at most once a quarter, and at least once a year.
4. **On refreeze, carry identity by a crosswalk.** Match new regions to old by top-1 Jaccard on the current corpus. A
   region with a partner at 0.6 or more keeps its id and name. Others are announced as retired or new, with the
   overlap table published. From the numbers above, expect 3 or 4 of 14 regions to change at every refreeze even
   when nothing real changed. That is the main reason to refreeze rarely.
5. **Untested idea**: warm-start the new consensus from the old frame (old anchors' labels as one more vote) so that
   unchanged regions stay put. This would bias toward the old opinion; I did not try it.

## What it cannot do

- It does not make discovery stable. The noise is still there; it is just paid once per edition instead of at every
  rebuild.
- It cannot tell whether 14 is right. The ensemble's own structure prefers 8 to 12.
- It cannot see a new topic until the next edition. No "none of these".
- The frame belongs to one embedding space. A new embedding model means a new edition.
- Names are top phrases, so two regions can share words (7 and 9 here) and the names say nothing about why the
  region is one thing.
- Two levels use two different membership rules (regions: with members; clusters: composition). Chosen by measured
  agreement; it is a seam a reader will not see but a maintainer must know.

## Verdict, in the brief's first-principles terms

- **Identity**: solved inside an edition, by construction (S4 0.9996, S5 1.0, only changed texts move). Not solved
  across editions: a fresh edition keeps 10 or 11 of 14 regions, about the same as the current pipeline after the
  chapter fix (0.714). Identity rests on the decision not to refreeze, not on the data.
- **Nameable**: partly. Seven regions are robust and clearly named. Two overlap in name ("ai agent, ai native"), and
  five drift between editions.
- **Graded membership**: yes, and it is measurable. The soft readout reproduces the ensemble's shares (TV 0.17, soft
  ECE 0.08); the vote readout is a calibrated probability (ECE 0.044).
- **Honest about being a choice**: yes in form (a dated edition, a crosswalk, a changelog). But the choice is made by
  a seeded pipeline, not by a person, and a rerun makes a visibly different choice. An "opinionated map" whose
  opinion is partly a coin toss is honest only if it says so.

So B **moves the problem**: from "every rebuild shuffles regions" to "every edition shuffles 3 or 4 regions". It is a
good container (freezing, crosswalks, calibrated soft membership, stable positions) for a frame that comes from
somewhere more deliberate. The strongest use I see: take the 7 robust regions as given, and let Peter name, merge or
split the rest once, which is alternative A's codebook with B's freezing machinery.

What would make me revise this: a discovery step whose two independent editions agree at Jaccard 0.6 on 13 or 14 of
14 regions (for example at a coarser cut such as 8 to 11, which the ensemble seems to prefer). I did not test other
cuts.

## Not tested

- Cuts other than 14 and 64 for the consensus (8 to 12 look better supported).
- Warm-started refreezes.
- Only one independent pair per comparison at 20 fits; the 1, 5, 10 sizes use 3 pairs each.
- The September edition sees October and November only as two months; no longer horizon.
- The "UIST season" reading of the VR growth.
- Whether the HN-heavy region's disappearance comes from averaging draws.
- Logistic regression was tuned only over C 1, 8, 64. An MLP or a kernel model was not tried.
- `freeze.py` and `work/frozen-now-a.*` are the first, logistic-regression frame, trained on the earlier soft rule.
  They are kept as a record; the method uses `frame.py`.

## Files

- `ensemble.py` the 20-fit ensembles per edition (now-a, now-b, snap, s5) -> `work/ens-*/`
- `consensus.py` co-assignment consensus and graded membership -> `work/cons-*.npz/.json`
- `soft_compare.py` the two membership rules compared -> `work/soft-compare-now-a.json`
- `model_select.py` frozen-model candidates held out -> `work/model-select-now-a.json`
- `frame.py` the frozen frame -> `work/frame-*.npz/.json`
- `method_B.py` the harness method -> `results/B-discover-freeze.json` and PNGs
- `editions.py` edition against edition, text-changed items, growth through the September frame, ensemble size ->
  `work/editions.json`
