"""The items Jev is asked about. Writes out/sample.json.

  main     about 1,500 items, stratified by source stream and current map region (corpus/map.json), works counted once
           (no preprint of a venue paper), plus 150 more from Oct and Nov 2026 (the growth months)
  repeat   300 of main, stratified by stream: asked a second time with the same codebook, and once with the paraphrase
  judge    150 of repeat, stratified by stream: read by an independent judge blind to Jev's answers
  s4       every item whose judged text differs between the snapshot before the chapter fix and now (asked in both)
"""
import collections, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_items, item_text, jpath, ROOT

PER_STREAM = {"talks": 260, "venue": 300, "arxiv": 300, "hn": 300, "yc": 220, "podcasts": 120}
RECENT = 150


def alloc(counts, total, floor=2):
    """Largest remainder over strata, with a small floor where a stratum has items."""
    a = {s: min(c, floor) for s, c in counts.items()}
    left = total - sum(a.values())
    tot = sum(counts.values())
    raw = {s: left * c / tot for s, c in counts.items()}
    for s in counts:
        a[s] = min(counts[s], a[s] + int(raw[s]))
    for s in sorted(counts, key=lambda s: -(raw[s] - int(raw[s]))):
        if sum(a.values()) >= total:
            break
        if a[s] < counts[s]:
            a[s] += 1
    return a


def strat(pool, by, total, rnd):
    groups = collections.defaultdict(list)
    for k in pool:
        groups[by(k)].append(k)
    a = alloc({g: len(v) for g, v in groups.items()}, total)
    pick = []
    for g in sorted(groups):
        pick += rnd.sample(sorted(groups[g]), a[g])
    return pick


def main():
    now, old = load_items("now"), load_items("snapshot")
    m = json.load(open(f"{ROOT}/corpus/map.json"))
    region = {r["id"]: r["region"] for r in m["items"]}
    reg = {k: region[r["id"]] for k, r in now.items()}
    rnd = random.Random("A-codebook|sample")
    works = [k for k, r in now.items() if not r.get("twin_of")]
    main_ = []
    for st, n in PER_STREAM.items():
        main_ += strat([k for k in works if now[k]["_stream"] == st], lambda k: reg[k], n, rnd)
    chosen = set(main_)
    recent_pool = [k for k in works if now[k]["month"] >= "2026-10" and k not in chosen]
    w = {k: (now[k]["pool_weight"] or 1.0) for k in recent_pool}
    by_st = collections.Counter()
    for k in recent_pool:
        by_st[now[k]["_stream"]] += w[k]
    a = alloc({s: round(v) for s, v in by_st.items()}, RECENT)
    recent = []
    for st in sorted(a):
        recent += rnd.sample(sorted(k for k in recent_pool if now[k]["_stream"] == st), a[st])
    main_ += recent
    repeat = strat(main_[:sum(PER_STREAM.values())], lambda k: now[k]["_stream"], 300, rnd)
    judge = strat(repeat, lambda k: now[k]["_stream"], 150, rnd)
    rnd.shuffle(judge)                               # the judge reads them in a random order
    s4 = sorted(k for k in now if k in old and item_text(now[k]) != item_text(old[k]))
    out = {"main": main_, "recent": recent, "repeat": repeat, "judge": judge, "s4": s4}
    json.dump(out, open(jpath("sample.json"), "w"), indent=0)
    for name, ks in out.items():
        print(name, len(ks), dict(collections.Counter(now[k]["_stream"] for k in ks)))
    print("s4 in main", len(set(s4) & set(main_)))


if __name__ == "__main__":
    main()
