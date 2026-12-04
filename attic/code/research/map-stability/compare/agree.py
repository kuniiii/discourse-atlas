"""Which regions do the methods find in common? For each group of B's frozen frame (soft readout, the data-made
14), its best top-1 Jaccard partner in each other method's reference run. Labels come from the harness JSONs.
Reads saved runs only; fits nothing. Writes compare/agree.json."""
import json, os
import numpy as np

STUDY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(STUDY, "results")
RUNS = [("baseline", "baseline", "region"), ("A jevfill", "A-codebook-jev", "jevfill"),
        ("B soft", "B-discover-freeze", "region"), ("C spectral", "C-consensus-partial", "region-spectral"),
        ("D nmf", "D-topics-phrases", "region"), ("E supported", "E-persistent-granularity", "supported")]


def load(name, level):
    z = np.load(os.path.join(RES, "runs", name, "ref.npz"))
    M = z[f"M_{level}"]
    none = int(z[f"none_{level}"])
    top = M.argmax(1)
    labels = json.load(open(os.path.join(RES, name + ".json")))["levels"][level]["labels"]
    return dict(zip(z["keys"].tolist(), top.tolist())), labels, none


runs = {lab: load(n, lv) for lab, n, lv in RUNS}
keys = sorted(set.intersection(*(set(r[0]) for r in runs.values())))


def sets(lab):
    top, labels, none = runs[lab]
    out = {}
    for i, k in enumerate(keys):
        g = top[k]
        if g != none:
            out.setdefault(g, set()).add(i)
    return out, labels


ref, ref_labels = sets("B soft")
rows = []
for g, members in sorted(ref.items(), key=lambda x: -len(x[1])):
    row = {"B region": ref_labels[g], "n": len(members)}
    for lab in runs:
        if lab == "B soft":
            continue
        S, L = sets(lab)
        best = max(S.items(), key=lambda x: len(members & x[1]) / len(members | x[1]))
        row[lab] = [round(len(members & best[1]) / len(members | best[1]), 2), L[best[0]]]
    row["methods_at_0.6"] = sum(1 for lab in runs if lab != "B soft" and row[lab][0] >= 0.6)
    row["methods_at_0.4"] = sum(1 for lab in runs if lab != "B soft" and row[lab][0] >= 0.4)
    rows.append(row)
json.dump({"n_items": len(keys), "rows": rows}, open(os.path.join(STUDY, "compare", "agree.json"), "w"), indent=1)
for r in rows:
    print(f"{r['B region'][:40]:40s} n={r['n']:5d} at0.6={r['methods_at_0.6']} at0.4={r['methods_at_0.4']} ",
          " ".join(f"{lab.split()[0]}:{r[lab][0]}" for lab in runs if lab != "B soft"))
