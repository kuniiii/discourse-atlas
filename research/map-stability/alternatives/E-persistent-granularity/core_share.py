"""Light analysis on the saved exploration labels: per resolution, the share of items that land in the matched
partner of their reference group in (almost) every other run, pool-weighted. Reads work/explore/GRAPH-*.npz."""
import glob, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C
graph = sys.argv[1] if len(sys.argv) > 1 else "cos"
w = None
try:
    sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
    from harness import data
    w = data.load("now").pool_weight
except Exception as e:
    print("no pool weights:", e)
files = sorted(glob.glob(os.path.join(HERE, "work", "explore", f"{graph}-*.npz")))
Z = {os.path.basename(f)[len(graph) + 1:-4]: np.load(f) for f in files}
gam = sorted({float(k.split("|")[1]) for k in Z["ref"].files if k.startswith("lab|")})
out = {}
for g in gam:
    ref = Z["ref"][f"lab|{g}"].astype(int)
    kref = ref.max() + 1
    agree, seen = np.zeros(len(ref)), np.zeros(len(ref))
    for r, z in Z.items():
        if r == "ref":
            continue
        x = z[f"lab|{g}"].astype(int)
        ok = x >= 0
        m, jac = C.align(ref[ok], x[ok], kref)
        mapped = np.full(len(ref), -2)
        mapped[ok] = m[x[ok]]
        agree += (mapped == ref) & ok
        seen += ok
    frac = agree / np.maximum(seen, 1)
    ww = w if w is not None else np.ones(len(ref))
    out[g] = {"k": int(kref), "core90_w": round(float(ww[frac >= 0.9].sum() / ww.sum()), 3),
              "core100_w": round(float(ww[frac >= 0.999].sum() / ww.sum()), 3),
              "median_agree": round(float(np.median(frac)), 3)}
    print(g, out[g])
json.dump(out, open(os.path.join(HERE, f"core-{graph}.json"), "w"), indent=1)
