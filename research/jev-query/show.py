"""Print results.json one query at a time, compactly, for reading by eye: python3 -I research/jev-query/show.py [q01 q02 ...]"""
import json, os, sys
R = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results-run1.json")))
want = set(sys.argv[1:])
for r in R["queries"]:
    if want and r["id"] not in want:
        continue
    f, rd, rk, c = r["free"], r["read"], r["rank"], r["combined"]
    print(f"== {r['id']} {r['q']!r} ({r['who']})")
    print("  code filters:", f["filters"], "| corrected:", f["corrected"], "| fuzzy all-words hits:", f["fuzzy_all_words"])
    print("  fuzzy works:", f["fuzzy_works"][:3])
    print("  emb top:", f["emb_top"][:4])
    print("  emb regions:", f["emb_regions"][:2], "| emb clusters:", f["emb_clusters"][:2])
    print("  JEV read: intent", rd["intent"], "| source", rd["source"][:2], "| time", rd["time"][:2], "| broad", rd["broad"])
    print("  JEV region:", rd["region"], "| shuffled:", r["shuffle"]["region"])
    print("  JEV cluster:", rk["cluster"][:3], "| shuffled:", r["shuffle"]["cluster"])
    print("  JEV work:", [(w, p, rk["work_titles"][w][:70]) for w, p in rk["work"][:2]])
    print("  JEV adjacent:", rk["adjacent"])
    print("  same chips:", c["same_chips"])
    print("  around chips:", c["around_chips"])
    print("  hidden:", len(c["hidden"]), "of", rk["n_terms"], c["hidden"][:12])
    print("  filters applied:", c["lens_filter"], c["year_filter"], "| fact:", r["fact"][:2] if r["fact"] else None, "->", r["facts"].get(r["fact"][0][0]) if r["fact"] else None)
