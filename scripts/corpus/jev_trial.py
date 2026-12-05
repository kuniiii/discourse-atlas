"""Jev trial (1 Dec 2026): can Jev (TypeSafe) label items for the atlas's second-layer facets better than a free local
classifier? Gold labels come from two independent Opus passes; only items where both agree count. The questions that
passed (ai_role, and contribution for papers) then label every item.

  .venv/bin/python -I scripts/corpus/jev_trial.py sample                    300 items, stratified, seed 7 -> corpus/work/jev-trial/sample.json
  .venv/bin/python -I scripts/corpus/jev_trial.py jev PASS --allow-paid     PASS = plain | repeat | shuffled -> jev-PASS.json
  .venv/bin/python -I scripts/corpus/jev_trial.py label [--allow-paid] [--budget-usd USD]
                                                                            every corpus item -> areas/ai-discourse/labels/jev-labels.json
The scoring of the trial (local classifier, 5-fold CV) is kept with its result in the attic. Jev steps need a Jev key
and cost cents (scripts/corpus/jev.py).
"""
import argparse, json, os, random, sys, time, collections

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idkeys  # noqa: E402
import jev  # noqa: E402  endpoint, model, price, key, paid guard and the call-and-cache loop
AGENT = paths.user_agent("jev_trial")   # area.yaml fetch.user_agent; refuses to run without one
T = os.path.join(ROOT, "corpus", "work", "jev-trial")
MODEL = jev.MODEL
QUESTIONS = {
    "focus": {"ask": "What is this item mainly about?", "all": True, "options": {
        "end users": "AI in products and experiences for end users: how people use, interact with, learn from or are affected by AI-powered products",
        "builders": "Building with AI: developer tools, coding with AI, agent frameworks, engineering practice and workflows of the people who make AI products",
        "models and infrastructure": "Models, training, serving, data, compute, evaluation and benchmarks",
        "business and society": "Markets, funding, companies, jobs, policy, regulation, safety and social debates about AI",
        "not about AI": "Not about AI at all"}},
    "ai_role": {"ask": "How central is AI to this item?", "all": True, "options": {
        "subject": "AI is the main subject",
        "component": "AI is one component of a system, product or study that is about something else",
        "passing": "AI is mentioned only in passing",
        "none": "No AI"}},
    "contribution": {"ask": "What does this research paper mainly contribute?", "all": False, "options": {
        "system": "A new system, tool, prototype or interaction technique",
        "study": "An empirical study of people: interviews, surveys, experiments, field deployments",
        "method": "A design method, framework, taxonomy or design space",
        "position": "A position, review, critique or theory",
        "dataset": "A dataset, benchmark or evaluation method"}},
}


def sample():
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    rnd = random.Random(7)
    pick = []
    def take(f, n):
        pool = [r for r in items if f(r) and r not in pick]
        pick.extend(rnd.sample(pool, n))
    take(lambda r: r.get("venue") == "CHI", 25)
    take(lambda r: r.get("venue") == "UIST" and r.get("track") == "main", 25)
    take(lambda r: r.get("venue") == "arXiv cs.HC", 20)
    take(lambda r: r.get("venue") in ("IUI", "DIS", "C&C", "PACM HCI"), 30)
    take(lambda r: r["lens"] == "talks", 70)
    take(lambda r: r["lens"] == "news", 60)
    take(lambda r: r["lens"] == "yc", 70)
    rows = [{"id": r["id"], "lens": r["lens"], "text": jev.jev_prompt_text(r)} for r in pick]
    json.dump({"questions": QUESTIONS, "items": rows}, open(os.path.join(T, "sample.json"), "w"), ensure_ascii=False, indent=1)
    print(len(rows), collections.Counter(r["lens"] for r in rows))


def trial_pass(pass_name, allow_paid):
    if not allow_paid:
        raise SystemExit("a trial pass asks Jev about 300 items and costs cents: rerun with --allow-paid")
    S = json.load(open(os.path.join(T, "sample.json")))
    k, out, tokens = jev.key(), {}, 0
    for n, it in enumerate(S["items"]):
        qs = {}
        for q, d in QUESTIONS.items():
            if not d["all"] and it["lens"] != "research":
                continue
            opts = list(d["options"].items())
            if pass_name == "shuffled":
                random.Random(f"{it['id']}{q}").shuffle(opts)
            qs[q] = {"type": "choice", "instructions": d["ask"], "criteria": dict(opts)}
        body = jev.body({"item": it["text"]}, qs)
        t0 = time.time()
        try:
            res = json.loads(jev.polite.get(jev.URL, agent=AGENT, data=body, method="POST", timeout=60,
                                        headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"}))
        except jev.polite.Blocked as e:  # Jev refused us: stop the pass, never retry
            sys.exit(f"stopped the {pass_name} pass at item {n}: {e}\nNothing was written for this pass.")
        except Exception as e:  # noqa: BLE001
            res = {"error": str(e)[:200]}
        ans = {q: {"probabilities": a.get("probabilities"), "confidence": a.get("confidence")} for q, a in (res.get("answers") or {}).items()}
        tokens += (res.get("usage") or {}).get("input_tokens") or 0
        out[it["id"]] = {"answers": ans, "ms": round((time.time() - t0) * 1000), "model": res.get("model"), "error": res.get("error")}
        if n % 50 == 0:
            print(f"  {pass_name} {n}/{len(S['items'])} tokens {tokens}", flush=True)
    json.dump({"pass": pass_name, "input_tokens": tokens, "cost_usd": round(tokens * jev.PRICE_PER_TOKEN, 4), "answers": out},
              open(os.path.join(T, f"jev-{pass_name}.json"), "w"), indent=1)
    print(pass_name, "tokens", tokens, "cost $", round(tokens * jev.PRICE_PER_TOKEN, 4), "errors", sum(1 for v in out.values() if v["error"]))


def label_all(allow_paid, budget):
    """Label every corpus item on the questions that passed the trial (ai_role; contribution for papers).
    Answers are cached in areas/ai-discourse/labels/jev-labels.json by item id and model; reruns only ask for missing items."""
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    path = os.path.join(paths.LABELS, "jev-labels.json")
    cache = json.load(open(path)) if os.path.exists(path) else {"model": MODEL, "answers": {}, "input_tokens": 0}
    idkeys.check([(r["id"], r["key"]) for r in items if r["id"] in cache["answers"]], "labels/jev-labels.json")
    by = {r["id"]: r for r in items}
    todo = [r["id"] for r in items if r["id"] not in cache["answers"]]

    def request(i):
        r = by[i]
        qs = {q: {"type": "choice", "instructions": QUESTIONS[q]["ask"], "criteria": QUESTIONS[q]["options"]}
              for q in (["ai_role", "contribution"] if r["lens"] == "research" else ["ai_role"])}
        return {"item": jev.jev_prompt_text(r)}, qs

    stats = jev.ask_many(todo, request, lambda i, res: {q: {o: round(p, 4) for o, p in a["probabilities"].items()} for q, a in res["answers"].items()},
                         cache, path, agent=AGENT, allow_paid=allow_paid, budget_usd=budget, threads=4, save_every=500, label="items")
    idkeys.add([(i, by[i]["key"]) for i in todo if i in cache["answers"]])
    print("labelled", len(cache["answers"]), "of", len(items), "tokens", cache["input_tokens"], "cost $", cache["cost_usd"])
    jev.report(stats, path)


def cli(argv):
    ap = argparse.ArgumentParser(description="Jev trial and labels")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sample", help="draw the 300-item stratified sample")
    pj = sub.add_parser("jev", help="one trial pass over the sample")
    pj.add_argument("pass_name", choices=["plain", "repeat", "shuffled"])
    pl = sub.add_parser("label", help="label every corpus item (cached)")
    for p in (pj, pl):
        p.add_argument("--allow-paid", action="store_true", help="allow Jev calls (they cost money)")
        p.add_argument("--budget-usd", type=float, default=jev.DEFAULT_BUDGET)
    a = ap.parse_args(argv)
    if a.cmd == "sample":
        sample()
    elif a.cmd == "jev":
        trial_pass(a.pass_name, a.allow_paid)
    else:
        label_all(a.allow_paid, a.budget_usd)


if __name__ == "__main__":
    cli(sys.argv[1:])
