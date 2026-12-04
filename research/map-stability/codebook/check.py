#!/usr/bin/env python3
"""Independent check of every number on the Codebook Map page (both editions and the before/after section).
Plain Python, no numpy, no code from build.py. Reads the corpus, the map and Jev's answer stores directly.
Shared with the build only: the text Jev read (common.item_text, the key to its answers) and each codebook's option
order (common.names, codebook_v2.names).

  .venv/bin/python research/map-stability/codebook/check.py
"""
import collections, hashlib, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent.parent
ALT = HERE.parent / "alternatives" / "A-codebook-jev"
V2 = HERE / "v2"
sys.path.insert(0, str(ALT))
sys.path.insert(0, str(V2))
from common import item_text, names  # noqa: E402
import codebook_v2  # noqa: E402

PRICE = 0.042e-6
d = json.load(open(HERE / "data.json"))
items = [json.loads(l) for l in open(ROOT / "corpus" / "items.jsonl")]
byid = {it["id"]: it for it in items}
mp = {m["id"]: m for m in json.load(open(ROOT / "corpus" / "map.json"))["items"]}
dots = [it for it in items if not it.get("twin_of")]
n = len(dots)
STREAMS = ["talks", "venue", "arxiv", "news", "yc", "podcasts"]


def stream(it):
    if it["lens"] == "research":
        return "arxiv" if it["source_group"] == "arXiv" else "venue"
    return it["lens"]


def h(it):
    return hashlib.sha1(item_text(it).encode()).hexdigest()[:16]


ok = True
checked = 0


def same(label, mine, theirs, tol=None):
    global ok, checked
    checked += 1
    if tol is not None:
        good = abs(mine - theirs) <= tol
    else:
        good = mine == theirs
    ok &= good
    if not good or label.startswith("*"):
        print(f"{'ok  ' if good else 'DIFF'} {label.lstrip('*')}: check {mine}  page {theirs}")


def edition(key, store, opts):
    ans = json.load(open(store))["answers"]
    K = len(opts) - 1
    p = {it["id"]: [ans[h(it)]["p"][o] for o in opts] for it in items}
    assert len(p) == 16967
    E = d["ed"][key]
    top, band, r1, r2 = {}, {}, {}, {}
    for it in dots:
        v = p[it["id"]]
        mx = max(v)
        top[it["id"]] = v.index(mx)
        o = sorted(range(K), key=lambda j: (-v[j], j))
        r1[it["id"]], r2[it["id"]] = o[0], o[1]
        if v.index(mx) == K:
            b = "none"
        elif mx >= 0.7:
            b = "clear"
        elif v[o[0]] + v[o[1]] >= 0.8:
            b = "split"
        elif mx < 0.5:
            b = "nohome"
        else:
            b = "lean"
        band[it["id"]] = b
    c = collections.Counter(band.values())
    print(f"{key}: {K} regions, {n} works")
    same(f"{key} works", n, E["head"]["n"])
    for b in ("clear", "split", "lean", "nohome", "none"):
        same(f"*{key} band {b} ({100 * c[b] / n:.1f}%)", c[b], E["head"][b])
    same(f"*{key} top under 0.5", sum(1 for it in dots if max(p[it["id"]]) < 0.5), E["head"]["top_lt_05"])
    same(f"{key} options", opts, E["options"])
    # split pairs
    pair = [[0] * K for _ in range(K)]
    for it in dots:
        if band[it["id"]] == "split":
            a, b = r1[it["id"]], r2[it["id"]]
            pair[a][b] += 1; pair[b][a] += 1
    same(f"{key} split-pair matrix", pair, E["pairs"])
    # every region row
    for r in range(K):
        on = [it for it in dots if top[it["id"]] == r]
        row = E["regions"][r]
        same(f"{key} {row['name']} name", opts[r], row["name"])
        same(f"{key} {row['name']} on top", len(on), row["n_top"])
        same(f"{key} {row['name']} clear", sum(1 for it in on if max(p[it["id"]]) >= 0.7), row["clear"])
        same(f"{key} {row['name']} clear share", round(row["clear"] / len(on), 4) if on else 0, row["clear_share"])
        same(f"{key} {row['name']} membership", round(sum(p[it["id"]][r] for it in dots), 1), row["mass"], tol=0.06)
        same(f"{key} {row['name']} split works", sum(pair[r]), row["split_n"])
        same(f"{key} {row['name']} most split with", max(pair[r]), row["partner_n"])
        same(f"{key} {row['name']} raw mix", [sum(1 for it in on if stream(it) == s) for s in STREAMS], row["raw"])
        for j, s in enumerate(STREAMS):
            same(f"{key} {row['name']} pooled {s}", round(sum(it["pool_weight"] for it in on if stream(it) == s), 1), row["pool"][j], tol=0.11)
    # no clear home
    H = [it for it in dots if band[it["id"]] in ("nohome", "none")]
    same(f"*{key} no clear home or None", len(H), E["nohome"]["n"])
    same(f"{key} no-home sources (raw)", [sum(1 for it in H if stream(it) == s) for s in STREAMS], E["nohome"]["raw"])
    lean = collections.Counter(r1[it["id"]] for it in dots if band[it["id"]] == "nohome")
    same(f"{key} no-home lean counts", sorted(lean.values(), reverse=True), sorted([x[1] for x in E["nohome"]["lean"]], reverse=True))
    # old atlas regions against this edition
    cross = [[0] * (K + 1) for _ in range(14)]
    for it in dots:
        cross[mp[it["id"]]["region"]][top[it["id"]]] += 1
    same(f"{key} old-atlas crosswalk", cross, E["cross"])
    return {"p": p, "top": top, "band": band, "K": K}


e1 = edition("v1", ALT / "out" / "jev-main.json", names("main"))
ver = d["ed"]["v2"]["meta"]["version"]
e2 = edition("v2", V2 / "out" / f"jev-{ver}.json", codebook_v2.names(ver))

# ---------------- before and after ----------------
CP = d["compare"]
K1, K2 = e1["K"], e2["K"]
vx = [[0] * (K2 + 1) for _ in range(K1 + 1)]
for it in dots:
    vx[e1["top"][it["id"]]][e2["top"][it["id"]]] += 1
same("*v1 to v2 crosswalk (all cells)", vx, CP["cross"])
B = ["clear", "split", "lean", "nohome", "none"]
bx = [[0] * 5 for _ in range(5)]
for it in dots:
    bx[B.index(e1["band"][it["id"]])][B.index(e2["band"][it["id"]])] += 1
same("*band to band matrix", bx, CP["bands"])
same("v2 regions' main v1 source", [max(range(K1 + 1), key=lambda i: (vx[i][j], -i)) for j in range(K2)], CP["src"])
same("v1 regions' main v2 destination", [max(range(K2 + 1), key=lambda j: (vx[i][j], -j)) for i in range(K1 + 1)], CP["dst"])
housed = sum(bx[i][j] for i in (3, 4) for j in (0, 1, 2))
print(f"     v1 no-home works housed in v2: {housed} of {sum(sum(bx[i]) for i in (3, 4))}")

# pilots, recomputed from the stores and the sample
S = json.load(open(V2 / "out" / "sample.json"))
for pl in CP["pilots"]:
    st = json.load(open(V2 / "out" / f"jev-{pl['ver']}.json"))["answers"]
    o2 = codebook_v2.names(pl["ver"])
    k2 = len(o2) - 1
    for which, opts_, store, k_ in (("v1", names("main"), None, K1), ("v2", o2, st, k2)):
        cnt = collections.Counter()
        for i in S["strat"]:
            v = e1["p"][i] if which == "v1" else [store[h(byid[i])]["p"][o] for o in opts_]
            mx = max(v); s_ = sorted(v[:k_], reverse=True)
            b = "none" if v.index(mx) == k_ else "clear" if mx >= 0.7 else "split" if s_[0] + s_[1] >= 0.8 else "nohome" if mx < 0.5 else "lean"
            cnt[b] += 1
        for b in B:
            same(f"pilot {pl['ver']} {which} {b}", round(cnt[b] / len(S["strat"]), 4), pl[which][b])
    same(f"*pilot {pl['ver']} regions", k2, pl["k"])

# stability: repeat pass of the shown version
rep = json.load(open(V2 / "out" / f"jev-{ver}-repeat.json"))["answers"]
st = json.load(open(V2 / "out" / f"jev-{ver}.json"))["answers"]
o2 = codebook_v2.names(ver)
pairs_ = [(st[h(byid[i])]["p"], rep[h(byid[i])]["p"]) for i in S["repeat"]]
t1 = sum(max(o2, key=lambda o: a[o]) == max(o2, key=lambda o: b[o]) for a, b in pairs_) / len(pairs_)
same(f"*v2 repeat top-1 same ({len(pairs_)} works)", round(t1, 4), d["ed"]["v2"]["meta"]["repeat_top1"], tol=0.0001)

# money
led = json.load(open(ALT / "out" / "jev-ledger.json"))
same("*ledger total (USD)", round(led["input_tokens"] * PRICE, 4), CP["spend"]["ledger"])
same("ledger under the 6 dollar cap", led["input_tokens"] * PRICE <= 6.0, True)
same("*v2 spend (USD)", round(sum(v for k, v in led["by_pass"].items() if k.startswith("v2:")) * PRICE, 4), CP["spend"]["v2"])
same("v1 all-items pass (USD)", round(led["by_pass"]["all"] * PRICE, 4), d["ed"]["v1"]["meta"]["cost_all_pass"])
same(f"*v2 all-items pass (USD)", round(led["by_pass"][f"v2:{ver}:all"] * PRICE, 4), d["ed"]["v2"]["meta"]["cost_all_pass"])

reg1 = [it for it in dots if mp[it["id"]]["region"] == 0]
hn1 = sum(1 for it in reg1 if it["lens"] == "news")
same(f"*old region 1 HN share {hn1}/{len(reg1)}", round(hn1 / len(reg1), 4), d["old"][0]["hn_share"])
print(f"{checked} checks;", "ALL MATCH" if ok else "MISMATCH")
sys.exit(0 if ok else 1)
