"""Run one method through the perturbation suite and write results/NAME.json and results/NAME-LEVEL.png.

  OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 nice -n 10 .venv/bin/python -I research/map-stability/harness/run.py \
      research/map-stability/harness/methods/baseline.py [--reps 3] [--suites S1,S2,S3,S4,S5] [--reuse] [--name NAME]

A method is a Python file with
  NAME = "short-name"
  SUITES = ("S1", "S2", "S3", "S4", "S5")         # optional; a method with no fitting step can list only S4, S5
  def fit(ctx, seed, fit_ids) -> Result | dict[level_name, Result]
where ctx is a harness.data.Context (the items to place), seed an int and fit_ids the rows the method may fit on
(the capped draw; a method that does not fit may ignore it). Result(M, labels=None, none=None, xy=None):
  M       n x k float array, rows sum to 1 (one-hot for a hard method), row order = ctx rows
  labels  optional list of k strings (the runner fills top phrases where None)
  none    optional column index of a "none of these" group
  xy      optional n x 2 positions
Every run is saved under results/runs/NAME/ (npz) so --reuse skips fits already made.

The suite (BRIEF.md): reference = now, seed 42, the corpus's own draw. S1 seeds 1, 2, 3. S2 three other capped
draws of arXiv and HN (build_corpus.py's draw with seed tags d1, d2, d3). S3 three random 90% samples of all items
(fit set = the corpus's draw within the sample). S4 the snapshot before the chapter fix (its own draw). S5 growth:
only items up to 2026-09, draw made again on them as build_corpus.py would have; compared on those items with the
reference built on everything. S5k (optional): the same, keeping the corpus's draw within those items.
"""
import argparse, gc, importlib.util, json, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from harness import data, metrics  # noqa: E402
from harness.api import Result  # noqa: E402

RESULTS = os.path.join(data.STUDY, "results")
REF_SEED = 42




def load_method(path):
    spec = importlib.util.spec_from_file_location("method_" + os.path.basename(path)[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def plan(suites, reps):
    """(run_id, suite, how) for every run; how says which context, seed and fit set."""
    runs = [("ref", "ref", {"version": "now", "seed": REF_SEED})]
    if "S1" in suites:
        runs += [(f"S1-seed{s}", "S1", {"version": "now", "seed": s}) for s in range(1, reps + 1)]
    if "S2" in suites:
        runs += [(f"S2-draw{d}", "S2", {"version": "now", "seed": REF_SEED, "draw": f"d{d}"}) for d in range(1, reps + 1)]
    if "S3" in suites:
        runs += [(f"S3-sample{r}", "S3", {"version": "now", "seed": REF_SEED, "sample": r}) for r in range(1, reps + 1)]
    if "S4" in suites:
        runs += [("S4-snapshot", "S4", {"version": "snapshot", "seed": REF_SEED})]
    if "S5" in suites:
        runs += [("S5-growth", "S5", {"version": "now", "seed": REF_SEED, "until": "2026-09", "redraw": True})]
    if "S5k" in suites:
        runs += [("S5k-growth-keepdraw", "S5k", {"version": "now", "seed": REF_SEED, "until": "2026-09", "redraw": False})]
    return runs


def context_for(how, base):
    ctx = base[how["version"]]
    if "sample" in how:
        rng = np.random.default_rng(100 + how["sample"])
        rows = np.sort(rng.choice(ctx.n, int(round(0.9 * ctx.n)), replace=False))
        ctx = ctx.subset(rows)
    if "until" in how:
        ctx = ctx.subset(np.where(ctx.month <= how["until"])[0], redraw=how["redraw"])
    fit_ids = ctx.redraw(how["draw"]) if "draw" in how else ctx.default_fit()
    return ctx, fit_ids


def check(res, n):
    if isinstance(res, Result):
        res = {"main": res}
    for lv, r in res.items():
        M = np.asarray(r.M, dtype=np.float32)
        assert M.ndim == 2 and M.shape[0] == n, f"{lv}: M must be n x k, got {M.shape} for n={n}"
        assert np.isfinite(M).all() and (M >= -1e-6).all(), f"{lv}: M must be finite and non-negative"
        s = M.sum(1)
        assert np.allclose(s, 1, atol=1e-3), f"{lv}: rows must sum to 1 (min {s.min():.4f}, max {s.max():.4f})"
        r.M = M / s[:, None]
        if r.xy is not None:
            assert np.asarray(r.xy).shape == (n, 2), f"{lv}: xy must be n x 2"
    return res


def save_run(path, keys, res, secs):
    blob = {"keys": keys, "secs": np.array(secs), "levels": np.array(list(res))}
    for lv, r in res.items():
        blob[f"M_{lv}"] = r.M
        blob[f"none_{lv}"] = np.array(-1 if r.none is None else r.none)
        if r.xy is not None:
            blob[f"xy_{lv}"] = np.asarray(r.xy, dtype=np.float32)
        if r.labels is not None:
            blob[f"labels_{lv}"] = np.array([str(x) for x in r.labels])
    np.savez_compressed(path, **blob)


def load_run(path):
    z = np.load(path, allow_pickle=False)
    out = {"secs": float(z["secs"]), "levels": {}}
    for lv in z["levels"].tolist():
        none = int(z[f"none_{lv}"])
        out["levels"][lv] = {"keys": z["keys"], "M": z[f"M_{lv}"], "none": None if none < 0 else none,
                             "xy": z[f"xy_{lv}"] if f"xy_{lv}" in z else None,
                             "labels": z[f"labels_{lv}"].tolist() if f"labels_{lv}" in z else None}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("method")
    ap.add_argument("--name")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--suites")
    ap.add_argument("--reuse", action="store_true", help="load runs already saved under results/runs/NAME/")
    ap.add_argument("--no-plot", action="store_true")
    a = ap.parse_args()
    mod = load_method(a.method)
    name = a.name or getattr(mod, "NAME", os.path.basename(a.method)[:-3])
    suites = a.suites.split(",") if a.suites else list(getattr(mod, "SUITES", ("S1", "S2", "S3", "S4", "S5")))
    rdir = os.path.join(RESULTS, "runs", name)
    os.makedirs(rdir, exist_ok=True)
    base = {"now": data.load("now")}
    runs, times = {}, {}
    for rid, suite, how in plan(suites, a.reps):
        f = os.path.join(rdir, rid + ".npz")
        if a.reuse and os.path.exists(f):
            runs[rid] = load_run(f)
            times[rid] = runs[rid]["secs"]
            print(f"{rid}: reused ({times[rid]:.0f} s when made)", flush=True)
            continue
        if how["version"] not in base:
            base[how["version"]] = data.load(how["version"])
        ctx, fit_ids = context_for(how, base)
        t = time.time()
        res = check(mod.fit(ctx, how["seed"], fit_ids), ctx.n)
        secs = time.time() - t
        save_run(f, ctx.keys, res, secs)
        runs[rid], times[rid] = load_run(f), secs
        print(f"{rid}: n={ctx.n} fit={len(fit_ids)} {secs:.0f} s", flush=True)
        del ctx, res
        gc.collect()
    ref = runs["ref"]["levels"]
    out = {"method": name, "file": os.path.relpath(a.method, data.ROOT), "suites": suites, "reps": a.reps,
           "made": time.strftime("%Y-%m-%d %H:%M"), "run_seconds": {k: round(v, 1) for k, v in times.items()},
           "levels": {}}
    ctx_now = base["now"]
    for lv, R in ref.items():
        q = metrics.quality(R, ctx_now)
        labels = R["labels"] or [", ".join(p["key"] for p in g["phrases"][:2]) for g in _by_col(q, R)]
        L = {"quality": q, "labels": labels, "suites": {}, "persistence": []}
        best = {}
        for rid, suite, _ in plan(suites, a.reps)[1:]:
            c = metrics.compare(R, runs[rid]["levels"][lv], detail=True)
            best.setdefault(suite, []).append(c.pop("best_jaccard_a"))
            L["suites"].setdefault(suite, {"runs": {}})["runs"][rid] = c
        for suite, S in L["suites"].items():
            keys = [k for k in next(iter(S["runs"].values())) if isinstance(next(iter(S["runs"].values()))[k], (int, float))]
            S["mean"] = {k: round(float(np.mean([r[k] for r in S["runs"].values() if k in r])), 4) for k in keys}
        groups = [g for g in range(R["M"].shape[1]) if g != R["none"]]
        for x, g in enumerate(groups):
            row = {"g": g, "label": labels[g], "n_top1": int((R["M"].argmax(1) == g).sum())}
            for suite, bl in best.items():
                row[suite] = round(float(np.mean([b[x] for b in bl])), 3)
            row["min_all"] = round(float(min(b[x] for bl in best.values() for b in bl)), 3) if best else None
            L["persistence"].append(row)
        out["levels"][lv] = L
        if not a.no_plot:
            png = os.path.join(RESULTS, f"{name}-{lv}.png")
            from harness.plot import plot_run
            plot_run(R, ctx_now, labels, png, f"{name}, {lv}")
            L["png"] = os.path.relpath(png, data.STUDY)
    json.dump(out, open(os.path.join(RESULTS, name + ".json"), "w"), indent=1, ensure_ascii=False)
    print_summary(out)


def _by_col(q, R):
    """quality() lists groups without the none column; give a per-column view (empty for none)."""
    by = {g["g"]: g for g in q["groups"]}
    return [by.get(c, {"phrases": []}) for c in range(R["M"].shape[1])]


def print_summary(out):
    for lv, L in out["levels"].items():
        q = L["quality"]
        print(f"\n== {out['method']} / {lv}: k={q['k']} distinct_median={q['distinct_median']} top3_cov={q['top3_coverage_median']} "
              f"one_sided_max={q['one_sided_max']} ({q['one_sided_max_stream']}) size_entropy={q['size_entropy']} unclear={q['unclear']} none={q['none_share']}")
        for suite, S in L["suites"].items():
            m = S["mean"]
            print(f"  {suite:4s} ari={m.get('ari')} nmi={m.get('nmi')} tv={m.get('tv')} jac06={m.get('jaccard06')} "
                  f"disp_med={m.get('disp_median')} (runs: " + ", ".join(f"{r['ari']}" for r in S["runs"].values()) + ")")


if __name__ == "__main__":
    main()
