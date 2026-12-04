"""Recompute every number and every data-derived piece of copy that the round 2 boards show.

Usage: .venv/bin/python design/round-2/build_numbers.py
Writes design/round-2/numbers.json: {key: {"value": raw, "shown": text on the board, "code": how it was computed}}.
build_boards.py reads only this file for numbers, so a number on a board is a number here.
"""
import collections, json, math, pathlib, sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lib  # noqa: E402
import render as RD  # noqa: E402  (shared helpers: region_phrases, multiword_change, windows)

N = {}


def put(key, value, shown, code):
    N[key] = {"value": value, "shown": shown, "code": code}


def pct(x, d=1):
    return f"{x * 100:.{d}f}%"


def item_row(D, k):
    it = D["items"][D["ids"][k]]
    sig, unit = lib.signal(it)
    return {"title": D["titles"][k], "source": D["sources"][D["src"][k]], "stream": lib.STREAM_LABEL[D["ST"][k]],
            "date": D["dates"][k], "url": it["url"], "id": D["ids"][k],
            "signal": f"{sig:,} {unit}" if sig else ""}


def main():
    D = lib.load(); keep, per = lib.phrases()
    K, Nw = D["K"], D["N"]
    cb = D["cb"]
    W, M, R, ST = D["W"], D["M"], D["R"], D["ST"]

    # ---------------- corpus size
    put("items", len(D["items"]), f"{len(D['items']):,}", "len(corpus/items.jsonl)")
    put("works", Nw, f"{Nw:,}", "dots in the codebook build: one per work, a preprint sits on its venue paper")
    tw = sum(1 for it in D["items"].values() if it.get("twin_of"))
    put("twins", tw, f"{tw:,}", "items with twin_of (arXiv preprints of venue papers)")
    put("regions", K, str(K), "len(codebook regions)")
    put("months", int(M.max()) + 1, str(int(M.max()) + 1), "months Jan 2025 .. Nov 2026 present in the works")
    for s in range(6):
        n = int((ST == s).sum())
        put(f"stream_{lib.STREAMS[s]}", n, f"{n:,}", f"works with stream == {lib.STREAMS[s]}")
    nkeep = len(keep)
    nmulti = sum(1 for p in keep.values() if p["words"] >= 2)
    put("phrases_kept", nkeep, f"{nkeep:,}", "corpus/phrases.json keep == true")
    put("phrases_multi", nmulti, f"{nmulti:,}", "kept phrases of two or more words")
    cur = json.load(open(lib.C / "currents.json"))
    ncur = len(cur["communities"])
    if ncur:
        put("currents", ncur, str(ncur), "len(corpus/currents.json communities)")
    page = lib.ROOT / "atlas" / "index.html"
    put("page_mb", page.stat().st_size, f"{page.stat().st_size / 1e6:.2f} MB", "size of atlas/index.html on disk")
    dj = lib.ROOT / "atlas" / "data.json"
    put("data_mb", dj.stat().st_size, f"{dj.stat().st_size / 1e6:.2f} MB", "size of atlas/data.json on disk")

    # ---------------- bands (Jev membership, codebook v1)
    band = D["band"]
    c = collections.Counter(band.tolist())
    for b, name in enumerate(lib.BANDS):
        put(f"band_{name}", c[b], f"{c[b]:,}", f"works in band {name} (codebook rule: clear p>=0.7, split top two>=0.8, nohome top<0.5, none on top)")
        put(f"band_{name}_pct", c[b] / Nw, pct(c[b] / Nw), f"band {name} / works")
    nh = c[3] + c[4]
    put("band_nohome_all", nh, f"{nh:,}", "no clear home: band nohome + band none")
    put("band_nohome_all_pct", nh / Nw, pct(nh / Nw), "no clear home / works")
    put("repeat_top1", cb["meta"]["repeat_top1"], pct(cb["meta"]["repeat_top1"]), "codebook meta: same top region when Jev is asked again (300 items)")
    put("jev_cost", cb["meta"]["cost_total"], f"${cb['meta']['cost_total']:.2f}", "codebook meta: cost of the whole Jev study")

    # ---------------- regions
    rec = (M >= RD.REC[0]) & (M <= RD.REC[1]); base = (M >= RD.BASE[0]) & (M <= RD.BASE[1])
    wr, wb = W[rec].sum(), W[base].sum()
    regs = []
    for r, rg in enumerate(D["regions"]):
        a = float((R[base, r] * W[base]).sum() / wb); b = float((R[rec, r] * W[rec]).sum() / wr)
        top = D["top"] == r
        raw = [int((top & (ST == s)).sum()) for s in range(6)]
        pool = [float((W[top & (ST == s)]).sum()) for s in range(6)]
        phr = [(lib.disp(keep, p), y) for p, y, z in RD.region_phrases(D, keep, per, r, k=6)]
        typ = [item_row(D, k) for k in rg["typical"][:5]]
        regs.append(dict(name=rg["name"], short=rg["short"], colour=rg["colour"], n_top=rg["n_top"],
                         n_top_s=f"{rg['n_top']:,}", clear=rg["clear_share"], clear_s=pct(rg["clear_share"], 0),
                         base=a, base_s=pct(a), rec=b, rec_s=pct(b), ratio=b / a, ratio_s=f"{b / a:.2f}x",
                         raw=raw, pool=pool, phrases=phr, typical=typ, desc=rg["desc"],
                         partner=D["regions"][rg["partner"]]["name"], partner_n=rg["partner_n"], split_n=rg["split_n"]))
    put("regions_list", regs, "", "per codebook region: n_top and clear share (codebook build); pooled soft share "
        "sum(p*w)/sum(w) in Jun 2025-May 2026 (base) and Jun-Nov 2026 (rec); works on top per stream; phrases by "
        "render.region_phrases (weighted log-odds, 2+ words, z>=1.96, >=6 works); typical works (codebook build)")
    put("window_rec", "Jun to Nov 2026", "Jun to Nov 2026", "render.REC months 17..22")
    put("window_base", "Jun 2025 to May 2026", "Jun 2025 to May 2026", "render.BASE months 5..16")

    # ---------------- phrases that rose and fell
    ch, _, _ = RD.multiword_change(D, keep, per)
    rising = sorted([p for p in ch if ch[p]["rec"] >= 15], key=lambda p: -ch[p]["ratio"])[:16]
    falling = sorted([p for p in ch if ch[p]["base"] >= 20], key=lambda p: ch[p]["ratio"])[:9]
    put("rising", [dict(p=lib.disp(keep, p), ratio=ch[p]["ratio"], ratio_s=f"{ch[p]['ratio']:.1f}x", n=ch[p]["n"],
                        n_s=f"{ch[p]['n']:,}", rec=ch[p]["rec"], base=ch[p]["base"]) for p in rising], "",
        "render.multiword_change: pooled weight of works with the phrase in rec over base, as shares of each window; "
        "rec weight >= 15; top 16 by ratio")
    put("falling", [dict(p=lib.disp(keep, p), ratio=ch[p]["ratio"], ratio_s=f"{ch[p]['ratio']:.2f}x", n=ch[p]["n"],
                         n_s=f"{ch[p]['n']:,}") for p in falling], "",
        "render.multiword_change: base weight >= 20; lowest 9 by ratio")

    # ---------------- one phrase: coding agents
    key = [k for k in keep if lib.disp(keep, k) == "coding agents"][0]
    has = np.array([key in s for s in per])
    put("ca_works", int(has.sum()), f"{int(has.sum()):,}", "works whose phrases include 'coding agents'")
    for s in range(6):
        n = int((has & (ST == s)).sum())
        put(f"ca_{lib.STREAMS[s]}", n, f"{n:,}", f"coding agents works in stream {lib.STREAMS[s]}")
    mc = np.bincount(M[has], minlength=23)
    pk = int(mc.argmax())
    put("ca_peak_month", lib.month_label(pk), lib.month_label(pk), "month with most coding agents works")
    put("ca_peak_n", int(mc[pk]), f"{int(mc[pk]):,}", "works in that month")
    pk_src = collections.Counter(D["sources"][D["src"][k]] for k in np.where(has & (M == pk))[0]).most_common(1)[0]
    put("ca_peak_src", pk_src[0], pk_src[0], "the source with most coding agents works in the peak month")
    put("ca_peak_src_n", pk_src[1], f"{pk_src[1]:,}", "its works in that month")
    put("ca_ratio", ch[key]["ratio"], f"{ch[key]['ratio']:.1f}x", "multiword_change ratio for coding agents")
    Wm = np.bincount(M, weights=W, minlength=23)
    def series(k):
        h = np.array([k in s for s in per])
        return np.bincount(M[h], weights=W[h], minlength=23) / Wm
    bs = series(key)
    cnt = collections.Counter(p for s in per for p in s)
    cands = [p for p in cnt if cnt[p] >= 40 and RD.usable(keep, p) and p != key]
    cors = sorted(((float(np.corrcoef(bs, series(p))[0, 1]), p) for p in cands), reverse=True)[:5]
    put("ca_together", [dict(p=lib.disp(keep, p), r=r, r_s=f"{r:.2f}", n=cnt[p], n_s=f"{cnt[p]:,}") for r, p in cors],
        "", "Pearson r of monthly pooled share series (23 months) against coding agents; phrases in >= 40 works")
    top_items = sorted(np.where(has)[0].tolist(), key=lambda k: -(lib.signal(D["items"][D["ids"][k]])[0] or 0))[:6]
    put("ca_items", [item_row(D, k) for k in top_items], "", "coding agents works by their signal (views, citations or points), top 6")

    # ---------------- one phrase for the console second board: design systems
    key2 = [k for k in keep if lib.disp(keep, k) == "design systems"][0]
    has2 = np.array([key2 in s for s in per])
    put("ds_works", int(has2.sum()), f"{int(has2.sum()):,}", "works whose phrases include 'design systems'")
    for s in range(6):
        n = int((has2 & (ST == s)).sum())
        put(f"ds_{lib.STREAMS[s]}", n, f"{n:,}", f"design systems works in stream {lib.STREAMS[s]}")
    put("ds_ratio", ch[key2]["ratio"], f"{ch[key2]['ratio']:.1f}x", "multiword_change ratio for design systems")
    newest = sorted(np.where(has2)[0].tolist(), key=lambda k: (D["dates"][k], D["ids"][k]), reverse=True)[:8]
    put("ds_items", [item_row(D, k) for k in newest], "", "design systems works, newest first, top 8")
    regc = collections.Counter(D["top"][has2].tolist())
    put("ds_regions", [dict(name=D["regions"][r]["name"], n=n, n_s=f"{n:,}") for r, n in regc.most_common(4)], "",
        "design systems works by region on top, 4 largest")

    # ---------------- quarters
    Q = RD.quarter_of(M)
    qrows = []
    allc = collections.Counter(); qc = [collections.Counter() for _ in range(8)]
    for k in range(Nw):
        for p in per[k]:
            if RD.usable(keep, p):
                qc[Q[k]][p] += W[k]; allc[p] += W[k]
    tot = sum(allc.values())
    for q in range(8):
        n = int((Q == q).sum())
        ca, na = qc[q], sum(qc[q].values())
        cbq = {p: allc[p] - ca[p] for p in ca}; nb = tot - na
        a0 = 0.1 * tot
        best = []
        for p, y in ca.items():
            if y < 4:
                continue
            ap = 0.1 * allc[p]
            d = math.log((y + ap) / (na + a0 - y - ap)) - math.log((cbq[p] + ap) / (nb + a0 - cbq[p] - ap))
            z = d / math.sqrt(1 / (y + ap) + 1 / (cbq[p] + ap))
            best.append((z, lib.disp(keep, p)))
        best.sort(reverse=True)
        qrows.append(dict(q=RD.QLAB[q], n=n, n_s=f"{n:,}", phrases=[b for _, b in best[:3]]))
    put("quarters", qrows, "", "works per quarter (month // 3, 2026 Q4 = Oct and Nov); phrases: weighted log-odds of "
        "the quarter against all other quarters, pooled weights, 2+ words, top 3 by z")

    # ---------------- split works between agents (2) and business (3)
    order = np.argsort(-R, 1)
    r1, r2 = order[:, 0], order[:, 1]
    p1 = R[np.arange(Nw), r1]; p2 = R[np.arange(Nw), r2]
    pair = (band == 1) & (((r1 == 2) & (r2 == 3)) | ((r1 == 3) & (r2 == 2)))
    put("pair_ab_n", int(pair.sum()), f"{int(pair.sum()):,}", "works in band split whose top two are agents and business")
    idx = sorted(np.where(pair)[0].tolist(), key=lambda k: (abs(R[k, 2] - R[k, 3]), D["ids"][k]))[:6]
    put("pair_ab_items", [dict(item_row(D, k), pa=float(R[k, 2]), pb=float(R[k, 3]), pa_s=f"{R[k, 2]:.2f}",
                               pb_s=f"{R[k, 3]:.2f}") for k in idx], "", "the 6 most even splits (smallest |p_agents - p_business|)")
    put("pairs_top", [dict(a=D["regions"][i]["name"], b=D["regions"][j]["name"], n=int(cb["pairs"][i][j]),
                           n_s=f"{int(cb['pairs'][i][j]):,}")
                      for i, j in sorted(((i, j) for i in range(K) for j in range(i + 1, K)),
                                         key=lambda t: -cb["pairs"][t[0]][t[1]])[:5]], "",
        "codebook build pairs matrix: split works per pair, 5 largest")
    put("nohome_phrases", [p for p, n, z in cb["nohome"]["phrases"] if len(p.split()) >= 2][:6], "",
        "codebook build: phrases that set the no-clear-home works apart (log-odds), 2+ words, first 6")

    # ---------------- reading list for Design and visualization (7)
    r = 7
    top = np.where(D["top"] == r)[0]
    rows = []
    for s in range(6):
        cand = [k for k in top if ST[k] == s and band[k] == 0]
        if not cand:
            continue
        k = max(cand, key=lambda k: (R[k, r], lib.signal(D["items"][D["ids"][k]])[0] or 0, D["ids"][k]))
        rows.append(item_row(D, k) | {"p": float(R[k, r]), "p_s": f"{R[k, r]:.2f}"})
    put("design_reading", rows, "", "Design and visualization: per stream, the clear-cut work with the highest membership "
        "(then signal), one per stream")
    edge = [k for k in top if band[k] == 1]
    edge = sorted(edge, key=lambda k: (-(lib.signal(D["items"][D["ids"][k]])[0] or 0), D["ids"][k]))[:4]
    put("design_edge", [item_row(D, k) | {"other": D["regions"][int(r2[k] if r1[k] == r else r1[k])]["name"],
                                          "p_s": f"{R[k, r]:.2f}", "q_s": f"{R[k, int(r2[k] if r1[k] == r else r1[k])]:.2f}"}
                        for k in edge], "", "Design and visualization, band split, by signal: the region's edge")

    # ---------------- each region's start-here item (guidebook)
    put("start_here", [item_row(D, rg["typical"][0]) for rg in D["regions"]], "",
        "codebook build typical[0] per region: the work with the highest membership, first stream in order")

    # ---------------- extras for the boards
    mw = np.zeros((6, 23), int)
    for st in range(6):
        mw[st] = np.bincount(M[ST == st], minlength=23)
    put("monthly_works", mw.tolist(), "", "works per stream per month (a venue paper with a preprint at the earlier month)")
    put("monthly_max", int(mw.sum(0).max()), f"{int(mw.sum(0).max()):,}", "largest monthly total")
    put("month_labels", [lib.month_label(m) for m in range(23)], "", "lib.month_label")
    rq = np.zeros((K, 8))
    for q in range(8):
        m = Q == q
        rq[:, q] = (R[m] * W[m, None]).sum(0) / W[m].sum()
    put("region_quarter", [[float(v) for v in row] for row in rq], "", "pooled soft share of each region per quarter: "
        "sum(p*w)/sum(w) over the quarter's works")
    hx, _ = RD.hexbin(D, 34, 1360 / 760)
    nt = sum(1 for h in hx if h["n"] >= 10)
    put("tiles_n", nt, f"{nt:,}", "render.tiles: hexagons, 34 across at 1360 x 760, holding at least 10 works")
    hxp, _ = RD.hexbin(dict(D, X=D["Y"], Y=D["X"]), 13, 358 / 640)
    ntp = sum(1 for h in hxp if h["n"] >= 10)
    put("tiles_phone_n", ntp, f"{ntp:,}", "render.tiles_phone: 13 across, portrait, at least 10 works")
    try:
        ms = json.load(open(lib.ROOT / "research" / "hn-bar" / "measured.json"))
        put("live_transfer", ms["payload"]["first_visit_transfer_bytes"], f"{ms['payload']['first_visit_transfer_bytes'] / 1e6:.2f} MB",
            "research/hn-bar/measured.json payload.first_visit_transfer_bytes (agent-browser, 2 Dec 2026)")
        put("live_cls", ms["cls"]["value"], f"{ms['cls']['value']:.2f}", "research/hn-bar/measured.json cls.value")
        put("live_fcp", ms["load_cold"]["first_contentful_paint_ms"], f"{ms['load_cold']['first_contentful_paint_ms']:,} ms",
            "research/hn-bar/measured.json load_cold.first_contentful_paint_ms")
    except FileNotFoundError:
        pass

    # ---------------- rule constants written into the copy (each read from where the rule lives)
    put("region_quarter_s", [[f"{v * 100:.1f}%" for v in row] for row in rq], "", "region_quarter as shown in the table")
    hnmin = min(it["hn_points"] for it in D["items"].values() if it["lens"] == "news")
    put("hn_min_points", hnmin, f"{hnmin:,}", "smallest hn_points among Hacker News items (the source rule: 150 or more)")
    cap_ax = sum(it["pool_weight"] for it in D["items"].values() if it["lens"] == "research" and it["source_group"] == "arXiv")
    cap_hn = sum(it["pool_weight"] for it in D["items"].values() if it["lens"] == "news")
    put("pool_cap", round(cap_ax), f"{round(cap_ax):,}", f"sum of pool_weight over arXiv items ({cap_ax:.1f}) and Hacker News items ({cap_hn:.1f})")
    th = cb["meta"]["thresholds"]
    put("thr_clear", th["clear"], f"{th['clear']}", "codebook meta thresholds.clear")
    put("thr_split", th["split2"], f"{th['split2']}", "codebook meta thresholds.split2")
    put("thr_low", th["low"], f"{th['low']}", "codebook meta thresholds.low")
    put("constants", {"wordmap_rise": "1.6", "wordmap_fall": "0.62", "min_rec_weight": "15", "tile_min": "10",
                      "hollow_under": "20", "contour_core": "80%", "contour_edge": "50%", "change_full": "4x",
                      "soft_example": "60 to 40, 0.6 and 0.4", "phone_width": "390", "months_before": "12",
                      "months_recent": "6", "quarters": "8",
                      "hn_bar": "A1 A2 A4 A5 B3 B4 B5 C1 C5 D1 D8 E1; 1280 x 800; 100 ms; 1.5 MB; 1.5 s; 0.1; 375 px", "regions_codebook": "14", "options": "01 02 03 04 05 06 07 08 09 9"},
        "", "rule constants as written in render.py (wordmap colours 1.6 / 0.62, multiword_change rec >= 15, tiles >= 10, "
        "contour levels 0.5 / 0.8, change colour full at log2 = 2) and the atlas rules (hollow under 20); the soft-share "
        "example; the phone frame width; option numbering; the HN bar's check ids and thresholds (research/hn-bar.md)")
    json.dump(N, open(HERE / "numbers.json", "w"), indent=1, ensure_ascii=False)
    print(len(N), "keys")


if __name__ == "__main__":
    main()
