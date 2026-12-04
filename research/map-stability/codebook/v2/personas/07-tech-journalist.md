Persona: tech journalist, weekly AI newsletter for a general tech audience
Read: packet.md (v1 codebook)

# Critique: can I print this map?

Short answer: about half of it. This map files the corpus the way a CHI programme committee would. It does not show the stories my readers argue about. Nine of the 14 names are three nouns joined by commas. That pattern usually means three stories in one region.

## 1. Names: recognise, print, verdict

| # | Region | Verdict | Printable name |
|---|---|---|---|
| 1 | Models, labs and compute | split | "New AI models" + "AI money and data centres" |
| 2 | Software development with AI | rename | "AI coding" |
| 3 | Building agents and LLM apps | rename | "Building AI agents" |
| 4 | AI in business and industry | rename | "AI startups and enterprise" |
| 5 | Society, policy and safety | split | see section 4 |
| 6 | Trust, explanation and decisions | rename | "Trusting AI too much" |
| 7 | How people use and probe LLMs | split | "Everyday chatbot use" + "When AI gets it wrong" |
| 8 | Design and visualization | split | "Designers and AI" + "Data visualization" |
| 9 | Creative media and play | rename | "AI art, music and games" |
| 10 | Voice, speech and emotion | split | "Voice AI" (emotion goes to companions) |
| 11 | Immersive, wearable and sensing interfaces | rename | "VR, glasses and wearables" |
| 12 | Robots, vehicles and physical AI | rename | "Robots and self-driving" |
| 13 | Health, care and accessibility | split | "AI in medicine" + "Accessibility" |
| 14 | Learning and education | keep | ("AI in schools" also works) |

## 2. Can I find what I came for?

Stories I can tell: "coding agents took over the AI Engineer stage" (Software development, 39% Talks pooled). "Voice agents are a startup wave" (AirCaps, "Voice AI: when is the 'Her' moment?"). "Humanoid robots are a YC trend" (Proception, Piggy Robotics, Asimov). "AI in schools is a fight" ("Failing grades soar with AI usage", "Mamdani bans AI in NYC schools").

Stories I cannot tell:
- **AI companions.** No region. "AI companions" is a no-home phrase (21 works). The old map cluster "Chatbot relationships, disclosure and persuasion" is 18% homeless. The evidence is scattered. "Understanding Teen Overreliance on AI Companion Chatbots" goes to Health at 0.45. "The AI Side of the Human-AI Companion Relationship" goes to Health at 0.40. "Misgendering ... AI Companion Chatbot Users" goes to "probe LLMs" at 0.48. "Investigating Affective Use and Emotional Well-being on ChatGPT" goes to *Voice* at 0.52, though it is a text chatbot. This is the biggest consumer AI story of the year, and the map treats it as a medical subtopic.
- **AI and jobs.** It is one clause inside the Society description. "AI is predominantly replacing outsourced, offshore workers" sits next to a Xiaohongshu hashtag paper. "Oracle may slash up to 30k jobs to fund AI data-centers" has no home: Business 0.38, Models 0.32, Society 0.30.
- **Slop.** "The trust collapse: Infinite AI content is awful" sits at exactly 0.49/0.49 between Trust and Society. "LinkedIn CringeBot 3000" has no home. "Check if a file was made with Claude" has no home. "Building pi in a World of Slop" went to coding.
- **The AI money story.** It is spread over three regions: "OpenAI resets spending expectations" (Models), "OpenAI annualised revenues $20B less" (Models/Business split), "OpenAI asks U.S. for loan guarantees" (Models/Society split), "A.I. researchers are negotiating $250M pay packages" (no home). With this map I cannot write "bubble talk rose this quarter."

## 3. What is missing

- **AI companions and relationships.** Evidence is above.
- **Slop, fakes and provenance.** Evidence is above. On deepfakes I have almost nothing. The packet has no deepfake title. The only near miss is "VoxAnchor: Grounding Speech Authenticity", a speech anti-spoofing paper split between Voice and Immersive. So either the corpus has none, or it hides them in Society under "misinformation". I can't tell which, and that is a problem in itself.
- **AI security and jailbreaks.** "Eurostar AI vulnerability: When a chatbot goes off the rails" has no home, split three ways. "ContextFort: Visibility and Controls for Browser Agents" is at 0.52.
- **AI in science and maths.** "Why Erdős Problems Are Falling to AI" landed on None. "OpenAI, the Partition Principle, and Mathematics" and "Cajal: formal verification for scientific discovery" have no home.
- **AI writing tools.** "writers" (17) and "writing assistants" (9) are no-home phrases. "AI writing tools and writers" was a 17% homeless cluster.
- **Kids and AI.** Kids are scattered across four regions. Schools are in Learning, teens with companions in Health, gen Alpha slang in Society ("'That's so AI'"), child robots in Trust/Robots. The packet gives me thin evidence for a separate kids region, so I would fix this with a companions region and a "kids" filter, not a new region.

## 4. Mushy or wrongly merged

- **Society, policy and safety** is four stories: regulation ("Europe is scaling back GDPR"), jobs, social media moderation ("Lost in Moderation"), and AI safety/alignment. It also takes in non-AI work ("From the CDC to emerging infectious disease publics"). Only 63% of its works are clear-cut.
- **How people use and probe LLMs** is the worst region. Only 44% of its works are clear-cut, and it is the top lean for the homeless (178). It holds ChatGPT usage studies, Google search hacks, LLMs as fake survey respondents ("In Silico Development of Psychometric Scales"), and model misbehaviour ("Claude sabotaging ML research tasks?").
- **Health, care and accessibility** puts drug discovery ("AI helps unravel a cause of Alzheimer's"), surgery video, blind users and teen chatbot dependence in one region. "How LLMs Respond to Escalating Delusions" (0.66) is the AI psychosis story. It belongs with companions.
- **Design and visualization** mixes Figma and prototyping talks with map label placement and "Facilitating Reproducibility in Visualization Systems Research Through Containerization". These are two different audiences.
- **Models, labs and compute** mixes release notes ("Claude Opus 4.6") with finance and chips ("Raising $1.1b to build the fastest LLM Chips").
- **Voice, speech and emotion** joins voice agents to affective computing only because both involve feelings and sound. "Mapping Discrete Emotions onto VAD model" is not a voice story.

## 5. Slop and jargon names

- "How people use and **probe** LLMs": "probe" is lab talk, and "LLMs" in a region name loses half my readers.
- "Trust, **explanation** and decisions": "explanation" here means XAI, which no reader knows.
- "Immersive, wearable and **sensing** interfaces": this reads like a call for papers.
- "Robots, vehicles and **physical AI**": "physical AI" is a Nvidia keynote phrase.
- "Creative media and **play**": "play" is vague, and games get lost in it (the "Generative AI in games" cluster is 16% homeless).
- The comma triplet format itself reads as generated. Real section headers in tech news are two or three words: "AI coding", "Voice AI", "Robots".

## 6. Top 5 changes, ranked

1. Add an "AI companions and relationships" region, and move companion, emotional-use and delusion papers out of Health and Voice into it.
2. Split "Society, policy and safety" into "AI rules and regulation", "AI and jobs", "AI safety and risk" and "Slop, fakes and misinformation".
3. Split "How people use and probe LLMs" into "Everyday chatbot use" and "When AI gets it wrong", and drop the word "probe".
4. Split "Models, labs and compute" into "New AI models" and "AI money and data centres", so the bubble story has one home.
5. Rename every comma triplet to a two or three word headline noun ("AI coding", "Building AI agents", "VR and wearables", "Voice AI", "Trusting AI too much"), and split data visualization from design.

## 7. Main objection

This map sorts AI by the way researchers file papers, not by the stories the public argues about. Companions, jobs, slop and the money bubble have no region of their own. They are either buried in "Society, policy and safety" or scattered as homeless fragments.
