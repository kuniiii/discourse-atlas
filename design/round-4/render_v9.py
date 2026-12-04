"""Design round 4, boards 29 to 35 (4 Dec 2026): the closest zoom. After State of Neuroscience: one quiet ground (a
grey density fog with hairline contours that fades into the paper, no frame), region borders as dashed hairlines, and
every mark and word set in the board's HTML, placed here by code. One deep-zoom neighbourhood on every board, so the
concepts compare: around "human-agent collaboration", on the border of "Agent products, browsers and sandboxes" and
"Model training, evals, reasoning and trust".

  systemd-run --user --scope -p MemoryMax=4G -p MemorySwapMax=0 nice -n 10 .venv/bin/python -I design/round-4/render_v9.py

Writes img/r12-*.png into the round-2 canvas and data_v9.json here. Every count a board shows is computed here.
Rules found by code, written down so a board can say them:
- short name of a work: a YC company's name; else the name before a colon or dash in the title (three words or
  fewer, not a question word); else the title's longest phrase of two or more words that other works share; else the
  work's rarest shared phrase of two or more words (in 3 to 400 works); else the title's first words (two to four, until 14 characters).
- pull (how central a work is here): how many works in view list it among their 8 nearest works in the full text
  embedding (map.json "nn"). Reach out: the share of a work's own 8 nearest that lie outside the view.
- neighbours (street names): clusters with their median outside the view, nearest first, at least 34 degrees apart.
"""
import collections, json, math, pathlib, re

import numpy as np
from scipy import ndimage
from PIL import Image
import matplotlib.pyplot as plt

HERE = pathlib.Path(__file__).resolve().parent
import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location("render4", HERE / "render.py")
R4 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(R4)
R2 = R4.R2

GROUND = "#E6E1D2"
FOG = (0.70, 0.67, 0.60)        # the grey of the density cloud (alpha carries density)
CONT, INDEX, BORDER = "#D0C7B2", "#BCB099", "#6F6754"
RES, BLD = "#2F5FA8", "#C2571F"  # research and builders: validate_palette.js light, surface #E6E1D2, all checks pass
SIDE = {"research": "research", "talks": "builders", "news": "builders", "yc": "builders", "podcasts": "builders"}
LENS1 = {"research": "Paper", "talks": "Talk", "news": "Hacker News", "yc": "YC company", "podcasts": "Podcast"}
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
FW = json.load(open(HERE / "fontw_v9.json"))  # Schibsted Grotesk advance widths at 100 px, measured in Chrome

works, X, Y, REG, ip, pos = R4.works, R4.X, R4.Y, R4.REG, R4.ip, R4.pos
CLU = np.array([pos[r["id"]]["cluster"] for r in works])
cname = {int(k): v["name"] for k, v in R4.names["clusters"].items()}
cline = {int(k): v["line"] for k, v in R4.names["clusters"].items()}
rname = R4.rname
twin_of = {}
for l in open(R4.C / "items.jsonl"):
    r = json.loads(l)
    if r.get("twin_of"):
        twin_of[r["id"]] = r["twin_of"]
canon = lambda i: twin_of.get(i, i)
NN = {r["id"]: [canon(j) for j in pos[r["id"]]["nn"]] for r in works}
idx = R4.idx


def text_w(s, size, weight=400):
    t = FW[str(weight)]
    return sum(t.get(ch, 60) for ch in s) * size / 100


class View:
    def __init__(self, W, H, cx, cy, ppu):
        self.W, self.H, self.cx, self.cy, self.ppu = W, H, cx, cy, ppu
        self.x0, self.x1 = cx - W / 2 / ppu, cx + W / 2 / ppu
        self.y0, self.y1 = cy - H / 2 / ppu, cy + H / 2 / ppu

    def px(self, x, y):
        return (x - self.x0) * self.ppu, (y - self.y0) * self.ppu

    def inside(self, x, y, m=0.0):
        return (x > self.x0 + m) & (x < self.x1 - m) & (y > self.y0 + m) & (y < self.y1 - m)


W, H = 1344, 756
CX, CY, VW = 0.300, 0.580, 0.100
MAIN = View(W, H, CX, CY, W / VW)
TABLE = View(820, 756, CX, CY, 820 / 0.135)
CONTEXT = View(W, H, CX, CY - 0.02, W / 0.82)


# ---------------------------------------------------------------- the ground
def ground(view, name, sigma_px=40, cell=4, levels=12, borders=True, fog_max=0.40, border_px=150, border_min=15, dots=False):
    m = 0.25
    ex = (view.x0 - (view.x1 - view.x0) * m, view.x1 + (view.x1 - view.x0) * m)
    ey = (view.y0 - (view.y1 - view.y0) * m, view.y1 + (view.y1 - view.y0) * m)
    nx, ny = int((ex[1] - ex[0]) * view.ppu / cell), int((ey[1] - ey[0]) * view.ppu / cell)
    sig = sigma_px / cell
    Hd, _, _ = np.histogram2d(Y, X, bins=[ny, nx], range=[ey, ex])
    D = ndimage.gaussian_filter(Hd, sig)
    gx = np.linspace(ex[0], ex[1], nx); gy = np.linspace(ey[0], ey[1], ny)
    inv = (gx[None, :] > view.x0) & (gx[None, :] < view.x1) & (gy[:, None] > view.y0) & (gy[:, None] < view.y1)
    top = np.quantile(D[inv], 0.995)
    fig = plt.figure(figsize=(view.W / 100, view.H / 100), dpi=R2.DPI)
    fig.patch.set_facecolor(GROUND)
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_facecolor(GROUND)
    ax.set_xlim(view.x0, view.x1); ax.set_ylim(view.y1, view.y0)
    a = np.clip(D / top, 0, 1) ** 0.65 * fog_max
    rgba = np.zeros(D.shape + (4,)); rgba[..., 0], rgba[..., 1], rgba[..., 2] = FOG; rgba[..., 3] = a
    ax.imshow(rgba, extent=(ex[0], ex[1], ey[1], ey[0]), interpolation="bilinear", zorder=0, aspect="auto")
    lv = np.quantile(D[inv & (D > top * 0.02)], np.linspace(0.06, 0.985, levels))
    heavy = set(range(4, levels, 5))
    ax.contour(gx, gy, D, levels=[v for i, v in enumerate(lv) if i not in heavy], colors=[CONT], linewidths=0.45, zorder=1)
    ax.contour(gx, gy, D, levels=[v for i, v in enumerate(lv) if i in heavy], colors=[INDEX], linewidths=0.8, zorder=1)
    borders_drawn = []
    if borders:
        F = []
        cnt = collections.Counter(REG[view.inside(X, Y)].tolist())
        ks = sorted(k for k, n in cnt.items() if n >= border_min)
        for k in ks:
            Hk, _, _ = np.histogram2d(Y[REG == k], X[REG == k], bins=[ny, nx], range=[ey, ex])
            F.append(ndimage.gaussian_filter(Hk, border_px / cell))
        F = np.stack(F); dom = F.argmax(0); tot = F.sum(0)
        for j, k in enumerate(ks):
            mk = ndimage.gaussian_filter(((dom == j) & (tot > tot.max() * 0.03)).astype(float), 1.5)
            if mk[inv].max() >= 0.5 and mk[inv].min() < 0.5:
                ax.contour(gx, gy, mk, levels=[0.5], colors=[BORDER], linewidths=0.9, linestyles=[(0, (5, 4))], alpha=0.7, zorder=2)
                borders_drawn.append(int(k))
        ground.dom = (gx, gy, dom, ks)
    if dots:   # every work as a small two-side dot, drawn into the picture (the context view holds thousands)
        col = [RES if SIDE[r["lens"]] == "research" else BLD for r in works]
        ax.scatter(X, Y, s=1.1, c=col, alpha=0.5, linewidths=0, zorder=3)
    R2.save(fig, name)
    fade(R2.OUT / f"{name}.png", 46)
    return {"levels": levels, "heavy_every": 5, "sigma_px": sigma_px, "borders": borders_drawn}


def fade(path, feather_css):
    """the edge of the map fades into the paper: no frame, no box"""
    im = Image.open(path).convert("RGB")
    w, h = im.size
    f = feather_css * w / W if w > 1500 else feather_css * 2
    xs = np.minimum(np.arange(w), np.arange(w)[::-1]) / f
    ys = np.minimum(np.arange(h), np.arange(h)[::-1]) / f
    a = np.clip(np.minimum(xs[None, :], ys[:, None]), 0, 1)
    a = a * a * (3 - 2 * a)
    g = np.array([int(GROUND[i:i + 2], 16) for i in (1, 3, 5)], float)
    arr = np.asarray(im, float) * a[..., None] + g * (1 - a[..., None])
    out = Image.fromarray(arr.round().astype(np.uint8))
    out.save(path, optimize=True)
    if path.stat().st_size > 1_000_000:
        out.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)


# ---------------------------------------------------------------- works in view
df = collections.Counter(p for r in works for p in set(ip.get(r["id"], [])))
GENERIC = {"pdf", "hacker news", "claude", "prompt", "engineer", "ai agent", "llm", "language model", "generative ai",
           "ai", "agent", "agents", "llm agent", "ai system", "large language model", "artificial intelligence"}


def short_names(r):
    """candidate short names in order of preference (the rule is in the module docstring)"""
    t = (r.get("title") or "").strip()
    t2 = re.sub(r"^(Show|Ask|Launch) HN:\s*", "", t)
    out = []
    if r["lens"] == "yc":
        out.append((t2.lstrip(".").strip(), "company"))
    m = re.match(r"^(.{2,26}?)\s*(:|–|—| - )\s*\S", t2)
    if m:
        head = m.group(1).strip().strip('"“”')
        if len(head.split()) <= 3 and not re.match(r"(?i)(how|why|what|when|where|who|the|a|an|is|are|do|does)\b", head):
            out.append((head, "name"))
    ph = ip.get(r["id"], [])
    tl = t2.lower()
    inT = [p for p in ph if p not in GENERIC and " " in p and p in tl and df.get(p, 0) >= 2]
    out += [(p, "title phrase") for p in sorted(inT, key=lambda p: (df[p], -len(p)))]
    rare = [p for p in ph if p not in GENERIC and " " in p and 3 <= df.get(p, 0) <= 400]
    out += [(p, "rare phrase") for p in sorted(rare, key=lambda p: (df[p], p))]
    w, k = t2.split(), 0
    while k < len(w) and (k < 2 or (k < 4 and len(" ".join(w[:k])) < 14)):
        k += 1
    out.append((" ".join(w[:k]) + ("…" if len(w) > k else ""), "title start"))
    return out


def month(d):
    y, m = d[:4], int(d[5:7]) if len(d) >= 7 else None
    return f"{MON[m - 1]} {y}" if m else y


def signal(r):
    if r.get("cites") is not None and r["lens"] == "research":
        return f"{r['cites']:,} cites"
    if r.get("hn_points"):
        return f"{r['hn_points']:,} points"
    if r.get("views"):
        return f"{r['views']:,} views"
    return None


sel = np.where(MAIN.inside(X, Y))[0]
VIEW_IDS = {works[i]["id"] for i in sel}
indeg_all = collections.Counter(j for r in works for j in NN[r["id"]])
indeg_view = collections.Counter(j for i in sel for j in NN[works[i]["id"]] if j in VIEW_IDS)

W_ = []
for i in sel:
    r = works[i]
    px, py = MAIN.px(X[i], Y[i])
    W_.append(dict(id=r["id"], lens=r["lens"], side=SIDE[r["lens"]], px=round(px, 1), py=round(py, 1),
                   title=r["title"], src=r.get("source_label") or "", lens1=LENS1[r["lens"]],
                   date=month(r["date"]), sig=signal(r), cl=int(CLU[i]), reg=int(REG[i]),
                   pull=indeg_view[r["id"]], pull_all=indeg_all[r["id"]]))
byid = {w["id"]: w for w in W_}
NV = len(W_)
used = set()
for w in sorted(W_, key=lambda w: (-w["pull"], -w["pull_all"], w["id"])):   # a short name is unique in the view
    for nm, kind in short_names(works[idx[w["id"]]]) + [(None, None)]:
        if nm is None:
            nm, kind = short_names(works[idx[w["id"]]])[-1]
        if nm.lower() not in used:
            break
    used.add(nm.lower()); w["sn"], w["sn_kind"] = nm, kind
MAINCL = {k for k, n in collections.Counter(w["cl"] for w in W_).items() if n >= 0.1 * NV}
for w in W_:   # reach out: own 8 nearest that live in other clusters than the view's main ones
    out = [j for j in NN[w["id"]] if j in idx and int(CLU[idx[j]]) not in MAINCL]
    i = idx[w["id"]]
    w["out"] = round(len(out) / max(len(NN[w["id"]]), 1), 3)
    if out:
        ox = np.mean([X[idx[j]] for j in out]) - X[i]; oy = np.mean([Y[idx[j]] for j in out]) - Y[i]
        w["odir"] = round(math.degrees(math.atan2(oy, ox)), 1)
        w["odest"] = collections.Counter(int(CLU[idx[j]]) for j in out).most_common(1)[0][0]
    else:
        w["odir"], w["odest"] = None, None

# ---------------------------------------------------------------- what breaks today (board 29)
P = np.array([[w["px"], w["py"]] for w in W_])
dd = np.sqrt(((P[:, None, :] - P[None, :, :]) ** 2).sum(-1)); np.fill_diagonal(dd, 1e9)
close8 = int((dd.min(1) < 8).sum())
tl = sorted(len(w["title"]) for w in W_)
run13 = sum(text_w(w["title"], 13) for w in W_)
sn_len = sorted(len(w["sn"]) for w in W_)
breaks = {"works_in_view": NV, "within_8px": close8, "title_median_chars": tl[len(tl) // 2], "title_max_chars": tl[-1],
          "titles_over_60": sum(1 for t in tl if t > 60), "titles_end_to_end_px_at_13": int(run13),
          "titles_end_to_end_screens": round(run13 / W, 1), "short_name_median_chars": sn_len[len(sn_len) // 2],
          "short_name_max_chars": sn_len[-1], "short_name_kinds": dict(collections.Counter(w["sn_kind"] for w in W_)),
          "sides": dict(collections.Counter(w["side"] for w in W_)),
          "regions_in_view": [[rname[k], n] for k, n in collections.Counter(w["reg"] for w in W_).most_common()],
          "clusters_in_view": [[cname[k], n] for k, n in collections.Counter(w["cl"] for w in W_).most_common()]}

# ---------------------------------------------------------------- local phrases, where they sit
cin = collections.Counter(p for w in W_ for p in set(ip.get(w["id"], [])))
nin, nall = NV, len(works)
LP = []
for p, a in cin.items():
    if a < 5 or " " not in p or p in GENERIC or p in R2.STOP:
        continue
    b = df[p] - a
    lo = math.log((a + .5) / (nin - a + .5)) - math.log((b + .5) / (nall - nin - b + .5))
    se = math.sqrt(1 / (a + .5) + 1 / (nin - a + .5) + 1 / (b + .5) + 1 / (nall - nin - b + .5))
    mem = [w for w in W_ if p in ip.get(w["id"], [])]
    LP.append(dict(p=p, n=a, z=round(lo / se, 2), px=float(np.median([w["px"] for w in mem])),
                   py=float(np.median([w["py"] for w in mem])), ids=[w["id"] for w in mem]))
LP.sort(key=lambda d: -d["z"])
LP = LP[:14]

# ---------------------------------------------------------------- you are here
regmix = collections.Counter(w["reg"] for w in W_).most_common()
near_c = [w for w in W_ if math.hypot(w["px"] - W / 2, w["py"] - H / 2) < 130]
here_cl = collections.Counter(w["cl"] for w in near_c).most_common(1)[0][0]
here_ph = min(LP[:8], key=lambda d: math.hypot(d["px"] - W / 2, d["py"] - H / 2))
here = {"region": rname[regmix[0][0]], "region_n": regmix[0][1], "border_with": rname[regmix[1][0]], "border_n": regmix[1][1],
        "cluster": cname[here_cl], "phrase": here_ph["p"], "works": NV}

# ---------------------------------------------------------------- neighbours (street names)
cmed = {}
for k in sorted(set(CLU.tolist())):
    m = CLU == k
    cmed[k] = (float(np.median(X[m])), float(np.median(Y[m])), int(m.sum()))
cands = []
for k, (x, y, n) in cmed.items():
    if MAIN.inside(np.array([x]), np.array([y]))[0] or k in MAINCL:
        continue
    d = math.hypot(x - CX, y - CY)
    cands.append((d, k, x, y, n))
cands.sort()
NB = []
for d, k, x, y, n in cands:
    ang = math.degrees(math.atan2(y - CY, x - CX))
    if any(abs((ang - b["ang"] + 180) % 360 - 180) < 34 for b in NB):
        continue
    NB.append(dict(k=k, name=cname[k], n=n, ang=round(ang, 1), views=round(d / VW, 2), x=x, y=y))
    if len(NB) == 7:
        break
CPH = {c["id"]: c.get("phrases", []) for c in R4.M["clusters"] if c["level"] == "cluster"}
for b in NB:
    ph = [p["key"] for p in CPH.get(b["k"], []) if " " in p["key"]]
    b["phrases"] = ph[:4]; b["line"] = cline[b["k"]]
ARROW = ["→", "↘", "↓", "↙", "←", "↖", "↑", "↗"]
for b in NB:
    b["arrow"] = ARROW[int(((b["ang"] % 360) + 22.5) // 45) % 8]
    cx_, cy_ = CONTEXT.px(b["x"], b["y"]); b["ctx_px"], b["ctx_py"] = round(cx_, 1), round(cy_, 1)
    bx, by = MAIN.px(b["x"], b["y"]); b["main_px"], b["main_py"] = round(bx, 1), round(by, 1)

# ---------------------------------------------------------------- the knot and the loupe
Hk, _, _ = np.histogram2d(P[:, 1], P[:, 0], bins=[H // 8, W // 8], range=[[0, H], [0, W]])
Dk = ndimage.gaussian_filter(Hk, 6)
Dk[:16, :] = 0; Dk[-16:, :] = 0; Dk[:, :30] = 0; Dk[:, -30:] = 0
ky, kx = np.unravel_index(np.argmax(Dk), Dk.shape)
LX, LY = (kx + 0.5) * 8, (ky + 0.5) * 8
LR, LMAG, LD = 170, 1.8, 2.2   # lens radius px; the lens shows a map disc LR / LMAG wide; fisheye distortion d
lens = []
for w in W_:
    dx, dy = w["px"] - LX, w["py"] - LY
    r = math.hypot(dx, dy); rm = LR / LMAG
    if r < rm:
        u = r / rm; u2 = (LD + 1) * u / (LD * u + 1) * 0.93
        f = (u2 * LR / r) if r > 0 else 0
        lens.append(dict(id=w["id"], lx=round(LX + dx * f, 1), ly=round(LY + dy * f, 1)))
under_rim = sum(1 for w in W_ if LR / LMAG <= math.hypot(w["px"] - LX, w["py"] - LY) < LR)
loupe = {"x": LX, "y": LY, "r": LR, "mag": LMAG, "d": LD, "works": len(lens), "hidden_under_rim": under_rim, "marks": lens}

# ---------------------------------------------------------------- the slide: core, to read, fringe
order = sorted(W_, key=lambda w: (-w["pull"], -w["pull_all"], w["id"]))
fr = sorted([w for w in W_ if w["out"] >= 0.5 and w["odir"] is not None], key=lambda w: (-w["out"], -w["pull_all"], w["id"]))
fringe = fr[:12]
fids = {w["id"] for w in fringe}
rest = [w for w in order if w["id"] not in fids]
core, toread = rest[:8], rest[8:22]
slide = {"rule": "core: the 8 works the view pulls most (listed among the 8 nearest of most works here); to read: the next 14; "
                 "fringe: works with 4 or more of their own 8 nearest in other clusters than the two that fill the view (12 shown), placed in the direction of those neighbours",
         "core": [w["id"] for w in core], "toread": [w["id"] for w in toread], "fringe": [w["id"] for w in fringe],
         "fringe_all": len(fr), "left_out": NV - len(core) - len(toread) - len(fringe),
         "core_pull": [core[0]["pull"], core[-1]["pull"]], "toread_pull": [toread[0]["pull"], toread[-1]["pull"]],
         "fringe_dest": [[cname[k], n] for k, n in collections.Counter(w["odest"] for w in fringe).most_common()]}

# ---------------------------------------------------------------- render
meta = {}
meta["main"] = ground(MAIN, "r12-deep")
gx_, gy_, dom_, ks_ = ground.dom
ra, rb = [ks_.index(k) for k, _ in regmix[:2]]
border_line = []
for py in range(0, H + 1, 6):   # where the two regions of the view meet, row by row, in view px
    y = MAIN.y0 + py / MAIN.ppu
    row = dom_[int(np.argmin(abs(gy_ - y)))]
    cols = [c for c in range(1, len(row)) if {row[c - 1], row[c]} == {ra, rb}]
    if cols:
        x = (gx_[cols[0]] + gx_[cols[0] - 1]) / 2
        border_line.append([round((x - MAIN.x0) * MAIN.ppu, 1), py])
side_a = rname[regmix[0][0]]   # which region lies left of the border is read from the medians below
meta["table"] = ground(TABLE, "r12-deep-table")
meta["context"] = ground(CONTEXT, "r12-context", sigma_px=22, cell=3, levels=10, border_px=40, border_min=40, dots=True)
for v, nm in ((MAIN, "main"), (TABLE, "table"), (CONTEXT, "context")):
    meta[nm].update(W=v.W, H=v.H, x0=v.x0, x1=v.x1, y0=v.y0, y1=v.y1, ppu=v.ppu)
ctx_rect = [round(c, 1) for c in (*CONTEXT.px(MAIN.x0, MAIN.y0), *CONTEXT.px(MAIN.x1, MAIN.y1))]
tab_rect = [round(c, 1) for c in (*TABLE.px(MAIN.x0, MAIN.y0), *TABLE.px(MAIN.x1, MAIN.y1))]
for w in W_:
    a, b = TABLE.px(*[v for v in (X[idx[w["id"]]], Y[idx[w["id"]]])]); w["tx"], w["ty"] = round(a, 1), round(b, 1)
    a, b = CONTEXT.px(X[idx[w["id"]]], Y[idx[w["id"]]]); w["cx"], w["cy"] = round(a, 1), round(b, 1)
ctx_dots = [[round(a, 1), round(b, 1), SIDE[works[i]["lens"]][0]] for i in np.where(CONTEXT.inside(X, Y))[0]
            for a, b in [CONTEXT.px(X[i], Y[i])]]
tab_dots = [[round(a, 1), round(b, 1), SIDE[works[i]["lens"]][0]] for i in np.where(TABLE.inside(X, Y) & ~MAIN.inside(X, Y))[0]
            for a, b in [TABLE.px(X[i], Y[i])]]
cl_in = {}
for k, n in collections.Counter(w["cl"] for w in W_).most_common():
    mem = [w for w in W_ if w["cl"] == k]
    cl_in[k] = dict(name=cname[k], line=cline[k], n_view=n, n_all=cmed[k][2], px=float(np.median([w["px"] for w in mem])),
                    py=float(np.median([w["py"] for w in mem])))
reg_pts = {}
for k, n in regmix:
    mem = [w for w in W_ if w["reg"] == k]
    reg_pts[rname[k]] = dict(n_view=n, px=float(np.median([w["px"] for w in mem])), py=float(np.median([w["py"] for w in mem])))

data = {"made": "design/round-4/render_v9.py on corpus/ of 3 Dec 2026 (full-text map), 4 Dec 2026",
        "view": {"cx": CX, "cy": CY, "width_map_units": VW, "W": W, "H": H}, "meta": meta, "breaks": breaks, "here": here,
        "phrases": LP, "neighbours": NB, "clusters_in_view": {str(k): v for k, v in cl_in.items()}, "regions_in_view": reg_pts,
        "loupe": loupe, "border_line": border_line, "slide": slide, "ctx_rect": ctx_rect, "tab_rect": tab_rect, "ctx_dots": ctx_dots, "tab_dots": tab_dots,
        "works": W_}
json.dump(data, open(HERE / "data_v9.json", "w"), indent=0, ensure_ascii=False)
print(json.dumps({k: data[k] for k in ("breaks", "here")}, indent=1, ensure_ascii=False))
print("neighbours", [(b["name"][:30], b["arrow"], b["views"], b["n"]) for b in NB])
print("phrases", [(d["p"], d["n"], d["z"]) for d in LP])
print("loupe", {k: v for k, v in loupe.items() if k != "marks"})
print("slide", {k: v for k, v in slide.items() if k not in ("core", "toread", "fringe")})
print("core", [byid[i]["sn"] for i in slide["core"]])
print("fringe", [(byid[i]["sn"], cname[byid[i]["odest"]][:25]) for i in slide["fringe"]])
print("meta", meta["main"], len(ctx_dots), len(tab_dots))
