# Alternative A: a codebook frame, soft membership by Jev, and its free twin

Run on 2 Dec 2026. Every number here comes from the scripts in this folder; the raw outputs are in `out/`.
Harness result: `../../results/A-codebook-jev.json` and its PNGs. The anchored layout is
`../../results/A-codebook-jev-anchored.png` (the harness PNG draws on corpus/map.json positions, not on this method's).

## Outcome in one paragraph

Fixing the frame outside the data does solve the stability problem as BRIEF.md defines it. It does not make the
choice go away. It moves the choice into a written codebook, and the codebook's wording becomes the new source of
churn: rewording all 14 descriptions moved 10% of items to another region (ARI 0.80). Jev is good at the measurement.
It agrees with an independent reader about as often as that reader agrees with itself, and its probabilities are
close to calibrated. The free twin is not good enough to replace Jev. The plain cosine twin picks the reader's first
choice for 51% of items. The trained (distilled) twin does better at 66% to 72%, but it moves as much when you retrain
it as the current map moves between seeds. So the real method is "Jev on every item, cached by text". That costs
about $0.94 once for the whole corpus and about $0.04 per month after that.

## Method in plain words

1. **Codebook.** I wrote 14 regions as plain descriptions, plus "None of these" (`common.py`). I started from the
   current regions' names and top phrases and made the descriptions not overlap. I also wrote a paraphrased copy
   with new names and new wording, to test how much the wording matters.
2. **Jev.** Jev gets one choice question per item. The options are the 14 regions plus "none". Jev returns a
   probability for every option, and those probabilities are the membership. The text Jev reads is the title,
   the first 600 characters, and up to 5 key points. Answers are cached by the hash of the exact text, so the same
   text is never asked twice (`jev_run.py`).
3. **Sample.** 1,500 items stratified by stream and current region, with works counted once, plus 150 items from Oct
   and Nov. I also asked about both the old and the new text of the 738 items whose text changed in the chapter fix.
   The repeat and paraphrase passes used 300 of the items, and the judge read 150 of those 300 (`sample.py`).
4. **Judge.** I (Claude, the subagent) read the 150 items blind to Jev and wrote the best option, plus a second
   when two fitted. The file times show the judge answers were saved at 11:33 and the first Jev call came at 11:35.
   After the reboot I read 28 of these items again, blind, to measure how much the judge agrees with itself.
5. **Free twin, cosine.** Each item's bge-base vector is compared by cosine with each region's description vector
   (same model, and BGE's query instruction does help here). A softmax turns the similarities into membership. The
   temperature, a fixed "none" level and one offset per region are fitted to Jev's probabilities (`twin.py`).
6. **Free twin, distilled.** A softmax regression on the item's vector, trained on Jev's probabilities.
   Out-of-fold numbers come from 5-fold cross-validation.
7. **Edition.** `freeze.py` freezes everything needed to place any item later without looking at other items:
   the description vectors, the twin's parameters, the distil weights, and the layout pieces.
8. **Anchored layout.** Each region gets one 2D anchor, found by classical MDS of how much the regions share items in
   Jev's answers. An item is placed at the membership-weighted sum of the anchors. On top of that it gets a small
   local spread: the first two principal directions of its region's vectors.
9. **Harness levels.** `method.py` has three levels:
   - `twin`: the cosine twin on every item.
   - `distil`: the distilled twin on every item.
   - `jevfill`: Jev's answer where Jev was asked (2,256 rows, 13%) and the distilled twin elsewhere.

## Suite numbers next to the baseline (14 regions)

The harness reports the mean of the runs. "Move" is the median Procrustes displacement as a share of map width.

| Suite | Baseline ARI | Baseline TV | Baseline Jac 0.6 | Baseline move | A twin ARI | A distil ARI | A jevfill ARI | A jevfill TV | A jevfill Jac 0.6 | A jevfill move |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| S1 seed | 0.675 | 0.236 | 0.643 | 0.030 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 |
| S2 draw | 0.546 | 0.323 | 0.476 | 0.068 | 1.000 | 1.000 | 1.000 | 0.000 | 1.000 | 0.000 |
| S3 90% | 0.624 | 0.266 | 0.643 | 0.050 | 1.000 | 0.9999 | 0.9997 | 0.0002 | 1.000 | 0.000 |
| S4 version | 0.746 | 0.174 | 0.714 | 0.021 | 0.9996 | 0.9998 | 0.9941 | 0.0029 | 1.000 | 0.0002 |
| S5 growth | 0.613 | 0.257 | 0.643 | 0.051 | 1.000 | 1.000 | 0.9992 | 0.0004 | 1.000 | 0.000 |
| S5k growth | 0.630 | 0.265 | 0.571 | 0.063 | 1.000 | 1.000 | 0.9992 | 0.0004 | 1.000 | 0.000 |

These numbers are near 1 by construction. Every level is a fixed function of the item and the frozen edition. There
is no fit, no seed and no draw. Only three things can move an item:
- its text or vector changes (S4);
- it is a preprint whose venue paper is missing from the subset, so it stands alone on its own vector (S3, S5);
- the edition itself is re-made. The harness cannot see this case, so I measured it separately below.

The baseline's S4 includes the chapter fix. Here S4 moves only where text changed: Jev changed the top region of 46
of the 738 items whose text changed, which is 0.27% of the corpus. Jev's repeat noise alone would explain about 10
to 14 of those 46 flips. The one-line vectors barely changed in the fix, so the `twin` and `distil` levels do not see
it at all. A twin built on the text Jev sees did see it: 89.3% of the 738 kept their top region, ARI 0.79, TV 0.084.
The text vectors of old and new text have a median cosine of 0.988.

## The stability that matters here: the measurement and the edition

| What changes | Items | Top-1 same | ARI | TV | Move |
| --- | ---: | ---: | ---: | ---: | ---: |
| Jev asked again, same codebook | 300 | 0.987 | 0.969 | 0.017 | |
| Jev, paraphrased codebook (wording only) | 300 | 0.897 | 0.797 | 0.105 | |
| Cosine twin, paraphrased descriptions, refitted | 16,967 | 0.710 | 0.475 | 0.196 | 0.053 |
| Edition re-made on a bootstrap of the sample: cosine twin | 16,967 | 0.959 to 0.966 | 0.917 to 0.930 | 0.023 to 0.029 | 0.026 to 0.034 |
| Same: distilled twin | 16,967 | 0.828 to 0.846 | 0.666 to 0.694 | 0.126 to 0.133 | 0.049 to 0.054 |
| Edition re-made on half the sample: distilled twin | 16,967 | 0.813, 0.814 | 0.637, 0.641 | 0.151, 0.152 | 0.065, 0.074 |
| Edition made before Oct and Nov: cosine twin | 16,967 | 0.962 | 0.918 | 0.025 | 0.012 |
| Edition made before Oct and Nov: distilled twin | 16,967 | 0.902 | 0.801 | 0.081 | 0.023 |
| Edition made before Oct and Nov: jevfill | 16,967 | 0.914 | 0.824 | 0.070 | 0.022 |

Files: `out/jev-stats.json` and `out/edition-refit.json`. The anchors move by a median of 2% to 13% of their spread
between re-made editions.

## Quality

**Jev against the judge (150 items):**
- Jev's top answer is the judge's first choice for 86.7% of items, and in the judge's set of one or two for 96.0%.
- Jev puts 0.88 of its probability mass on the judge's set.
- The repeat pass scored 84.7% and 94.0%. The paraphrase pass scored 83.3% and 94.7%.
- The judge's own second reading of 28 items gave the same first choice 89.3% of the time. On those items Jev matched
  the second reading's first choice 85.7% of the time. So Jev agrees with the judge about as often as the judge agrees
  with itself. With only 28 items, this is a rough figure.
- The judge named two options for 50.7% of items.

**Calibration (does p = 0.6 mean 60%?).** Against the judge's first choice, Jev's top probability is close to
calibrated and a little under-confident. The expected calibration error is 0.058.

| Jev top p | Items | Mean p | Judge's first choice |
| --- | ---: | ---: | ---: |
| 0.00 to 0.50 | 16 | 0.42 | 0.56 |
| 0.50 to 0.70 | 22 | 0.59 | 0.73 |
| 0.70 to 0.90 | 42 | 0.80 | 0.86 |
| 0.90 to 0.99 | 45 | 0.95 | 0.98 |
| 0.99 to 1.00 | 25 | 1.00 | 1.00 |

**The secondary probabilities also carry meaning:**
- An option with p from 0.05 to 0.30 was named by the judge 40% of the time. With p from 0.30 to 0.70, 82%.
- When the judge named two options, Jev gave the judge's second a mean of 0.24, and 0.10 or more in 63% of cases.
- When the judge named one option, Jev's second option still reached 0.10 or more in 20% of cases.

**How peaked Jev is (1,650 items):**
- Top probability at or above 0.9 for 42.6% of items, and under 0.5 for 9.9%.
- Second option at or above 0.2 for 32.5%.
- About 2.1 options at or above 0.05 per item.

**"None of these":**
- Jev puts "none" on top for 0.9% of items. Its mean probability on "none" is 2.0%.
- The judge put "none" first for 2.7% of items.
- Oct and Nov items have "none" on top 0.7% of the time, against 1.0% before. So the new months show no sign of
  falling outside the codebook yet.
- Jev rarely says "none". That makes "none" a weak alarm for new topics.

**Free twin against Jev and against the judge** (`out/twin-eval.json`; the judge items were held out of every fit):

| Twin | Top-1 same as Jev | TV to Jev | Judge's first | In judge's set | Paraphrase top-1 same |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cosine, one-line vector, plain | 0.419 | 0.644 | 0.400 | 0.540 | 0.616 |
| Cosine, one-line, query instruction, offsets | 0.529 | 0.541 | 0.507 | 0.627 | 0.681 |
| Cosine, text Jev sees, query instruction, offsets | 0.564 | 0.489 | 0.573 | 0.693 | 0.681 |
| Distilled, one-line vector (out of fold) | 0.646 | 0.415 | 0.660 | 0.773 | n/a |
| Distilled, text Jev sees (out of fold) | 0.694 | 0.338 | 0.720 | 0.827 | n/a |
| Jev (for reference) | 0.987 (repeat) | 0.017 | 0.867 | 0.960 | 0.897 |

- The fitted temperature is about 0.03 on the cosine scale. Even with it, the cosine twin is flat: on 59% of items no
  region gets 0.5 or more.
- The harness quality numbers below are for every item. They are mostly the distilled twin, because Jev answered only
  13% of the rows.

**Harness quality, measured on the reference run:**

| | Baseline regions | A twin | A distil | A jevfill |
| --- | ---: | ---: | ---: | ---: |
| distinct_median (min) | 13.67 (8.33) | 9.48 (6.16) | 11.79 (6.90) | 12.70 (7.14) |
| top3_coverage_median | 0.349 | 0.257 | 0.299 | 0.321 |
| one_sided_max, pool-weighted | 0.75 (yc) | 0.594 (venue) | 0.639 (venue) | 0.655 (venue) |
| one_sided_max, unweighted | 0.886 (hn) | 0.601 | 0.742 | 0.755 (hn) |
| groups at 75% or more one stream | 1 | 0 | 0 | 0 |
| size_entropy | 0.974 | 0.974 | 0.970 | 0.967 |
| unclear (top under 0.5) | 0 (hard) | 0.609 | 0.423 | 0.388 |
| none share (mass, top) | n/a | 0.019, 0.013 | 0.019, 0.003 | 0.019, 0.003 |

No codebook region is mostly one source. The written frame removes the "89% Hacker News" region. Each region's
distinct phrases are a little weaker than the baseline's, but they read as their names say: GPU, inference and open
weights for "Models", coding agent and Claude Code for "Software development".

## What a reader would see on the map

- **Names and lines.** The 14 names and their one-line descriptions are fixed and written by a person, not top
  phrases. They do not change between rebuilds, so "voice grew this quarter" means the same thing every month.
- **Boundaries are gradients, not lines.** An item between two regions sits between their anchors and carries both
  colours. With Jev on every item, about 10% of items have no region at 0.5 or more, and about a third have a second
  region at 0.2 or more. With the free twin, items blur much more (39% to 61% under 0.5), and the map turns into a
  smear around the centre.
- **Overlaps are real and nameable.** These pairs share the most items in Jev's answers:
  - Trust and how people use LLMs (affinity 0.15)
  - Agents and business (0.13)
  - Design and how people use LLMs (0.11)
  - Design and creative (0.11)
  - Society and trust (0.11)
- **"None" is almost empty**, at 0.3% of items on top in jevfill. In this layout it sits near the middle, which is
  misleading. It should sit on the rim, or have its own shelf.
- **The anchored layout** (`results/A-codebook-jev-anchored.png`):
  - Items Jev answered form tight, separate groups around their anchors.
  - Items placed by the free twin fill the space between anchors.
  - MDS crowds the human-side regions (trust, learning, society, design, creative, LLM use) into one corner and pushes
    robots far out.
  - Labels overlap there.
  - Positions inside a region carry less meaning than in UMAP. The local spread is only two principal directions.

## Cost

**Money.**
- This study spent $0.2006 of Jev: 4,776,906 input tokens over 3,595 calls (`out/jev-ledger.json`). The budget was
  $0.50.
- About 1,325 tokens per call, which is $0.0000556 per item.
- Jev on every item once: about $0.94 for 16,967 items. That is over this study's budget, and possibly over the
  "cents per run" in Peter's OK, so I did not do it.
- A month of growth (573 items in Oct, 874 in Nov) costs about $0.04.
- Rewriting the codebook means asking about every item again: another $0.94.

**Time.**
- Jev answered 2,256 items in 101 s with 4 slots through polite. Every item would take about 13 minutes.
- The harness method takes 2 to 3 s per run. The whole suite took 40 s of wall time.
- Re-making the edition takes seconds. The seven refits together took 176 s.

**Effort.** Someone writes and owns the codebook. That is the real cost.

## When the corpus grows monthly

- New items are asked once. Old items never change unless their own text changes, so growth costs nothing in
  stability (S5 and S5k: ARI 1.0 for twin and distil, 0.999 for jevfill).
- An edition made before Oct and Nov places all items almost as edition 1 does (cosine twin ARI 0.92, jevfill 0.82).
  So the frozen pieces are not sensitive to the new months.
- Watch the "none" share and the share with no region at 0.5 or more, per month. They are the signal to revise the
  codebook. Jev rarely says "none", so a better alarm would also count items whose top probability is low.
- A codebook revision is a new edition, with a version number and a changelog. Expect a wording-only revision to move
  about 10% of items (ARI 0.80).

## What it cannot do

- It cannot find a topic nobody wrote down. New themes show up only as a slow rise in "none" or in unclear items.
- A missing region is a real risk. Among the 6 items where Jev and the judge disagreed, three were "LLMs as a
  research tool" (thematic analysis, grounded theory, silicon participants), and one was a physics kernel company.
  There is no region for "AI for science and research methods".
- It does not tell you whether 14 is the right number. The frame is my reading of the current regions, not Peter's.
- The free twin cannot stand in for Jev:
  - The cosine twin is stable but inaccurate, and very sensitive to the description wording (paraphrase ARI 0.47).
  - The distilled twin is more accurate but unstable when retrained (ARI 0.64 to 0.69, the baseline's seed-noise
    range).
- The layout inside a region is weak, and items with flat membership crowd between anchors.
- It depends on one Jev model (jev-1.14.0). A Jev version change is an edition change. I did not measure it.

## Verdict, in BRIEF.md's first-principles terms

1. **Identity: resolved.** A region is its written description. Rebuilds, draws, seeds, data fixes and growth cannot
   change it. Only an item's own text can change that item, and only a decision to revise the codebook can change a
   region.
2. **Nameable: resolved by construction.** The name is written first. Jev and an independent reader agree on the
   region about as often as that reader agrees with itself (87% and 89% first choice).
3. **Graded membership: resolved with Jev, not with the free twin.** Jev's probabilities are close to calibrated
   (error 0.058). Its second options are meaningful: the judge named an option with p from 0.3 to 0.7 82% of the
   time. The cosine twin's softness is mostly noise.
4. **Honest about being a choice: resolved, and that is the point.** The codebook is the opinion, and it can be shown
   on the page as text. The reader can disagree with a sentence rather than with a seed.

So this does not just move the noise. It turns hidden, accidental instability (seed, draw, fit) into explicit,
versioned decisions (codebook editions). The choice itself remains. A wording change costs about 10% of items, so
editions must be rare and deliberate. The frame also cannot discover what nobody wrote down. It needs a companion that
looks for structure the codebook misses (alternative B, D or E run as an audit), plus Jev on every item (about $0.94
once, then about $0.04 a month). Without Jev on every item, with only the free twin, it does not resolve graded
membership. In that case it would be better to use a classifier frozen on Jev's labels and accept its weaker accuracy
(alternative B).

## What I did not test

- Jev on all items, and therefore the full map as Peter would see it. Only 13% of rows carry Jev's answer.
- A Jev model version change.
- A twin built on the text Jev sees, for the whole corpus. The reboot cleared the local bge-base model cache
  (/tmp/fastembed_cache), and getting it back needs a download of about 440 MB. I tested the text twin on the sample
  vectors saved before the reboot.
- A codebook written or reviewed by Peter. A different number of regions.
- A layout other than MDS anchors with a local PCA spread. "None" placed on the rim.
- Judge independence. The judge is a Claude model reading the same truncated text. Its self-agreement rests on 28
  items.
- Calibration rests on only 150 items, so its bins are small, and the sample weights are approximate.

## Files

- Code:
  - `common.py`: the codebook in two wordings, and the item text.
  - `sample.py`, `jev_run.py`, `judge_prep.py`, `jevstats.py`, `twin_embed.py`, `twin.py`, `freeze.py`, `method.py`:
    the pipeline steps described above.
  - `edition_refit.py`, `extras.py`, `plot_layout.py`: the refit test, extra numbers, and the layout image.
- Outputs:
  - Jev answers by text hash: `out/jev-main.json`, `out/jev-repeat.json`, `out/jev-para.json`.
  - Judge: `out/judge-items.txt`, `out/judge-answers.txt`, `out/judge-retest.txt`.
  - The frozen edition: `out/edition.npz`, `out/edition.json`.
  - Results: `out/jev-stats.json`, `out/twin-eval.json`, `out/edition-refit.json`, `out/extras.json`,
    `out/judge-retest.json`, `out/anchored-layout.png`, `out/harness-run.log`.
- Bug found and fixed: `twin.text_vectors` read `z["E"]` from the npz inside a loop. Every read decompressed the
  whole array, and each row view kept its copy alive. That reached the 4 GB cap in 8 seconds, and it is a likely
  part of what ran the box out of memory before.
