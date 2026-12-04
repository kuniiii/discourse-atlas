"""Numbers the harness does not give, from the saved runs (results/runs/NAME/*.npz) and this folder's extras
(runs/NAME/TAG.npz). Writes analysis.json next to this file and prints a summary.

  OMP_NUM_THREADS=2 nice -n 10 .venv/bin/python -I research/map-stability/alternatives/D-topics-phrases/analyse.py

1. Stability by evidence: TV and ARI per suite for items with 0, 1-2 and 3+ usable phrases (D and baseline).
2. Phrase-set identity: matched topics' phrase weights (H rows) between the reference and each run: cosine, and
   Jaccard of their top 10 phrases (what a reader sees as the name).
3. Coherence: NPMI of each group's top 10 log-odds phrases (harness quality), baseline and D; also of D's top 10
   H phrases.
4. Nesting: how much of each of the 64 topics' mass falls in one of the 14.
5. Frozen frame under growth: topics fitted on items up to 2026-09, then every item of now placed with them, against
   the reference fitted on everything; and how much of Oct-Nov's phrase use the Sep frame could not have seen.
6. Placement: the share of items (and of pool weight) placed by phrases, thinly, or only by neighbours.
"""
import glob, json, os, sys
import numpy as np
import scipy.sparse as sp
from scipy.optimize import linear_sum_assignment
from sklearn.metrics import adjusted_rand_score

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, STUDY)
from harness import data, metrics  # noqa: E402
from harness import run as hrun  # noqa: E402
import d_topics as D  # noqa: E402
from explore import npmi  # noqa: E402

RES = os.path.join(STUDY, "results")


def load_runs(name):
    out = {}
    for f in sorted(glob.glob(os.path.join(RES, "runs", name, "*.npz"))):
        out[os.path.basename(f)[:-4]] = hrun.load_run(f)
    return out


def align(Ma, Mb):
    O = Ma.T @ Mb
    r, c = linear_sum_assignment(-O)
    return dict(zip(r, c))


def tv_aligned(Ma, Mb):
    m = align(Ma, Mb)
    k = max(Ma.shape[1], Mb.shape[1])
    A = np.zeros((len(Ma), k)); B = np.zeros((len(Mb), k))
    A[:, :Ma.shape[1]] = Ma
    for a, b in m.items():
        B[:, a] = Mb[:, b]
    rest = [b for b in range(Mb.shape[1]) if b not in m.values()]
    for x, b in enumerate(rest):
        B[:, Ma.shape[1] + x] = Mb[:, b]
    return 0.5 * np.abs(A - B).sum(1)


def by_evidence(runs, lv, nkey):
    ref = runs["ref"]["levels"][lv]
    pos = {k: i for i, k in enumerate(ref["keys"])}
    out = {}
    for rid, R in runs.items():
        if rid == "ref":
            continue
        B = R["levels"][lv]
        ib = np.array([j for j, k in enumerate(B["keys"]) if k in pos])
        ia = np.array([pos[B["keys"][j]] for j in ib])
        Ma, Mb = ref["M"][ia].astype(float), B["M"][ib].astype(float)
        tv = tv_aligned(Ma, Mb)
        la, lb = Ma.argmax(1), Mb.argmax(1)
        inv = {b: a for a, b in align(Ma, Mb).items()}
        lb_a = np.array([inv.get(x, -1) for x in lb])
        n = np.array([nkey.get(k, 0) for k in ref["keys"][ia]])
        row = {}
        for name, m in (("0", n == 0), ("1-2", (n >= 1) & (n <= 2)), ("3+", n >= 3)):
            row[name] = {"items": int(m.sum()), "tv": round(float(tv[m].mean()), 4),
                         "top1_same": round(float((la[m] == lb_a[m]).mean()), 4)}
        out[rid] = row
    return out


def extras_for(name):
    """Map harness run id -> this folder's extras for that run (by recomputing the run's tag)."""
    base = {"now": data.load("now")}
    found = {}
    for rid, suite, how in hrun.plan(("S1", "S2", "S3", "S4", "S5", "S5k"), 3):
        f = os.path.join(RES, "runs", name, rid + ".npz")
        if not os.path.exists(f):
            continue
        if how["version"] not in base:
            base[how["version"]] = data.load(how["version"])
        ctx, fit_ids = hrun.context_for(how, base)
        p = os.path.join(D.RUNS, name, D.run_tag(ctx, how["seed"], fit_ids) + ".npz")
        if os.path.exists(p):
            found[rid] = p
    return found, base


def phrase_identity(name, lv, runs, ext):
    ref = np.load(ext["ref"], allow_pickle=False)
    Ha, ka = ref[f"H_{lv}"].astype(float), ref["phrase_keys"]
    R = runs["ref"]["levels"][lv]
    pos = {k: i for i, k in enumerate(R["keys"])}
    out = {}
    for rid, p in ext.items():
        if rid == "ref":
            continue
        z = np.load(p, allow_pickle=False)
        Hb, kb = z[f"H_{lv}"].astype(float), z["phrase_keys"]
        common = sorted(set(ka.tolist()) & set(kb.tolist()))
        ia = np.array([np.where(ka == k)[0][0] for k in common]); ib = np.array([np.where(kb == k)[0][0] for k in common])
        B = runs[rid]["levels"][lv]
        jb = np.array([j for j, k in enumerate(B["keys"]) if k in pos]); ja = np.array([pos[B["keys"][j]] for j in jb])
        m = align(R["M"][ja].astype(float), B["M"][jb].astype(float))
        cos, jac = [], []
        for a, b in m.items():
            x, y = Ha[a, ia], Hb[b, ib]
            cos.append(float(x @ y / (np.linalg.norm(x) * np.linalg.norm(y) + 1e-12)))
            ta, tb = set(np.argsort(-x)[:10]), set(np.argsort(-y)[:10])
            jac.append(len(ta & tb) / len(ta | tb))
        cos, jac = np.array(cos), np.array(jac)
        out[rid] = {"cos_median": round(float(np.median(cos)), 3), "cos_ge_0.8": int((cos >= 0.8).sum()),
                    "top10_jaccard_median": round(float(np.median(jac)), 3), "top10_jaccard_ge_0.5": int((jac >= 0.5).sum()),
                    "k": int(Ha.shape[0])}
    return out


def frozen_growth(ctx_now):
    """Topics (NMF, as the main method) fitted on items up to 2026-09 with the draw made again; every item of now
    placed with those topics (idf also frozen). Compared with the reference (fitted on everything)."""
    old = ctx_now.subset(np.where(ctx_now.month <= "2026-09")[0], redraw=True)
    Xo, keys = D.phrase_matrix(old)
    rows, rw = D.fit_rows(old, old.default_fit(), "pool")
    dfw = np.asarray(Xo[rows].T @ rw).ravel()
    N = rw.sum()
    idf = np.log((1 + N) / (1 + dfw)) + 1
    Xn, keys_n = D.phrase_matrix(ctx_now)
    assert (keys == keys_n).all()
    n_now = np.asarray(Xn.sum(1)).ravel()

    def tf(X):
        return D._l2rows((X @ sp.diags(idf)).tocsr())
    out = {}
    Ref = load_runs("D-topics-phrases")["ref"]["levels"]
    new = ctx_now.month > "2026-09"
    # phrases the Sep frame could not have had: weighted df under 3 among items up to Sep (the phrase floor)
    unseen = dfw < 3
    Xnew = Xn[new]
    links_new = Xnew.sum()
    out["phrases_below_floor_by_sep"] = int(unseen.sum())
    out["share_of_oct_nov_phrase_links_on_those"] = round(float(Xnew[:, unseen].sum() / max(links_new, 1)), 4)
    out["oct_nov_items"] = int(new.sum())
    out["oct_nov_items_with_any_such_phrase"] = int((np.asarray(Xnew[:, unseen].sum(1)).ravel() > 0).sum())
    for lv, k in (("region", 14), ("cluster", 64)):
        H, W_of, _ = D.nmf(tf(Xo), rows, rw, k, seed=42)
        Wp = W_of(tf(Xn))
        M, _ = D.memberships(ctx_now, Wp, n_now)
        Mr = Ref[lv]["M"].astype(float)
        assert (Ref[lv]["keys"] == ctx_now.keys).all()
        tv = tv_aligned(Mr, M)
        r = {}
        for nm, m in (("old_items", ~new), ("new_items", new)):
            r[nm] = {"items": int(m.sum()), "tv_vs_refit": round(float(tv[m].mean()), 4),
                     "ari_vs_refit": round(float(adjusted_rand_score(Mr[m].argmax(1), M[m].argmax(1))), 4)}
        out[lv] = r
    return out


def nesting(runs, w):
    R = runs["ref"]["levels"]
    if "cluster" not in R:
        return None
    A, B = R["region"]["M"].astype(float), R["cluster"]["M"].astype(float)
    C = (A * w[:, None]).T @ B                       # 14 x 64 soft overlap
    share = C.max(0) / np.maximum(C.sum(0), 1e-12)
    return {"median_share_in_one_region": round(float(np.median(share)), 3),
            "clusters_with_80pct_in_one_region": int((share >= 0.8).sum()), "k": int(B.shape[1])}


def placement(ctx, n):
    w = ctx.pool_weight
    out = {}
    for nm, m in (("0", n == 0), ("1-2", (n >= 1) & (n <= 2)), ("3+", n >= 3)):
        out[nm] = {"items": int(m.sum()), "share": round(float(m.mean()), 4),
                   "share_pool_weighted": round(float(w[m].sum() / w.sum()), 4),
                   "by_stream": {s: int((m & (ctx.stream == s)).sum()) for s in data.STREAMS}}
    out["own_weight_mean"] = round(float(np.mean(np.where(n > 0, n / (n + D.PRIOR_C), 0))), 4)
    return out


def coherence(ctx, name):
    f = os.path.join(RES, name + ".json")
    if not os.path.exists(f):
        return None
    J = json.load(open(f))
    out = {}
    for lv, L in J["levels"].items():
        co = npmi(ctx, [[p["key"] for p in g["phrases"]] for g in L["quality"]["groups"]])
        out[lv] = {"npmi_logodds_top10_median": round(float(np.nanmedian(co)), 3),
                   "npmi_logodds_top10_min": round(float(np.nanmin(co)), 3)}
    return out


def main():
    ctx = data.load("now")
    X, keys = D.phrase_matrix(ctx)
    n = np.asarray(X.sum(1)).ravel()
    nkey = dict(zip(ctx.keys.tolist(), n.tolist()))
    A = {"placement": placement(ctx, n), "coherence": {}, "by_evidence": {}, "phrase_identity": {}, "nesting": {}}
    for name in ("baseline", "D-topics-phrases", "D-topics-phrases-lda", "D-topics-phrases-binary"):
        if not os.path.exists(os.path.join(RES, name + ".json")):
            continue
        A["coherence"][name] = coherence(ctx, name)
        runs = load_runs(name)
        A["nesting"][name] = nesting(runs, ctx.pool_weight)
        A["by_evidence"][name] = {lv: by_evidence(runs, lv, nkey) for lv in runs["ref"]["levels"]}
        if name != "baseline":
            ext, _ = extras_for(name)
            if "ref" in ext:
                A["phrase_identity"][name] = {lv: phrase_identity(name, lv, runs, ext) for lv in runs["ref"]["levels"]}
                z = np.load(ext["ref"], allow_pickle=False)
                for lv in runs["ref"]["levels"]:
                    H = z[f"H_{lv}"]
                    top = [[str(z["phrase_keys"][j]) for j in np.argsort(-h)[:10]] for h in H]
                    co = npmi(ctx, top)
                    A["coherence"][name][lv]["npmi_H_top10_median"] = round(float(np.nanmedian(co)), 3)
                    A["coherence"][name][lv]["secs_fit_ref"] = round(float(z[f"secs_{lv}"]), 1)
    if os.path.exists(os.path.join(RES, "D-topics-phrases.json")):
        A["frozen_growth"] = frozen_growth(ctx)
    json.dump(A, open(os.path.join(HERE, "analysis.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in A.items() if k != "by_evidence"}, indent=1)[:6000])
    for name, L in A["by_evidence"].items():
        for lv, rr in L.items():
            print(name, lv)
            for rid, row in rr.items():
                print("   ", rid, " ".join(f"{e}: n={v['items']} tv={v['tv']} same={v['top1_same']}" for e, v in row.items()))


if __name__ == "__main__":
    main()
