# Source history: one rule per source (1 Dec 2026, night)

Peter intends to publish the atlas online and asked for better methodology rather than more explanation on the
page: first, Hacker News beyond its last 90 days. He agreed to one rule for every source ("go ahead. make sure we are
methodologically reasonable"). This note says what the rule is, what was measured, what a Fable advisor pushed back
on and what was done with each point. Numbers are filled from the build logs; the checks section is completed after
the rebuild.

## The rule

Take each source whole inside 1 Jan 2025 to 30 Nov 2026, above its own popularity bar where it has one, then decide
"about AI" with the same flag as every other item (the word rule or Jev; `research/ai-flag.md`). No keyword filter
at fetch time. The last 90 days (Hacker News) and 120 days (arXiv) are redone the same way, so each series is one
method. Items already in the corpus keep their ids; new stories get H ids and new papers A ids.

| Source | Before | Now |
| --- | --- | --- |
| Hacker News | last 90 days; per week the top 200 stories with more than 150 points from Algolia's relevance search (its 13 weeks held 205 to 255, so about 11% were cut), then titles containing one of 12 strings, matched inside words ("Spain", "again" and "aircraft" got in; Qwen or DeepSeek did not) | every story with 150+ points, Show HN and Ask HN included, one UTC day per Algolia query; 20,565 stories (20,568 after the November refetch, in the corpus since the 2 Dec rebuild); every month matches Algolia's own count, no empty day, all 726 old stories present |
| arXiv | last 120 days; cs.HC (primary or cross-listed) whose abstract matched one of 4 phrases | every paper filed under cs.HC first (primary category), by first-version date; 8,968 of the 13,725 listed in cs.HC; all 957 old papers present in the fetch |
| Newsletters | RSS feeds from Peter's own daily feed list, 90 days, 75 posts | dropped (see below) |
| Venue papers (not UIST) | an OpenAlex search of 9 AI terms | unchanged for now; to be taken whole later, as UIST is |

Scripts: `scripts/corpus/fetch_history.py` (raw files in `corpus/raw/hn/` and `corpus/raw/arxiv-hc/`),
`scripts/corpus/jev_ai_test.py raw` (Jev's answer for every fetched story and paper, cached by source key in
`corpus/work/jev-about-ai-raw.json`), `scripts/corpus/build_corpus.py` (`add_history`, the twin links, the cap).

## The advisor's pushback, and what was done

The verdict: the principle is right, but as first written the plan fixed the time series and broke the pooled views.

1. **arXiv: primary cs.HC only. Taken.** Primary filing is the venue-like rule: the authors filed it under HCI first.
   The advisor's rough test found benchmark-style abstracts (benchmark words, no user-study words) in 5% of primary
   papers against 18% of cross-lists (cs.CL 28%, cs.CV 39%). Peter does not want benchmark papers. Cost: 371 of the
   953 old arXiv items were cross-lists and leave, and some cs.SE and cs.CY papers on developers and society are lost.
   Cross-lists stay in the raw files and Jev was asked about them too, so "cross-lists in" can be checked later.
2. **One size cap for pooled views. Taken.** The word rule alone calls 62% of primary cs.HC papers about AI, about
   three times the venue papers. Projected, arXiv would make half of the phrase pairs that build the currents, and
   one vote per item would not fix it: the problem is stream size. So wherever sources are pooled, arXiv and Hacker
   News each count as at most 1,500 items (the size of the talks lens), a fixed sample spread over quarters in
   proportion (seeded). Time views and counts use every item.
   - Map: centring, layout and clusters are fitted on the capped set; every other item is placed on that map.
   - Vocabulary: the 3-item floor is weighted (an arXiv or HN item counts 1,500 / stream size), so a large stream
     cannot fill the vocabulary with rare jargon.
   - Currents: only fitted items vote; Hacker News titles (a median of one kept phrase) are placed afterwards, like
     podcasts. Pairs are counted fractionally (each pair within an item counts 1/(k-1); Perianes-Rodriguez, Waltman
     and van Eck 2016): each phrase in an item links with a total weight of 1, so an item weighs half its number of
     phrases rather than the square of it. A chaptered talk still weighs more than a short abstract, but linearly. Argued on one point: the
     advisor suggested a fresh capped sample in each of the 30 consensus runs; this build uses one fixed sample and
     instead measures how much three other draws move the result (check below). If the draws move the currents more
     than resampling does, the per-run draw goes in. They did (0.55 against 0.68), so it went in: each of the 30 runs
     now draws its own sample, and three other sets of 30 draws then agree at 0.88 to 0.89.
3. **Twins are linked, not removed. Taken.** 35% of venue papers have an exact-title twin on arXiv (CHI 342 of 779).
   Removing twins would hollow out early quarters unevenly. One work, two appearances: it counts in both series at
   its own date, is one dot on the map (the preprint sits on its venue paper) and has one vote in pooled views
   (`twin_of` on the preprint, `twin` on the venue paper). Matched by DOI, then title.
4. **Newsletters dropped. Taken.** 75 posts cannot carry a series; a 90-day overlay on a 23-month axis reads as a
   trend at the right edge; the list was Peter's own reading, which is why Bluesky left. Simon Willison is already in
   through Hacker News (73 stories at 150+ link to his site, 59 of them about AI). A later option: backfill whole from archives, labelled curated.
5. **Hacker News: keep the fixed 150 bar; title only. Taken.** One sentence to state; about one front page a day.
   Title only is fine for the flag (the advisor read 40 single-word hits; 39 were about AI) and weak for phrases (median one kept
   phrase per title), which is why HN does not vote in currents.
6. **Do not end the window early; refetch November after 8 Dec. Taken.** The corpus keeps HN to 30 Nov; the last
   days' points were a snapshot (6% of stories sit at 150 to 159 points). Refetched on 2 Dec 2026, two days after the
   window closed: 3 more stories at 150+ (977 against 974): a neurosurgery history, Advent of Code and an S3 feature, none about AI by the word rule.
7. **The AI flag on these populations is untested: audit as a gate. Taken.** About 600 new items, stratified by source,
   flag cell and half-year, judged by two independent agents who read the whole abstract (not the first 600
   characters). Pass: precision and recall at 90% or more, no half-year off by more than 5 points.
8. **Show the AI share as a band, never compare levels across sources, keep venues off time lines until they are
   whole, show co-movement as lines (with a shuffle baseline before any highlighted pair). Taken for the design
   rounds;** these are page rules, written here so the sketches follow them.
9. **Dates. Noted.** arXiv text is the latest version while its date is the first. For twins the venue date is a
   median 70 days after the first arXiv version, so venue lines lag by construction: arXiv is the research clock.

## Checks after the rebuild

Scripts: `scripts/corpus/ai_flag_audit_history.py` (`corpus/work/ai-audit-history.json`),
`scripts/corpus/history_checks.py` (`corpus/work/history_checks.json`), `scripts/corpus/currents_stability.py`
(`corpus/work/currents_stability.json`).

**1. The AI flag on the new items (the gate).** 828 items drawn from 32 strata (source, flag cell, half-year), each
judged by two independent agents who read the whole abstract; they agreed on 807 and an adjudicator settled 21.
Weighted by stratum size:

| Source | Precision | Recall | Kept | AI items estimated |
| --- | ---: | ---: | ---: | ---: |
| arXiv | 93% | 99% | 6,359 | 5,942 |
| Hacker News | 97% | 87% | 4,696 | 5,240 |

arXiv passes (every half-year within 5 points). Hacker News fails on recall: the first 76 stories both methods
rejected held 2 about AI, one hit in 19 swung a half-year by 18 points, so 240 more were judged (13 of 316 about AI
in all). The misses are essays and lab posts whose AI angle is only in the linked article ("The hype is the product",
a statement on anthropic.com). Showing Jev the linked domain caught 2 of 13. The miss rate does not drift across
half-years (1, 6, 4 and 2 of 79; chi-square p = 0.19). Ruling: go ahead, report HN's AI share as a band, never as
one number. A story whose title does not say AI adds no AI phrase either way.

**2. Completeness.** Hacker News: every month matched Algolia's own count at fetch time (`corpus/work/hn-algolia-month-counts.json`; asked again later, November had one more story, which had crossed 150 points since), no day is empty (10 to 50 stories a day),
all 726 stories of the old sample are in. arXiv: all 957 papers of the old sample are in the fetch.

**3. The points bar.** HN's AI share by half-year (2025-H1 to 2026-H2): 19%, 20%, 25%, 28% at 150+ points;
21%, 22%, 28%, 32% at 300+; 19%, 20%, 26%, 30% for the top 20 stories of each day. The bar moves the level by a few
points and keeps the shape.

**4. Old samples against the new rule, same windows.** Hacker News, last 90 days: the old sample held 553 AI
stories, the new rule finds 825 (every old one plus 272 the 200-a-week cap and the substring filter missed). arXiv,
last 120 days: 953 then, 1,213 now; 582 in both, 631 new, and 371 old cross-lists left by the primary rule.

**5. Twins.** 622 of the 1,912 venue papers (33%) are linked to an arXiv preprint. Of the 811 preprints whose comment
names a tracked venue, 356 are linked; the rest are accepted at proceedings not in the corpus (later years, or papers
the keyword-sampled venues did not pick).

**6. Vocabulary.** Kept phrases found in one stream only: 17% before the history, 8% after (talks 207, YC 46, venues
27, arXiv 25). The weighted floor kept arXiv jargon out: 3,688 kept phrases against 3,802 before.

**7. Currents.** With one fixed arXiv sample, three other draws agreed with the result at 0.52 to 0.57 against 0.65
to 0.72 for 90% resamples (`corpus/work/map-currents-history.log`), so the per-run draw went in. Now: 90% resamples agree at 0.72 on average, other sets of
draws at 0.88 to 0.89; letting every arXiv paper vote gives 0.43, no arXiv 0.61, whole counting 0.77. The cap
matters, the draw no longer does. Shares of what shapes the currents (fractional weight, one draw): talks 34%,
venue papers 30%, arXiv 25%, YC 11%; with whole counting talks would be 45%.

**8. Time.** For the 20 most common phrases in arXiv, two random halves of arXiv give per-quarter shares that
correlate at a median of 0.57 (lowest -0.55). Single-phrase lines per quarter are noisy: draw them with intervals,
or by half-year, and only where a phrase has 30 or more items in that source.

**9. Still open.** The map was fitted only on
the capped set; a comparison with a fit on every item was not run. Venue papers are still keyword samples: show them
on the map, not as time lines, until they are taken whole.

## The venues taken whole (1 Dec 2026, overnight)

Peter: take the venues whole too, and drop the companion and adjunct tracks. Done the same way as the history.

- **Source.** Semantic Scholar's venue search is patchy (86 DIS 2025 papers against 219 registered), so the venues
  come from Crossref, where ACM registers every paper: CHI, DIS, IUI and C&C 2025 and 2026 by the exact title of each
  main proceedings volume, and PACM HCI by ISSN for every article dated 2025 or 2026. Crossref names no conference per
  PACM HCI article, so CSCW alone cannot be cut out; the whole journal is taken (CSCW, CHI PLAY, MobileHCI and
  others). Abstracts and citations from Semantic Scholar by DOI. `scripts/corpus/fetch_venues.py`.
- **Volume.** 5,130 papers (CHI 2,951, PACM HCI 1,167, DIS 506, C&C 296, IUI 210); every main-track paper of the old
  keyword samples (1,257) is among them. 2,410 are about AI by the word rule or Jev and stay; UIST stays whole.
  Companion and adjunct tracks (198 keyword-sampled papers) left.
- **Audit (the gate).** 608 papers from 40 strata (venue, flag cell, year), the large "neither" strata drawn larger
  before judging (40 per year for CHI and PACM HCI, 25 for DIS and C&C); two independent judges per paper reading the
  whole abstract, 20 settled by an adjudicator. Weighted by stratum size: precision 92%, recall 99.9% overall; CHI
  93% and 100%, PACM HCI 91% and 100%, DIS 92% and 100%, IUI 94% and 99%, C&C 86% and 100% (IUI and C&C are under
  300 papers, so not gated). Passed. `scripts/corpus/ai_flag_audit_venues.py`, `corpus/work/ai-audit-venues.json`.
- **Twins.** 910 venue papers are linked to an arXiv preprint. Of 811 preprints whose comment names a tracked venue,
  517 are linked (was 356 with the keyword samples).
- **The map's cap, checked.** Fitted on every item instead of the capped set, the map groups differently (adjusted
  Rand index 0.47 at 14 regions and at 64 clusters) and its two most one-sided regions are 89% and 76% Hacker News;
  with the cap the most one-sided region is 70% Hacker News (`scripts/corpus/map_cap_check.py`, `corpus/work/map_cap_check.json`).
  After the chapter fix (2 Dec 2026; `research/spoken.md`): 0.50 for regions and 0.46 for clusters, uncapped 91% and
  78% Hacker News, and with the cap the most one-sided region is now 89% Hacker News. The fit moves with small input
  changes, so the 70% was partly that fit's luck.
- **Currents.** 52, from 2,187 phrases. Resamples agree at 0.72, other sets of arXiv draws at 0.81 to 0.84; letting
  every arXiv paper vote gives 0.45, no arXiv 0.62, whole counting 0.73. What shapes them: venue papers 39%, talks
  29%, arXiv 22%, YC 10%. After the chapter fix (2 Dec): 48 from 2,120 phrases; resamples 0.71, other draws 0.83
  to 0.85, every arXiv paper 0.45, no arXiv 0.65, whole counting 0.81; venue papers 40%, talks 27%, arXiv 23%, YC 10%.
- **Vocabulary.** 4,177 kept phrases; 7% are found in one stream only (after the chapter fix of 2 Dec: 4,104 and
  7.0%, talks 188, YC 44, venues 43, arXiv 12, podcasts 1). Every research paper now has a Jev contribution
  label (`scripts/corpus/jev_contribution.py`).
