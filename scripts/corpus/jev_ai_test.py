"""Can Jev answer "is this item about AI?" better than the word rule? (Asked 1 Dec 2026.)

The first trial asked "How central is AI?", which presumes some AI and made Jev call plain hardware papers AI.
This asks the direct yes/no question on the labelled items only: the trial's gold (two Opus passes that agree) and
the checkers' verdicts on the items the word rule marks as not about AI (corpus/work/ai-audit-2026-12-01.tsv).

  .venv/bin/python -I scripts/corpus/jev_ai_test.py         -> corpus/work/jev-ai-test.json (labelled items only)
  .venv/bin/python -I scripts/corpus/jev_ai_test.py all     -> areas/ai-discourse/labels/jev-about-ai.json
  .venv/bin/python -I scripts/corpus/jev_ai_test.py raw     -> areas/ai-discourse/labels/jev-about-ai-raw.json
"all" asks about every item build_corpus.py looks up by id: corpus items without a source key, and the full rows it
dropped (so an item the word rule misses can still be rescued by Jev). "raw" asks about every fetched HN story, arXiv
paper and venue paper, by source key. All are cached; reruns ask only for missing items, and "all" starts from the
test's answers (same model, same question).
Needs a Jev key and costs cents: add --allow-paid [--budget-usd USD] when there is something to ask (scripts/corpus/jev.py).
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idkeys  # noqa: E402
import jev  # noqa: E402  endpoint, model, price, key, paid guard and the call-and-cache loop
from build_corpus import item_key  # noqa: E402
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
AGENT = paths.user_agent("jev_ai_test")   # area.yaml fetch.user_agent; refuses to run without one

W = os.path.join(ROOT, "corpus", "work")
LABELS = paths.LABELS  # committed model and human answers (pipeline/DESIGN.md step 2)
Q = {"about_ai": {"type": "choice", "instructions": "Is this item about AI?", "criteria": {
    "yes": "AI or machine learning is central to the item: it builds, uses, studies, sells, critiques or reports on AI or "
           "machine learning systems (language models, agents, generative models, learned recognisers or predictors, AI "
           "products, AI companies, AI policy)",
    "no": "The item is about something else; AI is absent or mentioned only in passing"}}}


def pick(i, res):
    return {o: round(v, 4) for o, v in res["answers"]["about_ai"]["probabilities"].items()}


def main(argv):
    allow, budget, args = jev.paid_flags(argv)
    items = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))}
    every = args[:1] == ["all"]
    if every:
        # what build_corpus.py looks up by id: items without a source key (history items go by key, see raw()), and
        # the full rows it dropped, which Jev may still call about AI
        rows = {i: r for i, r in items.items() if not r.get("source_key")}
        dp = os.path.join(W, "dropped-not-ai.jsonl")
        if os.path.exists(dp):
            for r in map(json.loads, open(dp)):
                if not r.get("source_key") and r.get("lens") and r["id"] not in rows \
                        and not r["dropped_because"].startswith("same title"):   # repeats: their kept story is asked
                    rows[r["id"]] = r
        ids = list(rows)
    else:
        rows = items
        gold = json.load(open(os.path.join(W, "jev-trial", "gold-A.json")))
        aud = [l.split("\t")[0] for l in open(os.path.join(W, "ai-audit-2026-12-01.tsv")) if not l.startswith("id\t")]
        ids = [i for i in dict.fromkeys(list(gold) + aud) if i in items]
    path = os.path.join(LABELS, "jev-about-ai.json") if every else os.path.join(W, "jev-ai-test.json")
    test = os.path.join(W, "jev-ai-test.json")
    cache = json.load(open(path)) if os.path.exists(path) else json.load(open(test)) if every and os.path.exists(test) else \
        {"model": jev.MODEL, "question": Q, "answers": {}, "input_tokens": 0}
    if every:   # an answer cached under an id must still be about the item that id names
        idkeys.check([(i, item_key(rows[i])) for i in ids if i in cache["answers"]], "labels/jev-about-ai.json")
    todo = [i for i in ids if i not in cache["answers"]]
    stats = jev.ask_many(todo, lambda i: ({"item": jev.jev_prompt_text(rows[i])}, Q), pick, cache, path, agent=AGENT,
                         allow_paid=allow, budget_usd=budget, save_every=300, label="items")
    if every:
        idkeys.add([(i, item_key(rows[i])) for i in todo if i in cache["answers"]])
    print("asked", len(cache["answers"]), "of", len(ids), "tokens", cache["input_tokens"], "cost $", cache["cost_usd"])
    jev.report(stats, path)


def raw(argv):
    """Jev's answer for every story and paper fetched by fetch_history.py, before they become corpus items: cached by
    source key ("hn:<objectID>", "arxiv:<id>") in labels/jev-about-ai-raw.json. The text is built the way jev_prompt_text builds
    it for corpus items of that source: a news item is its title; a paper is its title and the first 600 characters of
    its abstract."""
    import glob
    allow, budget, _ = jev.paid_flags(argv)
    path = os.path.join(LABELS, "jev-about-ai-raw.json")
    cache = json.load(open(path)) if os.path.exists(path) else {"model": jev.MODEL, "question": Q, "answers": {}, "input_tokens": 0}
    texts = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "corpus", "raw", "hn", "*.json"))):
        for h in json.load(open(f))["stories"]:
            texts["hn:" + h["objectID"]] = f"News item (HN): {(h.get('title') or '').strip()}"
    for f in sorted(glob.glob(os.path.join(ROOT, "corpus", "raw", "arxiv-hc", "*.json"))):
        for p in json.load(open(f))["papers"]:
            texts["arxiv:" + p["id"]] = f"Research paper (arXiv cs.HC): {p['title']}\n{p['summary'][:600]}"
    for f in sorted(glob.glob(os.path.join(ROOT, "corpus", "raw", "venues", "*.json"))):  # venue papers taken whole
        venue = {"CHI": "CHI", "DIS": "DIS", "IUI": "IUI", "CandC": "C&C", "PACM-HCI": "PACM HCI"}[os.path.basename(f)[:-5].rsplit("-", 1)[0]]
        for p in json.load(open(f))["papers"]:
            texts["doi:" + p["doi"]] = f"Research paper ({venue}): {p['title']}" + (f"\n{p['abstract'][:600]}" if p.get("abstract") else "")
    todo = [k for k in texts if k not in cache["answers"]]
    print("to ask", len(todo), "of", len(texts), flush=True)
    stats = jev.ask_many(todo, lambda i: ({"item": texts[i]}, Q), pick, cache, path, agent=AGENT, allow_paid=allow,
                         budget_usd=budget, save_every=1000, label="fetched stories and papers")
    print("answered", len(cache["answers"]), "of", len(texts), "tokens", cache["input_tokens"], "cost $", cache["cost_usd"])
    jev.report(stats, path)


if __name__ == "__main__":
    raw(sys.argv[1:]) if sys.argv[1:2] == ["raw"] else main(sys.argv[1:])
