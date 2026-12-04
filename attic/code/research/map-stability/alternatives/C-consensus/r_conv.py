"""Does the consensus converge as the ensemble grows? Writes r_conv.json.

Uses the four cached ensembles on the current corpus (seeds 42, 1, 2, 3; 30 members each, no shared member, draw,
subsample or UMAP seed). For R in 5, 10, 20, 30: consensus of the first R members of ensemble A against the first R
of ensemble B, for the pairs (42, 1) and (2, 3). For R = 60: ensembles 42 + 1 pooled against 2 + 3 pooled.
If the consensus is converging to a fixed answer, agreement rises with R. If it levels off well below 1, the
remaining disagreement is not fit noise that more fits can average away.
Levels: k = 6, 10, 14 (regions) and 64 (clusters), average linkage and spectral. Light: run after the harness.
"""
import glob, json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
from harness import data, metrics  # noqa: E402
import method  # noqa: E402

ctx = data.load("now")
basis = np.sort(ctx.default_fit())
fh = method.fit_hash(ctx, basis)
ens = {}
for s in (42, 1, 2, 3):
    d = os.path.join(method.MCACHE, f"now-n{ctx.n}-s{s}-f{fh}-e{method.EPOCHS}")
    fs = sorted(glob.glob(os.path.join(d, "m*.npz")))[:30]
    assert len(fs) == 30, (d, len(fs))
    ens[s] = np.stack([np.load(f)["labs"] for f in fs])


def run_of(M):
    return {"keys": ctx.keys, "M": M, "none": None, "xy": None}


out = {}
for k in (6, 10, 14, 64):
    a = method.KS.index(k)
    for how in ("average", "spectral"):
        rows = {}
        for R in (5, 10, 20, 30, 60):
            pairs = [((42,), (1,)), ((2,), (3,))] if R < 60 else [((42, 1), (2, 3))]
            res = []
            for A, B in pairs:
                LA = np.concatenate([ens[s][:min(R, 30), a] for s in A])
                LB = np.concatenate([ens[s][:min(R, 30), a] for s in B])
                MA = method.consensus_level(LA, basis, k, 7, how)[0]
                MB = method.consensus_level(LB, basis, k, 8, how)[0]
                c = metrics.compare(run_of(MA), run_of(MB))
                res.append({x: round(float(c[x]), 4) for x in ("ari", "nmi", "tv", "jaccard06")})
            rows[str(R)] = {x: round(float(np.mean([r[x] for r in res])), 4) for x in res[0]}
        out[f"{how}-{k}"] = rows
        print(how, k, json.dumps({R: v["ari"] for R, v in rows.items()}), flush=True)
json.dump(out, open(os.path.join(HERE, "r_conv.json"), "w"), indent=1)
