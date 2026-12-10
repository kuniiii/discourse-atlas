"""The graph of a map (docs/GRAPH.md): what its works name and are about, which ideas and things go together, and which
work points to which. Free, with no key and no model, and the same answer each time.

  .venv/bin/python -I scripts/corpus/stages.py graph --area NAME
  .venv/bin/python -I scripts/corpus/graph.py --area NAME [--folder DIR] [--out FILE] [--s2 DIR] [--hn FILE]

Reads the area's output folder: items.jsonl, phrases.json, item_phrases.json, raw/ (stories' own words and comments, feeds
and pages, raw/s2-refs/ from graph_fetch.py) and, when it is there, work/passages.jsonl (what was said in a talk). The
lists typed by hand are graph_names.txt (the named things) and graph_kinds.txt (which idea is a kind of which).

An area may say more under `graph:` in its area.yaml: `min_works` (a node needs this many, 3), `names` (a file of names
of its own, beside area.yaml), `people: false`.

Nodes. Every phrase of the map is an idea, except one that is a name on the list (it is that thing, typed) and one the
phrase review called a person. Spellings of one idea are joined: a phrase and the letters it goes by where the works
themselves write "long name (LN)", one word and two, British and American. A sentence that stands in four or more works
word for word (a sponsor's line, a channel's footer) names nothing.

Mentions. What the title names first, then what the text names. A name that turns up only in the comments on a story or on the
page it links to must turn up twice there, and one that is only said in a talk three times.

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
    """{id: (title, own words, comments on it, its long text or the page it links to, what is said in it)}. A story's own words are its own text and the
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
        (spoken if d.get("from") == "transcript" else read)[d["id"]].append(d.get("text") or "")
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
    for _, own, *_ in T.values():
        seen.update({s.strip().lower() for s in SENT.split(own) if len(s.strip()) > 25})
    common = {s for s, n in seen.items() if n >= 4}
    kept, cut = {}, {}
    for i, (t, own, *rest) in T.items():
        ss = SENT.split(own)
        kept[i] = (t, " ".join(s for s in ss if s.strip().lower() not in common), *rest)
        cut[i] = " ".join(s for s in ss if s.strip().lower() in common)
    return kept, cut, len(common)


# ---------------- ideas: joining their spellings ----------------
def kinds_file():
    out, at = collections.defaultdict(list), None
    for l in open(KINDS, encoding="utf-8"):
        l = l.strip()
        m = re.fullmatch(r"\[([\w ]+)\]", l)
        if m:
            at = m.group(1)
        elif l and not l.startswith("#"):
            out[at] += [l] if at == "alike" else [x.strip() for x in l.split(";") if x.strip()]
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
    return re.sub(r"[\s-]+", "", k)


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


# ---------------- nodes and mentions ----------------
def build(items, folder, cfg=None, hn_file=None, s2=None, names_more=""):
    cfg = cfg or {}
    min_works = int(cfg.get("min_works", MIN_WORKS))
    T0 = texts(items, folder, hn_file)
    T, cut, footers = without_footers(T0)
    things, _, _ = graph_names.load(more=names_more)
    K = kinds_file()
    phrases = [p for p in load_json(os.path.join(folder, "phrases.json"), {"phrases": []})["phrases"] if p.get("keep", True) and p.get("type") != "person"]
    ip = load_json(os.path.join(folder, "item_phrases.json"), {})
    ip = ip.get("items", ip)
    shown, types = {p["key"]: p["display"] for p in phrases}, {p["key"]: p.get("type") for p in phrases}
    no_idea = {plain(x) for x in K["not ideas"]}
    phrases = [p for p in phrases if plain(p["key"]) not in no_idea and plain(p["display"]) not in no_idea]
    # a phrase that is a name on the list is that thing
    thing_of = {}
    for p in phrases:
        for w in dict.fromkeys([p["display"], p["key"]]):
            h = graph_names.find(w, more=names_more)
            if len(h) == 1 and len(h[0][1].strip()) >= len(w.strip()) - 1:
                thing_of[p["key"]] = h[0][0]
                break
    exact = {}
    for i, t in things.items():
        for w in [t["name"], *t["also"]]:
            exact.setdefault(_key(w), i)
    for p in phrases:
        if p["key"] in exact and p["key"] not in thing_of and (p["display"] != p["display"].lower() or p.get("type") in ("product", "org", "method")):
            thing_of[p["key"]] = exact[p["key"]]
    group, short = ideas([p for p in phrases if p["key"] not in thing_of], T, K["alike"])

    score = collections.defaultdict(dict)               # item -> node id -> strength
    spelt = collections.defaultdict(collections.Counter)

    def give(i, node, s):
        score[i][node] = score[i].get(node, 0) + s
    df = collections.Counter(g for r in items for g in {group[k] for k in ip.get(r["id"], []) if k in group})
    N = len(items)
    for r in items:
        i = r["id"]
        title, own, others, long, spoken = T[i]
        found = collections.Counter()
        for node, w, at in graph_names.find(own, title, more=names_more):
            spelt[node][w] += 1
            found[node, "t" if at < len(title) else "o"] += 1
        for (node, where), n in found.items():
            give(i, node, 4 if where == "t" else 1 + .5 * math.log(n))
        for said, least in ((others, 2), (long, 2), (spoken, 3)):
            for node, n in collections.Counter(h[0] for h in graph_names.find(said, more=names_more, patterns=False) if h[0] != "e:hacker-news").items() if said else ():
                if n >= least or (node, "t") in found or (node, "o") in found:
                    give(i, node, .6 + .3 * math.log(n))
        low = " " + re.sub(r"[^\w]+", " ", title.lower()) + " "
        gone, left = plain(cut[i]), plain(title + " " + own) if cut[i] else ""
        for k in ip.get(i, []):
            if gone and any(f" {plain(w)}" in gone and f" {plain(w)}" not in left for w in (k, shown.get(k, k))):
                continue                  # only in a footer
            if k in group:
                g = group[k]
                intitle = f" {re.sub(r'[^\w]+', ' ', k)}" in low or f" {re.sub(r'[^\w]+', ' ', shown[k].lower())}" in low
                s = (2.5 if intitle else .4) + .12 * math.log(N / df[g])
                if score[i].get("c:" + g, 0) < s:
                    score[i]["c:" + g] = s
            elif k in thing_of and thing_of[k] not in score[i] and not things[thing_of[k]]["needs"]:
                give(i, thing_of[k], .8)
    count = collections.Counter(n for v in score.values() for n in v)
    keys = collections.defaultdict(list)
    for p in phrases:
        k = p["key"]
        keys[thing_of.get(k) or "c:" + group[k]].append((p["df"], k))
    nodes, ids, at = [], {}, {}
    for node in sorted((n for n, c in count.items() if c >= min_works), key=lambda n: (-count[n], n)):
        ks = [k for _, k in sorted(keys.get(node, []), reverse=True)]
        if node.startswith("e:"):
            t = things[node]
            d = {"id": node, "kind": t["kind"], "name": t["name"]}
            also = [w for w, _ in spelt[node].most_common(6) if w != t["name"]]
        else:
            g = node[2:]
            kind = {"product": "tool", "org": "org"}.get(types.get(g), "concept")     # the phrase review's word for it
            d = {"id": ("c:" if kind == "concept" else "e:") + graph_names.slug(g), "kind": kind, "name": shown[g]}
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
    mentions = {}
    for r in items:
        v = sorted(((s, n) for n, s in score.get(r["id"], {}).items() if n in at), key=lambda x: (-x[0], at[x[1]]))
        if v:
            mentions[r["id"]] = [at[n] for _, n in v]
    edges, quality = together(items, nodes, mentions)
    edges += families(nodes, mentions, things, K)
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
    p = c / N
    return np.log(c * N / (a * b)) / -np.log(p)


def together(items, nodes, mentions):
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
            if R and F / R > FALSE:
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


def _nested(x, y):
    """Is one name inside the other ("agent" and "coding agent")? Then that they share works says nothing."""
    for a in [x["name"], *x.get("also", []), x.get("key") or ""]:
        for b in [y["name"], *y.get("also", []), y.get("key") or ""]:
            s, t = ({w[:6] if len(w) > 7 else re.sub(r"(?:ing|s)$", "", w) for w in re.findall(r"[^\W_]+", v.lower())} for v in (a, b))
            if s and t and (s <= t or t <= s):
                return True
    return False


def families(nodes, mentions, things, K):
    at = {d["id"]: k for k, d in enumerate(nodes)}
    has = collections.defaultdict(set)
    for i, v in mentions.items():
        for k in v:
            has[k].add(i)
    out = []
    for k, d in enumerate(nodes):
        m = things.get(d["id"], {}).get("maker") if d["id"].startswith("e:") else None
        if m in at:
            same = things[m]["kind"] == d["kind"] == "model" or things[m]["kind"] == d["kind"] and d["kind"] in ("method", "dataset")
            out.append({"a": k, "b": at[m], "kind": "kind-of" if same else "part", "w": 1, "n": len(has[k] & has[at[m]])})
    norm = lambda s: re.sub(r"[-\s]+", " ", s.lower())
    heads, no = {norm(h) for h in K["heads"]}, {norm(x) for x in K["not"]}
    key = {}
    for k, d in enumerate(nodes):
        if d["kind"] == "concept":
            for w in [d["key"], *d.get("also", [])]:
                key.setdefault(norm(w), k)
    for k, d in enumerate(nodes):
        ws = norm(d["key"]).split() if "key" in d and d["kind"] == "concept" else []
        if len(ws) < 2 or " ".join(ws) in no:
            continue
        for a in range(1, len(ws)):
            h = " ".join(ws[a:])
            if h in heads and h in key and key[h] != k and nodes[key[h]]["n"] >= d["n"] / 2:
                out.append({"a": k, "b": key[h], "kind": "kind-of", "w": 1, "n": len(has[k] & has[key[h]])})
                break
    return out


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
    more = os.path.join(paths.AREA, cfg["names"]) if cfg.get("names") else ""
    g = build(rows(os.path.join(a.folder, "items.jsonl")), a.folder, cfg, a.hn, s2, more)
    write(g, out)
    print(f"graph: {paths.rel(out)} " + json.dumps(g["meta"]["counts"]))
    print("  together: " + json.dumps(g["meta"]["quality"]))


if __name__ == "__main__":
    main()
