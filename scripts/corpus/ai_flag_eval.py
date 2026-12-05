"""How good is each way of saying "this item is about AI"? Recomputes the numbers in research/ai-flag.md.

  python3 -I scripts/corpus/ai_flag_eval.py      -> corpus/work/ai-flag-eval.json

Two gold sets, both a model's judgment:
  G1  the Jev trial's 300 items, labelled by two independent Opus passes; kept where both agree on AI (subject or
      component) versus not AI (passing or none). Covers both sides of the word rule.
  G2  the 1,012 items the word rule called not about AI before the clean-up, each judged by one of three Sonnet
      checkers (yes, no, unsure; unsure left out). Only the word rule's misses, so its recall here is 0 by design.
Methods: the word rule (the `ai` flag before the clean-up, in work/items.before-ai-clean.jsonl); Jev asked "How
central is AI?" (labels/jev-labels.json, subject or component); Jev asked "Is this item about AI?" (labels/jev-about-ai.json,
p >= 0.5); and the rule now in use, word rule OR Jev direct.
"""
import collections, json, os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
W = os.path.join(ROOT, "corpus", "work")
LABELS = paths.LABELS  # committed model and human answers (pipeline/DESIGN.md step 2)


def main():
    before = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(W, "items.before-ai-clean.jsonl"))}
    ga = json.load(open(os.path.join(W, "jev-trial", "gold-A.json")))
    gb = json.load(open(os.path.join(W, "jev-trial", "gold-B.json")))
    yes = lambda role: role in ("subject", "component")
    G1 = {i: yes(ga[i]["ai_role"]) for i in ga if i in gb and i in before and ga[i].get("ai_role") and gb[i].get("ai_role")
          and yes(ga[i]["ai_role"]) == yes(gb[i]["ai_role"])}
    aud = {l.split("\t")[0]: l.split("\t")[1] for l in open(os.path.join(W, "ai-audit-2026-12-01.tsv")) if not l.startswith("id\t")}
    G2 = {i: v == "yes" for i, v in aud.items() if v in ("yes", "no")}
    role = json.load(open(os.path.join(LABELS, "jev-labels.json")))["answers"]
    direct = json.load(open(os.path.join(LABELS, "jev-about-ai.json")))["answers"]

    def jev_role(i):
        a = (role.get(i) or {}).get("ai_role")
        return None if not a else a.get("subject", 0) + a.get("component", 0) >= 0.5

    methods = {
        "word rule": lambda i: bool(before[i]["ai"]),
        "Jev, how central is AI": jev_role,
        "Jev, is this about AI": lambda i: direct[i]["yes"] >= 0.5,
        "word rule or Jev (in use)": lambda i: bool(before[i]["ai"]) or direct[i]["yes"] >= 0.5,
    }
    out = {"G1": {"n": len(G1), "ai": sum(G1.values())}, "G2": {"n": len(G2), "ai": sum(G2.values()),
           "verdicts": dict(collections.Counter(aud.values()))}, "scores": {}}
    for g, G in (("G1", G1), ("G2", G2)):
        for name, f in methods.items():
            c = collections.Counter()
            for i, truth in G.items():
                p = f(i)
                c["none" if p is None else ("t" if p == truth else "f") + ("p" if p else "n")] += 1
            n = c["tp"] + c["fp"] + c["fn"] + c["tn"]
            out["scores"].setdefault(g, {})[name] = {
                "n": n, "accuracy": round((c["tp"] + c["tn"]) / n, 4),
                "precision": round(c["tp"] / (c["tp"] + c["fp"]), 4) if c["tp"] + c["fp"] else None,
                "recall": round(c["tp"] / (c["tp"] + c["fn"]), 4) if c["tp"] + c["fn"] else None,
                "counts": {k: c[k] for k in ("tp", "fp", "fn", "tn", "none")}}
    # where the word rule and Jev disagree, over every item before the clean-up
    dis = collections.Counter()
    for i, r in before.items():
        w, j = bool(r["ai"]), direct[i]["yes"] >= 0.5
        dis["both AI" if w and j else "word rule only" if w else "Jev only" if j else "neither"] += 1
    out["agreement_all_items"] = dict(dis)
    meta = json.load(open(os.path.join(LABELS, "jev-about-ai.json")))
    out["jev_run"] = {"items": len(direct), "input_tokens": meta["input_tokens"], "cost_usd": meta.get("cost_usd"), "model": meta.get("model")}
    json.dump(out, open(os.path.join(W, "ai-flag-eval.json"), "w"), indent=1)
    for g in ("G1", "G2"):
        print(g, out[g])
        for name, s in out["scores"][g].items():
            print(f"  {name:28} n={s['n']:4} acc={s['accuracy']:.0%} precision={s['precision'] if s['precision'] is None else format(s['precision'], '.0%')} recall={s['recall'] if s['recall'] is None else format(s['recall'], '.0%')} {s['counts']}")
    print(out["agreement_all_items"], out["jev_run"])


if __name__ == "__main__":
    main()
