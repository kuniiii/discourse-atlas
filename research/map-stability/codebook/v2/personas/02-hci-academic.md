Persona: HCI associate professor, former CHI associate chair, yearly UIST and CSCW reviewer.
Read: packet.md (v1 codebook)

# The map sorts HCI by topic and gadget, not by community

The four industry regions are shaped like engineering work: models, coding, agent engineering, business. HCI gets sorted by application area (health, education, art) and by device (voice, headsets, robots). That is how an outsider sees HCI. CHI's own subcommittees are organised differently. At least four of them have no region here: interaction beyond the individual (CSCW), privacy and security, accessibility as its own area, and interaction techniques.

## 1. Verdicts, region by region

| # | Region | Verdict |
|---|---|---|
| 1 | Models, labs and compute | Keep. |
| 2 | Software development with AI | Rename: "Programming with AI". Say in the description that end-user and novice programmers count. Right now ReUseIt (end-user web automation, IUI) lands in agent engineering. |
| 3 | Building agents and LLM apps | Keep. It is a talks-and-YC region (56% talks, 17% YC pooled). Fine. |
| 4 | AI in business and industry | Keep. 68% YC pooled, so it is really "AI startups". Say so. |
| 5 | Society, policy and safety | Split into "Policy and governance", "AI safety and risk", and "Privacy and security". Move social media and moderation into a new collaboration region. |
| 6 | Trust, explanation and decisions | Rename: "Human-AI decision making". Move fairness to policy. |
| 7 | How people use and probe LLMs | Split. See section 4. |
| 8 | Design and visualization | Split: "Design practice and tools" and "Data visualization". VIS is a separate conference and a separate community. |
| 9 | Creative media and play | Keep, or rename "Creativity, art and games". |
| 10 | Voice, speech and emotion | Split. Keep "Voice and speech". Move emotion to a new companions region. |
| 11 | Immersive, wearable and sensing interfaces | Split: "XR and wearables" and "Input, sensing and fabrication". |
| 12 | Robots, vehicles and physical AI | Keep. Rename to "Robots and vehicles"; "physical AI" is a pitch-deck word. |
| 13 | Health, care and accessibility | Split: "Health and care" and "Accessibility". |
| 14 | Learning and education | Keep. Its 81% clear-cut rate is the best on the map. |

## 2. Would a PhD student find their community?

In health, education, VR, robots or creativity support: yes. In CSCW, accessibility, visualization, usable security, tools for thought or interaction techniques: no. Accessibility students would find their work filed next to "Invasive and Non-Invasive Neural Decoding of Motor Performance in Parkinson's Disease". "Describe Now: User-Driven Audio Description for Blind and Low Vision Individuals" and "ADCanvas" are not health papers. ASSETS has spent twenty years arguing against the medical model of disability, and this map puts it back.

## 3. What is missing, with evidence

- **Collaboration and social computing (CSCW).** "Understanding Game Coaching on Gig Platforms" gets None at 0.45. "Estimating Shared Mental Models via Communication-Categorized Directed Graphs" has no home. "Exploring AI-Supported Disciplinary Mediation in Student Project Teams" has no home. "From Artifacts to Coordination: Exploring How Shared Canvases Drive Collaboration during Group Ideation" sits in Design at 0.86, which is wrong. "AI-Mediated Negotiation" goes to Learning at 0.41. "negotiation" (17) is among the no-home phrases. The Xiaohongshu hashtag paper is social computing, and it is filed under policy.
- **AI companions and relationships.** "AI companions" (21) and "chatbots" (54) are no-home phrases. "Chatbot relationships, disclosure and persuasion" is 18% homeless. The teen overreliance paper splits between Health and Society, and so does its arXiv twin. "Misgendering as Breakdown in Human-Machine Communication" and "The AI Side of the Human-AI Companion Relationship" have no home. "Investigating Affective Use and Emotional Well-being on ChatGPT" ends up in Voice at 0.52, though it is about a text chatbot.
- **Writing with AI.** "writers" (17), "writing assistants" (9) and "journalists" (6) are no-home phrases. "AI writing tools and writers" is 17% homeless. There is a whole In2Writing community behind those phrases.
- **Privacy and security.** "Eurostar AI vulnerability" and "Check if a file was made with Claude" have no home. Usable security (SOUPS) is not policy.
- **Interaction techniques and UI engineering.** The EICS editorial gets None at 0.73. "GuitarPie" (a pie menu) and "Redesigning the computer mouse" are filed under Immersive, though neither involves anything beyond the flat screen.
- **Research methods and tools for thought.** "technology probe" (9) and "validity" (18) are no-home phrases. "Blended Human-AI Qualitative Research Assistant" has no home. "Efficiency with Rigor!", a qualitative analysis tool, lands in Trust at 0.89. "Schemex", a sensemaking paper, lands in Creative at 0.34.
- **Recommender systems.** "Multi-TAP" gets None. "conversational recommender systems" is a no-home phrase. The evidence is thin.
- **Critical computing.** I have no direct evidence. The packet shows no critical, feminist or decolonial title. That absence worries me more than a misfiled title would.

## 4. Mushy and wrongly merged

**"How people use and probe LLMs"** is the weakest region. Only 44% of its works are clear-cut. It also draws the most leaning works with no clear home (178). It holds three unrelated communities:
- conversational information seeking (CHIIR): "User Prompting Strategies ... Information-Seeking", "From Searchable to Non-Searchable"
- LLMs as simulated participants, which is a methods debate: "In Silico Development of Psychometric Scales", "Evaluating LLMs as Human Surrogates"
- model behaviour gossip: "Claude sabotaging ML research tasks?", "Adding a feature because ChatGPT incorrectly thinks it exists"

"InnerPond", an introspection tool, also gets dumped there at 0.39. "Probe" collides with "technology probe", a named HCI method. Split the region: "Search and information seeking" becomes its own region, the simulated-participant work goes to methods, and model behaviour goes to Models or Safety.

**Trust versus Society.** They split 147 works, the second fuzziest border. The description is the cause. "Fairness and bias as people perceive them" sits in Trust, and "ethics" and "misinformation" sit in Society. So fact-checking papers fall on both sides: "Beyond Accuracy: Experts See AI Fact-Checks" and "Exploring Multidimensional Checkworthiness". Trust has also become the stand-in for all human-AI interaction: "human-ai interaction" is one of its defining phrases. "Regimes of Scale in AI Meteorology" landing in Trust at 0.60 shows a region that attracts whatever is vaguely human-and-AI. Society, for its part, lumps privacy, moderation, copyright, regulation, alignment, jobs and public opinion into one region. That is five communities under one label.

**Design and visualization.** Label placement on maps and reproducibility through containerization sit beside "The design process is dead". Those papers share no reviewers.

**Immersive.** This region is UIST's hardware track used as a catch-all: eye-tracking calibration, solder-free circuits (ProForm), brain-computer interfaces, a guitar menu.

**Voice plus emotion.** "A Proxy-Based Method for Mapping Discrete Emotions onto VAD model" has nothing to do with voice.

**Mixed-initiative interaction design** has no single home. "Human-AI Coordination Zones" splits Design and Trust. "Delegation Boundaries in Visual Data Storytelling" splits Trust and Design. "ProMemAssist", a proactive assistance paper, goes to Immersive. That is the core of IUI, scattered across three regions.

## 5. Slop and jargon

Every name follows the template "X, Y and Z". The template reads machine-made, and it is a sign of a grab bag: three nouns means the author could not name the thing. "Physical AI" is industry jargon. "Probe" is ambiguous. "Immersive" is marketing copy. "Trust, explanation and decisions" is a list of nouns, not a field. "Models, labs and compute" and "Learning and education" are fine.

## 6. Top 5 changes

1. Add "Collaboration and social computing" and move social media, moderation, gig work and team papers into it.
2. Split "Health, care and accessibility" into "Health and care" and "Accessibility".
3. Dissolve "How people use and probe LLMs": search becomes its own region, simulated participants go to methods, model behaviour goes to Models or Safety.
4. Add "AI companions and relationships", taking emotion from Voice and companions from Health.
5. Split "Design and visualization" into "Design practice and tools" and "Data visualization".

Next in line: split privacy and security out of Society, and give interaction techniques a home apart from XR.

## 7. Main objection

The map has regions for HCI's application areas and devices but none for its communities, so CSCW, accessibility, visualization, usable security and interaction techniques end up scattered or homeless, while industry gets four regions cut to fit its own work.
