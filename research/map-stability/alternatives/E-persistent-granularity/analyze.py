"""Light analysis of saved harness runs (results/runs/NAME/*.npz): soft membership shape of the reference, and the
agreement on the confident core only (items whose top membership is at or above t in both runs).

  .venv/bin/python -I research/map-stability/alternatives/E-persistent-granularity/analyze.py NAME LEVEL [LEVEL ...]

Writes analyze-NAME.json next to this file."""
import glob, json, os, sys
import numpy as np
from sklearn.metrics import adjusted_rand_score

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDY)
from harness import data  # noqa: E402


def load(path, lv):
    z = np.load(path, allow_pickle=False)
    none = int(z[f"none_{lv}"])
    return z["keys"], z[f"M_{lv}"], (None if none < 0 else none)


def _map(la, lb, ok):
    """For each item, the reference group that B's group is matched to (Hungarian on the rows in ok)."""
    from scipy.optimize import linear_sum_assignment
    C = np.zeros((la.max() + 1, lb.max() + 1))
    np.add.at(C, (la[ok], lb[ok]), 1)
    r, c = linear_sum_assignment(-C)
    m = np.full(lb.max() + 1, -1)
    m[c] = r
    return m[lb]


def main(name, levels):
    rdir = os.path.join(STUDY, "results", "runs", name)
    runs = sorted(glob.glob(os.path.join(rdir, "*.npz")))
    base = data.load("now")
    wkey = dict(zip(base.keys, base.pool_weight))
    out = {}
    for lv in levels:
        kr, Mr, nr = load(os.path.join(rdir, "ref.npz"), lv)
        w = np.array([wkey[k] for k in kr])
        top = Mr.max(1)
        groups = [g for g in range(Mr.shape[1]) if g != nr]
        Mg = Mr[:, groups]
        second = np.sort(Mg, 1)[:, -2] if Mg.shape[1] > 1 else np.zeros(len(Mg))
        shape = {
            "top_ge_0.8_w": float(w[top >= 0.8].sum() / w.sum()),
            "top_0.5_0.8_w": float(w[(top >= 0.5) & (top < 0.8)].sum() / w.sum()),
            "top_lt_0.5_w": float(w[top < 0.5].sum() / w.sum()),
            "two_groups_ge_0.25_w": float(w[second >= 0.25].sum() / w.sum()),
            "none_mean_w": float((w * (Mr[:, nr] if nr is not None else 0)).sum() / w.sum()),
            "none_ge_0.5_w": float(w[(Mr[:, nr] if nr is not None else np.zeros(len(w))) >= 0.5].sum() / w.sum()),
        }
        core, bestj = {}, []
        for f in runs:
            rid = os.path.basename(f)[:-4]
            if rid == "ref":
                continue
            kb, Mb, nb = load(f, lv)
            common, ia, ib = np.intersect1d(kr, kb, return_indices=True)
            la, lb = Mr[ia].argmax(1), Mb[ib].argmax(1)
            ta, tb = Mr[ia].max(1), Mb[ib].max(1)
            ww = w[ia]
            row = {}
            for t in (0.0, 0.5, 0.7, 0.9):
                ok = (ta >= t) & (tb >= t)
                if nr is not None:
                    ok &= la != nr
                if nb is not None:
                    ok &= lb != nb
                row[str(t)] = {"ari": round(float(adjusted_rand_score(la[ok], lb[ok])), 4) if ok.sum() > 10 else None,
                               "kept_w": round(float(ww[ok].sum() / ww.sum()), 4)}
            ok = ta >= 0.5                                    # confident in the reference only: B may say anything
            if nr is not None:
                ok &= la != nr
            row["ref0.5"] = {"ari": round(float(adjusted_rand_score(la[ok], lb[ok])), 4),
                             "kept_w": round(float(ww[ok].sum() / ww.sum()), 4),
                             "same_w": round(float(ww[ok & (la == _map(la, lb, ok))].sum() / ww[ok].sum()), 4)}
            core[rid] = row
            C = np.zeros((Mr.shape[1], Mb.shape[1]))         # best Jaccard of each reference group's top-1 set
            np.add.at(C, (la, lb), ww)
            na, nb_ = C.sum(1), C.sum(0)
            with np.errstate(invalid="ignore", divide="ignore"):
                J = np.nan_to_num(C / (na[:, None] + nb_[None, :] - C))
            if nb is not None:
                J[:, nb] = 0
            bestj.append(J.max(1)[groups])
        suites = {}
        for rid, row in core.items():
            s = rid.split("-")[0]
            for t, v in row.items():
                suites.setdefault(s, {}).setdefault(t, []).append(v)
        summ = {s: {t: {key: round(float(np.mean([v[key] for v in vs if v.get(key) is not None])), 4)
                            for key in vs[0]} for t, vs in T.items()} for s, T in suites.items()}
        bj = np.array(bestj)
        share = (bj >= 0.6).mean(0)
        pers = {"n_runs": len(bj), "groups_ge06_in_75pct_runs": int((share >= 0.75).sum()),
                "groups_ge06_in_all_runs": int((share >= 0.999).sum()), "k": len(groups),
                "share_runs_ge06": [round(float(x), 3) for x in share],
                "top1_w": [round(float(w[Mr.argmax(1) == g].sum() / w.sum()), 4) for g in groups]}
        out[lv] = {"persistence_w": pers, "shape": {k: round(v, 4) for k, v in shape.items()}, "core_by_suite": summ, "core_runs": core}
        print(f"== {name} / {lv}", out[lv]["shape"], {k: v for k, v in pers.items() if k != "top1_w"})
        for s, T in summ.items():
            print("  ", s, "  ".join(f"t{t}: " + " ".join(f"{a} {b}" for a, b in v.items()) for t, v in T.items()))
    json.dump(out, open(os.path.join(HERE, f"analyze-{name}.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
