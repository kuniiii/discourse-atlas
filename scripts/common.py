"""Shared loading and text cleaning for the derived data of the AI canon atlas.

Everything here reads data/ (read-only) and is deterministic. The build scripts import it.
"""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DERIVED = DATA / "derived"

LENSES = ["talks", "research", "news"]            # short lens names used in theme keys
LENS_OF_PREFIX = {"T": "talks", "R": "research", "N": "news"}
LENS_LONG = {"talks": "industry-talk", "research": "research", "news": "industry-news"}
PERIODS = ["2025-H1", "2025-H2", "2026-H1", "2026-H2"]


def load_items():
    """All items from the three jsonl files, in file order (talks, research, news)."""
    rows = []
    for lens in LENSES:
        with open(DATA / f"{lens}.jsonl") as f:
            for line in f:
                r = json.loads(line)
                r["_lens"] = lens
                rows.append(r)
    return rows


def load_themes():
    """{theme_key: theme dict} with keys like 'talks:0'. The 'Other' themes have no key in the
    source files; they get the same lens:index key here."""
    out = {}
    for lens in LENSES:
        d = json.load(open(DATA / f"themes-{lens}.json"))
        for i, t in enumerate(d["themes"]):
            key = f"{lens}:{i}"
            assert t.get("key") in (None, key), (t.get("key"), key)
            out[key] = dict(t, key=key, lens=lens, index=i)
    return out


def load_currents():
    return json.load(open(DATA / "currents.json"))


def period_of(date):
    y, m = date[:4], int(date[5:7])
    return f"{y}-H{1 if m <= 6 else 2}"


def norm_space(s):
    s = (s or "").replace(" ", " ").replace(" ", " ").replace("​", "")
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- source labels

RESEARCH_LABELS = {
    "CHI Conference on Human Factors in Computing Systems": "CHI",
    "Proceedings of the ACM on Human-Computer Interaction": "PACM HCI",
    "ACM Symposium on User Interface Software and Technology (UIST)": "UIST",
    "Designing Interactive Systems Conference": "DIS",
    "ACM International Conference on Intelligent User Interfaces (IUI)": "IUI",
    "Creativity and Cognition": "C&C",
    "arXiv cs.HC": "arXiv",
}
NEWSLETTER_LABELS = {
    "Simon Willison": "Simon Willison",
    "Latent Space": "Latent Space",
    "Interconnects (Nathan Lambert)": "Interconnects",
    "Import AI (Jack Clark)": "Import AI",
    "AINews (smol.ai): daily recap of AI X, Reddit, Discord": "AINews",
    "One Useful Thing (Ethan Mollick)": "One Useful Thing",
}


def _clean_handle(name):
    """Bluesky display names: drop emoji and decorative prefixes, keep the readable name."""
    name = "".join(ch for ch in name if unicodedata.category(ch) not in ("So", "Sk", "Cs"))
    if "•" in name:  # '𝕮 • Chris Shank' -> 'Chris Shank'
        name = name.split("•")[-1]
    return norm_space(name)


def source_info(r):
    """(source_label, source_kind, source_group) for an item.

    source_label: short readable label (CHI, arXiv, World's Fair 2026, HN, Simon Willison, ...)
    source_kind:  coarse kind: conference talk / venue paper / preprint / HN / newsletter / Bluesky
    source_group: the series or list: talks -> conference series (World's Fair, Europe, NYC, ...);
                  research -> same as label; news Bluesky -> the account list in brackets.
    """
    src = r["source"]
    lens = r["_lens"]
    if lens == "talks":
        label = src.replace("AI Engineer ", "", 1)
        series = re.sub(r"\s*\d{4}.*$", "", label)  # "World's Fair 2026 online" -> "World's Fair"
        return label, "conference talk", series
    if lens == "research":
        label = RESEARCH_LABELS[src]
        return label, ("preprint" if label == "arXiv" else "venue paper"), label
    if src == "Hacker News":
        return "HN", "Hacker News", "Hacker News"
    if src in NEWSLETTER_LABELS:
        lab = NEWSLETTER_LABELS[src]
        return lab, "newsletter", lab
    m = re.match(r"^Bluesky:\s*(.*?)\s*\(([^()]*)\)\s*$", src)
    if m:
        return f"Bluesky: {_clean_handle(m.group(1))}", "Bluesky", m.group(2)
    return src, "other", src


# ---------------------------------------------------------------- HN points

HN_POINTS_RE = re.compile(r"\s*\((\d+) points?\)\s*$")


def split_hn_points(title):
    m = HN_POINTS_RE.search(title or "")
    if not m:
        return title, None
    return title[: m.start()].rstrip(), int(m.group(1))


# ---------------------------------------------------------------- talk speakers

# Tokens that make a "name" look like an organisation, a product or a phrase rather than a person.
ORG_TOKENS = set("""
ai labs lab inc ltd llc gmbh corp co company group team google deepmind openai anthropic microsoft
meta amazon aws nvidia apple ibm intel cloudflare github gitlab vercel netflix linear stripe shopify
salesforce oracle databricks snowflake hugging face huggingface mistral cohere perplexity cursor
replit lovable cognition windsurf langchain llamaindex arize braintrust modal fal together fireworks
groq cerebras ramp notion figma canva uber airbnb spotify zapier datadog mongodb neo4j redis
pinecone weaviate qdrant chroma supabase neon temporal sourcegraph tessl augment factory warp
codex claude gpt gemini llama agent agents agentic model models code data cloud systems system
software engineering engineer research university institute foundation capital ventures partners
summit conference workshop panel keynote keynotes day livestream stream online fair world worlds
track session q&a ama fireside chat demo intro introduction opening closing remarks welcome
edition launch new credit generation security health bank financial ventures studio studios
network networks platform platforms intelligence learning machine vision voice search
""".split())
# Function words that never start or make up a person's name in these titles.
FUNCTION_WORDS = set("""
the a an of for to in on with how why what when where who your my our we you is are was be from by
at and or not no this that these those it its do does did can should would could vs via into over
under about beyond after before between without all any every some more most less than then so
just only also here there now new
""".split())
PARTICLES = {"de", "van", "der", "von", "da", "di", "la", "le", "del", "dos", "du", "bin", "al", "el", "ter", "ten"}
ROLE_WORDS = set("""
ceo cto coo cpo cfo cso ciso cvp vp svp evp founder co-founder cofounder head director engineer
researcher scientist staff principal senior sr lead partner pm president chief manager member
technical advisor architect developer advocate devrel gm product ml ai research distinguished
fellow general
""".split())


def _is_name_token(t):
    if not t or not t[0].isupper():
        return False
    if not all(ch.isalpha() or ch in "'’.-" for ch in t):
        return False
    if len(t) > 2 and t.replace(".", "").isupper():  # acronyms like AWS, CEO
        return False
    return True


def _is_person(s):
    """True when s looks like one person's name: 2 to 4 capitalised tokens, particles allowed."""
    s = norm_space(s)
    if not s or any(ch.isdigit() for ch in s) or any(ch in s for ch in "@/:?!\"()[]|#&+,"):
        return False
    toks = s.split(" ")
    # particles ('de', 'van') only count as particles inside a name, not first or last ('Al Chen')
    inner = set(range(1, len(toks) - 1))
    core = [t for k, t in enumerate(toks) if not (k in inner and t.lower() in PARTICLES)]
    if not (2 <= len(toks) <= 4) or len(core) < 2:
        return False
    for k, t in enumerate(toks):
        tl = t.lower()
        if k in inner and tl in PARTICLES:
            continue
        if not _is_name_token(t):
            return False
        if tl.strip(".") in ORG_TOKENS:
            return False
        if tl in FUNCTION_WORDS and k < len(toks) - 1:  # 'The Missing Manual' but 'Danielle An'
            return False
    return True


def _split_people(s):
    """'A B + C D' / 'A B & C D' / 'A B and C D' -> list of names, or None if any is not a name."""
    s = re.sub(r"^(?:&|\+|and)\s+", "", norm_space(s))
    parts = re.split(r"\s+(?:\+|&|and)\s+", s)
    if all(_is_person(p) for p in parts):
        return parts
    return None


def _is_role(s):
    toks = norm_space(s).lower().split(" ")
    return bool(toks) and toks[0] in ROLE_WORDS and len(toks) <= 6 and "," not in s


def _clean_org(s):
    s = norm_space(s).strip(" ,;.").lstrip("@").strip()
    if not s:
        return None
    s = re.sub(r"\s+@\s*", " at ", s)  # 'AI lead @ Notion'
    if " at " in s:  # 'ML Researcher at Morgan Stanley'
        s = s.rsplit(" at ", 1)[1]
    else:
        toks = s.split(" ")
        while len(toks) > 1 and toks[0].lower().strip(",") in ROLE_WORDS:  # 'CEO Arize'
            toks = toks[1:]
        s = " ".join(toks)
    s = s.strip(" ,;.")
    if not s or len(s) > 40 or len(s.split()) > 5:
        return None
    if re.search(r"(^|\s)(\+|w/|ft\.?)(\s|$)", s):
        return None
    # 'Weights & Biases' or 'Daily & Tavus' are fine; 'Linear & Gergely Orosz' mixes in a person
    mix = re.split(r"\s+(?:&|and)\s+", s)
    if len(mix) > 1 and any(_is_person(x) for x in mix):
        return None
    if s.lower() in FUNCTION_WORDS:
        return None
    return s


def _parse_tail(tail, known_first=None, known_orgs=None):
    """Parse 'Name, Org' / 'Name + Name, Org' / 'Name (Org), Name (Org)' / 'Name, Org & Name, Org'
    / 'Name, Role, Org' / 'Name'. Returns (speakers, org or None) or None when not confident."""
    tail = norm_space(tail).strip(" ,;")
    if not tail:
        return None
    # Name (Org), Name (Org)
    paren = re.findall(r"([^,()&+]+?)\s*\(([^()]+)\)", tail)
    if paren and re.sub(r"[^,()&+]+?\s*\([^()]+\)\s*(?:,|&|\+|and)?\s*", "", tail).strip() == "":
        names = [re.sub(r"^(?:&|\+|and)\s+", "", norm_space(n)) for n, _ in paren]
        if all(_is_person(n) for n in names):
            orgs = [o for o in (_clean_org(o) for _, o in paren) if o]
            uniq = list(dict.fromkeys(orgs))
            return names, (" / ".join(uniq) if uniq else None)
        return None
    # Name, Org & Name, Org
    pieces = re.split(r"\s+(?:&|\+)\s+", tail)
    if len(pieces) > 1 and all(p.count(",") == 1 for p in pieces):
        names, orgs = [], []
        for p in pieces:
            n, o = [x.strip() for x in p.split(",")]
            o = _clean_org(o)
            # 'Martin Harrysson, Shilpa Khatana & Prakhar Dixit, McKinsey': a name-like "org"
            # that is not a known org means this is a list of people, not name-org pairs.
            if not _is_person(n) or not o or (_is_person(o) and o not in (known_orgs or ())):
                names = None
                break
            names.append(n)
            orgs.append(o)
        if names:
            return names, " / ".join(dict.fromkeys(orgs))
    parts = [p.strip() for p in tail.split(",") if p.strip()]
    speakers = []
    i = 0
    while i < len(parts):
        ppl = _split_people(parts[i])
        if ppl is None:
            break
        speakers += ppl
        i += 1
    if not speakers:
        return None
    rest = parts[i:]
    # 'Adam Behrens, New Generation': the last name-like part is an org unless its first token is
    # a first name seen elsewhere at the head of a speaker list (and it is not a known org).
    if not rest and len(parts) >= 2 and known_first is not None:
        last = parts[-1]
        if last not in (known_orgs or set()) and last.split(" ")[0] in known_first:
            pass
        else:
            speakers = speakers[: len(speakers) - len(_split_people(last))]
            rest = [last]
            if not speakers:
                return None
    if not rest:
        return speakers, None
    if len(rest) > 1 and all(_is_role(r) for r in rest[:-1]):  # 'Luke Harries, Head of Growth, ElevenLabs'
        rest = rest[-1:]
    if len(rest) == 1:
        org = _clean_org(rest[0])
        if org is None:
            return None
        return speakers, org
    return None


# Event names inside talk titles ('AI Engineer World's Fair 2025 - Evals').
EVENT_RE = re.compile(r"\bAI Engineer (?:World[\u2019']s Fair|Summit|NYC|Europe|CODE|Miami|Paris|London)"
                      r"(?: \d{4})?(?: online)?\b|\bAIE(?: (?:CODE|Miami|NYC|Europe))?\b", re.I)


def _is_event(s):
    return EVENT_RE.sub("", s).strip(" -:|\u2013\u2014") == ""


SEP_RE = re.compile(r"\s+[\u2014\u2013]+\s*|[\u2014\u2013]+\s+|\s+-+\s+|\s+\|\s+")


def parse_talk(title, known_first=None, known_orgs=None):
    """Return dict(talk_title, speakers, org, how). speakers/org are None unless the parse is
    confident: the part after the last ' — ' / ' - ' / ' – ' (or the last ': ' when it reads
    'Name, Org') must read as person names, optionally with one org (or one org per person).
    A tail that is only a known org (seen in other confident parses) gives org without speakers."""
    t = norm_space(title)
    out = {"talk_title": t, "speakers": None, "org": None, "how": None}
    if not t:
        return out
    seps = list(SEP_RE.finditer(t))
    if seps:
        m = seps[-1]
        head, tail = t[: m.start()].strip(), t[m.end():].strip()
        if _is_event(head):  # 'AI Engineer World's Fair 2025 - Tiny Teams': the tail is the topic
            return out
        res = _parse_tail(tail, known_first, known_orgs)
        if res and head:
            out.update(talk_title=head, speakers=res[0], org=res[1], how="dash")
            return out
        w = re.search(r"\b(?:with|by|ft\.?|feat\.?)\s+(.+?)(?:\s+(?:of|from|at)\s+(.+))?$", tail)
        if w and head:
            ppl = _split_people(w.group(1))
            org = _clean_org(w.group(2)) if w.group(2) else None
            if ppl and (w.group(2) is None or org):
                out.update(talk_title=head, speakers=ppl, org=org, how="dash-with")
                return out
        if head and known_orgs and tail in known_orgs:
            out.update(talk_title=head, org=tail, how="dash-org")
            return out
    m = re.search(r"^(.*\S)\s*\(([^()]+)\)\s*$", t)
    if m and _split_people(m.group(2)):
        out.update(talk_title=m.group(1), speakers=_split_people(m.group(2)), how="paren")
        return out
    if ": " in t:
        head, tail = t.rsplit(": ", 1)
        if "," in tail:
            res = _parse_tail(tail, known_first, known_orgs)
            if res and res[1]:
                out.update(talk_title=head.strip(), speakers=res[0], org=res[1], how="colon")
                return out
        # 'Personal, Local, Private AI Agents: Soumith Chintala' (first name seen elsewhere)
        ppl = _split_people(tail)
        if ppl and known_first and ppl[0].split(" ")[0] in known_first:
            out.update(talk_title=head.strip(), speakers=ppl, how="colon")
            return out
        # 'Patrick Dougherty: How to Build AI Agents that Actually Work'
        head1, rest1 = t.split(": ", 1)
        ppl = _split_people(head1)
        if ppl and known_first and ppl[0].split(" ")[0] in known_first:
            out.update(talk_title=rest1.strip(), speakers=ppl, how="colon-head")
            return out
    m = re.search(r"^(.*?\bwith)\s+([^,]+),\s*(.+)$", t)
    if m:
        ppl = _split_people(m.group(2))
        org = _clean_org(m.group(3))
        if ppl and org:
            out.update(talk_title=t, speakers=ppl, org=org, how="with")
            return out
    return out


def parse_talks(titles):
    """Two passes: the first collects first names (head of a speaker list) and orgs from
    unambiguous parses; the second uses them to resolve 'Name, Name-or-Org' tails."""
    first = [parse_talk(t) for t in titles]
    known_first, known_orgs = set(), set()
    for p in first:
        if p["speakers"]:
            known_first.add(p["speakers"][0].split(" ")[0])
        if p["org"] and " / " not in p["org"]:
            known_orgs.add(p["org"])
    out = []
    for t in titles:
        p = parse_talk(t, known_first, known_orgs)
        # 'Ofer Vectara': a speaker-only parse whose last word is a known org is not confident
        if p["speakers"] and not p["org"] and p["speakers"][-1].split(" ")[-1] in known_orgs:
            p = {"talk_title": norm_space(t), "speakers": None, "org": None, "how": None}
        out.append(p)
    return out


def feature_title_talk(title, parsed=None):
    """Title text for TF-IDF: drop a short tail after the last dash even if the parse was not
    confident (names and orgs are noise for meaning). Keeps the full title when the tail is long."""
    p = parsed or parse_talk(title)
    if p["speakers"] or p["org"]:
        return p["talk_title"]
    t = norm_space(title)
    seps = list(SEP_RE.finditer(t))
    if seps:
        m = seps[-1]
        tail = t[m.end():]
        words = tail.split()
        # a short tail of capitalised words is names or orgs ('Quotient AI + Tavily'); a tail with
        # lower-case words is the topic ('Rishabh Garg, Tesla Optimus — Challenges in ...')
        if len(words) <= 6 and not any(w[0].islower() for w in words) and t[: m.start()].strip():
            return t[: m.start()].strip()
    return t


def bluesky_title(text, n=110):
    """A display title for a Bluesky post (they have none): its first line, cut at a word."""
    s = norm_space((text or "").split("\n")[0]) or norm_space(text)
    s = re.sub(r"\*\*|__", "", s)
    if len(s) <= n:
        return s
    cut = s[:n].rsplit(" ", 1)[0]
    return cut.rstrip(",;:.") + "..."


def is_bare_url(text):
    t = (text or "").strip()
    return bool(re.match(r"^https?://\S+$", t))


def dump(obj, name, indent=None):
    DERIVED.mkdir(parents=True, exist_ok=True)
    path = DERIVED / name
    with open(path, "w") as f:
        if indent:
            json.dump(obj, f, ensure_ascii=False, indent=indent)
        else:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    return path
