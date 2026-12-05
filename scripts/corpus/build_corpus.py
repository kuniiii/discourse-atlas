"""Build corpus/items.jsonl: every item of the atlas in one list, from corpus/raw/ and the frozen round-1 seed
(areas/ai-discourse/labels/seed-2026-11-30.jsonl, made from data/derived/ by freeze_seed.py on 5 Dec 2026).

What it adds to the round-1 seed: all UIST main-track papers 2025-2026 (Semantic Scholar), full abstracts
for venue and arXiv papers (the source files cut them at 700 characters), Y Combinator companies from the 2025 and
2026 batches, a track field for venue papers (main or companion, from the DOI prefix), and an AI flag computed by
code from a fixed word list on every item. Old theme and current ids are kept as an overlay (grouped by a model).

  .venv/bin/python scripts/corpus/build_corpus.py               # writes corpus/items.jsonl, work/dropped-not-ai.jsonl
  .venv/bin/python scripts/corpus/build_corpus.py --out PATH    # writes PATH and PATH.dropped-not-ai.jsonl instead
Options: --no-jev builds without the committed Jev answers (the word rule alone decides about AI; the corpus and the map
will differ); --allow-missing-raw builds when raw HN, arXiv or venue files are missing (the inherited samples stay).
Needs areas/ai-discourse/exclude_orgs.local.txt (see exclude_orgs.example.txt; it may be empty).
"""
import json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
import window  # noqa: E402  the corpus window (area.yaml): HN stories and venue papers after its end are left out
sys.path.insert(0, os.path.join(ROOT, "scripts"))
RAW = os.path.join(ROOT, "corpus", "raw")
LABELS = paths.LABELS  # committed model and human answers (pipeline/DESIGN.md step 2)
SEED = os.path.join(LABELS, "seed-2026-11-30.jsonl")  # the round-1 seed, frozen (freeze_seed.py); replaces data/derived
EXCLUDE = os.path.join(paths.AREA, "exclude_orgs.local.txt")


def exclude_orgs():
    """The maintainer's organisation exclusion list: one regex per line in a gitignored local file (case flags inline).
    The file must exist, so a build never runs without the list by accident; an empty file excludes nothing."""
    if not os.path.exists(EXCLUDE):
        sys.exit(f"{EXCLUDE} is missing: copy {paths.rel(paths.AREA)}/exclude_orgs.example.txt to it (it may stay empty)")
    pats = [l.strip() for l in open(EXCLUDE) if l.strip() and not l.lstrip().startswith("#")]
    return re.compile("|".join(pats)) if pats else None

# DOI proceedings prefixes, container titles checked on Crossref on 1 Dec 2026.
TRACK = {"3708557": "companion", "3742414": "companion", "3715668": "companion", "3802974": "companion",
         "3746058": "adjunct", "3830397": "adjunct",
         "3708359": "main", "3742413": "main", "3715336": "main", "3800645": "main", "3746059": "main",
         "3830398": "main", "3706598": "main", "3772318": "main", "3698061": "main", "3803784": "main"}
VENUE = {"CHI": "CHI", "UIST": "UIST", "IUI": "IUI", "DIS": "DIS", "C&C": "C&C", "PACM HCI": "PACM HCI", "arXiv": "arXiv cs.HC"}

# AI flag: a fixed list, matched case-insensitively on title + text (abbreviations case-sensitively).
AI_WORDS = re.compile(r"\b(artificial intelligence|machine[- ]learning|deep[- ]learning|neural networks?|large language models?|"
                      r"language models?|foundation models?|vision[- ]language|generative|gen-?ai|chat-?bots?|chatgpt|gpt-?\d*\w*|claude|gemini|"
                      r"copilots?|agentic|ai[- ]agents?|llm[- ]agents?|conversational agents?|autonomous agents?|coding agents?|"
                      r"diffusion models?|text-to-(image|video|speech|3d|music)|retrieval[- ]augmented|reinforcement learning|"
                      r"computer vision|transformers?-based|prompt(ing)? (engineering|an? llm|the model)|human-ai|ai-(assisted|powered|driven|generated|based|mediated|enabled|infused)|"
                      r"multimodal models?|speech recognition|natural language processing|embeddings?|fine-?tun\w+|inference|agents?|"
                      r"openai|anthropic|deepmind|mistral|deepseek|llama|qwen|codex|sora|midjourney|hugging ?face|perplexity|grok|xai|"
                      r"vibe[- ]coding|cursor ide|claude code|model context protocol|superintelligence|alignment research)\b", re.I)
AI_ABBR = re.compile(r"\b(AI|A\.I\.|LLMs?|VLMs?|MLLMs?|GenAI|NLP|RAG|ML|GPT|AGI|MCP)\b")


# Words that also have non-AI meanings in HCI (haptic embedding, statistical inference, a software agent)
# count only with a second, different signal.
WEAK = re.compile(r"^(embeddings?|inference|agents?|transformers?-based|fine-?tun\w+|computer vision|speech recognition)$", re.I)


def ai_flag(*texts):
    s = " ".join(t for t in texts if t)
    hits = [m.group(0).lower() for m in AI_WORDS.finditer(s)] + [m.group(0) for m in AI_ABBR.finditer(s)]
    c = collections.Counter(hits)
    strong = [w for w in c if not WEAK.match(w)]
    return bool(strong) or len(c) >= 2, [w for w, _ in c.most_common(5)]


TAIL_SEP = re.compile(r"\s+(?:\u2014|\u2013|-)\s+")


def strip_talk_tail(title):
    """Drop a trailing attribution ("... \u2014 swyx", "... \u2014 Druid AI", "... - Braintrust & Trainline") that the
    speaker parser did not catch. Keeps tails that read as a topic or end in ? or !; when the head is the event
    name ("AI Engineer World's Fair 2025 - Evals") the tail is the topic and the head goes instead."""
    parts = TAIL_SEP.split(title)
    if len(parts) < 2:
        return title
    head, tail = " ".join(parts[:-1]).strip(), parts[-1].strip()
    toks = [t.strip(",.:()") for t in tail.split()]
    namey = sum(1 for t in toks if t[:1].isupper() or t in ("&", "+") or t.lower() in ("swyx",) or re.search(r"\.\w", t))
    attribution = re.search(r",| w/ | aka |@\w", tail) or (re.search(r"&", tail) and len(toks) <= 6) or (len(toks) <= 5 and namey / max(1, len(toks)) >= 0.7)
    if re.match(r"^AI Engineer\b", head) and not re.search(r",", tail):
        return tail
    if tail.endswith(("?", "!")) or len(head.split()) < 3:
        return title
    return head if attribution else title


def period(d):
    y, m = d[:4], int(d[5:7])
    return f"{y}-H{1 if m <= 6 else 2}", f"{y}-Q{(m - 1) // 3 + 1}"


def doi_of(url):
    """The DOI in a doi.org link, lower case, without sentence punctuation stuck to its end ("...3713000." or an
    unbalanced closing bracket)."""
    m = re.search(r"doi\.org/(10\.\d+/\S+)", url or "", re.I)
    if not m:
        return None
    d = m.group(1).lower()
    while d and (d[-1] in ".,;:" or (d[-1] == ")" and d.count(")") > d.count("("))):
        d = d[:-1]
    return d


# History (maintainer decision, 1 Dec 2026): Hacker News and arXiv cs.HC are taken whole over the
# corpus window by one rule each, replacing the 90- and 120-day samples inherited from data/. About AI is decided later
# by the same flag as every item. Existing ids stay with their story or paper; new ones get H (stories) and A (papers).
ARXIV_PRIMARY_ONLY = True      # only papers filed under cs.HC first (the venue-like rule; cross-lists stay in raw)
CAP = 1500                     # in pooled views (map fit, phrase floor, currents) arXiv and HN count as at most this many items


def add_history(out, stats):
    import glob
    hn_files = sorted(glob.glob(os.path.join(RAW, "hn", "*.json")))
    ax_files = sorted(glob.glob(os.path.join(RAW, "arxiv-hc", "*.json")))
    if not hn_files or not ax_files:
        if "--allow-missing-raw" not in sys.argv:
            sys.exit("corpus/raw/hn or corpus/raw/arxiv-hc is empty: fetch them (fetch_history.py hn, arxiv), or pass "
                     "--allow-missing-raw to keep the inherited samples (the corpus will differ)")
        print("warning: raw HN or arXiv files missing; kept the inherited samples")
        stats["history"] = "raw files missing; kept the inherited samples"
        return
    from window import months   # every month of the window must be on disk, or the corpus has a hole
    want = {f"{y}-{m:02d}.json" for y, m in months()}
    for name, files in (("hn", hn_files), ("arxiv-hc", ax_files)):
        gap = sorted(want - {os.path.basename(f) for f in files})
        if gap and "--allow-missing-raw" not in sys.argv:
            sys.exit(f"corpus/raw/{name} lacks months {gap}: run fetch_history.py, or pass --allow-missing-raw")
    old_hn = {r["url"].rsplit("=", 1)[-1]: r for r in out if r.get("source_group") == "Hacker News"}
    old_ax = {re.sub(r"v\d+$", "", r["url"].rsplit("/abs/", 1)[-1]): r for r in out if r.get("venue") == "arXiv cs.HC"}
    out[:] = [r for r in out if r.get("source_group") != "Hacker News" and r.get("venue") != "arXiv cs.HC"]
    stories = [h for f in hn_files for h in json.load(open(f))["stories"]]
    stories = [h for h in stories if (h.get("title") or "").strip() and h["created_at"][:10] <= window.END.isoformat()]
    n = 0
    for h in sorted(stories, key=lambda h: (h["created_at_i"], int(h["objectID"]))):
        o = old_hn.get(h["objectID"])
        if not o:
            n += 1
        date = h["created_at"][:10]
        title = " ".join(h["title"].split())
        out.append({"id": o["id"] if o else f"H{n}", "lens": "news", "source": "Hacker News", "source_label": "HN",
                    "source_kind": "Hacker News", "source_group": "Hacker News", "date": date, "month": date[:7],
                    "url": f"https://news.ycombinator.com/item?id={h['objectID']}", "ext_url": h.get("url"),
                    "views": None, "cites": None, "hn_points": h["points"], "speakers": None, "org": None,
                    "title": title, "raw_title": f"{title} ({h['points']} points)", "text": "", "text_kind": "title only",
                    "source_key": "hn:" + h["objectID"], "theme_old": o.get("theme_old") if o else None,
                    "currents_old": o.get("currents_old") if o else []})
    stats["HN stories (150+ points, whole)"] = len(stories)
    stats["HN kept old ids"] = sum(1 for h in stories if h["objectID"] in old_hn)
    stats["HN old stories not refetched"] = len(set(old_hn) - {h["objectID"] for h in stories})
    papers = {}
    for f in ax_files:
        month = json.load(open(f))
        assert len(month["papers"]) == month["total_reported"], \
            f"{f}: {len(month['papers'])} papers of {month['total_reported']} reported; refetch it (fetch_history.py arxiv --refresh)"
        for p in month["papers"]:
            papers[p["id"]] = p
    keep = [p for p in papers.values() if not ARXIV_PRIMARY_ONLY or p["primary"] == "cs.HC"]
    n = 0
    for p in sorted(keep, key=lambda p: (p["published"], p["id"])):
        o = old_ax.get(p["id"])
        if not o:
            n += 1
        date = p["published"][:10]
        out.append({"id": o["id"] if o else f"A{n}", "lens": "research", "source": "arXiv cs.HC", "source_label": "arXiv",
                    "source_kind": "preprint", "source_group": "arXiv", "venue": "arXiv cs.HC", "track": "preprint",
                    "date": date, "month": date[:7], "url": f"https://arxiv.org/abs/{p['id']}", "ext_url": None,
                    "views": None, "cites": None, "hn_points": None, "speakers": None, "org": None,
                    "title": p["title"], "raw_title": p["title"], "text": p["summary"], "text_kind": "title and full abstract",
                    "primary_category": p["primary"], "categories": p["categories"], "source_key": "arxiv:" + p["id"],
                    "doi": (p.get("doi") or "").lower() or None, "journal_ref": p.get("journal_ref"),
                    "theme_old": o.get("theme_old") if o else None, "currents_old": o.get("currents_old") if o else []})
    stats["arXiv cs.HC papers (whole)"] = len(keep)
    stats["arXiv kept old ids"] = sum(1 for p in keep if p["id"] in old_ax)
    stats["arXiv old papers not kept"] = len(set(old_ax) - {p["id"] for p in keep})


VENUE_NAME = {"CHI": "CHI Conference on Human Factors in Computing Systems", "DIS": "Designing Interactive Systems Conference",
              "IUI": "ACM International Conference on Intelligent User Interfaces (IUI)", "C&C": "Creativity and Cognition",
              "PACM HCI": "Proceedings of the ACM on Human-Computer Interaction"}


def add_venues(out, stats):
    """CHI, DIS, IUI, C&C (main proceedings) and PACM HCI (journal) taken whole (fetch_venues.py), replacing the keyword
    samples inherited from data/. Existing papers keep their ids (matched by DOI); new ones get V ids. A proceedings
    paper is dated by its proceedings (the most common date of that volume), a journal article by its own date."""
    import glob
    files = sorted(glob.glob(os.path.join(RAW, "venues", "*.json")))
    if not files:
        if "--allow-missing-raw" not in sys.argv:
            sys.exit("corpus/raw/venues is empty: fetch it (fetch_venues.py), or pass --allow-missing-raw")
        print("warning: raw venue files missing; kept the inherited samples")
        stats["venues"] = "raw files missing; kept the inherited samples"
        return
    whole = set(VENUE_NAME)
    old = {doi_of(r["url"]): r for r in out if r["lens"] == "research" and r.get("venue") in whole and doi_of(r["url"])}
    out[:] = [r for r in out if not (r["lens"] == "research" and r.get("venue") in whole)]
    rows = []
    for f in files:
        name = os.path.basename(f)[:-5]
        venue = {"CHI": "CHI", "DIS": "DIS", "IUI": "IUI", "CandC": "C&C", "PACM-HCI": "PACM HCI"}[name.rsplit("-", 1)[0]]
        papers = json.load(open(f))["papers"]
        dates = collections.Counter(p["date"] for p in papers if p.get("date") and len(p["date"]) == 10)
        mode = dates.most_common(1)[0][0] if dates else None
        for p in papers:
            date = p.get("date") if venue == "PACM HCI" else (mode or p.get("date"))
            if not date or date[:4] not in window.YEARS or date > window.END.isoformat():
                stats["venue papers outside the window"] += 1
                continue
            date = date if len(date) == 10 else (date + "-01")[:10]
            rows.append((venue, date, p))
    seen, n = set(), 0
    for venue, date, p in sorted(rows, key=lambda x: (x[1], x[2]["doi"])):
        if p["doi"] in seen:
            continue
        seen.add(p["doi"])
        o = old.get(p["doi"])
        if not o:
            n += 1
        out.append({"id": o["id"] if o else f"V{n}", "lens": "research", "source": VENUE_NAME[venue], "source_label": venue,
                    "source_kind": "venue paper", "source_group": venue, "venue": venue, "track": "main", "date": date, "month": date[:7],
                    "url": f"https://doi.org/{p['doi']}", "ext_url": None, "views": None, "cites": p.get("cites"), "hn_points": None,
                    "speakers": None, "org": None, "title": p["title"], "raw_title": p["title"], "text": p.get("abstract") or "",
                    "text_kind": "title and full abstract" if p.get("abstract") else "title only", "source_key": "doi:" + p["doi"],
                    "theme_old": o.get("theme_old") if o else None, "currents_old": o.get("currents_old") if o else []})
    stats["venue papers (whole)"] = len(seen)
    stats["venue papers kept old ids"] = sum(1 for d in seen if d in old)
    stats["venue papers of the old sample not refetched"] = sorted(set(old) - seen)[:20]


def item_key(r):
    """The stable record key (pipeline/DESIGN.md section 2): arxiv:ID, doi:DOI, hn:ID, yt:VIDEO, yc:SLUG,
    rss:SHOW#GUID. Unlike the positional id (R12, H40), it never moves when the corpus is rebuilt."""
    if r.get("key"):  # podcasts: set in build_spoken from the feed's guid
        return r["key"]
    if r.get("source_key"):  # HN, arXiv and the whole venues: set where they are read
        return r["source_key"]
    u = r.get("url") or ""
    if r["lens"] == "yc":
        m = re.search(r"ycombinator\.com/companies/([^/?#]+)", u)
        return "yc:" + m.group(1) if m else None
    if doi_of(u):
        return "doi:" + doi_of(u)
    m = re.search(r"youtube\.com/watch\?v=([\w-]{11})", u)
    return "yt:" + m.group(1) if m else None


def with_key(r):
    """The row with its key right after its id (every other field and its order unchanged)."""
    k = item_key(r)
    rest = [(a, b) for a, b in r.items() if a != "key"]
    i = next(n for n, (a, _) in enumerate(rest) if a == "id") + 1
    return dict(rest[:i] + [("key", k)] + rest[i:])


def load_seed(uist_by_doi):
    """The round-1 seed, frozen on 5 Dec 2026 (scripts/corpus/freeze_seed.py tells what each row is for): the AI
    Engineer talks, the UIST sample with its old ids, and what the HN, arXiv and venue replacements and the also_in
    lists need from the old rows. A UIST abstract is filled in from uist-s2.json where the freeze left it out."""
    out = []
    for line in open(SEED):
        r = json.loads(line)
        r.pop("_role")
        if r.pop("_text_from", None) == "uist-s2":
            r["text"] = uist_by_doi[doi_of(r["url"])]["abstract"]
        out.append(r)
    return out


def preflight():
    """Name every missing input, with what makes it, before any work (a fresh clone has no corpus/raw/)."""
    from preflight import need
    src = json.load(open(os.path.join(ROOT, "scripts", "corpus", "spoken_sources.json")))
    fetch_raw = "make fetch, or build without it: make corpus ALLOW_MISSING_RAW=1 (keeps the seed's samples; the corpus differs)"
    inputs = [("corpus/raw/uist-s2.json", "make fetch (fetch.py uist)"), ("corpus/raw/yc-all.json", "make fetch (fetch.py yc)"),
              (paths.rel(EXCLUDE), f"cp {paths.rel(paths.AREA)}/exclude_orgs.example.txt {paths.rel(EXCLUDE)}"),
              (paths.rel(SEED), "committed: git checkout it")]
    inputs += [(f"corpus/raw/spoken/{show}/episodes.json", "make fetch (fetch_podcasts.py)") for show in src["podcasts"]]
    if "--no-spoken-text" not in sys.argv:
        inputs += [(f"corpus/raw/spoken/{c}/list.json", "fetch_spoken.py --allow-terms-risk (yt-dlp; README: Talks), or "
                    "make corpus NO_SPOKEN_TEXT=1") for c in src["conferences"]]
    if "--allow-missing-raw" not in sys.argv:
        inputs += [("corpus/raw/hn/*.json", fetch_raw), ("corpus/raw/arxiv-hc/*.json", fetch_raw), ("corpus/raw/venues/*.json", fetch_raw)]
    if "--no-jev" not in sys.argv:
        inputs += [(f"{paths.rel(paths.LABELS)}/{f}", "committed: git checkout it, or pass --no-jev (the word rule alone; the corpus differs)")
                   for f in ("jev-about-ai.json", "jev-about-ai-raw.json")]
    need("build_corpus.py", inputs)


def norm_title(t):
    """A title for matching: lower case, letters and digits only."""
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def link_twins(out):
    """A venue paper and its arXiv preprint are one work with two appearances: linked, not removed (sources-history.md).
    Each counts in its own series at its own date; pooled views (map, phrases, currents) use the venue paper only.
    Matched by DOI first, then by normalised title; when two venue papers share a title the later one in `out` wins.
    Sets preprint_url and twin on the venue paper and twin_of on the preprint. Returns the number of links."""
    venues = [r for r in out if r["lens"] == "research" and r.get("venue") != "arXiv cs.HC"]
    venue_titles = {norm_title(r["title"]): r for r in venues}
    venue_dois = {doi_of(r["url"]): r for r in venues if doi_of(r["url"])}
    n = 0
    for r in out:
        if r.get("venue") == "arXiv cs.HC":
            v = venue_dois.get(r.get("doi") or "") or venue_titles.get(norm_title(r["title"]))
            if v:
                v["preprint_url"], v["twin"], r["twin_of"] = r["url"], r["id"], v["id"]
                n += 1
    return n


def dedup_news(out):
    """A news story posted twice is kept once: the one with the most points (ties keep `out` order); the kept row
    lists the others' source labels in also_in. AINews issues with one title are all kept. Returns (ids to drop,
    the dropped rows for dropped-not-ai.jsonl)."""
    seen_news, drop, dup_rows = {}, set(), []
    for r in sorted((r for r in out if r["lens"] == "news"), key=lambda r: -(r.get("hn_points") or 0)):
        k = norm_title(r["title"])
        if k in seen_news and not (r["source_label"] == seen_news[k]["source_label"] == "AINews"):
            seen_news[k].setdefault("also_in", []).append(r["source_label"])
            drop.add(r["id"])
            dup_rows.append({"id": r["id"], "source_key": r.get("source_key"), "lens": r["lens"], "source_group": r.get("source_group"),
                             "date": r["date"], "hn_points": r.get("hn_points"), "title": r["title"],
                             "dropped_because": f"same title as a higher-point story (kept: {seen_news[k]['id']})"})
        else:
            seen_news.setdefault(k, r)
    return drop, dup_rows


JEV_YES = 0.5   # Jev's p(yes) at or above this counts as about AI


def decide_ai(r, jev, jevr):
    """About AI (maintainer decision, 1 Dec 2026): the word rule (r["ai"] on entry) OR Jev's answer (p >= JEV_YES),
    looked up by source key for history items (jevr) and by positional id for the rest (jev). Sets ai_word, jev_p, ai
    and ai_by; AI Engineer talks from the seed are AI by their event."""
    w = bool(r["ai"])
    p = ((jevr.get(r["source_key"]) if r.get("source_key") else jev.get(r["id"])) or {}).get("yes")
    j = p is not None and p >= JEV_YES
    r["ai_word"], r["jev_p"] = w, p
    r["ai"] = w or j
    if r["lens"] == "talks" and not r.get("taken_whole"):
        r["ai_by"] = "event"
    else:
        r["ai_by"] = "word rule and Jev" if w and j else "word rule" if w else "Jev" if j else None
    return r


def ai_only(r):
    """Sources meant to hold only AI items: news, YC, and papers outside UIST (UIST and the design conferences stay whole)."""
    return r["lens"] in ("news", "yc") or (r["lens"] == "research" and r["source_group"] != "UIST")


def why_out(r):
    """Why the clean-up drops this item (the reason string goes into dropped-not-ai.jsonl), or None when it stays."""
    if r.get("source_kind") == "Bluesky":
        return "social post from a personal list, not an AI source"
    if r["lens"] == "news" and r["source_group"] != "Hacker News":
        return "newsletter post from a personal feed list"
    if ai_only(r) and not r["ai"]:
        return "not about AI by the word rule or Jev, in a source meant to hold AI items"
    return None


def main():
    preflight()
    uist = json.load(open(os.path.join(RAW, "uist-s2.json")))
    yc = json.load(open(os.path.join(RAW, "yc-all.json")))
    uist_by_doi = {(p.get("externalIds") or {}).get("DOI", "").lower(): p for p in uist}

    out, stats = load_seed(uist_by_doi), collections.Counter()

    have = {doi_of(r["url"]) for r in out if r["lens"] == "research"}
    n = 0
    for p in sorted(uist, key=lambda p: (p.get("publicationDate") or "", p.get("title") or "")):
        doi = (p.get("externalIds") or {}).get("DOI", "").lower()
        if doi in have or re.fullmatch(r"10\.1145/\d+", doi):  # skip the proceedings volume records themselves
            stats["uist proceedings records skipped"] += re.fullmatch(r"10\.1145/\d+", doi) is not None
            continue
        n += 1
        date = p.get("publicationDate") or f"{p.get('year')}-10-01"
        out.append({"id": f"U{n}", "lens": "research", "source": "ACM Symposium on User Interface Software and Technology (UIST)",
                    "source_label": "UIST", "source_kind": "venue paper", "source_group": "UIST", "venue": "UIST", "track": "main",
                    "date": date, "month": date[:7], "url": f"https://doi.org/{doi}", "ext_url": None, "views": None,
                    "cites": p.get("citationCount"), "hn_points": None, "speakers": None, "org": None,
                    "title": " ".join((p.get("title") or "").split()), "raw_title": p.get("title"),
                    "text": p.get("abstract") or "", "text_kind": "title and full abstract" if p.get("abstract") else "title only",
                    "theme_old": None, "currents_old": []})
    stats["uist new"] = n

    add_history(out, stats)
    add_venues(out, stats)
    # companion and adjunct tracks leave (maintainer decision, 1 Dec 2026): they were keyword samples, and every venue is main track only
    n0 = len(out)
    out[:] = [r for r in out if not (r["lens"] == "research" and r.get("track") in ("companion", "adjunct"))]
    stats["companion and adjunct papers dropped"] = n0 - len(out)

    batches = {"Winter": "01", "Spring": "04", "Summer": "06", "Fall": "09"}
    ycs = [c for c in yc["companies"] if re.match(r"^(Winter|Spring|Summer|Fall) (%s)$" % "|".join(window.YEARS), c.get("batch") or "")]
    banned = exclude_orgs()
    for i, c in enumerate(sorted(ycs, key=lambda c: (c["batch"][-4:], batches[c["batch"].split()[0]], c["name"].lower())), 1):
        if banned and banned.search(c.get("name", "") + " " + (c.get("website") or "")):
            stats["yc dropped (excluded orgs)"] += 1
            continue
        season, year = c["batch"].split()
        date = f"{year}-{batches[season]}"
        desc = " ".join((c.get("long_description") or "").split())
        out.append({"id": f"Y{i}", "lens": "yc", "source": f"Y Combinator {c['batch']}", "source_label": f"YC {dict(Winter='W', Spring='X', Summer='S', Fall='F')[season]}{year[2:]}",
                    "source_kind": "YC company", "source_group": "Y Combinator", "date": date, "month": date,
                    "url": c.get("url"), "ext_url": c.get("website"), "views": None, "cites": None, "hn_points": None,
                    "speakers": None, "org": None, "title": c["name"], "raw_title": c["name"],
                    "one_liner": " ".join((c.get("one_liner") or "").split()),
                    "text": desc, "text_kind": "one-liner and description",
                    "batch": c["batch"], "tags": c.get("tags") or [], "industries": c.get("industries") or [],
                    "status": c.get("status"), "team_size": c.get("team_size"), "stage": c.get("stage"),
                    "theme_old": None, "currents_old": []})

    # spoken sources: talk descriptions, design conferences, podcasts (research/spoken.md)
    from build_spoken import add_spoken
    add_spoken(out, ai_flag, period, stats)
    # the maintainer's exclusion list (exclude_orgs.local.txt): any item naming a listed organisation leaves the corpus
    emp = [r["id"] for r in out if banned and banned.search(" ".join(str(x) for x in (r.get("title"), r.get("text"), r.get("one_liner"),
            " ".join(r.get("points") or []), " ".join(r.get("chapters") or []), r.get("org"), " ".join(r.get("speakers") or [])) if x))]
    out = [r for r in out if r["id"] not in set(emp)]
    stats["dropped (excluded orgs)"] = emp
    # items with no words at all (talks whose video title is empty in the source, emoji-only posts) are left out
    dropped = [r["id"] for r in out if not re.search(r"[A-Za-z]{2}", (r["title"] or "") + " " + (r.get("one_liner") or "") + " " + (r.get("text") or ""))]
    out = [r for r in out if r["id"] not in set(dropped)]
    stats["dropped (no words)"] = len(dropped)
    # UIST papers are dated by their proceedings (the most common publication date of that proceedings' DOI prefix),
    # not by preprint or online-first dates
    pref = lambda r: (doi_of(r["url"]) or "").split("/")[-1].split(".")[0]
    uist = [r for r in out if r.get("venue") == "UIST"]
    mode = {}
    for pfx in {pref(r) for r in uist}:
        mode[pfx] = collections.Counter(r["date"] for r in uist if pref(r) == pfx).most_common(1)[0][0]
    for r in uist:
        if r["date"] != mode[pref(r)]:
            stats["uist dates set to proceedings"] += 1
            r["date"], r["month"] = mode[pref(r)], mode[pref(r)][:7]
    stats["arXiv twins of venue papers (linked)"] += link_twins(out)
    drop, dup_rows = dedup_news(out)
    out = [r for r in out if r["id"] not in drop]
    stats["duplicates dropped"] = len(drop)
    for r in out:
        r["period"], r["quarter"] = period(r["month"] + "-01" if len(r["month"]) == 7 else r["month"])
        if r["lens"] == "podcasts":
            continue  # flagged in build_spoken on title, notes, points and chapters
        if r["lens"] == "talks" and r.get("taken_whole"):
            r["ai"], r["ai_why"] = ai_flag(r["title"], r.get("text"), " ".join(r.get("points") or []), " ".join(r.get("chapters") or []))
            m = re.search(r"\b(mcps?|cursor|lovable|claude|codex|vibe[- ]?cod\w*|agents?|agentic|evals?|prompts?|llms?)\b", r["title"], re.I)
            if not r["ai"] and m:
                r["ai"], r["ai_why"] = True, [m.group(0).lower()]
        elif r["lens"] == "talks":
            r["ai"], r["ai_why"] = True, ["AI Engineer conference"]
        elif r["lens"] == "yc":
            tagged = [t for t in r["tags"] + r["industries"] if re.search(r"\bAI\b|artificial|generative|machine learning|LLM|agent|computer vision|NLP|conversational", t, re.I)]
            f, why = ai_flag(r["title"], r["one_liner"], r["text"])
            r["ai"], r["ai_why"] = bool(tagged) or f, (["tag: " + t for t in tagged[:2]] + why)[:5]
        else:
            r["ai"], r["ai_why"] = ai_flag(r["title"], r["text"])
    # About AI (maintainer decision, 1 Dec 2026): the word rule OR Jev's answer to "Is this item about AI?" (p >= 0.5), cached by
    # id in labels/jev-about-ai.json (scripts/corpus/jev_ai_test.py all). Each catches what the other misses: on the
    # 1,012 items the word rule called not AI, Jev agreed with three model checkers on 95%; where Jev alone said "not
    # AI" against the word rule it was right about half the time (it sees only 600 characters). See corpus/README.md.
    jp = os.path.join(LABELS, "jev-about-ai.json")
    jr = os.path.join(LABELS, "jev-about-ai-raw.json")  # history items: cached by source key
    if "--no-jev" in sys.argv:
        print("warning: --no-jev: the word rule alone decides about AI; the corpus and the map will differ")
        JEV, JEVR = {}, {}
    else:
        for f in (jp, jr):
            if not os.path.exists(f):
                sys.exit(f"{f} is missing: it holds Jev's committed answers. Restore it, or pass --no-jev to build with the "
                         "word rule alone (the corpus and the map will differ)")
        JEV, JEVR = json.load(open(jp))["answers"], json.load(open(jr))["answers"]
    # jev-about-ai.json is keyed by positional id: stop if an id now names another item than the one Jev was asked about
    import idkeys
    idkeys.check([(r["id"], item_key(r)) for r in out if not r.get("source_key") and r["id"] in JEV], "labels/jev-about-ai.json")
    for r in out:
        decide_ai(r, JEV, JEVR)
    stats["no Jev answer (word rule only)"] = sum(1 for r in out if r["jev_p"] is None)
    # Clean-up (maintainer decision, 1 Dec 2026): social posts came from a personal list, not from an AI source; and in
    # sources meant to hold only AI items (news, YC, papers outside UIST), items
    # that neither the word rule nor Jev calls about AI leave. UIST and the design conferences stay whole by design.
    # Removed items are kept in full in work/dropped-not-ai.jsonl.
    gone = [dict(r, dropped_because=why_out(r)) if not r.get("source_key") else  # history items: the raw files hold them
            {k: r.get(k) for k in ("id", "source_key", "lens", "source_group", "date", "title", "ai_word", "jev_p")} | {"dropped_because": why_out(r)}
            for r in out if why_out(r)]
    # --out PATH writes items to PATH and the dropped rows next to it (PATH.dropped-not-ai.jsonl), leaving corpus/ alone
    out_path = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(ROOT, "corpus", "items.jsonl")
    dropped_path = out_path + ".dropped-not-ai.jsonl" if "--out" in sys.argv else os.path.join(ROOT, "corpus", "work", "dropped-not-ai.jsonl")
    with open(dropped_path, "w") as f:
        for r in gone + dup_rows:   # the clean-up's rows, then the same-title repeats (kept once, with also_in)
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    why_count = collections.Counter((r.get("source_group"), r["dropped_because"][:20]) for r in gone)
    stats["dropped in the clean-up"] = {f"{a}: {b}": n for (a, b), n in sorted(why_count.items(), key=lambda x: -x[1])}
    out = [r for r in out if not why_out(r)]
    have = {r["id"] for r in out}
    for r in out:  # a twin whose venue paper left (not about AI) stands alone again
        if r.get("twin_of") and r["twin_of"] not in have:
            del r["twin_of"]
        if r.get("twin") and r["twin"] not in have:
            del r["twin"]
    # Pooled views count arXiv and HN as at most CAP items each: a fixed sample spread over quarters in proportion
    # (largest remainder, seeded per stream and quarter) is fitted; every other item is placed on the result.
    # pool_weight is what one item counts in a weighted floor (CAP / stream size, 1 elsewhere, 0 for twins).
    from sampling import quarter_sample
    for r in out:
        r["in_fit"], r["pool_weight"] = not r.get("twin_of"), 0.0 if r.get("twin_of") else 1.0
    for stream, pred in (("arxiv", lambda r: r.get("venue") == "arXiv cs.HC" and not r.get("twin_of")),
                         ("hn", lambda r: r.get("source_group") == "Hacker News")):
        S = [r for r in out if pred(r)]
        if len(S) <= CAP:
            continue
        byq = collections.defaultdict(list)
        for r in S:
            byq[r["quarter"]].append(r["id"])
        pick = set(quarter_sample(byq, CAP, f"cap|{stream}"))
        for r in S:
            r["in_fit"], r["pool_weight"] = r["id"] in pick, round(CAP / len(S), 4)
        stats[f"{stream} in pooled fit"] = f"{len(pick)} of {len(S)} (weight {round(CAP / len(S), 4)})"
    out = [with_key(r) for r in out]
    keys = [r["key"] for r in out]
    assert all(keys), f"{sum(1 for k in keys if not k)} items have no key, e.g. {next(r['id'] for r in out if not r['key'])}"
    assert len(set(keys)) == len(keys), f"duplicate keys: {[k for k, n in collections.Counter(keys).items() if n > 1][:5]}"
    stats["keys"] = dict(collections.Counter(k.split(":")[0] for k in keys))
    with open(out_path, "w") as f:
        for r in out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(dict(stats))
    c = collections.Counter((r["lens"], r.get("venue") or "", r.get("track") or "", r["ai"]) for r in out)
    for k, v in sorted(c.items()):
        print(k, v)


if __name__ == "__main__":
    main()
