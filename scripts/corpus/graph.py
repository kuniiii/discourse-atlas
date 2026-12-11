"""The graph of a map (docs/GRAPH.md): what its works name and are about, which ideas and things go together, and which
work points to which. Free, with no key and no model, and the same answer each time.

  .venv/bin/python -I scripts/corpus/stages.py graph --area NAME
  .venv/bin/python -I scripts/corpus/graph.py --area NAME [--folder DIR] [--out FILE] [--s2 DIR] [--hn FILE]

Reads the area's output folder: items.jsonl, phrases.json, item_phrases.json, raw/ (stories' own words and comments, feeds
and pages, raw/s2-refs/ from graph_fetch.py) and, when it is there, work/passages.jsonl (what was said in a talk). The
lists typed by hand are graph_names.txt (the named things) and graph_kinds.txt (which idea is a kind of which).

An area may say more under `graph:` in its area.yaml: `min_works` (a node needs this many, 3), `names` (a file of names
of its own, beside area.yaml), `people: false`.

Nodes. Every phrase of the map is an idea, except one that is a name on the list (it is that thing, and only the list says
what kind) and one the phrase review called a person. A name that the map mostly writes as a common word ("discourse",
"convex") counts only where its capital letter means something. Spellings of one idea are joined: a phrase and the letters it goes by where the works
themselves write "long name (LN)", one word and two, British and American. A sentence that stands in four or more works
word for word (a sponsor's line, a channel's footer) names nothing.

Mentions. What the title names first, then what the text names. A name that turns up only in the comments on a story or on the
page it links to must turn up twice there, and one that is only said in a talk or stands in the body of a paper three times.

Together. Two nodes are joined when they turn up in the same works more than chance: NPMI over works, each work counting
its strongest 25. Chance is measured: the nodes are dealt again at random over the works of each kind (five times), and
an edge must stand above nearly everything the deals give. Each node keeps its strongest 8.
"""
import argparse, collections, hashlib, json, math, os, re, sys, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import paths  # noqa: E402
import graph_names  # noqa: E402
import graph_refs  # noqa: E402

KINDS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "graph_kinds.txt")
MIN_WORKS, EDGE_WORKS, TOP, KEEP, DEALS = 3, 4, 25, 8, 5
# what stands at the edge of a web page without the page being about it: buttons to share it, the site it is kept on
EDGE_OF_A_PAGE = {"e:" + x for x in "linkedin mastodon reddit facebook twitter bluesky whatsapp telegram instagram youtube github hacker-news patreon substack rss discord pdf threads-app tiktok pinterest arxiv uist sigchi chi-conference cscw y-combinator soc-2 siggraph gdpr creative-commons cnbc app-store google-play npm".split()}
FLOOR = {4: .42, 6: .34, 10: .3, 20: .27, 50: .25}     # and never a lower bar than this, whatever chance allows
FALSE = .01          # of the pairs kept, at most this share would be there by chance


def rows(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()] if path and os.path.exists(path) else []


def load_json(path, default=None):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default


# ---------------- the text of a work ----------------
def own_words(r):
    """What the work says itself."""
    parts = [r.get("one_liner"), r.get("text"), *(r.get("core_points") or []), *(r.get("points") or []), *(r.get("chapters") or [])]
    return " . ".join(str(p) for p in parts if p)


def passages(folder):
    """What long texts say (a transcript, a linked page, a post in full), as docs/TEXT.md keeps them."""
    for f in (os.path.join(folder, "work", "passages.jsonl"), os.path.join(paths.ROOT, "runs", paths.NAME + "-text", "work", "passages.jsonl")):
        if os.path.exists(f):
            with open(f, encoding="utf-8") as fh:
                for l in fh:
                    yield json.loads(l)
            return


def texts(items, folder, hn_file=None):
    """{id: (title, own words, comments on it, its long text or the page it links to, what is said in it or the whole paper)}. A story's own words are its own text and the
    description of the page it links to."""
    said = {}
    for d in rows(os.path.join(folder, "raw", "hn-text.jsonl")):
        said[d["id"]] = (d.get("self") or "", d.get("comments") or [])
    for d in rows(hn_file):
        c = [x if isinstance(x, str) else x.get("text") or "" for x in d.get("comments") or []]
        desc = "" if d.get("link_desc_generic") else (d.get("link_desc") or "")
        said["hn:" + str(d["hn_id"])] = ((d.get("self_text") or "") + " . " + desc, c)
    spoken, read = collections.defaultdict(list), collections.defaultdict(list)
    for d in passages(folder):
        (spoken if d.get("from") in ("transcript", "paper") else read)[d["id"]].append(d.get("text") or "")
    out = {}
    for r in items:
        own, com = said.get(r["id"]) or said.get(r.get("key")) or ("", [])
        out[r["id"]] = (re.sub(r"^\s*(?:Show|Ask|Tell|Launch) HN\s*[:–-]\s*", "", r["title"]), own_words(r) + (" . " + own if own.strip(" .") else ""),
                        " . ".join(com[:5]), " . ".join(read.get(r["id"], [])), " . ".join(spoken.get(r["id"], [])))
    return out


SENT = re.compile(r"(?<=[.!?])\s+|\s[•|·]\s|\n+|\s-\s(?=\S)")


def without_footers(T):
    """The same texts less every sentence that four or more works share word for word."""
    seen = collections.Counter()
    for _, own, _, long, _ in T.values():
        seen.update({s.strip().lower() for s in SENT.split(own + " . " + long) if len(s.strip()) > 25})
    common = {s for s, n in seen.items() if n >= 4}
    less = lambda ss: " ".join(s for s in ss if s.strip().lower() not in common)
    kept, cut = {}, {}
    for i, (t, own, others, long, spoken) in T.items():
        ss = SENT.split(own)
        kept[i] = (t, less(ss), others, less(SENT.split(long)), spoken)
        cut[i] = " ".join(s for s in ss if s.strip().lower() in common)
    return kept, cut, len(common)


# ---------------- ideas: joining their spellings ----------------
def kinds_file():
    out, at = collections.defaultdict(list), None
    for l in open(KINDS, encoding="utf-8"):
        l = l.strip()
        m = re.fullmatch(r"\[([\w, ]+)\]", l)
        if m:
            at = m.group(1)
        elif l and not l.startswith("# "):
            out[at] += [l] if at in ("alike", "things", "versions") else [x.strip() for x in l.split(";") if x.strip()]
    return out


def acronyms(T):
    """{short: long} where the works themselves write "long name (LN)": in five works or more, and seven times in ten with
    the same long name."""
    rx, word = re.compile(r"\s\(([A-Z][A-Za-z]{1,6}?)s?\)"), re.compile(r"[A-Za-z]\w*")
    c = collections.defaultdict(collections.Counter)
    for title, own, *_ in T.values():
        got, t = set(), title + " . " + own
        for m in rx.finditer(t):
            short, ws = m.group(1), word.findall(re.split(r"[.,;:()]", t[max(0, m.start() - 90):m.start()])[-1])[-7:]
            for n in range(1, len(ws) + 1):
                cand = ws[-n:]
                if "".join(w[0] for w in cand).upper() == short.upper() or (n < len(short) and cand[0][:1].upper() == short[0].upper() and _letters(short, cand)):
                    got.add((short.lower(), _key(" ".join(cand))))
                    break
        for s, l in got:
            c[s][l] += 1
    out = {}
    for s, v in c.items():
        l, n = v.most_common(1)[0]
        if n >= 5 and n >= .7 * sum(v.values()) and len(l) > len(s) + 3:
            out[s] = l
    return out


def _letters(short, ws):
    """Do the letters of the short form stand in the long one in order?"""
    it = iter("".join(ws).lower())
    return all(ch in it for ch in short.lower())


def _key(p):
    import phrases_code
    return phrases_code.key_of(p.split())


def plain(s):
    return " " + re.sub(r"[^\w]+", " ", s.lower()).strip() if s else ""


SPELL = [(re.compile(a), b) for a, b in ((r"isation\b", "ization"), (r"ising\b", "izing"), (r"iour\b", "ior"), (r"\bcolour", "color"), (r"elling\b", "eling"), (r"\bcentre\b", "center"))]


def canon(key, short):
    k = re.sub(r"[-‑]", " ", key.lower())
    ws = k.split()
    k = " ".join([short.get(w, w) for w in ws[:-1]] + [short.get(ws[-1], ws[-1])]) if ws else k
    for rx, b in SPELL:
        k = rx.sub(b, k)
    return re.sub(r"[\s.-]+", "", k)


def ideas(phrases, T, alike):
    """{phrase key: the key of the idea it is}: the spellings of one idea joined under the one most works use."""
    short = acronyms(T)
    for k in list(short):
        if k in short[k].split():
            del short[k]
    n = {p["key"]: p["df"] for p in phrases}
    group = {}
    by = collections.defaultdict(list)
    for k in n:
        by[canon(k, short)].append(k)
    for v in by.values():
        first = max(v, key=lambda k: (n[k], k))
        for k in v:
            group[k] = first
    for l in alike:
        a, rest = [x.strip() for x in l.split("=", 1)]
        have = [k for k in [a] + [x.strip() for x in rest.split(";")] if k in n]
        for k in have[1:]:
            to, frm = group[have[0]], group[k]
            for x in group:
                if group[x] == frm:
                    group[x] = to
    return group, short


# ---------------- names that are words ----------------
WORD = re.compile(r"[A-Za-z][\w'\u2019-]*")
BREAK = re.compile(r"[.!?:;|\u2022\u2013\u2014\n\"\u201c(]\s")


def words_too(T, things, any_case=()):
    """The names on the list that this map mostly writes as a common word: {"Discourse", "Convex"} where "discourse" stands in
    twice as many works as "Discourse" does in the middle of a sentence. Their capital in a title says nothing. Not those
    the list says are the same in any case (`any_case`), as "git" is."""
    names = {w for t in things.values() for w in [t["name"], *t["also"]] if re.fullmatch(r"[A-Z][a-z]+", w)}
    names -= {w.capitalize() for t in things.values() for w in [t["name"], *t["also"]] if w == w.lower()} | set(any_case)
    small = {w.lower(): w for w in names}
    low, cap = collections.Counter(), collections.Counter()
    for t in T.values():
        seen = set()
        for part in t[:4]:
            for m in WORD.finditer(part):
                w = m.group(0)
                if w in small and not re.match(r"[/.]\w", part[m.end():m.end() + 2]) and part[m.start() - 1:m.start()] not in ("/", ".", "@"):       # "nitter.net" is no word
                    seen.add((0, small[w]))
                elif w in names and (1, w) not in seen and in_a_sentence(part, m.start(), w):
                    seen.add((1, w))
        for k, w in seen:
            (cap if k else low)[w] += 1
    return {w for w in names if low[w] >= 5 and low[w] >= 2 * cap[w]}


def in_a_sentence(text, at, word):
    """Does the capital at this place mean a name? Not where a sentence begins or in a Title Written Like This."""
    if re.search(r"\b[A-Z][\w.]*, (?:and |or )?$", text[max(0, at - 40):at]):
        return True                                  # one of a list of names
    before = BREAK.split(text[max(0, at - 160):at])[-1]
    after = BREAK.split(text[at + len(word):at + len(word) + 160] + " ")[0]
    ws = WORD.findall(before)
    if not ws:
        return False
    rest = [w for w in ws[1:] + WORD.findall(after) if len(w) > 3]
    return sum(w[0].isupper() for w in rest) <= .5 * len(rest)


# ---------------- nodes and mentions ----------------
def squash(s):
    return re.sub(r"[^\w+#]+", "", s.lower())


def phrase_things(phrases, works, found, things, common, more=""):
    """{phrase key: the thing on the list it is}. A phrase of two words that is a thing's name or a spelling of it is that
    thing. One word is when the texts name the thing in enough of the phrase's works: a fifth, more for a name that is a word
    too, and two fifths when the map writes it in small letters. And a phrase with a capital that is a part of a thing's name
    ("Haiku") is it when nearly all its works name the thing."""
    exact = {}
    for i, t in things.items():
        for w in [t["name"], *t["also"]]:
            exact.setdefault(squash(w), i)
    inside = collections.defaultdict(set)
    for i, t in things.items():
        for w in [t["name"], *t["also"]]:
            for x in pieces(w):
                inside[x].add(i)
    out = {}
    for p in phrases:
        W = works.get(p["key"], set())
        share = lambda i: len(W & found.get(i, set())) / max(1, len(W))
        i, whole = None, p["display"] != p["display"].lower()
        for w in dict.fromkeys([p["display"], p["key"]]):
            h = graph_names.find(w, more=more)
            if len(h) == 1 and len(h[0][1].strip()) >= len(w.strip()) - 1:
                i = h[0][0]
                break
        i = i or exact.get(squash(p["display"])) or exact.get(squash(p["key"]))
        if i:
            shaky = things[i]["needs"] or p["display"] in common
            if share(i) >= (.4 if not whole else .27 if shaky else .2) or full_name(p["display"], things[i]) and not shaky:
                out[p["key"]] = i
            continue
        xs = pieces(p["display"])
        if len(W) >= 3 and xs and whole:
            near = [(share(i), i) for i in set.intersection(*[inside.get(x, set()) for x in xs])]
            if near and max(near)[0] >= .7:
                out[p["key"]] = max(near)[1]
    return out


def full_name(s, t):
    """Is it a name of two words or more, in full?"""
    return len(graph_names.pieces(s)) > 1 and any(squash(w) == squash(s) and len(graph_names.pieces(w)) > 1 for w in [t["name"], *t["also"]])


def pieces(s):
    return [x.lower() for x in re.findall(r"[^\W\d_]{2,}", s)]


def build(items, folder, cfg=None, hn_file=None, s2=None, names_more=""):
    cfg = cfg or {}
    min_works = int(cfg.get("min_works", MIN_WORKS))
    T0 = texts(items, folder, hn_file)
    T, cut, footers = without_footers(T0)
    things, spellings, _ = graph_names.load(more=names_more)
    common = words_too(T, things, {w for v in spellings.values() for _, any_case, _, w in v if any_case})
    K = kinds_file()
    phrases = [p for p in load_json(os.path.join(folder, "phrases.json"), {"phrases": []})["phrases"] if p.get("keep", True) and p.get("type") != "person"]
    ip = load_json(os.path.join(folder, "item_phrases.json"), {})
    ip = ip.get("items", ip)
    shown = {p["key"]: p["display"] for p in phrases}

    # what each text names
    def names(text, title="", patterns=True):
        full = (title + " . " if title else "") + (text or "")
        return [h for h in graph_names.find(text, title, more=names_more, patterns=patterns) if h[1] not in common or in_a_sentence(full, h[2], h[1])]
    elsewhere = EDGE_OF_A_PAGE | {i for i, t in things.items() if t["kind"] in ("org", "venue")}        # in a whole paper these are its authors' employers and its references
    spelt, named_in, found = collections.defaultdict(collections.Counter), collections.defaultdict(list), collections.defaultdict(set)
    for r in items:
        i = r["id"]
        title, own, others, long, spoken = T[i]
        here = collections.Counter()
        for node, w, at in names(own, title):
            spelt[node][w] += 1
            here[node, "t" if at < len(title) else "o"] += 1
        for (node, where), n in here.items():
            named_in[i].append((node, 4 if where == "t" else 1 + .5 * math.log(n)))
        for said, least, skip in ((others, 2, {"e:hacker-news"}), (long, 2, EDGE_OF_A_PAGE), (spoken, 3, elsewhere if r["lens"] not in ("talks", "podcasts") else ())):
            for node, n in collections.Counter(h[0] for h in names(said, patterns=False)).items() if said else ():
                if node not in skip and (n >= least or (node, "t") in here or (node, "o") in here):
                    named_in[i].append((node, .6 + .3 * math.log(n)))
        for node, _ in named_in[i]:
            found[node].add(i)

    # a phrase that is a name on the list is that thing; the others are ideas
    works = collections.defaultdict(set)
    for i, ks in ip.items():
        for k in ks:
            works[k].add(i)
    thing_of = phrase_things(phrases, works, found, things, common, names_more)
    # a name that can be nothing else: the phrase's other works speak of it too
    all_its = {k for k, i in thing_of.items() if not things[i]["needs"] and (len(works[k] & found[i]) >= .75 * len(works[k]) or full_name(shown[k], things[i]))}
    no_idea, hashed = {plain(x) for x in K["not ideas"]}, set(K["not ideas, hashed"])
    no = lambda s: plain(s) in no_idea or hashlib.sha256(plain(s).strip().encode()).hexdigest()[:12] in hashed
    phrases = [p for p in phrases if p["key"] in thing_of or not (no(p["key"]) or no(p["display"]))]
    group, short = ideas([p for p in phrases if p["key"] not in thing_of], T, K["alike"])

    score = collections.defaultdict(dict)               # item -> node id -> strength

    def give(i, node, s):
        score[i][node] = score[i].get(node, 0) + s
    df = collections.Counter(g for r in items for g in {group[k] for k in ip.get(r["id"], []) if k in group})
    N = len(items)
    for r in items:
        i = r["id"]
        title, own, *_ = T[i]
        for node, s in named_in[i]:
            give(i, node, s)
        low = " " + re.sub(r"[^\w]+", " ", title.lower()) + " "
        gone, left = plain(cut[i]), plain(title + " " + own) if cut[i] else ""
        for k in ip.get(i, []):
            if gone and any(plain(w) in gone and plain(w) not in left for w in (k, shown.get(k, k))):
                continue                  # only in a footer
            if k in group:
                g = group[k]
                intitle = f" {re.sub(r'[^\w]+', ' ', k)}" in low or f" {re.sub(r'[^\w]+', ' ', shown[k].lower())}" in low
                s = (2.5 if intitle else .4) + .12 * math.log(N / df[g])
                if score[i].get("c:" + g, 0) < s:
                    score[i]["c:" + g] = s
            elif k in all_its and thing_of[k] not in score[i]:
                give(i, thing_of[k], .8)
    count = collections.Counter(n for v in score.values() for n in v)
    keys = collections.defaultdict(list)
    for p in phrases:
        k = p["key"]
        at_home = k in thing_of and squash(p["display"]) == squash(things[thing_of[k]]["name"])       # the phrase that is the very name comes first
        keys[thing_of.get(k) or "c:" + group[k]].append((at_home, p["df"], k))
    nodes, ids, at = [], {}, {}
    for node in sorted((n for n, c in count.items() if c >= min_works), key=lambda n: (-count[n], n)):
        ks = [k for _, _, k in sorted(keys.get(node, []), reverse=True)]
        if node.startswith("e:"):
            t = things[node]
            d = {"id": node, "kind": t["kind"], "name": t["name"]}
            known = {plain(w) for w in t["also"]}
            also = [w for w, _ in spelt[node].most_common(12) if w != t["name"] and plain(w) in known]
        else:
            g = node[2:]
            d = {"id": "c:" + graph_names.slug(g), "kind": "concept", "name": shown[g]}
            also = [shown[k] for k in ks if k != g]
            ks = [g]
        if d["id"] in ids:
            d["id"] += "-2"
        ids[d["id"]] = 1
        if ks:
            d["key"] = ks[0]
        if also:
            d["also"] = also[:6]
        d["n"] = count[node]
        at[node] = len(nodes)
        nodes.append(d)
    idea_names = {squash(d["name"]) for d in nodes if d["kind"] == "concept"} | {squash(shown[k]) for k in shown if k not in thing_of and k not in group}
    for d in nodes:                       # an idea and a thing of one name that are not one: "Notion (tool)" beside "notion"
        if d["kind"] != "concept" and squash(d["name"]) in idea_names:
            d["also"] = list(dict.fromkeys([d["name"], *d.get("also", [])]))
            d["name"] += " (" + {"org": "organisation"}.get(d["kind"], d["kind"]) + ")"
    mentions = {}
    for r in items:
        v = sorted(((s, n) for n, s in score.get(r["id"], {}).items() if n in at), key=lambda x: (-x[0], at[x[1]]))
        if v:
            mentions[r["id"]] = [at[n] for _, n in v]
    nodes, mentions, undone = correct(nodes, mentions, cfg.get("fixes") or {}, T, items)
    for i, v in mentions.items():
        for k in v:
            nodes[k].setdefault("_works", set()).add(i)
    edges, quality = together(items, nodes, mentions, T)
    for e in edges:                       # counted as a reader would: every work that has both
        e["n"] = len(nodes[e["a"]]["_works"] & nodes[e["b"]]["_works"])
    for d in nodes:
        d.pop("_works", None)
    more, quality["typed"] = typed(nodes, mentions, things, K, T, items)
    edges = correct_edges(edges + more, nodes, mentions, cfg.get("fixes") or {}, undone)
    if undone:
        print("graph: corrections that fit nothing on this map: " + "; ".join(undone))
        quality["corrections_undone"] = undone
    refs = graph_refs.all_refs(items, {i: " ".join(t) for i, t in T0.items()}, os.path.join(folder, "raw"), s2 or os.path.join(folder, "raw", "s2-refs"))
    touched = {x for e in refs for x in e[:2]}
    counts = {"works": N, "works_with_nodes": len(mentions), "nodes": dict(collections.Counter(n["kind"] for n in nodes)),
              "edges": dict(collections.Counter(e["kind"] for e in edges)), "refs": dict(collections.Counter(e[2] for e in refs)),
              "works_with_a_ref": len(touched), "shared_sentences_left_out": footers, "short_forms_joined": len(short)}
    return {"version": "graph.v1", "nodes": nodes, "mentions": mentions, "edges": edges, "refs": refs,
            "meta": {"made": datetime.date.today().isoformat(), "how": "code and two lists typed by hand (scripts/corpus/graph.py); no model, no spend",
                     "counts": counts, "quality": quality}}


# ---------------- edges ----------------
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"


def _pairs(lists, n):
    """The number of works each pair of nodes shares, as a dict."""
    from scipy.sparse import csr_matrix
    r = np.concatenate([np.full(len(v), k) for k, v in enumerate(lists)]) if lists else np.zeros(0, int)
    c = np.concatenate([np.asarray(v, int) for v in lists]) if lists else np.zeros(0, int)
    M = csr_matrix((np.ones(len(r), np.int32), (r, c)), shape=(len(lists), n))
    M.data[:] = 1
    C = (M.T @ M).tocoo()
    keep = (C.row < C.col) & (C.data >= EDGE_WORKS)
    return C.row[keep], C.col[keep], C.data[keep]


def npmi(c, a, b, N):
    p = np.minimum(c / N, 1 - 1e-9)       # a pair in every work is no reason to divide by nothing
    return np.log(c * N / (a * b)) / -np.log(p)


def together(items, nodes, mentions, T):
    lists, lens, once = [], [], set()
    for r in items:
        if r.get("twin_of"):
            continue                      # a preprint and its paper are one work
        t = re.sub(rf"\b(?:{MONTHS})\b|\d+|\W+", "", r["title"].lower())
        if (r["lens"], t) in once and len(t) > 8:
            continue                      # the same title each month
        once.add((r["lens"], t))
        v = mentions.get(r["id"])
        if v:
            lists.append(sorted(set(v[:TOP])))
            lens.append(r["lens"])
    n, N = len(nodes), len(lists)
    if not N:
        return [], {}
    deg = np.bincount(np.concatenate(lists), minlength=n)
    i, j, c = _pairs(lists, n)
    w = npmi(c, deg[i], deg[j], N)
    # chance: deal the nodes again over the works of each lens
    rng, null = np.random.default_rng(7), []
    size = np.array([len(v) for v in lists])
    for _ in range(DEALS):
        dealt = [None] * N
        for l in sorted(set(lens)):
            idx = [k for k in range(N) if lens[k] == l]
            pool = rng.permutation(np.concatenate([lists[k] for k in idx]))
            cut = np.cumsum([0] + [size[k] for k in idx])
            for m, k in enumerate(idx):
                dealt[k] = np.unique(pool[cut[m]:cut[m + 1]])
        d2 = np.bincount(np.concatenate(dealt), minlength=n)
        a, b, cc = _pairs(dealt, n)
        null.append((npmi(cc, d2[a], d2[b], N), cc))
    nw, nc = np.concatenate([x for x, _ in null]), np.concatenate([x for _, x in null])
    # the lowest bar, for each size of count, above which no more than FALSE of what is kept is chance
    bar = {}
    bands = [(4, 5), (6, 9), (10, 19), (20, 49), (50, 10 ** 9)]
    for lo, hi in bands:
        real, fake = w[(c >= lo) & (c <= hi)], nw[(nc >= lo) & (nc <= hi)]
        best = .9
        for t in np.arange(.9, .14, -.01):
            R, F = (real >= t).sum(), (fake >= t).sum() / DEALS
            if F > max(FALSE * R, .4):     # two pairs in the five deals are luck, whatever the share: a small map has few pairs
                break
            best = t
        bar[lo] = max(float(best), FLOOR[lo])
    need = np.select([c >= 50, c >= 20, c >= 10, c >= 6], [bar[50], bar[20], bar[10], bar[6]], bar[4])
    ok = w >= need
    quality = {"pairs_seen": int(len(w)), "pairs_above_chance": int(ok.sum()),
               "bar": {f"{lo} works or more": round(v, 2) for lo, v in bar.items()},
               "chance_pairs_above_the_bar": round(float((nw >= np.select([nc >= 50, nc >= 20, nc >= 10, nc >= 6], [bar[50], bar[20], bar[10], bar[6]], bar[4])).sum() / DEALS), 1)}
    two = 6 if N >= 5000 else 5           # two ideas need more works than a named thing and something else
    thing = np.array([d["kind"] != "concept" for d in nodes])
    ok &= thing[i] | thing[j] | (c >= two)
    word = np.array([d["kind"] == "concept" and " " not in d["name"] and "-" not in d["name"] for d in nodes])
    ok &= ~(word[i] & word[j]) | (w >= need + .04)      # two single words: they mean more things
    cand = [(float(w[k]), int(c[k]), int(i[k]), int(j[k])) for k in np.flatnonzero(ok) if not _nested(nodes[i[k]], nodes[j[k]])]
    cand = [x for x in cand if not _one_phrase(nodes[x[2]], nodes[x[3]], mentions, T)]
    # strength: NPMI, a little more for pairs that many works show
    cand.sort(key=lambda x: (-(x[0] + .03 * math.log(x[1])), x[2], x[3]))
    kept, out = collections.Counter(), []
    for x, k, a, b in cand:
        if kept[a] < KEEP or kept[b] < KEEP:
            if kept[a] >= 2 * KEEP or kept[b] >= 2 * KEEP:
                continue
            kept[a] += 1
            kept[b] += 1
            out.append({"a": a, "b": b, "kind": "together", "w": round(min(1.0, x), 2), "n": k})
    quality["kept"] = len(out)
    return out, quality


def _one_phrase(x, y, mentions, T):
    """Are two ideas the two halves of one phrase ("search", "engine") in most of the works that have both?"""
    if x["kind"] != "concept" or y["kind"] != "concept" or " " in x["name"] or " " in y["name"]:
        return False
    if "_works" not in x:
        return False
    both = sorted(x["_works"] & y["_works"])
    a, b = (re.escape(re.sub(r"s$", "", d["name"].lower())) for d in (x, y))
    rx = re.compile(rf"\b(?:{a}s?[ -]{b}|{b}s?[ -]{a})", re.I)
    return sum(bool(rx.search(" . ".join(T[i][:4]))) for i in both) >= .5 * len(both)


def _nested(x, y):
    """Is one name inside the other ("agent" and "coding agent")? Then that they share works says nothing."""
    for a in [x["name"], *x.get("also", []), x.get("key") or ""]:
        for b in [y["name"], *y.get("also", []), y.get("key") or ""]:
            s, t = ({w[:6] if len(w) > 7 else re.sub(r"(?:ing|s)$", "", w) for w in re.findall(r"[^\W_]+", v.lower())} for v in (a, b))
            if s and t and (s <= t or t <= s):
                return True
    return False


SAYS = re.compile(r"^(?:['\u2019]s?)?[\s,:]*(?:(?:new|own|latest|flagship|just|has|have|is|was|will|now|today|officially|and|the|its|their|a|an|for|with|in|open-sourced?|releas\w+|launch\w+|announc\w+|introduc\w+|unveil\w+|ship\w+|publish\w+|made|makes|built|builds|acquir\w+|buys|update[sd]?|model|models|agent|agents|app|tool|coding|AI|assistant|chatbot)\W+){0,4}$")
OF = re.compile(r"^\W{0,3}(?:(?:is|was|a|an|the|new|model|app|tool|agent|made|built|created|developed|released|launched|owned|maintained)\W+){0,4}(?:by|from|at|\()\W{0,3}$")
IS_A = re.compile(r"^\W{0,3}(?:(?:is|are|was|,|as|like|a|an|the|such|and|or|other|including|popular|new|open|source|open-source|fast|modern|based|powered|style|called|named|e\.g\.)\W*){0,6}$")


def typed(nodes, mentions, things, K, T, items):
    """The edges that say what a thing is: made-by (a tool or a model, and its maker), part-of, version-of (a model of a
    family) and kind-of (a thing or an idea, and the idea it is a kind of). Each is true by a list typed by hand, and is
    kept only with `why`: a work on this map that names both in one sentence, best of all one that says it."""
    at = {d["id"]: k for k, d in enumerate(nodes)}
    has = collections.defaultdict(dict)
    for i, v in mentions.items():
        for r, k in enumerate(v):
            has[k][i] = r
    norm = lambda s: re.sub(r"[-\s]+", " ", s.lower())
    idea = {}
    for k, d in enumerate(nodes):
        if d["kind"] == "concept":
            for w in [d.get("key") or "", d["name"], *d.get("also", [])]:
                idea.setdefault(norm(w), k)
    want, how = {}, collections.Counter()
    for k, d in enumerate(nodes):
        m = things.get(d["id"], {}).get("maker")
        if m in at and at[m] != k:
            a, b = d["kind"], nodes[at[m]]["kind"]
            want[k, at[m]] = "version-of" if a == b == "model" else "kind-of" if a == b == "method" else "made-by" if b == "org" and a != "org" else "part-of"
    by_name = {t["name"].lower(): i for i, t in things.items()}
    for l in K["things"]:
        left, _, right = l.partition(":")
        target = next((idea[norm(w.strip())] for w in left.split("|") if norm(w.strip()) in idea), None)
        for t in right.split(";") if target is not None else ():
            k = at.get(by_name.get(t.strip().lower()))
            if k is not None and k != target:
                want.setdefault((k, target), "kind-of")
    for l in K["versions"]:
        fam, _, rest = l.partition(":")
        for t in rest.split(";"):
            x, y = (at.get(by_name.get(w.strip().lower())) for w in (t, fam))
            if x is not None and y is not None:
                want[x, y] = "version-of"
    forms = {}
    for k in {x for p in want for x in p}:
        d = nodes[k]
        ws = [d["name"], *d.get("also", []), *(things.get(d["id"], {}).get("also") or []), d.get("key") or ""]
        alts = "|".join(re.escape(w).replace(r"\ ", r"[\s-]+").replace(r"\-", r"[\s-]?") for w in sorted({w for w in ws if len(w) > 1}, key=len, reverse=True))
        one = "|".join(re.escape(re.sub(r"s$", "", w)) for w in ws if d["kind"] == "concept" and len(w) > 3)
        forms[k] = re.compile(rf"(?<![\w-])(?:{alts}{'|(?:' + one + ')s?' if one else ''})(?!\w)", re.I if d["kind"] == "concept" else 0)
    out = []
    for (a, b), kind in sorted(want.items()):
        both = sorted(set(has[a]) & set(has[b]), key=lambda i: (has[a][i] + has[b][i], i))
        best = None
        if kind == "version-of" and nodes[a]["name"].lower().startswith(nodes[b]["name"].lower()):     # its name says it
            how["said"] += 1
            out.append({"a": a, "b": b, "kind": kind, "w": 1, "n": len(both), "why": min(has[a], key=lambda i: (has[a][i], i))})
            continue
        for i in both[:150]:
            title, own, others, long, spoken = T[i]
            for rank, t in ((0, title), (1, own), (2, long[:20000]), (3, others)):
                for s in re.split(r"(?<=[.!?])\s+|\n", t):
                    if len(s) > 600:
                        continue
                    for x in forms[a].finditer(s):
                        for y in forms[b].finditer(s):
                            if x.end() <= y.start():
                                gap, first = s[x.end():y.start()], "a"
                            elif y.end() <= x.start():
                                gap, first = s[y.end():x.start()], "b"
                            else:
                                continue
                            if len(gap) > 80:
                                continue
                            say = bool(IS_A.match(gap)) if kind == "kind-of" else bool(OF.match(gap)) if first == "a" else bool(SAYS.match(gap))
                            c = (not say, rank, len(gap), i)
                            if best is None or c < best:
                                best = c
            if best and not best[0] and best[1] == 0:
                break
        if best:
            how["said" if not best[0] else "in one sentence"] += 1
            out.append({"a": a, "b": b, "kind": kind, "w": 1, "n": len(both), "why": best[3]})
        else:
            how["no work says it, dropped"] += 1
    return out, dict(how)


# ---------------- corrections ----------------
def fixes(path):
    """areas/<area>/graph-fixes.yaml: what a person put right, done again on every build (docs/GRAPH.md)."""
    if not path or not os.path.exists(path):
        return {}
    import yaml
    got = yaml.safe_load(open(path, encoding="utf-8")) or {}
    odd = set(got) - {"join", "split", "retype", "rename", "drop", "drop_edges", "add"}
    if odd:
        raise SystemExit(f"{path}: {', '.join(sorted(odd))} is no kind of correction")
    return got


def named(nodes, what):
    """The place of the node a correction names, by its id or any of its names, or None."""
    w = plain(str(what)).strip()
    for test in (lambda d: d["id"] == what, lambda d: plain(d["name"]).strip() == w or d.get("key") == what, lambda d: w in [plain(x).strip() for x in d.get("also", [])]):
        hit = [k for k, d in enumerate(nodes) if test(d)]
        if hit:
            return hit[0]
    return None


def correct(nodes, mentions, fix, T, items):
    """Join, split, retype, rename and drop nodes as graph-fixes.yaml says. (nodes, mentions, what fitted nothing)"""
    undone, to = [], list(range(len(nodes)))

    def find(what, why):
        k = named(nodes, what)
        if k is None:
            undone.append(f"{why} {what}")
        return k
    nodes = [dict(d) for d in nodes]
    fresh = collections.defaultdict(list)
    for into, rest in (fix.get("join") or {}).items():
        a = find(into, "join")
        for w in rest if isinstance(rest, list) else [rest]:
            b = find(w, "join")
            if a is not None and b is not None and a != b:
                to[b] = a
                nodes[a]["also"] = list(dict.fromkeys([*nodes[a].get("also", []), nodes[b]["name"], *nodes[b].get("also", [])]))
                if nodes[b].get("key"):
                    nodes[a].setdefault("key", nodes[b]["key"])
    for w, spec in (fix.get("split") or {}).items():
        a = find(w, "split")
        if a is None:
            continue
        for new, words in spec.items():          # {its new name: the words that tell it from the other}
            rx = re.compile(r"\b(?:" + "|".join(re.escape(str(x)) for x in words) + r")\b")
            b = len(nodes)
            nodes.append({**{k: v for k, v in nodes[a].items() if k in ("kind",)}, "id": nodes[a]["id"].split(":")[0] + ":" + graph_names.slug(new), "name": new})
            to.append(b)
            fresh[a].append((rx, b))
    drop = {k for k in (find(w, "drop") for w in fix.get("drop") or []) if k is not None}
    for w, kind in (fix.get("retype") or {}).items():
        k = find(w, "retype")
        if k is not None:
            nodes[k]["kind"] = kind
    for w, name in (fix.get("rename") or {}).items():
        k = find(w, "rename")
        if k is not None:
            nodes[k].update(name=name, also=list(dict.fromkeys([nodes[k]["name"], *nodes[k].get("also", [])])))
    out = {}
    for i, v in mentions.items():
        got = []
        for k in v:
            for rx, b in fresh.get(k, ()):
                if rx.search(" ".join(T[i])):
                    k = b
                    break
            k = to[k]
            if k not in drop and k not in got:
                got.append(k)
        if got:
            out[i] = got
    n = collections.Counter(k for v in out.values() for k in v)
    keep = [k for k in range(len(nodes)) if n[k]]
    keep.sort(key=lambda k: (-n[k], nodes[k]["id"]))
    place = {k: x for x, k in enumerate(keep)}
    return [{**nodes[k], "n": n[k]} for k in keep], {i: [place[k] for k in v] for i, v in out.items()}, undone


def correct_edges(edges, nodes, mentions, fix, undone):
    """Drop and add edges as graph-fixes.yaml says; an edge it adds carries the work that shows it, or the first that names both."""
    gone = set()
    for a, b in fix.get("drop_edges") or []:
        x, y = named(nodes, a), named(nodes, b)
        if x is None or y is None:
            undone.append(f"drop_edges {a}, {b}")
        gone.add(frozenset((x, y)))
    edges = [e for e in edges if frozenset((e["a"], e["b"])) not in gone]
    for e in fix.get("add") or []:
        x, y = named(nodes, e["a"]), named(nodes, e["b"])
        both = [i for i, v in mentions.items() if x in v and y in v] if x is not None and y is not None else []
        why = e.get("why") or (both[0] if both else None)
        if x is None or y is None or not why:
            undone.append(f"add {e['a']}, {e['b']}")
            continue
        edges = [o for o in edges if not (o["a"] == x and o["b"] == y and o["kind"] == e["kind"])]
        edges.append({"a": x, "b": y, "kind": e["kind"], "w": float(e.get("w", 1)), "n": len(both), "why": why})
    return edges


def write(g, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(g, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--folder", default=paths.out())
    a.add_argument("--out")
    a.add_argument("--s2")
    a.add_argument("--hn", default=paths.find("research/hn-text/hn_text.jsonl") if paths.NAME == paths.DEFAULT else None)
    a = a.parse_args(argv)
    cfg = paths.config().get("graph") or {}
    out = a.out or (os.path.join(paths.ROOT, "runs", "ai-discourse-graph", "graph.json") if paths.NAME == paths.DEFAULT else os.path.join(a.folder, "graph.json"))
    s2 = a.s2 or (os.path.join(os.path.dirname(out), "raw", "s2-refs") if paths.NAME == paths.DEFAULT else None)
    cfg = {**cfg, "fixes": fixes(os.path.join(paths.AREA, "graph-fixes.yaml"))}
    more = os.path.join(paths.AREA, cfg["names"]) if cfg.get("names") else ""
    g = build(rows(os.path.join(a.folder, "items.jsonl")), a.folder, cfg, a.hn, s2, more)
    write(g, out)
    print(f"graph: {paths.rel(out)} " + json.dumps(g["meta"]["counts"]))
    print("  together: " + json.dumps(g["meta"]["quality"]))


if __name__ == "__main__":
    main()
