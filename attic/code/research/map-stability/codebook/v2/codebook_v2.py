"""Codebook v2 of the AI discourse atlas: the written regions, tuned from v1 (../../alternatives/A-codebook-jev/common.py,
wording "main") by a round of seven adversarial reader personas (personas/). v1 is never changed here.

Versions (each is a separate Jev store, out/jev-VER.json; a version is frozen once asked):
  v2a   pilot superset, 22 regions: every candidate the personas argued for, to test before cutting
  v2b   the cut to at most 18, by pilot evidence (see notes.md)
  ...   later versions only if v2b fails its pilot

Each region: (short, name, description). The instruction is v1's, word for word, so that a change in the answers comes
from the regions, not from the question.
"""

INSTRUCTION = ("Which one region of this map of AI work and research is this item mainly about? Judge by its main "
               "subject, not by passing mentions. If several fit, pick the one that best describes the main subject. "
               "Pick the last option only if no region fits.")
NONE = ("None of these", "None of the regions above fits what the item is mainly about.")

R = {}  # short -> (name, description); versions pick and order from here, or override

R["models"] = ("AI models and compute",
    "The models themselves and what it takes to make and run them: new model releases and what they can do (GPT, "
    "Claude, Gemini, Llama, Qwen, open-weight and local models), training and post-training, reasoning models, GPUs, "
    "chips and data centres, inference and serving, model speed and cost.")
R["coding"] = ("AI coding",
    "Writing, reviewing, testing and maintaining software with AI: coding assistants and coding agents (Cursor, Claude "
    "Code, Copilot, Codex), models made for code, vibe coding, how AI changes developers' work and the craft of "
    "programming. An agent or model whose job is writing code belongs here.")
R["agents"] = ("Building AI agents",
    "How to engineer agents and LLM apps: agent architectures and frameworks, tool use and MCP, computer use, memory, "
    "retrieval and RAG, prompt and context engineering, evals and observability of an app, guardrails, running agents "
    "in production. A talk or post on how something is built belongs here, whatever industry it serves.")
R["business"] = ("AI business and money",
    "AI as a business: AI startups and the markets they serve (legal, finance, insurance, sales, support, recruiting, "
    "operations, enterprise software), companies adopting AI, and the money: funding, revenue, valuations, pricing, "
    "deals between labs and firms, the AI bubble. A company or case study goes here by the market it serves.")
R["security"] = ("Security and privacy",
    "Attacks on and with AI and the protection of people's data: prompt injection, jailbreaks, agent permissions and "
    "sandboxing, vulnerabilities and exploits, AI-made malware, scams and fraud, privacy, surveillance, data leaks and "
    "data protection, usable security.")
R["society"] = ("Society and policy",
    "AI's effects on society and how it is governed: laws, regulation and courts, copyright, governance and "
    "standards, ethics and accountability, misinformation, deepfakes and AI slop, social media platforms and content "
    "moderation, public opinion, the debate about AI risk.")
R["jobs"] = ("Work and jobs",
    "AI and paid work: jobs gained and lost, layoffs, automation of tasks, productivity at work, skills and "
    "deskilling, how professions and workplaces change, workers' experience of AI at work, the labour market.")
R["trust"] = ("Trust and reliance",
    "How a person judges and relies on an AI system in a task: trust and over-reliance, explanations of AI output "
    "(explainable AI), making decisions together with AI, human oversight and control of AI, appropriate reliance.")
R["behaviour"] = ("Model behaviour and evals",
    "Studies of what language models do: benchmarks and leaderboards, evaluation methods, failure modes and "
    "hallucination, reasoning, sycophancy, bias in model output, alignment and safety testing of models, comparing "
    "model answers with people's.")
R["chatbots"] = ("How people use chatbots",
    "Everyday use of general AI assistants such as ChatGPT: what people ask and how they prompt, conversational "
    "search, information seeking and question answering with AI, how chat assistants fit into daily life.")
R["companions"] = ("AI companions and relationships",
    "Social and emotional bonds with AI: AI companions and friends, chatbot personas and characters, emotional "
    "support and dependence on chatbots, loneliness, persuasion and manipulation by chatbots, chatbot-fuelled "
    "delusions, people's identity and relationships with AI.")
R["research"] = ("AI as a research tool",
    "AI used to do research: LLMs simulating study participants or survey respondents, synthetic users, AI coding of "
    "interviews and qualitative data, annotation with LLMs and its validity, AI in scientific discovery, mathematics "
    "and proofs, literature review tools.")
R["writing"] = ("Writing and thinking with AI",
    "AI in writing, reading and thinking: writing assistants and co-writing, writers, journalists and editors, "
    "reading and note-taking tools, sensemaking, tools for thought.")
R["design"] = ("UI and product design",
    "Designing products and interfaces, for AI and with AI: UX and UI design, chat, canvas and agent interfaces, "
    "generative UI, interaction design and mixed-initiative interaction, design tools and design systems, "
    "prototyping, designers' practice and craft.")
R["dataviz"] = ("Data visualization",
    "Making data visible: charts, dashboards, visual analytics, visualization tools and authoring, data analysis "
    "interfaces and notebooks, visualization research.")
R["creative"] = ("Creative AI and games",
    "Expressive and creative work with AI: image, video, 3D, animation and music generation, art and artists, "
    "fiction, storytelling and narrative, games and play, creativity support.")
R["voice"] = ("Voice and speech",
    "Spoken interaction: voice assistants and voice agents, speech recognition and synthesis, spoken conversation, "
    "audio and sound.")
R["xr"] = ("VR, AR and wearables",
    "Interaction beyond the flat screen: virtual, augmented and mixed reality, smart glasses and wearables, gestures, "
    "touch and haptics, eye tracking, body, physiological and brain sensing, fabrication and physical prototyping, "
    "new input devices.")
R["robots"] = ("Robots and self-driving",
    "AI that acts in the physical world: robots and human-robot interaction, autonomous vehicles and driving, drones, "
    "industrial automation, embodied AI, simulation for robotics.")
R["health"] = ("Health and care",
    "AI for health and care: patients and clinicians, medicine and biotech, mental health and therapy, well-being, "
    "older adults and caregiving.")
R["access"] = ("Accessibility",
    "Technology for people with disabilities: blind and low-vision users, deaf and hard-of-hearing users, people with "
    "motor or cognitive impairments, assistive technology, accessible design.")
R["learning"] = ("AI in education",
    "AI in teaching and learning: students and teachers, classrooms and universities, tutoring and feedback, AI "
    "literacy, children's learning, skills and training.")

VERSIONS = {
    "v2a": {"instruction": INSTRUCTION, "none": NONE,
            "regions": ["models", "coding", "agents", "business", "security", "society", "jobs", "trust", "behaviour",
                        "chatbots", "companions", "research", "writing", "design", "dataviz", "creative", "voice", "xr",
                        "robots", "health", "access", "learning"],
            "defs": {}},
    # v2b: the cut to 18 by the v2a pilot (notes.md): jobs joins business, accessibility rejoins health, everyday
    # chatbot use joins companions, writing joins the research tool region; borders that were fuzzy in v2a get a
    # tie-break sentence (models/business, behaviour/models/agents, design as a magnet).
    "v2b": {"instruction": INSTRUCTION, "none": NONE,
            "regions": ["models", "coding", "agents", "business", "security", "society", "trust", "behaviour",
                        "chatbots", "research", "design", "dataviz", "creative", "voice", "xr", "robots", "health",
                        "learning"],
            "defs": {
                "models": ("AI models and compute",
                    "The models themselves and what it takes to make and run them: new model releases and what they "
                    "can do (GPT, Claude, Gemini, Llama, Qwen, open-weight and local models), training and "
                    "post-training, reasoning models, GPUs, chips and data centres, inference and serving, model speed "
                    "and cost. A lab's funding, revenue or deals belong to AI business and jobs."),
                "business": ("AI business and jobs",
                    "AI as business and work: AI startups and the markets they serve (legal, finance, insurance, sales, "
                    "support, recruiting, operations, enterprise software), companies adopting AI, the money (funding, "
                    "revenue, valuations, pricing, deals, the AI bubble), and jobs: layoffs, automation of work, "
                    "productivity, how professions and workplaces change. A company or case study goes here by the "
                    "market it serves."),
                "society": ("Society and policy",
                    "AI's effects on society and how it is governed: laws, regulation and courts, copyright, governance "
                    "and standards, ethics and accountability, misinformation, deepfakes and AI slop, social media "
                    "platforms and content moderation, public opinion, the debate about AI risk."),
                "behaviour": ("Model behaviour and evals",
                    "Studies and tests of what language models do: benchmarks and leaderboards, evaluation methods, "
                    "failure modes and hallucination, reasoning, sycophancy, bias in model output, alignment and safety "
                    "testing of models, comparing model answers with people's. A model launch goes to AI models and "
                    "compute; testing an app or agent pipeline goes to Building AI agents."),
                "chatbots": ("Chatbots and companions",
                    "People and general chat assistants such as ChatGPT: everyday use, what people ask and how they "
                    "prompt, looking things up and searching with AI, AI companions and friends, chatbot personas and "
                    "characters, emotional support and dependence, persuasion and manipulation by chatbots, "
                    "chatbot-fuelled delusions, people's relationships with AI."),
                "research": ("Research and writing tools",
                    "AI used for research and writing: LLMs simulating study participants or survey respondents, "
                    "synthetic users, AI coding of interviews and qualitative data, annotation with LLMs and its "
                    "validity, AI in scientific discovery, mathematics and proofs, literature tools, writing assistants "
                    "and co-writing, writers and journalists, reading and note-taking, sensemaking and tools for "
                    "thought."),
                "design": ("UI and product design",
                    "Designing products and interfaces, for AI and with AI: UX and UI design, chat, canvas and agent "
                    "interfaces, generative UI, interaction design and mixed-initiative interaction, design tools and "
                    "design systems, prototyping, designers' practice and craft. Use it when design is the main "
                    "subject, not for a system built for another region's purpose."),
                "health": ("Health and accessibility",
                    "AI for health, care and people with disabilities: patients and clinicians, medicine and biotech, "
                    "mental health and therapy, well-being, older adults and caregiving, blind and low-vision users, "
                    "deaf and hard-of-hearing users, assistive technology and accessibility."),
            }},
}
# frozen copies: a version's text must never change after it is asked (jev_v2.py checks a fingerprint)
for _v in VERSIONS.values():
    _v["defs"] = {s: R[s] for s in _v["regions"]} | _v["defs"]


def codebook(ver):
    """(instruction, [(name, description)] in fixed order, none last)"""
    v = VERSIONS[ver]
    return v["instruction"], [v["defs"][s] for s in v["regions"]] + [v["none"]]


def shorts(ver):
    return VERSIONS[ver]["regions"] + ["none"]


def names(ver):
    return [n for n, _ in codebook(ver)[1]]

# v2c: the last pilot iteration (notes.md). v2b's newly homeless works were mostly human-AI collaboration papers (Trust
# had lost "working alongside AI"), AI culture and backlash pieces (Society had lost its catch-all for opinion), and
# sensing papers (the name "VR, AR and wearables" had dropped "sensing"). Everything else is v2b, word for word.
VERSIONS["v2c"] = {"instruction": INSTRUCTION, "none": NONE, "regions": list(VERSIONS["v2b"]["regions"]),
                   "defs": dict(VERSIONS["v2b"]["defs"])}
VERSIONS["v2c"]["defs"].update({
    "society": ("Society and policy",
        "AI's effects on society and how it is governed: laws, regulation and courts, copyright, governance and "
        "standards, ethics and accountability, misinformation, deepfakes and AI slop, social media platforms and "
        "content moderation, public opinion, backlash and culture around AI, essays on where AI and society are "
        "heading, the debate about AI risk."),
    "trust": ("Trust and reliance",
        "How people judge, rely on and work alongside AI: trust and over-reliance, explanations of AI output "
        "(explainable AI), making decisions together with AI, human-AI collaboration and teaming, human oversight and "
        "control of AI, appropriate reliance."),
    "xr": ("VR, wearables and sensing",
        "Interaction beyond the flat screen: virtual, augmented and mixed reality, smart glasses and wearables, "
        "gestures, touch and haptics, eye tracking, body, physiological and brain sensing, fabrication and physical "
        "prototyping, new input devices."),
})
