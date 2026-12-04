Persona: NLP and computational social science researcher (ACL, EMNLP, ICWSM, FAccT; LLM evaluation, LLM behaviour, LLMs as simulated respondents and annotators)
Read: packet.md (v1 codebook)

## 1. Verdict per region

| # | Region | Verdict |
|---|---|---|
| 1 | Models, labs and compute | Keep. But pull benchmarks out (see 3). |
| 2 | Software development with AI | Keep. Or "AI for coding". |
| 3 | Building agents and LLM apps | Keep, but drop "evals" from the description or say "production evals". |
| 4 | AI in business and industry | Keep. Fine for YC. |
| 5 | Society, policy and safety | Split. "Society, law and governance" here; alignment and model risk go next to model behaviour. |
| 6 | Trust, explanation and decisions | Rename: "Trust and reliance on AI". |
| 7 | How people use and probe LLMs | Split in three (see 4). |
| 8 | Design and visualization | Keep. Not my turf. |
| 9 | Creative media and play | Keep. |
| 10 | Voice, speech and emotion | Rename: "Voice and speech". Emotion goes to a companions region. |
| 11 | Immersive, wearable and sensing interfaces | Rename: "Beyond-screen interfaces". |
| 12 | Robots, vehicles and physical AI | Rename: "Robots and vehicles". |
| 13 | Health, care and accessibility | Keep, with a note that accessibility folks will object to sitting under health. |
| 14 | Learning and education | Keep. Cleanest region you have (81% clear-cut). |

## 2. Would I find what I came for?

No. My work is scattered across four regions, and the one that claims it is a junk drawer.

- Silicon samples. "In Silico Development of Psychometric Scales" and "Evaluating LLMs as Human Surrogates in Controlled Experiments" land in region 7. Right label, wrong neighbours: they sit beside "Add 'fucking' to your Google searches to neutralize AI summaries". That is a usage hack, not a methods paper.
- LLMs as annotators. "Efficiency with Rigor! A Trustworthy LLM-powered Workflow for Qualitative Data Analysis" goes to Trust at 0.89. "Development and Benchmarking of a Blended Human-AI Qualitative Research Assistant" has no home. Same topic, two places, both wrong.
- Model behaviour audits. "How LLMs Respond to Escalating Delusions: Four Longitudinal Trajectories of Model Behavior" goes to Health (0.66). "Claude sabotaging ML research tasks?" goes to region 7. "Alignment Drift in Long-Term Human-LLM Interaction" goes to region 7. Alignment in the abstract goes to Society. A sycophancy paper could land in any of them.
- Benchmarks. "ARC-AGI-3" and "GLM 5.2 beats Claude in our benchmarks" go to Models. "3MDBench" goes to Health. "7 Habits of Highly Effective Generative AI Evaluations" goes to Building. "The Leaderboard Illusion", the best-known eval-critique paper of 2025, has no home (Models 0.30, Society 0.24). Evaluation is a whole field and this map has no place for it.

## 3. What is missing

- **Evaluation and benchmarks.** Evidence above. "validity" shows up as a defining phrase of region 7 and again in the no-home list (18 works). That is the signal of a region that does not exist.
- **LLMs as research instruments.** Simulated respondents, synthetic personas, LLM annotation, LLM qualitative coding. Evidence: the two qual-analysis papers above, "personas" as a region-7 phrase, and "'She was useful, but a bit too optimistic': Augmenting Design with Interactive Virtual Personas" pulled to Design.
- **AI companions and relationships.** This is the clearest gap. "Understanding Teen Overreliance on AI Companion Chatbots", "A Responsive Present, a Shared Past, a Social Other: Teens' Overreliance on Companion AI Chatbots", "The AI Side of the Human-AI Companion Relationship" and "Misgendering as Breakdown ... AI Companion Chatbot Users" all float between Health, Society, Trust and region 7 below 0.5. "AI companions" (21) and "chatbots" (54) are no-home phrases. The old cluster "Chatbot relationships, disclosure and persuasion" is 18% homeless. "Investigating Affective Use and Emotional Well-being on ChatGPT" lands in Voice at 0.52, which is absurd: it is a text chatbot study.
- **Persuasion and negotiation.** "negotiation" (17) is a no-home phrase. "AI-Mediated Negotiation: Design Reflections and Lessons" gets Learning at 0.41. Persuasion is a core ICWSM and ACL topic. Could live inside a companions-and-social region.
- **Writing with AI.** "writing assistants", "writers", "journalists" are no-home phrases and "AI writing tools and writers" is 17% homeless. Creative media covers fiction, not academic or work writing.
- **Language and culture.** Multilingual coverage, cultural alignment, dialect bias. I expected it. My evidence is thin: "Lost in Moderation ... Linguistic Variations" and "The Pluralistic Nature of Emotion". I cannot prove the gap from this packet.

## 4. What is mushy

**Region 7 is three things in one bag.** The description itself lists them: "what language models do" (the model as object), "how people use general-purpose AI assistants" (people as object), and "LLMs simulating people" (the model as instrument). These are different papers, different venues, different reviewers. The numbers agree: 44% clear-cut, the lowest of all 14, and it leads the no-home lean list with 178. Its "most typical" five are a ChatGPT information-seeking study, an HN search hack, a psychometrics simulation, OpenAI's usage report, and a surrogate-experiment paper. Nobody would call that one topic. The verb "probe" papers over the seam.

Other overlaps:
- **Society vs Trust** (147 splits). "fairness and bias as people perceive them" vs "ethics" in Society. A model bias audit has no clear side.
- **Society is a grab bag.** Content moderation on Xiaohongshu, GDPR rollback, AI alignment, offshore job loss and a Gen Alpha insult share one region. Technical safety and labour economics are not one topic.
- **Voice "and emotion"** glues a modality to a construct. Emotion in text ("The Pluralistic Nature of Emotion") splits 0.51/0.49 with region 7.
- **Information seeking** sits in region 7 ("From Searchable to Non-Searchable", "ConSearcher", the CHIIR workshop report). Search is a field (SIGIR, CHIIR). It could be its own region or join usage studies, but not model-behaviour studies.

## 5. Slop and jargon

- **"probe"** is the worst. In NLP a probe is a classifier on hidden states. In HCI it is a technology probe. The name means neither here, and both communities will misread it.
- **"physical AI"** is a 2025 keynote buzzword.
- **"Immersive, wearable and sensing interfaces"** is a list, not a name.
- **"Trust, explanation and decisions"** reads like three keywords from a CFP.

## 6. Top 5 changes

1. Split "How people use and probe LLMs" into "Model behaviour and evaluation", "People using chatbots and search", and "LLMs as research tools".
2. Give evaluation one home: benchmarks, leaderboards and eval validity go to "Model behaviour and evaluation", not Models, Health or Building.
3. Add "AI companions and relationships" (companions, affective use, reliance, persuasion) and drop "emotion" from Voice.
4. Move alignment and model risk out of "Society, policy and safety"; rename the rest "Society, law and governance".
5. Add "Writing with AI" for writing assistants, writers and journalists.

Also, adversarially: the map uses an LLM to annotate 16,057 works and reports no agreement with human coders. A map whose regions hide "LLMs as annotators" is itself built on that method. Report a human-coded sample, or the 0.50/0.49 "splits" are noise dressed as probabilities.

## 7. Main objection

The map files studying a model, studying people who use a model, and using a model as a research instrument under one vague region, so an NLP or CSS researcher cannot find their own field on it.
