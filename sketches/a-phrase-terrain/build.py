#!/usr/bin/env python3
"""Sketch A, Phrase Terrain: kept phrases drawn as type at their meaning positions. Standard library only.

  python3 sketches/a-phrase-terrain/build.py

Reads   corpus/phrases.json       kept phrases, their counts per lens, families (head and modifier parents, children)
        corpus/phrase_map.json    kept topic, product and method phrases in 5+ items, laid out by meaning (UMAP 2D)
        corpus/items.jsonl        every item (source, track, year, title, url, signal, pool_weight, twin_of)
        corpus/counts.json        the corpus counts the build checks itself against
Writes  sketches/a-phrase-terrain/data.json

Six sources: talks, venue papers, arXiv preprints, YC companies, podcast episodes, Hacker News stories.
Two colourings of the same terrain, both computed here:
  who    who says it, builders against research. Each source is measured against its own average: a phrase's share
         of the source's items over the average map phrase's share there (the same as its rate per map-phrase use,
         so a news title with one phrase and a talk with thirteen are on one footing). The sides are pooled with
         pool_weight: arXiv and Hacker News count as 1,500 items each, a preprint of a venue paper counts 0 (its
         venue paper carries it). Grey when the ratio is under 1.5 either way or a two-proportion z test (counts
         scaled by Kish's design effect for the weights) does not pass a false discovery rate of 5% across all map
         phrases (Benjamini-Hochberg). The builder hue is the builder source where
         the phrase stands highest against that source's own average (Wilson lower bound of its share).
  moved  what moved from 2025 to 2026: the phrase's share of items within each stratum and year, combined with a
         Mantel-Haenszel test and common odds ratio. Strata: AI Engineer talks, design talks (Config, Hatch), each
         venue (CHI, UIST, PACM HCI, DIS, IUI, C&C), arXiv (without preprints of venue papers), Hacker News, YC,
         podcasts. arXiv and Hacker News tables are scaled by pool_weight so stream size does not decide the test.
         Grey unless it passes a false discovery rate of 5% across all map phrases (Benjamini-Hochberg).
"""
import json, math, pathlib, re, sys
from collections import Counter, defaultdict
from statistics import NormalDist

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(__file__).resolve().parent / "data.json"
C = ROOT / "corpus"

SRC = ["talks", "venue", "arxiv", "yc", "podcasts", "news"]   # panel order
BUILDERS = ["talks", "yc", "podcasts", "news"]
RESEARCH = ["venue", "arxiv"]
VENUES = ["CHI", "UIST", "PACM HCI", "DIS", "IUI", "C&C"]
STRATA = ["aie", "design"] + VENUES + ["arxiv", "news", "yc", "podcasts"]   # for "what moved"
DESIGN_TALKS = {"Figma Config", "Hatch"}
N_MULTI, N_SINGLE = 360, 120                                   # phrases drawn as type: two- and three-word first
PER_SOURCE = 3                                                 # items per source in the panel
RATIO_MIN, RATIO_STRONG, FDR = 1.5, 3.0, 0.05
LINE_MIN = 30                                                  # a year-to-year line only where a source has 30+ items
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF️‍]")


def load():
    P = json.loads((C / "phrases.json").read_text())
    PM = json.loads((C / "phrase_map.json").read_text())["phrases"]
    items = [json.loads(l) for l in (C / "items.jsonl").open()]
    CN = json.loads((C / "counts.json").read_text())
    return P, PM, items, CN


def src_of(it):
    if it["lens"] == "research":
        return "arxiv" if it.get("track") == "preprint" else "venue"
    return it["lens"]


def stratum_of(it):
    """The Mantel-Haenszel stratum, or None for a preprint of a venue paper (it counts once, as the venue paper)."""
    l = it["lens"]
    if l == "talks":
        return "design" if it["source_group"] in DESIGN_TALKS else "aie"
    if l == "research":
        if it.get("track") == "preprint":
            return None if it.get("twin_of") else "arxiv"
        return it["venue"]
    return l


def counts_row(it):
    """The row key of corpus/counts.json this item counts in."""
    l = it["lens"]
    if l == "research":
        return f"research|{it['venue']}|{it['track']}"
    if l == "talks":
        return f"talks|{it['source_label']}"
    if l == "yc":
        return f"yc|{it['batch']}"
    return f"{l}|{it['source']}"


def wilson(x, n, z=1.96):
    if n <= 0:
        return 0.0, 0.0
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def two_prop_z(x1, n1, x2, n2):
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)) if 0 < p < 1 else 0
    return 0.0 if se == 0 else (x1 / n1 - x2 / n2) / se


def mantel_haenszel(tables):
    """tables: list of (x26, n26, x25, n25), possibly weighted. Returns (z, common odds ratio 2026 to 2025 or None)."""
    sa = se = sv = num = den = 0.0
    for x26, n26, x25, n25 in tables:
        N = n26 + n25
        if N < 2 or n26 == 0 or n25 == 0:
            continue
        a, b, c, d = x26, n26 - x26, x25, n25 - x25
        m1 = a + c
        sa += a
        se += n26 * m1 / N
        sv += n26 * n25 * m1 * (N - m1) / (N * N * (N - 1))
        num += a * d / N
        den += b * c / N
    z = 0.0 if sv <= 0 else (sa - se) / math.sqrt(sv)
    orr = None if den == 0 else (num / den if num > 0 else 0.0)
    return z, orr


def p_two_sided(z):
    return math.erfc(abs(z) / math.sqrt(2))


def bh_cut(ps, q=FDR):
    """The largest p-value that passes Benjamini-Hochberg at false discovery rate q (-1 when none does)."""
    s = sorted(ps)
    m, k = len(s), 0
    for i, p in enumerate(s, 1):
        if p <= q * i / m:
            k = i
    return s[k - 1] if k else -1.0


def z_of(p):
    return NormalDist().inv_cdf(1 - p / 2) if 0 < p < 1 else float("inf")


def ranks_desc(vals):
    """Percentile standing (1 = top) of each value among vals, ties averaged."""
    order = sorted(range(len(vals)), key=lambda i: -vals[i])
    r = [0.0] * len(vals)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = 1 - ((i + j) / 2) / (len(vals) - 1)
        i = j + 1
    return r


def main():
    P, PM, items, CN = load()
    ph = {p["key"]: p for p in P["phrases"]}
    I = {it["id"]: it for it in items}
    year = lambda it: it["period"][:4]

    # ---- checks against corpus/counts.json (no hard-coded corpus size) ----
    lens_n = Counter(it["lens"] for it in items)
    assert len(items) == CN["total"], (len(items), CN["total"])
    assert dict(lens_n) == CN["lens"], (dict(lens_n), CN["lens"])
    rows_seen = Counter()
    for it in items:
        rk = counts_row(it)
        rows_seen[(rk, "n")] += 1
        rows_seen[(rk, year(it))] += 1
    for rk, row in CN["rows"].items():
        for f in ("n", "2025", "2026"):
            assert rows_seen[(rk, f)] == row.get(f, 0), (rk, f, rows_seen[(rk, f)], row.get(f, 0))
    assert sum(v for (rk, f), v in rows_seen.items() if f == "n") == sum(r["n"] for r in CN["rows"].values())
    for k, v in P["items_per_lens_period"].items():
        lens, per = k.split("|")
        assert sum(1 for it in items if it["lens"] == lens and it["period"] == per) == v, k
    assert {year(it) for it in items} == {"2025", "2026"}

    # ---- sources, weights, denominators ----
    N = Counter(src_of(it) for it in items)                       # every item, per source
    assert N["arxiv"] == CN["rows"]["research|arXiv cs.HC|preprint"]["n"]
    assert N["venue"] == sum(r["n"] for k, r in CN["rows"].items() if k.startswith("research|") and k.endswith("|main"))
    twins = [it for it in items if it.get("twin_of")]
    assert all(it["pool_weight"] == 0 and src_of(it) == "arxiv" and I[it["twin_of"]].get("twin") == it["id"] for it in twins)
    W = {}                                                        # the pool weight of each source's counted items
    for s in SRC:
        ws = {round(it["pool_weight"], 6) for it in items if src_of(it) == s and it["pool_weight"] > 0}
        assert len(ws) == 1, (s, ws)
        W[s] = ws.pop()
    for s in ("arxiv", "news"):
        cap = sum(it["pool_weight"] for it in items if src_of(it) == s)
        assert abs(cap - 1500) < 1, (s, cap)
        assert sum(1 for it in items if src_of(it) == s and it["in_fit"]) == 1500
    assert all(W[s] == 1 for s in ("talks", "venue", "yc", "podcasts"))
    NY = Counter()                                                # items per stratum and year (twins left out)
    NYsrc = Counter()                                             # the same per panel source (arXiv without twins)
    for it in items:
        st = stratum_of(it)
        if st:
            NY[(st, year(it))] += 1
            NYsrc[(src_of(it), year(it))] += 1
    assert sum(NY.values()) == len(items) - len(twins)
    for v in VENUES:
        r = CN["rows"][f"research|{v}|main"]
        assert (NY[(v, "2025")], NY[(v, "2026")]) == (r.get("2025", 0), r.get("2026", 0)), v

    # ---- every map phrase: counts per source, its own-average index, who says it, what moved ----
    rows = []
    for m in PM:
        p = ph[m["key"]]
        assert p["keep"] and p["type"] in ("topic", "product", "method") and p["df"] >= 5, p["key"]
        ids = p["ids"]
        assert len(ids) == len(set(ids)) == p["df"] == sum(p["df_lens"].values()), p["key"]
        dl = Counter(src_of(I[i]) for i in ids)
        wl = Counter(src_of(I[i]) for i in ids if I[i]["pool_weight"] > 0)     # pooled: twins left out
        cnt = Counter()
        for i in ids:
            st = stratum_of(I[i])
            if st:
                cnt[(st, year(I[i]))] += 1
        wdf = sum(I[i]["pool_weight"] for i in ids)
        rows.append(dict(key=m["key"], p=p, x=m["x"], y=m["y"], dl=dl, wl=wl, cnt=cnt, wdf=wdf))
    n_map = len(rows)
    assert n_map == len({r["key"] for r in rows})
    # each source's map-phrase uses: every item (for the within-source index) and pooled (weighted, twins left out)
    L = {s: sum(r["dl"][s] for r in rows) for s in SRC}
    Lw = {s: W[s] * sum(r["wl"][s] for r in rows) for s in SRC}
    avg = {s: L[s] / (N[s] * n_map) for s in SRC}               # the average map phrase's share of a source's items
    # Kish: weighted counts on a side carry the information of c times as many unweighted ones
    def kish(side):
        sw = sum(it["pool_weight"] for it in items if src_of(it) in side)
        sw2 = sum(it["pool_weight"] ** 2 for it in items if src_of(it) in side)
        return sw / sw2
    cB, cR = kish(BUILDERS), kish(RESEARCH)
    nB, nR = sum(Lw[s] for s in BUILDERS), sum(Lw[s] for s in RESEARCH)

    for r in rows:
        dl, wl = r["dl"], r["wl"]
        xB = sum(W[s] * wl[s] for s in BUILDERS)
        xR = sum(W[s] * wl[s] for s in RESEARCH)
        ratio = ((xB + 0.5) / nB) / ((xR + 0.5) / nR)
        z = two_prop_z(cB * xB, cB * nB, cR * xR, cR * nR)
        stand = {s: wilson(dl[s], N[s])[0] / avg[s] for s in BUILDERS}   # lower bound of the own-average index
        cnt = r["cnt"]
        tables = []
        for st in STRATA:
            w = W["arxiv"] if st == "arxiv" else W["news"] if st == "news" else 1.0
            tables.append((w * cnt[(st, "2026")], w * NY[(st, "2026")], w * cnt[(st, "2025")], w * NY[(st, "2025")]))
        mz, orr = mantel_haenszel(tables)
        ysrc = Counter()
        for (st, y), v in cnt.items():
            ysrc[("talks" if st in ("aie", "design") else "venue" if st in VENUES else st, y)] += v
        yrs = []
        for s in SRC:
            yrs += [ysrc[(s, "2025")], ysrc[(s, "2026")]]
        r.update(ratio=ratio, z=z, mz=mz, orr=orr, yrs=yrs, stand=stand)

    # ---- colour only what holds after testing every map phrase: Benjamini-Hochberg, false discovery rate 5% ----
    p_who = bh_cut([p_two_sided(r["z"]) for r in rows])
    p_moved = bh_cut([p_two_sided(r["mz"]) for r in rows])
    for r in rows:
        ratio, stand, dl = r["ratio"], r["stand"], r["dl"]
        if p_two_sided(r["z"]) > p_who or 1 / RATIO_MIN < ratio < RATIO_MIN:
            r["who"] = "shared"
        elif ratio >= RATIO_MIN:
            hue = max(BUILDERS, key=lambda s: (stand[s], dl[s]))
            r["who"] = hue + ("2" if ratio >= RATIO_STRONG else "1")
        else:
            r["who"] = "research" + ("2" if 1 / ratio >= RATIO_STRONG else "1")
        mz, orr = r["mz"], r["orr"]
        if p_two_sided(mz) > p_moved:
            r["moved"] = "flat"
        elif mz > 0:
            r["moved"] = "rose2" if (orr is None or orr >= 2) else "rose1"
        else:
            r["moved"] = "fell2" if (orr is not None and orr <= 0.5) else "fell1"

    # ---- which phrases are drawn as type: by weighted count, two- and three-word phrases first ----
    multi = sorted((r for r in rows if r["p"]["words"] > 1), key=lambda r: (-r["wdf"], r["key"]))[:N_MULTI]
    single = sorted((r for r in rows if r["p"]["words"] == 1), key=lambda r: (-r["wdf"], r["key"]))[:N_SINGLE]
    drawn = {r["key"] for r in multi + single}
    min_multi, min_single = multi[-1]["wdf"], single[-1]["wdf"]

    # ---- sensitivity of the builder hue: the same choice by within-source rank, and by plain share of items ----
    rk = {s: ranks_desc([r["dl"][s] for r in rows]) for s in BUILDERS}
    alt_rank = alt_share = nb = 0
    for k, r in enumerate(rows):
        if r["key"] not in drawn or r["who"] in ("shared",) or r["who"].startswith("research"):
            continue
        nb += 1
        hue = r["who"][:-1]
        alt_rank += max(BUILDERS, key=lambda s: (rk[s][k], r["dl"][s])) != hue
        alt_share += max(BUILDERS, key=lambda s: (wilson(r["dl"][s], N[s])[0], r["dl"][s])) != hue
    n_moved_z2 = sum(1 for r in rows if abs(r["mz"]) >= 2)
    n_moved_bh = sum(1 for r in rows if r["moved"] != "flat")
    n_who_z2 = sum(1 for r in rows if abs(r["z"]) >= 2 and not (1 / RATIO_MIN < r["ratio"] < RATIO_MIN))
    n_who_bh = sum(1 for r in rows if r["who"] != "shared")

    # ---- names table: every phrase a panel mentions (map phrases first, then family members off the map) ----
    names, nidx = [], {}
    def wdf_of(k):
        return sum(I[i]["pool_weight"] for i in ph[k]["ids"])
    wcache = {}
    def name(k):
        if k not in nidx:
            q = ph[k]
            nidx[k] = len(names)
            if k not in wcache:
                wcache[k] = wdf_of(k)
            names.append([q["display"], q["df"], None, 1 if q["keep"] else 0, round(wcache[k], 1)])
        return nidx[k]
    for i, r in enumerate(rows):
        name(r["key"])
        names[nidx[r["key"]]][2] = i
    def top_kids(keys, cap=12):
        ks = [k for k in (keys or []) if k in ph]
        for k in ks:
            if k not in wcache:
                wcache[k] = wdf_of(k)
        ks.sort(key=lambda k: (-wcache[k], k))
        return [name(k) for k in ks[:cap]], len(ks)

    # ---- items for the panel: up to 3 per source, by their own signal, then newest; no preprint of a venue paper ----
    def sig(it):
        return it.get("views") or it.get("cites") or it.get("hn_points") or 0
    datenum = lambda it: int(re.sub(r"\D", "", it.get("date") or "0")[:8].ljust(8, "0"))
    item_out, item_idx = [], {}
    def item(iid):
        if iid not in item_idx:
            it = I[iid]
            title = it["title"] + (": " + it["one_liner"] if it["lens"] == "yc" and it.get("one_liner") else "")
            title = re.sub(r"\s{2,}", " ", EMOJI.sub("", title)).strip()
            if len(title) > 160:
                title = title[:157].rstrip() + "..."
            assert it["url"].startswith(("http://", "https://")), iid
            item_idx[iid] = len(item_out)
            item_out.append([iid, src_of(it), title, it["url"], it.get("source_label") or "", it.get("date") or "",
                             it.get("views"), it.get("cites"), it.get("hn_points")])
        return item_idx[iid]

    out_p = []
    for r in rows:
        p = r["p"]
        by = defaultdict(list)
        for iid in p["ids"]:
            if not I[iid].get("twin_of"):
                by[src_of(I[iid])].append(I[iid])
        pick = []
        for s in SRC:
            its = sorted(by[s], key=lambda it: (-sig(it), -datenum(it), it["id"]))
            pick += [item(it["id"]) for it in its[:PER_SOURCE]]
        hp = p.get("head_parent"); mp = p.get("mod_parent")
        ch, nch = top_kids(p.get("children_head"))
        cm, ncm = top_kids(p.get("children_mod"))
        sib, nsib = ([], 0)
        if hp and hp in ph:
            sib, nsib = top_kids([k for k in ph[hp].get("children_head") or [] if k != r["key"]], 10)
        out_p.append([
            p["display"], round(r["x"], 4), round(r["y"], 4), p["df"], round(r["wdf"], 1), [r["dl"][s] for s in SRC],
            r["who"], round(math.log2(r["ratio"]), 2), round(r["z"], 1), r["moved"], round(r["mz"], 1),
            None if r["orr"] is None else round(r["orr"], 2), r["yrs"], 1 if r["key"] in drawn else 0, p["type"],
            [name(hp) if hp in ph else None, name(mp) if mp in ph else None, ch, nch, cm, ncm, sib, nsib], pick,
        ])

    # ---- summary counts the page states ----
    who_n = Counter(r["who"] for r in rows if r["key"] in drawn)
    moved_n = Counter(r["moved"] for r in rows if r["key"] in drawn)
    side = lambda w: "shared" if w == "shared" else ("research" if w.startswith("research") else "builders")
    data = {
        "fields": ["display", "x", "y", "df", "wdf", "dl", "who", "log2ratio", "z", "moved", "mz", "or", "years", "drawn",
                   "type", "family", "items"],
        "sources": SRC, "builders": BUILDERS, "strata": STRATA, "venues": VENUES,
        "n_src": {s: N[s] for s in SRC}, "avg": {s: avg[s] for s in SRC}, "uses": {s: L[s] for s in SRC},
        "uses_pooled": {"builders": round(nB), "research": round(nR)},
        "weight": {s: W[s] for s in SRC}, "kish": {"builders": round(cB, 3), "research": round(cR, 3)},
        "n_src_year": {f"{s}|{y}": NYsrc[(s, y)] for s in SRC for y in ("2025", "2026")},
        "n_stratum_year": {f"{s}|{y}": NY[(s, y)] for s in STRATA for y in ("2025", "2026")},
        "n_twins": len(twins), "n_total": len(items), "last_month": max(it["month"] for it in items), "n_map": n_map, "n_drawn": len(drawn),
        "drawn_rule": {"multi": N_MULTI, "single": N_SINGLE, "min_multi": round(min_multi, 1), "min_single": round(min_single, 1)},
        "thresholds": {"ratio": RATIO_MIN, "strong": RATIO_STRONG, "fdr": FDR, "line_min": LINE_MIN,
                       "z_who": round(z_of(p_who), 2), "z_moved": round(z_of(p_moved), 2)},
        "who_counts": dict(who_n), "who_sides": dict(Counter(side(r["who"]) for r in rows if r["key"] in drawn)),
        "moved_counts": dict(moved_n),
        "checks": {"hue_builder_drawn": nb, "hue_differs_by_rank": alt_rank, "hue_differs_by_share": alt_share,
                   "moved_all_z2": n_moved_z2, "moved_all_fdr": n_moved_bh,
                   "moved_z2_null": round(n_map * p_two_sided(2)), "who_all_z2": n_who_z2, "who_all_fdr": n_who_bh,
                   "moved_drawn_z2": sum(1 for r in rows if r["key"] in drawn and abs(r["mz"]) >= 2)},
        "phrases": out_p, "names": names, "items": item_out,
        "default": next(i for i, r in enumerate(rows) if r["key"] == "coding agent"),
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
    print(f"data.json {OUT.stat().st_size / 1e6:.2f} MB: {n_map} phrases, {len(drawn)} drawn "
          f"(two+ words weighted >= {min_multi:.1f}, one word >= {min_single:.1f}), {len(names)} names, {len(item_out)} items")
    print("items per source", dict(N), "weights", W, "kish", data["kish"])
    print("map-phrase uses per source", L, "pooled", data["uses_pooled"])
    print("who (drawn)", dict(who_n), data["who_sides"])
    print("moved (drawn)", dict(moved_n))
    print("checks", data["checks"])
    print("stratum years", data["n_stratum_year"])


if __name__ == "__main__":
    sys.exit(main())
