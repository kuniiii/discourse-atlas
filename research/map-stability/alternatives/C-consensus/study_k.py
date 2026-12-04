"""Which granularity does the consensus hold at, and which groups hold? Writes study_k.json and stability_by_k.png.

Uses the four ensembles the harness made on the current corpus with its own draw as the basis: seed 42 (the
reference) and seeds 1, 2, 3 (S1). They share no member, draw, subsample or UMAP seed. For every k in KS:
  - consensus of each ensemble (average linkage and spectral), each pair of ensembles compared with the harness's
    compare(): ARI, TV, Jaccard 0.6 (6 pairs);
  - single fits: ARI between members of one ensemble (15 disjoint pairs per ensemble), the baseline-like number;
  - PAC: share of basis pairs that are together in 10% to 90% of members (low = crisp; Senbabaoglu et al. 2014);
  - quality of the reference consensus (size balance, distinct phrases, top-3 coverage, one-sidedness, unclear).
Then per group at 14 and 64 (reference ensemble, average linkage and spectral): size, Monti's cluster consensus,
best Jaccard partner in each other ensemble, share of members with a clear home (top membership 0.8 or more).
Also: how close single baseline fits are to the consensus.
Run after the harness (one heavy process at a time).
"""
import glob, itertools, json, os, sys, time
import numpy as np
from sklearn.metrics import adjusted_rand_score as ari

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, STUDY)
sys.path.insert(0, HERE)
from harness import data, metrics  # noqa: E402
import method  # noqa: E402

ctx = data.load("now")
basis = np.sort(ctx.default_fit())
fh = method.fit_hash(ctx, basis)
SEEDS = [42, 1, 2, 3]
ens = {}
for s in SEEDS:
    d = os.path.join(method.MCACHE, f"now-n{ctx.n}-s{s}-f{fh}-e{method.EPOCHS}")
    fs = sorted(glob.glob(os.path.join(d, "m*.npz")))
    assert len(fs) >= 30, (d, len(fs))
    ens[s] = np.stack([np.load(f)["labs"] for f in fs[:30]])
KS = method.KS
only = [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else KS


def run_of(M):
    return {"keys": ctx.keys, "M": M, "none": None, "xy": None}


out = {"basis_n": int(len(basis)), "seeds": SEEDS, "R": 30, "by_k": {}, "groups": {}}
cons = {}
for k in only:
    t = time.time()
    a = KS.index(k)
    row = {}
    for how in ("average", "spectral"):
        Ms, pacs = {}, []
        for s in SEEDS:
            M, lab_b, info = method.consensus_level(ens[s][:, a, :], basis, k, s, how)
            Ms[s] = M
            if "pac_10_90" in info:
                pacs.append((info["pac_10_90"], info["pac_ever_together"]))
            if k in (14, 64):
                cons[(how, k, s)] = (M, lab_b, info)
        pr = [metrics.compare(run_of(Ms[x]), run_of(Ms[y])) for x, y in itertools.combinations(SEEDS, 2)]
        q = metrics.quality(run_of(Ms[42]), ctx)
        row[how] = {"ari": round(float(np.mean([p["ari"] for p in pr])), 4),
                    "ari_min": round(float(np.min([p["ari"] for p in pr])), 4),
                    "tv": round(float(np.mean([p["tv"] for p in pr])), 4),
                    "jaccard06": round(float(np.mean([p["jaccard06"] for p in pr])), 4),
                    "q": {x: q[x] for x in ("size_entropy", "size_min_share", "size_max_share", "distinct_median",
                                            "top3_coverage_median", "one_sided_max", "one_sided_max_stream", "unclear")}}
        if pacs:
            row["pac_10_90"] = round(float(np.mean([p[0] for p in pacs])), 4)
            row["pac_ever_together"] = round(float(np.mean([p[1] for p in pacs])), 4)
    mm = []
    for s in SEEDS:
        for r in range(0, 30, 2):
            mm.append(ari(ens[s][r, a], ens[s][r + 1, a]))
    row["single_fit_ari"] = round(float(np.mean(mm)), 4)
    row["single_fit_ari_sd"] = round(float(np.std(mm)), 4)
    out["by_k"][str(k)] = row
    print(k, json.dumps({h: {x: row[h][x] for x in ("ari", "tv", "jaccard06")} for h in ("average", "spectral")}),
          "pac", row.get("pac_10_90"), row.get("pac_ever_together"), "single", row["single_fit_ari"], f"{time.time() - t:.0f} s", flush=True)

# per group, at 14 and 64
for how, k in [(h, k) for h in ("average", "spectral") for k in (14, 64) if k in only]:
    M, lab_b, info = cons[(how, k, 42)]
    q = metrics.quality(run_of(M), ctx)
    top = M.argmax(1)
    rows = []
    others = {s: cons[(how, k, s)][0].argmax(1) for s in SEEDS[1:]}
    for g in range(k):
        mem = top == g
        best = []
        for s, lo in others.items():
            C = np.bincount(lo[mem], minlength=k).astype(float)
            nb = np.bincount(lo, minlength=k).astype(float)
            J = C / (mem.sum() + nb - C)
            best.append(float(J.max()) if mem.sum() else 0.0)
        G = q["groups"][g]
        rows.append({"g": g, "label": ", ".join(p["key"] for p in G["phrases"][:3]), "n_top1": int(mem.sum()),
                     "n_basis": int(info["sizes_basis"][g]), "monti_consensus": info["group_consensus"][g],
                     "best_jaccard_other_ensembles": [round(b, 3) for b in best],
                     "min_best_jaccard": round(min(best), 3),
                     "clear_home_share": round(float((M[mem, g] >= 0.8).mean()), 3) if mem.sum() else None,
                     "mean_top_membership": round(float(M[mem, g].mean()), 3) if mem.sum() else None,
                     "stream": G["stream"], "stream_share": G["stream_share"]})
    rows.sort(key=lambda r: -r["min_best_jaccard"])
    out["groups"][f"{how}-{k}"] = rows

# single baseline fits against the consensus
bdir = os.path.join(STUDY, "results", "runs", "baseline")
bl = {}
for f in ("ref", "S1-seed1", "S1-seed2", "S1-seed3"):
    z = np.load(os.path.join(bdir, f + ".npz"))
    assert (z["keys"] == ctx.keys).all()
    bl[f] = {14: z["M_region"].argmax(1), 64: z["M_cluster"].argmax(1)}
vs = {}
for how, k in [(h, k) for h in ("average", "spectral") for k in (14, 64) if k in only]:
    c = cons[(how, k, 42)][0].argmax(1)
    vs[f"{how}-{k}"] = {"baseline_runs_vs_consensus": [round(ari(bl[f][k], c), 4) for f in bl],
                        "baseline_runs_vs_each_other": [round(ari(bl[x][k], bl[y][k]), 4) for x, y in itertools.combinations(bl, 2)]}
out["baseline_vs_consensus"] = vs
name = "study_k.json" if len(sys.argv) < 2 else f"study_k-{sys.argv[1].replace(',', '_')}.json"
json.dump(out, open(os.path.join(HERE, name), "w"), indent=1, ensure_ascii=False)

if len(only) > 5:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ks = [int(k) for k in out["by_k"]]
    fig, ax = plt.subplots(figsize=(9, 4.6), dpi=150)
    fig.patch.set_facecolor("#fcfcfa"); ax.set_facecolor("#fcfcfa")
    series = [("Consensus, average linkage", [out["by_k"][str(k)]["average"]["ari"] for k in ks], "#2a78d6"),
              ("Consensus, spectral", [out["by_k"][str(k)]["spectral"]["ari"] for k in ks], "#eb6834"),
              ("Single fit (one member to another)", [out["by_k"][str(k)]["single_fit_ari"] for k in ks], "#1baf7a")]
    for lab, y, col in series:
        ax.plot(ks, y, color=col, lw=2, marker="o", ms=4, label=lab)
        ax.annotate(lab, (ks[-1], y[-1]), xytext=(6, 0), textcoords="offset points", va="center", fontsize=8, color="#1f1f1d")
    for v in (14, 64):
        ax.axvline(v, color="#d6d5cf", lw=1, zorder=0)
    ax.set_xscale("log"); ax.set_xticks([2, 4, 6, 8, 10, 14, 20, 32, 64]); ax.set_xticklabels(["2", "4", "6", "8", "10", "14", "20", "32", "64"])
    ax.set_ylim(0, 1); ax.set_xlabel("number of groups k", color="#6b6a64"); ax.set_ylabel("ARI between independent runs", color="#6b6a64")
    ax.grid(axis="y", color="#e6e5df", lw=0.6); [s.set_visible(False) for s in ax.spines.values()]
    ax.tick_params(colors="#6b6a64", labelsize=8)
    ax.legend(loc="lower left", frameon=False, fontsize=8)
    ax.set_title("C consensus: agreement of two independent ensembles at each k (4 ensembles of 30 fits, 6 pairs)", fontsize=9, color="#1f1f1d", loc="left")
    fig.subplots_adjust(right=0.74)
    fig.savefig(os.path.join(HERE, "stability_by_k.png"))
