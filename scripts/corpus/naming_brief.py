"""Write corpus/work/naming-brief.json: what code found in each map group and current, for a model to name."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
C = lambda *p: os.path.join(ROOT, "corpus", *p)
items = {json.loads(l)["id"]: json.loads(l) for l in open(C("items.jsonl"))}
P = {p["key"]: p for p in json.load(open(C("phrases.json")))["phrases"]}
M = json.load(open(C("map.json"))); CU = json.load(open(C("currents.json")))
t = lambda i: f"[{items[i]['lens']}] " + ((f"{items[i]['title']}: {items[i].get('one_liner', '')}" if items[i]["lens"] == "yc" else items[i]["title"])[:140])
brief = {"regions": [], "clusters": [], "currents": []}
for c in M["clusters"]:
    brief[c["level"] + "s"].append({"id": c["id"], "n": c["n"], "lens": c["lens"], "parent_region": c.get("parent"),
                                    "phrases": [P[p["key"]]["display"] + f" ({p['n']})" for p in c["phrases"][:14]],
                                    "central": [t(i) for L in c["central"] for i in c["central"][L][:4]]})
for c in CU["communities"]:
    core = set(c["core"])
    brief["currents"].append({"id": c["id"], "n_items": c["n_items"], "lens": c["lens"], "core": [P[k]["display"] for k in c["core"]],
                              "more": [P[k]["display"] for k in c["phrases"] if k not in core][:20],
                              "old_currents_overlap": [f"{o['name']} ({o['shared']} of its {o['of_old']} items)" for o in c["old_overlay"][:2]],
                              "sample": [t(i) for i in sorted(c["ids"], key=lambda i: -sum(1 for k in c["core"] if i in set(P[k]["ids"])))[:8]]})
json.dump(brief, open(C("work", "naming-brief.json"), "w"), ensure_ascii=False, indent=1)
print({k: len(v) for k, v in brief.items()})
