"""Jev trial (Peter's OK, 1 Dec 2026): can Jev (TypeSafe) label items for the atlas's second-layer facets better
than a free local classifier? Gold labels come from two independent Opus passes; only items where both agree count.

  python3 -I scripts/corpus/jev_trial.py sample            300 items, stratified, seed 7 -> corpus/work/jev-trial/sample.json
  python3 -I scripts/corpus/jev_trial.py jev PASS          PASS = plain | repeat | shuffled -> jev-PASS.json
  .venv/bin/python -I scripts/corpus/jev_trial.py score    local classifier (5-fold CV) and the scores -> result.json
The key is read from ~/.config/jev/env at run time and never written anywhere.
Every Jev call goes through polite (scripts/net/polite.py): it keeps Jev's slots, retries 429/503 and stops for good on 403.
"""
import json, os, random, re, sys, time, collections

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "net"))  # scripts/net/polite.py
import polite  # noqa: E402  every outside request goes through the shared limiter (scripts/net/polite.py)
AGENT = "canon-atlas/0.4 (jev_trial)"
T = os.path.join(ROOT, "corpus", "work", "jev-trial")
MODEL = "jev-1.14.0"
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


def item_text(r):
    head = {"talks": "Conference talk title", "research": f"Research paper ({r.get('venue')})", "news": f"News item ({r['source_label']})",
            "yc": "Y Combinator company", "podcasts": f"Podcast episode ({r['source_label']})"}[r["lens"]]
    body = r.get("one_liner", "") + (". " if r.get("one_liner") else "") + (r.get("text") or "")
    return f"{head}: {r['title']}" + (f"\n{body[:600]}" if body.strip() else "")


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
    rows = [{"id": r["id"], "lens": r["lens"], "text": item_text(r)} for r in pick]
    json.dump({"questions": QUESTIONS, "items": rows}, open(os.path.join(T, "sample.json"), "w"), ensure_ascii=False, indent=1)
    print(len(rows), collections.Counter(r["lens"] for r in rows))


def key():
    s = open(os.path.expanduser("~/.config/jev/env")).read()
    return re.search(r"^\s*(?:export\s+)?(?:JEV|TYPESAFE)_API_KEY\s*=\s*[\"']?([^\"'\s]+)", s, re.M).group(1)


def jev(pass_name):
    S = json.load(open(os.path.join(T, "sample.json")))
    k, out, tokens = key(), {}, 0
    for n, it in enumerate(S["items"]):
        qs = {}
        for q, d in QUESTIONS.items():
            if not d["all"] and it["lens"] != "research":
                continue
            opts = list(d["options"].items())
            if pass_name == "shuffled":
                random.Random(f"{it['id']}{q}").shuffle(opts)
            qs[q] = {"type": "choice", "instructions": d["ask"], "criteria": dict(opts)}
        body = json.dumps({"model": MODEL, "state": {"item": it["text"]}, "questions": qs}).encode()
        t0 = time.time()
        try:
            res = json.loads(polite.get("https://api.typesafe.ai/v1/systemone", agent=AGENT, data=body, method="POST", timeout=60,
                                        headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"}))
        except polite.Blocked as e:  # Jev refused us: stop the pass, never retry
            sys.exit(f"stopped the {pass_name} pass at item {n}: {e}\nNothing was written for this pass.")
        except Exception as e:  # noqa: BLE001
            res = {"error": str(e)[:200]}
        ans = {q: {"probabilities": a.get("probabilities"), "confidence": a.get("confidence")} for q, a in (res.get("answers") or {}).items()}
        tokens += (res.get("usage") or {}).get("input_tokens") or 0
        out[it["id"]] = {"answers": ans, "ms": round((time.time() - t0) * 1000), "model": res.get("model"), "error": res.get("error")}
        if n % 50 == 0:
            print(f"  {pass_name} {n}/{len(S['items'])} tokens {tokens}", flush=True)
    json.dump({"pass": pass_name, "input_tokens": tokens, "cost_usd": round(tokens * 0.042e-6, 4), "answers": out},
              open(os.path.join(T, f"jev-{pass_name}.json"), "w"), indent=1)
    print(pass_name, "tokens", tokens, "cost $", round(tokens * 0.042e-6, 4), "errors", sum(1 for v in out.values() if v["error"]))


if __name__ == "__main__":
    if sys.argv[1] != "label":
        {"sample": sample, "jev": lambda: jev(sys.argv[2])}[sys.argv[1]]()


def label_all():
    """Label every corpus item on the questions that passed the trial (ai_role; contribution for papers).
    Answers are cached in areas/ai-discourse/labels/jev-labels.json by item id and model; reruns only ask for missing items."""
    from concurrent.futures import ThreadPoolExecutor
    items = [json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))]
    path = os.path.join(ROOT, "areas", "ai-discourse", "labels", "jev-labels.json")
    cache = json.load(open(path)) if os.path.exists(path) else {"model": MODEL, "answers": {}, "input_tokens": 0}
    todo = [r for r in items if r["id"] not in cache["answers"]]
    k = key()
    blocked = []  # the first polite.Blocked message: no more calls once Jev has refused us

    def ask(r):
        if blocked:
            return r["id"], None, 0
        qs = {q: {"type": "choice", "instructions": QUESTIONS[q]["ask"], "criteria": QUESTIONS[q]["options"]}
              for q in (["ai_role", "contribution"] if r["lens"] == "research" else ["ai_role"])}
        body = json.dumps({"model": MODEL, "state": {"item": item_text(r)}, "questions": qs}).encode()
        try:
            res = json.loads(polite.get("https://api.typesafe.ai/v1/systemone", agent=AGENT, data=body, method="POST", timeout=60,
                                        headers={"Authorization": f"Bearer {k}", "Content-Type": "application/json"}))
            return r["id"], {q: {o: round(p, 4) for o, p in a["probabilities"].items()} for q, a in res["answers"].items()}, (res.get("usage") or {}).get("input_tokens", 0)
        except polite.Blocked as e:  # Jev refused us: stop asking, never retry; the answers so far are saved below
            blocked.append(str(e))
        except Exception:  # noqa: BLE001  (no answer: the item is asked next run)
            pass
        return r["id"], None, 0

    with ThreadPoolExecutor(4) as ex:
        for n, (iid, ans, tok) in enumerate(ex.map(ask, todo)):
            if ans:
                cache["answers"][iid] = ans
                cache["input_tokens"] += tok
            if n % 500 == 0:
                json.dump(cache, open(path, "w"))
                print(f"  {n}/{len(todo)} tokens {cache['input_tokens']}", flush=True)
    cache["cost_usd"] = round(cache["input_tokens"] * 0.042e-6, 4)
    json.dump(cache, open(path, "w"))
    print("labelled", len(cache["answers"]), "of", len(items), "tokens", cache["input_tokens"], "cost $", cache["cost_usd"])
    if blocked:
        sys.exit(f"stopped: {blocked[0]}\nThe answers so far are saved in {path}; the rest are asked on a later run.")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "label":
    label_all()
