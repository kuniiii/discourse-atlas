"""Jev as a second, label-based placement: which of the map's 64 named clusters is a segment (or a whole episode) about?

  .venv/bin/python -I research/podcast-segments/jev_place.py [--all] --allow-paid --budget-usd 0.50

One "choice" question per call, criteria = the 64 cluster names (areas/ai-discourse/labels/names-map.json). Asked on
"<show> episode <title>: chapter <chapter title>" for each segment, and on the episode's title plus notes (as
jev.jev_prompt_text gives it) for each whole episode. Answers (probabilities only) are cached in
corpus/work/podcast-segments-jev.json; spend is printed and kept in the cache.
Without --all only the test sample (research/podcast-segments/sample-ids.json) is asked.
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts", "corpus"))
import jev  # noqa: E402
import paths  # noqa: E402

AGENT = paths.user_agent("podcast_segments")


def main(argv):
    allow, budget, rest = jev.paid_flags(argv)
    items = {json.loads(l)["id"]: json.loads(l) for l in open(paths.out("items.jsonl"))}
    segs = json.load(open(os.path.join(paths.out("work"), "podcast-segments.json")))
    names = json.load(open(os.path.join(paths.LABELS, "names-map.json")))
    crit = {f"c{k}": v["name"] for k, v in sorted(names["clusters"].items(), key=lambda x: int(x[0]))}
    q = {"cluster": {"type": "choice", "instructions": "Which topic of an atlas of AI discourse is this podcast passage about?",
                     "criteria": crit}}
    ids = sorted(i for i, r in items.items() if r["lens"] == "podcasts") if "--all" in rest else \
        json.load(open(os.path.join(ROOT, "research", "podcast-segments", "sample-ids.json")))
    path = os.path.join(paths.out("work"), "podcast-segments-jev.json")
    cache = json.load(open(path)) if os.path.exists(path) else {"answers": {}, "input_tokens": 0, "model": jev.MODEL}
    text = {}
    for i in ids:
        r = items[i]
        text[i] = jev.jev_prompt_text(r)
        for s in segs.get(i, []):
            text[f"{i}#s{s['n']}"] = f"Podcast passage ({r['source']}), from the episode \"{r['title']}\": {s['title']}"
    todo = [k for k in text if k not in cache["answers"]]
    print("to ask", len(todo), flush=True)
    stats = jev.ask_many(todo, lambda k: ({"item": text[k]}, q),
                         lambda k, res: {o: round(p, 4) for o, p in res["answers"]["cluster"]["probabilities"].items() if p >= 0.01},
                         cache, path, agent=AGENT, allow_paid=allow, budget_usd=budget, save_every=200, label="passages")
    print("cache tokens", cache["input_tokens"], "cost $", cache.get("cost_usd"))
    jev.report(stats, path)


if __name__ == "__main__":
    main(sys.argv[1:])
