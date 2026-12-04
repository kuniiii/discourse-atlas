"""Alternative A: a codebook frame with soft membership. Shared pieces: the codebook (two wordings), the text an item is
judged on, item loading by stable key, and file locations.

Everything this alternative writes lives in this folder (and results/A-codebook-jev*.{json,png}). Read-only elsewhere.
"""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))                       # research/map-stability
ROOT = os.path.dirname(os.path.dirname(STUDY))                       # the project
OUT = os.path.join(HERE, "out")
sys.path.insert(0, STUDY)
from harness.data import stable_key, stream_of  # noqa: E402

VERSIONS = {"now": os.path.join(ROOT, "corpus", "items.jsonl"),
            "snapshot": os.path.join(ROOT, "corpus", "work", "attic-2026-12-02", "items.jsonl")}

# ---------------------------------------------------------------- the codebook

INSTRUCTIONS = {
    "main": ("Which one region of this map of AI work and research is this item mainly about? Judge by its main "
             "subject, not by passing mentions. If several fit, pick the one that best describes the main subject. "
             "Pick the last option only if no region fits."),
    "para": ("Which of these areas of AI practice and research best describes what this item is mostly about? Go by "
             "its central topic and ignore side mentions. When more than one applies, choose the closest match. Use "
             "the final option only when none of the areas applies."),
}

# 14 regions plus "none", in a fixed order. Each region: (main name, main description, paraphrased name, paraphrase).
REGIONS = [
    ("Models, labs and compute",
     "The AI models themselves and what it takes to make and run them: releases, capabilities and comparisons of frontier "
     "and open-weight models (GPT, Claude, Gemini, Llama, Qwen), the labs and their strategy and deals, training, GPUs and "
     "chips, data centres, inference and serving, model cost and speed.",
     "AI models and the industry behind them",
     "Foundation models and how they are built and served: new model launches, what frontier and open models can do and "
     "how they compare, the companies that build them and their business moves, model training, chips, GPUs and data "
     "centres, inference speed and price."),
    ("Software development with AI",
     "Writing, reviewing, testing and maintaining code with AI: coding assistants and coding agents (Cursor, Claude Code, "
     "Copilot, Codex), vibe coding, AI in the software development workflow, code quality, and the craft and future of "
     "programming.",
     "Programming with AI",
     "Using AI to write and maintain software: AI code assistants and autonomous coding tools, vibe coding, how AI changes "
     "developers' daily work, code review and testing, and where programming as a craft is heading."),
    ("Building agents and LLM apps",
     "Engineering products on top of language models: agent architectures and frameworks, tool use and MCP, memory, "
     "retrieval and RAG, knowledge graphs, prompt and context engineering, evals, observability, guardrails, and running "
     "LLM apps in production.",
     "Engineering LLM products and agents",
     "The engineering of applications built on language models: how agents are designed and orchestrated, tools and the "
     "Model Context Protocol, agent memory, retrieval-augmented generation and knowledge graphs, prompts and context, "
     "evaluation, monitoring and production reliability."),
    ("AI in business and industry",
     "AI applied to a business function or an industry, and the companies doing it: legal, finance, insurance, "
     "accounting, sales, marketing, customer support, recruiting, operations, enterprise software, and AI-native "
     "startups and their markets.",
     "AI for companies and industries",
     "AI put to work in a particular industry or business function and the firms selling it: law, banking and finance, "
     "insurance, bookkeeping, sales and marketing, customer service, hiring, back-office operations, enterprise tools and "
     "AI-first startups."),
    ("Society, policy and safety",
     "AI's effects on society and how it is governed: privacy and surveillance, misinformation, social media and content "
     "moderation, copyright, regulation and policy, AI safety, alignment and risk, ethics, jobs and the economy, public "
     "opinion.",
     "AI and society",
     "The social side of AI and its governance: privacy and surveillance, false information, platforms and moderation, "
     "copyright and intellectual property, laws and policy, safety, alignment and existential risk, ethics, employment "
     "and economic effects, what the public thinks."),
    ("Trust, explanation and decisions",
     "How people judge, rely on and work alongside AI: trust and reliance, explainable AI, human-AI decision-making and "
     "collaboration, human oversight and control, fairness and bias as people perceive them.",
     "Relying on AI",
     "How people come to trust, understand and team up with AI systems: reliance and over-reliance, explanations of AI "
     "output, making decisions together with AI, keeping humans in control, perceived fairness and bias, people and AI "
     "as collaborators."),
    ("How people use and probe LLMs",
     "Studies of what language models do and how people use general-purpose AI assistants: LLM behaviour, reasoning and "
     "failure modes, comparing LLM output with people's, prompting by end users, search, question answering and "
     "information seeking with AI, LLMs simulating people.",
     "Studying LLM behaviour and everyday use",
     "Research on how language models behave and how people use general chat assistants: what LLMs get right and wrong, "
     "reasoning, comparing model answers with human ones, how ordinary users prompt, searching and looking up information "
     "with AI, LLMs that imitate people."),
    ("Design and visualization",
     "Designing interfaces and making data visible: UI, UX and product design, design tools and design systems, "
     "prototyping, designers' practice, data visualization and visual analytics, dashboards and charts.",
     "Interface design and data visualization",
     "Creating user interfaces and showing data: UX, UI and product design, tools for designers, design systems, "
     "prototypes, how designers work, charts, dashboards, visual analytics and visualization."),
    ("Creative media and play",
     "Expressive and creative work with AI: image, video, 3D, animation and music generation, art, creative writing, "
     "storytelling and narrative, games and play, creativity support.",
     "Creative expression and games",
     "Making expressive and artistic things with AI: generating pictures, video, 3D, animation and music, visual art, "
     "fiction and creative writing, stories and narrative, games and playful experiences, support for creativity."),
    ("Voice, speech and emotion",
     "Spoken and affective interaction: voice assistants and voice agents, speech recognition and synthesis, spoken "
     "conversation, audio and sound, emotion recognition and affective computing.",
     "Speech, voice and affect",
     "Talking and feeling with machines: voice assistants and voice agents, speech-to-text and text-to-speech, spoken "
     "dialogue, sound and audio, recognising and modelling emotion."),
    ("Immersive, wearable and sensing interfaces",
     "Interaction beyond the flat screen: virtual, augmented and mixed reality, gestures, touch and haptics, wearables "
     "and smart glasses, eye tracking, body, physiological and brain sensing, fabrication and physical prototyping, "
     "novel input devices.",
     "XR, wearables and sensing",
     "Interaction off the desktop screen: VR, AR and mixed reality, hand gestures, touch and haptic feedback, wearable "
     "devices and smart glasses, gaze tracking, sensing the body and brain, digital fabrication and new input hardware."),
    ("Robots, vehicles and physical AI",
     "AI that acts in the physical world: robots and human-robot interaction, autonomous vehicles and driving, drones, "
     "manufacturing and industrial automation, embodied and physical AI, simulation for robotics.",
     "Robotics and autonomous machines",
     "AI in machines that move and act: robots and how people interact with them, self-driving cars, drones, factories "
     "and industrial automation, embodied AI, robot simulation."),
    ("Health, care and accessibility",
     "AI for health, care and people with disabilities: patients and clinicians, medicine and biotech, mental health and "
     "therapy, well-being, older adults and caregiving, AI companions for support, blind and low-vision users, assistive "
     "technology and accessibility.",
     "Health and accessibility",
     "AI in medicine, care and disability: patients, doctors and nurses, biomedicine, mental health support and therapy, "
     "wellbeing, ageing and caregivers, supportive AI companions, blind and visually impaired people, assistive and "
     "accessible technology."),
    ("Learning and education",
     "AI in teaching and learning: students and teachers, classrooms and universities, tutoring and feedback, AI "
     "literacy, children's learning, skills and training.",
     "Education",
     "AI where people teach and learn: pupils, students and teachers, schools and universities, tutoring systems and "
     "feedback, understanding of AI, how children learn, skill building."),
]
NONE = {"main": ("None of these", "None of the regions above fits what the item is mainly about."),
        "para": ("Something else", "The item is mainly about something that none of the other areas covers.")}
K = len(REGIONS)                 # 14 regions; column K is "none"
SHORT = ["models", "coding", "agents", "business", "society", "trust", "llm-use", "design", "creative", "voice",
         "xr-sensing", "robots", "health", "learning", "none"]


def codebook(wording="main"):
    """(instructions, [(name, description)] in fixed order, none last)."""
    a, b = (0, 1) if wording == "main" else (2, 3)
    opts = [(r[a], r[b]) for r in REGIONS] + [NONE[wording]]
    return INSTRUCTIONS[wording], opts


def names(wording="main"):
    return [n for n, _ in codebook(wording)[1]]


# ---------------------------------------------------------------- the text an item is judged on

HEAD = {"talks": "Conference talk", "research": "Research paper", "news": "News item", "yc": "Y Combinator company",
        "podcasts": "Podcast episode"}


def item_text(r):
    """Title, the start of the item's own text (600 characters, as the earlier Jev questions), and its key points
    (talks and podcasts: up to 5 core points picked from the source's own list or chapters). The chapter fix of
    2 Dec changed the key points of 735 items, so S4 sees a real text change."""
    head = HEAD[r["lens"]]
    if r["lens"] == "research":
        head += f" ({r.get('venue')})"
    elif r["lens"] in ("news", "podcasts"):
        head += f" ({r.get('source_label')})"
    body = (r.get("one_liner") or "") + (". " if r.get("one_liner") else "") + (r.get("text") or "")
    s = f"{head}: {r['title']}" + (f"\n{body[:600]}" if body.strip() else "")
    pts = [p for p in (r.get("core_points") or []) if p][:5]
    if pts:
        s += "\nKey points: " + "; ".join(pts)
    return s


def text_hash(s):
    return hashlib.sha1(s.encode()).hexdigest()[:16]


def load_items(version="now"):
    """{stable key: record} with _key and _stream added, in file order."""
    out = {}
    for line in open(VERSIONS[version]):
        r = json.loads(line)
        r["_key"], r["_stream"] = stable_key(r), stream_of(r)
        out[r["_key"]] = r
    return out


def jpath(name):
    os.makedirs(OUT, exist_ok=True)
    return os.path.join(OUT, name)
