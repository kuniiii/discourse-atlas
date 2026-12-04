# References as a deeper layer: a measured verdict

3 Dec 2026. Advisor probe. Question (Peter): "a deeper layer connection though is references from papers,
including to companies -- in what way could it enrich the map or would just complicate the pipeline without
real impact?"

Every number here comes from a script in this folder. Corpus: `corpus/items.jsonl`, 16,967 items, of which
9,226 research items (8,316 works once a preprint and its venue twin count as one).

## Verdict

Do not make references a map layer. They live inside one lens. Scholarly references give zero direct links
to talks, Hacker News, YC companies or podcasts, and they cover 34% of all items today (54% at the very best).

Do one small step later, after the full-text rebuild: reference lists as threads on the item layer
("builds on", "built on here", "papers that cite this launch"). About 250 fetch calls, no key, no money.

What would change this verdict: a full Crossref run that shows far more than 7% of venue papers citing a page
that is also a Hacker News story, or a second source that makes the links inside the corpus much denser.

## What was measured

### (a) Paper to paper citations (OpenAlex)

- Route: OpenAlex works API, no key, 50 DOIs per call, `referenced_works`. Data is CC0.
- Coverage: 5,705 of 8,316 research works have a reference list (69%). That is 34% of all corpus items.
  Venue papers 2,714 of 2,867. arXiv-only preprints 2,991 of 5,449.
- Holes: UIST 2025 (74 of 206 found). Older preprints (found rate by quarter in a 600 sample: 22% for
  2025-Q1, 94% for 2026-Q4). OpenAlex folds a preprint into its published version, so the arXiv DOI misses it.
- Semantic Scholar fills the holes: of 149 venue papers OpenAlex missed, 148 found, all with references.
  Of 200 missed preprints, 200 found, 187 with references. One batch call. But it is a second id space and
  the keyless pool answered 429 twice before it answered.
- References: 337,639 instances, 172,231 distinct cited works. Median 73 per venue paper, 36 per preprint.
- Inside the corpus: 9,831 citations (2.9% of all reference instances). 2,771 papers cite a corpus paper
  (49% of those with a list, median 2 each). 2,065 works are cited from inside (25%). 3,764 works are
  touched at all: 45% of research works, 22% of all items. This is a lower bound (see the holes).
- Time: 8,878 of the 9,831 come from 2026 papers. Median 12 months from cited to citing paper.
- Against meaning: the cited corpus paper is among the 15 nearest by title meaning in 15% of cases, and
  beyond rank 1,000 of 8,316 in 33%. 57% of the citations cross a codebook region (5,630 of 9,831).
  In a sample of 400, 92 are both in another region and beyond rank 1,000.
- Example: "The Impact of Generative AI on Critical Thinking" (R1, CHI 2025) is cited by 122 corpus papers
  from 15 regions (Trust and reliance 31, AI in education 23, Research and writing tools 18, UI and product
  design 15, AI coding 6). It is also a Hacker News story (H2311, 203 points).
- Example of a far citation: R1911 "UnexpectedParrots: Iterating Behavioral Experiment Design..." (Research
  and writing tools) cites R830 "Revibing Code from Papers: Reimplementing HCI Artifacts" (AI coding), rank
  6,136 by title meaning.
- 462 of the 2,065 cited works are cited from 3 or more other regions.

### (d) Shared references (bibliographic coupling)

- Set: 5,491 works with 10+ references. 73% have a partner that shares 5+ references, 34% one that shares 10+.
- Against title meaning (all 5,491): 1.17 of the 10 nearest are the same. 39% of papers share none.
- Against abstract meaning (2,693 venue papers, bge-small on title plus abstract, made here): 2.11 of 10 are
  the same. Title meaning against abstract meaning: 3.62 of 10. Chance: 0.04. A third of coupling
  neighbours sit beyond rank 200 by abstract meaning. So this is a different signal, also against full text.
- The reverse: the nearest paper by abstract meaning shares no reference in 21% of cases, under 3 in 48%.
- Regions (honesty check): a paper's 10 coupling neighbours are in its own region 44.5% of the time. For
  abstract meaning 51.9%, for title meaning 47.8%, by chance 9%. Louvain communities on the coupling graph
  agree with the 18 regions about as well as communities on meaning do (NMI 0.30 against 0.33). The regions
  hold under a signal the codebook never saw.
- Where citations disagree with meaning most: AI in education (0.42 against 0.63), Robots and self-driving
  (0.25 against 0.42), Voice and speech (0.19 against 0.35). These papers share a topic but cite general HCI.
- Links meaning misses: 195 pairs with 8+ shared references that sit beyond rank 150 by abstract meaning.
  R1407 "OntoScope: Using a Divergent-Convergent Interaction Framework..." and R6 "Human Creativity in the
  Age of LLMs: Randomized Experiments on Divergent and Convergent Thinking" share 18 references, rank 766.
  R11 "Understanding the LLM-ification of CHI" and R87 "How CO2STLY Is CHI?" share 70, rank 449.
- The shared classics are method boilerplate at the top: "Using thematic analysis in psychology" (816
  papers), "Guidelines for Human-AI Interaction" (418), NASA-TLX (328). A plain "most cited" list is dull.
- Per region the distinctive references are good. AI coding: "Grounded Copilot" (33 of its 60 citing papers
  are in the region). Data visualization: "Vega-Lite" (46 of 70). Chatbots and companions: "My Chatbot
  Companion" (58 of 89). Full table in `out/refmeta_analysis.json`.
- Cited works by company authors (OpenAlex institution type): 16% of 896 random reference instances with
  institution data. Among the 400 most cited works, 124 have a company author and take 31% of the citations:
  Microsoft 34 works, Google 27, IBM 8, OpenAI 6. Big labs, not startups.
- Age of cited works (random 1,000 instances): to 2014 25%, 2015-19 16%, 2020-22 19%, 2023-24 27%, 2025-26 14%.

### References to companies: web pages in reference lists (Crossref)

- The brief assumed Crossref references are often closed. For these ACM venues they are open: 199 of 200
  sampled venue papers have a full list (17,528 entries, median 85). OpenAlex lists only the works it can
  resolve (a median 90% of a paper's Crossref count). 12.4% of the entries are a bare URL with no DOI, and
  those were read from Crossref.
- 63 of 199 papers (32%) cite a page of a named company. OpenAI 37 papers, Google 21, Microsoft 14, Apple
  10, Anthropic 9, Meta 6. In 91 of these 100 paper to company links the abstract does not name the company
  or its products. Abstracts name a product or company phrase in 12% of research items (1,076 of 9,226).
- YC companies: 0 references to any of 1,314 YC company sites in the 17,528 entries.
- Exact page match with a Hacker News story: 14 of 199 papers (7%), 20 links, 16 stories; 12 of the 20 are
  company launch pages, 6 are arXiv pages. R713 cites "Claude 4" (H3746, 2,013 points). R1223 "Compass vs
  Railway Tracks: Unpacking User Mental Models..." cites Claude Sonnet 4.5 (H7173), Cowork (H10303),
  "Introducing deep research" (H871) and Perplexity Deep Research (H1237).
- A hint, small sample: OpenAI pages are cited by 20 of 85 papers from 2025 and 17 of 114 from 2026;
  Anthropic pages by 2 of 85 and 7 of 114. Not a finding until the full set is fetched.

### (c) Links already in the data

- Exact cross-lens links: 47 in total. 26 Hacker News stories link to a YC company's own site, 10 HN titles
  with a YC batch tag match a corpus company, 11 talk orgs are a corpus YC company.
- 124 HN stories link to arXiv. None of those papers is in the corpus. 21 link to YouTube, none to a corpus
  talk or episode. 1 HN title is a corpus paper (H2311 and R1, above).
- Through reference lists: of the 124 HN-linked arXiv papers, 111 are in OpenAlex and 32 are cited by a
  corpus paper (287 citations). "Your Brain on ChatGPT" (H4312, 391 points): 58 corpus papers. "LLMs get
  lost in multi-turn conversation" (H3568, 374 points): 25. This is the only link from papers to another
  lens that scholarly references produce, and it reaches under 1% of HN stories.

### (b) Product and company names in text

- The phrase layer already holds this. 492 kept product and org phrases. Items that carry one: research
  1,076 of 9,226 (12%), talks 65%, podcasts 86%, HN 36%, YC 29%. 1,496 research item to product/org links.
- Beyond meaning: 43 products appear in research and in another lens (5+ each), 857 paper to product links.
  In 485 of them (57%) none of the paper's 15 nearest items by title meaning carries the same product. The
  name sits only in the abstract in 734 of 857, so the full-text space will close part of this gap.
- Ambiguity: of the 11 research items that carry the product phrase "cursor", 9 mean the pointer (A3608
  mouse cursor, A7170 Bubble Cursor) and 2 the product (A1278, A4387). In research text "Linear" is the
  word 152 times and capitalised mid-sentence 11 times.
- YC names matched as text in other lenses: 998 links, 932 from dictionary-word names ("Current" 181,
  "Narrative" 69). Of the 66 from other names, a hand check of 40 found about 15 right. Of 17 research links
  in that check, 2 are real (R2446 on RentAHuman, A7297 on Knowlify).

## What the reader would get, ranked

1. Item layer, papers: "builds on" and "built on here". 3,764 works get at least one link. The neighbour is
   an item, has a reason ("cites"), and is often far in meaning. That is the flaneur's unexpected neighbour.
2. Item layer, HN stories: "N papers here cite this". 32 linked arXiv papers qualify now. Launch
   pages (Claude 4, deep research) need the Crossref lists; the sample suggests roughly 7% of venue papers
   carry such a link. This is the one honest paper to company thread, and it is exact (URL match, no names).
3. Region layer: "what the papers here stand on", five named works per region. About 100 titles in all.
4. Method page: one line. Regions checked against citations (44.5% against 51.9% for meaning, 9% by chance).
   Already computed here, no pipeline step needed.

Skip:
- Drawn citation edges on the map, and citations as an input to placement. Only papers have them, so they
  would pull research into its own island. That breaks "one complete map".
- Influence over time. 90% of the inside citations come from 2026 papers. Two years is too short.
- YC name matching (about 39% precise) and a link layer from exact URLs (47 links).
- A "most cited" list (method boilerplate) and company authorship as a layer (it is one sentence).

## Cost

- OpenAlex: 186 list calls for every research item (58 venue, 128 arXiv), about 7 minutes at a 2 second gap.
  $0.0001 a call against a free keyless allowance of $0.10 a day per IP. On a rebuild only new items are
  fetched (a reference list does not change), so a monthly run is a handful of calls.
- Crossref: 58 calls for all 2,867 venue papers (50 DOIs a call). Needed only for web-page references.
- Semantic Scholar: an estimated 10 to 30 batch calls would close the holes (not run). Its licence was not
  read in this run.
- Local work: a set intersection for inside citations, seconds. The whole analysis, coupling for 5,491
  papers included, ran in a few minutes under 4 GB.
- Failure modes: preprint and published version are two records (inside citations are undercounted; the
  twins table helps); OpenAlex lags on some proceedings (UIST 2025); name matching false positives (above);
  lens asymmetry, since papers get a richer card than talks or companies.
- OpenAlex offers a free key ($1 a day) in exchange for an email address. Not requested. That is Peter's call.

## A flaw found on the way (phrase layer, not references)

The product phrase "cursor" is wrong for 9 of its 11 research items. A casing rule (capitalised
mid-sentence) would fix this class: Cursor 8 capitalised against 19 lower case, Claude 86 against 2.

## What went wrong in this run

- `embed_abstracts.py` first ran with fastembed's default cache. It downloaded the bge-small model (5 files,
  65 MB) from huggingface.co outside polite and wrote to `/tmp/fastembed_cache`, although the model was
  already in `~/.cache/fastembed`. The script now loads from the local cache only. The stray folder was
  moved to this session's scratchpad.
- One Crossref call answered 400 (a wrong field name in `select`). Fixed, no block.

## Fetch log (agent string "canon-atlas/0.5 (references probe)")

- api.openalex.org: 219 requests, all 200 (1 test, 58 venue, 12 + 116 arXiv, 29 reference metadata, 3 HN
  arXiv). About $0.022 of the free daily allowance. No key, no mailto.
- api.crossref.org: 5 requests (4 answered 200, 1 answered 400).
- api.semanticscholar.org: 3 requests (2 answered 429, then 1 answered 200).
- arxiv.org: none.

## Files

Scripts: `common.py`, `fetch_openalex.py`, `fetch_refmeta.py`, `crossref_sample.py`, `s2_gap_sample.py`
(the four that fetch), `cite_analysis.py`, `examples_in_corpus.py`, `refmeta_analysis.py`,
`crossref_vs_abstract.py`, `crossref_url_bridge.py`, `links_local.py`, `hn_title_match.py`, `names_local.py`,
`product_vs_meaning.py`, `embed_abstracts.py`.

Results in `out/`: `cite_analysis.json` and `.log` (a, d), `examples_in_corpus.json`, `refmeta_analysis.json`
(named classics, companies, per-region references, HN bridge), `crossref_sample.json`,
`crossref_vs_abstract.json`, `crossref_url_bridge.json`, `crossref_company_by_year.json`,
`links_local.json`, `hn_title_match.json`, `names_local.json`, `product_vs_meaning.json`,
`s2_gap_sample.json`. Raw rows: `oa-venue.json`, `oa-arxiv.json`. Raw responses: `cache/`.
