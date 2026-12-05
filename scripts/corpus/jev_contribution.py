"""Jev's "What does this research paper mainly contribute?" for every research item that has no label yet (the papers the
history and the whole venues added). Same question, options and model as the trial that kept it (85% on the Opus gold,
corpus/README.md); answers cached by id in areas/ai-discourse/labels/jev-labels.json next to the earlier ones.

  .venv/bin/python -I scripts/corpus/jev_contribution.py [--allow-paid] [--budget-usd USD]
Needs a Jev key and costs cents when there is something to ask (scripts/corpus/jev.py).
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
import idkeys  # noqa: E402
import jev  # noqa: E402  endpoint, model, price, key, paid guard and the call-and-cache loop
from jev_trial import QUESTIONS, ROOT  # noqa: E402
AGENT = paths.user_agent("jev_contribution")   # area.yaml fetch.user_agent; refuses to run without one


def main(argv):
    allow, budget, _ = jev.paid_flags(argv)
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    path = os.path.join(paths.LABELS, "jev-labels.json")
    cache = json.load(open(path))
    idkeys.check([(r["id"], r["key"]) for r in items if r["id"] in cache["answers"]], "labels/jev-labels.json")
    by = {r["id"]: r for r in items}
    todo = [r["id"] for r in items if r["lens"] == "research" and "contribution" not in (cache["answers"].get(r["id"]) or {})]
    print("to label", len(todo), flush=True)
    q = {"contribution": {"type": "choice", "instructions": QUESTIONS["contribution"]["ask"], "criteria": QUESTIONS["contribution"]["options"]}}
    stats = jev.ask_many(todo, lambda i: ({"item": jev.jev_prompt_text(by[i])}, q),
                         lambda i, res: {o: round(p, 4) for o, p in res["answers"]["contribution"]["probabilities"].items()},
                         cache, path, agent=AGENT, allow_paid=allow, budget_usd=budget, save_every=1000,
                         store=lambda c, i, a: c["answers"].setdefault(i, {}).__setitem__("contribution", a), label="research items")
    idkeys.add([(i, by[i]["key"]) for i in todo if i in cache["answers"]])
    print("labelled", sum(1 for r in items if r["lens"] == "research" and "contribution" in (cache["answers"].get(r["id"]) or {})),
          "of", sum(1 for r in items if r["lens"] == "research"), "research items; cache tokens", cache["input_tokens"], "cost $", cache["cost_usd"])
    jev.report(stats, path)


if __name__ == "__main__":
    main(sys.argv[1:])
