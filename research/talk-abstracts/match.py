"""Match the official session abstracts in raw/ to the corpus talks. Reads only; writes only in this folder.

    python3 research/talk-abstracts/match.py

Writes:
  sessions.jsonl     every session parsed from raw/ (event, title, speakers, abstract, source_url, video id if any)
  abstracts.jsonl    one row per matched corpus talk: id, abstract, source_url, method, score, session title
  coverage.json      per event: talks in corpus, matched, coverage %, by method
  unmatched.json     corpus talks with no match (with the best candidate and why it was refused),
                     and sessions with an abstract that matched no corpus talk
  compare.json       per matched talk: words in the abstract vs words in the YouTube description (corpus text)

Matching, per corpus talk, within its own event's sessions (no guessing; a doubtful match stays unmatched):
  video_id          the session record carries the talk's YouTube id (AI Engineer Summit 2025, Hatch)
  title+speaker     normalised titles equal, and a speaker agrees (or the corpus has no speaker to check)
  fuzzy+speaker     title similarity >= 0.72 and a speaker agrees, best by a margin of 0.08
  speaker+title     the speaker (first and last name) has one session in the event, title similarity >= 0.45,
                    or a clear best (margin 0.15) among that speaker's sessions (YouTube retitles talks)
  fuzzy_title       title similarity >= 0.92 with no speaker to check, unique (margin 0.1)
  content+speaker   >= 30% of the abstract's word 3-grams appear in the YouTube description, speaker agrees, margin 0.15
  content           >= 60% of the abstract's 3-grams in the description, margin 0.3, no speaker disagreement
  speaker+topic     (weakest) the speaker's only session in the event, and the IDF-weighted word cosine between
                    title+description and title+abstract >= 0.2. Kept, but marked: filter it out for strict use.
Each row carries confidence: high (video_id, title, title+speaker, fuzzy+speaker, content, content+speaker),
medium (speaker+title, fuzzy_title), low (speaker+topic).
A session matched to two corpus talks keeps the better one only when the scores differ; equal scores drop both.
"""
import difflib, functools, html, json, math, re, unicodedata
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
ROOT = HERE.parents[1]
CORPUS = ROOT / "corpus/items.jsonl"


def off_limits():
    """The maintainer's exclude list: one regex per line in the gitignored areas/ai-discourse/exclude_orgs.local.txt,
    the file scripts/corpus/build_corpus.py reads (format in exclude_orgs.example.txt). The file must exist, so a run
    never writes sessions without the list by accident; an empty file excludes nothing. Case is ignored here."""
    f = ROOT / "areas/ai-discourse/exclude_orgs.local.txt"
    if not f.exists():
        raise SystemExit(f"{f.relative_to(ROOT)} is missing: copy areas/ai-discourse/exclude_orgs.example.txt to it "
                         "(it may stay empty)")
    pats = [l.strip() for l in f.read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")]
    return re.compile("|".join(pats), re.I) if pats else re.compile(r"(?!)")


OFF_LIMITS = off_limits()


# ------------------------------------------------------------------ helpers
@functools.lru_cache(maxsize=None)
def norm(s):
    s = unicodedata.normalize("NFKD", html.unescape(s or "")).encode("ascii", "ignore").decode().lower()
    s = s.replace("&", " and ")
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def surnames(names):
    out = set()
    for n in names or []:
        p = norm(re.sub(r"\(.*?\)", "", n)).split()
        if p:
            out.add(p[-1])
            if len(p) > 1:
                out.add(p[0])  # first names catch "swyx"-style single names and reordered names
    return {x for x in out if len(x) > 1}


def speaker_agrees(a, b):
    """True when some name token of a is equal or close (typo) to one of b, using last names first."""
    la = {norm(n).split()[-1] for n in a or [] if norm(n)}
    lb = {norm(n).split()[-1] for n in b or [] if norm(n)}
    for x in la:
        for y in lb:
            if x == y or (len(x) > 4 and difflib.SequenceMatcher(None, x, y).ratio() >= 0.85):
                return True
    # single-name speakers ("swyx") and reversed order
    fa, fb = surnames(a), surnames(b)
    return bool({x for x in fa if len(x) > 3} & {y for y in fb if len(y) > 3} and (len(a) == 1 or len(b) == 1)
                and any(len(norm(n).split()) == 1 for n in list(a) + list(b)))


STOP = set("a an and the of to for in on with at by from is are your you how we our ai".split())


def full_name_agrees(a, b):
    """True when one person appears in both lists by first and last name (a small typo allowed)."""
    def parts(n):
        p = norm(re.sub(r"\(.*?\)", "", n or "")).split()
        return (p[0], p[-1]) if len(p) > 1 else None
    close = lambda x, y: x == y or (len(x) > 4 and difflib.SequenceMatcher(None, x, y).ratio() >= 0.85)
    for x in filter(None, map(parts, a or [])):
        for y in filter(None, map(parts, b or [])):
            if close(x[1], y[1]) and (close(x[0], y[0]) or x[0][0] == y[0][0] and min(len(x[0]), len(y[0])) <= 2):
                return True
    return False


@functools.lru_cache(maxsize=None)
def tsim(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return 0.0
    ta, tb = set(a.split()), set(b.split())
    j = len(ta & tb) / len(ta | tb)
    # character similarity only when the titles share a word (keeps 1,539 x 500 comparisons quick)
    r = difflib.SequenceMatcher(None, a, b).ratio() if (ta & tb) - STOP else 0.0
    # containment: YouTube titles often drop or add a subtitle
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    c = 0.9 if len(short) >= 18 and short in long_ else 0.0
    return round(max(r, j, c), 3)


def text_of_blocks(blocks):
    """Sanity portable text -> plain text."""
    out = []
    for b in blocks or []:
        if isinstance(b, dict) and b.get("_type") == "block":
            out.append("".join(c.get("text", "") for c in b.get("children", [])))
    return "\n\n".join(x for x in out if x.strip())


def clean(s):
    s = html.unescape(s or "").replace("\r\n", "\n")
    s = re.sub(r"<br\s*/?>", "\n", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"[ \t]+", " ", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def yt_id(s):
    m = re.search(r"(?:youtube\.com/(?:watch\?v=|embed/)|youtu\.be/)([A-Za-z0-9_-]{11})", s or "")
    return m.group(1) if m else None


def words(s):
    return len(re.findall(r"\w+", s or ""))


# ------------------------------------------------------------------ parsers: each yields session dicts
def S(event, title, speakers, abstract, source_url, video=None, kind=None):
    return {"event": event, "title": clean(title), "speakers": [clean(x) for x in speakers if x],
            "abstract": clean(abstract), "source_url": source_url, "video": video, "kind": kind}


def next_data(path):
    t = (RAW / path).read_text()
    return json.loads(re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', t, re.S).group(1))["props"]["pageProps"]


def aie_sessions():
    for key, f, url in [("europe2026", "sessions_europe_2026.json", "https://ai.engineer/europe/2026/sessions.json"),
                        ("code2026", "sessions_code_2026.json", "https://ai.engineer/code/2026/sessions.json"),
                        ("wf2026", "sessions_worldsfair_2026.json", "https://ai.engineer/worldsfair/2026/sessions.json")]:
        for s in json.loads((RAW / "aie" / f).read_text())["sessions"]:
            yield S(key, s["title"], s.get("speakers") or [], s.get("description"), url, kind=s.get("type"))
    for s in json.loads((RAW / "aie/sessions_worldsfair_2025.json").read_text()):
        sp = [x.strip() for x in (s.get("Speakers") or "").split(",")]
        yield S("wf2025", s["Title"], sp, s.get("Description"), "https://ai.engineer/sessions-speakers-details.json",
                kind=s.get("Session Format"))
    p = RAW / "aie/sessionize_worldsfair_2025_all.json"
    if p.exists() and p.stat().st_size:
        d = json.loads(p.read_text())
        groups = d if isinstance(d, list) else [d]
        for g in groups:
            names = {x["id"]: x.get("fullName") for x in g.get("speakers", [])}
            for s in g.get("sessions", []):
                sp = [names.get(x) if isinstance(x, str) else x.get("name") for x in s.get("speakers", [])]
                yield S("wf2025", s["title"], sp, s.get("description"), "https://sessionize.com/api/v2/w3hd2z8a/view/All",
                        kind="sessionize")
    for s in next_data("aie/schedule_nyc_2026.html")["sessions"]:
        yield S("nyc2026", s["title"], [x.get("name") for x in s.get("speakers", [])], s.get("description"),
                "https://ai.engineer/nyc/2026/schedule", kind=s.get("type"))
    for s in next_data("aie/schedule_summit_2025.html")["sessionEvents"]:
        sp = [x.get("attributes", {}).get("name") for x in s.get("presenters", [])]
        yield S("summit2025", s["title"], sp, s.get("about") or s.get("description"),
                "https://ai.engineer/summit/2025/schedule", video=yt_id(s.get("recordingLink")), kind=s.get("type"))
    yield from code2025()


def js_str(s):
    s = s.replace("\\'", "'")
    s = re.sub(r"\\x([0-9a-fA-F]{2})", r"\\u00\1", s)
    try:
        return json.loads('"' + s + '"')
    except Exception:
        return s


def code2025():
    seen = set()
    for f in sorted((RAW / "aie/code2025_chunks").glob("*.js")):
        t = f.read_text()
        for block in re.split(r'(?=\{id:"(?:session|workshop)-)', t)[1:]:
            block = block[:20000]
            nxt = re.search(r'\{id:"(?:session|workshop)-', block[5:])
            if nxt:
                block = block[:nxt.start() + 5]
            m = re.search(r'title:"((?:[^"\\]|\\.)*)"', block)
            if not m:
                continue
            title = js_str(m.group(1))
            a = re.search(r'about:"((?:[^"\\]|\\.)*)"', block)
            names = [js_str(x) for x in re.findall(r'(?<!data:\{)attributes:\{name:"((?:[^"\\]|\\.)*)"', block)]
            rec = re.search(r'recordingLink:"([^"]*)"', block)
            k = (title, tuple(names))
            if k in seen:
                continue
            seen.add(k)
            yield S("code2025", title, names, js_str(a.group(1)) if a else "",
                    "https://ai.engineer/code/2025/schedule", video=yt_id(rec.group(1)) if rec else None)


def rsc_objects(text, must):
    """Decode Next.js flight strings in a page and yield the JSON objects that hold all keys in `must`."""
    parts = []
    for m in re.finditer(r'self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)', text):
        try:
            parts.append(json.loads('"' + m.group(1) + '"'))
        except Exception:
            pass
    blob = "".join(parts)
    dec = json.JSONDecoder()
    end = 0
    for m in re.finditer(r'\{"_id":"', blob):
        if m.start() < end:  # inside an object already decoded
            continue
        try:
            o, end = dec.raw_decode(blob, m.start())
        except Exception:
            continue
        stack = [o]
        while stack:
            x = stack.pop()
            if isinstance(x, dict):
                if all(k in x for k in must):
                    yield x
                stack.extend(x.values())
            elif isinstance(x, list):
                stack.extend(x)


def figma_talk(o, event, url):
    d = o.get("description")
    d = text_of_blocks(d) if isinstance(d, list) else (d or "")
    sp = [x.get("name") for x in o.get("speakers") or [] if isinstance(x, dict)]
    return S(event, o.get("title") or "", sp, d, url, kind=o.get("_type"))


def figma_sessions():
    seen = set()

    def emit(s):
        k = (s["event"], norm(s["title"]), s["abstract"][:80])
        if s["abstract"] and k not in seen:
            seen.add(k)
            return s

    p = RAW / "figma/wb_sf2026_agenda.txt"
    url26 = "https://web.archive.org/web/20260811/https://config.figma.com/san-francisco/agenda/"
    for o in rsc_objects(p.read_text(), ("title", "description")):
        s = emit(figma_talk(o, "config2026", url26))
        if s:
            yield s
    for sub, event in [("sf2025_session", "config2025"), ("london2025_session", "config2025london"),
                       ("india2026_session", "india2026")]:
        for f in sorted((RAW / "figma" / sub).glob("*.html")) if (RAW / "figma" / sub).exists() else []:
            host = {"sf2025_session": "san-francisco", "london2025_session": "london", "india2026_session": "india"}[sub]
            url = f"https://web.archive.org/web/2025/https://config.figma.com/{host}/session/{f.stem}/"
            for o in rsc_objects(f.read_text(), ("title", "description")):
                s = emit(figma_talk(o, event, url))
                if s:
                    yield s
    for name, event in [("sf2025", "config2025"), ("london2025", "config2025london"), ("india2026", "india2026")]:
        p = RAW / f"figma/wb_{name}_speakers.html"
        if p.exists():
            host = {"sf2025": "san-francisco", "london2025": "london", "india2026": "india"}[name]
            url = f"https://web.archive.org/web/{'2026' if '2026' in name else '2025'}/https://config.figma.com/{host}/speakers/"
            for o in rsc_objects(p.read_text(), ("title", "description")):
                s = emit(figma_talk(o, event, url))
                if s:
                    yield s


def hatch_sessions():
    for f in sorted((RAW / "hatch/vault").glob("*.html")):
        t = f.read_text()
        year = f.name[:4]
        for blob in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
            g = json.loads(blob)
            nodes = g.get("@graph", [g])
            people = {n["@id"]: n.get("name") for n in nodes if n.get("@type") == "Person"}
            for n in nodes:
                if n.get("@type") in ("CreativeWork", "VideoObject"):
                    sp = [people.get(c.get("@id")) for c in n.get("creator", [])]
                    yield S(f"hatch{year}", n.get("name"), sp, n.get("description"), n.get("url"),
                            video=yt_id(n.get("embedUrl") or "") or yt_id(t), kind=n.get("@type"))


# ------------------------------------------------------------------ corpus
EVENT_OF = {
    "AI Engineer World's Fair 2026": ["wf2026"], "AI Engineer World's Fair 2026 online": ["wf2026"],
    "AI Engineer World's Fair 2025": ["wf2025"], "AI Engineer Europe 2026": ["europe2026"],
    "AI Engineer NYC 2026": ["nyc2026"], "AI Engineer Summit NY 2025": ["summit2025"],
    "AI Engineer CODE 2026": ["code2026"], "AI Engineer CODE 2025 online": ["code2025"],
    "Figma Config: Config 2025": ["config2025", "config2025london"], "Figma Config: Config 2026": ["config2026"],
    "Figma Config: Config India 2026": ["india2026"], "Figma Config: Schema 2025": ["schema2025"],
    "Hatch: Hatch 2025": ["hatch2025"], "Hatch: Hatch 2026": ["hatch2026"],
}
# the event the AI Engineer talk library gives a recording (by its YouTube id); used to add a second pool when it
# differs from the corpus label
LIB_EVENT = {
    "AI Engineer World's Fair 2026": "wf2026", "worldsfair-2026-online-track": "wf2026",
    "AI Engineer World's Fair 2025": "wf2025", "AI Engineer Europe 2026": "europe2026",
    "AI Engineer New York 2026": "nyc2026", "AI Engineer NYC 2026 Online Talks": "nyc2026",
    "AI Engineer Summit 2025": "summit2025", "summit-2025": "summit2025",
    "AI Engineer Code Summit 2026": "code2026", "AI Engineer Code 2025": "code2025",
}


def corpus_talks():
    out = []
    aie_lib = {}
    p = RAW / "aie/talks.json"
    if p.exists():
        for r in json.loads(p.read_text()):
            aie_lib[r["videoId"]] = r
    for line in open(CORPUS):
        d = json.loads(line)
        if d.get("lens") != "talks":
            continue
        sp = d.get("speakers")
        sp = sp if isinstance(sp, list) else []
        vid = yt_id(d.get("url"))
        lib = aie_lib.get(vid)
        if not sp and lib:  # the AI Engineer library names the speakers of the recording
            sp = [x["name"] for x in lib.get("speakers") or []]
        out.append({"id": d["id"], "source": d["source"], "title": d.get("title") or "", "raw_title": d.get("raw_title") or "",
                    "speakers": sp, "org": d.get("org"), "video": vid, "text": d.get("text") or "",
                    "lib_event": lib.get("event") if lib else None})
    return out


# ------------------------------------------------------------------ matching
@functools.lru_cache(maxsize=None)
def shingles(s, n=3):
    w = norm(s).split()
    return frozenset(tuple(w[i:i + n]) for i in range(len(w) - n + 1))


def content_overlap(abstract, text):
    """Share of the abstract's word 3-grams that also occur in the YouTube description (0 to 1)."""
    a, b = shingles(abstract), shingles(text)
    return round(len(a & b) / len(a), 3) if len(a) >= 8 and b else 0.0


IDF = {}


def build_idf(texts):
    df = Counter(w for x in texts for w in set(norm(x).split()))
    IDF.update({w: math.log(len(texts) / n) for w, n in df.items()})


@functools.lru_cache(maxsize=None)
def tvec(txt):
    c = Counter(w for w in norm(txt).split() if w not in STOP and len(w) > 2)
    v = {w: (1 + math.log(n)) * IDF.get(w, 0.0) for w, n in c.items()}
    z = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {w: x / z for w, x in v.items()}


def topic_sim(a, b):
    """IDF-weighted cosine of the words in two texts (0 to 1). Random pairs: 99% below 0.08; a talk against the
    closest wrong session of its own event: 90% below 0.15 (measured on title+speaker matches, see notes.md)."""
    va, vb = tvec(a), tvec(b)
    return round(sum(x * vb.get(w, 0.0) for w, x in va.items()), 3)


def best_match(t, pool):
    """Return (session, method, score, note) or (None, None, best_score, why)."""
    if t["video"]:
        hits = [s for s in pool if s["video"] == t["video"]]
        if len(hits) == 1:
            return hits[0], "video_id", 1.0, ""
    titles = [x for x in (t["title"], t["raw_title"]) if x]
    scored = []
    for s in pool:
        sim = max(tsim(x, s["title"]) for x in titles) if titles else 0.0
        has_sp = bool(t["speakers"]) and bool(s["speakers"])
        agree = has_sp and speaker_agrees(t["speakers"], s["speakers"])
        if not t["speakers"] and s["speakers"]:  # a session speaker named in the YouTube title counts
            raw = norm(t["raw_title"] + " " + t["title"])
            agree = any(norm(n) and norm(n) in raw for n in s["speakers"])
            has_sp = agree
        full = agree and (not t["speakers"] or full_name_agrees(t["speakers"], s["speakers"]))
        cont = content_overlap(s["abstract"], t["text"]) if s["abstract"] else 0.0
        scored.append((sim, agree, has_sp, s, full, cont))
    if not scored:
        return None, None, 0.0, "no official sessions found for this event"
    scored.sort(key=lambda x: (-x[0], not x[1]))
    sim, agree, has_sp, s, _full, _c = scored[0]
    second = scored[1][0] if len(scored) > 1 else 0.0
    if sim >= 0.999 and (agree or not has_sp):
        if not has_sp and second >= 0.999:
            return None, None, sim, "two sessions with this title, no speaker to tell them apart"
        return s, "title+speaker" if agree else "title", 1.0, ""
    if sim >= 0.72 and agree and sim - max((x[0] for x in scored[1:] if x[1]), default=0) >= 0.08:
        return s, "fuzzy+speaker", sim, ""
    if sim >= 0.92 and not has_sp and sim - second >= 0.1:
        return s, "fuzzy_title", sim, ""
    # retitled on YouTube: the description repeats the abstract, and the speaker agrees (or the overlap is large)
    byc = sorted(scored, key=lambda x: -x[5])
    c1 = byc[0]
    c2 = byc[1][5] if len(byc) > 1 else 0.0
    if c1[5] >= 0.3 and c1[4] and c1[5] - c2 >= 0.15:
        return c1[3], "content+speaker", c1[5], ""
    if c1[5] >= 0.6 and c1[5] - c2 >= 0.3 and not (c1[2] and not c1[1]):
        return c1[3], "content", c1[5], ""
    # retitled: the speaker's (first and last name) only session in the event, with some overlap in the title
    mine = [x for x in scored if x[4]]
    if len(mine) == 1 and mine[0][0] >= 0.45:
        return mine[0][3], "speaker+title", mine[0][0], ""
    if len(mine) > 1 and mine[0][0] >= 0.45 and mine[0][0] - mine[1][0] >= 0.15:
        return mine[0][3], "speaker+title", mine[0][0], ""
    # retitled and rewritten: the speaker's only session here, and the two texts are about the same thing
    if len(mine) == 1 and mine[0][3]["abstract"]:
        ts = topic_sim(t["title"] + " " + t["text"], mine[0][3]["title"] + " " + mine[0][3]["abstract"])
        if ts >= 0.2:
            return mine[0][3], "speaker+topic", ts, ""
    why = (f"best title '{s['title'][:70]}' sim {sim} speaker {'yes' if agree else ('no' if has_sp else 'unknown')}; "
           f"speaker has {len(mine)} session(s) here; best text overlap {c1[5]}")
    return None, None, sim, why


def main():
    sessions = list(aie_sessions()) + list(figma_sessions()) + list(hatch_sessions())
    sessions = [s for s in sessions if not OFF_LIMITS.search(json.dumps(s))]
    with open(HERE / "sessions.jsonl", "w") as f:
        for s in sessions:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    # one session per (event, title): the World's Fair 2025 sessions come from two files, and Figma pages repeat
    # talks; keep the copy with the longest abstract (the site's own file first on a tie)
    uniq = {}
    for s in sessions:
        k = (s["event"], norm(s["title"]))
        if k not in uniq or len(s["abstract"]) > len(uniq[k]["abstract"]):
            uniq[k] = s
    sessions = list(uniq.values())
    by_event = defaultdict(list)
    for s in sessions:
        by_event[s["event"]].append(s)

    build_idf([s["title"] + " " + s["abstract"] for s in sessions] + [t["title"] + " " + t["text"] for t in corpus_talks()])
    talks = [t for t in corpus_talks() if not OFF_LIMITS.search(t["title"] + t["raw_title"] + str(t["org"]) + str(t["speakers"]) + t["text"])]
    results, refused, noabs = {}, [], {}
    for t in talks:
        events = list(EVENT_OF.get(t["source"], []))
        le = LIB_EVENT.get(t["lib_event"])
        if le and le not in events:
            events.append(le)
        pool = [s for e in events for s in by_event[e]]
        s, method, score, why = best_match(t, pool)
        if s and not s["abstract"]:  # the same session from a second source may carry the abstract
            twin = [x for x in pool if x["abstract"] and norm(x["title"]) == norm(s["title"]) and x["event"] == s["event"]]
            if len(twin) == 1:
                s = twin[0]
        if s and s["abstract"]:
            if s["event"] not in EVENT_OF.get(t["source"], []):
                method += f" (event from AI Engineer library: {s['event']})"
            results[t["id"]] = (t, s, method, score)
        elif s:
            noabs[t["id"]] = {"id": t["id"], "source": t["source"], "title": t["title"], "session_title": s["title"],
                              "session_event": s["event"], "match_method": method, "score": score}
        else:
            refused.append({"id": t["id"], "source": t["source"], "title": t["title"], "speakers": t["speakers"],
                            "lib_event": t["lib_event"], "best_score": score, "why": why})

    # one session, one talk: keep the clearly better claim, drop ties
    claim = defaultdict(list)
    for tid, (t, s, m, sc) in results.items():
        claim[id(s)].append(tid)
    for tids in claim.values():
        if len(tids) > 1:
            tids.sort(key=lambda x: -results[x][3])
            keep = tids[0] if results[tids[0]][3] > results[tids[1]][3] else None
            for x in tids:
                if x != keep:
                    t, s, m, sc = results.pop(x)
                    refused.append({"id": x, "source": t["source"], "title": t["title"], "speakers": t["speakers"],
                                    "lib_event": t["lib_event"], "best_score": sc,
                                    "why": f"session '{s['title'][:60]}' also claimed by {tids}"})

    rows = []
    for tid, (t, s, m, sc) in sorted(results.items(), key=lambda x: (x[0][0], int(re.sub(r"\D", "", x[0]) or 0))):
        base = m.split(" (")[0]
        conf = "low" if base == "speaker+topic" else "medium" if base in ("speaker+title", "fuzzy_title") else "high"
        rows.append({"id": tid, "abstract": s["abstract"], "source_url": s["source_url"], "match_method": m,
                     "score": sc, "confidence": conf, "session_title": s["title"], "session_speakers": s["speakers"],
                     "session_event": s["event"]})
    with open(HERE / "abstracts.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    cov = {}
    for src in sorted({t["source"] for t in talks}):
        n = [t for t in talks if t["source"] == src]
        m = [r for r in rows if results[r["id"]][0]["source"] == src]
        na = [x for x in noabs.values() if x["source"] == src]
        cov[src] = {"talks_in_corpus": len(n), "matched": len(m), "coverage_pct": round(100 * len(m) / len(n), 1),
                    "session_found_without_abstract": len(na), "not_found": len(n) - len(m) - len(na),
                    "by_method": dict(Counter(r["match_method"].split(" (")[0] for r in m)),
                    "by_confidence": dict(Counter(r["confidence"] for r in m)),
                    "official_sessions": sum(len(by_event[e]) for e in EVENT_OF.get(src, [])),
                    "official_sessions_with_abstract": sum(1 for e in EVENT_OF.get(src, []) for s in by_event[e] if s["abstract"])}
    tot_n, tot_m = len(talks), len(rows)
    cov["_all"] = {"talks_in_corpus": tot_n, "matched": tot_m, "coverage_pct": round(100 * tot_m / tot_n, 1),
                   "session_found_without_abstract": len(noabs), "not_found": tot_n - tot_m - len(noabs),
                   "skipped_off_limits": len(corpus_talks()) - tot_n}
    (HERE / "coverage.json").write_text(json.dumps(cov, indent=1, ensure_ascii=False) + "\n")

    used = {id(results[r["id"]][1]) for r in rows}
    orphan = [{"event": s["event"], "title": s["title"], "speakers": s["speakers"], "kind": s["kind"]}
              for e in by_event for s in by_event[e] if s["abstract"] and id(s) not in used]
    (HERE / "unmatched.json").write_text(json.dumps({
        "corpus_talks_not_found": sorted(refused, key=lambda x: x["source"]),
        "corpus_talks_session_without_abstract": sorted(noabs.values(), key=lambda x: x["source"]),
        "sessions_with_abstract_not_in_corpus": orphan}, indent=1, ensure_ascii=False) + "\n")

    comp = []
    for r in rows:
        t = results[r["id"]][0]
        comp.append({"id": r["id"], "source": t["source"], "title": t["title"], "abstract_words": words(r["abstract"]),
                     "youtube_text_words": words(t["text"]), "abstract_in_youtube_text": content_overlap(r["abstract"], t["text"])})
    (HERE / "compare.json").write_text(json.dumps(comp, indent=0, ensure_ascii=False) + "\n")
    for k, v in cov.items():
        print(f"{k:38s} {v['matched']:4d}/{v['talks_in_corpus']:4d} {v['coverage_pct']:5.1f}%  noabs {v['session_found_without_abstract']:3d}  {v.get('by_method', '')}")


if __name__ == "__main__":
    main()
