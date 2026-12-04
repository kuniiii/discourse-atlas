"""Print C-consensus suite and quality numbers next to the baseline's (from results/*.json). Light."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(os.path.dirname(os.path.dirname(HERE)), "results")
C = json.load(open(os.path.join(RES, "C-consensus.json")))
B = json.load(open(os.path.join(RES, "baseline.json")))
base_of = {"region": "region", "region-spectral": "region", "cluster": "cluster", "cluster-spectral": "cluster"}
print("| Level | Suite | ARI | NMI | TV | Jaccard 0.6 | ARI per run | baseline ARI | baseline TV | baseline J0.6 |")
print("| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: |")
for lv, L in C["levels"].items():
    bl = B["levels"][base_of[lv]]
    for s, S in L["suites"].items():
        m, bm = S["mean"], bl["suites"].get(s, {}).get("mean", {})
        per = ", ".join(f"{r['ari']:.3f}" for r in S["runs"].values())
        print(f"| {lv} | {s} | {m['ari']:.3f} | {m['nmi']:.3f} | {m['tv']:.3f} | {m['jaccard06']:.3f} | {per} | "
              f"{bm.get('ari', float('nan')):.3f} | {bm.get('tv', float('nan')):.3f} | {bm.get('jaccard06', float('nan')):.3f} |")
print()
keys = ["k", "distinct_median", "distinct_min", "top3_coverage_median", "top3_coverage_min", "one_sided_max",
        "one_sided_max_stream", "one_sided_max_unweighted", "one_sided_max_unweighted_stream", "groups_75pct_one_stream",
        "size_entropy", "size_min_share", "size_max_share", "unclear", "unclear_w"]
print("| Level | " + " | ".join(keys) + " |")
print("|" + " --- |" * (len(keys) + 1))
for name, J in (("baseline", B), ("C", C)):
    for lv, L in J["levels"].items():
        q = L["quality"]
        print(f"| {name} {lv} | " + " | ".join(str(q.get(k)) for k in keys) + " |")
print()
for lv, L in C["levels"].items():
    P = L["persistence"]
    held = [p for p in P if p["min_all"] is not None and p["min_all"] >= 0.6]
    print(f"{lv}: {len(held)} of {len(P)} groups keep a partner at Jaccard 0.6 in every run")
    for p in sorted(P, key=lambda p: -p["min_all"])[:len(P) if len(P) < 20 else 8]:
        print("   ", p["g"], p["n_top1"], p["label"], {k: v for k, v in p.items() if k.startswith("S")}, "min", p["min_all"])
for lv, L in B["levels"].items():
    P = L["persistence"]
    print(f"baseline {lv}: {sum(p['min_all'] >= 0.6 for p in P)} of {len(P)}")
print("run seconds", C["run_seconds"])
