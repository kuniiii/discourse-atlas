Persona: skeptical Hacker News regular, senior backend/infra engineer, 15 years in
Read: packet.md (v1 codebook)

# The 14 regions, read by someone who has closed a hundred "AI landscape" maps

## 1. First 20 seconds

Seven of 14 names are "X, Y and Z" triples: "Models, labs and compute", "Society, policy and safety", "Trust, explanation and decisions", "Voice, speech and emotion", "Immersive, wearable and sensing interfaces", "Robots, vehicles and physical AI", "Health, care and accessibility". That pattern is the LLM-taxonomy tell. It reads like a model was asked to cover everything and hedged each label. "Learning and education" says the same thing twice.

| # | Region | Verdict | Plain name |
|---|---|---|---|
| 1 | Models, labs and compute | Split | "Model releases", "Chips and data centers", "AI money" |
| 2 | Software development with AI | Rename | "AI coding" |
| 3 | Building agents and LLM apps | Keep, rename lightly | "Agents and LLM apps" |
| 4 | AI in business and industry | Rename | "AI startups and enterprise" |
| 5 | Society, policy and safety | Split | "Regulation and copyright", "Safety and alignment"; jobs go to "AI money" |
| 6 | Trust, explanation and decisions | Rename | "Explainable AI" |
| 7 | How people use and probe LLMs | Split | "AI search", "LLM user studies", "LLMs as fake humans" |
| 8 | Design and visualization | Split | "UI and product design", "Data visualization" |
| 9 | Creative media and play | Rename | "Image, video and music gen" |
| 10 | Voice, speech and emotion | Rename | "Voice AI" (emotion moves out) |
| 11 | Immersive, wearable and sensing interfaces | Rename, shrink | "VR, AR and wearables" |
| 12 | Robots, vehicles and physical AI | Rename | "Robots and self-driving" |
| 13 | Health, care and accessibility | Split | "Medical AI", "Accessibility" |
| 14 | Learning and education | Rename | "AI in education" |

Recognised instantly: AI coding, agents, robots, voice. Eye roll: "probe", "physical AI", "play", "sensing interfaces", "decisions".

## 2. Would I find what I came for?

I came for four arguments: is the AI money real, which model is actually good, do coding agents work, and what breaks in production. Coding agents: yes, region 2 is clean (75% clear-cut, "Claude Code is all you need", "Using LLMs and Cursor to finish side projects"). Agents in production: mostly yes. The money: no. "OpenAI annualised revenues $20B less than previously signalled" splits 50/49 between models and business. "Oracle may slash up to 30k jobs to fund AI data-centers" has no home at all (0.38/0.32/0.30). "A.I. researchers are negotiating $250M pay packages" has no home. The single biggest HN thread of 2025 and 2026 is smeared across three regions.

Then half the map is a CHI program. Five regions (Trust, Design, Immersive, Health, Education) hold about 5,870 works, roughly 36% of the map, and HN is 1 to 6% of their pooled items. I am not mad that research is there. I am mad that it gets the same billing as the things builders argue about.

## 3. What is missing

- **AI money and the bubble.** Evidence above, plus "OpenAI resets spending expectations, from $1.4T to $600B" sitting in "Models" and "OpenAI asks U.S. for loan guarantees" split with Society.
- **Security.** The word does not appear in any description. "Eurostar AI vulnerability: When a chatbot goes off the rails" lands at 0.29 with no home. Prompt injection is a top HN topic. Here it does not exist.
- **Benchmarks and whether to believe them.** "The Leaderboard Illusion" has no home. "ARC-AGI-3" and "GLM 5.2 beats Claude in our benchmarks" get dumped in Models. Evals live in region 3, but that is app evals, not leaderboard skepticism.
- **AI companions.** "AI companions" is the second phrase in the no-home list (21). "Understanding Teen Overreliance on AI Companion Chatbots", "Misgendering as Breakdown... AI Companion Chatbot Users", "The AI Side of the Human-AI Companion Relationship" all float between Health, Trust and LLM-use. That is a real region.
- **AI for math and science.** "Why Erdős Problems Are Falling to AI" gets "None of these". "Cajal: Scaling formal verification" and "OpenAI, the Partition Principle, and Mathematics" have no home.
- **Interfaces for AI.** The atlas says it maps "AI interfaces". There is no region for chat vs. canvas vs. generative UI. "Generative UI: LLMs are Effective UI Generators" goes to Design; "Toward Frontier-Quality Declarative UI Generation" has no home.
- **Skill and deskilling.** "AI doesn't lighten the burden of mastery", "AI: Accelerated Incompetence", "Things that helped me get out of the AI 10x engineer imposter syndrome" (None on top). Weaker evidence, but it is a recurring HN fight.
- **Local and open models.** Suspicion only. "Ghost Pepper", "Kokoro" TTS, "1-Bit Bonsai", "Pure C, CPU-only inference" get scattered by modality. I have no count showing it needs its own region.

## 4. Mushy or wrongly merged

- **Models, labs and compute** is three beats: releases ("Claude Opus 4.6"), hardware ("Alibaba's new AI chip"), corporate finance. 84% HN raw, so it is the HN dumping ground.
- **Society, policy and safety** bundles content moderation, GDPR, alignment, copyright and jobs. "Hashtag Re-Appropriation... Xiaohongshu" and "Understanding the Evolution of Mobile Privacy" are typical members and are not about AI.
- **How people use and probe LLMs** is the worst: 44% clear-cut, top destination for no-home works (178). It mixes Google search hacks, LLM survey simulation and "Claude sabotaging ML research tasks?". Three topics, one bucket.
- **Trust vs. Society** (147 splits) and **Trust vs. LLM use** (94) overlap because "trust" is a lens, not a subject.
- **Design and visualization** merges Figma designers with visual analytics papers. "Xiaomi Mimo 2.6 live post-training dashboard" landing there at 0.45 shows the classifier matching the word "dashboard".
- **Verticals are inconsistent.** Legal, finance and insurance go into "business". Medicine and education each get a region.
- **Immersive** is out of scope as much as it is mushy: "Calibration-Free Eye Tracking", "ProForm: Solder-Free Circuit Assembly Using Thermoforming", "GuitarPie", "Redesigning the computer mouse". Fine HCI. Not AI discourse.
- **Voice, speech and emotion**: "Investigating Affective Use and Emotional Well-being on ChatGPT" lands in Voice. Emotion is not audio.

## 5. Slop and jargon

"Physical AI" is a vendor keynote term. "Probe" is HCI jargon nobody outside CHI uses. "Play" is academic. "Trust, explanation and decisions" is a grant title. "Immersive, wearable and sensing interfaces" is a conference track name. "AI-native" in the business phrase list, plus "Buy, Build, Deploy: Using M&A to Drive AI Transformation" as the most typical member, is pure LinkedIn.

## 6. Top 5 changes

1. Split "Models, labs and compute" and pull jobs out of Society to create "AI money": revenue, capex, layoffs, pay, the bubble.
2. Add "AI security" (prompt injection, jailbreaks, agent exploits) and "AI companions".
3. Rename all seven triples to one plain noun phrase each, in the words HN titles use.
4. Break up "How people use and probe LLMs" and split dataviz out of Design, so the map has a real "Interfaces for AI" region.
5. Drop or visibly flag works that are not about AI (eye-tracking calibration, thermoforming, hashtag studies) instead of letting them fill academic regions.

## 7. Main objection

This is a CHI session list wearing an HN costume: about a third of the map is academic categories practitioners never discuss, while the fights they actually have (the money, security, benchmarks, companions) have no region at all.
