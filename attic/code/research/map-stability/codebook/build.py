#!/usr/bin/env python3
"""Codebook Map: written regions with Jev's membership for every item, drawn on the current atlas map. Two editions:
v2 (current: tuned by a round of seven reader personas, v2/) and v1 (the 14 regions of the stability study,
alternative A, wording "main"). The page shows v2 and keeps v1 one switch away. Run with the project venv:

  .venv/bin/python research/map-stability/codebook/build.py

Reads (read-only)
  research/map-stability/alternatives/A-codebook-jev/common.py            v1 codebook, item_text, text_hash
  research/map-stability/alternatives/A-codebook-jev/out/jev-main.json    v1 answers, keyed by text hash
  research/map-stability/alternatives/A-codebook-jev/out/jev-ledger.json  tokens and cost of every Jev pass (v1 and v2)
  research/map-stability/alternatives/A-codebook-jev/out/jev-stats.json   v1 repeat and paraphrase stability
  research/map-stability/codebook/v2/codebook_v2.py, v2/out/jev-<V2>.json v2 codebook and answers
  research/map-stability/codebook/v2/out/compare-<V2>-repeat.json, compare-<pilot versions>-pilot.json
  research/map-stability/codebook/v2/personas/summary.json                the persona round, as written by Claude
  corpus/items.jsonl, corpus/map.json, corpus/phrases.json, corpus/item_phrases.json, corpus/work/names-map.json
  atlas/build.py (imported for its helpers: log-odds test, URL split, titles, YC names, stream rule)
Writes
  research/map-stability/codebook/data.json, then index.html (and artifact.html) through scripts/assemble.py

Rules (both editions)
- One dot per work, as in the atlas: a preprint of a venue paper (twin_of) sits on its paper and is not a dot of its
  own; the dot carries the venue paper's answer. Every count on the page is over dots unless it says items.
- Bands, in this order (each dot gets exactly one):
    none   "None of these" has the highest probability of all options
    clear  the top region has p >= 0.7
    split  not clear, and the top two regions together have p >= 0.8
    nohome the top region has p < 0.5 (and the dot is not split)
    lean   the rest: top region 0.5 to 0.7, top two under 0.8
- Pooled source mix: each dot weighs its corpus pool_weight (arXiv and Hacker News capped to 1,500 each, as the
  atlas does); raw: each dot counts once.
- Soft areas: per region, the membership p (times pool weight, as the atlas's grounds) binned on a grid and blurred.
"""
import base64, collections, hashlib, importlib.util, json, math, pathlib, sys

import numpy as np
from scipy import ndimage

HERE = pathlib.Path(__file__).resolve().parent
STUDY = HERE.parent
ROOT = STUDY.parent.parent
ALT = STUDY / "alternatives" / "A-codebook-jev"
V2 = HERE / "v2"
C = ROOT / "corpus"

sys.path.insert(0, str(ALT))
sys.path.insert(0, str(V2))
import common  # noqa: E402  (the study's codebook, text and hash; read-only)
import codebook_v2 as CB2  # noqa: E402

CURRENT_V2 = "v2c"           # the v2 version shown as current (see v2/notes.md)
PILOTS = ["v2a", "v2b", "v2c"]      # pilot versions whose comparisons the page lists


def load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


AB = load_mod("atlas_build", ROOT / "atlas" / "build.py")
ASM = load_mod("assemble", ROOT / "scripts" / "assemble.py")

CLEAR, SPLIT2, LOW = 0.7, 0.8, 0.5
G = 150                      # field grid over the unit square plus PAD
PAD = 0.03
SIGMA = 2.2                  # field blur in grid cells
STREAMS = ["talks", "venue", "arxiv", "news", "yc", "podcasts"]
STREAM_LABEL = ["Talks", "Venue papers", "arXiv preprints", "Hacker News", "YC companies", "Podcasts"]
BANDS = ["clear", "split", "lean", "nohome", "none"]
N_TYPICAL = 5
N_EXAMPLES = 14
PAGE_MAX = 6e6
PRICE = 0.042e-6             # jev_run.py's PRICE (USD per input token)
# v1's 14 colours (kept, so v1 looks as before): OKLCH hues 25.7 degrees apart, alternating lightness 0.56 / 0.70,
# chroma 0.15. v2 uses the same recipe for its own count (oklch_palette). No set this large clears the all-pairs
# colour-blind floors, so every colour on the page is paired with its region name. Colours are assigned so that
# regions which share many split items get far-apart colours (search below).
PALETTE_V1 = ["#bc484f", "#e97d46", "#a96100", "#b99d00", "#658100", "#50b767", "#008f6e", "#00b9c3", "#0083b6",
              "#4fa2f8", "#6068ca", "#b185eb", "#a24fa0", "#e473a4"]


def oklch_palette(K, start=25.7):
    """K colours: OKLCH hue steps of 360/K, lightness alternating 0.56 / 0.70, chroma 0.15 (lowered to fit sRGB)"""
    def to_rgb(L, Cc, h):
        a, b = Cc * math.cos(math.radians(h)), Cc * math.sin(math.radians(h))
        l_, m_, s_ = L + 0.3963377774 * a + 0.2158037573 * b, L - 0.1055613458 * a - 0.0638541728 * b, L - 0.0894841775 * a - 1.2914855480 * b
        l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
        lin = (4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
               -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s)
        return [12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055 for x in lin]
    out = []
    for i in range(K):
        h, L, Cc = (start + i * 360 / K) % 360, (0.56 if i % 2 == 0 else 0.70), 0.15
        while True:
            rgb = to_rgb(L, Cc, h)
            if all(-1e-4 <= x <= 1 + 1e-4 for x in rgb):
                break
            Cc -= 0.005
        out.append("#" + "".join(f"{round(max(0, min(1, x)) * 255):02x}" for x in rgb))
    return out


def b64(a):
    return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def signal(it):
    s = it.get("views") or it.get("cites") or it.get("hn_points") or 0
    return s or 0


def neutral(i):
    return hashlib.sha1(i.encode()).hexdigest()


def round_robin(cands, stream_of, k, key):
    """take k from cands, one stream at a time (STREAMS order), each stream's list sorted by key"""
    by = collections.defaultdict(list)
    for c in sorted(cands, key=key):
        by[stream_of(c)].append(c)
    out = []
    while len(out) < k and any(by.values()):
        for s in range(len(STREAMS)):
            if by[s] and len(out) < k:
                out.append(by[s].pop(0))
    return out


def oklab(hexc):
    v = [int(hexc[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    r, g, b = v
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return np.array([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
                     1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s])


def assign_colours(affinity, palette):
    """a permutation of palette over the regions: maximise the smallest colour distance (OKLab) among the region
    pairs that share the most split items (affinity-weighted), seeded search, so the build is repeatable"""
    lab = np.array([oklab(h) for h in palette])
    D = np.sqrt(((lab[:, None] - lab[None]) ** 2).sum(-1))
    K = len(palette)
    iu = np.triu_indices(K, 1)
    wt = affinity[iu].astype(float)
    strong = wt >= np.sort(wt)[::-1][min(20, len(wt)) - 1]
    rng = np.random.default_rng(0)
    best, best_s = None, None
    for _ in range(40000):
        perm = rng.permutation(K)
        d = D[perm[iu[0]], perm[iu[1]]]
        score = (float(d[strong].min()), float((wt * d).sum()))
        if best_s is None or score > best_s:
            best, best_s = perm, score
    return [palette[k] for k in best], best_s


# ---------------------------------------------------------------- shared: corpus, map, dots, phrases

class Shared:
    def __init__(self):
        items = {}
        for line in open(C / "items.jsonl"):
            it = json.loads(line)
            items[it["id"]] = it
        self.items = items
        m = json.load(open(C / "map.json"))
        self.m = m
        mitems = m["items"]
        pos = {mi["id"]: mi for mi in mitems}
        self.names = json.load(open(C / "work" / "names-map.json"))
        self.regs = sorted([c for c in m["clusters"] if c["level"] == "region"], key=lambda c: c["id"])
        self.clus = sorted([c for c in m["clusters"] if c["level"] == "cluster"], key=lambda c: c["id"])
        assert len(self.regs) == 14 and len(self.clus) == 64
        self.ccode = {}
        for rg in self.regs:  # the atlas's cluster codes (atlas/build.py): region number, then a letter by size
            kids = sorted([c for c in self.clus if c["parent"] == rg["id"]], key=lambda c: -c["n"])
            for k, c in enumerate(kids):
                self.ccode[c["id"]] = f"{rg['id'] + 1}{'abcdefghijklmnop'[k]}"
        self.dot_ids = [mi["id"] for mi in mitems if not items[mi["id"]].get("twin_of")]
        self.twins = [i for i in items if items[i].get("twin_of")]
        for t in self.twins:
            v = items[t]["twin_of"]
            assert (pos[t]["x"], pos[t]["y"]) == (pos[v]["x"], pos[v]["y"])
            assert items[v].get("twin") == t
        self.N = N = len(self.dot_ids)
        assert N + len(self.twins) == len(items)
        di = self.dot_ids
        self.X = np.array([pos[i]["x"] for i in di]); self.Y = np.array([pos[i]["y"] for i in di])
        self.W = np.array([items[i]["pool_weight"] for i in di], float)
        assert (self.W > 0).all()
        self.ST = np.array([STREAMS.index(AB.stream_of(items[i])) for i in di])
        self.OLD_R = np.array([pos[i]["region"] for i in di]); self.OLD_C = np.array([pos[i]["cluster"] for i in di])
        self.sig = np.array([signal(items[i]) for i in di], float)
        # phrases (atlas/build.py's kept phrases and log-odds test, over dots)
        ph = json.load(open(C / "phrases.json"))
        iph = json.load(open(C / "item_phrases.json"))
        kept = [p for p in ph["phrases"] if p["keep"]]
        self.vkeys = [p["key"] for p in kept]
        self.disp = {p["key"]: p["display"] for p in kept}
        v_ix = {k: i for i, k in enumerate(self.vkeys)}
        self.item_ph = [[v_ix[x] for x in iph.get(i, []) if x in v_ix] for i in di]
        self.df = np.zeros(len(self.vkeys), np.int64)
        for pl in self.item_ph:
            self.df[pl] += 1
        gi = np.clip(((self.X + PAD) / (1 + 2 * PAD) * G).astype(int), 0, G - 1)
        gj = np.clip(((self.Y + PAD) / (1 + 2 * PAD) * G).astype(int), 0, G - 1)
        self.gi, self.gj = gi, gj

    def phrases_of(self, sel, k=10):
        yi = np.zeros(len(self.vkeys), np.int64)
        for j in np.where(sel)[0]:
            yi[self.item_ph[j]] += 1
        return [[self.disp.get(self.vkeys[t], self.vkeys[t]), n, z] for t, n, z in AB.distinct(yi, self.df, self.vkeys, k)]

    def mix(self, sel):
        rawc = [int(((self.ST == s) & sel).sum()) for s in range(len(STREAMS))]
        pool = [round(float(self.W[(self.ST == s) & sel].sum()), 1) for s in range(len(STREAMS))]
        return rawc, pool


def to_map(v):
    return float(-PAD + (v + 0.5) * (1 + 2 * PAD) / G)


# ---------------------------------------------------------------- one edition

def edition(S, P_item, book, shorts, palette):
    """book: [(name, description)] with none last. Returns (page dict, arrays for the comparison)."""
    items, N, K = S.items, S.N, len(book) - 1
    P = np.array([P_item[i] for i in S.dot_ids])
    assert P.shape == (N, K + 1)
    top = P.argmax(1)
    topp = P.max(1)
    R = P[:, :K]
    order = np.argsort(-R, 1, kind="stable")
    r1, r2 = order[:, 0], order[:, 1]
    p1 = R[np.arange(N), r1]; p2 = R[np.arange(N), r2]
    band = np.empty(N, object)
    for k in range(N):
        if top[k] == K:
            band[k] = "none"
        elif topp[k] >= CLEAR:
            band[k] = "clear"
        elif p1[k] + p2[k] >= SPLIT2:
            band[k] = "split"
        elif topp[k] < LOW:
            band[k] = "nohome"
        else:
            band[k] = "lean"
    bandc = collections.Counter(band)
    assert sum(bandc.values()) == N
    head = {b: int(bandc[b]) for b in BANDS}
    head["top_lt_05"] = int((topp < LOW).sum())
    head["none_top"] = int((top == K).sum())
    head["n"] = N
    head["items"] = len(items)
    head["none_mass_mean"] = round(float(P[:, K].mean()), 4)

    pair = np.zeros((K, K), int)
    for k in np.where(band == "split")[0]:
        a, b = sorted((r1[k], r2[k]))
        pair[a, b] += 1
        pair[b, a] += 1

    dens = np.zeros((K, G, G))
    for r in range(K):
        h = np.zeros((G, G))
        np.add.at(h, (S.gi, S.gj), S.W * R[:, r])
        dens[r] = ndimage.gaussian_filter(h, SIGMA)
    total = dens.sum(0) + 1e-9

    regions = []
    for r in range(K):
        name, desc = book[r]
        ontop = top == r
        n_top = int(ontop.sum())
        clear_n = int((ontop & (band == "clear")).sum())
        partner = int(np.argmax(pair[r])) if pair[r].max() > 0 else -1
        rawc, pool = S.mix(ontop)
        cand = np.where(ontop)[0]
        cut = np.sort(P[cand, r])[::-1][min(N_TYPICAL, len(cand)) - 1]
        tied = [int(k) for k in cand if P[k, r] >= cut]
        typical = round_robin(tied, lambda k: S.ST[k], N_TYPICAL, key=lambda k: (-P[k, r], -S.sig[k], neutral(S.dot_ids[k])))
        inn = np.where((r1 == r) | (r2 == r))[0]
        sp = sorted(inn.tolist(), key=lambda k: (-min(p1[k], p2[k]), -S.sig[k], neutral(S.dot_ids[k])))[:N_TYPICAL]
        score = dens[r] * dens[r] / total
        i, j = np.unravel_index(int(np.argmax(score)), score.shape)
        regions.append({
            "name": name, "short": shorts[r], "desc": desc, "n_top": n_top,
            "mass": round(float(R[:, r].sum()), 1), "clear": clear_n, "clear_share": round(clear_n / n_top, 4) if n_top else 0,
            "partner": partner, "partner_n": int(pair[r].max()), "split_n": int(pair[r].sum()),
            "raw": rawc, "pool": pool, "typical": typical, "splits": sp,
            "label": [round(to_map(i), 4), round(to_map(j), 4)],
            "phrases": S.phrases_of(ontop, 8),
        })
    assert sum(rg["n_top"] for rg in regions) + head["none_top"] == N
    colours, _ = assign_colours(pair, palette)
    for r in range(K):
        regions[r]["colour"] = colours[r]
    gmax = float(dens.max())
    field = np.clip(np.round(dens / gmax * 255), 0, 255).astype(np.uint8)

    # no clear home
    H = (band == "none") | (band == "nohome")
    h_raw, h_pool = S.mix(H)
    all_raw, all_pool = S.mix(np.ones(N, bool))
    h_lean = collections.Counter(int(r1[k]) for k in np.where(band == "nohome")[0])
    h_clusters = []
    for c in S.clus:
        sel = S.OLD_C == c["id"]
        n_c = int(sel.sum())
        n_h = int((sel & H).sum())
        if n_c >= 30:
            nm = S.names["clusters"][str(c["id"])]
            h_clusters.append({"code": S.ccode[c["id"]], "name": nm["name"], "n": n_c, "h": n_h, "share": round(n_h / n_c, 4)})
    h_clusters.sort(key=lambda d: (-d["share"], d["code"]))
    hidx = np.where(H)[0].tolist()
    nidx = [k for k in hidx if band[k] == "none"]
    lidx = [k for k in hidx if band[k] == "nohome"]
    ex = (round_robin(nidx, lambda k: S.ST[k], N_EXAMPLES // 2, key=lambda k: (-P[k, K], -S.sig[k], neutral(S.dot_ids[k])))
          + round_robin(lidx, lambda k: S.ST[k], N_EXAMPLES - N_EXAMPLES // 2, key=lambda k: (topp[k], -S.sig[k], neutral(S.dot_ids[k]))))
    nohome = {
        "n": int(H.sum()), "none": head["none"], "low": head["nohome"], "raw": h_raw, "pool": h_pool,
        "all_raw": all_raw, "all_pool": all_pool, "phrases": S.phrases_of(H, 16),
        "phrases_none": S.phrases_of(band == "none", 10), "phrases_low": S.phrases_of(band == "nohome", 16),
        "lean": [[r, n] for r, n in h_lean.most_common()],
        "clusters": h_clusters[:10], "examples": ex,
    }

    # old atlas regions against this edition
    cross = np.zeros((14, K + 1), int)
    for k in range(N):
        cross[S.OLD_R[k], top[k]] += 1
    assert int(cross.sum()) == N

    pq = np.clip(np.round(P * 200), 0, 200).astype(np.uint8)               # p in steps of 0.005
    page = {"head": head, "options": [n for n, _ in book], "regions": regions, "pairs": pair.tolist(), "nohome": nohome,
            "cross": cross.tolist(), "field": b64(field), "fmax": gmax,
            "dots": {"p": b64(pq), "b": [BANDS.index(b) for b in band]}}
    return page, {"top": top, "band": band, "P": P, "K": K}


def answers_v1(items):
    A = json.load(open(ALT / "out" / "jev-main.json"))
    assert A["wording"] == "main"
    opts = common.names("main")
    assert len(opts) == common.K + 1 and opts[-1] == "None of these"
    P, models = {}, collections.Counter()
    for r in items.values():
        a = A["answers"][common.text_hash(common.item_text(r))]
        assert set(a["p"]) == set(opts), r["id"]
        P[r["id"]] = [a["p"][o] for o in opts]
        models[a.get("model", A["model"])] += 1
    return P, models


def answers_v2(items, ver):
    st = json.load(open(V2 / "out" / f"jev-{ver}.json"))
    opts = CB2.names(ver)
    P, models = {}, collections.Counter()
    for r in items.values():
        h = common.text_hash(common.item_text(r))
        assert h in st["answers"], ("no v2 answer", ver, r["id"])
        a = st["answers"][h]
        assert set(a["p"]) == set(opts), r["id"]
        P[r["id"]] = [a["p"][o] for o in opts]
        models[a.get("model", st["model"])] += 1
    return P, models


def main():
    S = Shared()
    items, N = S.items, S.N
    led = json.load(open(ALT / "out" / "jev-ledger.json"))
    assert abs(led["input_tokens"] * PRICE - led["cost_usd"]) < 0.001

    # ---------------- v1 ----------------
    P1, models1 = answers_v1(items)
    assert len(P1) == 16967
    book1 = common.codebook("main")[1]
    ed1, A1 = edition(S, P1, book1, common.SHORT, PALETTE_V1)
    stats = json.load(open(ALT / "out" / "jev-stats.json"))
    v1_tokens = sum(v for k, v in led["by_pass"].items() if not k.startswith("v2:"))
    ed1["meta"] = {
        "key": "v1", "label": "v1", "title": "v1: the stability study's 14 regions",
        "model": dict(models1), "instruction": common.INSTRUCTIONS["main"], "none_desc": common.NONE["main"][1],
        "written": "Claude wrote them in the map stability study (alternative A, wording \"main\"), starting from the old regions' names and top phrases.",
        "cost_all_pass": round(led["by_pass"]["all"] * PRICE, 4), "tokens_all_pass": led["by_pass"]["all"],
        "cost_edition": round(v1_tokens * PRICE, 4),
        "repeat_top1": round(stats["repeat"]["top1_same"], 3), "repeat_n": stats["repeat"]["n"],
        "para_ari": round(stats["paraphrase"]["ari"], 3), "para_top1": round(stats["paraphrase"]["top1_same"], 3),
        "para_n": stats["paraphrase"]["n"],
        "twin_top_same": sum(int(np.argmax(P1[t]) == np.argmax(P1[items[t]["twin_of"]])) for t in S.twins),
    }

    # ---------------- v2 ----------------
    P2, models2 = answers_v2(items, CURRENT_V2)
    book2 = CB2.codebook(CURRENT_V2)[1]
    K2 = len(book2) - 1
    ed2, A2 = edition(S, P2, book2, CB2.shorts(CURRENT_V2), oklch_palette(K2))
    rep = json.load(open(V2 / "out" / f"compare-{CURRENT_V2}-repeat.json"))
    v2_tokens = sum(v for k, v in led["by_pass"].items() if k.startswith("v2:"))
    ed2["meta"] = {
        "key": "v2", "label": "v2", "title": f"v2: {K2} regions tuned by seven reader personas",
        "model": dict(models2), "instruction": CB2.VERSIONS[CURRENT_V2]["instruction"], "none_desc": CB2.VERSIONS[CURRENT_V2]["none"][1],
        "written": "Claude rewrote the v1 codebook after seven adversarial reader personas critiqued it, then tested the changes on a pilot sample before asking about every item.",
        "cost_all_pass": round(led["by_pass"][f"v2:{CURRENT_V2}:all"] * PRICE, 4), "tokens_all_pass": led["by_pass"][f"v2:{CURRENT_V2}:all"],
        "cost_edition": round(v2_tokens * PRICE, 4),
        "repeat_top1": rep["top1_same"], "repeat_n": rep["n"], "repeat_ari": rep["ari"],
        "twin_top_same": sum(int(np.argmax(P2[t]) == np.argmax(P2[items[t]["twin_of"]])) for t in S.twins),
        "version": CURRENT_V2,
    }

    # ---------------- v1 against v2 ----------------
    K1 = A1["K"]
    vx = np.zeros((K1 + 1, K2 + 1), int)
    for k in range(N):
        vx[A1["top"][k], A2["top"][k]] += 1
    assert int(vx.sum()) == N
    bx = np.zeros((len(BANDS), len(BANDS)), int)   # band in v1 -> band in v2
    for k in range(N):
        bx[BANDS.index(A1["band"][k]), BANDS.index(A2["band"][k])] += 1
    # each v2 region's main v1 source (by works on top), and each v1 region's main v2 destination
    src = [int(np.argmax(vx[:, j])) for j in range(K2)]
    dst = [int(np.argmax(vx[i, :])) for i in range(K1 + 1)]
    pilots = []
    for ver in PILOTS:
        p = V2 / "out" / f"compare-{ver}-pilot.json"
        if p.exists():
            c = json.load(open(p))
            pilots.append({"ver": ver, "k": len(CB2.VERSIONS[ver]["regions"]), "n": c["v1"]["n"], "v1": c["v1"]["share"], "v2": c["v2"]["share"],
                           "nohome_n": c["nohome_v1"]["n"], "nohome_v2": c["nohome_v1"]["v2_bands"]})
    personas = json.load(open(V2 / "personas" / "summary.json"))
    compare = {"cross": vx.tolist(), "bands": bx.tolist(), "src": src, "dst": dst, "pilots": pilots, "personas": personas,
               "spend": {"ledger": led["cost_usd"], "v1": round(v1_tokens * PRICE, 4), "v2": round(v2_tokens * PRICE, 4),
                         "cap": 6.0, "calls": led["calls"]}}

    # ---------------- dots for the page (shared) ----------------
    titles, srcs, src_ix, dates, upfx, usfx = [], [], {}, [], [], []
    for i in S.dot_ids:
        it = items[i]
        t = it["title"]
        if it["lens"] == "yc" and it.get("one_liner"):
            t = f"{t}: {it['one_liner']}"
        t = AB.clean_title(t)
        if len(t) > 150:
            t = t[:147].rstrip() + "..."
        titles.append(t)
        lab = AB.yc_name(it["source_label"]) if it["lens"] == "yc" else it["source_label"]
        if lab not in src_ix:
            src_ix[lab] = len(srcs)
            srcs.append(lab)
        dates.append(it["date"] or it["month"])
        a, b = AB.split_url(it["url"])
        upfx.append(a); usfx.append(b)
    twin_ix = {items[t]["twin_of"]: t for t in S.twins}
    dots = {
        "id": S.dot_ids, "x": [int(round(v * 10000)) for v in S.X], "y": [int(round(v * 10000)) for v in S.Y],
        "t": titles, "s": [src_ix[AB.yc_name(items[i]["source_label"]) if items[i]["lens"] == "yc" else items[i]["source_label"]] for i in S.dot_ids],
        "d": dates, "up": upfx, "u": usfx, "st": S.ST.tolist(), "or": S.OLD_R.tolist(),
        "tw": [1 if i in twin_ix else 0 for i in S.dot_ids],
    }
    old = []
    for rg in S.regs:
        sel = S.OLD_R == rg["id"]
        nw = int(sel.sum())
        hn = int((sel & (S.ST == STREAMS.index("news"))).sum())
        nm = S.names["regions"][str(rg["id"])]
        old.append({"code": str(rg["id"] + 1), "name": nm["name"], "line": nm["line"], "n": nw, "hn": hn,
                    "hn_share": round(hn / nw, 4), "raw": S.mix(sel)[0]})
    hn_old = max(range(14), key=lambda r: old[r]["hn_share"])
    meta = {
        "thresholds": {"clear": CLEAR, "split2": SPLIT2, "low": LOW}, "items": len(items), "dots": N, "twins": len(S.twins),
        "cost_total": led["cost_usd"], "calls_total": led["calls"],
        "names_by": "Claude (Opus 5.5), 3 Dec 2026, for the full-text map (corpus/work/names-map.json)",
        "layout": S.m["meta"]["layout"], "grid": {"n": G, "pad": PAD, "sigma": SIGMA}, "hn_old": hn_old,
    }
    data = {
        "meta": meta, "bands": BANDS, "streams": STREAM_LABEL, "current": "v2", "ed": {"v2": ed2, "v1": ed1},
        "compare": compare, "old": old, "dots": dots, "sources": srcs, "url_prefixes": AB.URL_PREFIXES,
    }
    s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (HERE / "data.json").write_text(s)
    ASM.build(str(HERE))
    size = (HERE / "index.html").stat().st_size
    assert size < PAGE_MAX, size
    print(f"data.json {len(s.encode()) / 1e6:.2f} MB, index.html {size / 1e6:.2f} MB; {len(items)} items, {N} dots "
          f"({len(S.twins)} preprints on their paper)")
    for key, ed in (("v1", ed1), ("v2", ed2)):
        h = ed["head"]
        print(key, {b: f"{h[b]} ({100 * h[b] / N:.1f}%)" for b in BANDS}, "top<0.5", h["top_lt_05"])
    print("ledger", led["cost_usd"], "v2 spend", compare["spend"]["v2"])


if __name__ == "__main__":
    main()
