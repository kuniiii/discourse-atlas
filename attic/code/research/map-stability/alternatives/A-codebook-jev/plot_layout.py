"""Draw the anchored layout (the harness PNG draws on corpus/map.json positions, not on a method's xy).
Left: every item, jevfill level (Jev where asked, distilled twin elsewhere). Right: only the items Jev answered.
Colour = top region, opacity = top membership, black = "none" on top. Region names at their anchors.
Writes out/anchored-layout.png and results/A-codebook-jev-anchored.png.
"""
import os, sys, shutil
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import jpath, K, names, STUDY, item_text, text_hash, load_items  # noqa: E402
import method as meth  # noqa: E402

PAL = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f", "#edc948", "#b07aa1", "#ff9da7", "#9c755f", "#bab0ac",
       "#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#000000"]


def main():
    z = np.load(os.path.join(STUDY, "results", "runs", "A-codebook-jev", "ref.npz"))
    M, xy, keys = z["M_jevfill"], z["xy_jevfill"], z["keys"]
    now = load_items("now")
    st = meth.jev_store()
    asked = np.array([text_hash(item_text(now[k])) in st for k in keys])
    ed = meth.edition()
    A = ed["anchors"]
    top, p = M.argmax(1), M.max(1)
    fig, axes = plt.subplots(1, 2, figsize=(18, 9), dpi=100)
    for ax, mask, title in ((axes[0], np.ones(len(M), bool), f"All {len(M):,} items (Jev on {asked.sum():,}, distilled twin on the rest)"),
                            (axes[1], asked, f"Only the {asked.sum():,} items Jev answered")):
        col = np.array([matplotlib.colors.to_rgba(PAL[g]) for g in top[mask]])
        col[:, 3] = 0.15 + 0.75 * p[mask]
        ax.scatter(xy[mask, 0], xy[mask, 1], s=3, c=col, linewidths=0)
        for g in range(K + 1):
            ax.text(A[g, 0], A[g, 1], names("main")[g], fontsize=8.5, ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec=PAL[g], alpha=0.85))
        ax.set_title(title, fontsize=11)
        ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect("equal")
    fig.suptitle("A-codebook-jev: anchored layout. Colour = top region, opacity = its membership, black = none of these. "
                 "Anchors by classical MDS of Jev's co-membership.", fontsize=11)
    fig.tight_layout()
    f = jpath("anchored-layout.png")
    fig.savefig(f)
    shutil.copy(f, os.path.join(STUDY, "results", "A-codebook-jev-anchored.png"))
    print(f)


if __name__ == "__main__":
    main()
