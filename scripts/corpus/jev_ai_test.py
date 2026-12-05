"""Can Jev answer "is this item about AI?" better than the word rule? (Peter asked, 1 Dec 2026.)

The first trial asked "How central is AI?", which presumes some AI and made Jev call plain hardware papers AI.
This asks the direct yes/no question on the labelled items only: the trial's gold (two Opus passes that agree) and
the checkers' verdicts on the items the word rule marks as not about AI (corpus/work/ai-audit-2026-12-01.tsv).

  python3 -I scripts/corpus/jev_ai_test.py         -> corpus/work/jev-ai-test.json (labelled items only)
  python3 -I scripts/corpus/jev_ai_test.py all     -> areas/ai-discourse/labels/jev-about-ai.json (every corpus item; Peter's go, 1 Dec 2026)
  python3 -I scripts/corpus/jev_ai_test.py raw     -> areas/ai-discourse/labels/jev-about-ai-raw.json (fetched HN and arXiv history)
All are cached; reruns ask only for missing items. "all" starts from the test's answers (same model, same question).
The key is read from ~/.config/jev/env at run time and never written anywhere.
Every Jev call goes through polite (scripts/net/polite.py): it keeps Jev's slots, retries 429/503 and stops for good on 403.
"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jev_trial import MODEL, ROOT, item_text, key  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))  # scripts/net/polite.py
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
AGENT = "canon-atlas/0.4 (jev_ai_test)"

W = os.path.join(ROOT, "corpus", "work")
LABELS = os.path.join(ROOT, "areas", "ai-discourse", "labels")  # committed model and human answers (pipeline/DESIGN.md step 2)
Q = {"about_ai": {"type": "choice", "instructions": "Is this item about AI?", "criteria": {
    "yes": "AI or machine learning is central to the item: it builds, uses, studies, sells, critiques or reports on AI or "
           "machine learning systems (language models, agents, generative models, learned recognisers or predictors, AI "
           "products, AI companies, AI policy)",
    "no": "The item is about something else; AI is absent or mentioned only in passing"}}}


def main():
    items = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))}
    gold = json.load(open(os.path.join(W, "jev-trial", "gold-A.json")))
    aud = [l.split("\t")[0] for l in open(os.path.join(W, "ai-audit-2026-12-01.tsv")) if not l.startswith("id\t")]
    every = len(sys.argv) > 1 and sys.argv[1] == "all"
    ids = list(items) if every else [i for i in dict.fromkeys(list(gold) + aud) if i in items]
    path = os.path.join(LABELS, "jev-about-ai.json") if every else os.path.join(W, "jev-ai-test.json")
    test = os.path.join(W, "jev-ai-test.json")
    cache = json.load(open(path)) if os.path.exists(path) else json.load(open(test)) if every and os.path.exists(test) else \
        {"model": MODEL, "question": Q, "answers": {}, "input_tokens": 0}
    todo = [i for i in ids if i not in cache["answers"]]
    k = key()
    blocked = []  # the first polite.Blocked message: no more calls once Jev has refused us

    def ask(i):
        if blocked:
            return i, None, 0
        body = json.dumps({"model": MODEL, "state": {"item": item_text(items[i])}, "questions": Q}).encode()
        try:
            res = json.loads(polite.get("https://api.typesafe.ai/v1/systemone", agent=AGENT, data=body, method="POST", timeout=60,
                                        headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"}))
            p = res["answers"]["about_ai"]["probabilities"]
            return i, {o: round(v, 4) for o, v in p.items()}, (res.get("usage") or {}).get("input_tokens", 0)
        except polite.Blocked as e:  # Jev refused us: stop asking, never retry; the answers so far are saved below
            blocked.append(str(e))
        except Exception:  # noqa: BLE001  (no answer: the item is asked next run)
            pass
        return i, None, 0

    with ThreadPoolExecutor(6) as ex:
        for n, (i, p, tok) in enumerate(ex.map(ask, todo)):
            if p:
                cache["answers"][i] = p
                cache["input_tokens"] += tok
            if n % 300 == 0:
                json.dump(cache, open(path, "w"))
                print(f"  {n}/{len(todo)} tokens {cache['input_tokens']}", flush=True)
    cache["cost_usd"] = round(cache["input_tokens"] * 0.042e-6, 4)
    json.dump(cache, open(path, "w"))
    print("asked", len(cache["answers"]), "of", len(ids), "tokens", cache["input_tokens"], "cost $", cache["cost_usd"])
    if blocked:
        sys.exit(f"stopped: {blocked[0]}\nThe answers so far are saved in {path}; the rest are asked on a later run.")


def raw():
    """Jev's answer for every story and paper fetched by fetch_history.py, before they become corpus items: cached by
    source key ("hn:<objectID>", "arxiv:<id>") in work/jev-about-ai-raw.json. The text is built the way item_text builds
    it for corpus items of that source: a news item is its title; a paper is its title and the first 600 characters of
    its abstract."""
    import glob
    path = os.path.join(LABELS, "jev-about-ai-raw.json")
    cache = json.load(open(path)) if os.path.exists(path) else {"model": MODEL, "question": Q, "answers": {}, "input_tokens": 0}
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
    k = key()
    blocked = []  # the first polite.Blocked message: no more calls once Jev has refused us

    def ask(i):
        if blocked:
            return i, None, 0
        body = json.dumps({"model": MODEL, "state": {"item": texts[i]}, "questions": Q}).encode()
        try:
            res = json.loads(polite.get("https://api.typesafe.ai/v1/systemone", agent=AGENT, data=body, method="POST", timeout=60,
                                        headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"}))
            p = res["answers"]["about_ai"]["probabilities"]
            return i, {o: round(v, 4) for o, v in p.items()}, (res.get("usage") or {}).get("input_tokens", 0)
        except polite.Blocked as e:  # Jev refused us: stop asking, never retry; the answers so far are saved below
            blocked.append(str(e))
        except Exception:  # noqa: BLE001  (no answer: the item is asked next run)
            pass
        return i, None, 0

    with ThreadPoolExecutor(6) as ex:
        for n, (i, p, tok) in enumerate(ex.map(ask, todo)):
            if p:
                cache["answers"][i] = p
                cache["input_tokens"] += tok
            if n % 1000 == 0:
                json.dump(cache, open(path, "w"))
                print(f"  {n}/{len(todo)} tokens {cache['input_tokens']}", flush=True)
    cache["cost_usd"] = round(cache["input_tokens"] * 0.042e-6, 4)
    json.dump(cache, open(path, "w"))
    print("answered", len(cache["answers"]), "of", len(texts), "tokens", cache["input_tokens"], "cost $", cache["cost_usd"])
    if blocked:
        sys.exit(f"stopped: {blocked[0]}\nThe answers so far are saved in {path}; the rest are asked on a later run.")


if __name__ == "__main__":
    raw() if len(sys.argv) > 1 and sys.argv[1] == "raw" else main()
