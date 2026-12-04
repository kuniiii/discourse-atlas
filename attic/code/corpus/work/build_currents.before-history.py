"""Step 5: currents from the bottom up. Phrases that turn up together in the same items form a community; the
community is a candidate current. Its time line is the share of items in each lens and half-year that use any of
its phrases. The model's 14 currents from AI currents are kept as an overlay: for each old current, how many of its
items each new community holds.

Graph: kept topic and product phrases in 6 or more items. Edge when two phrases share 3 or more items and their
normalised PMI is 0.1 or more; weight = NPMI x log(1 + shared items). An item belongs to a community when it
carries two of its phrases or one multi-word phrase of it. Communities: Louvain (networkx, seed 1, resolution 3.0: 44 communities on the final corpus; 1.0 gave 11, too coarse);
communities under 5 phrases are dropped. Writes corpus/currents.json (names come later from a model, labelled).
"""
import json, os, math, collections, itertools
import networkx as nx

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


RUNS = 30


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
        if f >= 0.6:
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


def main():
    items = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))}
    PJ = json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))
    P = {p["key"]: p for p in PJ["phrases"]}
    nonpod = lambda k: sum(1 for i in P[k]["ids"] if items[i]["lens"] != "podcasts")
    keys = [k for k, p in P.items() if p["keep"] and p["type"] in ("topic", "product") and 6 <= nonpod(k) < 600]  # podcasts do not count
    ks = set(keys)
    per_item = collections.defaultdict(list)
    for k in keys:
        for i in P[k]["ids"]:
            if items[i]["lens"] != "podcasts":  # podcasts do not vote in this round; they are placed afterwards
                per_item[i].append(k)
    N = sum(1 for it in items.values() if it["lens"] != "podcasts")
    dfn = {k: sum(1 for i in P[k]["ids"] if items[i]["lens"] != "podcasts") for k in keys}  # document frequency among voters
    co = collections.Counter()
    for i, ph in per_item.items():
        for a, b in itertools.combinations(sorted(set(ph)), 2):
            # skip a phrase and its own parent or child: they co-occur by construction
            if a in b.split() or b in a.split() or a.endswith(" " + b) or b.endswith(" " + a) or a.startswith(b + " ") or b.startswith(a + " "):
                continue
            co[(a, b)] += 1
    G = nx.Graph()
    G.add_nodes_from(keys)
    for (a, b), c in co.items():
        if c < 3:
            continue
        pa, pb, pab = dfn[a] / N, dfn[b] / N, c / N
        npmi = math.log(pab / (pa * pb)) / -math.log(pab)
        if npmi >= 0.1:
            G.add_edge(a, b, weight=npmi * math.log1p(c), npmi=round(npmi, 3), n=c)
    comms, stab, run_agree = consensus(G, float(os.environ.get("RES", "3.0")))
    comms = [c for c in comms if len(c) >= 5]
    denom = collections.Counter((it["lens"], it["period"]) for it in items.values())
    old = json.load(open(os.path.join(ROOT, "data", "currents.json")))
    old_items = {}
    for ci, c in enumerate(old["currents"] if isinstance(old, dict) else old):
        old_items[ci] = {"name": c["name"], "ids": {i for i in items if ci in (items[i].get("currents_old") or [])}}
    out = []
    for c in sorted(comms, key=lambda c: -sum(P[k]["df"] for k in c)):
        ph = sorted(c, key=lambda k: -P[k]["df"])
        # membership: an item belongs if it carries two of the community's phrases, or one multi-word phrase;
        # a single one-word phrase ("law", "flash") is too ambiguous to pull an item in on its own
        hits = collections.Counter(i for k in ph for i in P[k]["ids"])
        multi = {i for k in ph if " " in k for i in P[k]["ids"]}
        ids = sorted(i for i, n in hits.items() if n >= 2 or i in multi)
        loose = len(hits)
        sub = G.subgraph(ph)
        strength = {k: round(sum(d["weight"] for _, _, d in sub.edges(k, data=True)), 2) for k in ph}
        core = sorted(ph, key=lambda k: -strength[k])[:12]
        lp = collections.Counter((items[i]["lens"], items[i]["period"]) for i in ids)
        share = {f"{L}|{p}": round(lp[(L, p)] / denom[(L, p)], 4) for (L, p) in denom if lp[(L, p)]}
        edges = [{"a": a, "b": b, "npmi": d["npmi"], "n": d["n"]} for a, b, d in sorted(sub.edges(data=True), key=lambda e: -e[2]["weight"])[:60]]
        overlay = sorted(({"old": oi, "name": o["name"], "shared": len(o["ids"] & set(ids)), "of_old": len(o["ids"])}
                          for oi, o in old_items.items() if o["ids"] & set(ids)), key=lambda x: -x["shared"])[:4]
        out.append({"id": len(out), "phrases": ph, "core": core, "n_items": len(ids), "stability": stab[frozenset(c)], "n_items_any_phrase": loose,
                    "lens": dict(collections.Counter(items[i]["lens"] for i in ids)), "count": {f"{a}|{b}": n for (a, b), n in lp.items()},
                    "share": share, "edges": edges, "old_overlay": overlay, "ids": ids})
    json.dump({"made_by": "code: phrase co-occurrence graph, Louvain communities; names later by a model",
               "denominators": {f"{a}|{b}": n for (a, b), n in denom.items()},
               "graph": {"phrases": G.number_of_nodes(), "edges": G.number_of_edges()},
               "consensus": {"runs": RUNS, "keep_pair_if_together": 0.6, "single_run_agreement_ari": run_agree}, "communities": out},
              open(os.path.join(ROOT, "corpus", "currents.json"), "w"), ensure_ascii=False)
    print("graph", G.number_of_nodes(), "phrases", G.number_of_edges(), "edges;", len(out), "communities; single-run agreement (ARI)", run_agree)
    for c in out:
        print(c["id"], len(c["phrases"]), c["n_items"], c["lens"], c["core"][:8], "| old:", [(o["name"][:30], o["shared"]) for o in c["old_overlay"][:2]])


if __name__ == "__main__":
    main()
