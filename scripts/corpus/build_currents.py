"""Step 5: currents from the bottom up. Phrases that turn up together in the same items form a community; the
community is a candidate current. Its time line is the share of items in each lens and half-year that use any of
its phrases. When the round-1 model currents (data/currents.json, not public) are on disk, they are kept as an
overlay: for each old current, how many of its items each new community holds; without that file old_overlay is empty.

Graph: kept topic and product phrases in 6 or more items. Edge when two phrases share 3 or more items and their
normalised PMI is 0.1 or more; weight = NPMI x log(1 + shared items). An item belongs to a community when it
carries two of its phrases or one multi-word phrase of it. Communities: Louvain (networkx, seed 1, resolution 3.0; 1.0 gave far fewer, too coarse communities); communities under
5 phrases are dropped (the count is in corpus/currents.json). Writes corpus/currents.json (names come later from a model, labelled).

Voters (sources-history.md): only items fitted in the pooled views (in_fit: arXiv capped at a quarter-balanced sample,
preprints of venue papers left to the venue paper); podcasts and Hacker News titles (one phrase each, median) do not
vote and are placed afterwards. Fractional counting: within an item with k graph phrases, each pair counts 1/(k-1), so
each phrase in an item links with a total weight of 1 and an item weighs k/2, not k(k-1)/2: an item with many phrases (a
chaptered talk, a long abstract) still weighs more, but linearly, not by the square (Perianes-Rodriguez, Waltman and
van Eck 2016). The 3-shared-items floor and NPMI use whole counts; the edge weight uses the fractional one.
Each of the 30 consensus runs draws its own quarter-balanced sample of CAP arXiv papers (seeded by run), builds its
graph and runs Louvain once, so the currents do not hang on one draw (a first build with one fixed sample moved more
between draws, ARI 0.55, than between 90% resamples, 0.68; sources-history.md). The described graph (edges, core
phrases) averages the 30 graphs.

Frozen communities (area.yaml currents.frozen, since 5 Dec 2026): Louvain's result depends on the order the phrases
enter the graph, and that order (phrases.json, by document frequency) moves when a non-voting source such as a podcast
show is added, though the graph itself does not change. With currents.frozen naming a file, the communities, their
order and stability are taken from it, after a check that the averaged graph is the one they were found on (the same
phrases, edges and weights to 9 decimals: graph_fingerprint); membership, counts, shares, core phrases and edges are
recomputed from today's items. A changed graph stops the build: remove currents.frozen to find the communities again.
  .venv/bin/python -I scripts/corpus/build_currents.py --freeze   write the frozen file from this build's currents.json
"""
import json, os, math, collections, itertools, sys
import networkx as nx

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402
import sources  # noqa: E402

CFG = paths.config().get("currents") or {}
VOTERS = CFG.get("voters") or {}
EX_LENSES, EX_SOURCES = set(VOTERS.get("exclude_lenses") or []), set(VOTERS.get("exclude_sources") or [])
DRAWN = sources.by_id(VOTERS["drawn"]) if VOTERS.get("drawn") else None
RUNS = int(CFG.get("runs", 30))
CAP = int(DRAWN["cap"]) if DRAWN else 0
MIN_ITEMS, MAX_ITEMS, MIN_SHARED = int(CFG.get("min_items", 6)), int(CFG.get("max_items", 600)), int(CFG.get("min_shared", 3))
NPMI_MIN, KEEP_TOGETHER, MIN_PHRASES = float(CFG.get("npmi", 0.1)), float(CFG.get("consensus", 0.6)), int(CFG.get("min_phrases", 5))


def source_id(r):
    return sources.source_of(r)["id"]


def capped_draw(items, seed, cap=CAP):
    """A quarter-balanced sample of the arXiv papers that can vote (preprints of venue papers excluded), as a sorted
    list (sampling.quarter_sample; the seed strings are the ones every committed currents.json was made with)."""
    from sampling import quarter_sample
    byq = collections.defaultdict(list)
    if DRAWN is None:
        return []
    for i, r in items.items():
        if source_id(r) == DRAWN["id"] and not r.get("twin_of"):
            byq[r["quarter"]].append(i)
    return quarter_sample(byq, cap, seed)


def base_voters(items):
    """Items that always vote (area.yaml currents.voters): not the excluded lenses (podcasts) or sources (Hacker News
    titles), not preprints of venue papers, not the drawn stream (arXiv, which votes through its draw)."""
    drawn = DRAWN["id"] if DRAWN else None
    return {i for i, r in items.items() if r["lens"] not in EX_LENSES and source_id(r) not in EX_SOURCES
            and not r.get("twin_of") and source_id(r) != drawn}


def graph_keys(items, P):
    """The graph's phrases: kept topic and product phrases in 6 to 599 fitted voting items. The phrase set is fixed on
    the fitted voters (arXiv at its fitted sample), so every draw uses the same nodes; podcasts and Hacker News do not
    count. Shared with the checks that describe the graph (corpus/work/chapter-fix-2026-12-02/shapes.py)."""
    sid = {i: source_id(r) for i, r in items.items()}
    voter = lambda i: items[i]["lens"] not in EX_LENSES and sid[i] not in EX_SOURCES and items[i].get("in_fit", True)
    nonpod = lambda k: sum(1 for i in P[k]["ids"] if voter(i))
    return [k for k, p in P.items() if p["keep"] and p["type"] in ("topic", "product") and MIN_ITEMS <= nonpod(k) < MAX_ITEMS]


def build_graph(P, keys, voters, fractional=True):
    per = collections.defaultdict(list)
    dfn = {}
    for k in keys:
        ids = [i for i in P[k]["ids"] if i in voters]
        dfn[k] = len(ids)
        for i in ids:
            per[i].append(k)
    N = len(voters)
    co, cof = collections.Counter(), collections.Counter()
    for ph in per.values():
        ph = sorted(set(ph))
        frac = 1 / (len(ph) - 1) if len(ph) > 1 else 0
        for a, b in itertools.combinations(ph, 2):
            # skip a phrase and its own parent or child: they co-occur by construction
            if a in b.split() or b in a.split() or a.endswith(" " + b) or b.endswith(" " + a) or a.startswith(b + " ") or b.startswith(a + " "):
                continue
            co[(a, b)] += 1
            cof[(a, b)] += frac
    G = nx.Graph()
    G.add_nodes_from(keys)
    for (a, b), c in co.items():
        if c < MIN_SHARED or not dfn[a] or not dfn[b]:
            continue
        pa, pb, pab = dfn[a] / N, dfn[b] / N, c / N
        npmi = math.log(pab / (pa * pb)) / -math.log(pab)
        if npmi >= NPMI_MIN:
            G.add_edge(a, b, weight=npmi * (math.log1p(cof[(a, b)] * 10) if fractional else math.log1p(c)), npmi=round(npmi, 3), n=c)
    return G


def consensus_draws(items, P, keys, res, seeds, base=None, fractional=True):
    """One Louvain run per draw (seeded by the run); pairs together in 60% of runs or more stay together; Louvain once
    more on that consensus graph. Returns the communities, their stability, the mean single-run agreement (ARI) and the
    averaged graph."""
    base = base_voters(items) if base is None else base
    runs, graphs = [], []
    for n, sd in enumerate(seeds):
        G = build_graph(P, keys, base | set(capped_draw(items, sd)), fractional)
        graphs.append(G)
        part = nx.community.louvain_communities(G, weight="weight", resolution=res, seed=n)
        runs.append({k: m for m, c in enumerate(part) for k in c})
    U = nx.Graph()
    U.add_nodes_from(keys)
    acc = collections.defaultdict(list)
    for G in graphs:
        for a, b, d in G.edges(data=True):
            acc[tuple(sorted((a, b)))].append(d)
    for (a, b), ds in acc.items():
        U.add_edge(a, b, weight=sum(d["weight"] for d in ds) / len(graphs), npmi=round(sum(d["npmi"] for d in ds) / len(ds), 3),
                   n=round(sum(d["n"] for d in ds) / len(ds)), in_runs=len(ds))
    together = {e: sum(1 for r in runs if r[e[0]] == r[e[1]]) / len(runs) for e in acc}
    H = nx.Graph()
    H.add_nodes_from(keys)
    for e, f in together.items():
        if f >= KEEP_TOGETHER:
            H.add_edge(*e, weight=f * U[e[0]][e[1]]["weight"])
    comms = nx.community.louvain_communities(H, weight="weight", resolution=res, seed=1)
    stab = {}
    for c in comms:
        pairs = [together[tuple(sorted(e))] for e in U.subgraph(c).edges()]
        stab[frozenset(c)] = round(math.fsum(pairs) / len(pairs), 3) if pairs else 0.0
    from sklearn.metrics import adjusted_rand_score
    aris = [adjusted_rand_score([runs[i][k] for k in keys], [runs[j][k] for k in keys]) for i in range(0, len(runs), 3) for j in range(i + 1, len(runs), 3)]
    return comms, stab, round(sum(aris) / len(aris), 3), U


def consensus(G, res):
    """Louvain is unstable: a small change in counts reshuffles its communities. So run it RUNS times with different
    seeds, count how often each linked pair of phrases lands together, keep pairs together in at least 60% of runs,
    and run Louvain once more on that consensus graph. Each community gets a stability score: the mean share of runs
    in which its linked phrase pairs were together."""
    runs = []
    for sd in range(RUNS):
        part = nx.community.louvain_communities(G, weight="weight", resolution=res, seed=sd)
        runs.append({k: n for n, c in enumerate(part) for k in c})
    together = {}
    for a, b in G.edges():
        together[(a, b)] = sum(1 for r in runs if r[a] == r[b]) / RUNS
    H = nx.Graph()
    H.add_nodes_from(G.nodes())
    for (a, b), f in together.items():
        if f >= KEEP_TOGETHER:
            H.add_edge(a, b, weight=f * G[a][b]["weight"])
    comms = nx.community.louvain_communities(H, weight="weight", resolution=res, seed=1)
    stab = {}
    for c in comms:
        pairs = [together[(a, b)] if (a, b) in together else together.get((b, a)) for a, b in G.subgraph(c).edges()]
        pairs = [x for x in pairs if x is not None]
        stab[frozenset(c)] = round(sum(pairs) / len(pairs), 3) if pairs else 0.0
    from sklearn.metrics import adjusted_rand_score
    keys = sorted(G.nodes())
    aris = [adjusted_rand_score([runs[i][k] for k in keys], [runs[j][k] for k in keys]) for i in range(0, RUNS, 3) for j in range(i + 1, RUNS, 3)]
    return comms, stab, round(sum(aris) / len(aris), 3)


def averaged_graph(items, P, keys, seeds, base=None, fractional=True):
    """The averaged graph of the consensus runs (as consensus_draws builds it), without running Louvain."""
    base = base_voters(items) if base is None else base
    graphs = [build_graph(P, keys, base | set(capped_draw(items, sd)), fractional) for sd in seeds]
    U = nx.Graph()
    U.add_nodes_from(keys)
    acc = collections.defaultdict(list)
    for G in graphs:
        for a, b, d in G.edges(data=True):
            acc[tuple(sorted((a, b)))].append(d)
    for (a, b), ds in acc.items():
        U.add_edge(a, b, weight=sum(d["weight"] for d in ds) / len(graphs), npmi=round(sum(d["npmi"] for d in ds) / len(ds), 3),
                   n=round(sum(d["n"] for d in ds) / len(ds)), in_runs=len(ds))
    return U


def graph_fingerprint(U):
    """sha256 of the averaged graph: its phrases, and its edges with weights to 9 decimals, in key order (the float
    sums move in the last bits with the order items are read in, so exact weights would not compare)."""
    import hashlib
    rows = sorted(U.nodes()) + sorted(f"{min(a, b)}|{max(a, b)}|{d['weight']:.9f}|{d['in_runs']}" for a, b, d in U.edges(data=True))
    return hashlib.sha256("\n".join(rows).encode()).hexdigest()


def describe(comms, stab, G, items, P, denom, old_items, order=None):
    """One row per community, in a fixed order whatever the hash seed: communities by summed df (ties by their first
    phrase), or in `order` (frozen communities); phrases by df (ties by key), core phrases by strength (ties by key),
    edges by weight (ties by a, b)."""
    out = []
    for c in (order or sorted(comms, key=lambda c: (-sum(P[k]["df"] for k in c), min(c)))):
        ph = sorted(c, key=lambda k: (-P[k]["df"], k))
        # membership: an item belongs if it carries two of the community's phrases, or one multi-word phrase;
        # a single one-word phrase ("law", "flash") is too ambiguous to pull an item in on its own
        hits = collections.Counter(i for k in ph for i in P[k]["ids"])
        multi = {i for k in ph if " " in k for i in P[k]["ids"]}
        ids = sorted(i for i, n in hits.items() if n >= 2 or i in multi)
        loose = len(hits)
        sub = G.subgraph(ph)
        # a subgraph view walks its nodes in set order, which moves with the hash seed: so every edge is written with
        # its two phrases in key order, and weights are summed with fsum, whose result does not depend on the order
        strength = {k: round(math.fsum(d["weight"] for _, _, d in sub.edges(k, data=True)), 2) for k in ph}
        core = sorted(ph, key=lambda k: (-strength[k], k))[:12]
        lp = collections.Counter((items[i]["lens"], items[i]["period"]) for i in ids)
        share = {f"{L}|{p}": round(lp[(L, p)] / denom[(L, p)], 4) for (L, p) in denom if lp[(L, p)]}
        es = [(min(a, b), max(a, b), d) for a, b, d in sub.edges(data=True)]
        edges = [{"a": a, "b": b, "npmi": d["npmi"], "n": d["n"]} for a, b, d in sorted(es, key=lambda e: (-e[2]["weight"], e[0], e[1]))[:60]]
        overlay = sorted(({"old": oi, "name": o["name"], "shared": len(o["ids"] & set(ids)), "of_old": len(o["ids"])}
                          for oi, o in old_items.items() if o["ids"] & set(ids)), key=lambda x: (-x["shared"], x["old"]))[:4]
        out.append({"id": len(out), "phrases": ph, "core": core, "n_items": len(ids), "stability": stab[frozenset(c)], "n_items_any_phrase": loose,
                    "lens": dict(collections.Counter(items[i]["lens"] for i in ids)), "count": {f"{a}|{b}": n for (a, b), n in lp.items()},
                    "share": share, "edges": edges, "old_overlay": overlay, "ids": ids})
    return out


def main():
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from preflight import need
    need("build_currents.py", [(paths.out_rel("items.jsonl"), "make corpus"), (paths.out_rel("phrases.json"), "make phrases")])
    items = {json.loads(l)["id"]: json.loads(l) for l in open(paths.out("items.jsonl"))}
    PJ = json.load(open(paths.out("phrases.json")))
    P = {p["key"]: p for p in PJ["phrases"]}
    keys = graph_keys(items, P)
    res = float(os.environ.get("RES", CFG.get("resolution", 3.0)))
    frozen_rel = CFG.get("frozen")
    if "--freeze" in sys.argv:   # write the frozen file from the currents.json on disk and the graph of these inputs
        cur = json.load(open(paths.out("currents.json")))
        U = averaged_graph(items, P, keys, [f"run{n}" for n in range(RUNS)])
        assert {k for c in cur["communities"] for k in c["phrases"]} <= set(U.nodes()), "currents.json is not from this graph"
        json.dump({"made": "scripts/corpus/build_currents.py --freeze: the communities of corpus/currents.json, in order, "
                           "with the fingerprint of the graph they were found on (build_currents.py docstring)",
                   "fingerprint": graph_fingerprint(U), "graph": cur["graph"], "consensus": cur["consensus"],
                   "communities": [{"id": c["id"], "phrases": sorted(c["phrases"]), "stability": c["stability"]} for c in cur["communities"]]},
                  open(os.path.join(ROOT, frozen_rel or "corpus/currents-frozen.json"), "w"), ensure_ascii=False, indent=0)
        print("froze", len(cur["communities"]), "communities into", frozen_rel or "corpus/currents-frozen.json")
        return
    order = None
    if frozen_rel:
        F = json.load(open(os.path.join(ROOT, frozen_rel)))
        G = averaged_graph(items, P, keys, [f"run{n}" for n in range(RUNS)])
        fp = graph_fingerprint(G)
        if fp != F["fingerprint"]:
            sys.exit(f"build_currents: the graph differs from the one the frozen communities ({frozen_rel}) were found on "
                     f"(fingerprint {fp[:12]} against {F['fingerprint'][:12]}): the voters or their phrases changed. Remove "
                     "currents.frozen from area.yaml to find the communities again (their names then need a new naming step).")
        order = [frozenset(c["phrases"]) for c in F["communities"]]
        comms, stab, run_agree = order, {c: f["stability"] for c, f in zip(order, F["communities"])}, F["consensus"]["single_run_agreement_ari"]
        print("frozen communities:", len(order), "from", frozen_rel, "(graph fingerprint matches)")
    else:
        comms, stab, run_agree, G = consensus_draws(items, P, keys, res, [f"run{n}" for n in range(RUNS)])
    N = len(base_voters(items)) + CAP
    comms = [c for c in comms if len(c) >= MIN_PHRASES]
    denom = collections.Counter((it["lens"], it["period"]) for it in items.values())
    old_rel = CFG.get("old_overlay")   # area.yaml: round 1's model currents (data/currents.json, not public), optional
    old_path = os.path.join(ROOT, old_rel) if old_rel else None
    old = json.load(open(old_path)) if old_path and os.path.exists(old_path) else None
    if old is None and old_rel:
        print("note: data/currents.json is missing, so old_overlay is empty for every current")
    old_items = {}
    for ci, c in enumerate((old["currents"] if isinstance(old, dict) else old) or []):
        old_items[ci] = {"name": c["name"], "ids": {i for i in items if ci in (items[i].get("currents_old") or [])}}
    out = describe(comms, stab, G, items, P, denom, old_items, order)
    json.dump({"made_by": "code: phrase co-occurrence graph, Louvain communities; names later by a model",
               "denominators": {f"{a}|{b}": n for (a, b), n in denom.items()},
               "graph": {"phrases": G.number_of_nodes(), "edges": G.number_of_edges(), "voters_per_run": N,
                         "counting": "fractional: each pair within an item counts 1/(k-1); floor and NPMI on whole counts"},
               "consensus": {"runs": RUNS, "arxiv_draw_per_run": CAP, "keep_pair_if_together": KEEP_TOGETHER, "single_run_agreement_ari": run_agree,
                             **({"frozen": frozen_rel} if order else {})},
               **({} if old is not None else {"old_overlay": f"skipped: {old_rel} missing" if old_rel else "skipped: none named in area.yaml"}),
               "communities": out},
              open(paths.out("currents.json"), "w"), ensure_ascii=False)
    print("graph", G.number_of_nodes(), "phrases", G.number_of_edges(), "edges;", len(out), "communities; single-run agreement (ARI)", run_agree)
    for c in out:
        print(c["id"], len(c["phrases"]), c["n_items"], c["lens"], c["core"][:8], "| old:", [(o["name"][:30], o["shared"]) for o in c["old_overlay"][:2]])


if __name__ == "__main__":
    main()
