Persona: startup founder and former PM, building a YC-backed vertical agent for a business workflow
Read: packet.md (v1 codebook)

# Critique: a founder reads the 14 regions

## 1. Would I recognise the names? Verdict per region

| # | Region | Verdict | My name |
|---|---|---|---|
| 1 | Models, labs and compute | Keep, rename | Models, labs and chips |
| 2 | Software development with AI | Keep, rename | AI coding |
| 3 | Building agents and LLM apps | Keep, rename | Agent engineering |
| 4 | AI in business and industry | Split | Vertical AI products / AI market and money |
| 5 | Society, policy and safety | Split | Regulation and safety / Jobs and the economy |
| 6 | Trust, explanation and decisions | Rename | Human oversight and reliance |
| 7 | How people use and probe LLMs | Split | How people use chatbots / LLM behaviour studies |
| 8 | Design and visualization | Split | Product and UI design / Data visualization |
| 9 | Creative media and play | Keep, rename | Creative tools and games |
| 10 | Voice, speech and emotion | Rename, move emotion out | Voice AI |
| 11 | Immersive, wearable and sensing interfaces | Rename | AR, VR and wearables |
| 12 | Robots, vehicles and physical AI | Keep, rename | Robots and self-driving |
| 13 | Health, care and accessibility | Keep | Health and accessibility |
| 14 | Learning and education | Keep, rename | AI in education |

I recognise maybe five of these on sight: models, coding, agents, health, education. The rest read like CHI session titles.

## 2. Would I find what I came for?

I came for four things: where the market is crowded, what users actually do with AI, which product patterns work, and which research points at the next product.

- **Crowding.** Partly. Region 4 is 54% YC companies raw, 68% pooled. So it is less a topic and more "the YC list". Legal, insurance, sales, support, recruiting and private-markets investing all sit in one blob. I cannot see that legal is crowded and insurance is not. That is the one decision I need.
- **What users do.** Badly. The best evidence I want, "How People Use ChatGPT [pdf]" and "How University Students Use Claude", lives in region 7. That region is also home to "In Silico Development of Psychometric Scales" and "Evaluating LLMs as Human Surrogates". Those are two different questions. Region 7 is 44% clear-cut, the worst on the map. The classifier is telling you it is not a region.
- **Product patterns.** Scattered. "Generative UI: LLMs are Effective UI Generators" goes to Design. "Human-AI Coordination Zones: A Framework for Designing Human-in-the-Loop Experiences with Agentic AI" splits Design and Trust. "ProMemAssist: Exploring Timely Proactive Assistance" goes to Immersive. "Human-in-the-Loop Automation with n8n" goes to Agents. Proactivity, delegation, generative UI and human-in-the-loop are the patterns I would steal. They have no shared home.
- **Next product from research.** The research regions (Trust, Immersive, Health, Learning) are 1 to 3% HN and near 0% YC. Good. That gap is the opportunity signal. But the map does not show it. It shows research and industry in separate rooms.

## 3. What is missing

- **AI companions and relationships.** "AI companions" is a top no-home phrase (21). Evidence: "Understanding Teen Overreliance on AI Companion Chatbots" (Health 0.45), "The AI Side of the Human-AI Companion Relationship" (Health 0.40), "Misgendering as Breakdown ... AI Companion Chatbot Users" (probe 0.48), "Investigating Affective Use and Emotional Well-being on ChatGPT" (forced into Voice at 0.52, though nothing there is voice). The old map had "Chatbot relationships, disclosure and persuasion" at 18% no home. This is one of the largest consumer AI markets. It has no region.
- **Interaction and agent UX patterns.** See above. This is the HN-friendly region and it does not exist.
- **Business models, pricing, funding.** "OpenAI annualised revenues $20B less than previously signalled", "A.I. researchers are negotiating $250M pay packages", "Oracle may slash up to 30k jobs to fund AI data-centers" all split three ways. Money has no region.
- **AI writing tools.** "writing assistants" and "writers" are no-home phrases, and the old cluster "AI writing tools and writers" is 17% homeless. Writing is the biggest everyday use.
- **Security and abuse of AI products.** "Eurostar AI vulnerability: When a chatbot goes off the rails" spreads 0.29 / 0.27 / 0.21. Prompt injection is a real launch blocker for me.
- **AI for science and math.** "Why Erdős Problems Are Falling to AI" gets None 0.45. "Cajal: Scaling formal verification" gets business at 0.46. Small, but it is where the hype is.
- **Consumer AI products and distribution.** "OpenAI is building a social network?", "Keiki: Put your products on iMessage" (None 0.51). No region for consumer surfaces.

## 4. What is mushy or wrongly merged

**Business vs Agents is the worst border (156 split works).** The split examples show why. "How Bridgewater Turned 100 Million Documents Into an Edge" and "Connect AI to Billions of Legal Documents" are vertical case studies built with RAG. "Inkbox: Give agents a computer with their own email, phone" is agent infrastructure sold as a startup. The descriptions overlap on purpose: Agents says "running LLM apps in production"; Business says "AI-native startups and their markets" and "AI agents" is a top phrase for both. Every YC company is an AI-native startup, so region 4 eats them by source. Fix it with a rule: if the subject is the stack, it is Agents. If the subject is the customer or the industry, it is Vertical. If it is revenue, funding or adoption numbers, it is Market.

**Verticals are cut inconsistently.** Health and education get their own regions. Legal, finance, insurance, sales and support share one. That is not a market view. It is a venue view: CHI has health and education tracks, it has no insurance track. "Prescience: Superintelligent health insurance" splits 0.51 / 0.49 for exactly this reason.

**Society, policy and safety is a grab bag.** It holds GDPR, Xiaohongshu hashtag research, gun violence crowdsourcing, CDC health crises, and "AI is predominantly replacing outsourced, offshore workers". Content moderation on social media is not even an AI topic. Jobs and the economy deserve their own region.

**Design and visualization merges two crowds.** Figma talks and "Why AI has changed prototyping forever" sit with "Automated Label Placement on Maps" and "Reproducibility in Visualization Systems Research". Designers and vis researchers do not read each other.

**Trust vs Society (147) and Trust vs probe (94).** "Trust" means three things here: user reliance, public trust, and model reliability. "The trust collapse: Infinite AI content is awful" is not about human-AI decision-making.

**Voice, speech and emotion.** Emotion is glued to voice because affective computing papers use audio. A founder building voice agents does not care about "A Proxy-Based Method for Mapping Discrete Emotions onto VAD model".

## 5. Slop and jargon

- Ten of fourteen names are "X, Y and Z" lists. That reads like a model hedging, not a person naming. Pick the one word that matters.
- "How people use and probe LLMs": "probe" is lab-speak.
- "Trust, explanation and decisions": three abstract nouns, no object. Explanation of what?
- "Immersive, wearable and sensing interfaces": a grant title.
- "Physical AI": a 2026 keynote buzzword.
- "Creative media and play": "play" is HCI-speak for games. Say games.

## 6. Top 5 changes, ranked

1. Split "AI in business and industry" into "Vertical AI products" and "AI market and money", with a stack-vs-customer rule against Agents.
2. Add "AI companions and relationships", pulled from Health, Voice, probe and Trust.
3. Add "AI product patterns" (generative UI, proactive help, delegation, human-in-the-loop), pulled from Design, Trust and Agents.
4. Split "How people use and probe LLMs" into "How people use chatbots" and "LLM behaviour studies".
5. Rename every region to a plain two or three word name a founder would type into search.

## 7. Main objection

The map is cut by research venue and source, not by product decision: verticals are cut inconsistently, one region is really "the YC list", and the things a founder bets on (companions, product patterns, usage evidence, money) are scattered or homeless.
