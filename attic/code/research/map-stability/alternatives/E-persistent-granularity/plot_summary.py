"""The summary figure for alternative E (a file for reading, not a page): stability-summary.png next to this file.

Left: one Louvain fit per run on the cosine kNN graph, agreement with the reference (ARI, all items) at each
resolution, one line per perturbation (explore-cos.json). Right: every variant through the harness, ARI over all
items against ARI on the confident core (top membership 0.5 or more in both runs), mean over S1 to S5k with the
range over suites (results/*.json, analyze-*.json)."""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(os.path.dirname(os.path.dirname(HERE)), "results")
BLUE, ORANGE, GREEN, INK, MUTED, GRID, SURFACE = "#2a78d6", "#eb6834", "#1baf7a", "#1f1f1d", "#6b6a64", "#e4e3dd", "#fcfcfa"
SUITES = ["S1", "S2", "S3", "S4", "S5", "S5k"]
ROWS = [("baseline", "region", "Baseline, Ward on UMAP"),
        ("baseline", "cluster", "Baseline, Ward on UMAP"),
        ("E-persistent-granularity-coarse", "g035", "E, Louvain ensemble"),
        ("E-persistent-granularity-coarse", "g045", "E, Louvain ensemble"),
        ("E-persistent-granularity", "supported", "E, Louvain ensemble (chosen)"),
        ("E-persistent-granularity", "k14", "E, Louvain ensemble"),
        ("E-persistent-granularity-single", "supported", "E, one Louvain fit"),
        ("E-persistent-granularity-single", "k14", "E, one Louvain fit"),
        ("E-persistent-granularity-hdbscan", "eom400", "E, HDBSCAN on UMAP 10D"),
        ("E-persistent-granularity-hdbscan", "leaf200", "E, HDBSCAN on UMAP 10D")]


def style(ax):
    ax.grid(color=GRID, lw=0.8)
    ax.set_facecolor(SURFACE)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.tick_params(colors=MUTED)


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 6.2), facecolor=SURFACE, gridspec_kw={"width_ratios": [1.05, 1]})

    ex = json.load(open(os.path.join(HERE, "explore-cos.json")))["graphs"]["cos"]
    rows = [r for r in ex if r["k_ref"] > 1]
    x = np.arange(len(rows))
    for s, c, name in (("S1", BLUE, "S1 Louvain seed"), ("S2", ORANGE, "S2 another draw"), ("S3", GREEN, "S3 90% sample")):
        y = [r["ari_ref"][s] for r in rows]
        a1.plot(x, y, color=c, lw=2, marker="o", ms=5, zorder=3)
        a1.annotate(name, (x[-1], y[-1]), xytext=(8, 0), textcoords="offset points", color=INK, fontsize=9, va="center")
    pm = [r["ari_pairs_min"] for r in rows]
    a1.plot(x, pm, color=MUTED, lw=1.5, ls="--", zorder=2)
    a1.annotate("worst pair of runs", (x[-1], pm[-1]), xytext=(8, 0), textcoords="offset points", color=MUTED,
                fontsize=9, va="center")
    a1.axhline(0.9, color=INK, lw=1, ls=":")
    a1.text(0, 0.915, "ARI 0.9: a name can be trusted", color=INK, fontsize=9)
    a1.set_xticks(x)
    a1.set_xticklabels([f"{r['k_ref']}\n{r['gamma']:g}" for r in rows], fontsize=8)
    a1.set_xlim(-0.5, len(rows) + 2.2)
    a1.set_ylim(-0.1, 1.0)
    a1.set_xlabel("groups in the reference (top) at Louvain resolution (bottom)", color=INK)
    a1.set_ylabel("agreement with the reference, all items (ARI, mean of runs)", color=INK)
    a1.set_title("One Louvain fit per run, cosine kNN graph: no resolution reaches 0.9", color=INK, fontsize=11, loc="left")
    style(a1)

    J, A = {}, {}
    for name, lv, _ in ROWS:
        J.setdefault(name, json.load(open(os.path.join(RES, name + ".json"))))
        A.setdefault(name, json.load(open(os.path.join(HERE, f"analyze-{name}.json"))))
    ys = np.arange(len(ROWS))[::-1]
    for y, (name, lv, label) in zip(ys, ROWS):
        L = J[name]["levels"][lv]
        allv = [L["suites"][s]["mean"]["ari"] for s in SUITES if s in L["suites"]]
        core = A[name][lv]["core_by_suite"]
        cv = [core[s]["0.5"]["ari"] for s in SUITES if s in core]
        kept = np.mean([core[s]["0.5"]["kept_w"] for s in SUITES if s in core])
        a2.plot([min(allv), max(allv)], [y + 0.13] * 2, color=MUTED, lw=2, solid_capstyle="round")
        a2.scatter([np.mean(allv)], [y + 0.13], s=60, facecolor="white", edgecolor=INK, lw=1.8, zorder=3)
        if kept < 0.99:
            a2.plot([min(cv), max(cv)], [y - 0.13] * 2, color=BLUE, lw=2, solid_capstyle="round", alpha=0.6)
            a2.scatter([np.mean(cv)], [y - 0.13], s=60, color=BLUE, zorder=3)
            a2.text(1.025, y - 0.13, f"core: {kept:.0%} of items", color=MUTED, fontsize=8, va="center")
        k = L["quality"]["k"]
        a2.text(-0.02, y, f"{label}, k={k}", color=INK, fontsize=9, va="center", ha="right",
                fontweight="bold" if "chosen" in label else "normal")
    a2.axvline(0.9, color=INK, lw=1, ls=":")
    a2.set_yticks([])
    a2.set_xlim(0.2, 1.22)
    a2.set_ylim(-0.7, len(ROWS) - 0.3)
    a2.set_xlabel("ARI against the reference, mean over S1 to S5k (line: range over suites)", color=INK)
    a2.set_title("Through the harness: open dot all items, blue dot the confident core", color=INK, fontsize=11,
                 loc="left")
    style(a2)
    fig.suptitle("Alternative E: how much structure does the data support?", color=INK, x=0.01, ha="left", fontsize=13)
    fig.tight_layout()
    fig.subplots_adjust(left=0.06, wspace=0.62)
    fig.savefig(os.path.join(HERE, "stability-summary.png"), dpi=110, facecolor=SURFACE)


if __name__ == "__main__":
    main()
