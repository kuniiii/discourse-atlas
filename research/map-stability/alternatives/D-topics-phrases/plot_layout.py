"""PNG of a D layout: items at their own positions (not the corpus map), coloured by the membership-weighted mix of
their topics' colours, each anchor labelled by its topic's top phrases; items placed only by neighbours drawn as
hollow grey rings. A file for reading the result, not a page."""
import numpy as np


def plot_layout(xy, M, A, labels, path, title, by_nn=None, w=None):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from harness.plot import _palette, _assign, SURFACE, INK, MUTED
    k = M.shape[1]
    top = M.argmax(1)
    cols = _assign(xy, top, list(range(k)))
    C = M @ cols
    fig, ax = plt.subplots(1, 2, figsize=(18, 9), facecolor=SURFACE, gridspec_kw={"width_ratios": [1.6, 1]})
    a = ax[0]
    a.set_facecolor(SURFACE)
    o = np.argsort(M.max(1))                               # clear items drawn last
    keep = np.ones(len(xy), bool) if by_nn is None else ~by_nn
    oo = [i for i in o if keep[i]]
    a.scatter(xy[oo, 0], xy[oo, 1], s=2.5, c=np.clip(C[oo], 0, 1), linewidths=0, alpha=0.85)
    if by_nn is not None and by_nn.any():
        a.scatter(xy[by_nn, 0], xy[by_nn, 1], s=6, facecolors="none", edgecolors="#9a9890", linewidths=0.3, alpha=0.6)
    for g in range(k):
        a.text(A[g, 0], A[g, 1], f"{g} {labels[g]}", fontsize=7 if k > 20 else 9, color=INK, ha="center", va="center",
               bbox=dict(boxstyle="round,pad=0.2", fc=SURFACE, ec="none", alpha=0.75))
    a.set_title(title, color=INK, fontsize=11, loc="left")
    a.set_xticks([]); a.set_yticks([])
    for s in a.spines.values():
        s.set_visible(False)
    b = ax[1]
    b.set_facecolor(SURFACE)
    tm = M.max(1)
    b.hist(tm, bins=40, color="#2a78d6")
    b.set_title("top membership per item (1 = one clear topic)", color=INK, fontsize=10, loc="left")
    b.tick_params(colors=MUTED, labelsize=8)
    for s in ("top", "right"):
        b.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=110, facecolor=SURFACE)
    plt.close(fig)
