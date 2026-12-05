#!/usr/bin/env python3
"""An independent recomputation of what the page's pure functions compute, straight from corpus/ (not from
atlas-v3/data.json), compared with what node gets when it runs the page's pure block on data.json.

  .venv/bin/python atlas-v3/checks/recompute.py

Cases (atlas-v3/checks/cases.json): three fixed boxes in two windows (the box summary: counts per source and their
denominators, the total in works, over-represented clusters with lift, phrases that set the box apart, the top item
and the first five of each list per source, the box's own timeline, two small maps), the change shading for four sides
in three windows, research against builders in both windows, the timeline shares of four clusters for every series,
their phrase lines per quarter (shares of works), their source mix in five windows (rows and the pooled bar), the
timeline under the map (works at first appearance) for everything and for four lit sets, the lit counts in five
windows, a current's core phrase lines, the small maps by quarter, ranks, and the list order of three streams.
A work is a venue paper with its arXiv preprint, or any other item: it counts once, at the first of its dates.
Exit 1 on any difference.
"""
import collections, functools, json, math, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
C = ROOT / "corpus"
sys.path.insert(0, str(ROOT / "scripts" / "corpus"))
import window  # noqa: E402  the corpus window (area.yaml)
MONTHS = window.MONTHS
STREAMS = ["talks", "venue", "arxiv", "news", "yc", "podcasts"]
PRIOR, MIN_IN, ZMIN, LIFT_MIN, LIFT_FLOOR, THIN = 0.1, 3, 1.96, 10, 1.5, 8
HEX_S = (1 / 20) / math.sqrt(3)
import paths  # noqa: E402  the area config (area.yaml)
LENSES = paths.config()["lenses"]
SIDES = paths.config()["sides"]


def r9(x):
    return round(x * 1e9) / 1e9


def load():
    items = {}
    for line in open(C / "items.jsonl"):
        it = json.loads(line)
        items[it["id"]] = it
    m = json.load(open(C / "map.json"))
    iph = json.load(open(C / "item_phrases.json"))
    return items, m, iph


def stream(it):
    if it["lens"] == "research":
        return 2 if it["source_group"] == "arXiv" else 1
    return STREAMS.index(it["lens"])


def series_name(it):
    l = it["lens"]
    if l == "talks":
        s = it["source_label"]
        return s[:-7] if s.endswith(" online") and s != "CODE 2025 online" else s
    if l == "research":
        return "arXiv cs.HC" if it["source_group"] == "arXiv" else f"{it['source_group']} {it['month'][:4]}"
    if l == "news":
        return "Hacker News"
    if l == "yc":  # batch letters as the corpus rows name them: W Winter, X Spring, S Summer, F Fall
        lab = it["source_label"]
        return f"YC {dict(W='Winter', X='Spring', S='Summer', F='Fall')[lab[3]]} 20{lab[4:]}"
    return "Podcasts " + it["quarter"].replace("-", " ")


def stems(key):
    return {w[:5] for w in re.split(r"[\s\-/]+", key.lower()) if w}


def hex_of(x, y):
    q = (math.sqrt(3) / 3 * x - y / 3) / HEX_S
    r = (2 / 3 * y) / HEX_S
    fx, fz = q, r
    fy = -fx - fz
    rx, ry, rz = math.floor(fx + 0.5), math.floor(fy + 0.5), math.floor(fz + 0.5)
    dx, dy, dz = abs(rx - fx), abs(ry - fy), abs(rz - fz)
    if dx > dy and dx > dz:
        rx = -ry - rz
    elif dy > dz:
        ry = -rx - rz
    else:
        rz = -rx - ry
    return rx, rz


def main():
    cases = json.load(open(HERE / "cases.json"))
    items, m, iph = load()
    inw = lambda mo, w: w[0] <= mo <= w[1]
    inb = lambda r, B: B[0] <= r["x"] <= B[2] and B[1] <= r["y"] <= B[3]
    rows = []
    for mi in m["items"]:
        it = items[mi["id"]]
        rows.append({"id": it["id"], "x": int(round(mi["x"] * 10000)) / 1e4, "y": int(round(mi["y"] * 10000)) / 1e4, "c": mi["cluster"],
                     "s": stream(it), "mo": MONTHS.index(it["month"]), "w": it["pool_weight"], "lens": it["lens"], "it": it,
                     "ph": iph.get(it["id"], []), "ser": series_name(it)})
    by_id = {r["id"]: r for r in rows}
    for r in rows:  # pooled month: a venue paper with a preprint counts at the earlier of the two dates
        tw = r["it"].get("twin")
        r["mp"] = min(r["mo"], by_id[tw]["mo"]) if tw else r["mo"]
        r["twin_of"] = r["it"].get("twin_of")
        r["tw"] = by_id[tw] if tw else None
        # a work's phrases: the paper's and its preprint's, each once
        r["wph"] = set(r["ph"]) | (set(by_id[tw]["ph"]) if tw else set())
    works = [r for r in rows if not r["twin_of"]]
    work_of = lambda r: by_id[r["twin_of"]] if r["twin_of"] else r
    win_work = lambda v, w: inw(v["mo"], w) or (v["tw"] is not None and inw(v["tw"]["mo"], w))
    in_set = lambda v, ids: v["id"] in ids or (v["tw"] is not None and v["tw"]["id"] in ids)
    clus = sorted([c for c in m["clusters"] if c["level"] == "cluster"], key=lambda c: c["id"])
    regs = sorted([c for c in m["clusters"] if c["level"] == "region"], key=lambda c: c["id"])
    K = len(clus)
    code = {}
    for rg in regs:
        kids = sorted([c for c in clus if c["parent"] == rg["id"]], key=lambda c: -c["n"])
        for k, c in enumerate(kids):
            code[c["id"]] = f"{rg['id'] + 1}{'abcdefghijklmnop'[k]}"
    cid = {v: k for k, v in code.items()}
    # phrase totals over all items: the tie-break for equal z is the larger total, then the key
    total_ph = collections.Counter(k for r in rows for k in r["ph"])

    # signals and ranks: views within a talk event, citations within a venue and year, points within Hacker News
    def sig(r):
        it = r["it"]
        if it["lens"] in ("talks", "podcasts"):
            return it.get("views")
        if it["lens"] == "research" and it["source_group"] != "arXiv":
            return it.get("cites")
        if it["lens"] == "news":
            return it.get("hn_points")
        return None
    groups = collections.defaultdict(list)
    for r in rows:
        r["sig"] = sig(r)
        if r["s"] in (0, 1, 3) and r["sig"] is not None:
            groups[r["ser"]].append(r)
    for g in groups.values():
        for r in g:
            r["rank"] = (1 + sum(1 for o in g if o["sig"] > r["sig"]), len(g))
    for r in rows:
        r.setdefault("rank", None)

    def cmp_rank(a, b):
        ka = (a["rank"][0] - 1) / a["rank"][1] if a["rank"] else 2
        kb = (b["rank"][0] - 1) / b["rank"][1] if b["rank"] else 2
        if ka != kb:
            return -1 if ka < kb else 1
        if a["rank"] and b["rank"]:  # the signal breaks ties only between ranked items; unranked come newest first
            sa, sb = a["sig"] or 0, b["sig"] or 0
            if sa != sb:
                return -1 if sa > sb else 1
        da, db = a["it"]["date"] or a["it"]["month"], b["it"]["date"] or b["it"]["month"]
        if da != db:
            return -1 if da > db else 1
        return -1 if a["id"] < b["id"] else 1

    exp = {"boxes": [], "dishes": [], "change": [], "compare": [], "clusters": [], "ranks": {}, "mix": [], "months": {}, "lit": [], "order": {}}
    for w in cases["windows"]:
        for B in cases["boxes"]:
            win = [r for r in rows if inw(r["mo"], w)]
            inside = [r for r in win if inb(r, B)]
            n = [sum(1 for r in inside if r["s"] == j) for j in range(6)]
            st_tot = [sum(1 for r in win if r["s"] == j) for j in range(6)]
            cs = collections.Counter((r["s"], r["c"]) for r in win)
            obs = collections.Counter(r["c"] for r in inside)
            lift = []
            for c, o in obs.items():
                e = sum(n[j] * cs[(j, c)] / st_tot[j] for j in range(6) if st_tot[j])
                if o >= LIFT_MIN and o / e >= LIFT_FLOOR:
                    lift.append((c, o, o / e))
            lift.sort(key=lambda t: (-t[2], -t[1], t[0]))
            # phrases that set the box's works apart from the rest of the window's works
            win_w = [v for v in works if win_work(v, w)]
            in_w = {work_of(r)["id"]: work_of(r) for r in inside}
            df = collections.Counter(k for v in win_w for k in v["wph"])
            yi = collections.Counter(k for v in in_w.values() for k in v["wph"])
            dfs, ni = sum(df.values()), sum(yi.values())
            a0, nj = PRIOR * dfs, dfs - ni
            cand = []
            for k, c in yi.items():
                if c < MIN_IN:
                    continue
                a, cj = PRIOR * df[k], df[k] - c
                delta = math.log((c + a) / (ni + a0 - c - a)) - math.log((cj + a) / (nj + a0 - cj - a))
                z = delta / math.sqrt(1 / (c + a) + 1 / (cj + a))
                if z >= ZMIN:
                    cand.append((k, c, z))
            cand.sort(key=lambda t: (-t[2], -total_ph[t[0]], t[0]))
            out, used = [], set()
            for k, c, z in cand:
                s = stems(k)
                if s <= used:
                    continue
                out.append([k, c, r9(z)]); used |= s
                if len(out) == 10:
                    break
            tops = []
            for j in range(6):
                lst = sorted([r for r in inside if r["s"] == j and not r["twin_of"]], key=functools.cmp_to_key(cmp_rank))
                tops.append(lst[0]["id"] if lst else None)
            ids = sorted(r["id"] for r in inside)
            lists = [[r["id"] for r in sorted([r for r in inside if r["s"] == j], key=functools.cmp_to_key(cmp_rank))[:5]] for j in range(6)]
            bm = [[0] * len(MONTHS) for _ in range(5)]
            for v in in_w.values():
                bm[LENSES.index(v["lens"])][v["mp"]] += 1
            exp["boxes"].append({"w": w, "B": B, "n": n, "stTot": st_tot, "total": len(in_w), "nItems": len(inside), "lift": [[code[c], o, r9(l)] for c, o, l in lift],
                                 "phrases": out, "tops": tops, "lists": lists, "months": bm, "idsHash": f"{len(ids)}:{','.join(ids[:3])}:{','.join(ids[-3:])}"})
            dish = {}
            for key, pred in (("uist", lambda r: r["it"]["source_group"] == "UIST"), ("news", lambda r: r["lens"] == "news")):
                sel = [r for r in win if pred(r)]
                dish[key] = {"n": len(sel), "nb": sum(1 for r in sel if inb(r, B))}
            exp["dishes"].append({"w": w, "B": B, **dish})

    def side(key, w):
        if key == "research":
            pred, pool = (lambda r: r["lens"] == "research"), True
        elif key == "builders":
            pred, pool = (lambda r: r["lens"] in SIDES["builders"]["lenses"]), True
        elif key == "arxiv":
            pred, pool = (lambda r: r["s"] == 2), False
        elif key == "news":
            pred, pool = (lambda r: r["lens"] == "news"), False
        elif key == "uist":
            pred, pool = (lambda r: r["lens"] == "research" and r["it"]["source_group"] == "UIST"), False
        wc = [0.0] * K
        for r in rows:
            if pred(r) and inw(r["mp"] if pool else r["mo"], w):
                wc[r["c"]] += r["w"] if pool else 1
        W = sum(wc)
        return wc, [(v + 0.5) / (W + 0.5 * K) for v in wc], W

    for w in cases["change_windows"]:
        base = None if w[0] == 0 else [max(0, w[0] - 12), w[0] - 1]
        for key in cases["change_keys"]:
            a, sa, wa = side(key, w)
            b, sb, wb = side(key, base)
            # a side under THIN (weighted) items has nothing to compare (2 Dec 2026 page check)
            empty = "both" if wa < THIN and wb < THIN else "A" if wa < THIN else "B" if wb < THIN else None
            exp["change"].append({"w": w, "key": key, "base": base, "lr": [r9(math.log2(sa[c] / sb[c])) for c in range(K)],
                                  "thin": [1 if a[c] + b[c] < THIN else 0 for c in range(K)], "empty": empty})
    for w in cases["windows"]:
        a, sa, wa = side("research", w)
        b, sb, wb = side("builders", w)
        exp["compare"].append({"w": w, "lr": [r9(math.log2(sa[c] / sb[c])) for c in range(K)], "wtotA": r9(wa), "wtotB": r9(wb)})

    ser_rows = collections.defaultdict(list)
    for r in rows:
        ser_rows[r["ser"]].append(r)
    for cc in cases["clusters"]:
        c = cid[cc]
        out = {}
        for name, lst in ser_rows.items():
            if lst[0]["s"] in (2, 3):  # the even streams: rolling 3 months
                pts = []
                for mo in range(len(MONTHS)):
                    span = [r for r in lst if max(0, mo - 2) <= r["mo"] <= mo]
                    pts.append([mo, sum(1 for r in span if r["c"] == c), len(span)])
            else:
                x = sum(r["mo"] for r in lst) / len(lst)
                pts = [[r9(round(x, 3)), sum(1 for r in lst if r["c"] == c), len(lst)]]
            out[name] = pts
        top = [p["key"] for p in clus[c]["phrases"][:8]]
        mine = [v for v in works if v["c"] == c]
        qN = [sum(1 for v in mine if v["mp"] // 3 == qq) for qq in range(8)]
        q = [[sum(1 for v in mine if k in v["wph"] and v["mp"] // 3 == qq) for qq in range(8)] for k in top]
        exp["clusters"].append({"code": cc, "series": out, "quarters": [[k, q[j]] for j, k in enumerate(top)], "quarterN": qN})
        for w in cases["windows"] + cases["change_windows"]:
            n = [sum(1 for r in rows if r["c"] == c and inw(r["mo"], w) and r["s"] == j) for j in range(6)]
            tot = [sum(1 for r in rows if inw(r["mo"], w) and r["s"] == j) for j in range(6)]
            lw = [0.0] * 5
            for r in rows:
                if r["c"] == c and inw(r["mp"], w):
                    lw[LENSES.index(r["lens"])] += r["w"]
            exp["mix"].append({"code": cc, "w": w, "n": n, "tot": tot, "lw": [r9(v) for v in lw]})
    B0 = cases["boxes"][0]
    for qq in (0, 4, 7):
        w = [3 * qq, min(len(MONTHS) - 1, 3 * qq + 2)]
        for sd in ("builders", "research"):
            pred = (lambda r: r["lens"] == "research") if sd == "research" else (lambda r: r["lens"] != "research")
            sel = [r for r in rows if pred(r) and r["w"] > 0 and inw(r["mp"], w)]
            exp["dishes"].append({"q": qq, "side": sd, "n": len(sel), "nb": sum(1 for r in sel if inb(r, B0)), "tot": r9(sum(r["w"] for r in sel)),
                                  "totB": r9(sum(r["w"] for r in sel if inb(r, B0))), "hexes": len({hex_of(r["x"], r["y"]) for r in sel})})
    for i in cases["rank_ids"]:
        rk = by_id[i]["rank"]
        exp["ranks"][i] = list(rk) if rk else [0, 0]
    for name, j in (("podcasts", 5), ("arxiv", 2), ("talks", 0)):
        exp["order"][name] = [r["id"] for r in sorted([r for r in rows if r["s"] == j], key=functools.cmp_to_key(cmp_rank))[:8]]

    # the timeline under the map: works per lens per month, at first appearance; the same for lit sets
    def months_of(sel):
        t = [[0] * len(MONTHS) for _ in range(5)]
        for v in sel:
            t[LENSES.index(v["lens"])][v["mp"]] += 1
        return t
    exp["months"]["all"] = months_of(works)
    cur = json.load(open(C / "currents.json"))
    region_of = {c["id"]: c["parent"] for c in clus}
    reg_ids = [rg["id"] for rg in regs]
    def members(l):
        kind, v = l.split(":", 1)
        if kind == "k":
            return set(cur["communities"][int(v)]["ids"])
        if kind == "p":
            return {r["id"] for r in rows if v in r["ph"]}
        if kind == "s" and v == "uist":
            return {r["id"] for r in rows if r["lens"] == "research" and r["it"]["source_group"] == "UIST"}
        if kind == "r":
            return {r["id"] for r in rows if region_of[r["c"]] == reg_ids[int(v)]}
        raise ValueError(l)
    for l in cases["lit"]:
        ids = members(l)
        lit = [v for v in works if in_set(v, ids)]
        exp["months"][l] = months_of(lit)
        for w in cases["windows"] + cases["change_windows"]:
            inn = [v for v in lit if win_work(v, w)]
            cnt = [0] * K
            for v in inn:
                cnt[v["c"]] += 1
            exp["lit"].append({"l": l, "w": w, "n": len(inn), "all": len(lit), "cnt": cnt})
        if l.startswith("k:"):
            core = cur["communities"][int(l[2:])]["core"][:10]
            N_ = [sum(1 for v in lit if v["mp"] // 3 == qq) for qq in range(8)]
            exp["lit"].append({"l": l, "core": [[k, [sum(1 for v in lit if k in v["wph"] and v["mp"] // 3 == qq) for qq in range(8)]] for k in core], "N": N_})

    # ---- atlas-v2: recency decay on the box, the quarter grid, the box finding ----
    LAST = len(MONTHS) - 1
    exp["decay"], exp["qs"], exp["finding"] = [], [], []
    for h in (6, 3):
        wt = [2 ** (-(LAST - mo) / h) for mo in range(len(MONTHS))]
        for B in cases["boxes"]:
            inside = [r for r in rows if inb(r, B)]
            in_w = {work_of(r)["id"]: work_of(r) for r in inside}
            exp["decay"].append({"h": h, "B": B, "n": [r9(sum(wt[r["mo"]] for r in inside if r["s"] == j)) for j in range(6)],
                                 "stTot": [r9(sum(wt[r["mo"]] for r in rows if r["s"] == j)) for j in range(6)],
                                 "total": r9(sum(wt[v["mp"]] for v in in_w.values())), "nWorks": len(in_w)})
    for cc in cases["clusters"]:
        c = cid[cc]
        exp["qs"].append({"code": cc, "n": [[sum(1 for r in rows if r["s"] == j and r["c"] == c and r["mo"] // 3 == q) for q in range(8)] for j in range(6)],
                          "N": [[sum(1 for r in rows if r["s"] == j and r["mo"] // 3 == q) for q in range(8)] for j in range(6)]})
    reg_of = {c["id"]: c["parent"] for c in clus}
    NR = len(regs)
    for k_box, eb in enumerate(exp["boxes"]):
        w, B = eb["w"], eb["B"]
        Wall = sum(r["w"] for r in rows if r["w"] > 0 and inw(r["mp"], w))
        Wbox = sum(r["w"] for r in rows if r["w"] > 0 and inw(r["mp"], w) and inb(r, B))
        share = Wbox / Wall if Wall else 0
        ys = {}
        for tag, sel in (("25", lambda r: r["mp"] <= 11), ("26", lambda r: r["mp"] > 11)):
            a = sum(r["w"] for r in rows if r["w"] > 0 and sel(r)); b = sum(r["w"] for r in rows if r["w"] > 0 and sel(r) and inb(r, B))
            ys[tag] = b / a if a else 0
        streams = [(j, eb["n"][j], eb["stTot"][j]) for j in range(6) if eb["stTot"][j]]
        elig = [(j, n / N / share) for j, n, N in streams if n >= 10]
        over = under = None
        for j, rr in elig:
            if over is None or rr > over[1]: over = (j, rr)
            if under is None or rr < under[1]: under = (j, rr)
        win_w = [v for v in works if win_work(v, w)]
        in_box_w = [v for v in win_w if inb(v, B)]
        inR = [0] * NR
        for v in in_box_w: inR[reg_of[v["c"]]] += 1
        main = max(range(NR), key=lambda r_: (inR[r_], -r_))
        terms = eb["phrases"]
        nb = eb["total"]
        phrase = None
        if terms:
            k0, c0 = terms[0][0], terms[0][1]
            df0 = sum(1 for v in win_w if k0 in v["wph"])
            phrase = [k0, c0, df0 - c0, nb, len(win_w) - nb]
        R = [0] * NR
        for v in win_w: R[reg_of[v["c"]]] += 1
        bridge = None
        for key_, c_, _z in terms:
            outT = [0] * NR
            for v in win_w:
                if key_ in v["wph"] and not inb(v, B): outT[reg_of[v["c"]]] += 1
            tot_ = sum(outT)
            for r_ in range(NR):
                if r_ == main or not tot_ or not R[r_]: continue
                n_ = outT[r_]; lift = (n_ / tot_) / (R[r_] / len(win_w))
                if n_ >= 10 and lift >= 1.5 and (bridge is None or n_ > bridge[2] or (n_ == bridge[2] and lift > bridge[4])):
                    bridge = [key_, r_, n_, tot_, lift]
        exp["finding"].append({"w": w, "B": B, "boxShare": r9(share), "over": [over[0], r9(over[1])] if over else None, "under": [under[0], r9(under[1])] if under else None,
                               "s25": r9(ys["25"]), "s26": r9(ys["26"]), "phrase": phrase, "mainReg": main,
                               "bridge": [bridge[0], bridge[1], bridge[2], bridge[3], r9(bridge[4])] if bridge else None})

    # ---- node, on the page's pure block and data.json ----
    res = subprocess.run(["node", str(HERE / "pure.mjs")], capture_output=True, text=True, cwd=ROOT)
    if res.returncode:
        print(res.stderr); sys.exit(1)
    got = json.loads(res.stdout)
    fails, n_checks = [], 0

    def same(a, b, where):
        nonlocal n_checks
        n_checks += 1
        if isinstance(a, float) or isinstance(b, float):
            ok = a is not None and b is not None and abs(a - b) <= 1e-7 * max(1, abs(a))
        elif isinstance(a, list) and isinstance(b, list):
            if len(a) != len(b):
                fails.append(f"{where}: length {len(a)} vs {len(b)}"); return
            for k, (x, y) in enumerate(zip(a, b)):
                same(x, y, f"{where}[{k}]")
            return
        else:
            ok = a == b
        if not ok:
            fails.append(f"{where}: node {a!r} vs python {b!r}")

    same(len(got["boxes"]), len(exp["boxes"]), "boxes")
    for k, (g, e) in enumerate(zip(got["boxes"], exp["boxes"])):
        for f in ("n", "stTot", "total", "nItems", "lift", "phrases", "tops", "lists", "months", "idsHash"):
            same(g[f], e[f], f"box {k} {f}")
    same(len(got["dishes"]), len(exp["dishes"]), "dishes cases")   # zip would stop at the shorter list
    for k, (g, e) in enumerate(zip(got["dishes"], exp["dishes"])):
        for f, v in e.items():
            if f in ("w", "B", "q", "side"):
                continue
            if isinstance(v, dict):
                for x in v:
                    same(g[f][x], v[x], f"dish {k} {f}.{x}")
            else:
                same(g[f], v, f"dish {k} {f}")
    same(len(got["change"]), len(exp["change"]), "change cases")   # zip would stop at the shorter list
    for k, (g, e) in enumerate(zip(got["change"], exp["change"])):
        same(g["base"], e["base"], f"change {k} base")
        same(g["lr"], e["lr"], f"change {e['key']} {e['w']} lr")
        same(g["thin"], e["thin"], f"change {e['key']} {e['w']} thin")
        same(g.get("empty"), e["empty"], f"change {e['key']} {e['w']} empty")
    same(len(got["compare"]), len(exp["compare"]), "compare cases")   # zip would stop at the shorter list
    for k, (g, e) in enumerate(zip(got["compare"], exp["compare"])):
        for f in ("lr", "wtotA", "wtotB"):
            same(g[f], e[f], f"compare {e['w']} {f}")
    same(len(got["clusters"]), len(exp["clusters"]), "clusters cases")   # zip would stop at the shorter list
    for g, e in zip(got["clusters"], exp["clusters"]):
        gs = {s["name"]: s["pts"] for s in g["series"]}
        same(sorted(gs), sorted(e["series"]), f"cluster {e['code']} series names")
        for name, pts in e["series"].items():
            same(gs.get(name), pts, f"cluster {e['code']} {name}")
        same(g["quarters"], e["quarters"], f"cluster {e['code']} quarters")
        same(g["quarterN"], e["quarterN"], f"cluster {e['code']} quarter totals")
    same(len(got["mix"]), len(exp["mix"]), "mix cases")
    for g, e in zip(got["mix"], exp["mix"]):
        for f in ("n", "tot", "lw"):
            same(g[f], e[f], f"mix {e['code']} {e['w']} {f}")
    same(sorted(got["months"]), sorted(exp["months"]), "timeline sets")
    for k, v in exp["months"].items():
        same(got["months"].get(k), v, f"timeline {k}")
    same(len(got["lit"]), len(exp["lit"]), "lit cases")
    for g, e in zip(got["lit"], exp["lit"]):
        for f in e:
            if f not in ("l", "w"):
                same(g.get(f), e[f], f"lit {e['l']} {e.get('w', '')} {f}")
    for i, v in exp["ranks"].items():
        same(got["ranks"][i], v, f"rank {i}")
    for name, v in exp["order"].items():
        same(got["order"][name], v, f"order {name}")
    for name in ("decay", "qs", "finding"):
        same(len(got[name]), len(exp[name]), name + " cases")
        for k, (g, e) in enumerate(zip(got[name], exp[name])):
            for f, v in e.items():
                if f in ("w", "B", "h", "code"):
                    continue
                same(g[f], v, f"{name} {k} {f}")
    summary = {
        "checks": n_checks, "fails": len(fails), "node_ms": got["ms"],
        "boxes": [f"{b['total']} works ({b['nItems']} items), lift {[l[0] for l in b['lift']][:4]}, phrases {[p[0] for p in b['phrases']][:4]}" for b in exp["boxes"]],
        "finding": [f"over {f['over']}, phrase {f['phrase'][0] if f['phrase'] else None}, 2025 {f['s25']:.4f} to 2026 {f['s26']:.4f}, bridge {f['bridge'][:3] if f['bridge'] else None}" for f in exp["finding"]],
        "change": [f"{c['key']} {c['w']} vs {c['base']}: lr range {min(c['lr']):.2f} to {max(c['lr']):.2f}" + (f", empty side {c['empty']}" if c["empty"] else "") for c in exp["change"]],
    }
    print(json.dumps(summary, indent=1))
    for f in fails[:40]:
        print("FAIL", f)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
