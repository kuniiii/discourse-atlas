"""Does the baseline method reproduce the corpus's own map? Compares saved baseline runs with map.json.

  .venv/bin/python -I research/map-stability/harness/check_baseline.py   -> results/baseline_check.json

ref (now, seed 42, the corpus's draw) against corpus/map.json; S4-snapshot against the snapshot's map.json.
Top-1 groups by ARI and exact agreement (after matching group numbers); positions after build_map.py's
normalisation to 0..1 and rounding to 4 decimals.
"""
import json, os, sys
import numpy as np
from sklearn.metrics import adjusted_rand_score
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import data  # noqa: E402
from harness.run import load_run, RESULTS  # noqa: E402


def check(run_file, version):
    ctx = data.load(version)
    run = load_run(run_file)
    m = json.load(open(ctx.paths["map"]))
    by_id = {r["id"]: r for r in m["items"]}
    key_id = dict(zip(ctx.keys, ctx.ids))
    out = {"run": os.path.relpath(run_file, data.STUDY), "map": os.path.relpath(ctx.paths["map"], data.ROOT)}
    for lv, R in run["levels"].items():
        ids = [key_id[k] for k in R["keys"]]
        mine = R["M"].argmax(1)
        theirs = np.array([by_id[i][lv] for i in ids])
        same_numbers = float((mine == theirs).mean())
        out[lv] = {"n": len(ids), "ari": round(float(adjusted_rand_score(theirs, mine)), 6),
                   "same_group_number": round(same_numbers, 6), "k_mine": int(R["M"].shape[1]), "k_map": int(theirs.max() + 1)}
        xy = R["xy"].astype(np.float64)
        xy = (xy - xy.min(0)) / (xy.max(0) - xy.min(0))
        ref = np.array([[by_id[i]["x"], by_id[i]["y"]] for i in ids])
        out[lv]["xy_max_abs_diff"] = round(float(np.abs(np.round(xy, 4) - ref).max()), 6)
    return out


def main():
    d = os.path.join(RESULTS, "runs", "baseline")
    out = {"now": check(os.path.join(d, "ref.npz"), "now")}
    if os.path.exists(os.path.join(d, "S4-snapshot.npz")):
        out["snapshot"] = check(os.path.join(d, "S4-snapshot.npz"), "snapshot")
    json.dump(out, open(os.path.join(RESULTS, "baseline_check.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
