"""Today's map against the rich-text map: neighbours, codebook v2 regions on the layout, lens mixing; and the picture.

  .venv/bin/python -I research/rich-space/map/compare.py        (project root venv: numpy, scikit-learn, matplotlib)

Today:  space corpus/work/emb-bge-base-en-v1.5-short-centred.npy (titles, centred), layout corpus/map.json.
New:    space research/rich-space/map/space.npy (gemma full text, centred + CORAL), layout research/rich-space/map/map.json.
Every count is over works (a preprint of a venue paper is not a dot). Codebook v2 top region per item comes from the
cached Jev answers via research/rich-space/spaces.py (no call). Writes compare.json, compare.txt, before-after.png
(two panels, dots coloured by codebook top region) and before-after-regions.png (one small panel per region and layout).
"""
import collections, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RICH = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(RICH))
sys.path.insert(0, RICH)
import spaces as SP  # noqa: E402

items = SP.ITEMS
N = len(items)
ids = [r["id"] for r in items]
lens, work, REGION = SP.LENS, SP.WORK, SP.REGION
assert json.load(open(os.path.join(ROOT, "corpus", "work", "emb-ids.json"))) == ids, "today's vectors are not in items order"

LAYOUTS = {}
for nm, p in (("today", os.path.join(ROOT, "corpus", "map.json")), ("new", os.path.join(HERE, "map.json"))):
    mi = {m["id"]: m for m in json.load(open(p))["items"]}
    LAYOUTS[nm] = {"xy": np.array([[mi[i]["x"], mi[i]["y"]] for i in ids]), "reg": np.array([mi[i]["region"] for i in ids]),
                   "clu": np.array([mi[i]["cluster"] for i in ids])}
SPACE = {"today": np.load(os.path.join(ROOT, "corpus", "work", "emb-bge-base-en-v1.5-short-centred.npy")).astype(np.float32),
         "new": np.load(os.path.join(HERE, "space.npy")).astype(np.float32)}
LINES, J = [], {}


def say(*a):
    s = " ".join(str(x) for x in a)
    LINES.append(s)
    print(s, flush=True)


widx = np.where(work)[0]
K = 15


def recall(C, XY):
    """As research/flaneur/probe.py: 2,000 sampled works (seed 7); share of each one's 15 nearest by meaning that are
    among its 15 / 50 / 150 nearest dots."""
    rng = np.random.default_rng(7)
    samp = rng.choice(widx, 2000, replace=False)
    Cw, XYw = C[widx], XY[widx]
    hit = {15: [], 50: [], 150: []}
    for a in range(0, len(samp), 250):
        part = samp[a:a + 250]
        sm = C[part] @ Cw.T
        d2 = ((XY[part][:, None, :] - XYw[None, :, :]) ** 2).sum(-1)
        for n, i in enumerate(part):
            me = np.searchsorted(widx, i)
            sm[n, me], d2[n, me] = -9, 9
            hd = np.argpartition(-sm[n], 15)[:15]
            rk2 = np.argsort(np.argsort(d2[n]))
            for k in hit:
                hit[k].append(float((rk2[hd] < k).mean()))
    return {str(k): round(float(np.mean(v)), 3) for k, v in hit.items()}


def knn2d(XY, k=K):
    """15 nearest dots of every work, among works (identical positions of twins never arise: twins are not works)."""
    P = XY[widx]
    out = np.zeros((len(widx), k), dtype=np.int64)
    for a in range(0, len(widx), 1500):
        d2 = ((P[a:a + 1500][:, None, :] - P[None, :, :]) ** 2).sum(-1)
        d2[np.arange(d2.shape[0]), np.arange(a, a + d2.shape[0])] = 9
        nn = np.argpartition(d2, k, axis=1)[:, :k]
        out[a:a + 1500] = widx[nn]
    return out


REGS = [r for r, _ in collections.Counter(REGION[work & (REGION != "")]).most_common()]
has = REGION[widx] != ""
base = {r: float((REGION[widx][has] == r).mean()) for r in REGS}


def layout_scores(XY):
    nn = knn2d(XY)
    me_l, me_r = lens[widx], REGION[widx]
    other = lens[nn] != me_l[:, None]
    same = (REGION[nn] == me_r[:, None]) & (me_r[:, None] != "") & (REGION[nn] != "")
    ok = (me_r[:, None] != "") & (REGION[nn] != "")
    res = {"other_lens_2d": {L: round(float(other[me_l == L].mean()), 3) for L in SP.LENSES + ["all"] if L != "all"}}
    res["other_lens_2d"]["all"] = round(float(other.mean()), 3)
    res["same_region_2d"] = round(float(same[has].sum() / ok[has].sum()), 3)
    res["same_region_2d_lift"] = round(float(np.mean([same[n].sum() / ok[n].sum() / base[me_r[n]] for n in np.where(has)[0] if ok[n].any()])), 2)
    res["useful_mix_2d"] = round(float((same & other)[has].mean()), 3)
    # per region: 2D neighbour agreement, and spread = median distance to the region's median point / the same for all works
    allspread = float(np.median(np.linalg.norm(XY[widx] - np.median(XY[widx], 0), axis=1)))
    per = {}
    for r in REGS:
        m = me_r == r
        pts = XY[widx][m]
        spread = float(np.median(np.linalg.norm(pts - np.median(pts, 0), axis=1))) / allspread
        per[r] = {"n": int(m.sum()), "agree_2d": round(float(same[m].sum() / ok[m].sum()), 3),
                  "lift_2d": round(float(same[m].sum() / ok[m].sum() / base[r]), 2), "spread": round(spread, 3)}
    res["per_region"] = per
    res["median_spread"] = round(float(np.median([v["spread"] for v in per.values()])), 3)
    return res


from sklearn.metrics import adjusted_rand_score as ARI, normalized_mutual_info_score as NMI  # noqa: E402

say("== Today's map (titles, centred) against the rich-text map (gemma full text, centred + CORAL 0.3)")
for nm in ("today", "new"):
    L = LAYOUTS[nm]
    J[nm] = {"recall_15nn_meaning_in_dots": recall(SPACE[nm], L["xy"])}
    J[nm].update(layout_scores(L["xy"]))
    m = work & (REGION != "")
    J[nm]["map_regions_vs_codebook"] = {"nmi": round(float(NMI(REGION[m], L["reg"][m])), 3), "ari": round(float(ARI(REGION[m], L["reg"][m])), 3),
                                        "nmi_64": round(float(NMI(REGION[m], L["clu"][m])), 3)}
    J[nm]["map_regions_lens_purity"] = round(float(np.mean([collections.Counter(lens[work & (L["reg"] == g)]).most_common(1)[0][1] / (work & (L["reg"] == g)).sum()
                                                            for g in set(L["reg"][work].tolist())])), 3)
J["cross"] = {"new_space_on_today_layout": recall(SPACE["new"], LAYOUTS["today"]["xy"]),
              "today_space_on_new_layout": recall(SPACE["today"], LAYOUTS["new"]["xy"])}
# how many of a work's 15 nearest by meaning are the same in both spaces
ov = []
rng = np.random.default_rng(7)
for i in rng.choice(widx, 2000, replace=False):
    tops = []
    for nm in ("today", "new"):
        s = SPACE[nm][i] @ SPACE[nm][widx].T
        s[np.searchsorted(widx, i)] = -9
        tops.append(set(widx[np.argpartition(-s, 15)[:15]].tolist()))
    ov.append(len(tops[0] & tops[1]) / 15)
J["cross"]["same_15nn_meaning_both_spaces"] = round(float(np.mean(ov)), 3)

T, Nw = J["today"], J["new"]
say("\n-- neighbours: share of a work's 15 nearest by meaning that are among its 15 / 50 / 150 nearest dots (2,000 works, seed 7)")
say(f"   today {list(T['recall_15nn_meaning_in_dots'].values())}   new {list(Nw['recall_15nn_meaning_in_dots'].values())}")
say(f"   cross: new space on today's layout {list(J['cross']['new_space_on_today_layout'].values())}; today's space on the new layout "
    f"{list(J['cross']['today_space_on_new_layout'].values())}; same 15 nearest by meaning in both spaces {J['cross']['same_15nn_meaning_both_spaces']:.1%}")
say("\n-- codebook v2 regions on the layout (15 nearest dots, works with a region)")
for k, lab in (("same_region_2d", "same region"), ("same_region_2d_lift", "same region over base rate (lift)"),
               ("median_spread", "median region spread (1 = as spread as the whole map)"), ("useful_mix_2d", "other lens AND same region")):
    say(f"   {lab:55} today {T[k]}   new {Nw[k]}")
say(f"   map's own 14 regions vs codebook top region: NMI today {T['map_regions_vs_codebook']['nmi']} new {Nw['map_regions_vs_codebook']['nmi']}; "
    f"ARI today {T['map_regions_vs_codebook']['ari']} new {Nw['map_regions_vs_codebook']['ari']}; 64 clusters NMI {T['map_regions_vs_codebook']['nmi_64']} / {Nw['map_regions_vs_codebook']['nmi_64']}")
say(f"   map regions: mean share of the largest lens in a region   today {T['map_regions_lens_purity']}   new {Nw['map_regions_lens_purity']}")
say("   per codebook region: n | 2D agreement today -> new | lift today -> new | spread today -> new")
for r in REGS:
    a, b = T["per_region"][r], Nw["per_region"][r]
    say(f"   {r[:28]:28} {a['n']:5} | {a['agree_2d']:.2f} -> {b['agree_2d']:.2f} | {a['lift_2d']:5.2f} -> {b['lift_2d']:5.2f} | {a['spread']:.2f} -> {b['spread']:.2f}")
say("\n-- lens mixing in 2D: share of the 15 nearest dots from another lens")
for L in SP.LENSES + ["all"]:
    say(f"   {L:10} today {T['other_lens_2d'][L]:.3f}   new {Nw['other_lens_2d'][L]:.3f}")

# ------------------------------------------------------------------ pictures
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

cmap = plt.get_cmap("tab20").colors
cols = [c for n, c in enumerate(cmap) if n not in (14, 15)]  # tab20 without its gray pair: 18 colours, one per region
COL = {r: cols[n] for n, r in enumerate(REGS)}
BG, INK, MUTED = "#fbfaf7", "#1f1f1d", "#6b6a63"
order = np.random.default_rng(1).permutation(widx)  # no region painted over the others by draw order


def panel(ax, nm, title):
    XY = LAYOUTS[nm]["xy"]
    o = order[REGION[order] == ""]
    ax.scatter(XY[o, 0], XY[o, 1], s=1.2, c="#cfcdc4", linewidths=0)
    o = order[REGION[order] != ""]
    ax.scatter(XY[o, 0], XY[o, 1], s=1.6, c=[COL[r] for r in REGION[o]], linewidths=0, alpha=0.85)
    for r in REGS:  # direct label at the region's median point: identity is not colour alone
        m = work & (REGION == r)
        x, y = np.median(XY[m], 0)
        ax.text(x, y, r, fontsize=6.5, color=INK, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.15", fc=(1, 1, 1, 0.72), ec=COL[r], lw=0.8))
    ax.set_title(title, fontsize=10, color=INK, loc="left")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_facecolor(BG)


fig, axes = plt.subplots(1, 2, figsize=(16, 8.4), dpi=100, facecolor=BG)
panel(axes[0], "today", f"Today: titles (bge-base), centred | 15 nearest by meaning among 15 nearest dots: {T['recall_15nn_meaning_in_dots']['15']:.0%}")
panel(axes[1], "new", f"New: full text (embeddinggemma), centred + CORAL 0.3 | same: {Nw['recall_15nn_meaning_in_dots']['15']:.0%}")
h = [plt.Line2D([], [], marker="o", ls="", color=COL[r], ms=5, label=f"{r} ({base[r]:.0%})") for r in REGS]
h.append(plt.Line2D([], [], marker="o", ls="", color="#cfcdc4", ms=5, label="no region"))
fig.legend(handles=h, loc="lower center", ncol=7, fontsize=7.5, frameon=False, labelcolor=INK)
fig.text(0.01, 0.985, "Codebook v2 top region (Jev classifier, per item) on two UMAP layouts of the same 16,057 works. "
         "Labels sit at each region's median point. Regions are a model's classification.", fontsize=8.5, color=MUTED, va="top")
fig.tight_layout(rect=(0, 0.06, 1, 0.97))
fig.savefig(os.path.join(HERE, "before-after.png"), facecolor=BG)

fig, axes = plt.subplots(6, 6, figsize=(16, 16.5), dpi=100, facecolor=BG)
for n, r in enumerate(REGS):
    for k, nm in enumerate(("today", "new")):
        ax = axes[n // 3, (n % 3) * 2 + k]
        XY = LAYOUTS[nm]["xy"]
        m = work & (REGION == r)
        ax.scatter(XY[widx, 0], XY[widx, 1], s=0.3, c="#dcdad2", linewidths=0)
        ax.scatter(XY[m, 0], XY[m, 1], s=0.9, c=[COL[r]], linewidths=0)
        st = J[nm]["per_region"][r]
        ax.set_title(f"{'today' if nm == 'today' else 'new'}: {r[:24]}\nspread {st['spread']:.2f}, 2D agree {st['agree_2d']:.0%}", fontsize=7, color=INK, loc="left")
        ax.set_xticks([]); ax.set_yticks([]); ax.set_facecolor(BG)
        for s in ax.spines.values():
            s.set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "before-after-regions.png"), facecolor=BG)

json.dump(J, open(os.path.join(HERE, "compare.json"), "w"), indent=1, ensure_ascii=False)
open(os.path.join(HERE, "compare.txt"), "w").write("\n".join(LINES) + "\n")
print("wrote compare.json, compare.txt, before-after.png, before-after-regions.png")
