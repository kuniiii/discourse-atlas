#!/usr/bin/env python3
"""Sketch D, Core and Fringe: which map clusters both sides carry, and which only one side carries.

  .venv/bin/python sketches/e-core-fringe/build.py [--diag]

Reads   corpus/items.jsonl, corpus/counts.json, corpus/map.json, corpus/phrases.json, corpus/item_phrases.json,
        corpus/work/names-map.json (cluster names, written by a model),
        corpus/work/emb-bge-base-en-v1.5-short.npy + emb-ids.json (the map's own space, centred per lens on the
        fitted items exactly as scripts/corpus/build_map.py --centre does)
Writes  sketches/e-core-fringe/data.json

What it computes
- Two sides. Builders: talks, YC companies, podcasts and Hacker News. Research: venue papers and arXiv preprints.
  Every count that pools sources uses the corpus's pool_weight (corpus/README.md, "Size cap"): an arXiv paper or a
  Hacker News story counts 1,500 / its stream's size, an arXiv preprint of a venue paper counts 0 (its venue paper
  counts once), every other item 1. So each of the two big streams weighs as much as the talks, and stream size
  does not decide which side carries a cluster.
- Per cluster (the 64 map clusters): b = weighted builder items, r = weighted papers. Each side is measured against
  its own weighted size: the paper rate r/R and the builder rate b/B. ratio = (r/R) / (b/B).
- Rings. Centre: 1/2 <= ratio <= 2 (each side carries the cluster at least half as often as the other).
  Middle ring: ratio < 1/2 (mostly builders). Outer ring: ratio > 2 (mostly research).
- Near the line: a 90% interval for the log rate ratio that crosses 1/2 or 2. Weighted counts get their own variance
  (sum of squared weights, delta method: var log r = (sum w^2 + .5) / (r + .5)^2, which is 1/(r + .5) when every
  weight is 1); side totals are treated as fixed. Such a cluster could sit in the next ring with other counts.
- By year: the same ratio for 2025 and for 2026 (to 30 Nov) against each side's weighted size that year, with its
  90% interval, and whether the two years differ beyond chance (z on the difference of the log ratios, 90%). Each
  side keeps its whole-window mix of streams in both years (direct standardisation), so a year with more talks does
  not move a cluster by itself. A year's ratio is shown only with 30+ items in the cluster that year. Years, not
  quarters: venue papers arrive once a year and talks in conference bursts.
- Placement. Angle: the cluster's direction from the centre of the 2D map (y up), so map neighbours stay near each
  other. Radius: inside its ring, further out the more one-sided it is (|log2 ratio| from 1 to 5). A collision pass
  then pushes circles apart inside their ring. Circle area: weighted items (the pooled size).
- The fringe for a pick. Fringe papers: every research paper in an outer-ring cluster, venue paper or arXiv
  preprint, except a preprint of a venue paper (its venue paper stands for it, with the preprint link). For every
  builder item, its K nearest fringe papers by cosine in the embedding space (bge-base, one line per item, centred
  per lens), kept only at FLOOR or above. The page sums, for each fringe paper, weight x similarity from every
  picked builder item that has it among its K nearest (a Hacker News story weighs its pool_weight), and ranks by
  that sum.
- Checks: corpus totals, lenses and streams equal counts.json; lens counts per cluster recomputed from the items
  equal map.json; arXiv and Hacker News each weigh 1,500; no two circles overlap; for every builder item whose
  nearest paper (map.json nn_other) is a fringe paper, that paper is among its K.
  --diag prints the fringe for four picks next to the simplest alternative (map.json nn_other, 3 papers per item).
- Phrase search: kept phrases (types topic, product, method, org) with a weighted count of 3 or more among
  builder items, and their builder items.
"""
import collections, json, math, pathlib, re, sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
C = ROOT / "corpus"
W = C / "work"
BUILDER = ("talks", "yc", "podcasts", "news")
SHORT = {"talks": "talk", "research": "research", "news": "news", "yc": "yc", "podcasts": "pod"}
CAP = 1500  # the corpus's size cap for arXiv and Hacker News in pooled views
CORE_LO, CORE_HI = 0.5, 2.0
Z90 = 1.645
K = 10
FLOOR = 0.30  # a link counts only at this cosine or above (checked in --diag: share of builder-paper pairs above it)
PHRASE_MIN_BUILDERS = 3  # weighted
YEARS = ("2025", "2026")
MIN_YEAR_ITEMS = 30  # a cluster's ratio for one year is shown only with this many items in it that year
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000026FF\U00002700-\U000027BF\U0001F000-\U0001F2FF️]")

# drawing frame, in SVG units (the page scales it)
SIZE = 820
CX = CY = SIZE / 2
BANDS = {"core": (0, 158), "builders": (180, 290), "research": (312, 404)}
K_RAD = 1.95  # circle radius = K_RAD * sqrt(weighted n)


def clean(s, n=None):
    s = EMOJI.sub("", s or "").strip()
    s = re.sub(r"\s{2,}", " ", s)
    if n and len(s) > n:
        s = s[: n - 1].rstrip(" ,.;:-") + "…"
    return s


def stream(it):
    """The source a count belongs to: the four builder lenses, and research split into venue papers and arXiv."""
    if it["lens"] == "research":
        return "arxiv" if it.get("source_label") == "arXiv" else "venue"
    return SHORT[it["lens"]]


def log_ratio(r, qr, R, b, qb, B):
    """Log rate ratio (r/R)/(b/B) with 0.5 added to each weighted count, and its standard error from the weights."""
    lr = math.log((r + .5) / R) - math.log((b + .5) / B)
    se = math.sqrt((qr + .5) / (r + .5) ** 2 + (qb + .5) / (b + .5) ** 2)
    return lr, se


def zone_of_ratio(ratio):
    if ratio is None:
        return "research"
    return "core" if CORE_LO <= ratio <= CORE_HI else ("builders" if ratio < CORE_LO else "research")


def main():
    diag = "--diag" in sys.argv
    items = [json.loads(l) for l in open(C / "items.jsonl")]
    M = json.load(open(C / "map.json"))
    names = json.load(open(W / "names-map.json"))
    counts = json.load(open(C / "counts.json"))
    mi = {r["id"]: r for r in M["items"]}
    clusters = sorted((c for c in M["clusters"] if c["level"] == "cluster"), key=lambda c: c["id"])

    # ---- checks against counts.json (the corpus's own table) ----
    tot = collections.Counter(it["lens"] for it in items)
    assert len(items) == counts["total"], (len(items), counts["total"])
    assert dict(tot) == counts["lens"], (tot, counts["lens"])
    rows = counts["rows"]
    n_arxiv = rows["research|arXiv cs.HC|preprint"]["n"]
    n_hn = rows["news|Hacker News"]["n"]
    n_venue = sum(v["n"] for k, v in rows.items() if k.startswith("research|") and not k.endswith("|preprint"))
    st = collections.Counter(stream(it) for it in items)
    assert st["arxiv"] == n_arxiv and st["venue"] == n_venue and st["news"] == n_hn == tot["news"], (st, n_arxiv, n_venue, n_hn)
    assert len(clusters) == 64 and len(M["items"]) == len(items)
    assert all(it["id"] in mi for it in items)

    w = np.array([float(it["pool_weight"]) for it in items])
    ids = {it["id"] for it in items}
    twins = [it for it in items if it.get("twin_of")]
    assert all(it["twin_of"] in ids and float(it["pool_weight"]) == 0 for it in twins)
    for s_ in ("arxiv", "news"):
        sw = sum(float(it["pool_weight"]) for it in items if stream(it) == s_)
        assert abs(sw - CAP) < 1, (s_, sw)
    assert all(float(it["pool_weight"]) == 1 for it in items if stream(it) not in ("arxiv", "news"))

    # side totals, weighted (rule 2) and raw (shown)
    is_b = np.array([it["lens"] in BUILDER for it in items])
    B, R = float(w[is_b].sum()), float(w[~is_b].sum())
    year = np.array([(it.get("date") or it.get("month") or "")[:4] for it in items])
    assert set(year) <= set(YEARS), set(year) - set(YEARS)
    BY = {y: float(w[is_b & (year == y)].sum()) for y in YEARS}
    RY = {y: float(w[~is_b & (year == y)].sum()) for y in YEARS}

    # recount per cluster from the items and check against map.json's own counts (its n counts every item, its
    # lens counts leave preprints of venue papers out)
    item_cluster = [mi[it["id"]]["cluster"] for it in items]
    per = collections.defaultdict(collections.Counter)
    n_all = collections.Counter(item_cluster)
    for it, c in zip(items, item_cluster):
        if not it.get("twin_of"):
            per[c][it["lens"]] += 1
    for c in clusters:
        assert dict(per[c["id"]]) == c["lens"] and n_all[c["id"]] == c["n"], c["id"]
    # weighted sums per cluster: by stream, by side and year, and squared weights for the variance
    wsum = collections.defaultdict(collections.Counter)   # cluster -> stream -> sum w
    raw = collections.defaultdict(collections.Counter)    # cluster -> stream -> items (twins left out)
    side = collections.defaultdict(lambda: collections.defaultdict(float))  # cluster -> (side, year|all, w|q) -> value
    stream_tot, stream_year = collections.Counter(), collections.Counter()
    for i, it in enumerate(items):
        stream_tot[stream(it)] += w[i]
        stream_year[(stream(it), year[i])] += w[i]
    # by year, each side keeps its whole-window mix of streams (direct standardisation): talks are 28% of the
    # 2025 builders and 38% of the 2026 builders, so without this a cluster carried by YC would seem to lose builders
    # in 2026 only because more talks came in. An item's yearly weight: w * (its stream's share of its side over the
    # window) * (its side's weighted size that year) / (its stream's weighted size that year).
    ywt = np.zeros(len(items))
    for i, it in enumerate(items):
        s_, y = stream(it), year[i]
        side_tot, side_y = (B, BY[y]) if is_b[i] else (R, RY[y])
        ywt[i] = w[i] * (stream_tot[s_] / side_tot) * side_y / stream_year[(s_, y)]
    nyear = collections.Counter()  # cluster, year -> items (preprints of venue papers left out)
    for i, it in enumerate(items):
        c, s_, wi = item_cluster[i], stream(it), w[i]
        sd = "b" if is_b[i] else "r"
        wsum[c][s_] += wi
        if not it.get("twin_of"):
            raw[c][s_] += 1
            nyear[(c, year[i])] += 1
        side[c][(sd, "all", "w")] += wi
        side[c][(sd, "all", "q")] += wi * wi
        side[c][(sd, year[i], "w")] += ywt[i]
        side[c][(sd, year[i], "q")] += ywt[i] ** 2
    for y in YEARS:  # the standardised weights keep each side's yearly size
        assert abs(sum(ywt[i] for i in range(len(items)) if is_b[i] and year[i] == y) - BY[y]) < 1e-6 * BY[y]

    # ---- rings ----
    allxy = np.array([[mi[it["id"]]["x"], mi[it["id"]]["y"]] for it in items])
    mcx, mcy = np.average(allxy, axis=0, weights=np.maximum(w, 0))  # the map's centre, pooled like everything else
    out_clusters = []
    for c in clusters:
        S_ = side[c["id"]]
        b, qb, r, qr = S_[("b", "all", "w")], S_[("b", "all", "q")], S_[("r", "all", "w")], S_[("r", "all", "q")]
        ratio = (r / R) / (b / B) if b else None  # None = no builder item at all
        lr, se = log_ratio(r, qr, R, b, qb, B)
        lo, hi = math.exp(lr - Z90 * se), math.exp(lr + Z90 * se)
        zone = zone_of_ratio(ratio)
        near = (lo < CORE_LO < hi) or (lo < CORE_HI < hi)
        by_year = {}
        for y in YEARS:
            by, qby, ry, qry = S_[("b", y, "w")], S_[("b", y, "q")], S_[("r", y, "w")], S_[("r", y, "q")]
            lry, sey = log_ratio(ry, qry, RY[y], by, qby, BY[y])
            rat = (ry / RY[y]) / (by / BY[y]) if by else None
            by_year[y] = {"n": nyear[(c["id"], y)], "b": round(by, 1), "r": round(ry, 1),
                          "ratio": None if rat is None else round(rat, 3),
                          "lo": round(math.exp(lry - Z90 * sey), 3), "hi": round(math.exp(lry + Z90 * sey), 3),
                          "zone": zone_of_ratio(rat), "_lr": lry, "_se": sey}
        a_, b_ = by_year["2025"], by_year["2026"]
        zdiff = (b_["_lr"] - a_["_lr"]) / math.hypot(a_["_se"], b_["_se"])
        # moved: a different ring in 2026 than in 2025, a difference beyond chance at 90%, and 30+ items each year
        moved = a_["zone"] != b_["zone"] and abs(zdiff) > Z90 and min(a_["n"], b_["n"]) >= MIN_YEAR_ITEMS
        for y in YEARS:
            del by_year[y]["_lr"], by_year[y]["_se"]
        ang = math.atan2(c["y"] - mcy, c["x"] - mcx)  # y up on the page: drawn as (cos, -sin)
        nm = names["clusters"][str(c["id"])]
        nw = b + r
        out_clusters.append({
            "id": c["id"], "n": c["n"], "nw": round(nw, 1), "name": nm["name"], "line": nm.get("line", ""),
            "region": names["regions"][str(c["parent"])]["name"],
            "mix": {k: round(v, 1) for k, v in wsum[c["id"]].items() if v > 0},
            "raw": dict(raw[c["id"]]), "twins": c["n"] - sum(per[c["id"]].values()),
            "b": round(b, 1), "r": round(r, 1),
            "ratio": None if ratio is None else round(ratio, 3), "lo": round(lo, 3), "hi": round(hi, 3),
            "zone": zone, "near": near, "ang": ang, "l2": lr / math.log(2),
            "years": by_year, "zdiff": round(zdiff, 2), "moved": moved,
            "phrases": [p["key"] for p in c["phrases"][:6]],
        })

    # ---- placement: angle from the map, radius by ring and strength, then a collision pass ----
    pos = {}
    for c in out_clusters:
        lo_b, hi_b = BANDS[c["zone"]]
        rad = K_RAD * math.sqrt(c["nw"])
        strength = abs(c["l2"])
        if c["zone"] == "core":
            t = min(strength, 1.0)
            rr = 20 + t * (hi_b - 30)
        else:
            t = min(max((strength - 1) / 4, 0), 1)
            rr = lo_b + rad + t * (hi_b - lo_b - 2 * rad)
        c["rad"] = rad
        c["tr"] = rr
        pos[c["id"]] = np.array([rr * math.cos(c["ang"]), -rr * math.sin(c["ang"])])
    byid = {c["id"]: c for c in out_clusters}
    cids = [c["id"] for c in out_clusters]
    for step in range(3000):
        moved_px = 0.0
        for i in range(len(cids)):
            a = byid[cids[i]]
            for j in range(i + 1, len(cids)):
                bb = byid[cids[j]]
                d = pos[cids[j]] - pos[cids[i]]
                dist = float(np.hypot(*d)) or 1e-6
                need = a["rad"] + bb["rad"] + 4
                if dist < need:
                    push = (need - dist) / 2 * d / dist
                    pos[cids[i]] -= push
                    pos[cids[j]] += push
                    moved_px += need - dist
        for cid in cids:
            c = byid[cid]
            p = pos[cid]
            # gentle pull toward the target angle (keeps map neighbours near) and target radius
            tgt = np.array([c["tr"] * math.cos(c["ang"]), -c["tr"] * math.sin(c["ang"])])
            p += 0.012 * (tgt - p)
            rr = float(np.hypot(*p)) or 1e-6
            lo_b, hi_b = BANDS[c["zone"]]
            mn = 0 if c["zone"] == "core" else lo_b + c["rad"]
            mx = hi_b - c["rad"] * (0.35 if c["zone"] == "core" else 1)
            if rr < mn:
                p *= mn / rr
            elif rr > mx:
                p *= mx / rr
        if moved_px < 0.01 and step > 50:
            break
    overlaps = 0
    for i in range(len(cids)):
        for j in range(i + 1, len(cids)):
            if np.hypot(*(pos[cids[i]] - pos[cids[j]])) < byid[cids[i]]["rad"] + byid[cids[j]]["rad"]:
                overlaps += 1
    assert overlaps == 0, f"{overlaps} circles overlap"
    for c in out_clusters:
        p = pos[c["id"]]
        c["x"], c["y"] = round(CX + float(p[0]), 1), round(CY + float(p[1]), 1)
        c["rad"] = round(c["rad"], 1)
        drift = (math.degrees(math.atan2(-p[1], p[0]) - c["ang"]) + 540) % 360 - 180
        c["drift"] = round(drift, 1)
        del c["tr"]
        c["ang"] = round(math.degrees(c["ang"]), 1)
        c["l2"] = round(c["l2"], 2)

    # where to write each ring's label: a free spot inside its ring, as close as possible to its members' mean angle
    def label_spot(zone, w_=118, h=16):
        mem = [c for c in out_clusters if c["zone"] == zone]
        mx = sum(math.cos(math.radians(c["ang"])) * c["nw"] for c in mem)
        my = sum(math.sin(math.radians(c["ang"])) * c["nw"] for c in mem)
        mean_a = math.degrees(math.atan2(my, mx))
        lo_b, hi_b = BANDS[zone]
        best = None
        for a in range(0, 360, 2):
            for rr in range(int(max(lo_b, 24)), int(hi_b), 4):
                th = math.radians(a)
                px, py = CX + rr * math.cos(th), CY - rr * math.sin(th)
                if not (w_ / 2 + 4 < px < SIZE - w_ / 2 - 4 and h < py < SIZE - h):
                    continue
                pts = [(px + dx, py + dy) for dx in (-w_ / 2, -w_ / 4, 0, w_ / 4, w_ / 2) for dy in (-h / 2, h / 2)]
                gap = min(math.hypot(qx - c["x"], qy - c["y"]) - c["rad"] for c in out_clusters for qx, qy in pts)
                if gap < 6:
                    continue
                da = abs((a - mean_a + 540) % 360 - 180)
                score = da + abs(rr - (lo_b + hi_b) / 2) * 0.05
                if best is None or score < best[0]:
                    best = (score, round(px, 1), round(py, 1))
        return {"x": best[1], "y": best[2]}
    ring_labels = {z: label_spot(z) for z in BANDS}

    zone_of = {c["id"]: c["zone"] for c in out_clusters}

    # ---- the fringe: K nearest fringe papers for every builder item, in the map's own space ----
    E = np.load(W / "emb-bge-base-en-v1.5-short.npy").astype(np.float32)
    eids = json.load(open(W / "emb-ids.json"))
    row = {i: n for n, i in enumerate(eids)}
    E = E[[row[it["id"]] for it in items]]
    lens = np.array([it["lens"] for it in items])
    fit = np.array([bool(it.get("in_fit")) for it in items])
    for L in set(lens):
        E[lens == L] -= E[(lens == L) & fit].mean(0)  # centred on the fitted items, as build_map.py --centre
    E /= np.linalg.norm(E, axis=1, keepdims=True)

    bidx = [i for i, it in enumerate(items) if it["lens"] in BUILDER]
    fidx = [i for i, it in enumerate(items)
            if it["lens"] == "research" and zone_of[item_cluster[i]] == "research" and not it.get("twin_of")]
    assert len(bidx) == sum(tot[l] for l in BUILDER)
    EF = E[fidx]
    top = np.zeros((len(bidx), K), dtype=np.int64)
    topv = np.zeros((len(bidx), K), dtype=np.float32)
    n_above = 0
    for a in range(0, len(bidx), 1000):  # in chunks, to keep memory low
        S = E[bidx[a:a + 1000]] @ EF.T
        n_above += int((S >= FLOOR).sum())
        t = np.argpartition(-S, K, axis=1)[:, :K]
        v = np.take_along_axis(S, t, axis=1)
        o = np.argsort(-v, axis=1)
        top[a:a + len(S)] = np.take_along_axis(t, o, axis=1)
        topv[a:a + len(S)] = np.take_along_axis(v, o, axis=1)
    del E, EF, S
    above = n_above / (len(bidx) * len(fidx))  # share of all builder-paper pairs at or above the floor
    nbr = []
    for row_i in range(len(bidx)):
        nbr.append([x for j, v in zip(top[row_i], topv[row_i]) if v >= FLOOR for x in (int(j), int(round(float(v) * 100)))])
    indeg = collections.Counter(nb[t] for nb in nbr for t in range(0, len(nb), 2))
    with_link = sum(1 for nb in nbr if nb)
    with_link_by = collections.Counter(SHORT[items[i]["lens"]] for n, i in enumerate(bidx) if nbr[n])

    # cross-check with map.json nn_other (which also leaves preprints of venue papers out): when a builder item's
    # nearest research paper is a fringe paper, it must be among the item's K nearest fringe papers
    fset = {items[i]["id"] for i in fidx}
    fpos = {items[i]["id"]: n for n, i in enumerate(fidx)}
    agree = tot_chk = 0
    for r_i, i in enumerate(bidx):
        first = mi[items[i]["id"]]["nn_other"].get("research", [None])[0]
        if first in fset:
            tot_chk += 1
            agree += fpos[first] in set(top[r_i].tolist())
    assert tot_chk > 100 and agree / tot_chk > 0.95, (agree, tot_chk)

    # keep only the fringe papers some builder item reaches (the page can show no other); renumber
    keep = sorted(indeg)
    renum = {j: n for n, j in enumerate(keep)}
    nbr = [[renum[nb[t]] if t % 2 == 0 else nb[t] for t in range(len(nb))] for nb in nbr]
    fstream = collections.Counter(stream(items[fidx[j]]) for j in keep)

    # ---- payload ----
    def bitem(i):
        it = items[i]
        t = clean(it["title"], 110)
        if it["lens"] == "yc" and it.get("one_liner"):
            t = clean(f'{it["title"]}: {it["one_liner"]}', 110)
        return [it["id"], SHORT[it["lens"]], t, it["url"], it.get("date") or it.get("month") or "",
                it.get("source_label") or "", item_cluster[i]]

    def fitem(i):
        it = items[i]
        return [it["id"], clean(it["title"], 160), it["url"], it.get("date") or "", it.get("source_label") or "",
                item_cluster[i], it.get("cites"), 1 if it.get("ai") else 0, it.get("preprint_url") or ""]

    # phrases: kept, with a weighted count of 3 or more among builder items
    P = json.load(open(C / "phrases.json"))["phrases"]
    ip = json.load(open(C / "item_phrases.json"))
    bpos = {items[i]["id"]: n for n, i in enumerate(bidx)}
    bw = [float(w[i]) for i in bidx]
    ph_items = collections.defaultdict(list)
    for iid, keys in ip.items():
        if iid in bpos:
            for k in keys:
                ph_items[k].append(bpos[iid])
    phrases = []
    for p in P:
        if not p.get("keep") or p.get("type") not in ("topic", "product", "method", "org"):
            continue
        its = sorted(set(ph_items.get(p["key"], [])))
        if sum(bw[n] for n in its) < PHRASE_MIN_BUILDERS:
            continue
        phrases.append([p["display"], p.get("head_parent") or "", its])
    phrases.sort(key=lambda x: -len(x[2]))

    start = 17  # "Coding, browser and computer-use agents" (names-map.json, 2 Dec 2026)
    assert zone_of[start] != "research"
    lens_w = {SHORT[it["lens"]]: float(it["pool_weight"]) for it in items if it["lens"] in BUILDER}
    data = {
        "made": "sketches/e-core-fringe/build.py, 2 Dec 2026, from corpus/ (final corpus, 16,967 items)",
        "size": SIZE, "bands": BANDS, "ring_labels": ring_labels,
        "totals": {"B": round(B, 1), "R": round(R, 1), "lens": {SHORT[k]: v for k, v in tot.items()}, "items": len(items),
                   "streams": dict(st), "stream_w": {k: round(v, 1) for k, v in stream_tot.items()},
                   "twins": len(twins), "cap": CAP, "bw": {k: round(v, 4) for k, v in lens_w.items()},
                   "years": {y: {"B": round(BY[y], 1), "R": round(RY[y], 1),
                                 "mix": {s_: round(stream_year[(s_, y)], 1) for s_ in stream_tot}} for y in YEARS},
                   "min_year_items": MIN_YEAR_ITEMS,
                   "not_ai": {SHORT[k]: v for k, v in collections.Counter(it["lens"] for it in items if not it.get("ai")).items()},
                   "hn_recall": 0.87},
        "rule": {"lo": CORE_LO, "hi": CORE_HI, "z": Z90, "k": K, "floor": FLOOR,
                 "above": round(above, 4), "with_link": with_link, "with_link_by": dict(with_link_by)},
        "names_by": names.get("made_by", ""),
        "clusters": out_clusters,
        "builders": [bitem(i) for i in bidx],
        "fringe": [fitem(fidx[j]) for j in keep],
        "nbr": nbr,
        "phrases": phrases,
        "start": {"clusters": [start], "phrase": None},
        "check": {"overlaps": overlaps, "nn_other_agree": [agree, tot_chk],
                  "fringe_papers": len(fidx), "fringe_reached": len(indeg), "fringe_reached_by": dict(fstream),
                  "max_indegree": max(indeg.values()), "median_indegree": sorted(indeg.values())[len(indeg) // 2]},
    }
    s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    (HERE / "data.json").write_text(s)
    z = collections.Counter(c["zone"] for c in out_clusters)
    print(f"data.json {len(s.encode())/1e6:.2f} MB; B {B:.0f}, R {R:.0f}; zones {dict(z)}; "
          f"near the line {sum(c['near'] for c in out_clusters)}; moved by year {sum(c['moved'] for c in out_clusters)}; "
          f"overlaps {overlaps}; max drift {max(abs(c['drift']) for c in out_clusters):.0f} deg; "
          f"fringe papers {len(fidx)}, reached {len(indeg)} {dict(fstream)}, max indegree {max(indeg.values())}; "
          f"nn_other agree {agree}/{tot_chk}; phrases {len(phrases)}; builder items linked {with_link}/{len(bidx)}")

    if diag:
        print(f"floor {FLOOR}: {above:.4f} of pairs at or above; linked by source {dict(with_link_by)}")
        print("hubs:", [(items[fidx[j]]["title"][:50], v) for j, v in indeg.most_common(5)])
        for c in sorted(out_clusters, key=lambda c: c["drift"]):
            if abs(c["drift"]) > 30:
                print(f"  drift {c['drift']:6.1f} c{c['id']} {c['zone']} {c['name']}")
        for c in out_clusters:
            if c["moved"]:
                y = c["years"]
                print(f"  moved c{c['id']} {c['name']}: 2025 {y['2025']['ratio']} {y['2025']['zone']}, "
                      f"2026 {y['2026']['ratio']} {y['2026']['zone']} (z {c['zdiff']})")
        for c in sorted(out_clusters, key=lambda c: c["l2"]):
            print(f"  c{c['id']:<3} {c['zone']:<9} {'near' if c['near'] else '    '} ratio {c['ratio']} "
                  f"nw {c['nw']:<6} {c['name']}")
        # robustness: the rings counted on the capped set only (in_fit, the map's own sample), and with no weights
        for label, wt in (("in_fit only", np.array([1.0 if it.get("in_fit") else 0.0 for it in items])),
                          ("no weights (twins once)", np.array([0.0 if it.get("twin_of") else 1.0 for it in items]))):
            Bx, Rx = wt[is_b].sum(), wt[~is_b].sum()
            bx, rx = collections.Counter(), collections.Counter()
            for i in range(len(items)):
                (bx if is_b[i] else rx)[item_cluster[i]] += wt[i]
            zx = {c["id"]: zone_of_ratio((rx[c["id"]] / Rx) / (bx[c["id"]] / Bx) if bx[c["id"]] else None) for c in out_clusters}
            diff = [(c["id"], c["zone"], zx[c["id"]]) for c in out_clusters if zx[c["id"]] != c["zone"]]
            print(f"  rings with {label}: {collections.Counter(zx.values())}; {len(diff)} clusters change ring: {diff}")
        inv = {renum[j]: j for j in keep}
        for cl_ in (start, 16, 8, 14):  # representative picks
            pick = [n for n, i in enumerate(bidx) if item_cluster[i] == cl_]
            score = collections.Counter(); votes = collections.Counter()
            for n in pick:
                nb = nbr[n]
                for t in range(0, len(nb), 2):
                    j = nb[t]; score[j] += bw[n] * nb[t + 1] / 100; votes[j] += 1
            print(f"\npick cluster {cl_} ({byid[cl_]['name']}): {len(pick)} builder items, {len(score)} papers reached")
            for j, s_ in score.most_common(10):
                it = items[fidx[inv[j]]]
                print(f"  {s_:5.2f} v{votes[j]:<3} in{indeg[inv[j]]:<4} c{item_cluster[fidx[inv[j]]]:<3} "
                      f"{it['source_label']:<8} {it['date'][:7]} {it['title'][:80]}")
            top10 = collections.Counter(stream(items[fidx[inv[j]]]) for j, _ in score.most_common(10))
            print(f"  top 10 by stream: {dict(top10)}")
            # the simplest alternative: map.json nn_other research of the picked items, kept when in a fringe cluster
            alt = collections.Counter()
            for n in pick:
                for rid in mi[items[bidx[n]]["id"]]["nn_other"].get("research", []):
                    if rid in fset:
                        alt[rid] += 1
            print(f"  alternative (map nn_other, 3 per item, fringe only): {sum(alt.values())} hits, {len(alt)} papers")


if __name__ == "__main__":
    main()
