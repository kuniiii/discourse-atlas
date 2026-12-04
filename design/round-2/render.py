"""Render every map and chart PNG for the round 2 boards from the real data (design/round-2/lib.py).

Usage: .venv/bin/python design/round-2/render.py [name ...]   (no names: all)
Writes design/round-2/canvas/project/img/*.png at 2x, each under 1.5 MB (quantised when larger).
Every count that a picture shows is computed here from corpus/ and the codebook build; the boards' own numbers are in
numbers.json (build_numbers.py).
"""
import collections, io, math, pathlib, sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import patheffects as pe
from matplotlib.colors import to_rgb
from scipy import ndimage
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import lib  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "canvas" / "project" / "img"
OUT.mkdir(parents=True, exist_ok=True)
DPI = 200            # figure inches are css px / 100, so 200 dpi gives 2x
PAD = 0.025
REC = (17, 22)       # Jun 2026 .. Nov 2026, the last 6 months
BASE = (5, 16)       # Jun 2025 .. May 2026, the 12 months before (the atlas's Change rule)

RENDERERS = {}


def renders(fn):
    RENDERERS[fn.__name__] = fn
    return fn


# ------------------------------------------------------------------ helpers
def new_map(wpx, hpx, bg, pad=PAD):
    fig = plt.figure(figsize=(wpx / 100, hpx / 100), dpi=DPI)
    fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-pad, 1 + pad)
    ax.set_ylim(1 + pad, -pad)      # y grows downward, as on the atlas canvas
    ax.axis("off")
    ax.set_facecolor(bg)
    return fig, ax


def save(fig, name, bg=None):
    p = OUT / f"{name}.png"
    buf = io.BytesIO()
    fig.savefig(buf, dpi=DPI, facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    im = Image.open(buf).convert("RGB")
    im.save(p, optimize=True)
    if p.stat().st_size > 1_400_000:
        im.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(p, optimize=True)
    print(f"{p.name}: {im.size[0]}x{im.size[1]}, {p.stat().st_size / 1e6:.2f} MB")
    return p


def field(D, w, gx, gy, sigma, pad=PAD):
    """weighted 2D histogram of the dots on a gx x gy grid over the padded unit square, blurred; [iy, ix]"""
    H, _, _ = np.histogram2d(D["Y"], D["X"], bins=[gy, gx], range=[[-pad, 1 + pad], [-pad, 1 + pad]], weights=w)
    return ndimage.gaussian_filter(H, sigma)


def mix(c, bg, t):
    a = np.array(to_rgb(c)); b = np.array(to_rgb(bg))
    return tuple(a * (1 - t) + b * t)


def darken(c, t):
    return tuple(np.array(to_rgb(c)) * (1 - t))


def place_texts(fig, ax, cands, margin=4, avoid=None, clamp=True, alts=None):
    """cands: dicts with x, y, s, kw (text kwargs), optional alts [(dx, dy) in css px]. Greedy in the given order:
    each position is tried in turn (pulled inside the figure first); a label that fits nowhere is left out.
    Returns the placed ones and their boxes (display px)."""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    fw, fh = fig.bbox.width, fig.bbox.height
    inv = ax.transData.inverted()
    sc = fig.dpi / 100
    placed, boxes = [], list(avoid or [])
    for c in cands:
        t = ax.text(c["x"], c["y"], c["s"], **c["kw"])
        ok = False
        for ox, oy in c.get("alts") or alts or [(0, 0)]:
            px, py = ax.transData.transform((c["x"], c["y"]))
            px += ox * sc; py -= oy * sc
            t.set_position(inv.transform((px, py)))
            bb = t.get_window_extent(renderer=r)
            if clamp:
                dx = max(0, 6 - bb.x0) - max(0, bb.x1 - (fw - 6))
                dy = max(0, 6 - bb.y0) - max(0, bb.y1 - (fh - 6))
                if dx or dy:
                    t.set_position(inv.transform((px + dx, py + dy)))
                    bb = t.get_window_extent(renderer=r)
            x0, y0, x1, y1 = bb.x0 - margin, bb.y0 - margin, bb.x1 + margin, bb.y1 + margin
            if x0 < 1 or y0 < 1 or x1 > fw - 1 or y1 > fh - 1 or any(
                    not (x1 < b[0] or x0 > b[2] or y1 < b[1] or y0 > b[3]) for b in boxes):
                continue
            ok = True
            break
        if not ok:
            t.remove()
            continue
        boxes.append((x0, y0, x1, y1))
        nx, ny = t.get_position()
        placed.append(dict(c, x=nx, y=ny))
    return placed, boxes


ALTS = [(0, 0), (0, 22), (0, -22), (40, 0), (-40, 0), (0, 44), (0, -44), (60, 22), (-60, -22)]
ALTS_S = [(0, 0), (0, 12), (0, -12), (24, 0), (-24, 0), (0, 24), (0, -24)]


def wrap2(s, n=22):
    """split a long name into two lines at the space nearest the middle"""
    if len(s) <= n or " " not in s:
        return s
    mid = len(s) / 2
    sp = min((i for i, ch in enumerate(s) if ch == " "), key=lambda i: abs(i - mid))
    return s[:sp] + "\n" + s[sp + 1:]


STOP = {"artificial intelligence", "language model", "generative ai", "machine learning", "hacker news",
        "large language model", "natural language", "deep learning", "ai system", "ai tool", "ai model",
        "ai technology", "user study", "user studies"}


def usable(keep, p):
    return keep[p]["words"] >= 2 and keep[p]["type"] != "org" and p not in STOP


def phrase_months(D, per, key):
    return np.array([k for k in range(D["N"]) if key in per[k]], int)


def multiword_change(D, keep, per, min_n=25):
    """per kept phrase of 2+ words: pooled weight in the last 6 months and the 12 before, ratio of shares."""
    W, M = D["W"], D["M"]
    rec = (M >= REC[0]) & (M <= REC[1])
    base = (M >= BASE[0]) & (M <= BASE[1])
    wr, wb = W[rec].sum(), W[base].sum()
    a = collections.Counter(); b = collections.Counter(); n = collections.Counter()
    for k in range(D["N"]):
        for p in per[k]:
            n[p] += 1
            if rec[k]:
                a[p] += W[k]
            elif base[k]:
                b[p] += W[k]
    out = {}
    for p in n:
        if not usable(keep, p) or a[p] + b[p] < min_n:
            continue
        out[p] = dict(rec=a[p], base=b[p], ratio=((a[p] + 0.5) / wr) / ((b[p] + 0.5) / wb), n=n[p])
    return out, wr, wb


def centroid(D, idx):
    return float(np.median(D["X"][idx])), float(np.median(D["Y"][idx]))


_RP = {}


def region_phrases(D, keep, per, r, k=8, min_works=6):
    key = (r, k, min_works)
    if key not in _RP:
        _RP[key] = _region_phrases(D, keep, per, r, k, min_works)
    return _RP[key]


def _region_phrases(D, keep, per, r, k=8, min_works=6):
    """multi-word phrases that set region r apart: works with r on top against the rest, weighted log-odds with an
    informative Dirichlet prior (Monroe et al. 2008), z >= 1.96, in at least min_works works."""
    top = D["top"] == r
    ca = collections.Counter(); cb = collections.Counter()
    for kk in range(D["N"]):
        for p in per[kk]:
            if not usable(keep, p):
                continue
            (ca if top[kk] else cb)[p] += 1
    na, nb = sum(ca.values()), sum(cb.values())
    allc = ca + cb
    a0 = 0.1 * sum(allc.values())
    rows = []
    for p, y in ca.items():
        if y < min_works:
            continue
        ap = 0.1 * allc[p]
        d = math.log((y + ap) / (na + a0 - y - ap)) - math.log((cb[p] + ap) / (nb + a0 - cb[p] - ap))
        z = d / math.sqrt(1 / (y + ap) + 1 / (cb[p] + ap))
        if z >= 1.96:
            rows.append((z, p, y))
    rows.sort(reverse=True)
    return [(p, y, z) for z, p, y in rows[:k]]


INK = "#1f1d1a"


# ------------------------------------------------------------------ 01 The Plate
@renders
def plate(name="01-plate", wpx=1360, hpx=760, regions_hi=None, labels=True, bg="#f3efe6"):
    D = lib.load(); keep, per = lib.phrases()
    K = D["K"]
    gx, gy = 340, 190
    F = np.stack([field(D, D["R"][:, r] * D["W"], gx, gy, 3.2) for r in range(K)])
    tot = F.sum(0)
    dom = F.argmax(0)
    dens = tot / tot.max()
    Wt = F ** 2.5
    Wt = Wt / np.maximum(Wt.sum(0), 1e-12)
    cols = np.array([mix(D["regions"][r]["colour"], bg, 0.5) for r in range(K)])      # (K, 3)
    img = np.zeros((gy, gx, 4))
    img[..., :3] = np.einsum("kyx,kc->yxc", Wt, cols)
    a = np.clip((dens / 0.08) ** 0.55, 0, 1) * 0.9
    if regions_hi is not None:
        share = F[regions_hi].sum(0) / np.maximum(tot, 1e-12)
        a = a * (0.18 + 0.82 * np.clip((share - 0.25) / 0.4, 0, 1))
    img[..., 3] = a
    fig, ax = new_map(wpx, hpx, bg)
    ax.imshow(img, extent=(-PAD, 1 + PAD, 1 + PAD, -PAD), interpolation="bilinear", aspect="auto", zorder=1)
    alpha = 0.32
    if regions_hi is not None:
        inr = np.isin(D["top"], regions_hi)
        ax.scatter(D["X"][~inr], D["Y"][~inr], s=0.10, c=mix(INK, bg, 0.6), alpha=0.25, linewidths=0, zorder=3)
        ax.scatter(D["X"][inr], D["Y"][inr], s=0.22, c=INK, alpha=0.55, linewidths=0, zorder=3)
    else:
        ax.scatter(D["X"], D["Y"], s=0.14, c=INK, alpha=alpha, linewidths=0, zorder=3)
    if labels:
        cands = []
        order = sorted(range(K), key=lambda r: -D["regions"][r]["n_top"])
        for r in order:
            rg = D["regions"][r]
            if regions_hi is not None and r not in regions_hi:
                continue
            lx, ly = rg["label"]
            fs = 8.2 + 3.2 * math.sqrt(rg["n_top"] / 1726)
            cands.append(dict(x=lx, y=ly, s=wrap2(rg["name"].upper(), 24), kw=dict(
                fontsize=fs, family="Noto Serif", color=darken(rg["colour"], 0.6), ha="center", va="center",
                fontweight="bold", zorder=6, linespacing=1.05,
                path_effects=[pe.withStroke(linewidth=2.6, foreground=bg)])))
        placed, boxes = place_texts(fig, ax, cands, margin=6, alts=ALTS)
        # place names: two multi-word phrases per region, set in italic near their works
        pc = []
        seen = set()
        for r in order:
            if regions_hi is not None and r not in regions_hi:
                continue
            for p, y, z in region_phrases(D, keep, per, r, k=4):
                if p in seen:
                    continue
                seen.add(p)
                idx = np.array([kk for kk in range(D["N"]) if p in per[kk] and D["top"][kk] == r])
                cx, cy = centroid(D, idx)
                pc.append(dict(x=cx, y=cy, s=lib.disp(keep, p), kw=dict(
                    fontsize=7.4, family="Noto Serif", style="italic", color=mix(INK, bg, 0.12), ha="center",
                    va="center", zorder=6, path_effects=[pe.withStroke(linewidth=2.2, foreground=bg)])))
        place_texts(fig, ax, pc, margin=4, avoid=boxes, alts=ALTS_S)
    return save(fig, name)



# ------------------------------------------------------------------ shared series
def quarter_of(m):
    return m // 3          # 0 = 2025 Q1 ... 7 = 2026 Q4 (Oct and Nov only)


QLAB = ["2025 Q1", "2025 Q2", "2025 Q3", "2025 Q4", "2026 Q1", "2026 Q2", "2026 Q3", "2026 Q4"]


def region_quarter_share(D, r):
    """per stream, per quarter: soft share of the stream's works in region r (sum of p over works), and n"""
    Q = quarter_of(D["M"])
    sh = np.full((6, 8), np.nan); n = np.zeros((6, 8), int)
    for s in range(6):
        for q in range(8):
            m = (D["ST"] == s) & (Q == q)
            n[s, q] = m.sum()
            if n[s, q]:
                sh[s, q] = D["R"][m, r].sum() / n[s, q]
    return sh, n


STREAM_COL = ["#c0612b", "#2f6f8f", "#6d8fb0", "#d29b2a", "#7a5aa6", "#4d8a5b"]   # talks, venue, arxiv, HN, YC, podcasts
STREAM_COL_DARK = ["#f08a4b", "#5fb0d6", "#9fb8d4", "#f2c14e", "#b494e0", "#7fc490"]


def style_axes(ax, ink="#333", grid="#e4e0d8", font="Noto Sans", fs=8):
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color(grid)
    ax.tick_params(colors=ink, labelsize=fs, length=0, pad=4)
    for lab in ax.get_xticklabels() + ax.get_yticklabels():
        lab.set_family(font)
    ax.grid(axis="y", color=grid, linewidth=0.6)
    ax.set_axisbelow(True)


def region_lines(name, r, wpx, hpx, bg, font, ink):
    D = lib.load()
    sh, n = region_quarter_share(D, r)
    fig = plt.figure(figsize=(wpx / 100, hpx / 100), dpi=DPI)
    fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0.075, 0.13, 0.9, 0.8]); ax.set_facecolor(bg)
    x = np.arange(8)
    ends = []
    for s in range(6):
        col = STREAM_COL[s]
        ok = ~np.isnan(sh[s])
        if s in (2, 3):     # even streams: a line
            ax.plot(x[ok], sh[s][ok] * 100, color=col, linewidth=1.6, zorder=2)
        for q in x[ok]:
            thin = n[s, q] < 20
            ax.scatter([q], [sh[s, q] * 100], s=18, zorder=3, facecolor=bg if thin else col, edgecolor=col,
                       linewidth=1.1, alpha=0.6 if thin else 1)
        last = x[ok][-1]
        ends.append([sh[s, last] * 100, lib.STREAM_LABEL[s], col, last])
    ends.sort()
    gap = (np.nanmax(sh) * 100) * 0.075
    for j in range(1, len(ends)):
        ends[j][0] = max(ends[j][0], ends[j - 1][0] + gap)
    for y, lab, col, last in ends:
        ax.text(8.0, y, lab, fontsize=7.2, family=font, color=darken(col, 0.3), va="center")
    ax.set_xticks(x, QLAB)
    ax.set_xlim(-0.3, 9.6)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:.0f}%"))
    style_axes(ax, ink=ink, font=font)
    return save(fig, name)


@renders
def plate_region():
    D = lib.load()
    plate(name="01-plate-region-map", wpx=820, hpx=470, regions_hi=[2], labels=True)
    region_lines("01-plate-region-lines", 2, 560, 250, "#f3efe6", "Noto Serif", "#3b3833")


# ------------------------------------------------------------------ 02 Weather
WARM, COOL, MID = "#a8431a", "#2c6390", "#ece9e2"


def change_cmap():
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list("chg", [darken(COOL, 0.1), mix(COOL, MID, 0.45), MID, mix(WARM, MID, 0.45),
                                                       darken(WARM, 0.05)])


@renders
def weather(name="02-weather", wpx=1360, hpx=720, bg="#faf9f6"):
    D = lib.load(); keep, per = lib.phrases()
    W, M = D["W"], D["M"]
    rec = (M >= REC[0]) & (M <= REC[1]); base = (M >= BASE[0]) & (M <= BASE[1])
    gx, gy = 300, 170
    fr = field(D, W * rec, gx, gy, 4.0); fb = field(D, W * base, gx, gy, 4.0)
    wr, wb = W[rec].sum(), W[base].sum()
    tot = field(D, W, gx, gy, 4.0)
    lr = np.log2(((fr + 1e-3) / wr) / ((fb + 1e-3) / wb))
    lr = np.clip(lr / 2, -1, 1)                      # full colour at 4 times
    dens = tot / tot.max()
    rgba = change_cmap()((lr + 1) / 2)
    rgba[..., 3] = np.clip((dens / 0.06) ** 0.6, 0, 1) * 0.95
    fig, ax = new_map(wpx, hpx, bg)
    ax.imshow(rgba, extent=(-PAD, 1 + PAD, 1 + PAD, -PAD), interpolation="bilinear", aspect="auto", zorder=1)
    ax.scatter(D["X"][rec], D["Y"][rec], s=0.25, c="#1d1b18", alpha=0.35, linewidths=0, zorder=2)
    ch, _, _ = multiword_change(D, keep, per)
    rising = sorted([p for p in ch if ch[p]["rec"] >= 15], key=lambda p: -ch[p]["ratio"])[:16]
    falling = sorted([p for p in ch if ch[p]["base"] >= 20], key=lambda p: ch[p]["ratio"])[:9]
    cands = []
    for p, up in [(p, True) for p in rising] + [(p, False) for p in falling]:
        idx = np.array([k for k in range(D["N"]) if p in per[k] and (rec[k] if up else base[k])])
        cx, cy = centroid(D, idx)
        r = ch[p]["ratio"]
        txt = f"    {lib.disp(keep, p)}  {r:.1f}x" if up else f"    {lib.disp(keep, p)}  {r:.2f}x"
        cands.append(dict(x=cx, y=cy, s=txt, p=p, up=up, kw=dict(
            fontsize=8.6 if up else 7.8, family="Noto Sans", fontweight="bold" if up else "normal",
            color=darken(WARM, 0.25) if up else darken(COOL, 0.25), ha="left", va="center", zorder=6,
            path_effects=[pe.withStroke(linewidth=2.6, foreground=bg)])))
    placed, _ = place_texts(fig, ax, cands, margin=5, alts=ALTS_S)
    for c in placed:
        ax.plot([c["x"] + 0.0055], [c["y"]], marker="^" if c["up"] else "v", markersize=4.2,
                color=darken(WARM, 0.2) if c["up"] else darken(COOL, 0.2), zorder=7)
    return save(fig, name)


def monthly_counts(D, mask):
    out = np.zeros((6, 23))
    for s in range(6):
        out[s] = np.bincount(D["M"][mask & (D["ST"] == s)], minlength=23)
    return out


@renders
def weather_phrase(key="coding agent"):
    D = lib.load(); keep, per = lib.phrases()
    if key not in keep:
        key = [k for k in keep if lib.disp(keep, k) == "coding agents"][0]
    has = np.array([key in s for s in per])
    mc = monthly_counts(D, has)
    bg = "#faf9f6"
    fig = plt.figure(figsize=(8.0, 2.6), dpi=DPI); fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0.06, 0.16, 0.92, 0.78]); ax.set_facecolor(bg)
    bottom = np.zeros(23)
    for s in range(6):
        ax.bar(np.arange(23), mc[s], bottom=bottom, color=STREAM_COL[s], width=0.78, label=lib.STREAM_LABEL[s])
        bottom += mc[s]
    ax.axvspan(REC[0] - 0.5, REC[1] + 0.5, color="#e9e4da", zorder=0)
    ax.set_xticks(range(0, 23, 3), [lib.month_label(m) for m in range(0, 23, 3)])
    ax.set_xlim(-0.6, 22.6)
    style_axes(ax, ink="#3a3835")
    leg = ax.legend(loc="upper left", ncol=6, frameon=False, fontsize=7.2, handlelength=1, columnspacing=1.2)
    for t in leg.get_texts():
        t.set_family("Noto Sans"); t.set_color("#3a3835")
    save(fig, "02-weather-phrase-bars")
    # phrases that move with it: monthly share of works, correlation over the 23 months (pooled weight)
    Wm = np.bincount(D["M"], weights=D["W"], minlength=23)
    def series(k):
        h = np.array([k in s for s in per])
        return np.bincount(D["M"][h], weights=D["W"][h], minlength=23) / Wm
    base_s = series(key)
    cnt = collections.Counter(p for s in per for p in s)
    cands = [p for p in cnt if cnt[p] >= 40 and usable(keep, p) and p != key]
    cors = sorted(((np.corrcoef(base_s, series(p))[0, 1], p) for p in cands), reverse=True)[:5]
    fig = plt.figure(figsize=(8.0, 2.4), dpi=DPI); fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0.06, 0.14, 0.74, 0.8]); ax.set_facecolor(bg)
    ax.plot(range(23), base_s / base_s.max(), color=darken(WARM, 0.1), linewidth=2.2, zorder=4)
    greys = ["#4a4640", "#6b665e", "#7a746a", "#5a554e", "#716c64"]
    ys = [(base_s[-1] / base_s.max(), lib.disp(keep, key), darken(WARM, 0.25), "bold")]
    for j, (cr, p) in enumerate(cors):
        sp = series(p)
        ax.plot(range(23), sp / sp.max(), color=greys[j], linewidth=1.0, zorder=3)
        ys.append((sp[-1] / sp.max(), f"{lib.disp(keep, p)}  r = {cr:.2f}", greys[j], "normal"))
    ys.sort()
    yl = []
    for y, t, cl, fw in ys:
        y = max(y, (yl[-1] + 0.1) if yl else -1)
        yl.append(y)
        ax.text(22.5, y, t, fontsize=7.4, family="Noto Sans", color=cl, va="center", fontweight=fw)
    ax.set_xticks(range(0, 23, 3), [lib.month_label(m) for m in range(0, 23, 3)])
    ax.set_yticks([0, 0.5, 1], ["0", "half", "peak"])
    ax.set_xlim(-0.6, 22.6)
    style_axes(ax, ink="#3a3835")
    save(fig, "02-weather-phrase-together")
    return [lib.disp(keep, p) for _, p in cors]


@renders
def weather_phrase_map():
    D = lib.load(); keep, per = lib.phrases()
    key = [k for k in keep if lib.disp(keep, k) == "coding agents"][0]
    has = np.array([key in s for s in per])
    bg = "#faf9f6"
    fig, ax = new_map(470, 270, bg)
    ax.scatter(D["X"], D["Y"], s=0.08, c="#c9c4ba", linewidths=0)
    ax.scatter(D["X"][has], D["Y"][has], s=1.6, c=darken(WARM, 0.1), linewidths=0)
    return save(fig, "02-weather-phrase-map")


# ------------------------------------------------------------------ 03 Contours
@renders
def contours(name="03-contours", wpx=1360, hpx=740, only=None, bg="#ffffff"):
    D = lib.load()
    K = D["K"]
    gx, gy = 320, 180
    den = field(D, D["W"], gx, gy, 4.2)
    dn = den / den.max()
    fig, ax = new_map(wpx, hpx, bg)
    band = D["band"]
    regs = range(K) if only is None else only
    if only is None:
        clr = band == 0
        cols = np.array([mix(D["regions"][r]["colour"], bg, 0.35) for r in range(K)])
        ax.scatter(D["X"][clr], D["Y"][clr], s=0.9, c=cols[D["top"][clr]], linewidths=0, zorder=2)
        mid = (band == 1) | (band == 2)
        ax.scatter(D["X"][mid], D["Y"][mid], s=0.9, c="#b9b5ad", linewidths=0, zorder=2)
        nh = band >= 3
        ax.scatter(D["X"][nh], D["Y"][nh], s=2.2, c="#1b1a18", linewidths=0, zorder=4)
    else:
        a, b = only
        pair = (D["band"] == 1) & np.isin(D["top"], only)
        R = D["R"]
        second = np.argsort(-R, 1)[:, 1]
        pair &= np.isin(second, only)
        ax.scatter(D["X"], D["Y"], s=0.2, c="#d8d5cf", linewidths=0, zorder=1)
        for r in only:
            m = (D["band"] == 0) & (D["top"] == r)
            ax.scatter(D["X"][m], D["Y"][m], s=0.9, c=mix(D["regions"][r]["colour"], bg, 0.3), linewidths=0, zorder=2)
        ax.scatter(D["X"][pair], D["Y"][pair], s=4.5, facecolor="#1b1a18", edgecolor="none", zorder=4)
    xs, ys = np.linspace(-PAD, 1 + PAD, gx), np.linspace(-PAD, 1 + PAD, gy)
    for r in regs:
        num = field(D, D["R"][:, r] * D["W"], gx, gy, 4.2)
        m = np.where(dn > 0.03, num / np.maximum(den, 1e-9), 0)
        col = darken(D["regions"][r]["colour"], 0.25)
        ax.contourf(xs, ys, m, levels=[0.8, 1.01], colors=[mix(D["regions"][r]["colour"], bg, 0.82)], zorder=1)
        ax.contour(xs, ys, m, levels=[0.5], colors=[col], linewidths=0.8, linestyles=[(0, (3, 2))], zorder=5)
        ax.contour(xs, ys, m, levels=[0.8], colors=[col], linewidths=1.5, zorder=5)
    cands = []
    for r in sorted(regs, key=lambda r: -D["regions"][r]["n_top"]):
        rg = D["regions"][r]
        lx, ly = rg["label"]
        cands.append(dict(x=lx, y=ly, s=f"{wrap2(rg['name'], 24)}\n{rg['clear_share'] * 100:.0f}% clear", kw=dict(
            fontsize=8.4, family="Noto Sans", fontweight="bold", color=darken(rg["colour"], 0.55), ha="center",
            va="center", zorder=7, linespacing=1.15, path_effects=[pe.withStroke(linewidth=3, foreground=bg)])))
    place_texts(fig, ax, cands, margin=5, alts=ALTS)
    return save(fig, name)


@renders
def contours_edge():
    contours(name="03-contours-edge", wpx=820, hpx=470, only=[2, 3])


# ------------------------------------------------------------------ 04 Wordmap
@renders
def wordmap(name="04-wordmap", wpx=1360, hpx=800, bg="#fbfaf7"):
    D = lib.load(); keep, per = lib.phrases()
    ch, _, _ = multiword_change(D, keep, per, min_n=10)
    cnt = collections.Counter(p for s in per for p in s)
    fig, ax = new_map(wpx, hpx, bg)
    rc = []
    for r in sorted(range(D["K"]), key=lambda r: -D["regions"][r]["n_top"]):
        rg = D["regions"][r]
        rc.append(dict(x=rg["label"][0], y=rg["label"][1], s=rg["name"].upper(), kw=dict(
            fontsize=6.6, family="Noto Sans", color="#857e72", ha="center", va="center", zorder=1,
            fontweight="bold")))
    rp, rboxes = place_texts(fig, ax, rc, margin=3, alts=ALTS)
    print("region names placed", len(rp))
    phr = sorted([p for p in cnt if cnt[p] >= 25 and usable(keep, p) and keep[p]["type"] != "method"],
                 key=lambda p: -cnt[p])
    nmax = cnt[phr[0]]
    cands = []
    for p in phr:
        idx = np.array([k for k in range(D["N"]) if p in per[k]])
        cx, cy = centroid(D, idx)
        r = ch.get(p, {}).get("ratio", 1.0)
        col = "#8f2f10" if r >= 1.6 else ("#2f5f86" if r <= 0.62 else "#2a2723")
        fs = 6.2 + 11.5 * math.sqrt(cnt[p] / nmax)
        cands.append(dict(x=cx, y=cy, s=lib.disp(keep, p), kw=dict(
            fontsize=fs, family="Noto Serif", color=col, ha="center", va="center", zorder=3,
            style="italic" if r <= 0.62 else "normal", fontweight="bold" if r >= 1.6 else "normal")))
    placed, boxes = place_texts(fig, ax, cands, margin=1.5, avoid=rboxes, alts=ALTS_S)
    print("wordmap placed", len(placed), "of", len(cands))
    return save(fig, name)


# ------------------------------------------------------------------ 05 Flipbook
@renders
def flipbook():
    D = lib.load()
    Q = quarter_of(D["M"])
    bg = "#ffffff"
    from matplotlib.colors import LinearSegmentedColormap
    cm = LinearSegmentedColormap.from_list("ink", ["#ffffff", "#c9d3dc", "#5d7a93", "#1d3347", "#0b1620"])
    gx, gy = 165, 100
    allf = field(D, D["W"], gx, gy, 2.2, pad=0.02)
    # each quarter as a share of its own pooled weight, so the shape shows and not the size of the quarter
    fs = [field(D, D["W"] * (Q == q), gx, gy, 2.2, pad=0.02) / D["W"][Q == q].sum() for q in range(8)]
    vmax = max(f.max() for f in fs)
    for q in range(8):
        fig, ax = new_map(330, 200, bg, pad=0.02)
        ax.imshow(fs[q] / vmax, extent=(-0.02, 1.02, 1.02, -0.02), cmap=cm, vmin=0, vmax=0.8, aspect="auto",
                  interpolation="bilinear", zorder=1)
        ax.contour(np.linspace(-0.02, 1.02, gx), np.linspace(-0.02, 1.02, gy), allf / allf.max(), levels=[0.04],
                   colors=["#9aa3ab"], linewidths=0.5, zorder=2)
        save(fig, f"05-q{q + 1}")


# ------------------------------------------------------------------ 06 Tiles
def hexbin(D, cols, aspect):
    """pointy-top hexagons over the map stretched to the figure's aspect; returns per hex: centre (map units),
    count, membership sums, member indices"""
    w = 1.0 / cols                       # hex width in x units
    size = w / math.sqrt(3)              # circumradius in x units
    X = D["X"]; Y = D["Y"] / aspect      # y in x units
    q = (math.sqrt(3) / 3 * X - Y / 3) / size
    r = (2 / 3 * Y) / size
    # cube rounding
    x, z = q, r; y = -x - z
    rx, ry, rz = np.round(x), np.round(y), np.round(z)
    dx, dy, dz = abs(rx - x), abs(ry - y), abs(rz - z)
    fixx = (dx > dy) & (dx > dz); fixy = ~fixx & (dy > dz)
    rx = np.where(fixx, -ry - rz, rx); ry = np.where(fixy, -rx - rz, ry); rz = -rx - ry
    keyq, keyr = rx.astype(int), rz.astype(int)
    hexes = collections.defaultdict(list)
    for k in range(D["N"]):
        hexes[(keyq[k], keyr[k])].append(k)
    out = []
    for (hq, hr), idx in hexes.items():
        cx = size * math.sqrt(3) * (hq + hr / 2)
        cy = size * 1.5 * hr * aspect
        idx = np.array(idx)
        out.append(dict(q=hq, r=hr, x=cx, y=cy, n=len(idx), idx=idx, mem=D["R"][idx].sum(0)))
    return out, size


@renders
def tiles(name="06-tiles", wpx=1360, hpx=760, rotate=False, cols=34, min_n=10, bg="#f7f7f5"):
    from matplotlib.patches import RegularPolygon
    D = lib.load(); keep, per = lib.phrases()
    if rotate:     # phone: the map turns to portrait (x and y swap), same hexes in a tall frame
        D = dict(D); D["X"], D["Y"] = D["Y"].copy(), D["X"].copy()
    aspect = (hpx * (1 + 2 * PAD)) / (wpx * (1 + 2 * PAD))
    hx, size = hexbin(D, cols, (wpx / hpx))
    fig, ax = new_map(wpx, hpx, bg)
    ax.set_aspect("auto")
    keepers = [h for h in hx if h["n"] >= min_n]
    for h in keepers:
        r = int(h["mem"].argmax()); pur = h["mem"][r] / h["mem"].sum()
        col = mix(D["regions"][r]["colour"], "#ffffff", 0.12 + 0.6 * (1 - np.clip((pur - 0.3) / 0.6, 0, 1)))
        # hex in data coords: x radius = size, y radius scaled
        poly = RegularPolygon((h["x"], h["y"]), 6, radius=size * 0.94, orientation=0, facecolor=col,
                              edgecolor=bg, linewidth=0.8)
        poly.set_transform(matplotlib.transforms.Affine2D().scale(1, wpx / hpx) + ax.transData) if False else None
        verts = [(h["x"] + size * 0.95 * math.sin(math.radians(60 * j)),
                  h["y"] + size * 0.95 * math.cos(math.radians(60 * j)) * (wpx / hpx)) for j in range(6)]
        ax.add_patch(matplotlib.patches.Polygon(verts, closed=True, facecolor=col, edgecolor=bg, linewidth=0.6))
        h["top"] = r; h["pur"] = pur
    # region names at the centre of their tiles
    cands = []
    for r in sorted(range(D["K"]), key=lambda r: -D["regions"][r]["n_top"]):
        hs = [h for h in keepers if h["top"] == r]
        if not hs:
            continue
        # the tile with the most same-region works within two tiles of it (the heart of the region's largest patch)
        rad = (size * math.sqrt(3) * 2.2) ** 2
        def score(h):
            return sum(g["n"] for g in hs if (g["x"] - h["x"]) ** 2 + ((g["y"] - h["y"]) / (wpx / hpx)) ** 2 <= rad)
        best = max(hs, key=score)
        cands.append(dict(x=best["x"], y=best["y"], s=wrap2(D["regions"][r]["name"], 18 if rotate else 22), kw=dict(
            fontsize=8.6 if not rotate else 7.6, family="Ubuntu Sans", fontweight="bold", color="#15140f",
            ha="center", va="center", zorder=6, linespacing=1.1,
            path_effects=[pe.withStroke(linewidth=3.2, foreground="#ffffff")])))
    place_texts(fig, ax, cands, margin=4, alts=ALTS)
    print(name, "tiles", len(keepers))
    return save(fig, name)


@renders
def tiles_phone():
    tiles(name="06-tiles-phone", wpx=358, hpx=640, rotate=True, cols=13, min_n=10)


# ------------------------------------------------------------------ 07 Guidebook
@renders
def guidebook(name="07-guidebook", wpx=1360, hpx=720, bg="#fdfcf9"):
    D = lib.load()
    fig, ax = new_map(wpx, hpx, bg)
    cols = np.array([mix(D["regions"][r]["colour"], bg, 0.5) for r in range(D["K"])])
    ax.scatter(D["X"], D["Y"], s=0.6, c=cols[D["top"]], linewidths=0, zorder=1)
    order = sorted(range(D["K"]), key=lambda r: -D["regions"][r]["n_top"])
    for j, r in enumerate(order):
        lx, ly = D["regions"][r]["label"]
        ax.scatter([lx], [ly], s=150, c="#1d2a33", edgecolors="#ffffff", linewidths=1.4, zorder=5)
        ax.text(lx, ly, str(j + 1), fontsize=8, family="Noto Sans", fontweight="bold", color="#ffffff", ha="center",
                va="center", zorder=6)
    save(fig, name)
    return order


@renders
def guidebook_locator(r=7):
    D = lib.load()
    bg = "#fdfcf9"
    fig, ax = new_map(400, 230, bg)
    m = D["top"] == r
    ax.scatter(D["X"][~m], D["Y"][~m], s=0.1, c="#d6d2ca", linewidths=0)
    ax.scatter(D["X"][m], D["Y"][m], s=0.7, c=darken(D["regions"][r]["colour"], 0.15), linewidths=0)
    return save(fig, "07-guidebook-locator")


# ------------------------------------------------------------------ 08 Field Guide
@renders
def fieldguide():
    D = lib.load(); keep, per = lib.phrases()
    bg = "#fffdf8"
    # fig 1: the whole field, dots by region on top
    fig, ax = new_map(1000, 560, bg)
    cols = np.array([mix(D["regions"][r]["colour"], bg, 0.2) for r in range(D["K"])])
    ax.scatter(D["X"], D["Y"], s=0.55, c=cols[D["top"]], linewidths=0)
    cands = [dict(x=D["regions"][r]["label"][0], y=D["regions"][r]["label"][1], s=wrap2(D["regions"][r]["name"], 22), kw=dict(
        fontsize=8.6, family="Noto Serif", fontweight="bold", color="#1f1d1a", ha="center", va="center", zorder=5,
        linespacing=1.1, path_effects=[pe.withStroke(linewidth=3, foreground=bg)]))
        for r in sorted(range(D["K"]), key=lambda r: -D["regions"][r]["n_top"])]
    place_texts(fig, ax, cands, margin=4, alts=ALTS)
    save(fig, "08-fig-field")
    # fig 2: slope chart of region shares, the 12 months before against the last 6 (pooled)
    W, M, R = D["W"], D["M"], D["R"]
    rec = (M >= REC[0]) & (M <= REC[1]); base = (M >= BASE[0]) & (M <= BASE[1])
    a = (R[base] * W[base, None]).sum(0) / W[base].sum() * 100
    b = (R[rec] * W[rec, None]).sum(0) / W[rec].sum() * 100
    fig = plt.figure(figsize=(10.0, 6.2), dpi=DPI); fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0.0, 0.03, 1, 0.92]); ax.set_facecolor(bg); ax.axis("off")
    ax.set_xlim(-1.35, 2.35)
    ax.set_ylim(min(a.min(), b.min()) - 0.8, max(a.max(), b.max()) + 0.8)
    def spread(vals, gap):
        o = np.argsort(vals); out = vals.copy().astype(float)
        for j in range(1, len(o)):
            if out[o[j]] - out[o[j - 1]] < gap:
                out[o[j]] = out[o[j - 1]] + gap
        return out
    ya, yb = spread(a, 0.66), spread(b, 0.66)
    for r in range(D["K"]):
        ratio = b[r] / a[r]
        col = darken(WARM, 0.05) if ratio >= 1.25 else (darken(COOL, 0.05) if ratio <= 0.8 else "#9a958c")
        lw = 2.0 if col != "#9a958c" else 1.0
        ax.plot([0, 1], [a[r], b[r]], color=col, linewidth=lw)
        ax.scatter([0, 1], [a[r], b[r]], color=col, s=14, zorder=3)
        ax.text(-0.04, ya[r], f"{D['regions'][r]['name']}  {a[r]:.1f}%", ha="right", va="center", fontsize=7.6,
                family="Noto Sans", color="#2b2925" if col == "#9a958c" else darken(col, 0.25))
        ax.text(1.04, yb[r], f"{b[r]:.1f}%  {D['regions'][r]['name']}", ha="left", va="center", fontsize=7.6,
                family="Noto Sans", color="#2b2925" if col == "#9a958c" else darken(col, 0.25))
    ax.text(0, ax.get_ylim()[1], "Jun 2025 to May 2026", ha="center", va="bottom", fontsize=8, family="Noto Sans",
            fontweight="bold", color="#2b2925")
    ax.text(1, ax.get_ylim()[1], "Jun to Nov 2026", ha="center", va="bottom", fontsize=8, family="Noto Sans",
            fontweight="bold", color="#2b2925")
    save(fig, "08-fig-slopes")
    # fig 3: phrases that move together (monthly share of pooled weight, each to its own peak)
    Wm = np.bincount(M, weights=W, minlength=23)
    names = ["coding agents", "pull requests", "agent harness", "claude code", "software factory"]
    keys = {lib.disp(keep, k): k for k in keep}
    fig = plt.figure(figsize=(10.0, 3.2), dpi=DPI); fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0.05, 0.13, 0.78, 0.82]); ax.set_facecolor(bg)
    shades = ["#7a2d10", "#a8431a", "#c9682f", "#5b5650", "#8a847a"]
    endy = []
    for j, nm in enumerate(names):
        k = keys[nm]
        h = np.array([k in s for s in per])
        sr = np.bincount(M[h], weights=W[h], minlength=23) / Wm
        ax.plot(range(23), sr / sr.max(), color=shades[j], linewidth=1.8 if j == 0 else 1.2)
        endy.append((sr[-1] / sr.max(), nm, shades[j], int(h.sum())))
    endy.sort(); yl = []
    for y, nm, cl, n in endy:
        y = max(y, yl[-1] + 0.085) if yl else y
        yl.append(y)
        ax.text(22.4, y, f"{nm} ({n:,} works)", fontsize=7.6, family="Noto Sans", color=cl, va="center")
    ax.set_xticks(range(0, 23, 3), [lib.month_label(m) for m in range(0, 23, 3)])
    ax.set_yticks([0, 0.5, 1], ["0", "half", "peak"])
    ax.set_xlim(-0.5, 22.5)
    style_axes(ax, ink="#3a3835")
    save(fig, "08-fig-together")
    # fig 4: where the map is unsure
    fig, ax = new_map(1000, 560, bg)
    nh = D["band"] >= 3
    ax.scatter(D["X"][~nh], D["Y"][~nh], s=0.5, c="#d3cec4", linewidths=0)
    ax.scatter(D["X"][nh], D["Y"][nh], s=2.6, c="#1f1d1a", linewidths=0)
    save(fig, "08-fig-unsure")


# ------------------------------------------------------------------ 09 Console
@renders
def console(name="09-console", phrase="coding agents", wpx=1000, hpx=600):
    D = lib.load(); keep, per = lib.phrases()
    bg = "#101315"
    key = [k for k in keep if lib.disp(keep, k) == phrase][0]
    has = np.array([key in s for s in per])
    fig, ax = new_map(wpx, hpx, bg)
    cols = np.array([STREAM_COL_DARK[s] for s in range(6)])
    ax.scatter(D["X"][~has], D["Y"][~has], s=0.7, c=[mix(c, bg, 0.72) for c in cols[D["ST"][~has]]], linewidths=0)
    ax.scatter(D["X"][has], D["Y"][has], s=5.0, c=cols[D["ST"][has]], linewidths=0)
    save(fig, name)
    mc = monthly_counts(D, has)
    fig = plt.figure(figsize=(wpx / 100, 1.7), dpi=DPI); fig.patch.set_facecolor(bg)
    ax = fig.add_axes([0.045, 0.2, 0.94, 0.74]); ax.set_facecolor(bg)
    bottom = np.zeros(23)
    for s in range(6):
        ax.bar(np.arange(23), mc[s], bottom=bottom, color=STREAM_COL_DARK[s], width=0.74)
        bottom += mc[s]
    ax.set_xticks(range(0, 23, 3), [lib.month_label(m) for m in range(0, 23, 3)])
    ax.set_xlim(-0.6, 22.6)
    style_axes(ax, ink="#c9cdd1", grid="#2a2f33", font="Ubuntu Sans Mono", fs=7.5)
    save(fig, name + "-bars")


@renders
def console_query():
    console(name="09-console-query", phrase="design systems", wpx=860, hpx=480)



if __name__ == "__main__":
    names = sys.argv[1:] or list(RENDERERS)
    for n in names:
        RENDERERS[n]()
