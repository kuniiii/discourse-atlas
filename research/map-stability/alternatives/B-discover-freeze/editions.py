"""Step 4 of B: editions against editions. What would a new edition keep, and how much do two editions differ when
nothing but the ensemble's seeds and draws changed (the noise floor)?

Every comparison uses the harness's metrics.compare (A = the reference edition now-a, B = the other), on the items both
hold, matched by stable key. Two views:
  consensus   each edition's consensus memberships on its own corpus (what discovery says)
  frozen      each edition's frozen model applied to the same items, the corpus now (what a reader would see if that
              edition were the frame today)
Also: how the edition-to-edition agreement grows with the ensemble size (1, 5, 10, 20 fits per edition, regions);
how the September edition (s5) handles October and November (unclear share, novelty, growth per region); and the S4
items whose text changed.

  .venv/bin/python -I .../editions.py [--sizes]  -> work/editions.json
"""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
from harness import data, metrics  # noqa: E402
import consensus, frame  # noqa: E402

LEVELS = ("region", "cluster")


def run(keys, M):
    return {"keys": keys, "M": M, "none": None, "xy": None}


def slim(c):
    return {k: c[k] for k in ("n_shared", "k_a", "k_b", "ari", "nmi", "tv", "jaccard06", "jaccard06_a", "jaccard06_b") if k in c}


def main(sizes=False):
    out = {"made": time.strftime("%Y-%m-%d %H:%M")}
    now = data.load("now")
    snap = data.load("snapshot")
    cons = {ed: np.load(os.path.join(HERE, "work", f"cons-{ed}.npz")) for ed in ("now-a", "now-b", "snap", "s5")}
    frz = {ed: frame.load(ed) for ed in cons}
    raw_now = now.raw()
    F = {}                                   # frozen memberships of every edition on the corpus now
    for ed in cons:
        for lv in LEVELS:
            F[ed, lv], _ = frame.apply(frz[ed], raw_now, now.lens, lv, "soft")
            F[ed, lv + "_vote"], _ = frame.apply(frz[ed], raw_now, now.lens, lv, "vote")
    pairs = {"reseed (now-b vs now-a: other seeds and draws, same data)": "now-b",
             "version (snap vs now-a: the snapshot before the chapter fix)": "snap",
             "growth (s5 vs now-a: an edition of 30 Sep against one of 30 Nov)": "s5"}
    out["pairs"] = {}
    for name, ed in pairs.items():
        P = {}
        for lv in LEVELS:
            ca = metrics.compare(run(cons["now-a"]["keys"], cons["now-a"][f"m_{lv}"]), run(cons[ed]["keys"], cons[ed][f"m_{lv}"]), detail=True)
            fa = metrics.compare(run(now.keys, F["now-a", lv]), run(now.keys, F[ed, lv]), detail=True)
            fv = metrics.compare(run(now.keys, F["now-a", lv + "_vote"]), run(now.keys, F[ed, lv + "_vote"]), detail=True)
            ja = fa["best_jaccard_a"]
            na, nb = frz["now-a"][f"names_{lv}"].tolist(), frz[ed][f"names_{lv}"].tolist()
            la, lb = F["now-a", lv].argmax(1), F[ed, lv].argmax(1)
            C = np.zeros((len(na), len(nb)))
            np.add.at(C, (la, lb), 1)
            J = C / (C.sum(1)[:, None] + C.sum(0)[None, :] - C + 1e-12)
            P[lv] = {"consensus": slim(ca), "frozen_on_now": slim(fa), "frozen_vote_on_now": slim(fv),
                     "crosswalk": [{"ref": na[g], "n_ref": int(C[g].sum()), "best_partner": nb[int(J[g].argmax())],
                                    "jaccard": round(float(J[g].max()), 3)} for g in range(len(na))]}
        out["pairs"][name] = P
    # frozen vs consensus within an edition (how much the freeze itself changes what discovery said)
    out["frozen_vs_own_consensus"] = {}
    for ed in cons:
        ctx = now if ed in ("now-a", "now-b") else None
        row = {}
        for lv in LEVELS:
            if ed in ("now-a", "now-b"):
                Mf = F[ed, lv]
                keys = now.keys
            else:
                c = snap if ed == "snap" else now.subset(np.where(now.month <= "2026-09")[0])
                Mf, _ = frame.apply(frz[ed], c.raw(), c.lens, lv, "soft")
                keys = c.keys
            row[lv] = slim(metrics.compare(run(cons[ed]["keys"], cons[ed][f"m_{lv}"]), run(keys, Mf)))
        out["frozen_vs_own_consensus"][ed] = row
    # S4 with the frozen reference frame: items whose text changed
    changed = set(np.load(os.path.join(HERE, "work", "s4-changed-keys.npy")).tolist())
    ps = {k: i for i, k in enumerate(snap.keys)}
    ia = np.array([i for i, k in enumerate(now.keys) if k in ps]); ib = np.array([ps[k] for k in now.keys[ia]])
    ch = np.array([k in changed for k in now.keys[ia]])
    s4 = {"n_shared": int(len(ia)), "n_text_changed": int(ch.sum())}
    for lv in LEVELS:
        Ms, _ = frame.apply(frz["now-a"], snap.raw(), snap.lens, lv, "soft")
        A, B = F["now-a", lv][ia], Ms[ib]
        tv = 0.5 * np.abs(A - B).sum(1)
        s4[lv] = {"tv_unchanged_max": float(tv[~ch].max()), "tv_changed": [round(float(x), 3) for x in np.sort(tv[ch])],
                  "tv_changed_mean": round(float(tv[ch].mean()), 4),
                  "top1_flips_changed": int((A[ch].argmax(1) != B[ch].argmax(1)).sum()),
                  "top1_flips_unchanged": int((A[~ch].argmax(1) != B[~ch].argmax(1)).sum())}
    out["S4_text_changed"] = s4
    # growth seen through the September frame: October and November items
    new = now.month > "2026-09"
    fz5 = frz["s5"]
    anchors = fz5["A"].astype(np.float64)
    _, Xn = frame.apply(fz5, raw_now, now.lens, "region")
    nn = np.zeros(now.n)
    for a in range(0, now.n, 2000):
        S = Xn[a:a + 2000] @ anchors.T
        S[S > 0.99999] = -9                     # an anchor is not its own neighbour
        nn[a:a + 2000] = S.max(1)
    old_nonanchor = ~new & ~np.isin(now.keys, fz5["keys_A"])
    thr = float(np.quantile(nn[old_nonanchor], 0.05))
    g = {"n_new": int(new.sum()), "novelty_threshold_p05_old": round(thr, 4)}
    for lv in LEVELS:
        P5 = F["s5", lv]
        w = now.pool_weight
        share_new = (P5[new] * w[new, None]).sum(0) / (w[new].sum())
        share_old = (P5[~new] * w[~new, None]).sum(0) / (w[~new].sum())
        lab = fz5[f"names_{lv}"].tolist()
        o = np.argsort(-(share_new - share_old))
        g[lv] = {"unclear_new": round(float((P5[new].max(1) < 0.5).mean()), 4),
                 "unclear_old": round(float((P5[~new].max(1) < 0.5).mean()), 4),
                 "top_median_new": round(float(np.median(P5[new].max(1))), 3),
                 "top_median_old": round(float(np.median(P5[~new].max(1))), 3),
                 "grew_most": [{"label": lab[j], "share_old": round(float(share_old[j]), 4), "share_new": round(float(share_new[j]), 4)} for j in o[:3]],
                 "shrank_most": [{"label": lab[j], "share_old": round(float(share_old[j]), 4), "share_new": round(float(share_new[j]), 4)} for j in o[::-1][:3]]}
    g["novel_new_share"] = round(float((nn[new] < thr).mean()), 4)
    g["novel_old_nonanchor_share"] = round(float((nn[old_nonanchor] < thr).mean()), 4)
    out["growth_through_sep_frame"] = g
    if sizes:
        out["ensemble_size"] = ensemble_size()
    json.dump(out, open(os.path.join(HERE, "work", "editions.json"), "w"), indent=1)
    return out


def ensemble_size(sizes=(1, 5, 10), reps=3):
    """Regions: consensus of n fits of now-a against consensus of n fits of now-b (disjoint seeds and draws)."""
    res = {}
    for n in sizes:
        rows = []
        for r in range(reps):
            a, _ = consensus.build("now-a", n, 100 + r, save=False, levels=("region",), diagnostics=False)
            b, _ = consensus.build("now-b", n, 200 + r, save=False, levels=("region",), diagnostics=False)
            c = metrics.compare(run(a["keys"], a["m_region"]), run(b["keys"], b["m_region"]))
            rows.append(slim(c))
        res[str(n)] = {"runs": rows, "mean": {k: round(float(np.mean([x[k] for x in rows])), 4) for k in ("ari", "nmi", "tv", "jaccard06")}}
        print("size", n, res[str(n)]["mean"], flush=True)
    return res


if __name__ == "__main__":
    o = main(sizes="--sizes" in sys.argv)
    print(json.dumps({k: v for k, v in o.items() if k != "pairs"}, indent=1)[:3000])
    for name, P in o["pairs"].items():
        for lv, x in P.items():
            print(name[:8], lv, "consensus", x["consensus"], "\n          frozen", x["frozen_on_now"])
