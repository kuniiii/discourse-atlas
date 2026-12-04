"""The free side of the query trial: everything that needs no paid call. Read-only on corpus/; writes research/jev-query/free.json.

  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 .venv/bin/python -I research/jev-query/prep.py

Per query in queries.json it computes:
  filters    years, venues and source words named in the query, by regular expressions (code, instant, in the browser)
  fuzzy      typo-tolerant word match on work titles and on the kept phrases (code, instant, in the browser)
  emb        the query placed in the map's space (embeddinggemma-300m, local, free; asif per lens: unit((q - mu_L) @ M_L)
             against that lens's works, as research/rich-space/map/probe_rich.py does), the nearest works, and the
             region and cluster vote of the 50 nearest (cosine-weighted). On the site this step needs the model: a small
             server, or a smaller model in the browser.
  terms      candidate phrases for Jev: the phrases nearest the centroid of the 30 nearest works, the phrases most
             over-represented in the 100 nearest works (log-odds against the corpus), and the fuzzy phrase matches.
Works only: a preprint of a venue paper (twin_of) is left out, as on the map (16,057 dots).
"""
import json, math, os, re, sys, time, collections
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "research", "jev-query")
W = os.path.join(ROOT, "corpus", "work")
PREFIX = "task: search result | query: "  # the query prefix of research/flaneur/out-gemma-rich-coral0.3-richmap-searchq
STOP = set("a an the of for and or in on to with about what whats what's how does do is are who where which that this from by vs versus "
           "says say think thinks doing use using new into at it its as be".split())

items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
ids = json.load(open(os.path.join(W, "space-gemma-rich-full-coral0.3.ids.json")))
row = {i: n for n, i in enumerate(ids)}
S = np.load(os.path.join(W, "space-gemma-rich-full-coral0.3.npy"))[[row[r["id"]] for r in items]].astype(np.float32)
TF = np.load(os.path.join(W, "space-gemma-rich-full-coral0.3-tf.npz"))
MU = {str(L): TF["mu"][k].astype(np.float32) for k, L in enumerate(TF["lenses"])}
MM = {str(L): TF["M"][k].astype(np.float32) for k, L in enumerate(TF["lenses"])}
work = np.array([not r.get("twin_of") for r in items])
lens = np.array([r["lens"] for r in items])
M = {m["id"]: m for m in json.load(open(os.path.join(ROOT, "corpus", "map.json")))["items"]}
NAMES = json.load(open(os.path.join(W, "names-map.json")))
REG = {int(k): v["name"] for k, v in NAMES["regions"].items()}
CLU = {int(k): v["name"] for k, v in NAMES["clusters"].items()}
idx = {r["id"]: n for n, r in enumerate(items)}
PH = [p for p in json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]
      if p["keep"] and p["type"] in ("topic", "product", "method") and p["df"] >= 5]  # the phrase map's 3,475


def toks(s):
    return [t for t in re.findall(r"[a-z0-9][a-z0-9+#'.-]*[a-z0-9+#]|[a-z0-9]", s.lower().replace("’", "'"))]


def lev(a, b, cap=2):
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    pp, prev = None, list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
            if pp and j > 1 and ca == b[j - 2] and a[i - 2] == cb:  # a swap of two letters counts once
                cur[j] = min(cur[j], pp[j - 2] + 1)
        pp, prev = prev, cur
    return prev[-1]


# ---- fuzzy index: what a browser library (uFuzzy, Fuse) would do, written out so the trial is self-contained
DOCS = [("work", r["id"], r["title"] + (" " + r.get("one_liner", "") if r["lens"] == "yc" else "")) for r in items if not r.get("twin_of")]
DOCS += [("term", p["key"], p["display"]) for p in PH]
DOCS += [("region", str(k), v) for k, v in REG.items()] + [("cluster", str(k), v) for k, v in CLU.items()]
DT = [set(toks(d[2])) for d in DOCS]
DF = collections.Counter(t for s in DT for t in s)
VOCAB = sorted(DF)
INV = collections.defaultdict(list)
for n, s in enumerate(DT):
    for t in s:
        INV[t].append(n)


def expand(t):
    """Vocabulary words a query word matches: exact (1.0), prefix of 3+ letters (0.8), one edit for 5+ letters or two
    for 8+ (0.7). Returns {word: weight}."""
    out = {t: 1.0} if t in DF else {}
    for v in VOCAB:
        if v == t:
            continue
        if len(t) >= 3 and v.startswith(t):
            out[v] = max(out.get(v, 0), 0.8)
        elif len(t) >= 5 and abs(len(v) - len(t)) <= 2 and v[0] == t[0] and lev(t, v) <= (2 if len(t) >= 8 else 1):
            out[v] = max(out.get(v, 0), 0.7)
    return out


def fuzzy(q):
    qt = [t for t in toks(q) if t not in STOP]
    score = collections.Counter()
    hits = collections.defaultdict(set)
    corrected = {}
    for t in qt:
        ex = expand(t)
        if ex and t not in DF:
            corrected[t] = max(ex, key=lambda v: (ex[v], DF[v]))
        w_idf = math.log(len(DOCS) / (1 + min([DF[v] for v in ex] or [len(DOCS)])))
        best = collections.defaultdict(float)
        for v, w in ex.items():
            for n in INV[v]:
                best[n] = max(best[n], w)
        for n, w in best.items():
            score[n] += w * w_idf
            hits[n].add(t)
    tot = sum(math.log(len(DOCS) / (1 + min([DF[v] for v in expand(t)] or [len(DOCS)]))) for t in qt) or 1
    res = []
    for n, s in score.most_common():
        res.append({"kind": DOCS[n][0], "id": DOCS[n][1], "text": DOCS[n][2], "score": round(s / tot, 3), "words": len(hits[n]) / max(1, len(qt))})
    res.sort(key=lambda r: (-r["words"], -r["score"], len(r["text"])))
    full = [r for r in res if r["words"] == 1]
    return qt, corrected, res, len(full)


# ---- filters by code: what the query names outright
VENUES = {"chi": "CHI", "uist": "UIST", "cscw": "PACM HCI", "dis": "DIS", "iui": "IUI", "c&c": "C&C", "arxiv": "arXiv cs.HC"}
SRC = [(r"\b(talks?|ai engineer|world'?s fair|config|hatch)\b", "talks"), (r"\b(papers?|research|chi|uist|iui|cscw|arxiv|hci)\b", "research"),
       (r"\b(hacker news|hn)\b", "news"), (r"\b(yc|y combinator|startups?|companies|company)\b", "yc"),
       (r"\b(podcasts?|lenny'?s|latent space|how i ai|dive club|pragmatic engineer)\b", "podcasts")]


SHOWS = {r"lenny'?s": "Lenny's Podcast", r"latent space": "Latent Space", r"how i ai": "How I AI", r"dive club": "Dive Club",
         r"pragmatic engineer": "The Pragmatic Engineer", r"world'?s fair": "World's Fair", r"\bconfig\b": "Config", r"\bhatch\b": "Hatch",
         r"\bschema\b": "Schema"}


def filters(q):
    ql = q.lower()
    return {"years": sorted(set(re.findall(r"\b(2025|2026)\b", ql))), "venues": [v for k, v in VENUES.items() if re.search(rf"(?<![a-z]){re.escape(k)}(?![a-z])", ql)],
            "sources": [s for rx, s in SRC if re.search(rx, ql)], "shows": [v for k, v in SHOWS.items() if re.search(k, ql)],
            "recent": bool(re.search(r"\b(new|latest|recent|rising|lately|now)\b", ql))}


# ---- phrase vectors in the map's space: the mean of their works' rows
pv = np.zeros((len(PH), S.shape[1]), dtype=np.float32)
ph_items = []
for k, p in enumerate(PH):
    rows = [idx[i] for i in p["ids"] if i in idx and work[idx[i]]]
    ph_items.append(rows)
    pv[k] = S[rows].mean(0) if rows else 0
pv /= np.maximum(np.linalg.norm(pv, axis=1, keepdims=True), 1e-9)
ph_df = np.array([len(r) for r in ph_items], dtype=np.float64)
item_ph = collections.defaultdict(list)
for k, rows in enumerate(ph_items):
    for n in rows:
        item_ph[n].append(k)
NW = int(work.sum())


def embed(qs):
    os.environ.setdefault("FASTEMBED_CACHE_PATH", os.path.expanduser("~/.cache/fastembed"))
    from fastembed import TextEmbedding
    m = TextEmbedding(model_name="google/embeddinggemma-300m", threads=4, local_files_only=True)
    t0 = time.time()
    E = np.array(list(m.embed([PREFIX + q for q in qs])), dtype=np.float32)
    return E / np.linalg.norm(E, axis=1, keepdims=True), (time.time() - t0) / len(qs)


def near(q):
    s = np.full(len(items), -9.0, dtype=np.float32)
    for L in MU:
        m = (lens == L) & work
        v = (q - MU[L]) @ MM[L]
        s[m] = S[m] @ (v / np.linalg.norm(v))
    z = np.full(len(items), -9.0, dtype=np.float32)  # merged ranking: each lens's scores as z over its own works
    for L in MU:
        m = (lens == L) & work
        z[m] = (s[m] - s[m].mean()) / s[m].std()
    return s, z


def brief(n, s=None):
    r = items[n]
    d = {"id": r["id"], "lens": r["lens"], "src": r.get("venue") or r.get("source_label"), "date": r.get("month") or r.get("date"),
         "title": r["title"][:140], "region": M[r["id"]]["region"], "cluster": M[r["id"]]["cluster"]}
    if s is not None:
        d["cos"] = round(float(s), 3)
    return d


def main():
    Q = json.load(open(os.path.join(HERE, "queries.json")))
    E, per_q = embed([x["q"] for x in Q])
    out = {"made": time.strftime("%Y-%m-%d %H:%M"), "embed_seconds_per_query_batch": round(per_q, 3), "queries": []}
    for x, q in zip(Q, E):
        t0 = time.time()
        qt, corrected, fz, nfull = fuzzy(x["q"])
        t_fuzzy = time.time() - t0
        s, z = near(q)
        order = np.argsort(-z)
        top = [int(n) for n in order[:300] if work[n]]
        # region and cluster vote of the 50 nearest (cosine-weighted by z)
        rv, cv = collections.Counter(), collections.Counter()
        for n in top[:50]:
            rv[M[items[n]["id"]]["region"]] += float(z[n])
            cv[M[items[n]["id"]]["cluster"]] += float(z[n])
        tr, tc = sum(rv.values()), sum(cv.values())
        # terms: nearest the centroid of the 30 nearest works
        cen = S[top[:30]].mean(0)
        cen /= np.linalg.norm(cen)
        pc = pv @ cen
        near_terms = [int(k) for k in np.argsort(-pc)[:80]]
        # terms over-represented in the 100 nearest works (log-odds with a +1 prior), at least 3 of them
        cnt = collections.Counter(k for n in top[:100] for k in item_ph[n])
        lo = {k: math.log((c + 1) / (100 - c + 1)) - math.log((ph_df[k] + 1) / (NW - ph_df[k] + 1)) for k, c in cnt.items() if c >= 3}
        pop_terms = sorted(lo, key=lambda k: -lo[k])[:40]
        key2k = {p["key"]: k for k, p in enumerate(PH)}
        fz_terms = [key2k[r["id"]] for r in fz if r["kind"] == "term"][:30]
        cand = []
        for k in fz_terms + near_terms + pop_terms:
            if k not in cand:
                cand.append(k)
        terms = [{"key": PH[k]["key"], "display": PH[k]["display"], "df": int(ph_df[k]), "cos": round(float(pc[k]), 3),
                  "in_top100": cnt.get(k, 0), "logodds": round(lo[k], 2) if k in lo else None,
                  "from": [w for w, L in (("fuzzy", fz_terms), ("near", near_terms), ("pops", pop_terms)) if k in L],
                  "lens": {a: b for a, b in PH[k]["df_lens"].items() if b}} for k in cand]
        per_lens = {L: [brief(int(n), s[n]) for n in order if lens[n] == L and work[n]][:5] for L in MU}
        out["queries"].append({**x, "filters": filters(x["q"]), "fuzzy": {
            "words": qt, "corrected": corrected, "n_all_words": nfull, "ms": round(t_fuzzy * 1000),
            "works": [r for r in fz if r["kind"] == "work"][:10], "terms": [r for r in fz if r["kind"] == "term"][:10],
            "groups": [r for r in fz if r["kind"] in ("region", "cluster")][:5]},
            "emb": {"top": [brief(n, z[n]) for n in top[:40]], "per_lens": per_lens,
                    "rank": [[items[n]["id"], round(float(z[n]), 3)] for n in top[:300]],
                    "rank_lens": {L: [[items[int(n)]["id"], round(float(z[n]), 3)] for n in order if lens[n] == L and work[n]][:150] for L in MU},
                    "regions": [[REG[k], round(v / tr, 3)] for k, v in rv.most_common(5)],
                    "clusters": [[CLU[k], round(v / tc, 3)] for k, v in cv.most_common(6)]},
            "terms": terms})
        print(x["id"], x["q"], "| fuzzy", len(fz), "full", nfull, corrected, "| terms", len(terms), "| region", out["queries"][-1]["emb"]["regions"][0], flush=True)
    json.dump(out, open(os.path.join(HERE, "free.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
