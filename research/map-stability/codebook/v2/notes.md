# Codebook v2: a persona round on the written regions

Built on the night of 2 Dec 2026, on Peter's words: "about the regions, do a round with adversarial profiles like random
visitor from Hacker News, academia person, startup innovation person, etc - what would make most sense. just to tune a
little. you can use jev up to 5 dollar."

Page: Codebook Map, https://private-shelf.invalid/pages/canon-codebook-map/ (v2 is the default;
`#v1` or the switch in the head shows v1). Every number below comes from code: `compare.py`, `../build.py`,
`../check.py`. The region names and descriptions are a written opinion by Claude, tuned by the persona critique.

## Outcome in one paragraph

v2 has 18 regions. Its names are plain (2 to 4 words, no "X, Y and Z" lists) and it answers most of what seven
adversarial readers objected to: security, companions, money and jobs, model evals and LLMs as research instruments now
have homes, data visualization is apart from product design, and v1's fuzziest region ("How people use and probe LLMs",
44% clear-cut) is gone. It does not fit the corpus better than v1 overall: the clear-cut share is the same (67.6% against
67.7%) and so is the share with no clear home (8.5% against 8.6%). v2 houses 734 of v1's 1,374 homeless works, and 718
works that had a home in v1 have none in v2. A finer, more recognisable codebook moves the fuzzy edges; it does not
remove them. The three parts of the old LLM region are each clearer than it was (49% to 59% against 44%), but they are
now among the fuzziest regions, with Society and policy (57%).

## Files

- `personas/packet.md`: what each persona read (v1 names, descriptions, stats and real titles, from `make_packet.py`).
- `personas/0N-*.md`: the seven first critiques; `personas/0N-*-final.md`: the second look at v2;
  `personas/packet-v2.md`: what the second look read; `personas/summary.json`: the condensed table the page shows.
- `codebook_v2.py`: the codebook, versions v2a, v2b and v2c (v2c is shown). v1 is untouched in
  `../../alternatives/A-codebook-jev/common.py`.
- `jev_v2.py`: the runner (sample, pilot, full pass, repeat). It reuses v1's `jev_run.py` (key read at run time from
  `~/.config/jev/env`, never written; polite; the shared ledger) and v1's item text. Stores `out/jev-VER.json` per
  version, keyed by text hash, with a fingerprint of the question so a changed codebook cannot reuse a store.
- `compare.py`: v1 against a v2 version on the pilot, on all works, or the repeat pass.
- `out/`: sample, stores, logs, comparisons, and `data-before-v2.json` (the page's data before this round).

## The personas, and why these

Seven separate Claude agents, run in parallel, each told to be adversarial and to read only `personas/packet.md`. None
saw another's critique. None was told my guesses about missing regions.

| Persona | Why this reader |
| --- | --- |
| Skeptical Hacker News regular | A technical reader with no stake in the field, who decides in 20 seconds. |
| HCI academic (CHI, UIST, CSCW reviewer) | One complete map: researchers must find their community, not only builders. |
| Startup founder and former PM | Builds an AI product; tests whether the map helps a product decision. |
| AI engineer (AI Engineer conference crowd) | The builder half: agents, evals, RAG, coding agents, infra. |
| Product and interaction designer (Config, Hatch) | The atlas promises interfaces, products and design; is design a place? |
| NLP and computational social science researcher | Tests v1's fuzziest region from the side that knows its parts apart. (Added to the brief's five.) |
| Tech journalist with a weekly AI newsletter | Must print each name in "X grew this quarter"; one story per region. (Added.) |

## Their main objections (round 1, on v1)

- **HN regular:** "A CHI session list wearing an HN costume": the money, security, benchmarks and companions have no region.
- **HCI academic:** regions for application areas and devices but none for communities (CSCW, accessibility,
  visualization, usable security, interaction techniques).
- **Founder:** cut by venue, not by product decision; verticals uneven; companions, product patterns and money scattered.
- **AI engineer:** the whole AI engineering stack is one region; no security, no benchmarks home.
- **Designer:** design gets one region and half of it is chart research.
- **NLP researcher:** one region holds studying a model, studying people using it, and using it as an instrument.
- **Journalist:** sorted the way researchers file papers, not by public stories (companions, jobs, slop, money).

Where they agreed (out of seven):
- split "How people use and probe LLMs": 7;
- drop the "X, Y and Z" names: 7;
- a companions region: 7 (named by all, top 5 for 6);
- split data visualization from product design: 6;
- take emotion out of voice: 6;
- split Society: 6 (security out: 4; jobs or money out: 4; safety or alignment out: 3);
- split accessibility from health: 4;
- a writing region: 3;
- a CSCW region: 1; split agents three ways: 1.

## How v2 was made: three pilots, then the full run

The pilot sample (`out/sample.json`, seed 20261202): 1,500 works drawn in proportion to stream and v1 top region, plus
all 1,374 works with no clear home or "None" on top in v1 (129 overlap, 2,745 asked). Shares below are over the
1,500; "housed" counts the 1,374. Same instruction as v1, word for word, so a change comes from the regions.

| Pilot | Regions | Clear | Split | No clear home | None | v1 homeless now housed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| v1 (same works) | 14 | 68.2% | 19.6% | 7.5% | 1.1% | |
| v2a, every candidate | 22 | 67.6% | 19.7% | 7.9% | 1.3% | 752 |
| v2b, the cut to 18 | 18 | 67.8% | 18.9% | 8.7% | 1.3% | 755 |
| v2c, the fix of v2b | 18 | 67.5% | 20.6% | 7.1% | 1.2% | 734 |

- **v2a** asked every region the personas argued for (22). The strong candidates were clear: Security and privacy
  (68% clear-cut, 85 of v1's homeless found a home there), AI companions (71%), AI as a research tool (73%, 104
  homeless housed), Accessibility (71%), Data visualization (82%). The weak ones: "How people use chatbots" (15 works,
  27% clear-cut: a lens, not a place), "Writing and thinking with AI" (50%), "Work and jobs" (58%).
- **The cut to 18** was tested first by summing v2a's probabilities: every 18-region plan gave 68.3% to 68.5% clear-cut,
  so the merges were chosen by reader logic and per-region evidence: jobs joined business (72% merged, against 58% with
  society), accessibility rejoined health, everyday chatbot use joined companions, writing joined the research tool
  region. Fuzzy v2a borders got a tie-break sentence. (Ruling logged.)
- **v2b** had more no-home works (10.0%). Its newly homeless works were human-AI collaboration papers (Trust had lost
  "working alongside AI"), AI culture and backlash pieces ("Microslop", "Goodbye, Slopify": Society had lost its
  opinion catch-all) and sensing papers (the name "VR, AR and wearables" had dropped "sensing").
- **v2c** fixed those three. It had the lowest no-home share of the three (8.3%), so it is v2. The brief allowed two
  iterations after the first pilot; v2c was the second.

## Codebook v2 (version v2c), in full

Instruction (v1's): "Which one region of this map of AI work and research is this item mainly about? Judge by its main
subject, not by passing mentions. If several fit, pick the one that best describes the main subject. Pick the last
option only if no region fits."

| # | Region | Description | Changed from v1 |
| ---: | --- | --- | --- |
| 1 | AI models and compute | The models themselves and what it takes to make and run them: new model releases and what they can do (GPT, Claude, Gemini, Llama, Qwen, open-weight and local models), training and post-training, reasoning models, GPUs, chips and data centres, inference and serving, model speed and cost. A lab's funding, revenue or deals belong to AI business and jobs. | Was "Models, labs and compute"; lab money moved out. |
| 2 | AI coding | Writing, reviewing, testing and maintaining software with AI: coding assistants and coding agents (Cursor, Claude Code, Copilot, Codex), models made for code, vibe coding, how AI changes developers' work and the craft of programming. An agent or model whose job is writing code belongs here. | Was "Software development with AI"; tie-break for code agents and code models. |
| 3 | Building AI agents | How to engineer agents and LLM apps: agent architectures and frameworks, tool use and MCP, computer use, memory, retrieval and RAG, prompt and context engineering, evals and observability of an app, guardrails, running agents in production. A talk or post on how something is built belongs here, whatever industry it serves. | Was "Building agents and LLM apps"; tie-break against business. |
| 4 | AI business and jobs | AI as business and work: AI startups and the markets they serve (legal, finance, insurance, sales, support, recruiting, operations, enterprise software), companies adopting AI, the money (funding, revenue, valuations, pricing, deals, the AI bubble), and jobs: layoffs, automation of work, productivity, how professions and workplaces change. A company or case study goes here by the market it serves. | Was "AI in business and industry"; now holds money and jobs. |
| 5 | Security and privacy | Attacks on and with AI and the protection of people's data: prompt injection, jailbreaks, agent permissions and sandboxing, vulnerabilities and exploits, AI-made malware, scams and fraud, privacy, surveillance, data leaks and data protection, usable security. | New (from Society). |
| 6 | Society and policy | AI's effects on society and how it is governed: laws, regulation and courts, copyright, governance and standards, ethics and accountability, misinformation, deepfakes and AI slop, social media platforms and content moderation, public opinion, backlash and culture around AI, essays on where AI and society are heading, the debate about AI risk. | Was "Society, policy and safety"; privacy, jobs and model safety testing moved out; slop and backlash named. |
| 7 | Trust and reliance | How people judge, rely on and work alongside AI: trust and over-reliance, explanations of AI output (explainable AI), making decisions together with AI, human-AI collaboration and teaming, human oversight and control of AI, appropriate reliance. | Was "Trust, explanation and decisions"; fairness moved out. |
| 8 | Model behaviour and evals | Studies and tests of what language models do: benchmarks and leaderboards, evaluation methods, failure modes and hallucination, reasoning, sycophancy, bias in model output, alignment and safety testing of models, comparing model answers with people's. A model launch goes to AI models and compute; testing an app or agent pipeline goes to Building AI agents. | New (from the LLM region, plus benchmarks and alignment testing). |
| 9 | Chatbots and companions | People and general chat assistants such as ChatGPT: everyday use, what people ask and how they prompt, looking things up and searching with AI, AI companions and friends, chatbot personas and characters, emotional support and dependence, persuasion and manipulation by chatbots, chatbot-fuelled delusions, people's relationships with AI. | New (from the LLM region, companions from health, emotion from voice). |
| 10 | Research and writing tools | AI used for research and writing: LLMs simulating study participants or survey respondents, synthetic users, AI coding of interviews and qualitative data, annotation with LLMs and its validity, AI in scientific discovery, mathematics and proofs, literature tools, writing assistants and co-writing, writers and journalists, reading and note-taking, sensemaking and tools for thought. | New (LLMs as instruments, AI for science, writing). |
| 11 | UI and product design | Designing products and interfaces, for AI and with AI: UX and UI design, chat, canvas and agent interfaces, generative UI, interaction design and mixed-initiative interaction, design tools and design systems, prototyping, designers' practice and craft. Use it when design is the main subject, not for a system built for another region's purpose. | Was half of "Design and visualization"; AI interfaces named. |
| 12 | Data visualization | Making data visible: charts, dashboards, visual analytics, visualization tools and authoring, data analysis interfaces and notebooks, visualization research. | New (the other half). |
| 13 | Creative AI and games | Expressive and creative work with AI: image, video, 3D, animation and music generation, art and artists, fiction, storytelling and narrative, games and play, creativity support. | Was "Creative media and play". |
| 14 | Voice and speech | Spoken interaction: voice assistants and voice agents, speech recognition and synthesis, spoken conversation, audio and sound. | Was "Voice, speech and emotion"; emotion moved out. |
| 15 | VR, wearables and sensing | Interaction beyond the flat screen: virtual, augmented and mixed reality, smart glasses and wearables, gestures, touch and haptics, eye tracking, body, physiological and brain sensing, fabrication and physical prototyping, new input devices. | Was "Immersive, wearable and sensing interfaces". |
| 16 | Robots and self-driving | AI that acts in the physical world: robots and human-robot interaction, autonomous vehicles and driving, drones, industrial automation, embodied AI, simulation for robotics. | Was "Robots, vehicles and physical AI". |
| 17 | Health and accessibility | AI for health, care and people with disabilities: patients and clinicians, medicine and biotech, mental health and therapy, well-being, older adults and caregiving, blind and low-vision users, deaf and hard-of-hearing users, assistive technology and accessibility. | Was "Health, care and accessibility"; companions moved out. |
| 18 | AI in education | AI in teaching and learning: students and teachers, classrooms and universities, tutoring and feedback, AI literacy, children's learning, skills and training. | Was "Learning and education". |

Plus "None of these" (unchanged).

## Full run (every item, 16,057 works)

| Band | v1 | v2 |
| --- | ---: | ---: |
| Clear home (top ≥ 0.7) | 10,877 (67.7%) | 10,862 (67.6%) |
| Split between two | 3,178 (19.8%) | 3,222 (20.1%) |
| Leaning | 628 (3.9%) | 615 (3.8%) |
| No clear home | 1,198 (7.5%) | 1,184 (7.4%) |
| "None" on top | 176 (1.1%) | 174 (1.1%) |
| Plain rule, top < 0.5 | 1,654 (10.3%) | 1,644 (10.2%) |

Per region, v2 (works on top, clear-cut, the v1 region most of its works came from):

| v2 region | Works | Clear-cut | Main v1 source (share of its works) |
| --- | ---: | ---: | --- |
| AI in education | 931 | 84% | Learning and education (94%) |
| Robots and self-driving | 494 | 77% | Robots, vehicles and physical AI (97%) |
| AI coding | 1,097 | 75% | Software development with AI (94%) |
| Data visualization | 334 | 75% | Design and visualization (97%) |
| Security and privacy | 652 | 74% | Society, policy and safety (53%) |
| VR, wearables and sensing | 1,021 | 74% | Immersive, wearable and sensing (97%) |
| AI models and compute | 1,542 | 73% | Models, labs and compute (87%) |
| Health and accessibility | 1,229 | 73% | Health, care and accessibility (91%) |
| AI business and jobs | 1,534 | 71% | AI in business and industry (65%) |
| Voice and speech | 241 | 68% | Voice, speech and emotion (94%) |
| Building AI agents | 1,357 | 67% | Building agents and LLM apps (90%) |
| Creative AI and games | 714 | 67% | Creative media and play (89%) |
| Trust and reliance | 1,066 | 61% | Trust, explanation and decisions (83%) |
| Model behaviour and evals | 692 | 59% | How people use and probe LLMs (40%) |
| UI and product design | 973 | 58% | Design and visualization (75%) |
| Society and policy | 1,055 | 57% | Society, policy and safety (87%) |
| Research and writing tools | 514 | 56% | How people use and probe LLMs (30%) |
| Chatbots and companions | 437 | 49% | How people use and probe LLMs (35%) |

- **Crisp regions kept their identity:** Education (90% of v1's works go to one v2 region), Health (87%), Robots (87%),
  Immersive (83%), Coding (85%), Business (85%), Creative (87%).
- **The old LLM region** (828 works) went to Model behaviour and evals 33%, Chatbots and companions 19%, Research and
  writing tools 19%.
- **v1 Society** (1,724) went to Society and policy 54%, Security and privacy 20%, AI business and jobs 9%.
- **v1 Design** (1,278) went to UI and product design 57%, Data visualization 25%.
- **Fuzziest borders (split works):** v1 had agents/business 156, society/trust 147, coding/agents 123, immersive/health
  114, models/agents 113. v2 has agents/business 139, VR/health 129, coding/agents 126, design/creative 100,
  trust/design 95. Society/trust fell to 78. The written tie-breaks moved agents/business only a little.
- **Source lean:** AI models and compute is 81% Hacker News raw (v1's Models region: 84.5%). Security and privacy is
  57% HN. Every other region is under 55% HN raw. The written frame does not remove a source's real lean.
- **No clear home in v2:** they lean most to Society and policy (138), AI models and compute (121), Building AI agents
  (110) and UI and product design (110). Their phrases: conversational recommender systems, audience engagement, LLM
  agents, pretraining, human resources, digital humanities, value alignment, user modeling. No single missing region
  stands out the way companions did in v1.
- **Stability:** asking v2c again about 300 works gave the same top region for 96.7% (ARI 0.93, mean TV 0.019). v1's
  repeat was 98.7%. A preprint and its venue paper got the same top region 865 times of 910 (v1: 852).

## Spend

- Ledger before this round: $1.0113. After: $2.6628 (cap $6.00, checked in code before every call with a worst-case
  reservation of 4,000 tokens per call in flight).
- This round: $1.6515. Pilots: v2a $0.2045 (with one test call), v2b $0.1956, v2c $0.1979. Full v2c pass on the 14,222
  texts not already asked: $1.0319. Repeat on 300: $0.0217.
- About 1,700 input tokens per call with 18 regions (v1: about 1,325 with 14).

## Checks

- `../check.py` recomputes every number on the page for both editions with plain Python and none of build.py's code:
  all bands, every region row (works on top, clear-cut, membership sum, split works, partner count, raw and pooled
  source mix), the whole split-pair matrix, no-home counts and sources, both crosswalks against the old atlas, the
  v1-to-v2 crosswalk (all 285 cells), the band-to-band matrix, each v2 region's main v1 source, all three pilots' band
  shares from the stores and the sample, the repeat agreement, the ledger and costs. 518 checks, ALL MATCH.
- v1 rebuilt to exactly the numbers it had before this round (10,877 clear, 3,178 split, 628 lean, 1,198 no home,
  176 None; split pairs 156, 147, 123, 114, 113).
- Browser (agent-browser, 1280 x 900, own session, closed after), on the shelf page:
  - 0 page errors and 0 console messages, in v2 and after switching to v1.
  - The canvas drew 16,057 dots (counted by wrapping the canvas arc call), which equals the number of works; also
    16,057 with one region lit.
  - 18 map labels with 0 overlaps. Clicking a label lit it up: 17 labels dimmed, the panel opened on that region, the
    table row was selected. Band, pair and no-home light-ups set the state line; "Show all regions" cleared it.
  - Hover showed the tooltip with title, source, date and the top 3 regions with probabilities.
  - Before and after: 2 band bars, 6 band rows, 4 pilot rows, 18 clear-cut rows, 285 crosswalk cells, 7 persona cards,
    all with "Partly answered". No SVG text outside its box (one header label did spill out at first; fixed by wider
    margins). No horizontal overflow at 1280.
  - v1 view (`#v1`): 14 labels, 14 table rows, its own question and headline (67.7% clear).
  - Screenshots: none. The browser guard's budget of 12 screenshots for this session was already used, so I checked
    the layout through DOM measures instead. Peter should glance at the before/after section once.
- Page size: 4.0 MB (data 3.9 MB), under the 6 MB limit.

## Final persona pass (on v2)

Each persona got its own first critique and `personas/packet-v2.md` (v2's names, descriptions, stats and real titles)
and was told to stay adversarial. All seven said **partly**:

- **HN regular:** money, security, benchmarks and companions now have homes; still, a large share of the map is
  academic regions where HN barely appears, and HCI works that are not about AI still get clear homes.
- **HCI academic:** visualization and usable security have real homes; still no CSCW, and accessibility sits under
  health ("Describe Now" in Health and accessibility at full confidence).
- **Founder:** companions and security have homes; AI business and jobs is still mostly the YC list, now also holding
  money and jobs; product patterns stay scattered.
- **AI engineer:** security and coding have their own regions; agents, RAG, context and app evals still share one, and
  evals now sit in two regions split by a model-versus-app line engineers do not draw.
- **Designer:** design has a clean region without charts; agent oversight and control still live in Trust and reliance,
  and the region is mostly venue papers.
- **NLP researcher:** the bag is cut in three; the instrument work is glued to writing tools, seams still leak
  (social-simulation evals split almost evenly), and there is no agreement with human coders for v2.
- **Journalist:** companions finally have a home; jobs and money hide in a region that is mostly YC startups, and
  slop and deepfakes stay inside Society and policy.

Their condensed lines are on the page without their own figures (every number on the page is computed by code); the
full texts are `personas/0N-*-final.md`.

## What is still weak

- **Fit did not improve.** v2 is a better-named map, not a better-fitting one. The share of works with no clear home
  is the same as v1.
- **Four fuzzy regions:** Chatbots and companions (49% clear-cut), Research and writing tools (56%), Society and policy
  (57%), UI and product design (58%). The first two are merges forced by the 18-region cap; in the 22-region pilot,
  companions alone and the research tool alone were both above 70%.
- **Not named:** accessibility (split out in v2a, merged back), writing (merged with research tools), CSCW and social
  computing, a separate agents/RAG/evals split for engineers, AI for math as its own place.
- **UI and product design attracts HCI system papers** from other regions (borders with creative 100, trust 95). The
  tie-break sentence did not stop it.
- **The pilots and the cut are mine.** Claude wrote v2, Claude played the personas, and Claude judged the pilots. The
  persona round is a structured critique, not a user study.

## What I would ask Peter

1. Is 18 a hard cap? With 20 regions (companions and accessibility on their own, writing apart from research tools),
   the pilot says both would be crisp. Another full pass costs about $1.10.
2. Should HCI papers that are not about AI (eye-tracking calibration, solder-free circuits) be flagged or left in place?
   Two personas asked for that; it is a corpus question more than a codebook one.
3. Do you want a real reader round (five people from these groups, ten minutes each) to check the names? The personas
   agree with each other more than real readers would.
