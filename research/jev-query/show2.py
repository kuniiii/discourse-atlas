"""Print run 2 (results.json) compactly: python3 -I research/jev-query/show2.py [q01 ...]"""
import json, os, sys
R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")))
want = set(sys.argv[1:])
for r in R["queries"]:
    if want and r["id"] not in want:
        continue
    rd, c = r["read"], r["combined"]
    print(f"== {r['id']} {r['q']!r}")
    print("  intent", rd["intent"][:2], "| sources", {k: v for k, v in rd["sources"].items() if v >= 0.2}, "| time", rd["time"][0], "| broad", rd["broad"])
    print("  filters", c["filters"], "| sides", c["sides"], "| which?", c["which_do_you_mean"])
    print("  best work", c["best_work"], r["rank"]["work_titles"].get(c["best_work"][0]) if c["best_work"] else "")
    print("  top works", c["top_works"][:3])
    print("  sweep winners (same/neigh):", [(w["term"], w["p"][2], w["p"][1]) for w in r["sweep"] if w["p"] and w["p"][0] < 0.5])
    print("  sweep new (not in free candidates):", c["sweep_new"])
    print("  fact:", r.get("fact", [None])[0], "| rule:", r["fact_rule"], "->", r["facts"].get((r.get("fact") or [[None]])[0][0]))
    if c.get("per_side"):
        print("  per side:", {k: v[:2] for k, v in c["per_side"].items()})
