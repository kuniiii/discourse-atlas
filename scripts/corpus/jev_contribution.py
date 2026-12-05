"""Jev's "What does this research paper mainly contribute?" for every research item that has no label yet (the papers the
history and the whole venues added). Same question, options and model as the trial that kept it (85% on the Opus gold,
corpus/README.md); answers cached by id in areas/ai-discourse/labels/jev-labels.json next to the earlier ones.

  python3 -I scripts/corpus/jev_contribution.py
The key is read from ~/.config/jev/env at run time and never written anywhere.
Every Jev call goes through polite (scripts/net/polite.py): it keeps Jev's slots, retries 429/503 and stops for good on 403.
"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from jev_trial import MODEL, QUESTIONS, ROOT, item_text, key  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))  # scripts/net/polite.py
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
AGENT = "canon-atlas/0.4 (jev_contribution)"


def main():
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    path = os.path.join(ROOT, "areas", "ai-discourse", "labels", "jev-labels.json")
    cache = json.load(open(path))
    todo = [r for r in items if r["lens"] == "research" and "contribution" not in (cache["answers"].get(r["id"]) or {})]
    print("to label", len(todo), flush=True)
    q = {"contribution": {"type": "choice", "instructions": QUESTIONS["contribution"]["ask"], "criteria": QUESTIONS["contribution"]["options"]}}
    k = key()
    blocked = []  # the first polite.Blocked message: no more calls once Jev has refused us

    def ask(r):
        if blocked:
            return r["id"], None, 0
        body = json.dumps({"model": MODEL, "state": {"item": item_text(r)}, "questions": q}).encode()
        try:
            res = json.loads(polite.get("https://api.typesafe.ai/v1/systemone", agent=AGENT, data=body, method="POST", timeout=60,
                                        headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"}))
            return r["id"], {o: round(p, 4) for o, p in res["answers"]["contribution"]["probabilities"].items()}, (res.get("usage") or {}).get("input_tokens", 0)
        except polite.Blocked as e:  # Jev refused us: stop asking, never retry; the answers so far are saved below
            blocked.append(str(e))
        except Exception:  # noqa: BLE001  (no answer: the item is asked next run)
            pass
        return r["id"], None, 0

    with ThreadPoolExecutor(6) as ex:
        for n, (i, p, tok) in enumerate(ex.map(ask, todo)):
            if p:
                cache["answers"].setdefault(i, {})["contribution"] = p
                cache["input_tokens"] += tok
            if n % 1000 == 0:
                json.dump(cache, open(path, "w"))
                print(f"  {n}/{len(todo)} tokens {cache['input_tokens']}", flush=True)
    cache["cost_usd"] = round(cache["input_tokens"] * 0.042e-6, 4)
    json.dump(cache, open(path, "w"))
    print("labelled", sum(1 for r in items if r["lens"] == "research" and "contribution" in (cache["answers"].get(r["id"]) or {})),
          "of", sum(1 for r in items if r["lens"] == "research"), "research items; cache tokens", cache["input_tokens"], "cost $", cache["cost_usd"])
    if blocked:
        sys.exit(f"stopped: {blocked[0]}\nThe answers so far are saved in {path}; the rest are asked on a later run.")


if __name__ == "__main__":
    main()
