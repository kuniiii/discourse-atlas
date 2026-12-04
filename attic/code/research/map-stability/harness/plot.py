"""A PNG of a run's groups on the current 2D map positions (corpus/map.json x, y), soft membership as blended colour.

Left: each item's colour is the membership-weighted mix of its groups' colours (a "none" column is light grey), so
an item between groups shows a mixed colour. Each group is labelled at the median position of its top-1 members with
its number and top phrase, so identity never rests on colour alone. Right: top membership (dark = clear home,
light = shared between groups); a hard method is dark everywhere.
"""
import json
import numpy as np

HUES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]  # dataviz default order
SURFACE, INK, MUTED, NONE = "#fcfcfa", "#1f1f1d", "#6b6a64", "#d6d5cf"


def _rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def _palette():
    base = [_rgb(h) for h in HUES]
    return base + [c + (1 - c) * 0.5 for c in base]      # 8 hues, then the same hues as half tints: 16 colours


def _assign(XY, top, groups):
    """Colours so that groups that touch on the map differ most. Touching = items among each other's 8 nearest
    neighbours in 2D. With 16 groups or fewer every group gets its own colour; beyond that colours repeat, but
    never between groups that touch much (labels carry identity)."""
    from sklearn.neighbors import NearestNeighbors
    pal = _palette()
    nn = NearestNeighbors(n_neighbors=9).fit(XY).kneighbors(XY, return_distance=False)[:, 1:]
    gi = {g: x for x, g in enumerate(groups)}
    k = len(groups)
    W = np.zeros((k, k))
    a = np.array([gi.get(t, -1) for t in top])
    for col in nn.T:
        b = a[col]
        ok = (a >= 0) & (b >= 0) & (a != b)
        np.add.at(W, (a[ok], b[ok]), 1)
    W = W + W.T
    D = np.array([[np.linalg.norm(c - d) for d in pal] for c in pal])
    col = {}
    for x in np.argsort(-W.sum(1)):                     # most connected first
        used = set(col.values())
        cand = [c for c in range(len(pal)) if k > len(pal) or c not in used]
        pen = [sum(W[x, h] * np.exp(-D[c, col[h]] / 0.25) for h in col) + 1e-6 * sum(v == c for v in col.values()) for c in cand]
        col[x] = cand[int(np.argmin(pen))]
    return np.array([pal[col[x]] for x in range(k)])


def plot_run(run, ctx_now, labels, path, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    m = json.load(open(ctx_now.paths["map"]))
    pos = {r["id"]: (r["x"], r["y"]) for r in m["items"]}
    key_xy = {k: pos[i] for k, i in zip(ctx_now.keys, ctx_now.ids) if i in pos}
    keep = np.array([k in key_xy for k in run["keys"]])
    M = run["M"][keep].astype(np.float64)
    XY = np.array([key_xy[k] for k in run["keys"][keep]])
    none = run.get("none")
    k = M.shape[1]
    groups = [g for g in range(k) if g != none]
    top = M.argmax(1)
    cen = np.array([np.median(XY[top == g], 0) if (top == g).any() else XY.mean(0) for g in range(k)])
    C = np.zeros((k, 3))
    C[groups] = _assign(XY, top, groups)
    if none is not None:
        C[none] = _rgb(NONE)
    rgb = np.clip(M @ C, 0, 1)
    fig, ax = plt.subplots(1, 2, figsize=(17, 8.6), dpi=110, facecolor=SURFACE)
    order = np.argsort(M.max(1))[::-1]                  # mixed items drawn last, on top
    ax[0].scatter(XY[order, 0], XY[order, 1], c=rgb[order], s=2.2, linewidths=0)
    small = len(groups) > 20
    for g in groups:
        if not (top == g).any():
            continue
        lab = f"{g}" if small else f"{g} {labels[g]}" if labels and labels[g] else f"{g}"
        ax[0].text(cen[g, 0], cen[g, 1], lab, fontsize=6.5 if small else 8, color=INK, ha="center", va="center",
                   bbox=dict(boxstyle="round,pad=0.18", fc=SURFACE, ec="none", alpha=0.82))
    tm = M.max(1)
    sc = ax[1].scatter(XY[:, 0], XY[:, 1], c=tm, cmap="Blues", vmin=0, vmax=1, s=2.2, linewidths=0)
    cb = fig.colorbar(sc, ax=ax[1], fraction=0.035, pad=0.01)
    cb.set_label("top membership", color=MUTED)
    ax[0].set_title(title + f": {len(groups)} groups, blended by membership", color=INK, fontsize=11, loc="left")
    ax[1].set_title(f"How clear each item's home is (under 0.5: {float((tm < 0.5).mean()):.1%} of items)",
                    color=INK, fontsize=11, loc="left")
    for a in ax:
        a.set_facecolor(SURFACE); a.set_xticks([]); a.set_yticks([])
        for s in a.spines.values():
            s.set_visible(False)
        a.set_aspect("equal")
    if small and labels:
        txt = "   ".join(f"{g} {labels[g]}" for g in groups if labels[g])
        fig.text(0.01, 0.01, txt, fontsize=5.5, color=MUTED, wrap=True)
    fig.text(0.99, 0.995, "positions: corpus/map.json (now). Colours carry no meaning beyond identity.", fontsize=7,
             color=MUTED, ha="right", va="top")
    fig.tight_layout(rect=(0, 0.085 if small else 0.01, 1, 0.975))
    fig.savefig(path, facecolor=SURFACE)
    plt.close(fig)
