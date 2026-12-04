"""Design round 4, board 44 of the round-2 canvas (4 Dec 2026, night): what a focus is.

Peter clicked three words on atlas-v3 ("game design", "transparency", "chain of thought") and the page answered with
something other than what he clicked. This board names the things on the map, replays the three clicks with the
page's own rules, and draws three ways to make one model of them, on real dot positions.

Every number is computed here from atlas-v3/data.json with the page's rules (src/page.html):
- a work is a dot that is not a preprint twin; a venue paper carries its preprint's phrases too (model(), WPH);
- a word mark is D.terms[j] = [phrase, x, y, works there, lift, phrase works, all works there, level]; its radius is
  D.term_levels[level][0] (termR); "the works under a word" = the phrase's works within that radius of (x, y), as
  build.py counts them;
- a click on a word calls setWhat with the jig's default rule "narrow" (FDEF.phr): the open place stays and the
  focus is place AND phrase; the outline is ownShape(): a density contour at the level that covers 90% of the
  focus's works (sigma from ownSigma(n)); the tag goes above the contour piece that holds most works (tagAt).

  python3 -I design/round-4/make_board44.py   # writes 44-focus.dc.html and img/r15-*.png into design/round-2/canvas/project/
"""
import array, base64, bisect, collections, html, json, math, pathlib, re, statistics
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "design" / "round-2" / "canvas" / "project"
D = json.load(open(ROOT / "atlas-v3" / "data.json"))
FW = json.load(open(HERE / "fontw_v9.json"))   # Schibsted Grotesk advance widths at 100 px, measured in Chrome
e = html.escape

INK, GROUND, PAPER, MUTED, BODY2, YEL, FOOT = "#1E1E2E", "#E6E1D2", "#FFFFFF", "#6C6F85", "#3B372F", "#F9E2AF", "#5A5446"
MAPBG, GHOST, RED = "#EEEAE0", "#C9C1AE", "#D20F39"
SIDE = ["#7C5CC4", "#D25A14"]                # the page's default palette, iris and ember: research, the rest
SANS, MONO = "'Schibsted Grotesk', system-ui, sans-serif", "'Spline Sans Mono', monospace"


def tw(s, size, weight=400):
    t = FW[str(weight)]
    return sum(t.get(ch, 60) for ch in s) * size / 100


def mw(s, size):
    return len(s) * FW["mono"] * size / 100


def fmt(n):
    return f"{n:,}"


# ================================================================ the data, read the page's way
I = D["items"]
NI = len(I["id"])


def u(s, tc):
    a = array.array(tc)
    a.frombytes(base64.b64decode(s + "=" * (-len(s) % 4)))
    return a


off, flat = u(D["ph"]["off"], "I"), u(D["ph"]["flat"], "H")
assert len(off) == NI + 1
V = D["vocab"]
VK = {v[0]: k for k, v in enumerate(V)}
TW = [False] * NI
TWON = [-1] * NI
for t_, v_ in D["twins"]:
    TW[t_] = True
    TWON[v_] = t_
X = [x / 1e4 for x in I["x"]]
Y = [y / 1e4 for y in I["y"]]
C = I["c"]
CL, REG = D["clusters"], D["regions"]
CODE = {c["code"]: c for c in CL}
WORKS = [v for v in range(NI) if not TW[v]]
assert len(WORKS) == D["meta"]["works"]
regof = lambda v: CL[C[v]]["region"]
side = lambda v: 0 if I["l"][v] == 1 else 1

# phrase -> its works (a work carries its preprint's phrases too)
PW = collections.defaultdict(list)
for v in WORKS:
    s = set(flat[off[v]:off[v + 1]])
    if TWON[v] >= 0:
        s |= set(flat[off[TWON[v]]:off[TWON[v] + 1]])
    for t in s:
        PW[t].append(v)

T = D["terms"]
LEV = D["term_levels"]
termR = lambda q: LEV[q[7]][0]


def under(q):
    """the works under a word: its phrase's works within the word's radius (build.py's count)"""
    r = termR(q)
    return [v for v in PW[q[0]] if (X[v] - q[1]) ** 2 + (Y[v] - q[2]) ** 2 <= r * r]


# check the spot rule against build.py's own count for every mark
bad = [j for j, q in enumerate(T) if len(under(q)) != q[3]]
assert len(bad) <= len(T) * 0.01, len(bad)       # rounding of x, y to 4 decimals may move a work across the edge
assert all(q[5] == len(PW[q[0]]) for q in T)

# ---------------------------------------------------------------- the primitives
n_works = len(WORKS)
n_reg, n_cl = len(REG), len(CL)
cl_per_reg = collections.Counter(c["region"] for c in CL)
n_ph_any = sum(1 for t in PW if PW[t])
n_marks = len(T)
mk_ph = collections.Counter(q[0] for q in T)
n_mk_ph = len(mk_ph)
n_multi = sum(1 for c in mk_ph.values() if c >= 2)
max_places = max(mk_ph.values())
lev_n = [sum(1 for q in T if q[7] == l) for l in range(len(LEV))]
assert lev_n == [L[2] for L in LEV]
spot_n = sorted(q[3] for q in T)
spot_med = statistics.median(spot_n)
spot_small = sum(1 for n in spot_n if n <= 5)
# share of a written phrase's works that sit under one of its words
share_in, share_all, per_ph = 0, 0, []
for t, k in mk_ph.items():
    s = set()
    for q in T:
        if q[0] == t:
            s.update(under(q))
    share_in += len(s)
    share_all += len(PW[t])
    per_ph.append(len(s) / len(PW[t]))
share_pct = round(100 * share_in / share_all)
share_med = round(100 * statistics.median(per_ph))
n_marks_reading = 5
n_currents = len(D["currents"])
assert set(D["marks"]) >= {"middle", "knot", "edge", "bridge", "gap"}


def cname(code):
    return CODE[code]["name"]


def rname(rid):
    return REG[rid]["name"]


def maj_cluster(vs):
    return collections.Counter(CL[C[v]]["code"] for v in vs).most_common(1)[0][0]


def nearest_cluster(x, y):
    v = min(WORKS, key=lambda v: (X[v] - x) ** 2 + (Y[v] - y) ** 2)
    return CL[C[v]]["code"]


def short(t, n=34):
    t = re.sub(r"\s+", " ", t).strip().strip("`'\"“”")
    t = re.split(r"[:?!]\s", t)[0] if len(re.split(r"[:?!]\s", t)[0]) >= 12 else t
    return t if len(t) <= n else t[:n - 1].rstrip(" ,.-") + "…"


# ---------------------------------------------------------------- the three clicks
def case(phrase):
    t = VK[phrase]
    ms = [q for q in T if q[0] == t]
    return t, PW[t], ms


GD_T, GD_W, GD_M = case("game design")
TR_T, TR_W, TR_M = case("transparency")
CT_T, CT_W, CT_M = case("chain of thought")
assert len(GD_M) == 1 and len(CT_M) == 1 and len(TR_M) == 6

# game design: no place open (Peter's tag had no "in"), so the focus is the phrase everywhere
gd_q = GD_M[0]
gd_under = under(gd_q)
gd_reg = collections.Counter(regof(v) for v in GD_W)
gd_cl = collections.Counter(CL[C[v]]["code"] for v in GD_W)
gd_top_code, gd_top_n = gd_cl.most_common(1)[0]
gd_top_vs = [v for v in GD_W if CL[C[v]]["code"] == gd_top_code]
gd_top_c = (sum(X[v] for v in gd_top_vs) / len(gd_top_vs), sum(Y[v] for v in gd_top_vs) / len(gd_top_vs))
gd_top_d = math.hypot(gd_top_c[0] - gd_q[1], gd_top_c[1] - gd_q[2])

# transparency: the place open was the region "Writing, games and research work" (Peter's tag: “in Writing, games and…”);
# the word he clicked is the one inside that region
TR_REGION = [r for r in REG if r["name"].startswith("Writing, games and")][0]["id"]
tr_focus = [v for v in TR_W if regof(v) == TR_REGION]
tr_spots = []
for q in sorted(TR_M, key=lambda q: (-q[3], q[1])):
    vs = under(q)
    code = maj_cluster(vs)
    tr_spots.append(dict(q=q, vs=vs, n=len(vs), code=code, cname=cname(code), region=CODE[code]["region"]))
tr_click = [s for s in tr_spots if s["region"] == TR_REGION]
assert len(tr_click) == 1
tr_click = tr_click[0]
tr_in_spots = len(set(v for s in tr_spots for v in s["vs"]))
tr_reg = collections.Counter(regof(v) for v in TR_W)

# chain of thought: the place open was cluster 12b (Peter's tag: “in 12b LLM behavior…”)
ct_q = CT_M[0]
ct_under = under(ct_q)
ct_focus = [v for v in CT_W if CL[C[v]]["code"] == "12b"]
assert len(ct_focus) == 1
ct_f = ct_focus[0]
ct_d = math.hypot(X[ct_f] - ct_q[1], Y[ct_f] - ct_q[2])
ct_under_cl = collections.Counter(CL[C[v]]["code"] for v in ct_under)
ct_cl = collections.Counter(CL[C[v]]["code"] for v in CT_W)
ct_reg = collections.Counter(regof(v) for v in CT_W)

# Cmd-K rows by plain text match (a sketch of typed results; the live list ranks its own way)
def titles_with(p):
    return sum(1 for v in WORKS if p in I["t"][v].lower().replace("-", " "))


def places_with(p):
    return [r["name"] for r in REG if p in r["name"].lower()] + [c["name"] for c in CL if p in c["name"].lower()]


spot_one_cl = sum(1 for q in T if len(set(CL[C[v]]["code"] for v in under(q))) == 1)
ct_click_cl = nearest_cluster(ct_q[1], ct_q[2])
tr_click_cl = nearest_cluster(tr_click["q"][1], tr_click["q"][2])
NUM = dict(
    works=n_works, regions=n_reg, clusters=n_cl, cl_per_reg=[min(cl_per_reg.values()), max(cl_per_reg.values())],
    phrases_vocab=len(V), phrases_with_works=n_ph_any, marks=n_marks, mark_phrases=n_mk_ph, multi=n_multi,
    max_places=max_places, levels=lev_n, radii=[L[0] for L in LEV], spot_min=spot_n[0], spot_max=spot_n[-1],
    spot_med=spot_med, spot_small=spot_small, share_pct=share_pct, share_med=share_med, currents=n_currents,
    spot_one_cl=spot_one_cl, ct_click_cl=ct_click_cl, tr_click_cl=tr_click_cl,
    gd=dict(works=len(GD_W), under=len(gd_under), lift=gd_q[4], level=gd_q[7], radius=termR(gd_q),
            regions=len(gd_reg), top=(gd_top_code, cname(gd_top_code), gd_top_n), top_d=round(gd_top_d, 4),
            titles=titles_with("game design")),
    tr=dict(works=len(TR_W), spots=[(s["n"], s["code"], s["cname"]) for s in tr_spots], in_spots=tr_in_spots,
            regions=len(tr_reg), focus=len(tr_focus), region=rname(TR_REGION), click=tr_click["n"],
            click_code=tr_click["code"], titles=titles_with("transparency"), places=places_with("transparen")),
    ct=dict(works=len(CT_W), under=len(ct_under), under_cl=dict(ct_under_cl), focus=1, focus_id=I["id"][ct_f],
            focus_title=I["t"][ct_f], d=round(ct_d, 4), radius=termR(ct_q), in12a=ct_cl["12a"], regions=len(ct_reg),
            titles=titles_with("chain of thought"), places=places_with("chain of thought")),
)
assert NUM["tr"]["focus"] == 25 and NUM["gd"]["works"] == 31 and NUM["ct"]["under"] == 9     # the tags in Peter's screenshots

if __name__ == "__main__" and __import__("sys").argv[1:] == ["--numbers"]:
    print(json.dumps(NUM, indent=1, ensure_ascii=False))
    raise SystemExit


# ================================================================ sketches: dots by PIL, words and labels by HTML
SS = 2                                        # supersampling of the PNGs
OG, OLO, OSPAN = 168, -0.1, 1.2               # the page's ownShape grid
OCS = OSPAN / OG
MS = {1: [(3, 0)], 2: [(0, 1)], 3: [(3, 1)], 4: [(1, 2)], 5: [(3, 0), (1, 2)], 6: [(0, 2)], 7: [(3, 2)], 8: [(2, 3)],
      9: [(0, 2)], 10: [(0, 1), (2, 3)], 11: [(1, 2)], 12: [(1, 3)], 13: [(0, 1)], 14: [(0, 3)]}


def own_shape(vs):
    """the page's ownShape(): splat on a 168 grid, blur at ownSigma(n), contour at the level that covers 90% of the works;
    returns the contour segments (map units) and the pieces (box, works) biggest first"""
    n = len(vs)
    g = [[0.0] * OG for _ in range(OG)]
    for v in vs:
        fx, fy = (X[v] - OLO) / OCS - 0.5, (Y[v] - OLO) / OCS - 0.5
        ix, iy = int(math.floor(fx)), int(math.floor(fy))
        ax, ay = fx - ix, fy - iy
        g[iy][ix] += (1 - ax) * (1 - ay); g[iy][ix + 1] += ax * (1 - ay); g[iy + 1][ix] += (1 - ax) * ay; g[iy + 1][ix + 1] += ax * ay
    sig = min(0.05, max(0.025, 0.03 * (max(1, n) / 200) ** -0.2)) / OCS
    rad = int(3 * sig) + 1
    ker = [math.exp(-k * k / (2 * sig * sig)) for k in range(-rad, rad + 1)]
    sk = sum(ker)
    ker = [k / sk for k in ker]
    rows = set(int(math.floor((Y[v] - OLO) / OCS - 0.5)) for v in vs)
    lo_r, hi_r = max(0, min(rows) - rad - 2), min(OG, max(rows) + rad + 3)
    cols = set(int(math.floor((X[v] - OLO) / OCS - 0.5)) for v in vs)
    lo_c, hi_c = max(0, min(cols) - rad - 2), min(OG, max(cols) + rad + 3)
    h = [[0.0] * OG for _ in range(OG)]
    for y in range(lo_r, hi_r):
        gy = g[y]
        for x in range(lo_c, hi_c):
            h[y][x] = sum(ker[k + rad] * gy[x + k] for k in range(-rad, rad + 1) if 0 <= x + k < OG)
    b = [[0.0] * OG for _ in range(OG)]
    for y in range(lo_r, hi_r):
        for x in range(lo_c, hi_c):
            b[y][x] = sum(ker[k + rad] * h[y + k][x] for k in range(-rad, rad + 1) if 0 <= y + k < OG)
    for k in range(OG):
        b[0][k] = b[OG - 1][k] = b[k][0] = b[k][OG - 1] = 0

    def at(v):
        fx, fy = (X[v] - OLO) / OCS - 0.5, (Y[v] - OLO) / OCS - 0.5
        ix, iy = int(math.floor(fx)), int(math.floor(fy))
        ax, ay = fx - ix, fy - iy
        return b[iy][ix] * (1 - ax) * (1 - ay) + b[iy][ix + 1] * ax * (1 - ay) + b[iy + 1][ix] * (1 - ax) * ay + b[iy + 1][ix + 1] * ax * ay
    vals = sorted((at(v) for v in vs), reverse=True)
    lev = max(1e-6, vals[min(n - 1, math.ceil(0.9 * n) - 1)] * 0.995)
    mx = lambda gx: OLO + (gx + 0.5) * OCS
    segs = []
    for y in range(lo_r, hi_r - 1):
        for x in range(lo_c, hi_c - 1):
            v0, v1, v2, v3 = b[y][x], b[y][x + 1], b[y + 1][x + 1], b[y + 1][x]
            c = (v0 > lev) | ((v1 > lev) << 1) | ((v2 > lev) << 2) | ((v3 > lev) << 3)
            if c in (0, 15):
                continue
            ep = lambda E: ((x + (lev - v0) / (v1 - v0), y) if E == 0 else (x + 1, y + (lev - v1) / (v2 - v1)) if E == 1 else
                            (x + (lev - v3) / (v2 - v3), y + 1) if E == 2 else (x, y + (lev - v0) / (v3 - v0)))
            for a_, b_ in MS[c]:
                p, q = ep(a_), ep(b_)
                segs.append(((mx(p[0]), mx(p[1])), (mx(q[0]), mx(q[1]))))
    # pieces: 4-connected cells above the level; a work belongs to the piece of its nearest cell
    lab_ = {}
    pieces = []
    for y in range(lo_r, hi_r):
        for x in range(lo_c, hi_c):
            if b[y][x] > lev and (x, y) not in lab_:
                k = len(pieces)
                st_, cells = [(x, y)], []
                lab_[(x, y)] = k
                while st_:
                    cx_, cy_ = st_.pop()
                    cells.append((cx_, cy_))
                    for nx, ny in ((cx_ + 1, cy_), (cx_ - 1, cy_), (cx_, cy_ + 1), (cx_, cy_ - 1)):
                        if 0 <= nx < OG and 0 <= ny < OG and (nx, ny) not in lab_ and b[ny][nx] > lev:
                            lab_[(nx, ny)] = k
                            st_.append((nx, ny))
                pieces.append(dict(box=[mx(min(c[0] for c in cells) - 0.5), mx(min(c[1] for c in cells) - 0.5),
                                        mx(max(c[0] for c in cells) + 0.5), mx(max(c[1] for c in cells) + 0.5)], n=0))
    for v in vs:
        k = lab_.get((round((X[v] - OLO) / OCS - 0.5), round((Y[v] - OLO) / OCS - 0.5)))
        if k is not None:
            pieces[k]["n"] += 1
    pieces.sort(key=lambda p: -p["n"])
    return segs, pieces


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


class Sketch:
    def __init__(self, name, box, W, H, alt):
        self.name, self.alt, self.W, self.H = name, alt, W, H
        x0, y0, x1, y1 = box
        self.s = min(W / (x1 - x0), H / (y1 - y0))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        self.x0, self.y0 = cx - W / 2 / self.s, cy - H / 2 / self.s
        self.img = Image.new("RGB", (W * SS, H * SS), rgb(MAPBG))
        self.d = ImageDraw.Draw(self.img)
        self.labs, self.boxes = [], []

    def P(self, x, y):
        return (x - self.x0) * self.s, (y - self.y0) * self.s

    def inside(self, x, y, m=0):
        px, py = self.P(x, y)
        return m <= px <= self.W - m and m <= py <= self.H - m

    def circle(self, px, py, r, fill=None, outline=None, width=1.0):
        self.d.ellipse([(px - r) * SS, (py - r) * SS, (px + r) * SS, (py + r) * SS], fill=fill and rgb(fill),
                       outline=outline and rgb(outline), width=max(1, round(width * SS)) if outline else 0)

    def ghost(self, r=1.15):
        for v in WORKS:
            if self.inside(X[v], Y[v], -3):
                self.circle(*self.P(X[v], Y[v]), r, fill=GHOST)

    def dots(self, vs, r=2.7, ring=False):
        for v in vs:
            px, py = self.P(X[v], Y[v])
            self.circle(px, py, r + 0.9, fill=PAPER)
        for v in vs:
            px, py = self.P(X[v], Y[v])
            self.circle(px, py, r, fill=SIDE[side(v)])
            if ring:
                self.circle(px, py, r + 2.6, outline=INK, width=1.1)

    def hollow(self, vs, r=2.9):
        for v in vs:
            self.circle(*self.P(X[v], Y[v]), r, fill=PAPER, outline=INK, width=1.2)

    def ring(self, x, y, rmap=None, rpx=None, dash=False, width=1.5, col=INK):
        px, py = self.P(x, y)
        r = rpx if rpx is not None else rmap * self.s
        if not dash:
            return self.circle(px, py, r, outline=col, width=width)
        k = max(12, int(2 * math.pi * r / 5))
        for i in range(0, k, 2):
            a0, a1 = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k
            self.d.arc([(px - r) * SS, (py - r) * SS, (px + r) * SS, (py + r) * SS], math.degrees(a0), math.degrees(a1),
                       fill=rgb(col), width=round(width * SS))

    def segs(self, segs, width=1.6, col=INK):
        for (a, b) in segs:
            pa, pb = self.P(*a), self.P(*b)
            self.d.line([pa[0] * SS, pa[1] * SS, pb[0] * SS, pb[1] * SS], fill=rgb(col), width=round(width * SS))

    def rings(self, rings, width=1.2, col=INK, dash=False):
        for R in rings:
            pts = [self.P(R[i] / 1e4, R[i + 1] / 1e4) for i in range(0, len(R), 2)]
            pts.append(pts[0])
            if not dash:
                self.d.line([(p[0] * SS, p[1] * SS) for p in pts], fill=rgb(col), width=round(width * SS), joint="curve")
                continue
            on, off_, t = 6.0, 4.0, 0.0          # dashes measured along the path
            for i in range(len(pts) - 1):
                (ax, ay), (bx, by) = pts[i], pts[i + 1]
                L = math.hypot(bx - ax, by - ay)
                d0 = 0.0
                while d0 < L:
                    ph = t % (on + off_)
                    step = min(L - d0, (on - ph) if ph < on else (on + off_ - ph))
                    if ph < on:
                        f0, f1 = d0 / L, (d0 + step) / L
                        self.d.line([(ax + (bx - ax) * f0) * SS, (ay + (by - ay) * f0) * SS, (ax + (bx - ax) * f1) * SS,
                                     (ay + (by - ay) * f1) * SS], fill=rgb(col), width=round(width * SS))
                    d0 += step
                    t += step

    def line(self, p, q, width=1.0, col=INK):
        self.d.line([p[0] * SS, p[1] * SS, q[0] * SS, q[1] * SS], fill=rgb(col), width=max(1, round(width * SS)))

    # ---- labels
    def fits(self, b, m=3, pad=2):
        if b[0] < m or b[1] < m or b[2] > self.W - m or b[3] > self.H - m:
            return False
        return all(b[2] + pad <= c[0] or b[0] - pad >= c[2] or b[3] + pad <= c[1] or b[1] - pad >= c[3] for c in self.boxes)

    def keepout(self, px, py, r):
        self.boxes.append((px - r, py - r, px + r, py + r))

    def put(self, html_, w, h, cands, need=True, cls="", style=""):
        """cands: (left, top) pairs in px; the first that fits wins"""
        for (l, t) in cands:
            b = (l, t, l + w, t + h)
            if self.fits(b):
                self.boxes.append(b)
                self.meta = getattr(self, "meta", []) + [(b, html.unescape(re.sub("<[^>]+>", " ", html_)).strip())]
                self.labs.append(f'<div data-lab="1" style="position: absolute; left: {l:.1f}px; top: {t:.1f}px; '
                                 f'height: {h:.0f}px; white-space: nowrap; {style}">{html_}</div>')
                return b
        assert not need, ("no room", self.name, re.sub("<[^>]+>", "", html_)[:60])
        return None

    def around(self, px, py, w, h, gap=6, order="rlbt"):
        c = {"r": (px + gap, py - h / 2), "l": (px - gap - w, py - h / 2), "t": (px - w / 2, py - gap - h), "b": (px - w / 2, py + gap),
             "tr": (px + gap / 2, py - gap - h), "br": (px + gap / 2, py + gap / 2), "tl": (px - w - gap / 2, py - gap - h),
             "bl": (px - w - gap / 2, py + gap / 2)}
        out = [c[k] for k in order.split(",")] if "," in order else [c[k] for k in order]
        for k in (1.8, 2.8, 4):           # further out, as a last resort
            out += [(px + gap * k, py - h / 2), (px - gap * k - w, py - h / 2), (px - w / 2, py - gap * k - h), (px - w / 2, py + gap * k)]
        return out

    # styled labels
    HALO = f"text-shadow: 0 0 3px {MAPBG}, 0 0 2px {MAPBG}, 0 0 1px {MAPBG}"

    def word(self, text, x, y, size=12, weight=600, col=BODY2, need=False, under=False):
        px, py = self.P(x, y)
        w, h = tw(text, size, weight) * 1.04 + 2, size * 1.25
        st = f"font-family: {SANS}; font-size: {size}px; font-weight: {weight}; line-height: {h:.0f}px; color: {col}; {self.HALO}"
        if under:
            st += f"; text-decoration: underline; text-decoration-thickness: 2px; text-underline-offset: 2px"
        return self.put(e(text), w, h, [(px - w / 2, py - h / 2)], need, style=st)

    def mark(self, head, text, px, py, order="rlbt", size=12, gap=8, need=True, cands=None):
        """the reading marks' style: a bold kind word, then plain text"""
        w = (tw(head + " ", size, 600) + tw(text, size, 400)) * 1.04 + 2
        h = size * 1.3
        st = f"font-family: {SANS}; font-size: {size}px; line-height: {h:.0f}px; color: {INK}; {self.HALO}"
        return self.put(f'<b style="font-weight: 600">{e(head)}</b> {e(text)}', w, h,
                        cands if cands else self.around(px, py, w, h, gap, order), need, style=st)

    def note(self, text, px, py, order="rlbt", gap=8, need=True, cands=None, col=MUTED):
        size = 10.5
        w, h = mw(text, size) * 1.03 + 2, 15
        st = f"font-family: {MONO}; font-size: {size}px; line-height: {h}px; color: {col}; letter-spacing: 0; {self.HALO}"
        return self.put(e(text), w, h, cands if cands else self.around(px, py, w, h, gap, order), need, style=st)

    def tag(self, name, sub, px, py, need=True, cands=None):
        """the page's tag: white, an ink rule, the name in 12.5 px and the count in mono 11 px"""
        w = tw(name, 12.5, 600) * 1.03 + mw(sub, 11) * 1.03 + 8 + 20
        h = 24
        st = (f"background: {PAPER}; border: 1.5px solid {INK}; box-sizing: border-box; padding: 0 8px; font-family: {SANS}; "
              f"font-size: 12.5px; font-weight: 600; line-height: 21px; color: {INK}")
        inner = f'{e(name)}<span style="font-family: {MONO}; font-size: 11px; font-weight: 400; color: {BODY2}; margin-left: 8px">{e(sub)}</span>'
        return self.put(inner, w, h, cands if cands else [(px - w / 2, py - h)], need, style=st)

    def regionname(self, text, px, py, need=False):
        size, ls = 10, 0.9
        w, h = tw(text.upper(), size, 600) * 1.04 + ls * len(text) + 2, 14
        st = f"font-family: {SANS}; font-size: {size}px; font-weight: 600; letter-spacing: {ls}px; line-height: {h}px; color: {BODY2}; {self.HALO}"
        return self.put(e(text.upper()), w, h, [(px - w / 2, py - h / 2)] + self.around(px, py, w, h, 4, "tb"), need, style=st)

    def callout(self, head, text, tx, ty, cands, mono=False, size=12):
        """a label with a hairline leader to (tx, ty), in px"""
        if mono:
            w, h = mw(text, 10.5) * 1.03 + 2, 15
        else:
            w, h = (tw(head + " ", size, 600) + tw(text, size, 400)) * 1.04 + 2, size * 1.3
        spiral = []
        for dist in range(24, 320, 12):
            for k in range(24):
                a_ = 2 * math.pi * k / 24
                cx_, cy_ = tx + dist * math.cos(a_), ty + dist * math.sin(a_)
                spiral.append((cx_ - (0 if math.cos(a_) > 0.3 else w if math.cos(a_) < -0.3 else w / 2), cy_ - h / 2))
        cands = list(cands) + spiral
        b = (self.note(text, tx, ty, cands=cands) if mono else self.mark(head, text, tx, ty, cands=cands, size=size))
        cx_, cy_ = min(max(tx, b[0]), b[2]), min(max(ty, b[1]), b[3])
        L = math.hypot(cx_ - tx, cy_ - ty)
        if L > 6:
            self.line((cx_, cy_), (tx, ty), 1.0, INK)
            for k in range(1, int(L // 8)):      # keep later words off the leader
                f = k * 8 / L
                self.keepout(cx_ + (tx - cx_) * f, cy_ + (ty - cy_) * f, 2)
        return b

    def debug(self):
        im = self.img.copy()
        d = ImageDraw.Draw(im)
        from PIL import ImageFont
        for b, txt in getattr(self, "meta", []):
            d.rectangle([b[0] * SS, b[1] * SS, b[2] * SS, b[3] * SS], outline=(210, 15, 57), width=1)
            fs = int((b[3] - b[1]) * SS * 0.72)
            f = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", fs)
            while fs > 6 and d.textlength(txt, font=f) > (b[2] - b[0]) * SS:
                fs -= 1
                f = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", fs)
            d.text((b[0] * SS + 1, b[1] * SS), txt, fill=(30, 30, 46), font=f)
        im.save(pathlib.Path("/tmp/claude-1000/-home-pk-Development-ai-canon-atlas/4326fa90-9f98-4989-9e3f-e9c55cb68641/scratchpad/b44") / f"dbg-{self.name}.png")

    def save(self):
        im = self.img.resize((self.W * SS, self.H * SS))
        path = OUT / "img" / f"r15-{self.name}.png"
        im.save(path, optimize=True)
        return f"img/r15-{self.name}.png"

    def html(self):
        src = self.save()
        return (f'<div data-frame="1" style="position: relative; width: {self.W}px; height: {self.H}px; flex: none; '
                f'border: 1.5px solid {INK}; overflow: hidden; background: {MAPBG}">'
                f'<img src="{src}" alt="{e(self.alt)}" style="position: absolute; left: 0; top: 0; width: {self.W}px; height: {self.H}px">'
                + "".join(self.labs) + "</div>")


def words_in(sk, skip=(), levels=(0, 1, 2, 3), size_by_level=(13, 12, 11, 10.5), weight_by_level=(600, 600, 500, 500)):
    """the map's other words inside a sketch, biggest first, where they fit (quiet ink)"""
    qs = sorted((q for q in T if q[7] in levels and sk.inside(q[1], q[2], 10) and q[0] not in skip), key=lambda q: (q[7], -q[3]))
    for q in qs:
        sk.word(V[q[0]][1] or V[q[0]][0], q[1], q[2], size_by_level[q[7]], weight_by_level[q[7]], col="#7D7666")


def phrase_name(t):
    return V[t][1] or V[t][0]


# ---------------------------------------------------------------- sketch 1: the things on one patch of the map
R11 = REG[TR_REGION]
c11 = CODE["11c"]
k1 = Sketch("primitives", (0.468, 0.176, 0.618, 0.296), 640, 470,
            "A patch of the atlas-v3 map around Games and play: the region and cluster outlines, the words transparency "
            "and game design with the works under each lit, the other works as quiet dots")
k1.ghost(1.4)
k1.rings(R11["rings"], 2.2, "#8C8574")
k1.rings(c11["rings"], 1.2, INK, dash=True)
tq, gq = tr_click["q"], gd_q
k1.ring(tq[1], tq[2], termR(tq), width=1.5)
k1.ring(gq[1], gq[2], termR(gq), width=1.5)
k1.dots(tr_click["vs"], 3.4)
k1.dots(gd_under, 3.4)
k1.word("transparency", tq[1], tq[2], 14, 600, INK, need=True)
k1.word("game design", gq[1], gq[2], 13, 600, INK, need=True)
for v in tr_click["vs"] + gd_under:
    k1.keepout(*k1.P(X[v], Y[v]), 5)
# callouts
tpx, tpy = k1.P(tq[1], tq[2])
gpx, gpy = k1.P(gq[1], gq[2])
rr = termR(tq) * k1.s
k1.callout("spot", f"the {tr_click['n']} works under the word, within {100 * termR(tq):.1f}% of the map's width",
           tpx - rr * 0.7, tpy + rr * 0.7, [(tpx - 300, tpy + rr + 30), (tpx - 280, tpy + rr + 50), (14, tpy + rr + 30)])
k1.callout("word", "a phrase written where a bunch of its works sit", tpx, tpy - 9,
           [(tpx - 150, tpy - rr - 58), (tpx - 200, tpy - rr - 80), (20, tpy - rr - 60)])
wv = max(tr_click["vs"], key=lambda v: X[v])
wpx, wpy = k1.P(X[wv], Y[wv])
k1.callout("work", f"one dot: “{short(I['t'][wv], 30)}”", wpx + 3, wpy + 3,
           [(wpx + 40, wpy + 46), (wpx + 30, wpy + 70), (wpx - 60, wpy + 70)])
gr = termR(gq) * k1.s
k1.callout("spot", f"{len(gd_under)} works under “game design”, within {100 * termR(gq):.2f}%", gpx + gr, gpy - gr,
           [(gpx + 40, gpy - 70), (gpx + 30, gpy - 90), (gpx - 100, gpy - 90)])
# the region and cluster names, at their outlines
pt = lambda R, i: k1.P(R[i] / 1e4, R[i + 1] / 1e4)
cpts = [pt(c11["rings"][0], i) for i in range(0, len(c11["rings"][0]), 2)]
cpx, cpy = min((p for p in cpts if 0 < p[0] < k1.W and 0 < p[1] < k1.H), key=lambda p: p[1])
k1.callout("cluster", f"{c11['name']} (11c), {fmt(c11['works'])} works", cpx, cpy,
           [(cpx - 120, 14), (cpx - 40, 14), (cpx + 20, 30)])
rpts = [pt(R11["rings"][0], i) for i in range(0, len(R11["rings"][0]), 2)]
cand_r = sorted((p for p in rpts if 20 < p[0] < k1.W - 20 and 20 < p[1] < k1.H - 20), key=lambda p: -p[1])
rpx, rpy = cand_r[0] if cand_r else (k1.W - 40, k1.H - 40)
k1.callout("region", f"{R11['name']}, {fmt(R11['works'])} works", rpx, rpy,
           [(rpx - 300, rpy + 16), (rpx - 200, rpy + 20), (rpx - 360, rpy - 40), (20, k1.H - 30)])
words_in(k1, skip=(TR_T, GD_T), levels=(0, 1, 2))
S1 = k1.html()
k1.debug()


# ---------------------------------------------------------------- sketches 2 to 4: the three clicks, as the page drew them
def tag_at(sk, pieces):
    p0 = pieces[0]["box"]
    x, y = sk.P((p0[0] + p0[2]) / 2, p0[1])
    return x, y - 6


def bbox(vs, pad):
    return (min(X[v] for v in vs) - pad, min(Y[v] for v in vs) - pad, max(X[v] for v in vs) + pad, max(Y[v] for v in vs) + pad)


TW_, TH_ = 429, 330
# game design: the phrase everywhere (no place was open)
gd_segs, gd_pieces = own_shape(GD_W)
k2 = Sketch("click-game-design", (0.0, 0.0, 1.0, 1.0), TW_, TH_,
            "The whole atlas-v3 map with the 31 works that say game design lit; the word sits on 2 of them")
k2.ghost(0.9)
k2.dots(GD_W, 2.6)
gx_, gy_ = k2.P(gd_q[1], gd_q[2])
k2.word("game design", gd_q[1], gd_q[2] + 0.035, 11.5, 600, INK, need=True, under=True)
tx_, ty_ = tag_at(k2, gd_pieces)
k2.tag("“game design”", f"{len(GD_W)} works", tx_, ty_, cands=[(tx_ - 70, ty_ - 24 - k) for k in range(0, 80, 6)])
k2.callout("", f"{len(gd_under)} under the word", gx_ + 2, gd_q[2] * k2.s + 2, [(gx_ + 60, gy_ - 6), (gx_ + 50, gy_ + 30)], mono=True)
far = [v for v in GD_W if math.hypot(X[v] - gd_q[1], Y[v] - gd_q[2]) > 0.25]
fv = max(far, key=lambda v: Y[v])
k2.callout("", f"{len(GD_W) - gd_top_n} more in {len(gd_reg) - 1} other regions", *k2.P(X[fv], Y[fv]),
           [(k2.P(X[fv], Y[fv])[0] - 80, k2.P(X[fv], Y[fv])[1] + 16)], mono=True)
k2.callout("", f"{gd_top_n} in {cname(gd_top_code)}", *k2.P(*gd_top_c), [(k2.P(*gd_top_c)[0] - 220, k2.P(*gd_top_c)[1] + 30)], mono=True)
T1 = k2.html()
k2.debug()

# transparency: the region AND the phrase
tr_segs, tr_pieces = own_shape(tr_focus)
k3 = Sketch("click-transparency", bbox(tr_focus, 0.03), TW_, TH_,
            "The region Writing, games and research work: its 25 works that say transparency lit inside one big outline; "
            "the word sits on 6 game papers")
k3.ghost(1.0)
k3.segs(tr_segs, 1.6)
k3.ring(tq[1], tq[2], termR(tq), dash=True, width=1.3)
k3.dots(tr_focus, 2.8)
k3.word("transparency", tq[1], tq[2], 12.5, 600, INK, need=True, under=True)
tx_, ty_ = tag_at(k3, tr_pieces)
k3.tag("“transparency” in Writing, games and…", f"{len(tr_focus)} works", tx_, ty_,
       cands=[(min(max(6, tx_ - 150), TW_ - 300), max(6, ty_ - 24 - k)) for k in range(0, 60, 6)])
sx_, sy_ = k3.P(tq[1], tq[2] + termR(tq))
k3.callout("", f"{tr_click['n']} under the word (not drawn)", sx_, sy_, [(sx_ - 90, sy_ + 14), (sx_ - 60, sy_ + 24)], mono=True)
T2 = k3.html()
k3.debug()

# chain of thought: cluster 12b AND the phrase
ct_segs, ct_pieces = own_shape(ct_focus)
k4 = Sketch("click-chain-of-thought", (ct_q[1] - 0.06, ct_q[2] - 0.05, X[ct_f] + 0.04, ct_q[2] + 0.06), TW_, TH_,
            "Around the word chain of thought: the 9 works under it, all in cluster 12a, are not lit; the one work of 12b "
            "that says it is lit and outlined beside the word")
k4.ghost(1.3)
k4.rings(CODE["12a"]["rings"], 1.0, "#8C8574", dash=True)
k4.rings(CODE["12b"]["rings"], 1.0, "#8C8574", dash=True)
k4.ring(ct_q[1], ct_q[2], termR(ct_q), dash=True, width=1.3)
k4.hollow(ct_under, 3.0)
k4.segs(ct_segs, 1.6)
k4.dots(ct_focus, 3.2)
k4.word("chain of thought", ct_q[1], ct_q[2], 12.5, 600, BODY2, need=True)
for v in ct_under + ct_focus:
    k4.keepout(*k4.P(X[v], Y[v]), 5)
tx_, ty_ = tag_at(k4, ct_pieces)
k4.tag("“chain of thought” in 12b LLM behavior…", "1 work", tx_, ty_,
       cands=[(min(max(6, tx_ - 150), TW_ - 320), max(6, ty_ - 24 - k)) for k in range(0, 80, 6)])
fx_, fy_ = k4.P(X[ct_f], Y[ct_f])
k4.callout("", f"{I['id'][ct_f]}, the 1 work in 12b", fx_ + 4, fy_ + 4, [(fx_ - 40, fy_ + 40), (fx_ - 80, fy_ + 50)], mono=True)
hx_, hy_ = k4.P(*min(((X[v], Y[v]) for v in ct_under), key=lambda p: p[1] * -1))
k4.callout("", f"{len(ct_under)} under the word, all 12a, not lit", hx_, hy_ + 3, [(hx_ - 120, hy_ + 30), (hx_ - 60, hy_ + 40)], mono=True)
t12a, t12b = f"12a {short(cname('12a'), 24)}", f"12b {short(cname('12b'), 14)}"
k4.note(t12a, 0, 0, cands=[(8, TH_ - 22)], col=BODY2)
k4.note(t12b, 0, 0, cands=[(TW_ - mw(t12b, 10.5) * 1.03 - 10, TH_ - 22)], col=BODY2)
T3 = k4.html()
k4.debug()


# ---------------------------------------------------------------- sketches 5 to 7: three models, on transparency
MW_, MH_ = 800, 540
MBOX = (0.085, -0.012, 0.79, 0.49)


def model_base(name, alt):
    k = Sketch(name, MBOX, MW_, MH_, alt)
    k.ghost(1.0)
    return k


def spot_label(k, s_, solid=True, bold_count=False):
    q = s_["q"]
    px, py = k.P(q[1], q[2])
    r = termR(q) * k.s
    return k.mark("transparency", f"{s_['n']}", px + r * 0.72, py - r * 0.72,
                  cands=[(px + r + 4, py - 9), (px - r - 4 - (tw("transparency ", 12, 600) + tw(str(s_["n"]), 12)) * 1.04 - 2, py - 9),
                         (px - 50, py - r - 20), (px - 50, py + r + 4)])


# A: a word opens its spot
kA = model_base("model-a-spot", "Model A on transparency: the 6 works under the clicked word lit and titled in place, "
                                "the tag on the word, the other 5 places the word is written marked with their counts")
for s_ in tr_spots:
    if s_ is not tr_click:
        kA.ring(s_["q"][1], s_["q"][2], termR(s_["q"]), dash=True, width=1.3)
kA.ring(tq[1], tq[2], termR(tq), width=1.6)
kA.dots(tr_click["vs"], 3.0)
apx, apy = kA.P(tq[1], tq[2])
ar = termR(tq) * kA.s
kA.tag("transparency", f"{tr_click['n']} works here", apx, apy - ar - 4)
for v in tr_click["vs"]:
    kA.keepout(*kA.P(X[v], Y[v]), 5)
kA.keepout(apx, apy, ar)
# the in-place titles, a stack to the lower right, in the order of the dots from top to bottom
vs_ = sorted(tr_click["vs"], key=lambda v: Y[v])
x_l = apx + ar + 40
for i, v in enumerate(vs_):
    ttl = short(I["t"][v], 30)
    y_l = apy - 6 + i * 21
    b = kA.mark("", ttl, 0, 0, cands=[(x_l, y_l)], size=11.5)
    dx, dy = kA.P(X[v], Y[v])
    kA.line((dx + 3, dy), (b[0] - 3, (b[1] + b[3]) / 2), 0.9, INK)
for s_ in tr_spots:
    if s_ is not tr_click:
        spot_label(kA, s_)
kA.note(f"transparency: {len(TR_W)} works, {tr_in_spots} of them in {len(tr_spots)} spots", 0, 0, cands=[(12, 10), (12, MH_ - 26)], col=INK)
words_in(kA, skip=(TR_T,), levels=(0,))
MA = kA.html()
kA.debug()

# B: a word selects the phrase everywhere
kB = model_base("model-b-phrase", "Model B on transparency: all 360 works that say it lit, each of its 6 spots "
                                  "outlined and labelled with its count, no tag")
kB.dots([v for v in TR_W if kB.inside(X[v], Y[v], -3)], 2.2)
for s_ in tr_spots:
    kB.ring(s_["q"][1], s_["q"][2], termR(s_["q"]), width=1.6)
for s_ in tr_spots:
    q = s_["q"]
    kB.keepout(*kB.P(q[1], q[2]), termR(q) * kB.s)
for s_ in tr_spots:
    spot_label(kB, s_)
n_in_view = sum(1 for v in TR_W if kB.inside(X[v], Y[v]))
kB.note(f"{n_in_view} of the {len(TR_W)} works in this view; no outline, no tag", 0, 0, cands=[(12, 10), (12, MH_ - 26)], col=INK)
MB = kB.html()
kB.debug()

# C: words do not click; the place under the click opens
kC = model_base("model-c-places", "Model C: the click near transparency opens the cluster Games and play, outlined, "
                                  "its 162 works lit; the words stay as grey labels")
kC.rings(c11["rings"], 1.6, INK)
c11_w = [v for v in WORKS if CL[C[v]]["code"] == "11c"]
kC.dots(c11_w, 2.2)
cax, cay = kC.P(*c11["anchor"])
ctop = min(kC.P(c11["rings"][0][i] / 1e4, c11["rings"][0][i + 1] / 1e4)[1] for i in range(0, len(c11["rings"][0]), 2))
kC.tag(c11["name"], f"{len(c11_w)} works", cax, ctop - 6)
for s_ in tr_spots:
    q = s_["q"]
    kC.word("transparency", q[1], q[2], 11.5, 500, "#9C968A")
words_in(kC, skip=(TR_T,), levels=(0,), size_by_level=(11.5,), weight_by_level=(500,))
kC.note("words are labels here: they do not click", 0, 0, cands=[(12, 10), (12, MH_ - 26)], col=INK)
MC = kC.html()
kC.debug()


# ================================================================ the board
H44 = int(__import__("os").environ.get("H44", "4200"))
HEAD = (OUT.parent.parent.parent / "round-4" / "make_boards_v11.py")   # same head and tail as 42 and 43
_src = HEAD.read_text()
HEAD_T = re.search(r'HEAD = """(.*?)"""', _src, re.S).group(1)
TAIL_T = re.search(r'TAIL = """(.*?)"""', _src, re.S).group(1)
EYEBROW = f"font-family: {MONO}; font-size: 11px; letter-spacing: 0.08em; color: {MUTED}"
CARD = f"border: 1.5px solid {INK}; background: {PAPER}; padding: 14px 16px; font-size: 14px; line-height: 1.5"
SEC = "font-size: 30px; line-height: 1.1; margin-top: 18px"
pct = lambda r: (f"{100 * r:.2f}" if r < 0.01 else f"{100 * r:.1f}").rstrip("0").rstrip(".") + "%"
nolong = lambda t: t.replace("—", " – ")


def block(label, body):
    return (f'<div style="display: flex; flex-direction: column; gap: 3px"><div style="{EYEBROW}">{label}</div>'
            f'<div style="font-size: 14px; line-height: 1.5">{body}</div></div>')


# ---- section 1: the primitives
PRIMS = [
    ("Work", fmt(n_works), "dots",
     "One dot per work. Its place comes from an embedding of its full text (embeddinggemma), laid flat by UMAP. "
     "A paper and its preprint are one dot."),
    ("Region", str(n_reg), "names in capitals",
     f"Code groups the works (Ward linkage on a 10-dimension UMAP) and cuts the tree at {n_reg}. Every work sits in "
     "exactly one."),
    ("Cluster", str(n_cl), "names on hover",
     f"The same tree cut at {n_cl}: {NUM['cl_per_reg'][0]} to {NUM['cl_per_reg'][1]} per region. Every work sits in exactly one."),
    ("Phrase", fmt(len(V)), "not drawn as such",
     f"Noun phrases found by code in the works' text. A phrase is a set: every work that says it, anywhere. "
     f"“transparency” is {len(TR_W)} works in all {len(tr_reg)} regions."),
    ("Word", f"{fmt(n_marks)}", f"for {fmt(n_mk_ph)} phrases",
     f"A phrase written where a bunch of its works sit. {lev_n[0]} words at {pct(LEV[0][0])} of the map's width, then "
     f"{lev_n[1]}, {lev_n[2]} and {lev_n[3]} more at {pct(LEV[1][0])}, {pct(LEV[2][0])} and {pct(LEV[3][0])} as you zoom in. "
     f"{n_multi} phrases are written 2 to {max_places} times."),
    ("Spot", "no name yet", "the works under a word",
     f"The phrase's works within the word's radius: {spot_n[0]} to {spot_n[-1]} works, median {spot_med:g}. The tooltip "
     f"counts them. Nothing on the page selects them. Words keep {share_pct}% of their phrases' works."),
    ("Focus", "one at a time", "outline and tag",
     "A place (region, cluster, box or a work's neighbours) AND a what (a phrase, a current or a set). Drawn as a "
     "density contour of its works, with one tag above the contour's biggest piece."),
]
prim_rows = "".join(
    f'<div style="display: grid; grid-template-columns: 96px 128px 1fr; gap: 12px; align-items: baseline; padding: 9px 0; '
    f'border-top: 1px solid #DCD5C3"><div style="font-size: 18px; font-weight: 600">{e(n)}</div>'
    f'<div><div style="font-family: {MONO}; font-size: 15px">{e(c)}</div><div style="{EYEBROW}; letter-spacing: 0.02em">{e(d)}</div></div>'
    f'<div style="font-size: 13.5px; line-height: 1.45; color: {BODY2}">{e(t)}</div></div>' for n, c, d, t in PRIMS)
ALSO = (f"Also drawn: your box; {n_marks_reading} reading marks (middle, densest, edge, bridge, gap); compass marks while "
        f"the compass is open; {n_currents} currents, groups of phrases named by a model, which act like a phrase.")
S1_HTML = f"""<div style="font-size: 30px; line-height: 1.1">1 · What is on the map</div>
<div style="display: grid; grid-template-columns: 643px 1fr; gap: 28px; align-items: start">
  <div style="display: flex; flex-direction: column; gap: 8px">{S1}
    <div style="font-size: 12.5px; line-height: 1.45; color: {FOOT}">A patch of the live map around Games and play. Grey line: the region. Dashed: the cluster. Rings: the works under two words. Lit dots: those works. Grey dots: every other work.</div>
  </div>
  <div style="display: flex; flex-direction: column">{prim_rows}
    <div style="border-top: 1px solid #DCD5C3; padding-top: 9px; font-size: 13px; line-height: 1.45; color: {BODY2}">{e(ALSO)}</div>
  </div>
</div>
<div style="border: 1.5px solid {INK}; background: {YEL}; padding: 12px 16px; font-size: 16px; line-height: 1.5"><b>The mismatch.</b> What you click is a spot: the {spot_n[0]} to {spot_n[-1]} works under a word. What you get is the phrase everywhere, crossed with whatever place was open. Your three clicks each show it.</div>"""

# ---- section 2: the three clicks
gd_near = nearest_cluster(gd_q[1], gd_q[2])
CASES = [
    ("CLICK 1", "game design", T1,
     f"“game design”, with nothing open. The word sits on {len(gd_under)} works, within {pct(termR(gd_q))} of the map's width (its finest level).",
     f"The phrase everywhere: {len(GD_W)} works in {len(gd_reg)} regions. {gd_top_n} of them sit in {cname(gd_top_code)}, whose middle is {pct(gd_top_d)} of the map's width from the word.",
     f"The word stands for {len(gd_under)} works; the lit dots are {len(GD_W)}. The tag goes above the biggest bunch of the {len(GD_W)} (the page's rule), not on the word. Nothing says what the lit dots are."),
    ("CLICK 2", "transparency", T2,
     f"The “transparency” in {cname(tr_click['code'])}, with the region {rname(TR_REGION)} open. The word sits on {tr_click['n']} game papers, such as “{short(I['t'][tr_click['vs'][2]], 80)}”.",
     f"The region AND the phrase: {len(tr_focus)} works, with one contour round all of them.",
     f"The outline holds {len(tr_focus)}; the word stands for {tr_click['n']}. It sits by the games because those {tr_click['n']} are game papers. "
     f"There are {len(tr_spots) - 1} more “transparency” words: {tr_spots[0]['n']} works under the one in {tr_spots[0]['cname']}, then "
     + ", ".join(str(s_['n']) for s_ in tr_spots[1:] if s_ is not tr_click)
     + f". {len(TR_W)} works say it, in all {len(tr_reg)} regions. Nothing points to them."),
    ("CLICK 3", "chain of thought", T3,
     f"“chain of thought”, with cluster 12b open. The word sits on {len(ct_under)} works, all in 12a {cname('12a')}.",
     f"12b AND the phrase: 1 work, {I['id'][ct_f]} “{nolong(I['t'][ct_f])}”. The outline and tag go round it, {pct(ct_d)} of the map's width from the word, just past the word's {pct(termR(ct_q))} radius.",
     f"The {len(ct_under)} works under the word are not in the focus, so the dots by the word stay dark and the tag names another work. The place opened earlier filtered the click without saying so."),
]
case_cols = "".join(f"""<div style="display: flex; flex-direction: column; gap: 10px; min-width: 0">
  <div><div style="{EYEBROW}">{tag_} · FROM YOUR SCREENSHOT</div><div style="font-size: 24px; line-height: 1.2">“{e(ph)}”</div></div>
  {sk}
  {block("YOU CLICKED", e(a))}
  {block("THE PAGE COMPUTED", e(b))}
  {block("WHY IT READS WRONG", e(c))}
</div>""" for tag_, ph, sk, a, b, c in CASES)
KEY2 = (f'<div style="display: flex; flex-wrap: wrap; gap: 8px 26px; font-size: 13px; color: {BODY2}; align-items: center">'
        f'<span><span style="display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: {SIDE[0]}"></span> '
        f'<span style="display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: {SIDE[1]}"></span> lit by the page (research, the rest)</span>'
        f'<span><span style="display: inline-block; width: 8px; height: 8px; border-radius: 50%; border: 1.2px solid {INK}; background: {PAPER}"></span> says the phrase, not lit</span>'
        f'<span>dashed ring: the works under the word (the page does not draw it)</span>'
        f'<span>solid line: the page\'s outline</span><span>white box: the tag, where the page\'s rule puts it</span></div>')
S2_HTML = f"""<div style="{SEC}">2 · Three clicks, what happened</div>
<p style="margin: 0; font-size: 15px; line-height: 1.5; max-width: 980px; color: {BODY2}">Each click redrawn from data.json with the page's own rules: a click on a word keeps the place that was open and adds the phrase (the jig's default, “narrow”); the outline is a density contour round 90% of the result; the tag sits above its biggest piece.</p>
{KEY2}
<div style="display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 24px; align-items: start">{case_cols}</div>"""

# ---- section 3: three models
top3 = collections.Counter(CL[C[v]]["code"] for v in TR_W).most_common(3)
c12a = CODE["12a"]
MODELS = [
    dict(k="A", rec=True, name="Everything is a place at some scale", sk=MA,
         rule=f"Region, cluster, spot, work. A word is the door to its spot. A click on a word opens the works under it and "
              f"replaces the focus; it never crosses an earlier place. The tag sits on the word. The lit dots get short titles "
              f"in place, in the reading marks' style. One line names the phrase, “transparency: {len(TR_W)} works, "
              f"{tr_in_spots} of them in {len(tr_spots)} spots”, and the other spots are marked to hop to.",
         clicks=[f"game design: opens the {len(gd_under)} works under the word, titled on the map. “{len(GD_W)} say it” is one line under the tag.",
                 f"transparency: opens the {tr_click['n']} game papers. The {len(tr_spots) - 1} other spots are marked: {', '.join(str(s_['n']) for s_ in tr_spots if s_ is not tr_click)}.",
                 f"chain of thought: opens the {len(ct_under)} works under the word, all in 12a. 12b plays no part."],
         costs=[f"A spot is small: median {spot_med:g} works. {fmt(spot_small)} of {fmt(n_marks)} words hold 5 or fewer.",
                f"Words keep {share_pct}% of their phrases' works (transparency: {tr_in_spots} of {len(TR_W)}). The rest is one line away, not on the map.",
                f"A fine word can open less than the bunch beside it: game design opens {len(gd_under)}; {gd_top_n} sit in {cname(gd_top_code)}, {pct(gd_top_d)} away.",
                f"Spots do not nest cleanly: {fmt(n_marks - spot_one_cl)} of {fmt(n_marks)} cross a cluster line. And a phrase inside a place stops being one click."],
         cmdk=[("PHRASE", f"transparency · {len(tr_spots)} spots · {len(TR_W)} works", f"Enter opens the biggest spot ({tr_spots[0]['n']}, {tr_spots[0]['cname']}); the others stay marked."),
               ("PLACE", "none", "No region or cluster name says “transparency”."),
               ("WORK", f"{NUM['tr']['titles']} titles", "Each opens its work.")]),
    dict(k="B", rec=False, name="Phrase first", sk=MB,
         rule="A click on a word selects its phrase everywhere. Every spot of it is outlined and labelled with its count. "
              "No single outline, no tag. The panel lists the spots, biggest first.",
         clicks=[f"game design: lights {len(GD_W)}; its one spot is outlined with {len(gd_under)}.",
                 f"transparency: lights {len(TR_W)}; {len(tr_spots)} spots outlined with {', '.join(str(s_['n']) for s_ in tr_spots)}. It answers “is there any other”.",
                 f"chain of thought: lights {len(CT_W)}; one spot outlined with {len(ct_under)}. 12b plays no part."],
         costs=[f"What you click is still not what you get: a word on {tr_click['n']} works lights {len(TR_W)}.",
                "Zoomed in, most spots fall off the screen, so the outlines help only in a wide view.",
                f"{len(TR_W)} works is not a curated list. Job 1 needs a second click, into a spot."],
         cmdk=[("PHRASE", f"transparency · {len(TR_W)} works", "The same view as a click: every spot outlined."),
               ("PLACE", "none", "No region or cluster name says “transparency”."),
               ("WORK", f"{NUM['tr']['titles']} titles", "Each opens its work.")]),
    dict(k="C", rec=False, name="Places only", sk=MC,
         rule="Words are wayfinding labels; they do not click. You click places (a region or a cluster) and works. "
              "Phrases live only in ⌘K.",
         clicks=[f"game design: the click opens the cluster under it, {cname(gd_near)} ({fmt(CODE[gd_near]['works'])} works; {gd_cl[gd_near]} say game design).",
                 f"transparency: the same cluster, {fmt(CODE[tr_click_cl]['works'])} works. The phrase only by typing.",
                 f"chain of thought: opens 12a {cname(ct_click_cl)} ({fmt(CODE[ct_click_cl]['works'])} works)."],
         costs=[f"The map's most readable layer goes inert: {fmt(n_marks)} words you cannot use.",
                f"A place is big: a click gives {fmt(CODE[tr_click_cl]['works'])} or {fmt(CODE[ct_click_cl]['works'])} works, not {tr_click['n']} or {len(ct_under)}. Further from a curated link (job 1).",
                "“Is there any other transparency?” needs typing."],
         cmdk=[("PHRASE", f"transparency · {len(TR_W)} works", "Lights its works on the whole map; the panel lists the clusters holding most: "
                + ", ".join(f"{c} {n}" for c, n in top3) + "."),
               ("PLACE", "none", "No region or cluster name says “transparency”."),
               ("WORK", f"{NUM['tr']['titles']} titles", "Each opens its work.")]),
]


def model_row(m):
    lis = lambda xs: "".join(f'<li style="margin-bottom: 4px">{e(x)}</li>' for x in xs)
    rows = "".join(f'<div style="display: grid; grid-template-columns: 62px 1fr; gap: 8px; padding: 5px 0; border-top: 1px solid #DCD5C3">'
                   f'<span style="font-family: {MONO}; font-size: 10.5px; letter-spacing: 0.06em; color: {MUTED}; padding-top: 2px">{t}</span>'
                   f'<span><span style="font-family: {MONO}; font-size: 12.5px">{e(a)}</span><br><span style="font-size: 12.5px; color: {BODY2}">{e(b)}</span></span></div>'
                   for t, a, b in m["cmdk"])
    badge = (f'<span style="background: {INK}; color: {PAPER}; font-family: {MONO}; font-size: 10.5px; letter-spacing: 0.06em; '
             f'padding: 1px 6px; margin-left: 8px">RECOMMENDED</span>') if m["rec"] else ""
    return f"""<div style="display: grid; grid-template-columns: {MW_ + 3}px 1fr; gap: 26px; align-items: start; {'box-shadow: 4px 4px 0 ' + INK + ';' if m['rec'] else ''} border: 1.5px solid {INK}; background: #F4F1E8; padding: 16px">
  {m['sk']}
  <div style="display: flex; flex-direction: column; gap: 10px; min-width: 0">
    <div><div style="{EYEBROW}">MODEL {m['k']}{badge}</div><div style="font-size: 25px; line-height: 1.15; margin-top: 4px">{e(m['name'])}</div></div>
    <div style="font-size: 14px; line-height: 1.5">{e(m['rule'])}</div>
    <div><div style="{EYEBROW}">YOUR THREE CLICKS</div><ul style="margin: 4px 0 0; padding-left: 18px; font-size: 13.5px; line-height: 1.45">{lis(m['clicks'])}</ul></div>
    <div><div style="{EYEBROW}">WHAT IT COSTS</div><ul style="margin: 4px 0 0; padding-left: 18px; font-size: 13.5px; line-height: 1.45; color: {BODY2}">{lis(m['costs'])}</ul></div>
    <div><div style="{EYEBROW}; margin-bottom: 3px">⌘K, TYPING “TRANSPARENCY”</div>{rows}</div>
  </div>
</div>"""


S3_HTML = f"""<div style="{SEC}">3 · One model</div>
<p style="margin: 0; font-size: 15px; line-height: 1.5; max-width: 980px; color: {BODY2}">Three ways to make the click and the result the same thing, each drawn on the same view: the six places “transparency” is written. Real dot positions from data.json. ⌘K rows are a plain text match, sketched; the live list ranks its own way.</p>
{''.join(model_row(m) for m in MODELS)}"""

QUESTION = f"""<div style="border: 1.5px solid {INK}; background: {YEL}; padding: 14px 18px; font-size: 17px; line-height: 1.5"><b>Your call: which model, A, B or C?</b> I recommend A. Each of your three clicks then gives a short list of titled works beside the word: the nearest thing to a curated link (job 1). It gives up the phrase as a click; one line under the tag and ⌘K keep it. B keeps a big unread set; C makes the words inert.</div>"""
FOOTER = (f'<p style="margin: 0; font-size: 12.5px; line-height: 1.5; color: {FOOT}">All counts from atlas-v3/data.json read with the '
          "page's rules (src/page.html: setWhat with the default “narrow” rule, ownShape, tagAt, termR). The works under a word "
          "are its phrase's works within the word's radius, as build.py counts them. The outlines are redrawn with the page's "
          "contour rule; the tags sit where its tag rule puts them, not measured on screen. Region and cluster names are a "
          "model's. Made by design/round-4/make_board44.py.</p>")

board = HEAD_T.format(title="What a focus is", kicker="WHAT A FOCUS IS · 44",
                      lede="You clicked three words and got something else each time. Here is what is on the map, what each "
                           "click computed, and three ways to make it one model. Region and cluster names are a model's; every "
                           "number is code on data.json.")
board += S1_HTML + S2_HTML + S3_HTML + QUESTION + FOOTER + "\n"
board += TAIL_T.format(h=H44)
assert "{{" not in board and 'src="{' not in board and "—" not in board and "undefined" not in board and "NaN" not in board
(OUT / "44-focus.dc.html").write_text(board)
NUM["H44"] = H44
json.dump(NUM, open(HERE / "data_b44.json", "w"), indent=1, ensure_ascii=False)
print("ok", len(board), "imgs", sorted(re.findall(r'src="(img/[^"]+)"', board)))
