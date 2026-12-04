Persona: AI engineer who ships LLM features, attends AI Engineer Summit and World's Fair every year
Read: packet.md (v1 codebook)

# Critique: the map from the AI engineering floor

## 1. Region by region

| # | Region | Verdict |
|---|---|---|
| 1 | Models, labs and compute | Split: "Model releases and benchmarks", "Training and inference infra". Lab money moves to business. |
| 2 | Software development with AI | Rename "AI coding". Keep the scope. |
| 3 | Building agents and LLM apps | Split three ways: "Agents and tool use", "RAG and context", "Evals and observability". |
| 4 | AI in business and industry | Rename "Vertical AI and startups". It is 68% YC (pooled). Say so. |
| 5 | Society, policy and safety | Split: "Policy and society", and pull security out. "Safety" means two things here. |
| 6 | Trust, explanation and decisions | Rename "Trust and explainable AI". |
| 7 | How people use and probe LLMs | Split: "Search and answer engines" and "LLM behaviour studies". |
| 8 | Design and visualization | Split: "Product and UI design" and "Data visualization". |
| 9 | Creative media and play | Rename "Creative AI and games". |
| 10 | Voice, speech and emotion | Rename "Voice AI". Move emotion out. |
| 11 | Immersive, wearable and sensing interfaces | Rename "XR, wearables and sensing". |
| 12 | Robots, vehicles and physical AI | Keep. |
| 13 | Health, care and accessibility | Keep. |
| 14 | Learning and education | Keep. |

## 2. Would I find my track?

Coding agents: yes. "Claude Code is all you need" (0.97) and "New Ways of Working with Codex" land where I expect. Voice agents: yes. Everything else I go to the World's Fair for sits in one bucket. "Intro to GraphRAG", "7 Habits of Highly Effective Generative AI Evaluations" and "Letting AI Interface with your App with MCP" all score 1.00 for the same region. Those are three separate tracks with three separate rooms. Evals is a whole conference day, and here it is one word in a list of twelve.

No security track. No reasoning and RL track. No infra track separate from model gossip. No design engineering track.

## 3. What is missing

- **AI security.** "Eurostar AI vulnerability: When a chatbot goes off the rails" has no home (top 0.29). "ContextFort: Visibility and Controls for Browser Agents" goes 0.52 agents / 0.23 society. "Check if a file was made with Claude" has no home. Prompt injection and agent permissions are not "society". They are engineering.
- **Reasoning, RL and post-training.** "Xiaomi Mimo 2.6 live post-training dashboard" lands in Design and visualization (0.45). That is absurd. "Why Erdős Problems Are Falling to AI" gets None (0.45). "OpenAI, the Partition Principle, and Mathematics" has no home.
- **Benchmarks as a topic.** "The Leaderboard Illusion" has no home (0.30). "ARC-AGI-3" only reaches 0.73. Model evaluation is scattered over three regions: benchmarks in Models, evals in Agents, behaviour in "probe".
- **AI product UX and generative UI.** The atlas says it maps "AI interfaces, products and design", yet no region is named for that. "Toward Frontier-Quality Declarative UI Generation at Small-Model Cost" has no home. "Open Design: Use Your Coding Agent as a Design Engine" splits 0.49 / 0.48. "Human-AI Coordination Zones ... Agentic AI" splits design / trust. The design engineering track falls in the crack between regions 2 and 8.
- **Chatbots and companions.** Not my track, but the evidence is plain. "AI companions" and "chatbots" top the no-home phrases. "Understanding Teen Overreliance on AI Companion Chatbots", "Misgendering as Breakdown ... AI Companion Chatbot Users" and "The AI Side of the Human-AI Companion Relationship" all float.
- **Local and on-device models.** Weaker evidence: "1-Bit Bonsai Image 4B ... for Local Devices", "Pure C, CPU-only inference with Mistral Voxtral" and "Local, CPU-Friendly ... TTS with Kokoro" all split with Models. Fine if infra gets its own region.

## 4. Mushy borders

**Software development / Building agents / Models.** Three regions, no rule between them.

- Coding agents are agents. "Your AI Agent Has No Nervous System" splits 0.51 / 0.49. You need a written rule: if the agent writes code, it is AI coding.
- Code model releases flip a coin. "Mistral Code" is 0.50 / 0.50. "GPT-5.2-Codex" is 0.52 / 0.48. Same rule needed: a model for coding goes to coding.
- Inference products split down the middle. "Cloudflare's AI Platform: an inference layer designed for agents" is 0.50 / 0.49. "Beating GPT-5.6 Sol on retrieval with 100x cheaper open models" is 0.50 / 0.49. That is a retrieval result, a RAG talk. It should not touch Models at all.
- "Models, labs and compute" is three topics glued together. "Claude Opus 4.6" (a release), "OpenAI resets spending expectations, from $1.4T to $600B" (finance) and "Alibaba's new AI chip" (hardware) share a region. 84% of it is raw HN. It is the HN front page, not a topic.

**Agents / Business.** The biggest border (156). "How Bridgewater Turned 100 Million Documents Into an Edge" and "Connect AI to Billions of Legal Documents" are RAG case studies. The classifier cannot tell "built with RAG" from "used in finance". Decide: engineering talks go by technique, YC companies go by market.

**Probe.** "How people use and probe LLMs" is clear-cut only 44% of the time, the worst on the map. It holds Google search hacks, LLMs as survey respondents, and "Claude sabotaging ML research tasks?" That last one is alignment evals.

**Voice, speech and emotion.** "Investigating Affective Use and Emotional Well-being on ChatGPT" lands in Voice (0.52). It has nothing to do with voice. Emotion pulls text work into a speech region.

**Society, policy and safety.** Moderation, copyright, GDPR, alignment, jobs, gen Alpha slang. A grab bag held together by "not technical".

## 5. Slop and jargon

- "probe": research jargon. No engineer says "probe LLMs".
- "Creative media and play": "play" is soft. Say games.
- "Trust, explanation and decisions": three abstract nouns, no object.
- "Society, policy and safety": "safety" is ambiguous between alignment and security.
- The "X, Y and Z" pattern on 11 of 14 names reads like a committee wrote them. Two-word names scan faster.
- "Building agents and LLM apps" is fine words, wrong scope.

## 6. Top 5 changes

1. Split "Building agents and LLM apps" into agents and tool use (MCP, computer use), RAG and context, and evals and observability.
2. Add an "AI security" region (prompt injection, agent permissions, jailbreaks) and pull it out of Society.
3. Split "Models, labs and compute" into model releases and benchmarks, and training, reasoning and inference infra. Move lab finance to business.
4. Add an "AI product UX and generative UI" region for agent interfaces, chat UX and design engineering.
5. Write tie-break rules into the codebook: coding models and coding agents go to AI coding, engineering talks go by technique, companies go by market.

## 7. Main objection

The map gives most of its regions to HCI research topics but crams the whole AI engineering stack (agents, MCP, RAG, evals, observability, guardrails, security) into one region, so the builder half of "one complete map" is a single blob.
