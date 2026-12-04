# Data profile: what the AI canon atlas data can and cannot support

Made by `scripts/profile.py` on 2026-11-30. Every number below comes from that script; the full output is `data/derived/profile.json`. Rerun with `python3 scripts/profile.py` after the data is copied again.

Themes and currents are a model's clustering (Claude, 30 Nov 2026), not facts. Items, dates, sources, links, views, cites and points are facts from the sources.

## 1. At a glance

| Lens | Items | Sources | Dates | Per half-year 2025-H1 / 2025-H2 / 2026-H1 / 2026-H2 |
| --- | --- | --- | --- | --- |
| talks | 1,359 | 10 | 2025-02 to 2026-11 | 375 / 17 / 914 / 53 |
| research | 2,591 | 7 | 2025-01-10 to 2026-11-27 | 421 / 173 / 754 / 1,243 |
| news | 957 | 36 | 2026-08-31 to 2026-11-30 | 0 / 0 / 0 / 957 |

Read the last column before drawing any time axis. Each lens was sampled differently:

- Talks exist in 7 of 22 months. They sit on conference months only. 2025-H2 is 17 talks (all CODE 2025 online) and 2026-H2 is 53 (all CODE 2026).
- Research 2026-H2 is 1,243 items, 80% of them arXiv preprints from 2026-08-02 to 2026-11-27. No other half-year has any arXiv item.
- News covers 92 days, 2026-08-31 to 2026-11-30. It has nothing before that.

**Denominators.** A share is always `items of a theme (or current) in lens L and period P / all items of lens L in period P`. The denominators are the per half-year counts above. For year-on-year comparisons this profile uses all talks (392 in 2025, 967 in 2026) and venue papers only (594 in 2025, 1,002 in 2026; same six venues both years, arXiv left out).

## 2. Sources

### Talks by conference

| Conference | Month | Talks | With views | Median views | Max views |
| --- | --- | --- | --- | --- | --- |
| AI Engineer Summit NY 2025 | 2025-02 | 69 | 69 | 9,600 | 605,000 |
| AI Engineer World's Fair 2025 | 2025-06 | 304 | 0 | n/a | n/a |
| AI Engineer World's Fair 2025 online | 2025-06 | 2 | 0 | n/a | n/a |
| AI Engineer CODE 2025 online | 2025-11 | 17 | 17 | 3,000 | 84,000 |
| AI Engineer NYC 2026 | 2026-02 | 160 | 160 | 9,350 | 521,000 |
| AI Engineer NYC 2026 online | 2026-02 | 1 | 0 | n/a | n/a |
| AI Engineer Europe 2026 | 2026-04 | 202 | 195 | 9,700 | 2,200,000 |
| AI Engineer World's Fair 2026 | 2026-06 | 544 | 539 | 6,600 | 784,000 |
| AI Engineer World's Fair 2026 online | 2026-06 | 7 | 2 | 64,500 | 110,000 |
| AI Engineer CODE 2026 | 2026-11 | 53 | 53 | 24,000 | 2,000,000 |

### Research by venue

| Venue | Papers | Dates | Distinct dates |
| --- | --- | --- | --- |
| arXiv cs.HC | 995 | 2026-08-02 to 2026-11-27 | 118 |
| CHI | 791 | 2025-04-25 to 2026-04-13 | 2 |
| PACM HCI | 199 | 2025-01-10 to 2026-11-20 | 16 |
| UIST | 196 | 2025-09-27 to 2026-11-02 | 3 |
| DIS | 169 | 2025-07-04 to 2026-06-12 | 3 |
| IUI | 169 | 2025-03-24 to 2026-03-22 | 2 |
| C&C | 72 | 2025-06-22 to 2026-07-13 | 2 |

Venue papers carry proceedings dates, so a venue-year is one or a few dates, not a spread. Only arXiv has daily dates.

### Research mix per half-year

| Half-year | Papers | Made of |
| --- | --- | --- |
| 2025-H1 | 421 | CHI 292 (69%), IUI 59 (14%), PACM HCI 44 (10%), C&C 26 (6%) |
| 2025-H2 | 173 | PACM HCI 72 (42%), DIS 54 (31%), UIST 47 (27%) |
| 2026-H1 | 754 | CHI 499 (66%), DIS 115 (15%), IUI 110 (15%), PACM HCI 30 (4%) |
| 2026-H2 | 1,243 | arXiv cs.HC 995 (80%), UIST 149 (12%), PACM HCI 53 (4%), C&C 46 (4%) |

Each half-year of research is a different set of venues. 2025-H1 and 2026-H1 are mostly CHI. 2026-H2 is mostly arXiv.

### News by outlet

News has three families: Hacker News 731, newsletters 89, Bluesky posts 137 from 29 accounts.

| Outlet | Items | Dates |
| --- | --- | --- |
| Hacker News | 731 | 2026-08-31 to 2026-11-30 |
| Simon Willison | 30 | 2026-11-18 to 2026-11-29 |
| Latent Space | 20 | 2026-11-13 to 2026-11-30 |
| Interconnects (Nathan Lambert) | 17 | 2026-09-08 to 2026-11-30 |
| Import AI (Jack Clark) | 12 | 2026-09-07 to 2026-11-30 |
| AINews (smol.ai): daily recap of AI X, Reddit, Discord | 6 | 2026-09-01 to 2026-09-09 |
| One Useful Thing (Ethan Mollick) | 4 | 2026-09-18 to 2026-11-09 |

Bluesky circles (from the source label): What the crowds read 100, Wider circle 21, Ink & Switch 11, Observable 3, tldraw 1, GitHub Next 1.

### News per week (weeks start Monday)

| Week of | All | Hacker News | Newsletters | Bluesky |
| --- | --- | --- | --- | --- |
| 2026-08-31 | 65 | 62 | 3 | 0 |
| 2026-09-07 | 62 | 54 | 8 | 0 |
| 2026-09-14 | 61 | 59 | 2 | 0 |
| 2026-09-21 | 65 | 62 | 3 | 0 |
| 2026-09-28 | 56 | 54 | 2 | 0 |
| 2026-10-05 | 48 | 45 | 3 | 0 |
| 2026-10-12 | 53 | 51 | 2 | 0 |
| 2026-10-19 | 53 | 49 | 4 | 0 |
| 2026-10-26 | 69 | 66 | 3 | 0 |
| 2026-11-02 | 59 | 57 | 2 | 0 |
| 2026-11-09 | 63 | 58 | 5 | 0 |
| 2026-11-16 | 143 | 57 | 21 | 65 |
| 2026-11-23 | 149 | 55 | 28 | 66 |
| 2026-11-30 | 11 | 2 | 3 | 6 |

The last two full weeks have about twice the items of earlier weeks, because Bluesky and most newsletter items start there. The last row is one day. Hacker News alone is a steady weekly series.

## 3. Time: months, half-years and gaps

| Month | Talks | Research | News |
| --- | --- | --- | --- |
| 2025-01 | 0 | 6 | 0 |
| 2025-02 | 69 | 0 | 0 |
| 2025-03 | 0 | 59 | 0 |
| 2025-04 | 0 | 292 | 0 |
| 2025-05 | 0 | 34 | 0 |
| 2025-06 | 306 | 30 | 0 |
| 2025-07 | 0 | 54 | 0 |
| 2025-08 | 0 | 0 | 0 |
| 2025-09 | 0 | 51 | 0 |
| 2025-10 | 0 | 68 | 0 |
| 2025-11 | 17 | 0 | 0 |
| 2025-12 | 0 | 0 | 0 |
| 2026-01 | 0 | 0 | 0 |
| 2026-02 | 161 | 0 | 0 |
| 2026-03 | 0 | 114 | 0 |
| 2026-04 | 202 | 510 | 0 |
| 2026-05 | 0 | 2 | 0 |
| 2026-06 | 551 | 128 | 0 |
| 2026-07 | 0 | 46 | 0 |
| 2026-08 | 0 | 263 | 1 |
| 2026-09 | 0 | 328 | 282 |
| 2026-10 | 0 | 247 | 244 |
| 2026-11 | 53 | 359 | 430 |

- talks: 7 of 22 months in its own range have items. Empty months: 2025-03, 2025-04, 2025-05, 2025-07, 2025-08, 2025-09, 2025-10, 2025-12, 2026-01, 2026-03, 2026-05, 2026-07, 2026-08, 2026-09, 2026-10.
- research: 17 of 23 months in its own range have items. Empty months: 2025-02, 2025-08, 2025-11, 2025-12, 2026-01, 2026-02.
- news: 4 of 4 months in its own range have items. Empty months: none.

A monthly line for talks or research is mostly zeros and spikes. Half-years are the finest grain that holds together, and even then talks 2025-H2 and 2026-H2 are small samples.

## 4. Popularity signals

| Signal | n | min | p25 | median | p75 | p90 | p99 | max | Gini | Top 10% hold | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Talk views | 1,035 | 367 | 4,000 | 7,600 | 17,500 | 50,200 | 494,140 | 2,200,000 | 0.78 | 72% | 324 talks have no count |
| Paper cites | 1,596 | 0 | 1 | 4 | 15 | 35 | 123 | 1,570 | 0.73 | 57% | 995 arXiv papers have no count; 343 have 0 |
| HN points | 731 | 155 | 234 | 337 | 536.5 | 770 | 1,797.9 | 2,935 | 0.34 | 27% | all 731 HN titles parse |

Views and cites are very skewed: the top 10% of talks hold 72% of all views, the top 10% of papers 57% of all cites. HN points are much flatter (Gini 0.34), because only stories with 155+ points came in. Use a log scale or ranks for views and cites.

**Views.** All 304 World's Fair 2025 talks have no view count, so 2025 talk popularity rests on Summit NY 2025 and CODE 2025 only. About 97% of view counts are multiples of 100 (YouTube rounds them). Newer videos have had less time to collect views.

| # | Talk (title only) | Speaker (parsed) | Conference | Views |
| --- | --- | --- | --- | --- |
| 1 | [Full Walkthrough: Workflow for AI Coding](https://www.youtube.com/watch?v=-QFHIoCo-Ko) | Matt Pocock | Europe 2026 | 2,200,000 |
| 2 | [All Code Is Slop (Except Mine)](https://www.youtube.com/watch?v=O_zcc6Xl12g) | Lauren Tan | CODE 2026 | 2,000,000 |
| 3 | ["Software Fundamentals Matter More Than Ever"](https://www.youtube.com/watch?v=v4F1gFy-hqg) | Matt Pocock | Europe 2026 | 1,500,000 |
| 4 | [How I cloned Adobe with AI](https://www.youtube.com/watch?v=UCL4K36SHp0) | Brandon Thomas | CODE 2026 | 1,300,000 |
| 5 | [Rethinking Claude Code Best Practices](https://www.youtube.com/watch?v=vlfCjWuv4es) | Lydia Hallie | CODE 2026 | 1,100,000 |
| 6 | [Jev CEO: I made ChatGPT, now I'm building what's next](https://www.youtube.com/watch?v=cJ0EOzey--o) |  | World's Fair 2026 | 784,000 |
| 7 | [Why Software Factories Fail](https://www.youtube.com/watch?v=Ib5GBkD555M) |  | World's Fair 2026 | 682,000 |
| 8 | [How We Build Effective Agents](https://www.youtube.com/watch?v=D7_ipDqhtwk) | Barry Zhang | Summit NY 2025 | 605,000 |
| 9 | [Building pi in a World of Slop](https://www.youtube.com/watch?v=RjfbvDXpFls) | Mario Zechner | Europe 2026 | 597,000 |
| 10 | [Why Agentic Systems Need Ontologies](https://www.youtube.com/watch?v=Sir59K8ZDPU) | Frank Coyle | World's Fair 2026 | 553,000 |

**Cites.** Only venue papers have cites (OpenAlex). The median 2025 paper has 18 cites, the median 2026 paper 2; 2025 papers hold 81% of all cites. Cites measure age as much as attention. Rank within a venue-year only.

| Venue-year | Papers | Zero cites | Median | p90 | Max |
| --- | --- | --- | --- | --- | --- |
| CHI 2025 | 292 | 0% | 26.5 | 81.6 | 1,570 |
| PACM HCI 2025 | 116 | 3% | 15 | 58.5 | 204 |
| IUI 2025 | 59 | 3% | 11 | 50.2 | 257 |
| DIS 2025 | 54 | 2% | 10 | 26.5 | 92 |
| UIST 2025 | 47 | 6% | 8 | 23.8 | 54 |
| C&C 2025 | 26 | 15% | 7 | 34 | 82 |
| CHI 2026 | 499 | 9% | 4 | 15 | 124 |
| UIST 2026 | 149 | 76% | 0 | 2.2 | 24 |
| DIS 2026 | 115 | 46% | 1 | 4 | 32 |
| IUI 2026 | 110 | 34% | 1 | 9.1 | 55 |
| PACM HCI 2026 | 83 | 54% | 0 | 7 | 44 |
| C&C 2026 | 46 | 83% | 0 | 1 | 2 |

| # | Paper | Venue | Year | Cites |
| --- | --- | --- | --- | --- |
| 1 | [The Impact of Generative AI on Critical Thinking: Self-Reported Reductions in C...](https://doi.org/10.1145/3706598.3713778) | CHI | 2025 | 1,570 |
| 2 | [AppAgent: Multimodal Agents as Smartphone Users](https://doi.org/10.1145/3706598.3713600) | CHI | 2025 | 679 |
| 3 | [AI Suggestions Homogenize Writing Toward Western Styles and Diminish Cultural N...](https://doi.org/10.1145/3706598.3713564) | CHI | 2025 | 316 |
| 4 | [Limitations of the LLM-as-a-Judge Approach for Evaluating LLM Outputs in Expert...](https://doi.org/10.1145/3708359.3712091) | IUI | 2025 | 257 |
| 5 | [The Typing Cure: Experiences with Large Language Model Chatbots for Mental Heal...](https://doi.org/10.1145/3757430) | PACM HCI | 2025 | 204 |
| 6 | [MetaAgents: Large Language Model Based Agents for Decision-Making on Teaming](https://doi.org/10.1145/3711032) | PACM HCI | 2025 | 202 |
| 7 | [Fostering Appropriate Reliance on Large Language Models: The Role of Explanatio...](https://doi.org/10.1145/3706598.3714020) | CHI | 2025 | 192 |
| 8 | [Towards Human-AI Deliberation: Design and Evaluation of LLM-Empowered Deliberat...](https://doi.org/10.1145/3706598.3713423) | CHI | 2025 | 188 |
| 9 | [Human Creativity in the Age of LLMs: Randomized Experiments on Divergent and Co...](https://doi.org/10.1145/3706598.3714198) | CHI | 2025 | 176 |
| 10 | [The AI Review Lottery: Widespread AI-Assisted Peer Reviews Boost Paper Scores a...](https://doi.org/10.1145/3757667) | PACM HCI | 2025 | 154 |

**HN points.** Parsed from the bracket at the end of 731 of 731 HN titles; no other source has points. Median points by month: 2026-08 175 (n=1), 2026-09 316 (n=265), 2026-10 332 (n=231), 2026-11 378 (n=234). 720 HN items carry the linked page in `text`; top linked sites: github.com 40, anthropic.com 17, openai.com 16, arxiv.org 15, twitter.com 15, blog.google 12, cnbc.com 9, youtube.com 8.

| # | HN story (links to the HN thread) | Date | Points |
| --- | --- | --- | --- |
| 1 | [Levent Alpöge claims proof of the Generalized Riemann Hypothesis (pdf)](https://news.ycombinator.com/item?id=50574968) | 2026-11-20 | 2,935 |
| 2 | [DeepInfer: High-performance inference framework for DeepSeek models](https://news.ycombinator.com/item?id=50163277) | 2026-10-20 | 2,355 |
| 3 | [Discovery of a new OpenAI agent message board](https://news.ycombinator.com/item?id=49563355) | 2026-09-04 | 2,301 |
| 4 | [GPT-6 Astra](https://news.ycombinator.com/item?id=49554643) | 2026-09-03 | 2,279 |
| 5 | ["Dario is hyping the dangers so OSS models are illegal and he stays in control"](https://news.ycombinator.com/item?id=50615308) | 2026-11-23 | 2,027 |
| 6 | [Introducing System One Models and Jev](https://news.ycombinator.com/item?id=49717558) | 2026-09-15 | 1,989 |
| 7 | [AI-generated posters don’t have to be horrible](https://news.ycombinator.com/item?id=49764791) | 2026-09-19 | 1,902 |
| 8 | [Claude Opus 5.5](https://news.ycombinator.com/item?id=49803892) | 2026-09-22 | 1,806 |
| 9 | [GPT-6 Sol and Luna](https://news.ycombinator.com/item?id=49805509) | 2026-09-22 | 1,779 |
| 10 | [Anthropic S-1](https://news.ycombinator.com/item?id=50242939) | 2026-10-26 | 1,710 |

## 5. Text

**Talks are titles only.** The `text` field is empty for 1,359 of 1,359 talks, and 20 titles are empty too. Median title length is 8 words after removing the speaker.

**Speakers and organisations can be parsed for most talks.** A rule-based parser (dash, hyphen, colon, `Name (Org)` patterns) finds a speaker in 1,269 talks (95% of non-empty titles) and an organisation in 1,111 (83%). It finds 1,161 distinct speaker strings and 682 organisation strings; 137 titles name more than one speaker.

| Pattern | Talks |
| --- | --- |
| em dash: Name, Org | 793 |
| hyphen: Name, Org | 288 |
| em dash: Name only | 78 |
| hyphen: Name only | 56 |
| no speaker found | 50 |
| event recording (keynote block or day stream) | 20 |
| empty | 20 |
| em dash: Name only (one word: name, handle or org) | 18 |
| em dash: Name (Org) | 14 |
| en dash: Name, Org | 6 |
| colon: Name, Org | 3 |
| colon: Name only | 3 |
| colon: Name (Org) | 3 |
| with Name of Org | 2 |
| trailing (Name) | 1 |
| hyphen: Name only (one word: name, handle or org) | 1 |
| hyphen: Name (Org) | 1 |
| bar: Name, Org | 1 |
| en dash: Name only | 1 |

| Conference | Talks | Speaker found |
| --- | --- | --- |
| Summit NY 2025 | 69 | 62% |
| World's Fair 2025 | 304 | 94% |
| World's Fair 2025 online | 2 | 0% |
| CODE 2025 online | 17 | 100% |
| NYC 2026 | 160 | 98% |
| NYC 2026 online | 1 | 0% |
| Europe 2026 | 202 | 92% |
| World's Fair 2026 | 544 | 97% |
| World's Fair 2026 online | 7 | 0% |
| CODE 2026 | 53 | 96% |

Limits of the parse: Summit NY 2025 titles often have no byline. One-word bylines may be a person, a handle or a company ("Anthropic"). A comma between two people puts the second person in the org field. Org strings are not normalised ("Arize" and "Arize AI" count apart). The 20 event recordings (keynote blocks, day streams) are many talks in one video.

Top organisations in bylines: Google DeepMind 27, Microsoft 20, OpenAI 19, AWS 19, Anthropic 18, Arize AI 16, Neo4j 14, WorkOS 13, Braintrust 10, Sonar 10, NVIDIA 7, Cloudflare 7, Modal 7, Oracle 7, Google 7.

**Abstracts are cut at 700 characters.** 2,539 of 2,572 abstracts (99%) end at exactly that length, usually mid-sentence; 19 papers have no abstract (CHI 13, DIS 1, IUI 3, C&C 2). Median abstract: 96 words. Enough for topic models and a 2D map; not enough to quote a finding.

**News text is mixed.** Hacker News / linked url: 720, Bluesky / post text: 137, Newsletter / newsletter excerpt: 89, Hacker News / empty: 11. For HN, `text` is the linked page, not a summary. Newsletter excerpts are cut at 600 characters (28 at the cut). All 137 Bluesky posts have an empty title; use the text.

## 6. Themes (grouped by a model)

59 themes: talks 19, research 20, news 20. Each lens has one theme named "Other" with no key: talks 74, research 130, news 313 items. The README mentions only the news one.

Checks by code: every theme count and every `by_period` in the files matches the item dates (yes). No item is in two themes. One research item is in no theme: R1728 (arXiv cs.HC, 2026-11-08).

Shares below are within lens and half-year. A cell with fewer than 30 items in the denominator is marked with *. "2025 vs 2026" is the like-for-like test (talks: all talks; research: venue papers only); up or down means |z| >= 2.

### Talks

| Key | Theme | Items | 2025-H1 (n=375) | 2025-H2 (n=17) | 2026-H1 (n=914) | 2026-H2 (n=53) | 2025 vs 2026 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| talks:0 | The harness matters more than the model: agent architecture... | 126 | 9.6% | 5.9%* | 9.0% | 13.2% | 9.4% to 9.2%, flat (within noise) |
| talks:1 | Why AI makes you 100x faster but not your company: AI-nativ... | 113 | 10.9% | 5.9%* | 7.2% | 9.4% | 10.7% to 7.3%, down |
| talks:2 | Evals are the job, and they keep breaking: from LLM-as-judg... | 95 | 9.3% | 0.0%* | 6.5% | 1.9% | 8.9% to 6.2%, flat (within noise) |
| talks:3 | RAG is dead, long live retrieval: agentic search, knowledge... | 94 | 9.3% | 11.8%* | 6.1% | 1.9% | 9.4% to 5.9%, down |
| talks:4 | Self-improving systems: RL, post-training, continual learni... | 90 | 4.5% | 11.8%* | 7.2% | 9.4% | 4.9% to 7.3%, flat (within noise) |
| talks:5 | The lethal trifecta: agent security, identity and sandboxing | 88 | 5.3% | 0.0%* | 7.1% | 5.7% | 5.1% to 7.0%, flat (within noise) |
| talks:6 | From writing code to steering agents: the changing craft of... | 85 | 8.0% | 17.6%* | 5.0% | 11.3% | 8.4% to 5.4%, down |
| talks:7 | Context is the new code: context engineering, memory and sk... | 81 | 3.5% | 0.0%* | 7.3% | 1.9% | 3.3% to 7.0%, up |
| talks:8 | Rebuilding software interfaces for agents: MCP, tool callin... | 74 | 6.7% | 0.0%* | 5.1% | 3.8% | 6.4% to 5.1%, flat (within noise) |
| talks:other | Other | 74 | 7.2% | 5.9%* | 4.7% | 5.7% | 7.1% to 4.8%, flat (within noise) |
| talks:10 | Tokenomics: inference engineering, compute markets and what... | 66 | 3.5% | 5.9%* | 5.2% | 7.5% | 3.6% to 5.4%, flat (within noise) |
| talks:11 | Agents are distributed systems now: durable execution, obse... | 65 | 3.7% | 17.6%* | 4.8% | 7.5% | 4.3% to 5.0%, flat (within noise) |
| talks:12 | Trust but verify: vertical AI in finance, healthcare, law a... | 58 | 2.1% | 0.0%* | 5.5% | 0.0% | 2.0% to 5.2%, up |
| talks:13 | Generation is cheap, verification is expensive: review, tes... | 51 | 1.6% | 11.8%* | 3.7% | 17.0% | 2.0% to 4.5%, up |
| talks:14 | Don't just slap on a chatbot: AI UX, generative UI and taste | 50 | 4.3% | 0.0%* | 3.6% | 1.9% | 4.1% to 3.5%, flat (within noise) |
| talks:15 | Beyond text: generative media, vision and physical AI | 45 | 3.5% | 0.0%* | 3.5% | 0.0% | 3.3% to 3.3%, flat (within noise) |
| talks:16 | Latency is a budget: building voice agents that feel human | 44 | 5.1% | 0.0%* | 2.7% | 0.0% | 4.9% to 2.6%, down |
| talks:17 | Stop renting intelligence: open weights, small models, on-d... | 42 | 1.3% | 5.9%* | 3.8% | 1.9% | 1.5% to 3.7%, up |
| talks:18 | Agentic commerce: giving agents wallets | 18 | 0.5% | 0.0%* | 1.8% | 0.0% | 0.5% to 1.7%, flat (within noise) |

### Research

| Key | Theme | Items | 2025-H1 (n=421) | 2025-H2 (n=173) | 2026-H1 (n=754) | 2026-H2 (n=1,243) | 2025 vs 2026 | arXiv share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| research:0 | Authorship, ownership and homogenization in creative co-cre... | 231 | 13.3% | 10.4% | 8.4% | 7.6% | 12.5% to 10.8%, flat (within noise) | 21% |
| research:1 | Situated, embodied and proactive assistants: XR, voice, rob... | 228 | 9.7% | 8.7% | 7.3% | 9.4% | 9.4% to 8.9%, flat (within noise) | 36% |
| research:2 | Answer engines vs. learning partners in education | 216 | 9.3% | 6.4% | 9.7% | 7.5% | 8.4% to 8.7%, flat (within noise) | 37% |
| research:3 | LLMs as frontline care: mental health, coaching and clinica... | 200 | 9.3% | 9.2% | 9.0% | 6.2% | 9.3% to 8.0%, flat (within noise) | 32% |
| research:4 | Beyond the prompt box: intent expression and steerable gene... | 191 | 8.3% | 7.5% | 8.1% | 6.6% | 8.1% to 10.3%, flat (within noise) | 21% |
| research:5 | Grounded sensemaking: data analysis, visualization and scho... | 146 | 2.6% | 5.8% | 5.3% | 6.8% | 3.5% to 5.1%, flat (within noise) | 51% |
| research:6 | Silicon participants: LLMs remaking how HCI does research | 135 | 4.8% | 4.6% | 3.7% | 6.4% | 4.7% to 3.6%, flat (within noise) | 53% |
| research:7 | Generative AI as access technology and its sighted, neuroty... | 132 | 6.4% | 4.6% | 7.0% | 3.5% | 5.9% to 6.8%, flat (within noise) | 22% |
| research:other | Other | 130 | 2.9% | 6.9% | 4.4% | 5.9% | 4.0% to 4.6%, flat (within noise) | 46% |
| research:9 | Delegating to agents: oversight, interruption and the human... | 120 | 2.1% | 0.6% | 2.6% | 7.2% | 1.7% to 2.9%, flat (within noise) | 68% |
| research:10 | Privacy, platform governance and the AI harms ledger | 118 | 4.5% | 5.2% | 6.9% | 3.1% | 4.7% to 5.6%, flat (within noise) | 29% |
| research:11 | Calibrating trust: explanations, uncertainty cues and appro... | 111 | 4.8% | 1.2% | 3.0% | 5.3% | 3.7% to 3.0%, flat (within noise) | 53% |
| research:12 | Evals as sociotechnical practice: judges, benchmarks, red t... | 102 | 1.9% | 5.2% | 3.7% | 4.6% | 2.9% to 3.2%, flat (within noise) | 52% |
| research:13 | Companionship, anthropomorphism and relational AI | 99 | 2.9% | 3.5% | 3.9% | 4.2% | 3.0% to 3.6%, flat (within noise) | 46% |
| research:14 | AI joins the group: teams, meetings, deliberation and commu... | 98 | 4.3% | 7.5% | 4.0% | 3.0% | 5.2% to 3.9%, flat (within noise) | 29% |
| research:15 | Whose defaults? Cultural, identity and value bias in genera... | 86 | 4.3% | 3.5% | 4.0% | 2.6% | 4.0% to 3.3%, flat (within noise) | 34% |
| research:16 | Vibe coding and the shifting work of software | 82 | 2.9% | 1.7% | 2.8% | 3.7% | 2.5% to 2.5%, flat (within noise) | 51% |
| research:17 | Reshaping professional work, expertise and labor | 71 | 3.8% | 4.6% | 3.0% | 1.9% | 4.0% to 2.6%, flat (within noise) | 30% |
| research:18 | Cognitive offloading and the case for productive friction | 48 | 0.9% | 1.2% | 1.1% | 2.7% | 1.0% to 1.1%, flat (within noise) | 65% |
| research:19 | Sycophancy, persuasion and the new dark patterns | 46 | 1.2% | 1.7% | 2.1% | 1.8% | 1.4% to 1.7%, flat (within noise) | 46% |

### News

| Key | Theme | Items | Share of news | Made of | Median HN points |
| --- | --- | --- | --- | --- | --- |
| news:other | Other | 313 | 32.7% | Hacker News 149, Bluesky 137, Newsletter 27 | 294 |
| news:1 | The frontier release treadmill: every week a new SOTA, and... | 64 | 6.7% | Hacker News 58, Newsletter 6 | 382 |
| news:2 | Open weights are good enough: local, sovereign and distille... | 63 | 6.6% | Hacker News 53, Newsletter 10 | 418 |
| news:3 | The harness is the product: coding agents move the bottlene... | 57 | 6.0% | Hacker News 56, Newsletter 1 | 317.5 |
| news:4 | Machine-made mathematics and science: who gets credit, and... | 51 | 5.3% | Hacker News 44, Newsletter 7 | 327 |
| news:5 | Jagged capability: benchmarks, RSI claims and the widening... | 48 | 5.0% | Hacker News 25, Newsletter 23 | 275 |
| news:6 | Bubble or buildout? IPOs, debt and the missing payoff | 46 | 4.8% | Hacker News 43, Newsletter 3 | 386 |
| news:7 | Security in the LLM age: AI-found bugs and an AI supply cha... | 31 | 3.2% | Hacker News 27, Newsletter 4 | 332 |
| news:8 | Deskilling, brain fry and grief for the craft | 30 | 3.1% | Hacker News 30 | 327 |
| news:9 | Sandbagging, sabotage and the sincerity of safety talk | 29 | 3.0% | Hacker News 28, Newsletter 1 | 329.5 |
| news:10 | Whose side is the assistant on? Telemetry, training opt-out... | 29 | 3.0% | Hacker News 29 | 498 |
| news:11 | Drawing lines: AI-free as a feature, and institutions sayin... | 28 | 2.9% | Hacker News 27, Newsletter 1 | 285 |
| news:12 | Beyond next-token prediction: new architectures and buildin... | 27 | 2.8% | Hacker News 27 | 298 |
| news:13 | AI as an instrument of state and platform power | 25 | 2.6% | Hacker News 25 | 334 |
| news:14 | Slop and the collapse of the information commons | 24 | 2.5% | Hacker News 23, Newsletter 1 | 371 |
| news:15 | Inference economics and fragile dependence: outages, rate l... | 21 | 2.2% | Hacker News 21 | 236 |
| news:16 | 'Rogue' agents or negligent labs? Containment failures in t... | 20 | 2.1% | Hacker News 19, Newsletter 1 | 468 |
| news:17 | LLMs as archaeologists: reverse engineering, ciphers and lo... | 18 | 1.9% | Hacker News 17, Newsletter 1 | 318 |
| news:18 | Scraping as theft: copyright, creative labor and the traini... | 17 | 1.8% | Hacker News 15, Newsletter 2 | 241 |
| news:19 | Decision models: a new model category or classifiers with b... | 16 | 1.7% | Hacker News 15, Newsletter 1 | 463 |

All news is 2026-H2, so `by_period` says nothing for news. Use weeks (per-theme weekly counts are in profile.json). All 137 Bluesky posts sit in news "Other", so no Bluesky post reaches a theme or a current.

### Themes that look shaped by sampling

| Lens | Key | Theme | Items | Why | Effect on a timeline |
| --- | --- | --- | --- | --- | --- |
| research | research:0 | Authorship, ownership and homogenization in creative co-cre... | 231 | arXiv share 21% vs 38% for the lens | falls in 2026-H2 because arXiv was added |
| research | research:4 | Beyond the prompt box: intent expression and steerable gene... | 191 | arXiv share 21% vs 38% for the lens | falls in 2026-H2 because arXiv was added |
| research | research:7 | Generative AI as access technology and its sighted, neuroty... | 132 | arXiv share 22% vs 38% for the lens | falls in 2026-H2 because arXiv was added |
| research | research:9 | Delegating to agents: oversight, interruption and the human... | 120 | arXiv share 68% vs 38% for the lens | rises in 2026-H2 because arXiv was added |
| research | research:18 | Cognitive offloading and the case for productive friction | 48 | arXiv share 65% vs 38% for the lens | rises in 2026-H2 because arXiv was added |
| news | news:other | Other | 313 | 44% Bluesky posts, which exist only from 2026-11-16 | looks like a late surge |

Research themes, 2026-H1 to 2026-H2: all items vs venue papers only (venue n in 2026-H2 = 248). When the two columns disagree in sign, the change comes from adding arXiv.

| Key | Theme | All items | pts | Venue only | pts |
| --- | --- | --- | --- | --- | --- |
| research:9 | Delegating to agents: oversight, interruption and the... | 2.6% to 7.2% | +4.6 | 2.6% to 3.6% | +1.0 |
| research:10 | Privacy, platform governance and the AI harms ledger | 6.9% to 3.1% | -3.8 | 6.9% to 1.6% | -5.3 |
| research:7 | Generative AI as access technology and its sighted, ne... | 7.0% to 3.5% | -3.5 | 7.0% to 6.0% | -1.0 |
| research:3 | LLMs as frontline care: mental health, coaching and cl... | 9.0% to 6.2% | -2.8 | 9.0% to 4.8% | -4.2 |
| research:6 | Silicon participants: LLMs remaking how HCI does resea... | 3.7% to 6.4% | +2.7 | 3.7% to 3.2% | -0.5 |
| research:11 | Calibrating trust: explanations, uncertainty cues and... | 3.0% to 5.3% | +2.3 | 3.0% to 2.8% | -0.2 |
| research:2 | Answer engines vs. learning partners in education | 9.7% to 7.5% | -2.2 | 9.7% to 5.7% | -4.0 |
| research:1 | Situated, embodied and proactive assistants: XR, voice... | 7.3% to 9.4% | +2.1 | 7.3% to 13.7% | +6.4 |
| research:18 | Cognitive offloading and the case for productive frict... | 1.1% to 2.7% | +1.7 | 1.1% to 1.2% | +0.1 |
| research:4 | Beyond the prompt box: intent expression and steerable... | 8.1% to 6.6% | -1.5 | 8.1% to 16.9% | +8.8 |

## 7. Currents (grouped by a model)

14 currents use 56 of 59 themes. The three left out are the three "Other" themes. No theme is in two currents (0 overlaps), so each item is in at most one current and current sizes add up. Counts and `by_period` in currents.json match the themes (checked by code: yes).

Lens patterns: talks+research+news 4, talks+research 4, research+news 2, research 1, talks+news 3. Model labels: rising 11, steady 2, peaked 1.

| # | Current | Themes per lens | Talks | Research | News | Model says | 2025 vs 2026 share (code) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Generation is cheap, understanding is expensive | talks:4 research:2 news:1 | 327 | 202 | 57 | rising | talks: 24.2% to 24.0% (flat); research: 4.2% to 5.4% (flat) |
| 1 | Who decides what 'good' means? | talks:1 research:2 news:2 | 95 | 237 | 64 | rising | talks: 8.9% to 6.2% (flat); research: 7.6% to 6.8% (flat) |
| 2 | Show your work: calibrated reliance | talks:1 research:2 | 58 | 243 | 0 | steady | talks: 2.0% to 5.2% (up); research: 9.6% to 9.8% (flat) |
| 3 | Whose side is the assistant on? | research:2 news:2 | 0 | 164 | 54 | rising | research: 6.1% to 7.3% (flat) |
| 4 | Who does the thinking? | research:2 news:2 | 0 | 264 | 58 | rising | research: 9.4% to 9.8% (flat) |
| 5 | 100x faster, but not the company | talks:1 research:1 news:1 | 113 | 71 | 46 | steady | talks: 10.7% to 7.3% (down); research: 4.0% to 2.6% (flat) |
| 6 | Beyond the prompt box | talks:2 research:1 | 124 | 191 | 0 | rising | talks: 10.5% to 8.6% (flat); research: 8.1% to 10.3% (flat) |
| 7 | AI in the room: timing, turn-taking and the group | talks:1 research:2 | 44 | 326 | 0 | rising | talks: 4.9% to 2.6% (down); research: 14.6% to 12.8% (flat) |
| 8 | Whose voice survives co-creation? | talks:1 research:2 news:2 | 45 | 317 | 41 | rising | talks: 3.3% to 3.3% (flat); research: 16.5% to 14.1% (flat) |
| 9 | Context is the new code | talks:2 research:1 | 175 | 146 | 0 | peaked | talks: 12.8% to 12.9% (flat); research: 3.5% to 5.1% (flat) |
| 10 | Care without a clinic | research:2 | 0 | 299 | 0 | rising | research: 12.3% to 11.6% (flat) |
| 11 | No rogue agents, only unsandboxed ones | talks:2 news:3 | 106 | 0 | 80 | rising | talks: 5.6% to 8.7% (flat) |
| 12 | Machines that improve themselves and make discove... | talks:1 news:4 | 90 | 0 | 160 | rising | talks: 4.9% to 7.3% (flat) |
| 13 | Stop renting intelligence | talks:2 news:2 | 108 | 0 | 84 | rising | talks: 5.1% to 9.1% (up) |

| # | Current | Key ids | Key ids inside its own themes | Ids cited in its text |
| --- | --- | --- | --- | --- |
| 0 | Generation is cheap, understanding is expensive | T729, T1238, T884, T1319, R26, R54, R210, N116 | 8 of 8 | N154, R26, R54, R210, T1, T459, T729, T884, T1238, T1319 |
| 1 | Who decides what 'good' means? | T614, T1118, T497, R1356, R129, R24, N102, N281 | 8 of 8 | N102, N281, R11, R24, R129, R1018, R1356, T479, T614, T1118 |
| 2 | Show your work: calibrated reliance | T21, T393, T493, R4, R17, R88, R59 | 7 of 7 | R4, R17, R59, R88, T21, T393, T493, T510 |
| 3 | Whose side is the assistant on? | R33, R207, R135, R38, N89, N304, N253, N187 | 8 of 8 | N89, N99, N187, N198, N253, N304, R33, R38, R65, R135, R207 |
| 4 | Who does the thinking? | R1, R233, R1415, R1358, N18, N50, N42, T712 | 7 of 8 | N18, N42, N50, N217, R1, R44, R233, R1358, R1415, T712 |
| 5 | 100x faster, but not the company | T434, T882, T1331, T1327, R1003, R156, N279, N311 | 8 of 8 | N279, N311, R156, R1003, T882, T1316, T1331 |
| 6 | Beyond the prompt box | T714, T865, T591, T1309, R50, R98, R131, R45 | 8 of 8 | R45, R50, R60, R98, R131, T591, T678, T714, T865, T981, T1309 |
| 7 | AI in the room: timing, turn-taking and the group | T802, T478, T944, R14, R793, R106, R1359, R1001 | 7 of 8 | R14, R106, R793, R1001, R1359, T478, T667, T802, T944 |
| 8 | Whose voice survives co-creation? | R6, R991, R20, R3, T439, T962, N126, N10 | 7 of 8 | N10, N126, N306, R3, R6, R20, R40, R991, T439, T962, T989 |
| 9 | Context is the new code | T603, T1211, T939, T1165, R800, R134, R15 | 7 of 7 | R15, R134, R800, T603, T939, T1165, T1211, T1259 |
| 10 | Care without a clinic | R988, R997, R1191, R66, R12, T946, N366 | 4 of 7 | N253, N366, R12, R66, R988, R997, R1191, T946 |
| 11 | No rogue agents, only unsandboxed ones | T809, T768, T523, N68, N206, N405, R126 | 6 of 7 | N68, N190, N206, N405, R126, R1371, T455, T523, T768, T1222 |
| 12 | Machines that improve themselves and make discove... | T1315, T899, T440, N87, N120, N65, N191 | 7 of 7 | N87, N120, N191, T399, T440, T899, T1315 |
| 13 | Stop renting intelligence | T460, T635, T1234, T1307, N27, N19, N7, R38 | 7 of 8 | N19, N27, R38, T460, T498, T635, T925 |

**The trajectory labels are the model's reading, not a measurement.** 11 currents are labelled rising. In a like-for-like test (share of talks 2025 vs 2026; share of venue papers 2025 vs 2026) 1 of them rises in any lens. 5 gain share from 2026-H1 to 2026-H2, where research is mostly arXiv and talks are one November conference. All verdicts (label -> code): rising -> flat in all compared lenses: 9, steady -> up in a lens: 1, steady -> down in a lens: 1, rising -> down in a lens: 1, peaked -> flat in all compared lenses: 1, rising -> up in a lens: 1. Some text in currents.json repeats raw counts across 2026-H1 and 2026-H2 (see the arXiv trap in section 9). A page can show the label, but should print the measured share change next to it.

**Items in no current:** talks 74 of 1,359 (5.4%), research 131 of 2,591 (5.1%), news 313 of 957 (32.7%). These are the "Other" themes plus the one unassigned research item. A third of news is outside every current.

**Ids cited in the current texts.** 127 references like (T729) to 125 distinct items (talks 48, news 29, research 50), in the fields `industry` 77, `research` 50. All exist (0 missing). 10 cited items belong to a different current than the one that cites them: N253 in "Care without a clinic", N366 in "Care without a clinic", R106 in "AI in the room: timing, turn-taking and the group", R12 in "Care without a clinic", R126 in "No rogue agents, only unsandboxed ones", R1371 in "No rogue agents, only unsandboxed ones", R38 in "Stop renting intelligence", T712 in "Who does the thinking?", T946 in "Care without a clinic", T962 in "Whose voice survives co-creation?". Together with `key_ids` that makes 134 hand-picked items: a ready reading list per current. The `reading` paragraph cites no ids.

**The sorted week** (`sorted-2026-11-30.json`) has 13 blocks named after currents (all names match; "Show your work: calibrated reliance" has none) and 3 candidate new currents: "The AI money: IPOs, bubble talk and energy bills" (9 items); "Who owns the training data?" (3 items); "Own your data: files, protocols and graceful shutdowns" (12 items). Items have only source, title, url, no ids. 100 of 114 items match news.jsonl (by url, HN link or title), dated 2026-11-16 to 2026-11-30; the other 14 are HN stories not in news.jsonl (they come from `work/pulse/2026-11-30.jsonl`, which was not copied). The week was sorted by a separate model pass: of 77 matched items in current blocks, the theme route puts 25 in same current, 37 in news Other (no current), 15 in a different current.

## 8. Cross-lens links that cost nothing

Method: Document frequency on titles only so the three lenses are comparable (abstracts would swamp talks). Talk titles with the speaker byline removed; HN titles with the points removed; Bluesky posts use their text. Lowercase words of 3+ letters minus a stop list and web addresses, plurals folded (agents -> agent). Shared = present in every lens at least 3 times (2 for bigrams), ranked by the geometric mean of the three percentages. Distinctive = smoothed log odds of one lens vs the other two.

119 words appear in all three lenses at least 3 times; 4 two-word phrases appear in all three at least twice. Titles share a small core vocabulary and then split.

| Word in title | Talks | Research | News |
| --- | --- | --- | --- |
| agent | 33.5% | 12.3% | 8.1% |
| model | 5.8% | 8.1% | 11.8% |
| llm | 5.0% | 12.3% | 5.6% |
| system | 2.4% | 5.7% | 1.2% |
| data | 2.7% | 3.4% | 1.7% |
| code | 4.6% | 0.9% | 3.5% |
| coding | 3.5% | 1.2% | 2.1% |
| human | 1.4% | 6.5% | 0.7% |
| design | 0.7% | 8.2% | 0.7% |
| agentic | 3.0% | 2.6% | 0.5% |
| video | 1.0% | 1.5% | 2.3% |
| building | 7.6% | 0.6% | 0.7% |
| language | 0.4% | 6.8% | 1.2% |
| need | 3.2% | 1.0% | 0.9% |
| engineering | 4.9% | 0.7% | 0.6% |
| generative | 0.6% | 10.1% | 0.3% |
| tool | 0.8% | 2.4% | 0.9% |
| user | 0.8% | 6.6% | 0.3% |
| research | 1.0% | 1.5% | 0.9% |
| app | 1.9% | 0.5% | 1.5% |

Shared phrases (all three lenses): "coding agent", "language model", "llm agent", "foundation model".

- Phrases shared by talks and research (27): language model, coding agent, voice agent, conversational agent, vibe coding, knowledge graph, llm agent, reinforcement learning, software engineering, agent skill, agentic system, foundation model.
- Phrases shared by talks and news (13): coding agent, claude code, open model, language model, open source, code review, continual learning, frontier model, agent memory, foundation model, hugging face, llm agent.
- Phrases shared by research and news (6): language model, large language, coding agent, llm agent, world model, foundation model.

| Lens | Words most typical of it | Phrases most typical of it |
| --- | --- | --- |
| talks | factory, eval, deep, aie, graphrag, scratch, dive, ship, build, stop, actually, keynote | building agent, software factory, full workshop, deployed engineering, world fair, engineer world, deep dive, managed agent |
| research | exploring, human-ai, student, virtual, llm-powered, narrative, proactive, digital, dialogue, education, authoring, interaction | large language, older adult, human-ai collaboration, virtual reality, user experience, user interface, user perception, augmented reality |
| news | astra, gpt-6, import, ainew, math, datasette-chart, found, ipo, sol, try, ban, campaign | gpt-6 astra, gemini neon, openai anthropic, gemini carbon, gpt astra, riemann hypothesis, anthropic ipo, astra solve |

Other free links: the currents tie themes across lenses (63 cross-lens theme pairs share a current); talk speakers and organisations (section 5); HN linked sites (section 4); the cited ids (section 7); 38 research papers that exist as both arXiv preprint and venue paper.

## 9. What the data cannot support

| Trap | The numbers | What a page should do instead |
| --- | --- | --- |
| Raw counts per half-year read as trends | talks per half-year: 2025-H1 375, 2025-H2 17, 2026-H1 914, 2026-H2 53. Research: 2025-H1 421, 2025-H2 173, 2026-H1 754, 2026-H2 1,243. News: only 2026-H2 (957) | Show a theme's share within its lens and period, with the denominator printed. Never stack raw counts on a time axis. |
| arXiv inflates research in 2026-H2 | 2026-H2 research is 1,243 items, 995 of them arXiv (80%), dated 2026-08-02 to 2026-11-27. Example: "Generation is cheap, understanding is expensive" research goes from 41 papers (2026-H1) to 136 (2026-H2), but 123 of those are arXiv; among venue papers its share is 5.4% then 5.2% | Offer a venue-only view, or compare venue years (2025 vs 2026). Mark arXiv items as preprints. |
| The model's trajectory labels read as measured trends | 11 currents are labelled rising; 1 of them rises in a like-for-like 2025 vs 2026 share test; 5 gain share from 2026-H1 to 2026-H2 | Show the measured share change with its n next to the label, and call the label the model's reading. |
| Talks in H2 periods are tiny samples | 2025-H2 = 17 talks (all CODE 2025 online), 2026-H2 = 53 (all CODE 2026) | Grey out or merge H2 cells, print n, or compare 2025 with 2026 as whole years. |
| News on the same time axis as talks and research | news dates 2026-08-31 to 2026-11-30; Bluesky only from 2026-11-16 | Draw news on its own 13-week axis, not on the 2025-2026 axis of talks and research. |
| News source mix changes week by week | all 137 Bluesky posts fall in the last 15 days; newsletters 89, 52 of them from 2026-11-16 on | Use Hacker News alone for a steady weekly series, or show the mix per week. |
| Bluesky posts are all in news 'Other' | 137 of 137 Bluesky posts sit in the 'Other' theme, so none reach a current | Show the Ink & Switch / tldraw / GitHub Next voices as raw posts, not as part of a theme or current. |
| 'Other' themes look like topics | talks 74; research 130; news 313 items. News 'Other' is 33% of news | Grey 'Other' out; keep it in denominators and say so. |
| Claiming what a talk said | 1,359 of 1,359 talks have empty text; 20 have empty titles; 20 are multi-talk recordings | Say 'talk titles mention', not 'talks argue'. Link the video. |
| Quoting abstracts as complete | 2,539 of 2,572 abstracts stop at exactly 700 characters | Show the first lines with an ellipsis and link the DOI or arXiv page. |
| Citations and views compared across years | median cites 2025 18, 2026 2; arXiv has no cites; World's Fair 2025 has no views | Rank within venue-year or conference only, on a log scale. |
| Missing views read as zero | 324 talks have no view count, 304 of them World's Fair 2025 | Treat missing views as unknown, not zero, and say which conferences lack them. |
| Same paper counted twice | 38 titles appear twice (UIST + arXiv cs.HC 33, PACM HCI + arXiv cs.HC 5) | Dedupe by title when counting papers; keep the venue version. |
| One research item without a theme | R1728 | Count it in denominators, show it as 'not grouped'. |
| Sorted week read as the same grouping as the themes | of 77 week items that match news.jsonl, the theme route agrees on the current for 25 | Label the week view as a separate model sorting. |

## 10. Integrity checks

| Lens | Items | Unique ids | Unique urls | Empty titles | Empty text | Repeated titles |
| --- | --- | --- | --- | --- | --- | --- |
| talks | 1,359 | 1,359 | 1,359 | 20 | 1,359 | 0 |
| research | 2,591 | 2,591 | 2,591 | 0 | 19 | 38 |
| news | 957 | 957 | 957 | 137 | 11 | 1 |

The 38 repeated research titles are the same paper twice: UIST + arXiv cs.HC 33, PACM HCI + arXiv cs.HC 5. The model put 37 of 38 pairs in the same theme. Dedupe by title when counting papers.

Input files and hashes are in `profile.json` under `meta.inputs`.
