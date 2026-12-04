# Persona packet: the atlas's 14 written regions (codebook v1)

The AI discourse atlas maps what AI builders and HCI researchers say about AI interfaces, products and design, as one map. Its corpus: 16,967 items from 1 Jan 2025 to 30 Nov 2026: 1,539 AI Engineer conference talks (and design conference talks), 2,867 HCI venue papers (CHI, UIST, CSCW/PACM HCI, IUI, DIS, C&C), 6,359 arXiv HCI preprints, 4,696 Hacker News stories about AI, 1,322 Y Combinator AI companies, 184 podcast episodes. Counted as 16,057 works (preprints of a venue paper share its dot). On the map, arXiv and HN are capped to 1,500 each ('pooled'), so no single source dominates.

The map's regions are a written codebook: 14 regions plus 'None of these'. A classifier (Jev) reads each work (title, first 600 characters, key points) and gives a probability per region. The question it is asked:

> Which one region of this map of AI work and research is this item mainly about? Judge by its main subject, not by passing mentions. If several fit, pick the one that best describes the main subject. Pick the last option only if no region fits.

## Headline

- Clear home (top region p >= 0.7): 10,877 works (67.7%)
- Split between two (top two together >= 0.8): 3,178 (19.8%)
- Leaning (top 0.5 to 0.7): 628 (3.9%)
- No clear home (top < 0.5, not split): 1,198 (7.5%)
- 'None of these' on top: 176 (1.1%)

## The 14 regions, with stats and real examples

### 1. Models, labs and compute

Description: The AI models themselves and what it takes to make and run them: releases, capabilities and comparisons of frontier and open-weight models (GPT, Claude, Gemini, Llama, Qwen), the labs and their strategy and deals, training, GPUs and chips, data centres, inference and serving, model cost and speed.

- Works with it on top: 1,726 (10.7% of all). Clear-cut (p >= 0.7): 72%.
- Most often split with: Building agents and LLM apps (113 works); split with any region: 556.
- Sources, raw: Talks 8%, Venue papers 1%, arXiv preprints 1%, Hacker News 84%, YC companies 5%, Podcasts 2%. Pooled: Talks 18%, Venue papers 2%, arXiv preprints 0%, Hacker News 64%, YC companies 12%, Podcasts 4%.
- Phrases that set it apart: GPU, openai, inference, tokens, open models, compute, open weights, qwen

Most typical:
- [Talks, Europe 2026] Training an LLM from Scratch, Locally  
  (Jev: Models, labs and compute 1.00)
- [Hacker News, HN] Claude Opus 4.6  
  (Jev: Models, labs and compute 1.00)
- [YC companies, YC Fall 2026] Liquid Energy: Self contained solar-powered AI inference modules: the NanoDC  
  (Jev: Models, labs and compute 1.00)
- [Podcasts, Latent Space] Raising $1.1b to build the fastest LLM Chips on Earth  
  (Jev: Models, labs and compute 1.00)
- [Talks, Europe 2026] Gemma 4 Deep Dive  
  (Jev: Models, labs and compute 1.00)

Most split (closest to even between two):
- [Hacker News, HN] Mistral Code  
  (Jev: Models, labs and compute 0.50, Software development with AI 0.50)
- [Hacker News, HN] Beating GPT-5.6 Sol on retrieval with 100x cheaper open models  
  (Jev: Models, labs and compute 0.50, Building agents and LLM apps 0.49)
- [Hacker News, HN] OpenAI annualised revenues $20B less than previously signalled  
  (Jev: Models, labs and compute 0.50, AI in business and industry 0.49)
- [Hacker News, HN] Cloudflare's AI Platform: an inference layer designed for agents  
  (Jev: Models, labs and compute 0.50, Building agents and LLM apps 0.49)
- [Hacker News, HN] Packing Input Frame Context in Next-Frame Prediction Models for Video Generation  
  (Jev: Models, labs and compute 0.51, Creative media and play 0.49)

Random members:
- [Hacker News, HN] OpenAI resets spending expectations, from $1.4T to $600B  
  (Jev: Models, labs and compute 0.93, AI in business and industry 0.05)
- [Hacker News, HN] Seven new models at scalable price-performance  
  (Jev: Models, labs and compute 1.00, Software development with AI 0.00)
- [Hacker News, HN] ARC-AGI-3  
  (Jev: Models, labs and compute 0.73, Building agents and LLM apps 0.10)
- [Talks, World's Fair 2026] From Scratch to SOTA: Training a 3B State-Space Vision Model  
  (Jev: Models, labs and compute 0.96, AI in business and industry 0.03)
- [Hacker News, HN] Alibaba's new AI chip: Key specifications comparable to H20  
  (Jev: Models, labs and compute 1.00, Software development with AI 0.00)
- [Hacker News, HN] What it feels like to work with Mythos  
  (Jev: Models, labs and compute 0.26, Software development with AI 0.14)

### 2. Software development with AI

Description: Writing, reviewing, testing and maintaining code with AI: coding assistants and coding agents (Cursor, Claude Code, Copilot, Codex), vibe coding, AI in the software development workflow, code quality, and the craft and future of programming.

- Works with it on top: 1,222 (7.6% of all). Clear-cut (p >= 0.7): 75%.
- Most often split with: Building agents and LLM apps (123 works); split with any region: 378.
- Sources, raw: Talks 22%, Venue papers 4%, arXiv preprints 6%, Hacker News 57%, YC companies 6%, Podcasts 4%. Pooled: Talks 39%, Venue papers 7%, arXiv preprints 3%, Hacker News 32%, YC companies 11%, Podcasts 8%.
- Phrases that set it apart: coding agents, claude code, AI coding, engineers, software development, vibe coding, pull requests, code review

Most typical:
- [Talks, NYC 2026] Does Code Quality Still Matter? It Depends on This  
  (Jev: Software development with AI 1.00)
- [Venue papers, CHI] Code with Me or for Me? How Increasing AI Automation Transforms Developer Workflows  
  (Jev: Software development with AI 1.00)
- [arXiv preprints, arXiv] The SPACE of AI: Real-World Lessons on AI's Impact on Developers  
  (Jev: Software development with AI 1.00)
- [Hacker News, HN] VS Code inserting 'Co-Authored-by Copilot' into commits regardless of usage  
  (Jev: Software development with AI 1.00)
- [YC companies, YC Spring 2025] Bloom: Build and share mobile apps in seconds  
  (Jev: Software development with AI 1.00)

Most split (closest to even between two):
- [Hacker News, HN] Mistral Code  
  (Jev: Models, labs and compute 0.50, Software development with AI 0.50)
- [Talks, World's Fair 2026] Your AI Agent Has No Nervous System  
  (Jev: Building agents and LLM apps 0.51, Software development with AI 0.49)
- [Venue papers, CHI] The Impact of Generative AI Coding Assistants on Developers Who Are Visually Impaired  
  (Jev: Health, care and accessibility 0.51, Software development with AI 0.49)
- [Podcasts, Dive Club] Designing the future of Cursor  
  (Jev: Design and visualization 0.52, Software development with AI 0.48)
- [Hacker News, HN] GPT-5.2-Codex  
  (Jev: Software development with AI 0.52, Models, labs and compute 0.48)

Random members:
- [Hacker News, HN] Using LLMs and Cursor to finish side projects  
  (Jev: Software development with AI 0.99, How people use and probe LLMs 0.01)
- [Talks, Config 2026] AI will upend your process—for the better  
  (Jev: Software development with AI 0.99, Design and visualization 0.01)
- [Talks, Europe 2026] Building pi in a World of Slop  
  (Jev: Software development with AI 0.81, Building agents and LLM apps 0.19)
- [Hacker News, HN] I've been loving Claude Code on the web  
  (Jev: Software development with AI 0.96, How people use and probe LLMs 0.02)
- [Talks, CODE 2026] New Ways of Working with Codex  
  (Jev: Software development with AI 0.60, Building agents and LLM apps 0.34)
- [arXiv preprints, arXiv] "Like Taking the Path of Least Resistance": Exploring the Impact of LLM Interaction on the Creative Process of Programming  
  (Jev: Software development with AI 0.84, How people use and probe LLMs 0.13)

### 3. Building agents and LLM apps

Description: Engineering products on top of language models: agent architectures and frameworks, tool use and MCP, memory, retrieval and RAG, knowledge graphs, prompt and context engineering, evals, observability, guardrails, and running LLM apps in production.

- Works with it on top: 1,695 (10.6% of all). Clear-cut (p >= 0.7): 67%.
- Most often split with: AI in business and industry (156 works); split with any region: 732.
- Sources, raw: Talks 40%, Venue papers 4%, arXiv preprints 16%, Hacker News 27%, YC companies 12%, Podcasts 1%. Pooled: Talks 56%, Venue papers 6%, arXiv preprints 6%, Hacker News 12%, YC companies 17%, Podcasts 2%.
- Phrases that set it apart: MCP, evals, AI agents, harness, MCP server, RAG, memory, tool calls

Most typical:
- [Talks, World's Fair 2026] Why Agentic Systems Need Ontologies  
  (Jev: Building agents and LLM apps 1.00)
- [Venue papers, IUI] ReUseIt: Synthesizing Reusable AI Agent Workflows for Web Automation  
  (Jev: Building agents and LLM apps 1.00)
- [arXiv preprints, arXiv] ColorBrowserAgent: Complex Long-Horizon Browser Agent with Adaptive Knowledge Evolution  
  (Jev: Building agents and LLM apps 1.00)
- [Hacker News, HN] OpenAI adds MCP support to Agents SDK  
  (Jev: Building agents and LLM apps 1.00)
- [YC companies, YC Summer 2026] Executor: The open source tool gateway  
  (Jev: Building agents and LLM apps 1.00)

Most split (closest to even between two):
- [YC companies, YC Summer 2026] Inkbox: Give agents a computer with their own email, phone, iMsg, and WhatsApp  
  (Jev: AI in business and industry 0.50, Building agents and LLM apps 0.50)
- [Talks, NYC 2026] How Bridgewater Turned 100 Million Documents Into an Edge  
  (Jev: Building agents and LLM apps 0.50, AI in business and industry 0.49)
- [Talks, World's Fair 2026] Connect AI to Billions of Legal Documents  
  (Jev: Building agents and LLM apps 0.50, AI in business and industry 0.49)
- [Talks, World's Fair 2026] Your AI Agent Has No Nervous System  
  (Jev: Building agents and LLM apps 0.51, Software development with AI 0.49)
- [Hacker News, HN] Beating GPT-5.6 Sol on retrieval with 100x cheaper open models  
  (Jev: Models, labs and compute 0.50, Building agents and LLM apps 0.49)

Random members:
- [Talks, World's Fair 2025] Intro to GraphRAG  
  (Jev: Building agents and LLM apps 1.00, Models, labs and compute 0.00)
- [Talks, World's Fair 2025] Letting AI Interface with your App with MCP  
  (Jev: Building agents and LLM apps 1.00, Models, labs and compute 0.00)
- [Talks, World's Fair 2025] 7 Habits of Highly Effective Generative AI Evaluations  
  (Jev: Building agents and LLM apps 1.00, Models, labs and compute 0.00)
- [Hacker News, HN] Kagi Assistant is now available to all users  
  (Jev: Building agents and LLM apps 0.47, AI in business and industry 0.19)
- [Talks, Europe 2026] Human-in-the-Loop Automation with n8n  
  (Jev: Building agents and LLM apps 0.97, Trust, explanation and decisions 0.03)
- [YC companies, YC Summer 2025] ContextFort: Visibility and Controls for Browser Agents  
  (Jev: Building agents and LLM apps 0.52, Society, policy and safety 0.23)

### 4. AI in business and industry

Description: AI applied to a business function or an industry, and the companies doing it: legal, finance, insurance, accounting, sales, marketing, customer support, recruiting, operations, enterprise software, and AI-native startups and their markets.

- Works with it on top: 1,170 (7.3% of all). Clear-cut (p >= 0.7): 68%.
- Most often split with: Building agents and LLM apps (156 works); split with any region: 492.
- Sources, raw: Talks 12%, Venue papers 2%, arXiv preprints 7%, Hacker News 22%, YC companies 54%, Podcasts 2%. Pooled: Talks 15%, Venue papers 3%, arXiv preprints 2%, Hacker News 9%, YC companies 68%, Podcasts 3%.
- Phrases that set it apart: AI native, AI agents, sales, enterprises, startups, email, insurance, pricing

Most typical:
- [Talks, NYC 2026] Buy, Build, Deploy: Using M&A to Drive AI Transformation  
  (Jev: AI in business and industry 1.00)
- [Hacker News, HN] Microsoft drops AI sales targets in half after salespeople miss their quotas  
  (Jev: AI in business and industry 1.00)
- [YC companies, YC Summer 2025] F2: The AI platform for private markets investors  
  (Jev: AI in business and industry 1.00)
- [Podcasts, Latent Space] No, Don't Do Palantir for AI  
  (Jev: AI in business and industry 1.00)
- [Talks, World's Fair 2026] AI-Driven Multi-Document Correlation for Financial Compliance  
  (Jev: AI in business and industry 1.00)

Most split (closest to even between two):
- [YC companies, YC Summer 2026] Inkbox: Give agents a computer with their own email, phone, iMsg, and WhatsApp  
  (Jev: AI in business and industry 0.50, Building agents and LLM apps 0.50)
- [Talks, NYC 2026] How Bridgewater Turned 100 Million Documents Into an Edge  
  (Jev: Building agents and LLM apps 0.50, AI in business and industry 0.49)
- [Talks, World's Fair 2026] Connect AI to Billions of Legal Documents  
  (Jev: Building agents and LLM apps 0.50, AI in business and industry 0.49)
- [Hacker News, HN] OpenAI annualised revenues $20B less than previously signalled  
  (Jev: Models, labs and compute 0.50, AI in business and industry 0.49)
- [YC companies, YC Summer 2026] Prescience, Inc.: Superintelligent health insurance that keeps employees healthy  
  (Jev: AI in business and industry 0.51, Health, care and accessibility 0.49)

Random members:
- [Venue papers, CHI] Reimagining Legal Fact Verification with GenAI: Toward Effective Human-AI Collaboration  
  (Jev: AI in business and industry 0.56, Trust, explanation and decisions 0.41)
- [YC companies, YC Fall 2026] Risklytics: Insurance for Frontier Tech  
  (Jev: AI in business and industry 0.97, Society, policy and safety 0.01)
- [Hacker News, HN] OpenAI ad partner now selling ChatGPT ad placements based on “prompt relevance”  
  (Jev: AI in business and industry 0.84, Models, labs and compute 0.11)
- [YC companies, YC Fall 2025] Lunavo: Lunavo is the AI assistant for carriers.  
  (Jev: AI in business and industry 0.96, Building agents and LLM apps 0.04)
- [YC companies, YC Summer 2026] COACH: The AI Coach for in person sales reps.  
  (Jev: AI in business and industry 0.99, Voice, speech and emotion 0.01)
- [Hacker News, HN] Apple squandered the Holy Grail  
  (Jev: AI in business and industry 0.40, Models, labs and compute 0.36)

### 5. Society, policy and safety

Description: AI's effects on society and how it is governed: privacy and surveillance, misinformation, social media and content moderation, copyright, regulation and policy, AI safety, alignment and risk, ethics, jobs and the economy, public opinion.

- Works with it on top: 1,724 (10.7% of all). Clear-cut (p >= 0.7): 63%.
- Most often split with: Trust, explanation and decisions (147 works); split with any region: 672.
- Sources, raw: Talks 1%, Venue papers 20%, arXiv preprints 24%, Hacker News 53%, YC companies 1%, Podcasts 0%. Pooled: Talks 3%, Venue papers 44%, arXiv preprints 15%, Hacker News 37%, YC companies 1%, Podcasts 1%.
- Phrases that set it apart: harms, social media, governance, moderation, social media platforms, misinformation, privacy, responsible AI

Most typical:
- [Venue papers, CHI] Lost in Moderation: How Commercial Content Moderation APIs Over- and Under-Moderate Group-Targeted Hate Speech and Linguistic Variations  
  (Jev: Society, policy and safety 1.00)
- [arXiv preprints, arXiv] From Neglect to Resignation: Understanding the Evolution of Mobile Privacy  
  (Jev: Society, policy and safety 1.00)
- [Hacker News, HN] Europe is scaling back GDPR and relaxing AI laws  
  (Jev: Society, policy and safety 1.00)
- [Venue papers, CHI] Hashtag Re-Appropriation for Audience Control on Recommendation-Driven Social Media Xiaohongshu (rednote)  
  (Jev: Society, policy and safety 1.00)
- [arXiv preprints, arXiv] From Firms to Computation: AI Governance and the Evolution of Institutions  
  (Jev: Society, policy and safety 1.00)

Most split (closest to even between two):
- [Hacker News, HN] The trust collapse: Infinite AI content is awful  
  (Jev: Trust, explanation and decisions 0.49, Society, policy and safety 0.49)
- [Talks, Summit NY 2025] Where AI is superhuman: The right jobs to automate with LLMs  
  (Jev: Society, policy and safety 0.49, AI in business and industry 0.48)
- [Hacker News, HN] U.S. allows Anthropic to release Mythos AI to ‘trusted’ US organizations  
  (Jev: Models, labs and compute 0.50, Society, policy and safety 0.48)
- [Hacker News, HN] Mamdani bans AI in NYC schools  
  (Jev: Learning and education 0.52, Society, policy and safety 0.48)
- [Hacker News, HN] OpenAI asks U.S. for loan guarantees to fund $1T AI expansion  
  (Jev: Models, labs and compute 0.50, Society, policy and safety 0.48)

Random members:
- [Hacker News, HN] Blocking Internet Archive Won't Stop AI, but Will Erase Web's Historical Record  
  (Jev: Society, policy and safety 1.00, Models, labs and compute 0.00)
- [Hacker News, HN] Policy on the AI Exponential  
  (Jev: Society, policy and safety 0.95, Models, labs and compute 0.03)
- [Hacker News, HN] AI is predominantly replacing outsourced, offshore workers  
  (Jev: Society, policy and safety 0.98, AI in business and industry 0.02)
- [Venue papers, PACM HCI] Into the Crossfire: Evaluating the Use of a Language Model to Crowdsource Gun Violence Reports  
  (Jev: Society, policy and safety 0.80, How people use and probe LLMs 0.13)
- [Hacker News, HN] 'That's so AI ' What gen Alpha's biggest insult tells us  
  (Jev: Society, policy and safety 0.90, Trust, explanation and decisions 0.05)
- [arXiv preprints, arXiv] From the CDC to emerging infectious disease publics: The long-now of polarizing and complex health crises  
  (Jev: Society, policy and safety 0.81, None 0.16)

### 6. Trust, explanation and decisions

Description: How people judge, rely on and work alongside AI: trust and reliance, explainable AI, human-AI decision-making and collaboration, human oversight and control, fairness and bias as people perceive them.

- Works with it on top: 1,141 (7.1% of all). Clear-cut (p >= 0.7): 62%.
- Most often split with: Society, policy and safety (147 works); split with any region: 568.
- Sources, raw: Talks 1%, Venue papers 26%, arXiv preprints 69%, Hacker News 4%, YC companies 0%. Pooled: Talks 2%, Venue papers 55%, arXiv preprints 40%, Hacker News 3%, YC companies 1%.
- Phrases that set it apart: trust, decision-making, explanations, explainable AI, reliance, human-ai collaboration, artificial intelligence, human-ai interaction

Most typical:
- [Venue papers, IUI] Is Conversational XAI All You Need? Human-AI Decision Making With a Conversational XAI Assistant  
  (Jev: Trust, explanation and decisions 1.00)
- [arXiv preprints, arXiv] Selective Prediction Reduces the Negative Effects of Automation Bias Overall but Increases False Negatives  
  (Jev: Trust, explanation and decisions 1.00)
- [Venue papers, CHI] As Confidence Aligns: Understanding the Effect of AI Confidence on Human Self-confidence in Human-AI Decision Making  
  (Jev: Trust, explanation and decisions 1.00)
- [arXiv preprints, arXiv] What Should Explanations Contain? A Human-Centered Explanation Content Model for Local, Post-Hoc Explanations  
  (Jev: Trust, explanation and decisions 1.00)
- [Venue papers, CHI] Contrastive Explanations That Anticipate Human Misconceptions Can Improve Human Decision-Making Skills  
  (Jev: Trust, explanation and decisions 1.00)

Most split (closest to even between two):
- [Hacker News, HN] The trust collapse: Infinite AI content is awful  
  (Jev: Trust, explanation and decisions 0.49, Society, policy and safety 0.49)
- [Venue papers, CHI] Bridging the Trust Gap: Investigating the Role of Trust Transfer in the Adoption of AI Instructors for Digital Privacy Education  
  (Jev: Learning and education 0.50, Trust, explanation and decisions 0.49)
- [arXiv preprints, arXiv] Available but Unclaimed: An Empirical Study of Human-AI Synergy  
  (Jev: How people use and probe LLMs 0.51, Trust, explanation and decisions 0.49)
- [arXiv preprints, arXiv] Cooperation Through Indirect Reciprocity in Child-Robot Interactions  
  (Jev: Trust, explanation and decisions 0.50, Robots, vehicles and physical AI 0.49)
- [Venue papers, CHI] Certified AI System = Trustworthy? Exploring Expert and Lay User Perceptions and Needs Regarding AI Certification  
  (Jev: Trust, explanation and decisions 0.52, Society, policy and safety 0.48)

Random members:
- [arXiv preprints, arXiv] Agentic Explainability at Scale: Between Corporate Fears and XAI Needs  
  (Jev: Trust, explanation and decisions 0.49, Building agents and LLM apps 0.47)
- [arXiv preprints, arXiv] Harnessing LLMs Without Surrendering Control: Delegation Boundaries in Visual Data Storytelling Authoring  
  (Jev: Trust, explanation and decisions 0.54, Design and visualization 0.39)
- [Venue papers, CHI] Beyond Accuracy: Experts See AI Fact-Checks as Accurate but Less Useful  
  (Jev: Trust, explanation and decisions 0.65, Society, policy and safety 0.28)
- [arXiv preprints, arXiv] Efficiency with Rigor! A Trustworthy LLM-powered Workflow for Qualitative Data Analysis  
  (Jev: Trust, explanation and decisions 0.89, How people use and probe LLMs 0.04)
- [Venue papers, PACM HCI] Exploring Multidimensional Checkworthiness: Designing AI-assisted Claim Prioritization for Human Fact-checkers  
  (Jev: Trust, explanation and decisions 0.50, Society, policy and safety 0.39)
- [arXiv preprints, arXiv] Regimes of Scale in AI Meteorology  
  (Jev: Trust, explanation and decisions 0.60, AI in business and industry 0.23)

### 7. How people use and probe LLMs

Description: Studies of what language models do and how people use general-purpose AI assistants: LLM behaviour, reasoning and failure modes, comparing LLM output with people's, prompting by end users, search, question answering and information seeking with AI, LLMs simulating people.

- Works with it on top: 828 (5.2% of all). Clear-cut (p >= 0.7): 44%.
- Most often split with: Trust, explanation and decisions (94 works); split with any region: 567.
- Sources, raw: Talks 1%, Venue papers 18%, arXiv preprints 50%, Hacker News 30%, YC companies 0%, Podcasts 0%. Pooled: Talks 3%, Venue papers 42%, arXiv preprints 32%, Hacker News 22%, YC companies 0%, Podcasts 1%.
- Phrases that set it apart: LLMs, language models, information seeking, chatgpt, personas, human-llm interaction, validity, search

Most typical:
- [arXiv preprints, arXiv] User Prompting Strategies and ChatGPT Contextual Adaptation Shape Conversational Information-Seeking Experiences  
  (Jev: How people use and probe LLMs 1.00)
- [Hacker News, HN] Add "fucking" to your Google searches to neutralize AI summaries  
  (Jev: How people use and probe LLMs 1.00)
- [arXiv preprints, arXiv] In Silico Development of Psychometric Scales: Feasibility of Representative Population Data Simulation with LLMs  
  (Jev: How people use and probe LLMs 1.00)
- [Hacker News, HN] How People Use ChatGPT [pdf]  
  (Jev: How people use and probe LLMs 1.00)
- [arXiv preprints, arXiv] Evaluating LLMs as Human Surrogates in Controlled Experiments  
  (Jev: How people use and probe LLMs 1.00)

Most split (closest to even between two):
- [Hacker News, HN] How University Students Use Claude  
  (Jev: Learning and education 0.51, How people use and probe LLMs 0.49)
- [Venue papers, IUI] The Pluralistic Nature of Emotion: Human and Machine Interpretations of Textual Emotional Content  
  (Jev: Voice, speech and emotion 0.51, How people use and probe LLMs 0.49)
- [arXiv preprints, arXiv] Available but Unclaimed: An Empirical Study of Human-AI Synergy  
  (Jev: How people use and probe LLMs 0.51, Trust, explanation and decisions 0.49)
- [Hacker News, HN] Understanding ChatGPT Work  
  (Jev: How people use and probe LLMs 0.50, Models, labs and compute 0.48)
- [Hacker News, HN] Local Deep Research – ArXiv, wiki and other searches included  
  (Jev: How people use and probe LLMs 0.49, Building agents and LLM apps 0.48)

Random members:
- [Venue papers, DIS] ConSearcher: Supporting Conversational Information Seeking in Online Communities with Member Personas  
  (Jev: How people use and probe LLMs 0.94, Building agents and LLM apps 0.06)
- [arXiv preprints, arXiv] Report on The 1st Workshop on Human-Centered Proactive and Personalized Agents for Interactive Information Access at CHIIR 2026  
  (Jev: How people use and probe LLMs 0.45, Trust, explanation and decisions 0.29)
- [Hacker News, HN] Adding a feature because ChatGPT incorrectly thinks it exists  
  (Jev: How people use and probe LLMs 0.53, Software development with AI 0.16)
- [arXiv preprints, arXiv] From Searchable to Non-Searchable: Generative AI and Information Diversity in Online Information Seeking  
  (Jev: How people use and probe LLMs 0.99, Society, policy and safety 0.01)
- [Venue papers, CHI] InnerPond: Fostering Inter-Self Dialogue with a Multi-Agent Approach for Introspection  
  (Jev: How people use and probe LLMs 0.39, Building agents and LLM apps 0.26)
- [Hacker News, HN] Claude sabotaging ML research tasks?  
  (Jev: How people use and probe LLMs 0.61, Models, labs and compute 0.20)

### 8. Design and visualization

Description: Designing interfaces and making data visible: UI, UX and product design, design tools and design systems, prototyping, designers' practice, data visualization and visual analytics, dashboards and charts.

- Works with it on top: 1,278 (8.0% of all). Clear-cut (p >= 0.7): 63%.
- Most often split with: Trust, explanation and decisions (91 works); split with any region: 583.
- Sources, raw: Talks 13%, Venue papers 31%, arXiv preprints 49%, Hacker News 3%, YC companies 1%, Podcasts 3%. Pooled: Talks 20%, Venue papers 50%, arXiv preprints 22%, Hacker News 2%, YC companies 1%, Podcasts 5%.
- Phrases that set it apart: designers, visualizations, visual analytics, design space, charts, design systems, data visualizations, user interfaces

Most typical:
- [Talks, Hatch 2025] The design process is dead. Why Designers can no longer trust it.  
  (Jev: Design and visualization 1.00)
- [Venue papers, CHI] Data Formulator 2: Iterative Creation of Data Visualizations, with AI Transforming Data Along the Way  
  (Jev: Design and visualization 1.00)
- [arXiv preprints, arXiv] Usable but Conventional: An Empirical Study on the UX of AI-Generated Interface Prototypes  
  (Jev: Design and visualization 1.00)
- [Podcasts, Dive Club] Why AI has changed prototyping forever  
  (Jev: Design and visualization 1.00)
- [Talks, Schema 2025] Empowering designers: AI, design systems, and quality  
  (Jev: Design and visualization 1.00)

Most split (closest to even between two):
- [arXiv preprints, arXiv] From Evidence to Design: Developing an AI-Augmented UX Research Point of View for Digital Wellbeing in Emergency and Public Safety Contexts  
  (Jev: Health, care and accessibility 0.51, Design and visualization 0.49)
- [arXiv preprints, arXiv] AI-Centered Grand Challenges in Visual Analytics for Healthcare: Synthesizing the VAHC 2025 Community Experience  
  (Jev: Design and visualization 0.51, Health, care and accessibility 0.49)
- [Podcasts, Dive Club] Designing the future of Cursor  
  (Jev: Design and visualization 0.52, Software development with AI 0.48)
- [Hacker News, HN] Open Design: Use Your Coding Agent as a Design Engine  
  (Jev: Software development with AI 0.49, Design and visualization 0.48)
- [arXiv preprints, arXiv] Human-AI Coordination Zones: A Framework for Designing Human-in-the-Loop Experiences with Agentic AI  
  (Jev: Design and visualization 0.52, Trust, explanation and decisions 0.48)

Random members:
- [arXiv preprints, arXiv] Facilitating Reproducibility in Visualization Systems Research Through Containerization  
  (Jev: Design and visualization 0.96, Software development with AI 0.02)
- [arXiv preprints, arXiv] Automated Label Placement on Maps via Large Language Models  
  (Jev: Design and visualization 0.97, Building agents and LLM apps 0.03)
- [Venue papers, CHI] Catalyst for Creativity or a Hollow Trend?: A Cross-Level Perspective on The Role of Generative AI in Design  
  (Jev: Design and visualization 0.55, Creative media and play 0.39)
- [Venue papers, UIST] Delta: A DSL for Enlivening Typeset Formulas with Interactive Explanations  
  (Jev: Design and visualization 0.95, None 0.02)
- [Hacker News, HN] Xiaomi Mimo 2.6 live post-training dashboard  
  (Jev: Design and visualization 0.45, Models, labs and compute 0.31)
- [YC companies, YC Fall 2026] Proto: The coding agent for product design  
  (Jev: Design and visualization 0.78, Software development with AI 0.19)

### 9. Creative media and play

Description: Expressive and creative work with AI: image, video, 3D, animation and music generation, art, creative writing, storytelling and narrative, games and play, creativity support.

- Works with it on top: 732 (4.6% of all). Clear-cut (p >= 0.7): 63%.
- Most often split with: Design and visualization (91 works); split with any region: 364.
- Sources, raw: Talks 5%, Venue papers 38%, arXiv preprints 33%, Hacker News 20%, YC companies 4%, Podcasts 0%. Pooled: Talks 7%, Venue papers 61%, arXiv preprints 14%, Hacker News 10%, YC companies 7%, Podcasts 0%.
- Phrases that set it apart: creativity, artists, music, generative AI, image generation, storytelling, creativity support, players

Most typical:
- [Talks, Config 2026] The rules are the art: creating with AI  
  (Jev: Creative media and play 1.00)
- [Venue papers, CHI] Amuse: Human-AI Collaborative Songwriting with Multimodal Inspirations  
  (Jev: Creative media and play 1.00)
- [arXiv preprints, arXiv] Mozualization: Crafting Music and Visual Representation with Multimodal AI  
  (Jev: Creative media and play 1.00)
- [Hacker News, HN] Generative art over the years  
  (Jev: Creative media and play 1.00)
- [YC companies, YC Fall 2025] Flick: We Handle AI. You Direct Films.  
  (Jev: Creative media and play 1.00)

Most split (closest to even between two):
- [Hacker News, HN] Packing Input Frame Context in Next-Frame Prediction Models for Video Generation  
  (Jev: Models, labs and compute 0.51, Creative media and play 0.49)
- [arXiv preprints, arXiv] CASCADE: A Cascading Architecture for Social Coordination with Controllable Emergence at Low Cost  
  (Jev: Creative media and play 0.51, Building agents and LLM apps 0.49)
- [arXiv preprints, arXiv] SNAP: A Plan-Driven Framework for Controllable Interactive Narrative Generation  
  (Jev: Building agents and LLM apps 0.51, Creative media and play 0.49)
- [Hacker News, HN] 1-Bit Bonsai Image 4B Image Generation for Local Devices  
  (Jev: Models, labs and compute 0.52, Creative media and play 0.48)
- [arXiv preprints, arXiv] An Exploratory Study on Multi-modal Generative AI in AR Storytelling  
  (Jev: Immersive, wearable and sensing interfaces 0.51, Creative media and play 0.48)

Random members:
- [arXiv preprints, arXiv] Schemex: Discovering Structural Abstractions from Examples  
  (Jev: Creative media and play 0.34, Design and visualization 0.19)
- [arXiv preprints, arXiv] Breakdowns for Human-Machine Creative Reflexivity  
  (Jev: Creative media and play 0.88, Trust, explanation and decisions 0.09)
- [arXiv preprints, arXiv] AniMaster: From Story Texts to Animated Videos via Cinematic Script Generation and Interactive Authoring  
  (Jev: Creative media and play 1.00, Models, labs and compute 0.00)
- [Hacker News, HN] Profession by Isaac Asimov (1957)  
  (Jev: Creative media and play 0.34, Society, policy and safety 0.28)
- [Hacker News, HN] PenGPT: A Generative Transformer for Handwriting and Sketches  
  (Jev: Creative media and play 0.57, Models, labs and compute 0.39)
- [Talks, Config 2026] Figma deep dive: Weave  
  (Jev: Creative media and play 0.59, Design and visualization 0.37)

### 10. Voice, speech and emotion

Description: Spoken and affective interaction: voice assistants and voice agents, speech recognition and synthesis, spoken conversation, audio and sound, emotion recognition and affective computing.

- Works with it on top: 365 (2.3% of all). Clear-cut (p >= 0.7): 67%.
- Most often split with: Immersive, wearable and sensing interfaces (43 works); split with any region: 192.
- Sources, raw: Talks 10%, Venue papers 19%, arXiv preprints 44%, Hacker News 21%, YC companies 6%. Pooled: Talks 18%, Venue papers 35%, arXiv preprints 23%, Hacker News 12%, YC companies 12%.
- Phrases that set it apart: speech, emotions, voice agents, emotion recognition, affective computing, voice AI, voice interaction, audio

Most typical:
- [Talks, Europe 2026] Voice AI: when is the "Her" moment?  
  (Jev: Voice, speech and emotion 1.00)
- [Venue papers, CHI] Should Voice Agents Be Polite in an Emergency? Investigating Effects of Speech Style and Voice Tone in Emergency Simulation  
  (Jev: Voice, speech and emotion 1.00)
- [arXiv preprints, arXiv] Advancing User-Voice Interaction: Exploring Emotion-Aware Voice Assistants Through a Role-Swapping Approach  
  (Jev: Voice, speech and emotion 1.00)
- [Hacker News, HN] Show HN: Ghost Pepper – Local hold-to-talk speech-to-text for macOS  
  (Jev: Voice, speech and emotion 1.00)
- [YC companies, YC Fall 2025] AirCaps AI: Voice AI that hears what other models miss.  
  (Jev: Voice, speech and emotion 1.00)

Most split (closest to even between two):
- [Venue papers, IUI] The Pluralistic Nature of Emotion: Human and Machine Interpretations of Textual Emotional Content  
  (Jev: Voice, speech and emotion 0.51, How people use and probe LLMs 0.49)
- [arXiv preprints, arXiv] VoxAnchor: Grounding Speech Authenticity in Throat Vibration via mmWave Radar  
  (Jev: Voice, speech and emotion 0.50, Immersive, wearable and sensing interfaces 0.49)
- [Venue papers, CHI] Signals of Aggression: Modelling Multimodal Cues and Perceptual Effects in Virtual Agents  
  (Jev: Voice, speech and emotion 0.49, Immersive, wearable and sensing interfaces 0.48)
- [Hacker News, HN] Pure C, CPU-only inference with Mistral Voxtral Realtime 4B speech to text model  
  (Jev: Models, labs and compute 0.52, Voice, speech and emotion 0.47)
- [arXiv preprints, arXiv] Poster: Recognizing Hidden-in-the-Ear Private Key for Reliable Silent Speech Interface Using Multi-Task Learning  
  (Jev: Voice, speech and emotion 0.53, Immersive, wearable and sensing interfaces 0.47)

Random members:
- [arXiv preprints, arXiv] DuplexOmni: Real-Time Listening, Seeing, Thinking, and Speaking for Full-Duplex Interaction  
  (Jev: Voice, speech and emotion 0.76, Models, labs and compute 0.12)
- [Venue papers, CHI] SonicSieve: Bringing Directional Speech Extraction to Smartphones Using Acoustic Microstructures  
  (Jev: Voice, speech and emotion 0.84, Immersive, wearable and sensing interfaces 0.16)
- [arXiv preprints, arXiv] A Proxy-Based Method for Mapping Discrete Emotions onto VAD model  
  (Jev: Voice, speech and emotion 0.98, Design and visualization 0.01)
- [arXiv preprints, arXiv] Investigating Affective Use and Emotional Well-being on ChatGPT  
  (Jev: Voice, speech and emotion 0.52, How people use and probe LLMs 0.32)
- [Hacker News, HN] Omnilingual ASR: Advancing automatic speech recognition for 1600 languages  
  (Jev: Voice, speech and emotion 0.98, Models, labs and compute 0.02)
- [Hacker News, HN] Local, CPU-Friendly, High-Quality TTS (Text-to-Speech) with Kokoro  
  (Jev: Voice, speech and emotion 0.95, Models, labs and compute 0.05)

### 11. Immersive, wearable and sensing interfaces

Description: Interaction beyond the flat screen: virtual, augmented and mixed reality, gestures, touch and haptics, wearables and smart glasses, eye tracking, body, physiological and brain sensing, fabrication and physical prototyping, novel input devices.

- Works with it on top: 1,186 (7.4% of all). Clear-cut (p >= 0.7): 76%.
- Most often split with: Health, care and accessibility (114 works); split with any region: 385.
- Sources, raw: Talks 0%, Venue papers 39%, arXiv preprints 57%, Hacker News 2%, YC companies 1%. Pooled: Talks 1%, Venue papers 69%, arXiv preprints 28%, Hacker News 1%, YC companies 1%.
- Phrases that set it apart: virtual reality, gestures, sensors, EEG, sensing, augmented reality, eye tracking, brain-computer interfaces

Most typical:
- [Venue papers, CHI] LLM Integration in Extended Reality: A Comprehensive Review of Current Trends, Challenges, and Future Perspectives  
  (Jev: Immersive, wearable and sensing interfaces 1.00)
- [arXiv preprints, arXiv] GazeCode: Recall-Based Verification for Higher-Quality In-the-Wild Mobile Gaze Data Collection  
  (Jev: Immersive, wearable and sensing interfaces 1.00)
- [YC companies, YC Fall 2026] Dydema: A consumer brain-computer interface you can map to anything.  
  (Jev: Immersive, wearable and sensing interfaces 1.00)
- [Venue papers, UIST] ProMemAssist: Exploring Timely Proactive Assistance Through Working Memory Modeling in Multi-Modal Wearable Devices  
  (Jev: Immersive, wearable and sensing interfaces 1.00)
- [arXiv preprints, arXiv] Predicting User Grasp Intentions in Virtual Reality  
  (Jev: Immersive, wearable and sensing interfaces 1.00)

Most split (closest to even between two):
- [arXiv preprints, arXiv] Learning Hanzi Character Through VR-Based Mortise-Tenon  
  (Jev: Immersive, wearable and sensing interfaces 0.51, Learning and education 0.49)
- [YC companies, YC Summer 2026] Lumeria: Oura Ring for Skin  
  (Jev: Health, care and accessibility 0.50, Immersive, wearable and sensing interfaces 0.49)
- [arXiv preprints, arXiv] FreeBrush: Motor Signals-Based Toothbrushing Monitoring System for Electric Toothbrushes  
  (Jev: Immersive, wearable and sensing interfaces 0.50, Health, care and accessibility 0.49)
- [arXiv preprints, arXiv] VoxAnchor: Grounding Speech Authenticity in Throat Vibration via mmWave Radar  
  (Jev: Voice, speech and emotion 0.50, Immersive, wearable and sensing interfaces 0.49)
- [Venue papers, PACM HCI] Customizing Generated Signs and Voices of AI Avatars: Deaf-Centric Mixed-Reality Design for Deaf-Hearing Communication  
  (Jev: Health, care and accessibility 0.49, Immersive, wearable and sensing interfaces 0.48)

Random members:
- [Venue papers, PACM HCI] Calibration-Free Eye Tracking through Binocular-Constrained Homography Normalization  
  (Jev: Immersive, wearable and sensing interfaces 1.00, Models, labs and compute 0.00)
- [Venue papers, UIST] GuitarPie: Using the Fretboard of an Electric Guitar for Audio-Based Pie Menu Interaction  
  (Jev: Immersive, wearable and sensing interfaces 0.88, Design and visualization 0.10)
- [arXiv preprints, arXiv] Bringing physics-based controller policies to virtual reality  
  (Jev: Immersive, wearable and sensing interfaces 0.89, Creative media and play 0.08)
- [Venue papers, PACM HCI] AI as a Bridge Across Ages: Exploring The Opportunities of Artificial Intelligence in Supporting Inter-Generational Communication in Virtual Reality  
  (Jev: Immersive, wearable and sensing interfaces 0.87, Health, care and accessibility 0.10)
- [Talks, Config 2025] Redesigning the computer mouse  
  (Jev: Immersive, wearable and sensing interfaces 0.67, Health, care and accessibility 0.33)
- [Venue papers, UIST] ProForm: Solder-Free Circuit Assembly Using Thermoforming  
  (Jev: Immersive, wearable and sensing interfaces 0.73, None 0.20)

### 12. Robots, vehicles and physical AI

Description: AI that acts in the physical world: robots and human-robot interaction, autonomous vehicles and driving, drones, manufacturing and industrial automation, embodied and physical AI, simulation for robotics.

- Works with it on top: 549 (3.4% of all). Clear-cut (p >= 0.7): 76%.
- Most often split with: Trust, explanation and decisions (40 works); split with any region: 200.
- Sources, raw: Talks 3%, Venue papers 17%, arXiv preprints 40%, Hacker News 19%, YC companies 20%, Podcasts 0%. Pooled: Talks 6%, Venue papers 30%, arXiv preprints 19%, Hacker News 10%, YC companies 35%, Podcasts 0%.
- Phrases that set it apart: robots, vehicles, human-robot interaction, autonomous vehicles, social robots, driving, physical AI, drones

Most typical:
- [Talks, World's Fair 2026] Robotics Has Been Stuck for 70 Years  
  (Jev: Robots, vehicles and physical AI 1.00)
- [Venue papers, CHI] The Robotability Score: Enabling Harmonious Robot Navigation on Urban Streets  
  (Jev: Robots, vehicles and physical AI 1.00)
- [arXiv preprints, arXiv] PeRoI: A Pedestrian-Robot Interaction Dataset for Learning Avoidance, Neutrality, and Attraction Behaviors in Social Navigation  
  (Jev: Robots, vehicles and physical AI 1.00)
- [Hacker News, HN] Self driving 1993 Volvo with open pilot  
  (Jev: Robots, vehicles and physical AI 1.00)
- [YC companies, YC Winter 2025] Proception Inc: Making humanoids dexterous enough to thread a needle  
  (Jev: Robots, vehicles and physical AI 1.00)

Most split (closest to even between two):
- [arXiv preprints, arXiv] Cooperation Through Indirect Reciprocity in Child-Robot Interactions  
  (Jev: Trust, explanation and decisions 0.50, Robots, vehicles and physical AI 0.49)
- [arXiv preprints, arXiv] Exploring Socially Assistive Peer Mediation Robots for Teaching Conflict Resolution to Elementary School Students  
  (Jev: Learning and education 0.50, Robots, vehicles and physical AI 0.49)
- [Talks, CODE 2025 online] Agents are Robots Too: What Self-Driving Taught Me About Building Agents  
  (Jev: Building agents and LLM apps 0.52, Robots, vehicles and physical AI 0.48)
- [arXiv preprints, arXiv] Design strategies for empathetic AI robots for older adults  
  (Jev: Health, care and accessibility 0.51, Robots, vehicles and physical AI 0.48)
- [arXiv preprints, arXiv] Position: Human-Robot Interaction in Embodied Intelligence Demands a Shift From Static Privacy Controls to Dynamic Learning  
  (Jev: Society, policy and safety 0.50, Robots, vehicles and physical AI 0.48)

Random members:
- [YC companies, YC Winter 2026] Asimov: Real-world human movement data for humanoid robots  
  (Jev: Robots, vehicles and physical AI 1.00, Models, labs and compute 0.00)
- [YC companies, YC Spring 2026] 9 Mothers: Counter Drone Systems. $1.6m sales. We delivered for the DoW.  
  (Jev: Robots, vehicles and physical AI 0.92, AI in business and industry 0.07)
- [YC companies, YC Fall 2025] Piggy Robotics: Humanoid robots that do your chores for the price of an iPhone!  
  (Jev: Robots, vehicles and physical AI 1.00, Models, labs and compute 0.00)
- [YC companies, YC Fall 2026] Deploy: Deploying AI powered robots to automate complex tasks  
  (Jev: Robots, vehicles and physical AI 1.00, Models, labs and compute 0.00)
- [arXiv preprints, arXiv] Designing Empathetic Companions: Exploring Personality, Emotion, and Trust in Social Robots  
  (Jev: Robots, vehicles and physical AI 0.91, Health, care and accessibility 0.04)
- [arXiv preprints, arXiv] Designing Effective Human-Swarm Interaction Interfaces: Insights from a User Study on Task Performance  
  (Jev: Robots, vehicles and physical AI 0.78, Design and visualization 0.22)

### 13. Health, care and accessibility

Description: AI for health, care and people with disabilities: patients and clinicians, medicine and biotech, mental health and therapy, well-being, older adults and caregiving, AI companions for support, blind and low-vision users, assistive technology and accessibility.

- Works with it on top: 1,293 (8.1% of all). Clear-cut (p >= 0.7): 78%.
- Most often split with: Immersive, wearable and sensing interfaces (114 works); split with any region: 423.
- Sources, raw: Talks 1%, Venue papers 28%, arXiv preprints 61%, Hacker News 3%, YC companies 7%, Podcasts 0%. Pooled: Talks 2%, Venue papers 52%, arXiv preprints 31%, Hacker News 2%, YC companies 13%, Podcasts 0%.
- Phrases that set it apart: patients, mental health, clinicians, low vision, older adults, well-being, accessibility, therapy

Most typical:
- [Venue papers, DIS] Describe Now: User-Driven Audio Description for Blind and Low Vision Individuals  
  (Jev: Health, care and accessibility 1.00)
- [arXiv preprints, arXiv] The Speculative Future of Conversational AI for Neurocognitive Disorder Screening: a Multi-Stakeholder Perspective  
  (Jev: Health, care and accessibility 1.00)
- [Hacker News, HN] AI helps unravel a cause of Alzheimer’s and identify a therapeutic candidate  
  (Jev: Health, care and accessibility 1.00)
- [YC companies, YC Fall 2025] Kaigo Health: AI outpatient care workforce  
  (Jev: Health, care and accessibility 1.00)
- [Venue papers, CHI] CardioAI: A Multimodal AI-based System to Support Symptom Monitoring and Risk Prediction of Cancer Treatment-Induced Cardiotoxicity  
  (Jev: Health, care and accessibility 1.00)

Most split (closest to even between two):
- [Venue papers, CHI] The Impact of Generative AI Coding Assistants on Developers Who Are Visually Impaired  
  (Jev: Health, care and accessibility 0.51, Software development with AI 0.49)
- [YC companies, YC Summer 2026] Lumeria: Oura Ring for Skin  
  (Jev: Health, care and accessibility 0.50, Immersive, wearable and sensing interfaces 0.49)
- [arXiv preprints, arXiv] From Evidence to Design: Developing an AI-Augmented UX Research Point of View for Digital Wellbeing in Emergency and Public Safety Contexts  
  (Jev: Health, care and accessibility 0.51, Design and visualization 0.49)
- [YC companies, YC Summer 2026] Prescience, Inc.: Superintelligent health insurance that keeps employees healthy  
  (Jev: AI in business and industry 0.51, Health, care and accessibility 0.49)
- [arXiv preprints, arXiv] FreeBrush: Motor Signals-Based Toothbrushing Monitoring System for Electric Toothbrushes  
  (Jev: Immersive, wearable and sensing interfaces 0.50, Health, care and accessibility 0.49)

Random members:
- [Venue papers, PACM HCI] Unremarkable to Remarkable AI Agent: Exploring Boundaries of Agent Intervention for Adults With and Without Cognitive Impairment  
  (Jev: Health, care and accessibility 0.98, Trust, explanation and decisions 0.02)
- [arXiv preprints, arXiv] Invasive and Non-Invasive Neural Decoding of Motor Performance in Parkinson's Disease for Personalized Deep Brain Stimulation  
  (Jev: Health, care and accessibility 0.77, Immersive, wearable and sensing interfaces 0.23)
- [Venue papers, CHI] ADCanvas: Accessible and Conversational Audio Description Authoring for Blind and Low Vision Creators  
  (Jev: Health, care and accessibility 0.99, Design and visualization 0.01)
- [arXiv preprints, arXiv] How LLMs Respond to Escalating Delusions: Four Longitudinal Trajectories of Model Behavior  
  (Jev: Health, care and accessibility 0.66, How people use and probe LLMs 0.19)
- [arXiv preprints, arXiv] Eye2Recall: Exploring the Design of Enhancing Reminiscence Activities via Eye Tracking-Based LLM-Powered Interaction Experience for Older Adults  
  (Jev: Health, care and accessibility 0.76, Immersive, wearable and sensing interfaces 0.22)
- [arXiv preprints, arXiv] SurgGraph: Quantitative Laparoscopic Video Understanding via Geometry-Grounded Scene Graphs  
  (Jev: Health, care and accessibility 0.94, Models, labs and compute 0.02)

### 14. Learning and education

Description: AI in teaching and learning: students and teachers, classrooms and universities, tutoring and feedback, AI literacy, children's learning, skills and training.

- Works with it on top: 972 (6.1% of all). Clear-cut (p >= 0.7): 81%.
- Most often split with: Immersive, wearable and sensing interfaces (36 works); split with any region: 244.
- Sources, raw: Talks 0%, Venue papers 23%, arXiv preprints 67%, Hacker News 8%, YC companies 2%. Pooled: Talks 0%, Venue papers 50%, arXiv preprints 41%, Hacker News 6%, YC companies 3%.
- Phrases that set it apart: students, education, learning, teachers, learning outcomes, instructors, AI literacy, tutors

Most typical:
- [Venue papers, CHI] PAIGE: Examining Learning Outcomes and Experiences with Personalized AI-Generated Educational Podcasts  
  (Jev: Learning and education 1.00)
- [arXiv preprints, arXiv] TRACE: AI-Assisted Assessment of Collaborative Projects in Computer Science Education  
  (Jev: Learning and education 1.00)
- [Hacker News, HN] Failing grades soar with AI usage, dwindling math skills in Berkeley CS classes  
  (Jev: Learning and education 1.00)
- [YC companies, YC Summer 2026] Bloomy: AI-native learning for every school  
  (Jev: Learning and education 1.00)
- [Venue papers, PACM HCI] Generative Co-Learners: Enhancing Cognitive and Social Presence of Students in Asynchronous Learning with Generative AI  
  (Jev: Learning and education 1.00)

Most split (closest to even between two):
- [Hacker News, HN] How University Students Use Claude  
  (Jev: Learning and education 0.51, How people use and probe LLMs 0.49)
- [Venue papers, CHI] Bridging the Trust Gap: Investigating the Role of Trust Transfer in the Adoption of AI Instructors for Digital Privacy Education  
  (Jev: Learning and education 0.50, Trust, explanation and decisions 0.49)
- [arXiv preprints, arXiv] Learning Hanzi Character Through VR-Based Mortise-Tenon  
  (Jev: Immersive, wearable and sensing interfaces 0.51, Learning and education 0.49)
- [arXiv preprints, arXiv] Evaluating Generative AI as an Educational Tool for Radiology Resident Report Drafting  
  (Jev: Health, care and accessibility 0.49, Learning and education 0.49)
- [arXiv preprints, arXiv] LLM Chatbot-Creation Approaches  
  (Jev: Building agents and LLM apps 0.51, Learning and education 0.49)

Random members:
- [arXiv preprints, arXiv] Your Thoughtful Opponent: Embracing Cognitive Conflict with Peer Agent  
  (Jev: Learning and education 0.75, Building agents and LLM apps 0.11)
- [arXiv preprints, arXiv] GAMER PAT: Research as a Serious Game  
  (Jev: Learning and education 0.83, Creative media and play 0.09)
- [arXiv preprints, arXiv] AICoFe Demo: AI-based Collaborative Feedback System  
  (Jev: Learning and education 1.00, Models, labs and compute 0.00)
- [Venue papers, CHI] A Tale of Many Futures: Children in Finland and India Envision the Future of Education  
  (Jev: Learning and education 0.96, Society, policy and safety 0.02)
- [arXiv preprints, arXiv] AISSA Demo: AI-based Student Slides Analysis Tool for Automated Grading and Feedback  
  (Jev: Learning and education 1.00, Models, labs and compute 0.00)
- [Venue papers, DIS] Co-Designing with Transformers: Unpacking the Complex Role of GenAI in Interactive System Design Education  
  (Jev: Learning and education 0.75, Design and visualization 0.21)

## Fuzziest borders (works split between two)

- Building agents and LLM apps / AI in business and industry: 156
- Society, policy and safety / Trust, explanation and decisions: 147
- Software development with AI / Building agents and LLM apps: 123
- Immersive, wearable and sensing interfaces / Health, care and accessibility: 114
- Models, labs and compute / Building agents and LLM apps: 113
- Models, labs and compute / AI in business and industry: 99
- Trust, explanation and decisions / How people use and probe LLMs: 94
- Design and visualization / Creative media and play: 91
- Trust, explanation and decisions / Design and visualization: 91
- Models, labs and compute / Software development with AI: 89

## No clear home

1,374 works: 1,198 with top region < 0.5 (not split), 176 with 'None' on top.

Which region the low-top ones lean to: How people use and probe LLMs 178; Society, policy and safety 168; Building agents and LLM apps 152; Design and visualization 116; Trust, explanation and decisions 116; AI in business and industry 92; Models, labs and compute 91; Software development with AI 72; Creative media and play 58; Immersive, wearable and sensing interfaces 49; Learning and education 38; Health, care and accessibility 29; Robots, vehicles and physical AI 20; Voice, speech and emotion 19

Phrases that set them apart: LLMs (256), AI companions (21), negotiation (17), personalized AI (9), language models (197), writing assistants (9), social norms (7), technology probe (9), validity (18), AI bots (5), writers (17), chatbots (54), presence (27), identity exploration (3), journalists (6), conversational recommender systems (4)

Old map clusters where they gather most: Mixed: Rust, AI dev tools and self-improvement (22% no home); AI engineering and big-picture AI essays (20% no home); Foundation models, world models and chip design (19% no home); Chatbot relationships, disclosure and persuasion (18% no home); Conversational agents, personas and group chat (17% no home); Mixed: product building, startups and manufacturing (17% no home); AI writing tools and writers (17% no home); Generative AI in games (16% no home)

Random works with no clear home (top < 0.5):
- [arXiv preprints, arXiv] Development and Benchmarking of a Blended Human-AI Qualitative Research Assistant  
  (Jev: How people use and probe LLMs 0.43, Trust, explanation and decisions 0.27, Building agents and LLM apps 0.17)
- [Hacker News, HN] Oracle may slash up to 30k jobs to fund AI data-centers as US banks retreat  
  (Jev: AI in business and industry 0.38, Models, labs and compute 0.32, Society, policy and safety 0.30)
- [arXiv preprints, arXiv] AI-Mediated Negotiation: Design Reflections and Lessons  
  (Jev: Learning and education 0.41, AI in business and industry 0.18, How people use and probe LLMs 0.18)
- [Hacker News, HN] OlmOCR: Open-source tool to extract plain text from PDFs  
  (Jev: Models, labs and compute 0.48, None 0.29, Software development with AI 0.11)
- [Hacker News, HN] The Metamorphosis of Prime Intellect (1994)  
  (Jev: Creative media and play 0.49, None 0.31, Society, policy and safety 0.18)
- [Venue papers, CHI] Estimating Shared Mental Models via Communication-Categorized Directed Graphs  
  (Jev: AI in business and industry 0.32, Trust, explanation and decisions 0.28, None 0.18)
- [Hacker News, HN] Show HN: Open-sourcing our text-to-CAD app  
  (Jev: Creative media and play 0.44, Building agents and LLM apps 0.27, Design and visualization 0.19)
- [arXiv preprints, arXiv] A Multi-Agent Framework for Democratizing XR Content Creation in K-12 Classrooms  
  (Jev: Learning and education 0.46, Building agents and LLM apps 0.27, Immersive, wearable and sensing interfaces 0.24)
- [Podcasts, Latent Space] Senior Dev: This "Grill Me" Prompt Is Going Viral Among Top Engineers  
  (Jev: How people use and probe LLMs 0.40, Software development with AI 0.36, Learning and education 0.13)
- [Hacker News, HN] OpenAI is building a social network?  
  (Jev: Society, policy and safety 0.43, AI in business and industry 0.28, Building agents and LLM apps 0.14)
- [Venue papers, CHI] Understanding Teen Overreliance on AI Companion Chatbots Through Self-Reported Reddit Narratives  
  (Jev: Health, care and accessibility 0.45, Society, policy and safety 0.33, Trust, explanation and decisions 0.14)
- [Hacker News, HN] LinkedIn CringeBot 3000  
  (Jev: Building agents and LLM apps 0.30, Creative media and play 0.21, AI in business and industry 0.18)
- [Hacker News, HN] Coping with dumb LLMs using classic ML  
  (Jev: How people use and probe LLMs 0.39, Models, labs and compute 0.32, Building agents and LLM apps 0.23)
- [Hacker News, HN] A.I. researchers are negotiating $250M pay packages  
  (Jev: Society, policy and safety 0.37, Models, labs and compute 0.35, AI in business and industry 0.21)
- [arXiv preprints, arXiv] The AI Side of the Human-AI Companion Relationship: Contributions to Users' Mental Models  
  (Jev: Health, care and accessibility 0.40, Trust, explanation and decisions 0.34, How people use and probe LLMs 0.16)
- [arXiv preprints, arXiv] Toward Frontier-Quality Declarative UI Generation at Small-Model Cost  
  (Jev: Design and visualization 0.41, Software development with AI 0.33, Models, labs and compute 0.15)
- [Hacker News, HN] AI: Accelerated Incompetence  
  (Jev: Society, policy and safety 0.47, Software development with AI 0.15, Trust, explanation and decisions 0.10)
- [Hacker News, HN] OpenAI, the Partition Principle, and Mathematics  
  (Jev: Models, labs and compute 0.35, How people use and probe LLMs 0.32, None 0.29)
- [Hacker News, HN] AI doesn't lighten the burden of mastery  
  (Jev: Society, policy and safety 0.29, Software development with AI 0.22, Learning and education 0.20)
- [Venue papers, C&C] Reimagining Facilitation of Creative Verbal Conversations with Generative AI  
  (Jev: Voice, speech and emotion 0.44, How people use and probe LLMs 0.30, Creative media and play 0.11)
- [arXiv preprints, arXiv] Misgendering as Breakdown in Human-Machine Communication: How AI Companion Chatbot Users Experience and Repair Misgendering  
  (Jev: How people use and probe LLMs 0.48, Trust, explanation and decisions 0.26, Health, care and accessibility 0.14)
- [Hacker News, HN] Cheating the Reaper in Go  
  (Jev: Creative media and play 0.42, Models, labs and compute 0.24, None 0.22)
- [YC companies, YC Winter 2026] Cajal: Scaling formal verification to accelerate scientific discovery  
  (Jev: AI in business and industry 0.46, None 0.19, Software development with AI 0.13)
- [Hacker News, HN] Eurostar AI vulnerability: When a chatbot goes off the rails  
  (Jev: Building agents and LLM apps 0.29, How people use and probe LLMs 0.27, Society, policy and safety 0.21)
- [Hacker News, HN] AI, Tools and Transformation  
  (Jev: Building agents and LLM apps 0.32, AI in business and industry 0.28, Society, policy and safety 0.17)
- [Hacker News, HN] The Leaderboard Illusion  
  (Jev: Models, labs and compute 0.30, Society, policy and safety 0.24, Trust, explanation and decisions 0.13)
- [Talks, Config 2025] Building for the physical world  
  (Jev: Design and visualization 0.40, Robots, vehicles and physical AI 0.31, AI in business and industry 0.26)
- [arXiv preprints, arXiv] Exploring AI-Supported Disciplinary Mediation in Student Project Teams' Text-Based Communication: A Probe-Grounded Co-Design Study  
  (Jev: Learning and education 0.46, How people use and probe LLMs 0.29, Trust, explanation and decisions 0.16)
- [Hacker News, HN] Gödel's theorem debunks the most important AI myth – Roger Penrose [video]  
  (Jev: Society, policy and safety 0.48, None 0.48, Trust, explanation and decisions 0.02)
- [Hacker News, HN] Check if a file was made with Claude  
  (Jev: How people use and probe LLMs 0.32, Society, policy and safety 0.31, Trust, explanation and decisions 0.23)

Random works with 'None of these' on top:
- [Hacker News, HN] AI Demos  
  (Jev: None 0.33, Models, labs and compute 0.22, Building agents and LLM apps 0.16)
- [Venue papers, PACM HCI] Understanding Game Coaching on Gig Platforms  
  (Jev: None 0.45, Society, policy and safety 0.32, Creative media and play 0.12)
- [Hacker News, HN] NeuralOS: An operating system powered by neural networks  
  (Jev: None 0.33, Models, labs and compute 0.22, Software development with AI 0.14)
- [Hacker News, HN] Why Erdős Problems Are Falling to AI  
  (Jev: None 0.45, How people use and probe LLMs 0.41, Models, labs and compute 0.09)
- [arXiv preprints, arXiv] Multi-TAP: Multi-criteria Target Adaptive Persona Modeling for Cross-Domain Recommendation  
  (Jev: None 0.53, AI in business and industry 0.26, Models, labs and compute 0.15)
- [Hacker News, HN] Things that helped me get out of the AI 10x engineer imposter syndrome  
  (Jev: None 0.49, Software development with AI 0.34, Society, policy and safety 0.06)
- [Venue papers, PACM HCI] PACMHCI - Engineering Interactive Computing Systems June 2026: Editorial Introduction EICS001  
  (Jev: None 0.73, Design and visualization 0.18, Software development with AI 0.09)
- [Hacker News, HN] Introduction to the A* Algorithm (2014)  
  (Jev: None 0.62, Learning and education 0.34, Robots, vehicles and physical AI 0.02)
- [YC companies, YC Spring 2025] Keiki: Put your products on iMessage  
  (Jev: None 0.51, AI in business and industry 0.42, Building agents and LLM apps 0.04)
- [Hacker News, HN] Show HN: TERMy – A fast terminal assistant that does not use LLMs  
  (Jev: None 0.54, Software development with AI 0.31, Building agents and LLM apps 0.08)

## A random sample of all works (to see how labels land)

- [arXiv preprints, arXiv] See2Refine: Vision-Language Feedback Improves LLM-Based eHMI Action Designers  
  (Jev: Robots, vehicles and physical AI 0.91, Design and visualization 0.04)
- [Venue papers, CHI] Code with Me or for Me? How Increasing AI Automation Transforms Developer Workflows  
  (Jev: Software development with AI 1.00, Models, labs and compute 0.00)
- [arXiv preprints, arXiv] A Responsive Present, a Shared Past, a Social Other: Teens' Overreliance on Companion AI Chatbots  
  (Jev: Health, care and accessibility 0.45, Society, policy and safety 0.33)
- [Hacker News, HN] Claude Code is all you need  
  (Jev: Software development with AI 0.97, Building agents and LLM apps 0.02)
- [Venue papers, UIST] Armonii: Motion Design for Wearable Supernumerary Robotic Arms Toward Comfort and Embodiment  
  (Jev: Robots, vehicles and physical AI 0.70, Immersive, wearable and sensing interfaces 0.29)
- [arXiv preprints, arXiv] When the Loop Closes: Architectural Limits of In-Context Isolation, Metacognitive Co-option, and the Two-Target Design Problem in Human-LLM Systems  
  (Jev: Trust, explanation and decisions 0.59, How people use and probe LLMs 0.30)
- [arXiv preprints, arXiv] Generative UI: LLMs are Effective UI Generators  
  (Jev: Design and visualization 0.80, Building agents and LLM apps 0.16)
- [arXiv preprints, arXiv] Human-Centered Design: The Disclosure of Generative Artificial Intelligence for Emerging Professionals  
  (Jev: Design and visualization 0.62, Learning and education 0.18)
- [Hacker News, HN] AI’s coding evolution hinges on collaboration and trust  
  (Jev: Software development with AI 0.74, Trust, explanation and decisions 0.25)
- [Hacker News, HN] Show HN: Sphinx – A hook that quizzes you on your AI's code before shipping  
  (Jev: Software development with AI 0.93, Building agents and LLM apps 0.07)
- [Venue papers, UIST] ShoeGenAI: A Creativity Support Tool Bridging Design Intention and Feasibility in Shoe Design  
  (Jev: Design and visualization 0.53, Creative media and play 0.46)
- [arXiv preprints, arXiv] AutoTour: Automatic Photo Tour Guide with Smartphones and LLMs  
  (Jev: Building agents and LLM apps 0.75, Immersive, wearable and sensing interfaces 0.13)
- [arXiv preprints, arXiv] From Artifacts to Coordination: Exploring How Shared Canvases Drive Collaboration during Group Ideation  
  (Jev: Design and visualization 0.86, None 0.08)
- [Talks, World's Fair 2026] Trading Desks to Clinical Trials: Parallels in Applied Vertical AI  
  (Jev: AI in business and industry 0.80, Building agents and LLM apps 0.07)
- [arXiv preprints, arXiv] Glow with the Flow: AI-Assisted Creation of Ambient Lightscapes for Music Videos  
  (Jev: Creative media and play 0.92, Design and visualization 0.06)
- [Talks, World's Fair 2026] Multimodal Collaborative Agents for Next-Gen Commerce  
  (Jev: Building agents and LLM apps 0.87, AI in business and industry 0.12)
- [arXiv preprints, arXiv] Alignment Drift in Long-Term Human-LLM Interaction: A Mechanism-Oriented Framework  
  (Jev: How people use and probe LLMs 0.69, Society, policy and safety 0.16)
- [Hacker News, HN] Tell HN: OpenAI now requires ID verification and won't refund API credits  
  (Jev: Society, policy and safety 0.55, Models, labs and compute 0.27)
- [arXiv preprints, arXiv] "She was useful, but a bit too optimistic": Augmenting Design with Interactive Virtual Personas  
  (Jev: Design and visualization 0.65, How people use and probe LLMs 0.32)
- [arXiv preprints, arXiv] NeuroClick: Preserving Surgeon Autonomy through Hands-Free Earable Tooth-Click Control in Neurosurgery  
  (Jev: Immersive, wearable and sensing interfaces 0.90, Health, care and accessibility 0.09)
- [arXiv preprints, arXiv] A Quantitative Framework for Assessing Sleep Quality from EEG Time Series in Complex Dynamic Systems  
  (Jev: Immersive, wearable and sensing interfaces 0.61, Health, care and accessibility 0.38)
- [arXiv preprints, arXiv] 3MDBench: Medical Multimodal Multi-agent Dialogue Benchmark  
  (Jev: Health, care and accessibility 0.91, Building agents and LLM apps 0.07)
- [Venue papers, DIS] Prompt Machine: A Tangible Generative AI Tool for Supporting Children's Learning and Literacy  
  (Jev: Learning and education 1.00, Models, labs and compute 0.00)
- [Hacker News, HN] GLM 5.2 beats Claude in our benchmarks  
  (Jev: Models, labs and compute 1.00, Software development with AI 0.00)
- [arXiv preprints, arXiv] Insights Informed Generative AI for Design: Incorporating Real-world Data for Text-to-Image Output  
  (Jev: Design and visualization 0.80, Creative media and play 0.18)
