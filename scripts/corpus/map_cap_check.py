"""Does the size cap change the map? Fit the same map on every item (no cap) and compare with corpus/map.json, which is
fitted on the capped set (arXiv and Hacker News at 1,500 each) with the rest placed onto it.

  .venv/bin/python -I scripts/corpus/map_cap_check.py      -> corpus/work/map_cap_check.json

Same space, centring (and, for the full-text map, CORAL), UMAP settings and Ward cuts as build_map.py, but every item
fitted, the lens centres and CORAL maps included. Reports the adjusted Rand index
between the two at 14 regions and 64 clusters (1 = the same grouping), and how much of each region the two big streams
make up in each map: in the uncapped fit, regions made mostly of arXiv papers or Hacker News stories would show the
cap at work.
"""
import collections, json, os
import numpy as np
import umap
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scipy.cluster.hierarchy import fcluster, linkage
from sklearn.metrics import adjusted_rand_score

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W = os.path.join(ROOT, "corpus", "work")


def main():
    M_meta = json.load(open(os.path.join(ROOT, "corpus", "map.json")))["meta"]
    if M_meta.get("embedding"):  # the full-text map (3 Dec 2026): the same embedding, centring and CORAL, fitted on every item
        import make_space
        items, E = make_space.load(M_meta["embedding"])
        lens = np.array([r["lens"] for r in items])
        shrink = float(M_meta["transform"].split("coral")[1])
        mu, Mx = make_space.fit(E, lens, np.ones(len(items), bool), shrink)
        E = make_space.apply(E, lens, mu, Mx).astype(np.float64)
    else:  # the titles map (before 3 Dec 2026)
        items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
        E = np.load(os.path.join(W, "emb-bge-base-en-v1.5-short.npy")).astype(np.float64)
        ids = json.load(open(os.path.join(W, "emb-ids.json"))); row = {i: n for n, i in enumerate(ids)}
        E = E[[row[r["id"]] for r in items]]
        lens = np.array([r["lens"] for r in items])
        for L in set(lens):
            E[lens == L] -= E[lens == L].mean(0)
        E /= np.linalg.norm(E, axis=1, keepdims=True)
    twin = np.array([bool(r.get("twin_of")) for r in items])
    keep = np.where(~twin)[0]  # a preprint sits on its venue paper in both maps; compare the works once
    z = umap.UMAP(n_components=10, n_neighbors=30, min_dist=0.0, metric="cosine", random_state=42).fit_transform(E[keep])
    Z = linkage(z, method="ward")
    M = {m["id"]: m for m in json.load(open(os.path.join(ROOT, "corpus", "map.json")))["items"]}
    stream = lambda r: "arxiv" if r.get("venue") == "arXiv cs.HC" else "hn" if r.get("source_group") == "Hacker News" else "other"
    out = {"space": M_meta["space"], "items_compared": int(len(keep))}
    for lv, k in (("region", 14), ("cluster", 64)):
        lab = fcluster(Z, k, criterion="maxclust") - 1
        ref = [M[items[i]["id"]][lv] for i in keep]
        out[f"{lv}_ari"] = round(float(adjusted_rand_score(ref, lab)), 3)
        if lv == "region":
            def mix(labels):
                c = collections.defaultdict(collections.Counter)
                for i, g in zip(keep, labels):
                    c[g][stream(items[i])] += 1
                return sorted(({"n": sum(v.values()), "arxiv": round(v["arxiv"] / sum(v.values()), 4), "hn": round(v["hn"] / sum(v.values()), 4)}
                               for v in c.values()), key=lambda x: -max(x["arxiv"], x["hn"]))
            out["regions_capped"], out["regions_uncapped"] = mix(ref), mix(lab)
            out["regions_over_70pct_one_stream"] = {"capped": sum(1 for x in out["regions_capped"] if max(x["arxiv"], x["hn"]) > 0.7),
                                                    "uncapped": sum(1 for x in out["regions_uncapped"] if max(x["arxiv"], x["hn"]) > 0.7)}
    json.dump(out, open(os.path.join(W, "map_cap_check.json"), "w"), indent=1)
    print({k: v for k, v in out.items() if not k.startswith("regions_c") and not k.startswith("regions_u")})


if __name__ == "__main__":
    main()
