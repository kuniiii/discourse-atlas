"""Checks after adding the Hacker News and arXiv history (the advisor's list in research/sources-history.md).

  .venv/bin/python -I scripts/corpus/history_checks.py      -> corpus/work/history_checks.json

  bar        HN's AI share at 150+ points (the rule), at 300+ and for the top 20 stories of each day
  old_new    the last 90 days (HN) and 120 days (arXiv) under the old samples against the new rule
  twins      venue papers linked to an arXiv preprint, against those whose preprint names a venue in its comment
  vocabulary share of kept phrases found in one stream only, before and after the history
  split_half for the 20 most common phrases in arXiv, the per-quarter share in two random halves of arXiv (correlation)
"""
import collections, glob, json, os, random, re
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
C = lambda *p: os.path.join(ROOT, "corpus", *p)


def stream(r):
    if r.get("venue") == "arXiv cs.HC":
        return "arxiv"
    if r.get("source_group") == "Hacker News":
        return "hn"
    if r["lens"] == "research":
        return "venues"
    return r["lens"]


def main():
    items = {json.loads(l)["id"]: json.loads(l) for l in open(C("items.jsonl"))}
    before = {json.loads(l)["id"]: json.loads(l) for l in open(C("work", "before-history", "items.jsonl"))}
    out = {}
    # bar sensitivity: every fetched story, AI = kept in the corpus (word rule or Jev), duplicates aside
    hn_ai = {r["source_key"] for r in items.values() if r.get("source_group") == "Hacker News"}
    dropped_dup = set()
    stories = [h for f in sorted(glob.glob(C("raw", "hn", "*.json"))) for h in json.load(open(f))["stories"]]
    gone = {json.loads(l).get("source_key") for l in open(C("work", "dropped-not-ai.jsonl"))}
    judged = [h for h in stories if "hn:" + h["objectID"] in hn_ai or "hn:" + h["objectID"] in gone]
    def share(sub):
        return round(sum(1 for h in sub if "hn:" + h["objectID"] in hn_ai) / len(sub), 3) if sub else None
    byday = collections.defaultdict(list)
    for h in judged:
        byday[h["created_at"][:10]].append(h)
    top20 = [h for d in byday.values() for h in sorted(d, key=lambda h: -h["points"])[:20]]
    halves = lambda sub: {hh: share([h for h in sub if (h["created_at"][:4] + ("-H1" if int(h["created_at"][5:7]) <= 6 else "-H2")) == hh])
                          for hh in ("2025-H1", "2025-H2", "2026-H1", "2026-H2")}
    out["bar"] = {"150+": {"stories": len(judged), "ai_share": share(judged), "by_half": halves(judged)},
                  "300+": {"stories": sum(1 for h in judged if h["points"] >= 300), "ai_share": share([h for h in judged if h["points"] >= 300]),
                           "by_half": halves([h for h in judged if h["points"] >= 300])},
                  "top 20 a day": {"stories": len(top20), "ai_share": share(top20), "by_half": halves(top20)}}
    # old samples against the new rule, same windows
    old_hn = {r["url"].rsplit("=", 1)[-1] for r in before.values() if r.get("source_group") == "Hacker News"}
    new_hn_win = {r["url"].rsplit("=", 1)[-1] for r in items.values() if r.get("source_group") == "Hacker News" and r["date"] >= "2026-09-01"}
    aid = lambda u: re.sub(r"v\d+$", "", u.rsplit("/abs/", 1)[-1])
    old_ax = {aid(r["url"]) for r in before.values() if r.get("venue") == "arXiv cs.HC"}
    new_ax_win = {aid(r["url"]) for r in items.values() if r.get("venue") == "arXiv cs.HC" and r["date"] >= "2026-08-02"}
    out["old_new"] = {"hn": {"old_sample_ai": len(old_hn), "new_rule_ai_same_window": len(new_hn_win), "in_both": len(old_hn & new_hn_win),
                             "new_only": len(new_hn_win - old_hn), "old_only": len(old_hn - new_hn_win)},
                      "arxiv": {"old_sample_ai": len(old_ax), "new_rule_ai_same_window": len(new_ax_win), "in_both": len(old_ax & new_ax_win),
                                "new_only": len(new_ax_win - old_ax), "old_only": len(old_ax - new_ax_win)}}
    # twins: linked, against preprints whose comment names a tracked venue (a lower bound on true twins among those)
    venue_rx = re.compile(r"\b(CHI|UIST|IUI|DIS|CSCW|C&C|Creativity and Cognition)\b")
    ax = [r for r in items.values() if r.get("venue") == "arXiv cs.HC"]
    raw = {p["id"]: p for f in glob.glob(C("raw", "arxiv-hc", "*.json")) for p in json.load(open(f))["papers"]}
    named = [r for r in ax if venue_rx.search((raw.get(r["source_key"][6:]) or {}).get("comment") or "")]
    out["twins"] = {"venue_papers": sum(1 for r in items.values() if r["lens"] == "research" and r.get("venue") != "arXiv cs.HC"),
                    "venue_papers_with_twin": sum(1 for r in items.values() if r.get("twin")),
                    "preprints_naming_a_venue": len(named), "of_those_linked": sum(1 for r in named if r.get("twin_of"))}
    # vocabulary: kept phrases found in one stream only
    def one_stream(path, its):
        P = [p for p in json.load(open(path))["phrases"] if p["keep"]]
        only = collections.Counter()
        for p in P:
            s = {stream(its[i]) for i in p["ids"] if i in its}
            if len(s) == 1:
                only[s.pop()] += 1
        return {"kept": len(P), "one_stream": sum(only.values()), "share": round(sum(only.values()) / len(P), 3), "by_stream": dict(only.most_common())}
    out["vocabulary"] = {"before": one_stream(C("work", "before-history", "phrases.json"), before), "after": one_stream(C("phrases.json"), items)}
    # split-half: per-quarter share of the 20 most common arXiv phrases in two random halves of arXiv
    ip = json.load(open(C("item_phrases.json")))
    axi = sorted(r["id"] for r in ax)
    rnd = random.Random(7)
    h1 = set(rnd.sample(axi, len(axi) // 2)); h2 = set(axi) - h1
    cnt = collections.Counter(k for i in axi for k in ip.get(i, []))
    quarters = sorted({items[i]["quarter"] for i in axi})
    corr = {}
    for k, _ in cnt.most_common(20):
        def series(half):
            den = collections.Counter(items[i]["quarter"] for i in half)
            num = collections.Counter(items[i]["quarter"] for i in half if k in ip.get(i, []))
            return [num[q] / den[q] if den[q] else 0 for q in quarters]
        a, b = series(h1), series(h2)
        corr[k] = round(float(np.corrcoef(a, b)[0, 1]), 3) if np.std(a) and np.std(b) else None
    vals = [v for v in corr.values() if v is not None]
    out["split_half"] = {"phrases": corr, "median_r": round(float(np.median(vals)), 3), "min_r": min(vals), "quarters": quarters}
    json.dump(out, open(C("work", "history_checks.json"), "w"), indent=1)
    print(json.dumps({k: (v if k != "split_half" else {kk: v[kk] for kk in ("median_r", "min_r")}) for k, v in out.items()}, indent=1)[:3500])


if __name__ == "__main__":
    main()
