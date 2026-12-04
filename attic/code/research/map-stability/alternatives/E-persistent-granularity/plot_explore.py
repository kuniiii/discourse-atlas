"""Draw the stability curve from explore.json (and explore_hdbscan.json if present): agreement with the reference
(ARI) against the number of groups, one line per perturbation, the baseline's numbers at 14 and 64 as points.
Writes stability-curve.png next to this file (a file for reading, not a page)."""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = os.path.dirname(os.path.dirname(HERE))
BLUE, ORANGE, GREEN, INK, MUTED, GRID, SURFACE = "#2a78d6", "#eb6834", "#1baf7a", "#1f1f1d", "#6b6a64", "#e4e3dd", "#fcfcfa"


def main(graph="cos"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ex = {"graphs": {}}
    for g in ("cos", "fuzzy"):
        f = os.path.join(HERE, f"explore-{g}.json")
        if os.path.exists(f):
            ex["graphs"][g] = json.load(open(f))["graphs"][g]
    base = json.load(open(os.path.join(STUDY, "results", "baseline.json")))
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), facecolor=SURFACE)
    for ax, g in zip(axes, [graph, "fuzzy" if graph == "cos" else "cos"]):
        if g not in ex["graphs"]:
            ax.set_visible(False); continue
        rows = [r for r in ex["graphs"][g] if r["k_ref"] > 1]
        k = np.array([r["k_ref"] for r in rows])
        for s, c, name in (("S1", BLUE, "S1 seed"), ("S2", ORANGE, "S2 another draw"), ("S3", GREEN, "S3 90% sample")):
            y = [r["ari_ref"][s] for r in rows]
            ax.plot(k, y, color=c, lw=2, marker="o", ms=5, label=name, zorder=3)
            ax.annotate(name, (k[-1], y[-1]), xytext=(6, 0), textcoords="offset points", color=INK, fontsize=9, va="center")
        pm = [r["ari_pairs_min"] for r in rows]
        ax.plot(k, pm, color=MUTED, lw=1.5, ls="--", label="worst pair of any two runs", zorder=2)
        for lv, kb in (("region", 14), ("cluster", 64)):
            for s, c, mk in (("S1", BLUE, "D"), ("S2", ORANGE, "D"), ("S3", GREEN, "D")):
                v = base["levels"][lv]["suites"][s]["mean"]["ari"]
                ax.scatter([kb], [v], marker=mk, s=60, facecolor="white", edgecolor=c, lw=2, zorder=4)
        ax.text(14, 0.36, "baseline\n(Ward on UMAP)", color=MUTED, fontsize=8, ha="center")
        ax.axhline(0.9, color=INK, lw=1, ls=":", zorder=1)
        ax.text(k.min(), 0.91, "ARI 0.9: a name can be trusted", color=INK, fontsize=8)
        ax.set_xscale("log")
        ax.set_xticks([2, 3, 5, 7, 10, 14, 20, 30, 50, 64, 90])
        ax.set_xticklabels(["2", "3", "5", "7", "10", "14", "20", "30", "50", "64", "90"])
        ax.set_ylim(-0.05, 1.02)
        ax.set_xlim(1.7, 110)
        ax.set_xlabel("groups in the reference partition (Louvain resolution rising to the right)", color=INK)
        ax.set_ylabel("agreement with the reference (ARI, mean of runs)", color=INK)
        ax.set_title(f"Louvain on the {'cosine' if g == 'cos' else 'UMAP fuzzy'} kNN graph", color=INK, fontsize=11, loc="left")
        ax.grid(color=GRID, lw=0.8)
        ax.set_facecolor(SURFACE)
        for sp_ in ax.spines.values():
            sp_.set_color(GRID)
        ax.tick_params(colors=MUTED)
        ax.legend(loc="lower left", fontsize=8, frameon=False)
    fig.suptitle("How many groups repeat? Alternative E, stability against granularity", color=INK, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "stability-curve.png"), dpi=110, facecolor=SURFACE)


if __name__ == "__main__":
    main(*sys.argv[1:])
