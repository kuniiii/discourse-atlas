"""Design round 4, boards 36 to 41 of the round-2 canvas (4 Dec 2026): one focus, not four. Peter on atlas-v3: the box,
the open region, the found phrase and the pinned dot all show at once and nothing says which one the panel is about.

This file computes every number the boards show, from atlas-v3/data.json (the data the live page draws), with the
page's own rules: a work is a venue paper and its arXiv preprint once (one dot); a work is in a set when it or the
preprint on it is; a work is in a time window when either of the pair appeared in it; research = venue papers and
arXiv preprints, industry = talks, Hacker News, YC companies, podcasts. Distinct phrases: the page's log odds with an
informative prior (prior 0.1, z >= 1.96, at least 3 works), one per word stem.

The story every direction board walks: (1) the whole map, (2) click the region "Design, creativity and generative
images", (3) pick "designers" in the find bar, (4) draw a box over part of it, (5) go back, (6) a time lens.
The box is the 0.10 x 0.10 square (the page's starting box size) that holds the most "designers" works in the region.

  .venv/bin/python -I design/round-4/render_v10.py            # writes data_v10.json
  then the base map images come from the live atlas-v3 canvas: see capture_v10.js (run by make_boards_v10.py --capture)
"""
import base64, json, math, pathlib
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
D = json.load(open(ROOT / "atlas-v3" / "data.json"))
I = D["items"]
N = len(I["id"])
X = np.array(I["x"]) / 1e4
Y = np.array(I["y"]) / 1e4
C = np.array(I["c"])
L = np.array(I["l"])
MO = np.array(I["mo"])
SG = np.nan_to_num(np.array([x if x is not None else np.nan for x in I["sg"]], dtype=float), nan=-1.0)
REGOF = np.array([c["region"] for c in D["clusters"]])
REG = REGOF[C]
TW = np.zeros(N, bool)
TWON = np.full(N, -1)
for t, v in D["twins"]:
    TW[t] = True
    TWON[v] = t
WORK = ~TW                                    # one dot per work
MP = MO.copy()
for t, v in D["twins"]:
    MP[v] = min(MO[v], MO[t])
SIDE = np.where(L == 1, 0, 1)                 # 0 research, 1 industry
MONTHS = D["meta"]["months"]
NM = len(MONTHS)
off = np.frombuffer(base64.b64decode(D["ph"]["off"]), dtype=np.uint32)
flat = np.frombuffer(base64.b64decode(D["ph"]["flat"]), dtype=np.uint16)
VOC = D["vocab"]
V = len(VOC)


def phrases_of(i):
    return set(int(t) for t in flat[off[i]:off[i + 1]])


PH = [phrases_of(i) for i in range(N)]
for t, v in D["twins"]:                       # a paper with a preprint carries both items' phrases, once
    PH[v] = PH[v] | PH[t]


def lit(mask):
    """a work is in the set when it, or the preprint sitting on it, is"""
    m = mask.copy()
    on = TWON >= 0
    m[on] = m[on] | mask[TWON[on]]
    return m & WORK


def in_window(w):
    a = (MO >= w[0]) & (MO <= w[1])
    on = TWON >= 0
    b = a.copy()
    b[on] = a[on] | a[TWON[on]]
    return b


ALLW = (0, NM - 1)
LAST6 = (NM - 6, NM - 1)
DES_T = next(k for k, v in enumerate(VOC) if v[0] == "designer")
REGION = 0
region_m = lit(REG == REGION)
phrase_m = lit(np.array([DES_T in PH[i] for i in range(N)]))


def box_m(B):
    return WORK & (X >= B[0]) & (X <= B[2]) & (Y >= B[1]) & (Y <= B[3])


# the box: the 0.10 square in the region's frame that holds the most "designers" works of the region
best = None
both = phrase_m & region_m
for cx in np.arange(0.40, 0.90, 0.005):
    for cy in np.arange(0.40, 0.95, 0.005):
        B = (cx - 0.05, cy - 0.05, cx + 0.05, cy + 0.05)
        n = int((both & box_m(B)).sum())
        if best is None or n > best[0]:
            best = (n, B)
BOX = tuple(round(float(x), 4) for x in best[1])
box_mask = box_m(BOX)

# distinct phrases (the page's distinctPhrases): log odds with an informative prior against the whole map
DF = np.zeros(V)
for v in np.where(WORK)[0]:
    for t in PH[v]:
        DF[t] += 1


def stems(key):
    import re
    return {w[:5] for w in re.split(r"[\s\-/]+", key.lower()) if w}


def distinct(mask, k=6, prior=0.1, z0=1.96, min_in=3, skip=()):
    yi = np.zeros(V)
    for v in np.where(mask)[0]:
        for t in PH[v]:
            yi[t] += 1
    dfs, ni = DF.sum(), yi.sum()
    a0, nj = prior * dfs, dfs - ni
    out = []
    for t in range(V):
        c = yi[t]
        if c < min_in or t in skip:
            continue
        a, cj = prior * DF[t], DF[t] - c
        d = math.log((c + a) / (ni + a0 - c - a)) - math.log((cj + a) / (nj + a0 - cj - a))
        z = d / math.sqrt(1 / (c + a) + 1 / (cj + a))
        if z >= z0:
            out.append((z, t, int(c)))
    out.sort(key=lambda p: (-p[0], p[1]))
    res, used = [], set()
    for z, t, c in out:
        s = stems(VOC[t][0])
        if s <= used:
            continue
        res.append({"t": t, "label": VOC[t][1] or VOC[t][0], "n": c})
        used |= s
        if len(res) == k:
            break
    return res


# signal rank within the item's own lens (a talk against talks, a paper against papers): a percentile
PCT = np.full(N, -1.0)                        # no signal: never listed first
for l in range(5):
    idx = np.where((L == l) & WORK & (SG > 0))[0]
    if len(idx):
        order = SG[idx].argsort().argsort()
        PCT[idx] = order / max(1, len(idx) - 1)
LENS1 = ["Talk", "Paper", "Hacker News", "YC company", "Podcast"]


def mon(d):
    y, m = d.split("-")[:2]
    return "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[int(m) - 1] + " " + y


def top_works(mask, k=3):
    idx = np.where(mask)[0]
    idx = idx[np.argsort(-PCT[idx], kind="stable")]
    out, seen = [], set()
    for i in idx:
        t = I["t"][i] or (I["t"][TWON[i]] if TWON[i] >= 0 else "")
        if not t or t.lower() in seen:
            continue
        seen.add(t.lower())
        src = D["sources"][I["s"][i]]
        out.append({"title": t, "kind": LENS1[L[i]], "src": src, "date": mon(I["d"][i]), "side": int(SIDE[i])})
        if len(out) == k:
            break
    return out


def stats(mask, w=ALLW, skip=()):
    m = mask & in_window(w)
    n = int(m.sum())
    r = int((m & (SIDE == 0)).sum())
    allw = WORK & in_window(w)
    tot = int(allw.sum())
    rt = int((allw & (SIDE == 0)).sum())
    months = [int((m & (MP == k)).sum()) for k in range(NM)]   # a pair counts at the earlier of its two months
    return {"n": n, "research": r, "industry": n - r, "rshare": round(r / n, 4) if n else 0,
            "map_n": tot, "map_rshare": round(rt / tot, 4) if tot else 0, "months": months,
            "phrases": distinct(m, skip=skip), "works": top_works(m)}


S = {
    "map": stats(WORK),
    "region": stats(region_m, skip={DES_T}),
    "phrase": stats(phrase_m, skip={DES_T}),
    "both": stats(region_m & phrase_m, skip={DES_T}),
    "box": stats(box_mask),
    "box_phrase": stats(box_mask & phrase_m, skip={DES_T}),
    "box_region": stats(box_mask & region_m),
    "box_both": stats(box_mask & region_m & phrase_m, skip={DES_T}),
    "phrase_out_region": stats(phrase_m & ~region_m, skip={DES_T}),
    "region_w6": stats(region_m, LAST6, skip={DES_T}),
    "phrase_w6": stats(phrase_m, LAST6, skip={DES_T}),
    "both_w6": stats(region_m & phrase_m, LAST6, skip={DES_T}),
    "map_w6": stats(WORK, LAST6),
}

# where the phrase's works lie, by region (for "designers" outside the region)
by_region = {}
for r in range(len(D["regions"])):
    n = int((phrase_m & (REG == r)).sum())
    if n:
        by_region[D["regions"][r]["name"]] = n
by_region = dict(sorted(by_region.items(), key=lambda kv: -kv[1]))

# the region's frame for the camera (the page's zoomToPlace: 3rd to 97th percentiles of its works)
rx, ry = np.sort(X[region_m]), np.sort(Y[region_m])
q = lambda a, f: float(a[int(f * (len(a) - 1))])
RFRAME = [q(rx, 0.03), q(ry, 0.03), q(rx, 0.97), q(ry, 0.97)]

# dots, for the overlays: every work's position, side, month and membership bits
dots = []
W6 = in_window(LAST6)
for i in np.where(WORK)[0]:
    bits = (1 if region_m[i] else 0) | (2 if phrase_m[i] else 0) | (4 if box_mask[i] else 0)
    w6 = 1 if W6[i] else 0
    dots.append([round(float(X[i]), 5), round(float(Y[i]), 5), int(SIDE[i]), bits, w6])

reg = D["regions"][REGION]
out = {
    "made": "design/round-4/render_v10.py from atlas-v3/data.json (" + D["meta"]["made"] + ")",
    "months": MONTHS, "last6": [MONTHS[LAST6[0]], MONTHS[LAST6[1]]],
    "region": {"id": REGION, "name": reg["name"], "code": reg["code"], "rings": reg["rings"], "frame": RFRAME},
    "phrase": {"t": DES_T, "label": VOC[DES_T][1]},
    "box": BOX, "box_best_n": best[0],
    "stats": S, "phrase_by_region": by_region,
    "dots": dots,
    "regions": [{"name": r["name"], "rings": r["rings"]} for r in D["regions"]],
}
json.dump(out, open(HERE / "data_v10.json", "w"))
for k, v in S.items():
    print(f"{k:18s} n={v['n']:6d} research={v['research']:5d} rshare={v['rshare']:.3f}  ph={[p['label'] for p in v['phrases']][:4]}")
print("box", BOX, "region frame", [round(x, 4) for x in RFRAME])
print("phrase by region", list(by_region.items())[:5])
