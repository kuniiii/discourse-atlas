"""Step 2b of B: two ways to read graded membership out of the ensemble, compared on the reference edition.
  composition   per fit, the item's fit group read as the share of its D members in each consensus group (consensus.py)
  with_members  per fit, the share of each consensus group's D members that sit in the item's fit group: how often
                the item is placed together with that region's members (evidence accumulation), then normalised
  .venv/bin/python -I .../soft_compare.py [EDITION]
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import consensus


def with_members(L, D, cD, K):
    R, n = L.shape
    m = np.zeros((n, K))
    size = np.bincount(cD, minlength=K).astype(float)
    for r in range(R):
        k = L[r].max() + 1
        C = np.zeros((k, K))
        np.add.at(C, (L[r][D], cD), 1)
        m += (C / size)[L[r]]
    m /= R
    return m / m.sum(1, keepdims=True)


def main(ed="now-a"):
    keys, D, L, _ = consensus.load_fits(ed)
    c = np.load(os.path.join(HERE, "work", f"cons-{ed}.npz"))
    out = {}
    for lv, K in consensus.LEVELS.items():
        cD = c[f"cD_{lv}"]
        res = {}
        for name, m in (("composition", consensus.soft_membership(L[lv], D, cD, K)), ("with_members", with_members(L[lv], D, cD, K))):
            t = m[D].argmax(1)
            res[name] = {"agree_D_top1": round(float((t == cD).mean()), 4),
                         "unclear_all": round(float((m.max(1) < 0.5).mean()), 4),
                         "top_median_all": round(float(np.median(m.max(1))), 3),
                         "own_share_median_D": round(float(np.median(m[D][np.arange(D.sum()), cD])), 3),
                         "groups_with_under_25pct_of_their_D_as_top1": int(((np.bincount(t, minlength=K) / np.bincount(cD, minlength=K)) < 0.25).sum()),
                         "top1_per_group_D": np.bincount(t, minlength=K).tolist() if lv == "region" else None}
        out[lv] = res
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(HERE, "work", f"soft-compare-{ed}.json"), "w"), indent=1)


if __name__ == "__main__":
    main(*sys.argv[1:])
