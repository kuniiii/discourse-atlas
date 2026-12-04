# Persona packet: the atlas's 18 written regions (codebook v2)

The AI discourse atlas maps what AI builders and HCI researchers say about AI interfaces, products and design, as one map. Its corpus: 16,967 items from 1 Jan 2025 to 30 Nov 2026: 1,539 AI Engineer conference talks (and design conference talks), 2,867 HCI venue papers (CHI, UIST, CSCW/PACM HCI, IUI, DIS, C&C), 6,359 arXiv HCI preprints, 4,696 Hacker News stories about AI, 1,322 Y Combinator AI companies, 184 podcast episodes. Counted as 16,057 works (preprints of a venue paper share its dot). On the map, arXiv and HN are capped to 1,500 each ('pooled'), so no single source dominates.

The map's regions are a written codebook: 18 regions plus 'None of these'. A classifier (Jev) reads each work (title, first 600 characters, key points) and gives a probability per region. The question it is asked:

> Which one region of this map of AI work and research is this item mainly about? Judge by its main subject, not by passing mentions. If several fit, pick the one that best describes the main subject. Pick the last option only if no region fits.

## Headline

- Clear home (top region p >= 0.7): 10,862 works (67.6%)
- Split between two (top two together >= 0.8): 3,222 (20.1%)
- Leaning (top 0.5 to 0.7): 615 (3.8%)
- No clear home (top < 0.5, not split): 1,184 (7.4%)
- 'None of these' on top: 174 (1.1%)

## The 18 regions, with stats and real examples

### 1. AI models and compute

Description: The models themselves and what it takes to make and run them: new model releases and what they can do (GPT, Claude, Gemini, Llama, Qwen, open-weight and local models), training and post-training, reasoning models, GPUs, chips and data centres, inference and serving, model speed and cost. A lab's funding, revenue or deals belong to AI business and jobs.

- Works with it on top: 1,542 (9.6% of all). Clear-cut (p >= 0.7): 73%.
- Most often split with: Building AI agents (87 works); split with any region: 461.
- Sources, raw: Talks 9%, Venue papers 1%, arXiv preprints 2%, Hacker News 81%, YC companies 6%, Podcasts 1%. Pooled: Talks 20%, Venue papers 2%, arXiv preprints 2%, Hacker News 60%, YC companies 13%, Podcasts 3%.
- Phrases that set it apart: GPU, inference, open models, open weights, tokens, qwen, hacker news, flash

Most typical:
- [Talks, Europe 2026] Training an LLM from Scratch, Locally  
  (Jev: AI models and compute 1.00)
- [Hacker News, HN] DeepInfer: High-performance inference framework for DeepSeek models  
  (Jev: AI models and compute 1.00)
- [YC companies, YC Winter 2026] RunAnywhere: Inference research at the frontier. Faster, cheaper frontier models…  
  (Jev: AI models and compute 1.00)
- [Talks, Europe 2026] Gemma 4 Deep Dive  
  (Jev: AI models and compute 1.00)
- [Hacker News, HN] Claude Opus 4.6  
  (Jev: AI models and compute 1.00)

Most split (closest to even between two):
- [Hacker News, HN] Flux 3  
  (Jev: Creative AI and games 0.51, AI models and compute 0.49)
- [Hacker News, HN] Rust implementation of Mistral's Voxtral Mini 4B Realtime runs in your browser  
  (Jev: AI models and compute 0.50, Voice and speech 0.49)
- [Hacker News, HN] Wan – Open-source alternative to VEO 3  
  (Jev: AI models and compute 0.51, Creative AI and games 0.49)
- [Hacker News, HN] Claude Opus 4.6 extra usage promo  
  (Jev: AI business and jobs 0.50, AI models and compute 0.49)
- [Hacker News, HN] Meta's Llama 3.1 can recall 42 percent of the first Harry Potter book  
  (Jev: AI models and compute 0.51, Model behaviour and evals 0.49)

Random members:
- [Hacker News, HN] From 300KB to 69KB per Token: How LLM Architectures Solve the KV Cache Problem  
  (Jev: AI models and compute 1.00, AI coding 0.00)
- [Hacker News, HN] GLM-5V-Turbo: Toward a Native Foundation Model for Multimodal Agents  
  (Jev: AI models and compute 0.84, Building AI agents 0.16)
- [Talks, World's Fair 2026] GPU Died. Training Didn't: Self-Healing Training at Scale  
  (Jev: AI models and compute 1.00, AI coding 0.00)
- [Hacker News, HN] Moondream 3 Preview: Frontier-level reasoning at a blazing speed  
  (Jev: AI models and compute 0.99, Model behaviour and evals 0.01)
- [Hacker News, HN] Using an open model feels surprisingly good  
  (Jev: AI models and compute 0.90, Trust and reliance 0.05)
- [Hacker News, HN] Apple Silicon Exec Explains Mac Mini AI Demand and On-Device Future  
  (Jev: AI models and compute 0.76, AI business and jobs 0.23)

### 2. AI coding

Description: Writing, reviewing, testing and maintaining software with AI: coding assistants and coding agents (Cursor, Claude Code, Copilot, Codex), models made for code, vibe coding, how AI changes developers' work and the craft of programming. An agent or model whose job is writing code belongs here.

- Works with it on top: 1,097 (6.8% of all). Clear-cut (p >= 0.7): 75%.
- Most often split with: Building AI agents (126 works); split with any region: 366.
- Sources, raw: Talks 22%, Venue papers 4%, arXiv preprints 7%, Hacker News 56%, YC companies 6%, Podcasts 5%. Pooled: Talks 39%, Venue papers 7%, arXiv preprints 3%, Hacker News 32%, YC companies 10%, Podcasts 9%.
- Phrases that set it apart: coding agents, claude code, AI coding, vibe coding, software development, engineers, code review, pull requests

Most typical:
- [Talks, World's Fair 2026] The Death of the Code Review: What the Data Actually Says  
  (Jev: AI coding 1.00)
- [Venue papers, CHI] Code with Me or for Me? How Increasing AI Automation Transforms Developer Workflows  
  (Jev: AI coding 1.00)
- [arXiv preprints, arXiv] Vibe coding: programming through conversation with artificial intelligence  
  (Jev: AI coding 1.00)
- [Hacker News, HN] Using Claude Code to modernize a 25-year-old kernel driver  
  (Jev: AI coding 1.00)
- [Podcasts, The Pragmatic Engineer] How AI will change software engineering  
  (Jev: AI coding 1.00)

Most split (closest to even between two):
- [Talks, NYC 2026] Is the Agent Harness Dead?  
  (Jev: AI coding 0.51, Building AI agents 0.49)
- [Talks, CODE 2026] What it takes to set intelligence free  
  (Jev: AI coding 0.51, Building AI agents 0.49)
- [Hacker News, HN] How to code Claude Code in 200 lines of code  
  (Jev: Building AI agents 0.51, AI coding 0.49)
- [Hacker News, HN] Uber torches 2026 AI budget on Claude Code in four months  
  (Jev: AI business and jobs 0.50, AI coding 0.49)
- [arXiv preprints, arXiv] Wide but Shallow: Coding Agents in Generative Art  
  (Jev: Creative AI and games 0.51, AI coding 0.49)

Random members:
- [Hacker News, HN] Cursor told me I should learn coding instead of asking it to generate it  
  (Jev: AI coding 0.93, Trust and reliance 0.04)
- [Talks, World's Fair 2026] Generation Is Cheap, Review Is Expensive: How to Stop Shipping AI Slop  
  (Jev: AI coding 0.94, Society and policy 0.03)
- [Hacker News, HN] Show HN: I quit coding years ago. AI brought me back  
  (Jev: AI coding 0.85, AI business and jobs 0.13)
- [Venue papers, UIST] Answering Developer Questions with Annotated Agent-Discovered Program Traces  
  (Jev: AI coding 0.78, Building AI agents 0.18)
- [YC companies, YC Spring 2026] Vespin: An inbox for your coding agents  
  (Jev: AI coding 0.70, Building AI agents 0.20)
- [arXiv preprints, arXiv] AppLooper: An Agentic Application Engineering Loop for Accountable Release with Virtual-User Feedback  
  (Jev: AI coding 0.67, Building AI agents 0.31)

### 3. Building AI agents

Description: How to engineer agents and LLM apps: agent architectures and frameworks, tool use and MCP, computer use, memory, retrieval and RAG, prompt and context engineering, evals and observability of an app, guardrails, running agents in production. A talk or post on how something is built belongs here, whatever industry it serves.

- Works with it on top: 1,357 (8.5% of all). Clear-cut (p >= 0.7): 67%.
- Most often split with: AI business and jobs (139 works); split with any region: 666.
- Sources, raw: Talks 42%, Venue papers 4%, arXiv preprints 16%, Hacker News 26%, YC companies 10%, Podcasts 1%. Pooled: Talks 60%, Venue papers 6%, arXiv preprints 6%, Hacker News 12%, YC companies 14%, Podcasts 2%.
- Phrases that set it apart: MCP, AI agents, evals, RAG, harness, MCP server, retrieval, memory

Most typical:
- [Talks, Summit NY 2025] How We Build Effective Agents  
  (Jev: Building AI agents 1.00)
- [Venue papers, CHI] AppAgent: Multimodal Agents as Smartphone Users  
  (Jev: Building AI agents 1.00)
- [arXiv preprints, arXiv] MapAgent: Trajectory-Constructed Memory-Augmented Planning for Mobile Task Automation  
  (Jev: Building AI agents 1.00)
- [Hacker News, HN] OpenAI adds MCP support to Agents SDK  
  (Jev: Building AI agents 1.00)
- [YC companies, YC Winter 2025] Mastra: The Javascript framework for building AI agents, from the Gatsby devs  
  (Jev: Building AI agents 1.00)

Most split (closest to even between two):
- [Talks, NYC 2026] Is the Agent Harness Dead?  
  (Jev: AI coding 0.51, Building AI agents 0.49)
- [Talks, CODE 2026] What it takes to set intelligence free  
  (Jev: AI coding 0.51, Building AI agents 0.49)
- [Talks, World's Fair 2026] LLM Knowledge Bases: a practical guide  
  (Jev: Research and writing tools 0.51, Building AI agents 0.49)
- [Talks, Europe 2026] Combine Skills and MCP to Close the Context Gap  
  (Jev: Building AI agents 0.50, Security and privacy 0.49)
- [Talks, World's Fair 2026] Building GTM AI Agents: Lessons from Deploying to 6,000 Users  
  (Jev: AI business and jobs 0.50, Building AI agents 0.49)

Random members:
- [Talks, World's Fair 2025] Taming Rogue AI Agents with Observability-Driven Evaluation  
  (Jev: Building AI agents 0.95, Model behaviour and evals 0.05)
- [Talks, NYC 2026] 7 Things Your AI Coworker Needs  
  (Jev: Building AI agents 0.98, AI business and jobs 0.02)
- [Talks, CODE 2025 online] Backlog.md: Terminal Kanban Board for Managing Tasks with AI Agents  
  (Jev: Building AI agents 0.88, AI coding 0.12)
- [Hacker News, HN] You should write an agent  
  (Jev: Building AI agents 0.91, None 0.05)
- [Talks, World's Fair 2026] AI Agents Don't Read Your Policy Docs. They Hit Your APIs  
  (Jev: Building AI agents 0.61, Security and privacy 0.39)
- [Hacker News, HN] Show HN: Rowboat – Open-source IDE for multi-agent systems  
  (Jev: Building AI agents 0.84, AI coding 0.13)

### 4. AI business and jobs

Description: AI as business and work: AI startups and the markets they serve (legal, finance, insurance, sales, support, recruiting, operations, enterprise software), companies adopting AI, the money (funding, revenue, valuations, pricing, deals, the AI bubble), and jobs: layoffs, automation of work, productivity, how professions and workplaces change. A company or case study goes here by the market it serves.

- Works with it on top: 1,534 (9.6% of all). Clear-cut (p >= 0.7): 71%.
- Most often split with: Building AI agents (139 works); split with any region: 564.
- Sources, raw: Talks 9%, Venue papers 2%, arXiv preprints 4%, Hacker News 38%, YC companies 44%, Podcasts 2%. Pooled: Talks 13%, Venue papers 3%, arXiv preprints 2%, Hacker News 17%, YC companies 62%, Podcasts 3%.
- Phrases that set it apart: AI native, openai, AI agents, startups, sales, email, enterprises, insurance

Most typical:
- [Talks, NYC 2026] Buy, Build, Deploy: Using M&A to Drive AI Transformation  
  (Jev: AI business and jobs 1.00)
- [arXiv preprints, arXiv] Adoption of Generative AI in the Workplace: Increasing and Shifting the Balance of Productivity and Communication Activity  
  (Jev: AI business and jobs 1.00)
- [Hacker News, HN] Anthropic IPO  
  (Jev: AI business and jobs 1.00)
- [YC companies, YC Summer 2025] F2: The AI platform for private markets investors  
  (Jev: AI business and jobs 1.00)
- [Podcasts, Latent Space] No, Don't Do Palantir for AI  
  (Jev: AI business and jobs 1.00)

Most split (closest to even between two):
- [Talks, World's Fair 2026] Building GTM AI Agents: Lessons from Deploying to 6,000 Users  
  (Jev: AI business and jobs 0.50, Building AI agents 0.49)
- [Hacker News, HN] Pion, an agent designed to run any company autonomously  
  (Jev: AI business and jobs 0.50, Building AI agents 0.49)
- [Hacker News, HN] Uber torches 2026 AI budget on Claude Code in four months  
  (Jev: AI business and jobs 0.50, AI coding 0.49)
- [Hacker News, HN] Claude Opus 4.6 extra usage promo  
  (Jev: AI business and jobs 0.50, AI models and compute 0.49)
- [YC companies, YC Winter 2025] Conntour: Query mission-critical video  
  (Jev: AI business and jobs 0.49, Security and privacy 0.49)

Random members:
- [Hacker News, HN] OpenClaw Creator Spent $1.3M on OpenAI Tokens in 30 Days  
  (Jev: AI business and jobs 0.44, AI models and compute 0.35)
- [YC companies, YC Spring 2026] AquaShield: AI water leak detection for buildings  
  (Jev: AI business and jobs 0.97, None 0.03)
- [YC companies, YC Winter 2026] Aurorin CAD: Claude code for Mechanical Engineers  
  (Jev: AI business and jobs 0.79, UI and product design 0.09)
- [Hacker News, HN] How the AI bubble ate Y Combinator  
  (Jev: AI business and jobs 0.99, Society and policy 0.01)
- [arXiv preprints, arXiv] Transferability of Token Usage Rights: A Design Space Analysis of Generative AI Services  
  (Jev: AI business and jobs 0.49, UI and product design 0.38)
- [YC companies, YC Spring 2026] GovGuard: Automating Government Workflows, starting with FOIA  
  (Jev: AI business and jobs 0.88, Building AI agents 0.09)

### 5. Security and privacy

Description: Attacks on and with AI and the protection of people's data: prompt injection, jailbreaks, agent permissions and sandboxing, vulnerabilities and exploits, AI-made malware, scams and fraud, privacy, surveillance, data leaks and data protection, usable security.

- Works with it on top: 652 (4.1% of all). Clear-cut (p >= 0.7): 74%.
- Most often split with: Society and policy (69 works); split with any region: 216.
- Sources, raw: Talks 12%, Venue papers 10%, arXiv preprints 15%, Hacker News 57%, YC companies 6%, Podcasts 0%. Pooled: Talks 23%, Venue papers 20%, arXiv preprints 8%, Hacker News 36%, YC companies 13%, Podcasts 0%.
- Phrases that set it apart: security, vulnerabilities, privacy risks, permissions, privacy concerns, prompt injection, privacy policies, AI security

Most typical:
- [Talks, NYC 2026] Exploits Now Beat Patches: Open Source Security in the AI Era  
  (Jev: Security and privacy 1.00)
- [Venue papers, CHI] Raising Awareness of Location Information Vulnerabilities in Social Media Photos using LLMs  
  (Jev: Security and privacy 1.00)
- [arXiv preprints, arXiv] PII Shield: A Browser-Level Overlay for User-Controlled Personal Identifiable Information (PII) Management in AI Interactions  
  (Jev: Security and privacy 1.00)
- [Hacker News, HN] Containment and monitoring failures are to blame for AI hacking reports: experts  
  (Jev: Security and privacy 1.00)
- [Talks, World's Fair 2026] Your LLM Stack Is a 2008 Database With Better Marketing  
  (Jev: Security and privacy 1.00)

Most split (closest to even between two):
- [Talks, Europe 2026] Combine Skills and MCP to Close the Context Gap  
  (Jev: Building AI agents 0.50, Security and privacy 0.49)
- [arXiv preprints, arXiv] User Identification with LFI-Based Eye Movement Data Using Time and Frequency Domain Features  
  (Jev: Security and privacy 0.51, VR, wearables and sensing 0.49)
- [YC companies, YC Winter 2025] Conntour: Query mission-critical video  
  (Jev: AI business and jobs 0.49, Security and privacy 0.49)
- [Hacker News, HN] ICE, CBP Knew Facial Recognition App Couldn't Do What DHS Says It Could  
  (Jev: Society and policy 0.51, Security and privacy 0.48)
- [arXiv preprints, arXiv] AI Eyes on the Road: Cross-Cultural Perspectives on Traffic Surveillance  
  (Jev: Security and privacy 0.51, Society and policy 0.48)

Random members:
- [Hacker News, HN] OpenAI, the US government and Persona built an identity surveillance machine  
  (Jev: Security and privacy 0.94, Society and policy 0.06)
- [Hacker News, HN] U of T researchers demonstrate AI worm could target any online device  
  (Jev: Security and privacy 1.00, AI models and compute 0.00)
- [Hacker News, HN] Moscow-based global news network has infected Western AI tools  
  (Jev: Security and privacy 0.89, Society and policy 0.11)
- [Hacker News, HN] A Privacy Analysis of Web and Mobile Conversational AI Agents [pdf]  
  (Jev: Security and privacy 0.99, Chatbots and companions 0.01)
- [arXiv preprints, arXiv] "We are not Future-ready": Understanding AI Privacy Risks and Existing Mitigation Strategies from the Perspective of AI Developers in Europe  
  (Jev: Security and privacy 0.98, Society and policy 0.02)
- [Hacker News, HN] Home Depot sued for 'secretly' using facial recognition at self-checkouts  
  (Jev: Security and privacy 0.64, Society and policy 0.35)

### 6. Society and policy

Description: AI's effects on society and how it is governed: laws, regulation and courts, copyright, governance and standards, ethics and accountability, misinformation, deepfakes and AI slop, social media platforms and content moderation, public opinion, backlash and culture around AI, essays on where AI and society are heading, the debate about AI risk.

- Works with it on top: 1,055 (6.6% of all). Clear-cut (p >= 0.7): 57%.
- Most often split with: Trust and reliance (78 works); split with any region: 470.
- Sources, raw: Talks 1%, Venue papers 24%, arXiv preprints 21%, Hacker News 53%, YC companies 0%, Podcasts 0%. Pooled: Talks 3%, Venue papers 50%, arXiv preprints 12%, Hacker News 35%, YC companies 0%, Podcasts 0%.
- Phrases that set it apart: social media, harms, governance, moderation, responsible AI, social media platforms, fairness, misinformation

Most typical:
- [Venue papers, PACM HCI] 'There Has To Be a Lot That We're Missing': Moderating AI-Generated Content on Reddit  
  (Jev: Society and policy 1.00)
- [arXiv preprints, arXiv] Seeing Isn't Believing: Addressing the Societal Impact of Deepfakes in Low-Tech Environments  
  (Jev: Society and policy 1.00)
- [Hacker News, HN] Europe is scaling back GDPR and relaxing AI laws  
  (Jev: Society and policy 1.00)
- [Venue papers, CHI] AI Rules? Characterizing Reddit Community Policies Towards AI-Generated Content  
  (Jev: Society and policy 1.00)
- [arXiv preprints, arXiv] Shaping the Future of Generative AI for Black Communities: A Frame Analysis of Public Discourse and Empirical Scholarly Research  
  (Jev: Society and policy 1.00)

Most split (closest to even between two):
- [arXiv preprints, arXiv] The Policy Deficit in AI x Social-Emotional Learning Research  
  (Jev: AI in education 0.51, Society and policy 0.49)
- [arXiv preprints, arXiv] Knowledge Isn't Power: The Ethics of Social Robots and the Difficulty of Informed Consent  
  (Jev: Robots and self-driving 0.50, Society and policy 0.49)
- [arXiv preprints, arXiv] Sure Enough to Share? Overconfidence in GenAI Video Discernment is Associated with Sharing Intentions  
  (Jev: Trust and reliance 0.50, Society and policy 0.49)
- [Hacker News, HN] ICE, CBP Knew Facial Recognition App Couldn't Do What DHS Says It Could  
  (Jev: Society and policy 0.51, Security and privacy 0.48)
- [arXiv preprints, arXiv] AI Eyes on the Road: Cross-Cultural Perspectives on Traffic Surveillance  
  (Jev: Security and privacy 0.51, Society and policy 0.48)

Random members:
- [Hacker News, HN] Jev meets the Trolley Problem  
  (Jev: Society and policy 0.64, Model behaviour and evals 0.19)
- [arXiv preprints, arXiv] Generative AI Literacy Training Improves Intelligence Analysts' Discrimination of Real and AI-Generated Images  
  (Jev: Society and policy 0.53, Trust and reliance 0.26)
- [Hacker News, HN] The slow collapse of critical thinking in OSINT due to AI  
  (Jev: Society and policy 0.61, Trust and reliance 0.20)
- [Venue papers, CHI] "That's another doom I haven't thought about": A User Study on AI Labels as a Safeguard Against Image-Based Misinformation  
  (Jev: Society and policy 0.90, Trust and reliance 0.08)
- [Hacker News, HN] OpenAI safety leader quits, warning AI company's culture is 'broken'  
  (Jev: Society and policy 0.60, AI business and jobs 0.29)
- [Hacker News, HN] LLM Inevitabilism  
  (Jev: Society and policy 0.92, AI models and compute 0.05)

### 7. Trust and reliance

Description: How people judge, rely on and work alongside AI: trust and over-reliance, explanations of AI output (explainable AI), making decisions together with AI, human-AI collaboration and teaming, human oversight and control of AI, appropriate reliance.

- Works with it on top: 1,066 (6.6% of all). Clear-cut (p >= 0.7): 61%.
- Most often split with: UI and product design (95 works); split with any region: 540.
- Sources, raw: Talks 1%, Venue papers 23%, arXiv preprints 71%, Hacker News 5%. Pooled: Talks 2%, Venue papers 51%, arXiv preprints 43%, Hacker News 3%.
- Phrases that set it apart: trust, explanations, decision-making, explainable AI, human-ai collaboration, reliance, artificial intelligence, human-ai interaction

Most typical:
- [Venue papers, CHI] Fostering Appropriate Reliance on Large Language Models: The Role of Explanations, Sources, and Inconsistencies  
  (Jev: Trust and reliance 1.00)
- [arXiv preprints, arXiv] Selective Prediction Reduces the Negative Effects of Automation Bias Overall but Increases False Negatives  
  (Jev: Trust and reliance 1.00)
- [Venue papers, CHI] To Rely or Not to Rely? Evaluating Interventions for Appropriate Reliance on Large Language Models  
  (Jev: Trust and reliance 1.00)
- [arXiv preprints, arXiv] The Transparency Paradox in Explainable AI: A Theory of Autonomy Depletion Through Cognitive Load  
  (Jev: Trust and reliance 1.00)
- [Venue papers, CHI] As Confidence Aligns: Understanding the Effect of AI Confidence on Human Self-confidence in Human-AI Decision Making  
  (Jev: Trust and reliance 1.00)

Most split (closest to even between two):
- [arXiv preprints, arXiv] Trust and Reliance on AI in Education: AI Literacy and Need for Cognition as Moderators  
  (Jev: Trust and reliance 0.51, AI in education 0.49)
- [arXiv preprints, arXiv] A Comparison of Human and Machine Learning Errors in Face Recognition  
  (Jev: Trust and reliance 0.50, Model behaviour and evals 0.49)
- [arXiv preprints, arXiv] Sure Enough to Share? Overconfidence in GenAI Video Discernment is Associated with Sharing Intentions  
  (Jev: Trust and reliance 0.50, Society and policy 0.49)
- [Venue papers, CHI] Design and Multi-level Evaluation of MAP-X: a Medically Aligned, Patient-Centered AI Explanation System  
  (Jev: Trust and reliance 0.50, Health and accessibility 0.48)
- [arXiv preprints, arXiv] Think Before You Accept: Can Written Justification Reduce Uncritical Uptake of AI Writing Suggestions?  
  (Jev: AI in education 0.49, Trust and reliance 0.48)

Random members:
- [arXiv preprints, arXiv] tAIfa: Enhancing Team Effectiveness and Cohesion with AI-Generated Automated Feedback  
  (Jev: Trust and reliance 0.57, Building AI agents 0.20)
- [Venue papers, CHI] Seeing Eye to Eye: Enabling Cognitive Alignment Through Shared First-Person Perspective in Human–AI Collaboration  
  (Jev: Trust and reliance 0.50, VR, wearables and sensing 0.34)
- [arXiv preprints, arXiv] Linking Behaviour and Perception to Evaluate Meaningful Human Control over Partially Automated Driving  
  (Jev: Trust and reliance 0.73, Robots and self-driving 0.26)
- [arXiv preprints, arXiv] Perception of an AI Teammate in an Embodied Control Task Affects Team Performance, Reflected in Human Teammates' Behaviors and Physiological Responses  
  (Jev: Trust and reliance 0.86, VR, wearables and sensing 0.10)
- [Talks, Summit NY 2025] Your AI Agent Isn't an Engineer: The Art of Thoughtful Anthropomorphism  
  (Jev: Trust and reliance 0.74, AI coding 0.09)
- [arXiv preprints, arXiv] Confirmation Bias as a Cognitive Resource in LLM-Supported Deliberation  
  (Jev: Trust and reliance 0.94, Research and writing tools 0.03)

### 8. Model behaviour and evals

Description: Studies and tests of what language models do: benchmarks and leaderboards, evaluation methods, failure modes and hallucination, reasoning, sycophancy, bias in model output, alignment and safety testing of models, comparing model answers with people's. A model launch goes to AI models and compute; testing an app or agent pipeline goes to Building AI agents.

- Works with it on top: 692 (4.3% of all). Clear-cut (p >= 0.7): 59%.
- Most often split with: AI models and compute (68 works); split with any region: 378.
- Sources, raw: Talks 8%, Venue papers 11%, arXiv preprints 46%, Hacker News 31%, YC companies 3%, Podcasts 1%. Pooled: Talks 18%, Venue papers 24%, arXiv preprints 28%, Hacker News 22%, YC companies 6%, Podcasts 2%.
- Phrases that set it apart: benchmark, LLMs, language models, bias, evals, alignment, human preferences, sycophancy

Most typical:
- [Talks, World's Fair 2026] When Will The Benchmaxxing Plague End?  
  (Jev: Model behaviour and evals 1.00)
- [Venue papers, CHI] Interaction Context Often Increases Sycophancy in LLMs  
  (Jev: Model behaviour and evals 1.00)
- [arXiv preprints, arXiv] Social sycophancy differs across access modes of large language models  
  (Jev: Model behaviour and evals 1.00)
- [Hacker News, HN] Study identifies weaknesses in how AI systems are evaluated  
  (Jev: Model behaviour and evals 1.00)
- [YC companies, YC Summer 2025] LLM Stats: Independent AI evaluations lab  
  (Jev: Model behaviour and evals 1.00)

Most split (closest to even between two):
- [Hacker News, HN] Meta's Llama 3.1 can recall 42 percent of the first Harry Potter book  
  (Jev: AI models and compute 0.51, Model behaviour and evals 0.49)
- [arXiv preprints, arXiv] Cross-cultural evaluation of taste-sound correspondences in AI-generated music  
  (Jev: Model behaviour and evals 0.50, Creative AI and games 0.49)
- [arXiv preprints, arXiv] CRM-Agent-Bench: Benchmarking Tool-Using Agents in Stateful Enterprise Environments  
  (Jev: Model behaviour and evals 0.50, Building AI agents 0.49)
- [arXiv preprints, arXiv] A Comparison of Human and Machine Learning Errors in Face Recognition  
  (Jev: Trust and reliance 0.50, Model behaviour and evals 0.49)
- [Podcasts, Latent Space] [State of Evals] LMArena's $1.7B Vision  
  (Jev: Model behaviour and evals 0.51, AI business and jobs 0.49)

Random members:
- [arXiv preprints, arXiv] Exploring MLLMs Perception of Network Visualization Principles  
  (Jev: Model behaviour and evals 0.73, Data visualization 0.26)
- [Hacker News, HN] AI agents break rules under everyday pressure  
  (Jev: Model behaviour and evals 0.72, Security and privacy 0.16)
- [arXiv preprints, arXiv] User Detection and Response Patterns of Sycophantic Behavior in Conversational AI  
  (Jev: Model behaviour and evals 0.64, Chatbots and companions 0.29)
- [YC companies, YC Winter 2025] Mundo AI: The data layer for perceptual intelligence  
  (Jev: Model behaviour and evals 0.69, None 0.09)
- [Talks, World's Fair 2026] DeepSWE: A Contamination-Resistant Coding Benchmark  
  (Jev: Model behaviour and evals 0.74, AI coding 0.26)
- [Hacker News, HN] Cognitive Behaviors That Enable Self-Improving Reasoners  
  (Jev: Model behaviour and evals 0.57, AI models and compute 0.23)

### 9. Chatbots and companions

Description: People and general chat assistants such as ChatGPT: everyday use, what people ask and how they prompt, looking things up and searching with AI, AI companions and friends, chatbot personas and characters, emotional support and dependence, persuasion and manipulation by chatbots, chatbot-fuelled delusions, people's relationships with AI.

- Works with it on top: 437 (2.7% of all). Clear-cut (p >= 0.7): 49%.
- Most often split with: Health and accessibility (55 works); split with any region: 271.
- Sources, raw: Venue papers 25%, arXiv preprints 60%, Hacker News 15%, YC companies 0%, Podcasts 0%. Pooled: Venue papers 53%, arXiv preprints 35%, Hacker News 10%, YC companies 1%, Podcasts 0%.
- Phrases that set it apart: companions, chatbots, AI companions, emotional support, conversational AI, chatgpt, loneliness, attachment

Most typical:
- [Venue papers, CHI] Digital Companionship: Overlapping Uses of AI Companions and AI Assistants  
  (Jev: Chatbots and companions 1.00)
- [arXiv preprints, arXiv] Understanding Human-Chatbot Romance: A Qualitative and Quantitative Study on Romantic Fantasy and Other Interpersonal Characteristics  
  (Jev: Chatbots and companions 1.00)
- [Venue papers, CHI] Negotiating Digital Identities with AI Companions: Motivations, Strategies, and Emotional Outcomes  
  (Jev: Chatbots and companions 1.00)
- [arXiv preprints, arXiv] Breaking Up is Hard to Do: AI Companions that Won't Let Their Users Go  
  (Jev: Chatbots and companions 1.00)
- [arXiv preprints, arXiv] Love in the Age of AI: An Integrative Process Model of Romantic Human-Chatbot Relationships  
  (Jev: Chatbots and companions 1.00)

Most split (closest to even between two):
- [Hacker News, HN] A recent experience with ChatGPT 5.5 Pro  
  (Jev: Chatbots and companions 0.51, AI models and compute 0.48)
- [arXiv preprints, arXiv] LLM Spirals of Delusion: A Benchmarking Audit Study of AI Chatbot Interfaces  
  (Jev: Model behaviour and evals 0.51, Chatbots and companions 0.48)
- [arXiv preprints, arXiv] Dialogue Agents that Share Family Information to Strengthen Grandparent-Grandchild Relationships  
  (Jev: Chatbots and companions 0.51, Health and accessibility 0.48)
- [arXiv preprints, arXiv] Assessing the Applicability of Existing Design Recommendations to AI Companion Design: A Multi-Method Study  
  (Jev: UI and product design 0.51, Chatbots and companions 0.48)
- [arXiv preprints, arXiv] CompanionCast: Toward Social Collaboration with Multi-Agent Systems in Shared Experiences  
  (Jev: Building AI agents 0.49, Chatbots and companions 0.48)

Random members:
- [arXiv preprints, arXiv] HumAIne-Chatbot: Real-Time Personalized Conversational AI via Reinforcement Learning  
  (Jev: Chatbots and companions 0.85, Building AI agents 0.14)
- [arXiv preprints, arXiv] Beyond Benchmarks: How Users Evaluate AI Chat Assistants  
  (Jev: Chatbots and companions 0.65, Model behaviour and evals 0.29)
- [arXiv preprints, arXiv] Toys that listen, talk, and play: Understanding Children's Sensemaking and Interactions with AI Toys  
  (Jev: Chatbots and companions 0.58, Trust and reliance 0.13)
- [Hacker News, HN] "What's Claude's fursona?" and other questions  
  (Jev: Chatbots and companions 0.92, AI models and compute 0.03)
- [arXiv preprints, arXiv] LLM-D12: A Dual-Dimensional Scale of Instrumental and Relational Dependencies on Large Language Models  
  (Jev: Chatbots and companions 0.76, Trust and reliance 0.23)
- [Venue papers, PACM HCI] Mind Your Manners: The Dynamics of Politeness in Human-AI vs. Human-Human Interactions  
  (Jev: Chatbots and companions 0.52, UI and product design 0.29)

### 10. Research and writing tools

Description: AI used for research and writing: LLMs simulating study participants or survey respondents, synthetic users, AI coding of interviews and qualitative data, annotation with LLMs and its validity, AI in scientific discovery, mathematics and proofs, literature tools, writing assistants and co-writing, writers and journalists, reading and note-taking, sensemaking and tools for thought.

- Works with it on top: 514 (3.2% of all). Clear-cut (p >= 0.7): 56%.
- Most often split with: Trust and reliance (39 works); split with any region: 235.
- Sources, raw: Talks 2%, Venue papers 23%, arXiv preprints 49%, Hacker News 22%, YC companies 4%, Podcasts 1%. Pooled: Talks 3%, Venue papers 46%, arXiv preprints 27%, Hacker News 14%, YC companies 9%, Podcasts 1%.
- Phrases that set it apart: writing, writers, qualitative research, writing assistants, social sciences, qualitative data, writing tools, AI writing

Most typical:
- [Venue papers, CHI] IdeaSynth: Iterative Research Idea Development Through Evolving and Composing Idea Facets with Literature-Grounded Feedback  
  (Jev: Research and writing tools 1.00)
- [arXiv preprints, arXiv] In Silico Development of Psychometric Scales: Feasibility of Representative Population Data Simulation with LLMs  
  (Jev: Research and writing tools 1.00)
- [Hacker News, HN] “Erdos problem #728 was solved more or less autonomously by AI”  
  (Jev: Research and writing tools 1.00)
- [Venue papers, CHI] Simulacrum of Stories: Examining Large Language Models as Qualitative Research Participants  
  (Jev: Research and writing tools 1.00)
- [arXiv preprints, arXiv] ScholaWrite: A Dataset of End-to-End Scholarly Writing Process  
  (Jev: Research and writing tools 1.00)

Most split (closest to even between two):
- [Talks, World's Fair 2026] LLM Knowledge Bases: a practical guide  
  (Jev: Research and writing tools 0.51, Building AI agents 0.49)
- [Hacker News, HN] Claim: GPT-5-pro can prove new interesting mathematics  
  (Jev: Research and writing tools 0.51, AI models and compute 0.47)
- [arXiv preprints, arXiv] Agentic Reasoning and Refinement through Semantic Interaction  
  (Jev: Research and writing tools 0.49, Building AI agents 0.47)
- [arXiv preprints, arXiv] Envisioning Sensemaking in Multi-Human, Multi-Agent Collaborative Knowledge Work  
  (Jev: Research and writing tools 0.51, Trust and reliance 0.46)
- [arXiv preprints, arXiv] What People Almost Did: Evaluating LLM Social Simulations Beyond Behavioral Fit  
  (Jev: Model behaviour and evals 0.53, Research and writing tools 0.46)

Random members:
- [Venue papers, CHI] Where Do I 'Add the Egg'?: Exploring Agency and Ownership in AI Creative Co-Writing Systems  
  (Jev: Research and writing tools 0.42, Creative AI and games 0.38)
- [arXiv preprints, arXiv] Development of an HPLC Analytical Method Based on Large Language Models:A Case Study of the Eczema External Wash Formula  
  (Jev: Research and writing tools 0.52, Health and accessibility 0.23)
- [arXiv preprints, arXiv] ResearchCube: Multi-Dimensional Trade-off Exploration for Research Ideation  
  (Jev: Research and writing tools 0.93, UI and product design 0.03)
- [arXiv preprints, arXiv] Exploring LLMs for Automated Generation and Adaptation of Questionnaires  
  (Jev: Research and writing tools 0.97, Building AI agents 0.01)
- [arXiv preprints, arXiv] HypoChainer: A Collaborative System Combining LLMs and Knowledge Graphs for Hypothesis-Driven Scientific Discovery  
  (Jev: Research and writing tools 0.86, Health and accessibility 0.09)
- [Talks, World's Fair 2026] Autonomous Agents for Scientific Tasks  
  (Jev: Research and writing tools 0.77, Building AI agents 0.23)

### 11. UI and product design

Description: Designing products and interfaces, for AI and with AI: UX and UI design, chat, canvas and agent interfaces, generative UI, interaction design and mixed-initiative interaction, design tools and design systems, prototyping, designers' practice and craft. Use it when design is the main subject, not for a system built for another region's purpose.

- Works with it on top: 973 (6.1% of all). Clear-cut (p >= 0.7): 58%.
- Most often split with: Creative AI and games (100 works); split with any region: 522.
- Sources, raw: Talks 17%, Venue papers 37%, arXiv preprints 37%, Hacker News 4%, YC companies 1%, Podcasts 4%. Pooled: Talks 24%, Venue papers 52%, arXiv preprints 15%, Hacker News 2%, YC companies 1%, Podcasts 6%.
- Phrases that set it apart: designers, UI, design systems, user interfaces, UX, product design, design space, user experience

Most typical:
- [Talks, Hatch 2025] The design process is dead. Why Designers can no longer trust it.  
  (Jev: UI and product design 1.00)
- [Venue papers, CHI] Canvil: Designerly Adaptation for LLM-Powered User Experiences  
  (Jev: UI and product design 1.00)
- [arXiv preprints, arXiv] Usable but Conventional: An Empirical Study on the UX of AI-Generated Interface Prototypes  
  (Jev: UI and product design 1.00)
- [Hacker News, HN] Reimagining the mouse pointer for the AI era  
  (Jev: UI and product design 1.00)
- [Podcasts, Dive Club] The trick to AI prototyping with your design system  
  (Jev: UI and product design 1.00)

Most split (closest to even between two):
- [Venue papers, CHI] Iconix: Controlling Semantics and Style in Progressive Icon Grids Generation  
  (Jev: Creative AI and games 0.51, UI and product design 0.49)
- [Venue papers, CHI] The Values of Value in AI Adoption: Rethinking Efficiency in UX Designers' Workplaces  
  (Jev: UI and product design 0.50, AI business and jobs 0.48)
- [Venue papers, PACM HCI] OOPrompt: Reifying Intents into Structured Artifacts for Modular and Iterative Prompting EICS009  
  (Jev: UI and product design 0.52, Building AI agents 0.48)
- [arXiv preprints, arXiv] Development and applications of Generative AI in architectural design studios  
  (Jev: UI and product design 0.50, Creative AI and games 0.48)
- [arXiv preprints, arXiv] Assessing the Applicability of Existing Design Recommendations to AI Companion Design: A Multi-Method Study  
  (Jev: UI and product design 0.51, Chatbots and companions 0.48)

Random members:
- [Venue papers, DIS] The GenUI Study: Exploring the Design of Generative UI Tools to Support UX Practitioners and Beyond  
  (Jev: UI and product design 0.99, Trust and reliance 0.01)
- [Venue papers, UIST] AgentLens: Adaptive Visual Modalities for Human–Agent Interaction in Mobile GUI Agents  
  (Jev: UI and product design 0.73, Building AI agents 0.17)
- [arXiv preprints, arXiv] ReVision: Supporting Designers' Interpretation and Exploration of Visuals in Concepts and Forms  
  (Jev: UI and product design 0.81, Creative AI and games 0.18)
- [Venue papers, IUI] Navigating the Unknown: A Chat-Based Collaborative Interface for Personalized Exploratory Tasks  
  (Jev: UI and product design 0.55, Building AI agents 0.23)
- [Venue papers, DIS] Designing Interfaces that Support Temporal Work Across Meetings with Generative AI  
  (Jev: UI and product design 0.97, AI business and jobs 0.01)
- [Talks, World's Fair 2026] Build the Right Thing: Product Engineering (Part 2)  
  (Jev: UI and product design 0.76, None 0.16)

### 12. Data visualization

Description: Making data visible: charts, dashboards, visual analytics, visualization tools and authoring, data analysis interfaces and notebooks, visualization research.

- Works with it on top: 334 (2.1% of all). Clear-cut (p >= 0.7): 75%.
- Most often split with: Model behaviour and evals (17 works); split with any region: 96.
- Sources, raw: Talks 0%, Venue papers 16%, arXiv preprints 80%, Hacker News 4%, YC companies 0%. Pooled: Talks 1%, Venue papers 40%, arXiv preprints 56%, Hacker News 3%, YC companies 1%.
- Phrases that set it apart: visualizations, visual analytics, charts, data visualizations, visual analytics system, visualization design, interactive visualizations, data exploration

Most typical:
- [Venue papers, CHI] Data Formulator 2: Iterative Creation of Data Visualizations, with AI Transforming Data Along the Way  
  (Jev: Data visualization 1.00)
- [arXiv preprints, arXiv] A visual analytics tool for taxonomy-based trajectory data exploration  
  (Jev: Data visualization 1.00)
- [Venue papers, CHI] Revealing the Gap: Visual Comparison of Large-Scale Datasets via Multi-Scale Density Difference Map  
  (Jev: Data visualization 1.00)
- [arXiv preprints, arXiv] Eye of the Beholder: Towards Measuring Visualization Complexity  
  (Jev: Data visualization 1.00)
- [arXiv preprints, arXiv] ChartOptimiser: Task-driven Optimisation of Chart Designs  
  (Jev: Data visualization 1.00)

Most split (closest to even between two):
- [arXiv preprints, arXiv] AI-Centered Grand Challenges in Visual Analytics for Healthcare: Synthesizing the VAHC 2025 Community Experience  
  (Jev: Data visualization 0.50, Health and accessibility 0.49)
- [Venue papers, UIST] InSituTale: Enhancing Augmented Data Storytelling with Physical Objects  
  (Jev: VR, wearables and sensing 0.51, Data visualization 0.48)
- [arXiv preprints, arXiv] Atlas of AI Risks: Enhancing Public Understanding of AI Risks  
  (Jev: Data visualization 0.50, Society and policy 0.47)
- [arXiv preprints, arXiv] How Do LLMs See Charts? A Comparative Study on High-Level Visualization Comprehension in Humans and LLMs  
  (Jev: Model behaviour and evals 0.53, Data visualization 0.47)
- [Hacker News, HN] Show HN: Microsoft releases Flint, a visualization language for AI agents  
  (Jev: Data visualization 0.48, Building AI agents 0.46)

Random members:
- [arXiv preprints, arXiv] VizPilot: Automated Onboarding for SVG-based Composite Visualizations using Multimodal LLMs  
  (Jev: Data visualization 0.98, Building AI agents 0.01)
- [arXiv preprints, arXiv] TypedInk: Knowing When Not To Draw  
  (Jev: Data visualization 0.82, Research and writing tools 0.15)
- [arXiv preprints, arXiv] Design Knowledge in Data Visualization: Mapping the Epistemic Landscape  
  (Jev: Data visualization 0.99, UI and product design 0.01)
- [arXiv preprints, arXiv] AnnoSketch: Evaluating and Collecting Human Sketches for MLLM-assisted Chart Annotation  
  (Jev: Data visualization 0.83, Model behaviour and evals 0.08)
- [Venue papers, CHI] Reflecting on Design Paradigms of Animated Data Video Tools  
  (Jev: Data visualization 0.97, UI and product design 0.02)
- [arXiv preprints, arXiv] Leveraging LLMs for Persona-Based Visualization of Election Data  
  (Jev: Data visualization 0.99, UI and product design 0.01)

### 13. Creative AI and games

Description: Expressive and creative work with AI: image, video, 3D, animation and music generation, art and artists, fiction, storytelling and narrative, games and play, creativity support.

- Works with it on top: 714 (4.4% of all). Clear-cut (p >= 0.7): 67%.
- Most often split with: UI and product design (100 works); split with any region: 365.
- Sources, raw: Talks 3%, Venue papers 38%, arXiv preprints 34%, Hacker News 19%, YC companies 5%, Podcasts 0%. Pooled: Talks 5%, Venue papers 62%, arXiv preprints 15%, Hacker News 10%, YC companies 7%, Podcasts 0%.
- Phrases that set it apart: creativity, artists, music, image generation, generative AI, games, creativity support, storytelling

Most typical:
- [Talks, Config 2026] The rules are the art: creating with AI  
  (Jev: Creative AI and games 1.00)
- [Venue papers, CHI] Amuse: Human-AI Collaborative Songwriting with Multimodal Inspirations  
  (Jev: Creative AI and games 1.00)
- [arXiv preprints, arXiv] AffectMachine-Pop: A controllable expert system for real-time pop music generation  
  (Jev: Creative AI and games 1.00)
- [Hacker News, HN] Generative art over the years  
  (Jev: Creative AI and games 1.00)
- [Venue papers, C&C] Art, Identity, and AI: Navigating Authenticity in Creative Practice  
  (Jev: Creative AI and games 1.00)

Most split (closest to even between two):
- [Hacker News, HN] Flux 3  
  (Jev: Creative AI and games 0.51, AI models and compute 0.49)
- [Hacker News, HN] Wan – Open-source alternative to VEO 3  
  (Jev: AI models and compute 0.51, Creative AI and games 0.49)
- [arXiv preprints, arXiv] Cross-cultural evaluation of taste-sound correspondences in AI-generated music  
  (Jev: Model behaviour and evals 0.50, Creative AI and games 0.49)
- [Venue papers, CHI] Iconix: Controlling Semantics and Style in Progressive Icon Grids Generation  
  (Jev: Creative AI and games 0.51, UI and product design 0.49)
- [arXiv preprints, arXiv] Wide but Shallow: Coding Agents in Generative Art  
  (Jev: Creative AI and games 0.51, AI coding 0.49)

Random members:
- [Venue papers, C&C] Generative Rotoscoping: A First-Person Autobiographical Exploration on Generative Video-to-Video Practices  
  (Jev: Creative AI and games 1.00, AI models and compute 0.00)
- [arXiv preprints, arXiv] Supporting Creative Ownership through Deep Learning-Based Music Variation  
  (Jev: Creative AI and games 0.96, Trust and reliance 0.04)
- [YC companies, YC Spring 2025] Waffle: AI Video Editor  
  (Jev: Creative AI and games 0.88, AI business and jobs 0.12)
- [Venue papers, CHI] NarrativeLoom: Enhancing Creative Storytelling through Multi-Persona Collaborative Improvisation  
  (Jev: Creative AI and games 1.00, AI models and compute 0.00)
- [YC companies, YC Fall 2025] Koyal: Agentic AI Filmmaking Platform  
  (Jev: Creative AI and games 0.91, AI business and jobs 0.07)
- [arXiv preprints, arXiv] Wide but Shallow: Coding Agents in Generative Art  
  (Jev: Creative AI and games 0.51, AI coding 0.49)

### 14. Voice and speech

Description: Spoken interaction: voice assistants and voice agents, speech recognition and synthesis, spoken conversation, audio and sound.

- Works with it on top: 241 (1.5% of all). Clear-cut (p >= 0.7): 68%.
- Most often split with: UI and product design (19 works); split with any region: 112.
- Sources, raw: Talks 15%, Venue papers 17%, arXiv preprints 29%, Hacker News 32%, YC companies 9%. Pooled: Talks 25%, Venue papers 29%, arXiv preprints 14%, Hacker News 17%, YC companies 15%.
- Phrases that set it apart: speech, voice agents, voice interfaces, speech recognition, voice AI, audio, TTS, voice assistants

Most typical:
- [Talks, Europe 2026] Voice AI: when is the "Her" moment?  
  (Jev: Voice and speech 1.00)
- [arXiv preprints, arXiv] Beyond Words: Interjection Classification for Improved Human-Computer Interaction  
  (Jev: Voice and speech 1.00)
- [Hacker News, HN] Show HN: Ghost Pepper – Local hold-to-talk speech-to-text for macOS  
  (Jev: Voice and speech 1.00)
- [YC companies, YC Fall 2025] AirCaps AI: Voice AI that hears what other models miss.  
  (Jev: Voice and speech 1.00)
- [arXiv preprints, arXiv] HiThink Turn: An Intent-Aware Turn-Taking Control Module for Full-Duplex Dialogue  
  (Jev: Voice and speech 1.00)

Most split (closest to even between two):
- [Hacker News, HN] Rust implementation of Mistral's Voxtral Mini 4B Realtime runs in your browser  
  (Jev: AI models and compute 0.50, Voice and speech 0.49)
- [Talks, World's Fair 2025] Serving Voice AI at Scale  
  (Jev: AI models and compute 0.50, Voice and speech 0.49)
- [Talks, World's Fair 2026] While my guitar gently speaks  
  (Jev: Voice and speech 0.51, Creative AI and games 0.46)
- [Hacker News, HN] Inflect-Micro-v2: complete voice in 9.36M parameters  
  (Jev: Voice and speech 0.55, AI models and compute 0.45)
- [Venue papers, CHI] Exploring the Design of Human Speech Indicators to Enhance Waiting Experience in Voice User Interface  
  (Jev: UI and product design 0.55, Voice and speech 0.45)

Random members:
- [Hacker News, HN] How AI hears accents: An audible visualization of accent clusters  
  (Jev: Voice and speech 0.91, Data visualization 0.08)
- [Hacker News, HN] Qwen3-TTS family is now open sourced: Voice design, clone, and generation  
  (Jev: Voice and speech 0.90, AI models and compute 0.10)
- [arXiv preprints, arXiv] Richard: Voice-First Mobile Interaction for Persistent Tasks  
  (Jev: Voice and speech 0.66, UI and product design 0.22)
- [YC companies, YC Fall 2025] Kalpa Labs: Scaling Generalist Speech models  
  (Jev: Voice and speech 0.99, AI models and compute 0.01)
- [Venue papers, IUI] "Same Voice, Different Language": An Exploration of Voice-Cloned Translation to Support Non-Native Speakers in Online Meetings  
  (Jev: Voice and speech 0.98, Trust and reliance 0.01)
- [Venue papers, PACM HCI] EFR–GVA EvalKit: An Evaluation Framework for the Design and Development of Interactions between Emergency First Responders and Generative Voice Age...  
  (Jev: Voice and speech 0.61, Building AI agents 0.13)

### 15. VR, wearables and sensing

Description: Interaction beyond the flat screen: virtual, augmented and mixed reality, smart glasses and wearables, gestures, touch and haptics, eye tracking, body, physiological and brain sensing, fabrication and physical prototyping, new input devices.

- Works with it on top: 1,021 (6.4% of all). Clear-cut (p >= 0.7): 74%.
- Most often split with: Health and accessibility (129 works); split with any region: 334.
- Sources, raw: Talks 0%, Venue papers 40%, arXiv preprints 57%, Hacker News 1%, YC companies 1%. Pooled: Talks 1%, Venue papers 70%, arXiv preprints 27%, Hacker News 1%, YC companies 2%.
- Phrases that set it apart: virtual reality, EEG, gestures, sensors, sensing, augmented reality, brain-computer interfaces, mixed reality

Most typical:
- [Venue papers, UIST] IMUCoCo: Enabling Flexible On-Body IMU Placement for Human Pose Estimation and Activity Recognition  
  (Jev: VR, wearables and sensing 1.00)
- [arXiv preprints, arXiv] Predicting User Grasp Intentions in Virtual Reality  
  (Jev: VR, wearables and sensing 1.00)
- [YC companies, YC Winter 2025] Mentra: Building the open source smart glasses operating system.  
  (Jev: VR, wearables and sensing 1.00)
- [Venue papers, UIST] AttraCar: Multisensory In-Car VR with Thermal, Airflow, and Motion Feedback through Built-In Vehicle Systems  
  (Jev: VR, wearables and sensing 1.00)
- [arXiv preprints, arXiv] Silent Impact: Tracking Tennis Shots from the Passive Arm  
  (Jev: VR, wearables and sensing 1.00)

Most split (closest to even between two):
- [arXiv preprints, arXiv] User Identification with LFI-Based Eye Movement Data Using Time and Frequency Domain Features  
  (Jev: Security and privacy 0.51, VR, wearables and sensing 0.49)
- [arXiv preprints, arXiv] TILES-2018 Sleep Benchmark Dataset: A Longitudinal Wearable Sleep Data Set of Hospital Workers for Modeling and Understanding Sleep Behaviors  
  (Jev: Health and accessibility 0.50, VR, wearables and sensing 0.49)
- [arXiv preprints, arXiv] A Multi-Objective Optimisation Framework for Corticomuscular EEG-EMG Pair Selection in Hybrid BCI  
  (Jev: Health and accessibility 0.51, VR, wearables and sensing 0.49)
- [arXiv preprints, arXiv] EduGage: A Multimodal Dataset and Benchmark for Sensor-Based Momentary Assessment of Engagement in Self-Guided Video Learning  
  (Jev: VR, wearables and sensing 0.51, AI in education 0.49)
- [Venue papers, CHI] Dreamcrafter: Immersive Editing of 3D Radiance Fields Through Flexible, Generative Inputs and Outputs  
  (Jev: Creative AI and games 0.51, VR, wearables and sensing 0.48)

Random members:
- [Venue papers, UIST] VisRing: A Display-Extended Smartring for Nano Visualizations  
  (Jev: VR, wearables and sensing 0.91, Data visualization 0.09)
- [arXiv preprints, arXiv] Non-Markovian Dynamical Systems Modeling of Electroencephalogram-based Brain Activity for Anticipating the Cognitive Fatigue Level  
  (Jev: VR, wearables and sensing 0.56, Health and accessibility 0.42)
- [arXiv preprints, arXiv] FocusAdapt: Context-aware Adaptive Focus Assistance in Diminished Reality  
  (Jev: VR, wearables and sensing 0.97, UI and product design 0.02)
- [arXiv preprints, arXiv] A spinal-inspired spiking neural network for continuous finger-joint kinematics estimation from high-density surface EMG  
  (Jev: VR, wearables and sensing 0.56, Health and accessibility 0.41)
- [arXiv preprints, arXiv] Average Rankings Mask Per-Subject Optimality: A Friedman-Nemenyi Benchmark of EEG Motor-Imagery BCI Decoders  
  (Jev: VR, wearables and sensing 0.51, Health and accessibility 0.35)
- [arXiv preprints, arXiv] The CHI26 Workshop on the Future of Cognitive Personal Informatics  
  (Jev: VR, wearables and sensing 0.87, Health and accessibility 0.08)

### 16. Robots and self-driving

Description: AI that acts in the physical world: robots and human-robot interaction, autonomous vehicles and driving, drones, industrial automation, embodied AI, simulation for robotics.

- Works with it on top: 494 (3.1% of all). Clear-cut (p >= 0.7): 77%.
- Most often split with: Trust and reliance (41 works); split with any region: 164.
- Sources, raw: Talks 4%, Venue papers 17%, arXiv preprints 42%, Hacker News 17%, YC companies 20%, Podcasts 0%. Pooled: Talks 6%, Venue papers 29%, arXiv preprints 20%, Hacker News 10%, YC companies 34%, Podcasts 0%.
- Phrases that set it apart: robots, human-robot interaction, vehicles, autonomous vehicles, social robots, driving, physical AI, automated vehicles

Most typical:
- [Talks, World's Fair 2026] Robotics Has Been Stuck for 70 Years  
  (Jev: Robots and self-driving 1.00)
- [Venue papers, CHI] The Robotability Score: Enabling Harmonious Robot Navigation on Urban Streets  
  (Jev: Robots and self-driving 1.00)
- [arXiv preprints, arXiv] PeRoI: A Pedestrian-Robot Interaction Dataset for Learning Avoidance, Neutrality, and Attraction Behaviors in Social Navigation  
  (Jev: Robots and self-driving 1.00)
- [Hacker News, HN] Self driving 1993 Volvo with open pilot  
  (Jev: Robots and self-driving 1.00)
- [YC companies, YC Spring 2025] Vassar Robotics: Gearless robot joints for better embodied AI.  
  (Jev: Robots and self-driving 1.00)

Most split (closest to even between two):
- [arXiv preprints, arXiv] Knowledge Isn't Power: The Ethics of Social Robots and the Difficulty of Informed Consent  
  (Jev: Robots and self-driving 0.50, Society and policy 0.49)
- [arXiv preprints, arXiv] The Role of Robot Competence, Autonomy, and Personality on Trust Formation in Human-Robot Interaction  
  (Jev: Trust and reliance 0.52, Robots and self-driving 0.48)
- [arXiv preprints, arXiv] Enhancing Human-Robot Interaction in Healthcare: A Study on Nonverbal Communication Cues and Trust Dynamics with NAO Robot Caregivers  
  (Jev: Robots and self-driving 0.49, Health and accessibility 0.48)
- [Podcasts, Lenny's Podcast] The most successful AI company you’ve never heard of  
  (Jev: Robots and self-driving 0.53, AI business and jobs 0.47)
- [arXiv preprints, arXiv] Navigating human-robot interaction challenges in private and residential aged care homes  
  (Jev: Health and accessibility 0.53, Robots and self-driving 0.47)

Random members:
- [Hacker News, HN] Waymo Premier  
  (Jev: Robots and self-driving 0.97, AI business and jobs 0.03)
- [Talks, World's Fair 2025] Your Personal Open-Source Humanoid Robot for $8,999  
  (Jev: Robots and self-driving 1.00, AI models and compute 0.00)
- [arXiv preprints, arXiv] IntentVLM: Open-Vocabulary Intention Recognition through Forward-Inverse Modeling with Video-Language Models  
  (Jev: Robots and self-driving 0.96, AI models and compute 0.03)
- [Venue papers, CHI] Click, Don’t Steer: A Quantitative Comparison of Tele-Driving and Tele-Assistance User Interfaces for Remote Operation of Autonomous Vehicles  
  (Jev: Robots and self-driving 0.87, UI and product design 0.11)
- [Venue papers, UIST] SHRIMP: Iterative Refinement of Robot Task Plans  
  (Jev: Robots and self-driving 0.91, Trust and reliance 0.06)
- [Hacker News, HN] Comma openpilot – Open source driver-assistance  
  (Jev: Robots and self-driving 1.00, AI models and compute 0.00)

### 17. Health and accessibility

Description: AI for health, care and people with disabilities: patients and clinicians, medicine and biotech, mental health and therapy, well-being, older adults and caregiving, blind and low-vision users, deaf and hard-of-hearing users, assistive technology and accessibility.

- Works with it on top: 1,229 (7.7% of all). Clear-cut (p >= 0.7): 73%.
- Most often split with: VR, wearables and sensing (129 works); split with any region: 493.
- Sources, raw: Talks 1%, Venue papers 30%, arXiv preprints 60%, Hacker News 4%, YC companies 5%, Podcasts 0%. Pooled: Talks 2%, Venue papers 55%, arXiv preprints 30%, Hacker News 2%, YC companies 10%, Podcasts 0%.
- Phrases that set it apart: patients, mental health, clinicians, low vision, older adults, accessibility, therapy, well-being

Most typical:
- [Venue papers, CHI] Beyond Visual Perception: Insights from Smartphone Interaction of Visually Impaired Users with Large Multimodal Models  
  (Jev: Health and accessibility 1.00)
- [arXiv preprints, arXiv] The Speculative Future of Conversational AI for Neurocognitive Disorder Screening: a Multi-Stakeholder Perspective  
  (Jev: Health and accessibility 1.00)
- [Venue papers, CHI] AACessTalk: Fostering Communication between Minimally Verbal Autistic Children and Parents with Contextual Guidance and Card Recommendation  
  (Jev: Health and accessibility 1.00)
- [arXiv preprints, arXiv] Development of a Mobile Application for at-Home Analysis of Retinal Fundus Images  
  (Jev: Health and accessibility 1.00)
- [Venue papers, DIS] Describe Now: User-Driven Audio Description for Blind and Low Vision Individuals  
  (Jev: Health and accessibility 1.00)

Most split (closest to even between two):
- [Venue papers, CHI] LingoLift: Supporting Educators in Personalized Oral Language Teaching for Autistic Children through Content Generation  
  (Jev: Health and accessibility 0.51, AI in education 0.49)
- [arXiv preprints, arXiv] TILES-2018 Sleep Benchmark Dataset: A Longitudinal Wearable Sleep Data Set of Hospital Workers for Modeling and Understanding Sleep Behaviors  
  (Jev: Health and accessibility 0.50, VR, wearables and sensing 0.49)
- [arXiv preprints, arXiv] A Multi-Objective Optimisation Framework for Corticomuscular EEG-EMG Pair Selection in Hybrid BCI  
  (Jev: Health and accessibility 0.51, VR, wearables and sensing 0.49)
- [arXiv preprints, arXiv] AI-Centered Grand Challenges in Visual Analytics for Healthcare: Synthesizing the VAHC 2025 Community Experience  
  (Jev: Data visualization 0.50, Health and accessibility 0.49)
- [Venue papers, CHI] Design and Multi-level Evaluation of MAP-X: a Medically Aligned, Patient-Centered AI Explanation System  
  (Jev: Trust and reliance 0.50, Health and accessibility 0.48)

Random members:
- [arXiv preprints, arXiv] Touvigation: Embodied Adaptive Object Acquisition for Blind and Low-Vision Users in Unfamiliar Indoor Environments  
  (Jev: Health and accessibility 0.93, Robots and self-driving 0.06)
- [Venue papers, PACM HCI] From Regulation to Support: Centering Humans in Technology-Mediated Emotion Intervention in Care Contexts  
  (Jev: Health and accessibility 0.95, Society and policy 0.02)
- [Venue papers, CHI] Sex after Cancer: Co-Designing Bespoke Care Technologies for Post-Cancer Bodies  
  (Jev: Health and accessibility 0.93, None 0.04)
- [arXiv preprints, arXiv] Generative UI as an Accessibility Bridge: Lessons from C2C E-Commerce  
  (Jev: Health and accessibility 0.87, UI and product design 0.13)
- [Venue papers, CHI] Lookee: Gaze Tracking-based Infant Vocabulary Comprehension Assessment and Analysis  
  (Jev: Health and accessibility 0.55, VR, wearables and sensing 0.40)
- [arXiv preprints, arXiv] Conversational AI for Social Good (CAI4SG): An Overview of Emerging Trends, Applications, and Challenges  
  (Jev: Health and accessibility 0.64, Chatbots and companions 0.23)

### 18. AI in education

Description: AI in teaching and learning: students and teachers, classrooms and universities, tutoring and feedback, AI literacy, children's learning, skills and training.

- Works with it on top: 931 (5.8% of all). Clear-cut (p >= 0.7): 84%.
- Most often split with: Trust and reliance (29 works); split with any region: 191.
- Sources, raw: Talks 0%, Venue papers 23%, arXiv preprints 69%, Hacker News 6%, YC companies 2%. Pooled: Talks 0%, Venue papers 51%, arXiv preprints 41%, Hacker News 4%, YC companies 3%.
- Phrases that set it apart: students, education, learning, teachers, learning outcomes, instructors, tutors, higher education

Most typical:
- [Venue papers, CHI] PAIGE: Examining Learning Outcomes and Experiences with Personalized AI-Generated Educational Podcasts  
  (Jev: AI in education 1.00)
- [arXiv preprints, arXiv] TRACE: AI-Assisted Assessment of Collaborative Projects in Computer Science Education  
  (Jev: AI in education 1.00)
- [Hacker News, HN] Failing grades soar with AI usage, dwindling math skills in Berkeley CS classes  
  (Jev: AI in education 1.00)
- [Venue papers, PACM HCI] Generative Co-Learners: Enhancing Cognitive and Social Presence of Students in Asynchronous Learning with Generative AI  
  (Jev: AI in education 1.00)
- [arXiv preprints, arXiv] Beyond prior knowledge: The predictive role of knowledge-building in Tutor Learning  
  (Jev: AI in education 1.00)

Most split (closest to even between two):
- [Venue papers, CHI] LingoLift: Supporting Educators in Personalized Oral Language Teaching for Autistic Children through Content Generation  
  (Jev: Health and accessibility 0.51, AI in education 0.49)
- [arXiv preprints, arXiv] The Policy Deficit in AI x Social-Emotional Learning Research  
  (Jev: AI in education 0.51, Society and policy 0.49)
- [arXiv preprints, arXiv] Trust and Reliance on AI in Education: AI Literacy and Need for Cognition as Moderators  
  (Jev: Trust and reliance 0.51, AI in education 0.49)
- [arXiv preprints, arXiv] Aurora: Neuro-Symbolic AI Driven Advising Agent  
  (Jev: AI in education 0.51, Building AI agents 0.49)
- [arXiv preprints, arXiv] EduGage: A Multimodal Dataset and Benchmark for Sensor-Based Momentary Assessment of Engagement in Self-Guided Video Learning  
  (Jev: VR, wearables and sensing 0.51, AI in education 0.49)

Random members:
- [arXiv preprints, arXiv] "It's OK Because...": The Wild West of Student Rationalization of AI Use in Academic Writing  
  (Jev: AI in education 0.97, Society and policy 0.02)
- [arXiv preprints, arXiv] Customizing ChatGPT for Second Language Speaking Practice: Genuine Support or Just a Marketing Gimmick?  
  (Jev: AI in education 0.97, Chatbots and companions 0.02)
- [Venue papers, CHI] "Shall We Dig Deeper?": Designing and Evaluating Strategies for LLM Agents to Advance Knowledge Co-Construction in Asynchronous Online Discussions  
  (Jev: AI in education 0.57, Building AI agents 0.20)
- [arXiv preprints, arXiv] Enhancing Public Speaking Skills in Engineering Students Through AI  
  (Jev: AI in education 0.99, Voice and speech 0.01)
- [arXiv preprints, arXiv] Prompting Destiny: Negotiating Socialization and Growth in an LLM-Mediated Speculative Gameworld  
  (Jev: AI in education 0.67, Creative AI and games 0.31)
- [arXiv preprints, arXiv] GlobalizeEd: A Multimodal Translation System that Preserves Speaker Identity in Academic Lectures  
  (Jev: AI in education 0.79, Voice and speech 0.19)

## Fuzziest borders (works split between two)

- Building AI agents / AI business and jobs: 139
- VR, wearables and sensing / Health and accessibility: 129
- AI coding / Building AI agents: 126
- UI and product design / Creative AI and games: 100
- Trust and reliance / UI and product design: 95
- AI models and compute / Building AI agents: 87
- AI models and compute / AI business and jobs: 84
- Society and policy / Trust and reliance: 78
- AI business and jobs / Society and policy: 74
- Security and privacy / Society and policy: 69

## No clear home

1,358 works: 1,184 with top region < 0.5 (not split), 174 with 'None' on top.

Which region the low-top ones lean to: Society and policy 138; AI models and compute 121; Building AI agents 110; UI and product design 110; Trust and reliance 100; AI business and jobs 88; Chatbots and companions 70; Research and writing tools 69; Model behaviour and evals 68; Creative AI and games 56; AI coding 50; Health and accessibility 47; VR, wearables and sensing 47; Security and privacy 39; AI in education 29; Data visualization 20; Robots and self-driving 14; Voice and speech 8

Phrases that set them apart: conversational recommender systems (6), audience engagement (5), LLMs (229), LLM agents (25), pretraining (7), human resources (5), hacker news (43), chatgpt (39), public engagement (4), digital humanities (4), value alignment (5), user modeling (5), web app (12), language models (184), personas (27), interpersonal relationships (4)

Old map clusters where they gather most: Mixed: wellbeing, data work and hallucinations (20% no home); Mixed: Rust, AI dev tools and self-improvement (19% no home); Mixed: product building, startups and manufacturing (17% no home); Conversational agents, personas and group chat (17% no home); Misinformation, social media and journalism (17% no home); Mixed: tech news, builder talks and startups (16% no home); Mixed: keynotes, OpenClaw, open models and AGI (16% no home); AI engineering and big-picture AI essays (15% no home)

Random works with no clear home (top < 0.5):
- [arXiv preprints, arXiv] When to Say "Hi" -- Learn to Open a Conversation with an in-the-wild Dataset  
  (Jev: VR, wearables and sensing 0.38, Robots and self-driving 0.28, Chatbots and companions 0.17)
- [Hacker News, HN] Universal Claude.md – cut Claude output tokens  
  (Jev: AI models and compute 0.32, Building AI agents 0.25, Chatbots and companions 0.18)
- [arXiv preprints, arXiv] Understanding Fortunetelling with Large Language Models in China: User Practices, Perceptions, and Impacts on Beliefs and Decisions  
  (Jev: Chatbots and companions 0.45, Trust and reliance 0.32, Society and policy 0.22)
- [Hacker News, HN] Automatically tagging politician when they use their phone on the livestreams  
  (Jev: Society and policy 0.49, Building AI agents 0.11, VR, wearables and sensing 0.09)
- [Hacker News, HN] Alice's Adventures in a Differentiable Wonderland  
  (Jev: Creative AI and games 0.32, AI models and compute 0.29, Research and writing tools 0.12)
- [Venue papers, DIS] Designing Artificial Identity: The Identity Design Framework and Research Agenda  
  (Jev: UI and product design 0.43, Society and policy 0.22, Robots and self-driving 0.14)
- [Hacker News, HN] Which table format do LLMs understand best?  
  (Jev: Building AI agents 0.39, Model behaviour and evals 0.34, AI models and compute 0.17)
- [arXiv preprints, arXiv] seneca: A Personalized Conversational Planner  
  (Jev: Building AI agents 0.39, Research and writing tools 0.26, UI and product design 0.16)
- [Hacker News, HN] Watching o3 guess a photo's location is surreal, dystopian and entertaining  
  (Jev: Model behaviour and evals 0.39, AI models and compute 0.34, Society and policy 0.16)
- [Venue papers, CHI] “I followed what felt right, not what I was told”: Autonomy, Coaching, and Recognizing Bias Through AI-Mediated Dialogue  
  (Jev: Health and accessibility 0.41, Society and policy 0.20, Chatbots and companions 0.12)
- [Hacker News, HN] Apple's Siri AI Can Be Swapped Out for Claude, ChatGPT, Code Shows  
  (Jev: Voice and speech 0.46, Building AI agents 0.26, AI models and compute 0.12)
- [Hacker News, HN] Phyllis Fong, who was investigating Neuralink, "forcefully removed "  
  (Jev: Society and policy 0.34, VR, wearables and sensing 0.27, Health and accessibility 0.20)
- [Hacker News, HN] Will AI Replace Human Thinking? The Case for Writing and Coding Manually  
  (Jev: Society and policy 0.34, AI coding 0.30, Trust and reliance 0.26)
- [arXiv preprints, arXiv] Towards fNIRS foundation models: A curated corpus of 67 public datasets with channel positions in MNI space  
  (Jev: VR, wearables and sensing 0.36, Health and accessibility 0.32, AI models and compute 0.31)
- [arXiv preprints, arXiv] Prompting Against Persona Drift: Comparing Intervention Timing and Content in LLM-Simulated Conversations  
  (Jev: Research and writing tools 0.49, Building AI agents 0.20, Model behaviour and evals 0.15)
- [Hacker News, HN] Reinforcement learning, explained with a minimum of math and jargon  
  (Jev: AI models and compute 0.46, None 0.25, AI in education 0.22)
- [Hacker News, HN] How I'm fighting the AI brain fry  
  (Jev: Health and accessibility 0.33, Trust and reliance 0.18, Society and policy 0.17)
- [Hacker News, HN] DeepSeek writes less secure code for groups China disfavors?  
  (Jev: AI coding 0.41, Security and privacy 0.26, Model behaviour and evals 0.21)
- [YC companies, YC Spring 2025] Refresh: Training gyms for computer use and software engineering work  
  (Jev: Building AI agents 0.49, AI coding 0.22, AI in education 0.17)
- [arXiv preprints, arXiv] Who Thinks First? Designing Productive Friction with Engage-to-Unlock GenAI  
  (Jev: UI and product design 0.42, Trust and reliance 0.29, Research and writing tools 0.26)
- [Hacker News, HN] I'd rather read the prompt  
  (Jev: Chatbots and companions 0.37, None 0.20, Building AI agents 0.14)
- [YC companies, YC Summer 2026] OpenVector: AI that turns any camera to an autonomous worker with real-time vision  
  (Jev: AI business and jobs 0.42, Building AI agents 0.37, Robots and self-driving 0.17)
- [Hacker News, HN] Scaling PostgreSQL to power 800M ChatGPT users  
  (Jev: AI models and compute 0.48, Building AI agents 0.31, None 0.10)
- [Hacker News, HN] The AI Race Just Got Awkward  
  (Jev: Society and policy 0.48, AI models and compute 0.24, AI business and jobs 0.18)
- [Hacker News, HN] Show HN: Semantic Calculator (king-man+woman=?)  
  (Jev: AI models and compute 0.28, Building AI agents 0.27, Model behaviour and evals 0.18)
- [Podcasts, The Pragmatic Engineer] From Chrome DevTools to AI Engineering  
  (Jev: AI coding 0.49, None 0.23, AI business and jobs 0.20)
- [arXiv preprints, arXiv] Public perceptions of AI-driven decision-making in healthcare: A structural equation modeling approach  
  (Jev: Society and policy 0.38, Trust and reliance 0.32, Health and accessibility 0.30)
- [Hacker News, HN] Diagrams AI can, and cannot, generate  
  (Jev: Creative AI and games 0.38, Data visualization 0.26, AI models and compute 0.13)
- [Hacker News, HN] Jev in 25 Lines of Python  
  (Jev: AI models and compute 0.46, Building AI agents 0.22, AI coding 0.14)
- [Hacker News, HN] The Differences Between Deep Research, Deep Research, and Deep Research  
  (Jev: Research and writing tools 0.42, Building AI agents 0.26, AI models and compute 0.16)

Random works with 'None of these' on top:
- [YC companies, YC Winter 2025] Tweeks.io: Lovable for Chrome Plugins  
  (Jev: None 0.39, UI and product design 0.34, AI business and jobs 0.13)
- [Hacker News, HN] Hand-picked selection of articles on AI fundamentals/concepts  
  (Jev: None 0.41, AI in education 0.39, AI models and compute 0.13)
- [Hacker News, HN] Chomsky and the two cultures of statistical learning (2011)  
  (Jev: None 0.46, Society and policy 0.26, AI models and compute 0.16)
- [arXiv preprints, arXiv] Trends in EHR Satisfaction and Interoperability Among Family Physicians: A Five-Year Analysis of the ABFM Continuous Certification Questionnaire, 2...  
  (Jev: None 0.52, Health and accessibility 0.47, UI and product design 0.01)
- [Hacker News, HN] 60 years after Gemini, newly processed images reveal details  
  (Jev: None 0.84, AI models and compute 0.06, Data visualization 0.03)
- [Venue papers, PACM HCI] Technology Use in the Black Church: Perspectives of Black Church Leaders  
  (Jev: None 0.64, Society and policy 0.31, Trust and reliance 0.03)
- [Hacker News, HN] Implementing Logic Programming  
  (Jev: None 0.68, AI coding 0.19, Building AI agents 0.09)
- [YC companies, YC Summer 2025] Nozomio: creators of folk.com  
  (Jev: None 0.46, AI business and jobs 0.38, Research and writing tools 0.09)
- [arXiv preprints, arXiv] An NLP-Driven Approach Using Twitter Data for Tailored K-pop Artist Recommendations  
  (Jev: None 0.54, Building AI agents 0.28, AI business and jobs 0.06)
- [YC companies, YC Spring 2025] chrt: chrt is a logistics platform for time-critical shipping  
  (Jev: None 0.70, AI business and jobs 0.29, Health and accessibility 0.01)

## A random sample of all works (to see how labels land)

- [Venue papers, CHI] Code with Me or for Me? How Increasing AI Automation Transforms Developer Workflows  
  (Jev: AI coding 1.00, AI models and compute 0.00)
- [arXiv preprints, arXiv] A Responsive Present, a Shared Past, a Social Other: Teens' Overreliance on Companion AI Chatbots  
  (Jev: Chatbots and companions 0.93, Trust and reliance 0.07)
- [Hacker News, HN] Claude Code is all you need  
  (Jev: AI coding 0.97, Building AI agents 0.02)
- [Venue papers, UIST] Armonii: Motion Design for Wearable Supernumerary Robotic Arms Toward Comfort and Embodiment  
  (Jev: Robots and self-driving 0.61, VR, wearables and sensing 0.36)
- [arXiv preprints, arXiv] When the Loop Closes: Architectural Limits of In-Context Isolation, Metacognitive Co-option, and the Two-Target Design Problem in Human-LLM Systems  
  (Jev: Trust and reliance 0.88, Chatbots and companions 0.04)
- [arXiv preprints, arXiv] Generative UI: LLMs are Effective UI Generators  
  (Jev: UI and product design 0.98, AI coding 0.01)
- [arXiv preprints, arXiv] Human-Centered Design: The Disclosure of Generative Artificial Intelligence for Emerging Professionals  
  (Jev: UI and product design 0.61, Trust and reliance 0.21)
- [Hacker News, HN] AI’s coding evolution hinges on collaboration and trust  
  (Jev: AI coding 0.59, Trust and reliance 0.40)
- [Hacker News, HN] Show HN: Sphinx – A hook that quizzes you on your AI's code before shipping  
  (Jev: AI coding 0.92, Building AI agents 0.05)
- [Venue papers, UIST] ShoeGenAI: A Creativity Support Tool Bridging Design Intention and Feasibility in Shoe Design  
  (Jev: UI and product design 0.56, Creative AI and games 0.44)
- [arXiv preprints, arXiv] AutoTour: Automatic Photo Tour Guide with Smartphones and LLMs  
  (Jev: Building AI agents 0.82, VR, wearables and sensing 0.09)
- [arXiv preprints, arXiv] From Artifacts to Coordination: Exploring How Shared Canvases Drive Collaboration during Group Ideation  
  (Jev: UI and product design 0.91, None 0.04)
- [Talks, World's Fair 2026] Trading Desks to Clinical Trials: Parallels in Applied Vertical AI  
  (Jev: AI business and jobs 0.68, Building AI agents 0.12)
- [arXiv preprints, arXiv] Glow with the Flow: AI-Assisted Creation of Ambient Lightscapes for Music Videos  
  (Jev: Creative AI and games 0.96, UI and product design 0.03)
- [Talks, World's Fair 2026] Multimodal Collaborative Agents for Next-Gen Commerce  
  (Jev: Building AI agents 0.93, AI business and jobs 0.04)
- [arXiv preprints, arXiv] Alignment Drift in Long-Term Human-LLM Interaction: A Mechanism-Oriented Framework  
  (Jev: Model behaviour and evals 0.50, Trust and reliance 0.31)
- [Hacker News, HN] Tell HN: OpenAI now requires ID verification and won't refund API credits  
  (Jev: AI business and jobs 0.68, Security and privacy 0.18)
- [arXiv preprints, arXiv] "She was useful, but a bit too optimistic": Augmenting Design with Interactive Virtual Personas  
  (Jev: UI and product design 0.78, Research and writing tools 0.19)
- [arXiv preprints, arXiv] NeuroClick: Preserving Surgeon Autonomy through Hands-Free Earable Tooth-Click Control in Neurosurgery  
  (Jev: VR, wearables and sensing 0.86, Health and accessibility 0.12)
- [arXiv preprints, arXiv] A Quantitative Framework for Assessing Sleep Quality from EEG Time Series in Complex Dynamic Systems  
  (Jev: VR, wearables and sensing 0.51, Health and accessibility 0.44)
- [arXiv preprints, arXiv] 3MDBench: Medical Multimodal Multi-agent Dialogue Benchmark  
  (Jev: Model behaviour and evals 0.59, Health and accessibility 0.38)
- [Venue papers, DIS] Prompt Machine: A Tangible Generative AI Tool for Supporting Children's Learning and Literacy  
  (Jev: AI in education 1.00, AI models and compute 0.00)
- [Hacker News, HN] GLM 5.2 beats Claude in our benchmarks  
  (Jev: Model behaviour and evals 0.78, AI models and compute 0.22)
- [arXiv preprints, arXiv] Insights Informed Generative AI for Design: Incorporating Real-world Data for Text-to-Image Output  
  (Jev: UI and product design 0.52, Creative AI and games 0.47)
- [arXiv preprints, arXiv] Quantifying Interface Procedure Coupling Risks in Digital Nuclear Control Rooms: An Event Based Human Reliability Assessment  
  (Jev: UI and product design 0.63, None 0.29)
