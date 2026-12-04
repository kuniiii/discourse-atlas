"""Print the markdown tables for notes.md from the harness results and analyze-*.json (no fitting)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(os.path.dirname(os.path.dirname(HERE)), "results")
SUITES = ["S1", "S2", "S3", "S4", "S5", "S5k"]
ROWS = [("baseline", "region", "Baseline, 14 regions"),
        ("E-persistent-granularity", "supported", "E supported (res 0.6, ensemble)"),
        ("E-persistent-granularity", "k14", "E k14 (res 1.0, ensemble)"),
        ("E-persistent-granularity", "supported-persistent", "E supported, persistent cut"),
        ("E-persistent-granularity", "k14-persistent", "E k14, persistent cut"),
        ("E-persistent-granularity-coarse", "g035", "E res 0.35, ensemble"),
        ("E-persistent-granularity-coarse", "g045", "E res 0.45, ensemble"),
        ("E-persistent-granularity-single", "supported", "E res 0.6, one Louvain"),
        ("E-persistent-granularity-single", "k14", "E res 1.0, one Louvain"),
        ("E-persistent-granularity-hdbscan", "eom400", "HDBSCAN eom 400 on UMAP 10D"),
        ("E-persistent-granularity-hdbscan", "leaf200", "HDBSCAN leaf 200 on UMAP 10D"),
        ("baseline", "cluster", "Baseline, 64 clusters")]
J = {}
for name, lv, _ in ROWS:
    J.setdefault(name, json.load(open(os.path.join(RES, name + ".json"))))
for metric in ("ari", "nmi", "tv", "jaccard06"):
    print(f"\n{metric}\n")
    print("| Method | k | " + " | ".join(SUITES) + " |")
    print("| --- | ---: | " + " | ".join("---:" for _ in SUITES) + " |")
    for name, lv, label in ROWS:
        L = J[name]["levels"][lv]
        print(f"| {label} | {L['quality']['k']} | " + " | ".join(
            f"{L['suites'][s]['mean'][metric]:.3f}" if s in L["suites"] else "" for s in SUITES) + " |")
print("\nquality\n")
keys = ["distinct_median", "top3_coverage_median", "one_sided_max", "one_sided_max_stream", "one_sided_max_unweighted",
        "one_sided_max_unweighted_stream", "groups_75pct_one_stream", "size_entropy", "unclear", "unclear_w", "none_share",
        "none_top_share"]
print("| Method | k | " + " | ".join(keys) + " |")
print("| --- | ---: | " + " | ".join("---:" for _ in keys) + " |")
for name, lv, label in ROWS:
    q = J[name]["levels"][lv]["quality"]
    print(f"| {label} | {q['k']} | " + " | ".join(str(q.get(k, "")) for k in keys) + " |")
print("\ncore\n")
print("| Method | k | share top>=0.8 | 0.5-0.8 | <0.5 | two groups >=0.25 | " +
      " | ".join(f"{s} core ARI (kept)" for s in SUITES) + " | groups J>=0.6 in 75% of runs |")
print("|---|---:|---:|---:|---:|---:|" + "---:|" * len(SUITES) + "---:|")
for name, lv, label in ROWS:
    f = os.path.join(HERE, f"analyze-{name}.json")
    if not os.path.exists(f):
        continue
    A = json.load(open(f)).get(lv)
    if not A:
        continue
    sh, c, p = A["shape"], A["core_by_suite"], A["persistence_w"]
    print(f"| {label} | {p['k']} | {sh['top_ge_0.8_w']:.3f} | {sh['top_0.5_0.8_w']:.3f} | {sh['top_lt_0.5_w']:.3f} | "
          f"{sh['two_groups_ge_0.25_w']:.3f} | " + " | ".join(f"{c[s]['0.5']['ari']:.3f} ({c[s]['0.5']['kept_w']:.2f})" for s in SUITES)
          + f" | {p['groups_ge06_in_75pct_runs']} of {p['k']} |")
