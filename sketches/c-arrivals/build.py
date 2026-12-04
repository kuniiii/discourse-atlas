#!/usr/bin/env python3
"""Sketch C, Arrivals: shares of each current and its core phrases per source and quarter.

  python3 sketches/c-arrivals/build.py

Reads   corpus/items.jsonl, corpus/counts.json, corpus/currents.json, corpus/phrases.json,
        corpus/work/names-currents.json (a model's names), corpus/work/hn-algolia-month-counts.json (all Hacker News
        stories at 150+ points per month), corpus/work/ai-audit-history.json (the about-AI flag's precision and recall)
Writes  sketches/c-arrivals/data.json

Every number the page draws is a count made here (items per source and quarter, items of a current, items carrying
a phrase). The page divides by the denominators below and puts an interval on every share; it never draws a raw count
per quarter as a trend. Standard library only.
"""
import json, pathlib, re, collections

ROOT = pathlib.Path(__file__).resolve().parents[2]
C = ROOT / "corpus"
OUT = pathlib.Path(__file__).resolve().parent / "data.json"

QUARTERS = [f"{y}-Q{q}" for y in (2025, 2026) for q in (1, 2, 3, 4)]
QI = {q: i for i, q in enumerate(QUARTERS)}
# one source per button; venue papers and arXiv preprints are split: venues arrive once a year (yearly points),
# arXiv is the research clock (a stream over the whole window)
SOURCES = [
    {"key": "talks", "name": "Talks", "long": "conference talks", "unit": "talks", "lens": "talk", "kind": "burst"},
    {"key": "venue", "name": "Venue papers", "long": "papers at HCI venues", "unit": "papers", "lens": "research", "kind": "burst"},
    {"key": "arxiv", "name": "arXiv", "long": "arXiv cs.HC preprints", "unit": "preprints", "lens": "research", "kind": "stream"},
    {"key": "yc", "name": "YC companies", "long": "Y Combinator AI companies", "unit": "companies", "lens": "yc", "kind": "stream"},
    {"key": "pod", "name": "Podcasts", "long": "podcast episodes", "unit": "episodes", "lens": "pod", "kind": "stream"},
    {"key": "news", "name": "Hacker News", "long": "Hacker News stories about AI (150+ points)", "unit": "stories", "lens": "news", "kind": "stream"},
]
BUILDERS = ["talks", "yc", "pod", "news"]   # each counted against its own average, so level and size cannot decide
MIN_N = 30      # a bin with fewer items in the source is greyed and not joined
MIN_LINE = 30   # a line (current or phrase) is drawn only where it has this many items in the source
EMOJI = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F000-\U0001F2FF️‍]")


def src_of(it):
    if it["lens"] == "research":
        return "arxiv" if it.get("track") == "preprint" else "venue"
    return {"talks": "talks", "news": "news", "yc": "yc", "podcasts": "pod"}[it["lens"]]


def clean(s):
    return re.sub(r"\s{2,}", " ", EMOJI.sub("", s or "")).strip()


items = [json.loads(l) for l in open(C / "items.jsonl")]
byid = {it["id"]: it for it in items}

# guard: the corpus is the one corpus/counts.json describes (total, lenses, every source row, every lens-month)
CN = json.load(open(C / "counts.json"))
assert len(items) == CN["total"], (len(items), CN["total"])
assert dict(collections.Counter(it["lens"] for it in items)) == CN["lens"], "lens counts differ from counts.json"
rows_now = collections.defaultdict(collections.Counter)
for r in items:
    if r["lens"] == "research":
        k = f"research|{r['venue']}|{r['track']}"
    elif r["lens"] == "yc":
        k = f"yc|{r['batch']}"
    elif r["lens"] in ("talks", "podcasts"):
        k = f"{r['lens']}|{r['source_label']}"
    else:
        k = f"news|{r['source_group']}"
    rows_now[k]["n"] += 1
    rows_now[k][r["date"][:4]] += 1
for k, v in CN["rows"].items():
    assert all(rows_now[k][f] == v.get(f, 0) for f in ("n", "2025", "2026")), (k, dict(rows_now[k]), v)
assert set(rows_now) == set(CN["rows"]), set(rows_now) ^ set(CN["rows"])
assert dict(collections.Counter(f"{r['lens']}|{r['month']}" for r in items)) == CN["months"], "months differ"
n_arxiv = CN["rows"]["research|arXiv cs.HC|preprint"]["n"]
n_venue = sum(v["n"] for k, v in CN["rows"].items() if k.startswith("research|") and k.endswith("|main"))
assert sum(src_of(it) == "arxiv" for it in items) == n_arxiv and sum(src_of(it) == "venue" for it in items) == n_venue

# denominators: every item in the source and quarter (UIST and design talks taken whole, AI or not; arXiv and
# Hacker News whole streams, every item, no cap: the cap is for pooled views only)
denom = {s["key"]: [0] * 8 for s in SOURCES}
for it in items:
    assert it["period"][:4] == it["quarter"][:4]
    denom[src_of(it)][QI[it["quarter"]]] += 1

P = json.load(open(C / "phrases.json"))
ipl = P["items_per_lens_period"]
# check against the corpus's own half-year denominators
for lens, keys in (("talks", ["talks"]), ("research", ["venue", "arxiv"]), ("news", ["news"]), ("yc", ["yc"]), ("podcasts", ["pod"])):
    for hi, h in enumerate(("2025-H1", "2025-H2", "2026-H1", "2026-H2")):
        mine = sum(denom[k][2 * hi] + denom[k][2 * hi + 1] for k in keys)
        assert mine == ipl.get(f"{lens}|{h}", 0), (lens, h, mine, ipl.get(f"{lens}|{h}"))


def counts(ids):
    out = {s["key"]: [0] * 8 for s in SOURCES}
    for i in ids:
        it = byid.get(i)
        if it:
            out[src_of(it)][QI[it["quarter"]]] += 1
    return out


def lean(cnt):
    """drop all-zero sources to keep data.json small"""
    return {k: v for k, v in cnt.items() if any(v)}


# venue editions: papers per venue and year, so a year can be read venue against venue (CHI 2025 against CHI 2026)
VENUES = sorted({it["source_group"] for it in items if src_of(it) == "venue"})
venue_den = {g: [0, 0] for g in VENUES}
for it in items:
    if src_of(it) == "venue":
        venue_den[it["source_group"]][int(it["date"][:4]) - 2025] += 1


def by_venue(ids):
    out = {}
    for i in ids:
        it = byid.get(i)
        if it and src_of(it) == "venue":
            out.setdefault(it["source_group"], [0, 0])[int(it["date"][:4]) - 2025] += 1
    return out


CUR = json.load(open(C / "currents.json"))
NAMES = json.load(open(C / "work" / "names-currents.json"))["currents"]
phr = {p["key"]: p for p in P["phrases"]}

currents, phrases, need_cur, need_ph = [], {}, set(), set()
for c in CUR["communities"]:
    cnt = counts(c["ids"])
    # check against currents.json's own half-year counts
    for lens, keys in (("talks", ["talks"]), ("research", ["venue", "arxiv"]), ("yc", ["yc"]), ("podcasts", ["pod"]), ("news", ["news"])):
        for hi, h in enumerate(("2025-H1", "2025-H2", "2026-H1", "2026-H2")):
            mine = sum(cnt[k][2 * hi] + cnt[k][2 * hi + 1] for k in keys)
            assert mine == c["count"].get(f"{lens}|{h}", 0), (c["id"], lens, h, mine)
    assert len(c["ids"]) == c["n_items"], c["id"]
    nm = NAMES[str(c["id"])]
    core = [k for k in c["core"] if k in phr]
    assert len(core) == len(c["core"]), c["id"]
    for k in core:
        if k not in phrases:
            p = phr[k]
            pc = counts(p["ids"])
            # check against phrases.json's own quarter counts (research is venue papers plus arXiv)
            for lens, keys in (("talks", ["talks"]), ("research", ["venue", "arxiv"]), ("yc", ["yc"]), ("news", ["news"]), ("podcasts", ["pod"])):
                for q in QUARTERS:
                    assert sum(pc[s][QI[q]] for s in keys) == p["by_quarter"].get(f"{lens}|{q}", 0), (k, lens, q)
            drawn = any(sum(v) >= MIN_LINE for v in pc.values())
            phrases[k] = {"d": p["display"], "t": p["type"], "c": lean(pc)}
            if drawn:
                # only a phrase that is drawn somewhere (30+ items in a source) can be clicked to list its items
                phrases[k]["ids"] = p["ids"]
                need_ph.update(p["ids"])
    ids = sorted(c["ids"], key=lambda i: (byid[i]["date"], i))
    need_cur.update(ids)
    # pooled size, for the one place a current's size is given across sources: arXiv and Hacker News at their capped
    # weight (1,500 / stream size), a preprint of a venue paper counted once (its pool_weight is 0)
    nw = sum(byid[i]["pool_weight"] for i in ids)
    currents.append({
        "id": c["id"], "name": nm["name"], "line": nm["line"], "stability": c["stability"],
        "n": c["n_items"], "nw": round(nw), "np": len(c["phrases"]), "core": core, "c": lean(cnt),
        "v": by_venue(ids), "ids": ids,
    })
currents.sort(key=lambda c: (-c["stability"], -c["nw"]))  # ties by pooled size (arXiv and HN capped)

# sampling strip: what fills each source over time. Bursts: one tick per event (talks) or venue edition (papers).
events = collections.defaultdict(collections.Counter)
for it in items:
    s = src_of(it)
    if s == "talks":
        label = it["source_label"]
    elif s == "venue":
        label = it["source_group"]
    elif s == "yc":
        label = it.get("batch") or it["source_label"]
    else:
        label = ""
    events[s][(label, it["month"])] += 1
ev = {s: sorted([[lab, m, n] for (lab, m), n in cnt.items()], key=lambda e: (e[1], -e[2])) for s, cnt in events.items()}

# Hacker News: every story at 150+ points per quarter (Algolia), so the page can give HN's AI share, as a band
HNM = json.load(open(C / "work" / "hn-algolia-month-counts.json"))["algolia"]
hn_all = [0] * 8
for m, n in HNM.items():
    hn_all[(int(m[:4]) - 2025) * 4 + (int(m[5:7]) - 1) // 3] += n
assert all(a >= d for a, d in zip(hn_all, denom["news"])), (hn_all, denom["news"])
AUD = json.load(open(C / "work" / "ai-audit-history.json"))["hn"]
hn_flag = {"precision": AUD["precision"], "recall": AUD["recall"]}

# how noisy a single phrase per quarter is: median correlation of two random halves of arXiv (20 commonest phrases)
SPLIT = json.load(open(C / "work" / "history_checks.json"))["split_half"]["median_r"]

# how soft the currents are: agreement with the full result on 90% resamples of the voters (adjusted Rand index)
STAB = json.load(open(C / "work" / "currents_stability.json"))

# pool weights per stream (the same for every item of a stream, except a preprint of a venue paper: 0)
pw = collections.defaultdict(set)
for it in items:
    if not it.get("twin_of"):
        pw[src_of(it)].add(it["pool_weight"])
assert all(len(v) == 1 for v in pw.values()), {k: v for k, v in pw.items() if len(v) > 1}
pool_w = {k: next(iter(v)) for k, v in pw.items()}

# items the page lists: compact rows [title, url, date, source label, source key, one-liner]; a url that starts with
# one of URL_PRE is stored as [prefix index, rest] to keep data.json under 3 MB.
URL_PRE = ["https://arxiv.org/abs/", "https://doi.org/10.1145/", "https://news.ycombinator.com/item?id=",
           "https://www.youtube.com/watch?v=", "https://www.ycombinator.com/companies/"]


def short_url(u):
    for j, pre in enumerate(URL_PRE):
        if u.startswith(pre):
            return [j, u[len(pre):]]
    return u



# Every item of a current; items of a drawn phrase that sit in no current are listed by the phrase filter only.
need = need_cur | need_ph
rows = {}
for i in sorted(need):
    it = byid[i]
    assert it["url"].startswith(("http://", "https://")), (i, it["url"])
    r = [clean(it["title"]), short_url(it["url"]), it["date"], it["source_label"], src_of(it)]
    if it["lens"] == "yc" and it.get("one_liner"):
        r.append(clean(it["one_liner"]))
    rows[i] = r

data = {
    "made": "sketches/c-arrivals/build.py from corpus/ (2 Dec 2026)",
    "quarters": QUARTERS, "sources": SOURCES, "builders": BUILDERS, "min_n": MIN_N, "min_line": MIN_LINE,
    "denom": denom, "events": ev, "venues": VENUES, "venue_den": venue_den,
    "hn_all": hn_all, "hn_flag": hn_flag, "pool_w": pool_w, "url_pre": URL_PRE,
    "currents": currents, "phrases": phrases, "items": rows,
    "totals": {"items": len(items), "currents": len(currents), "phrases": len(phrases),
               "phrases_drawn": sum("ids" in p for p in phrases.values()),
               "stability_runs": CUR["consensus"]["runs"], "keep_pair": CUR["consensus"]["keep_pair_if_together"],
               "resample_ari": STAB["mean"]["resample"], "split_half_r": SPLIT},
}
OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
print(f"{len(currents)} currents, {len(phrases)} core phrases ({data['totals']['phrases_drawn']} drawn somewhere), "
      f"{len(rows)} items ({len(need_cur)} in currents), data.json {OUT.stat().st_size/1e6:.2f} MB")
print("denominators per quarter:", {k: v for k, v in denom.items()})
print("hn all 150+ per quarter:", hn_all, "pool weights:", pool_w)
