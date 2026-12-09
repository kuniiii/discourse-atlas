"""Peter's use case on a candidate space, and example neighbourhoods before and after.

  .venv/bin/python -I probe.py "VARIANT NAME" ["VARIANT NAME" ...]     names as in results.json; the first is "before"

Seed: "interfaces for agentic development environments" (research/flaneur/probe.py). The query is embedded with the
variant's model (and prefix) and placed "as if" it were an item of each lens (asif, as in the flaneur probe); one
merged ranking by cosine over works. Targets:
  multiplayer-8   the 8 works with "multiplayer" about agents, picked by hand in research/flaneur/out/probe.json
  collab-dev      works whose full text matches one of the flaneur probe's four collaboration families AND a
                  software-development word (regexes copied from research/flaneur/probe.py)
Writes probe.json and probe.txt here.
"""
import json, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spaces as S  # noqa: E402
import texts as T  # noqa: E402
from fastembed import TextEmbedding  # noqa: E402

SEED = "interfaces for agentic development environments"
EXAMPLES = ["R797", "Y274", "Y1139", "H16954", "H16702", "A5598"]
FAM = [r"multi-?player",
       r"human[- ](ai|agent|llm|machine)[- ]?(agent )?(collaborat|team|co-?creat|partner)|human[- ]agent|"
       r"(collaborat\w*|team\w*) with (an? )?(ai |llm |coding |autonomous )?agents?|mixed[- ]initiative|pair[- ]programm|"
       r"(ai|agent)s? (as )?(an? )?(teammate|co-?worker|colleague|collaborator)",
       r"multi[- ]?agent|multiple agents|orchestrat|(background|parallel|async(hronous)?|cloud|remote) (coding |ai )?agents?|"
       r"agent (team|fleet|swarm)s?|(team|fleet|swarm|army|dozen)s? (of )?(ai |coding )?agents",
       r"shared (workspace|canvas|context|session|drive|memory)|collaborative (coding|programming|editor|workspace|canvas|ide|ai engineering)"]
DEV = re.compile(r"\b(coding agents?|coding assistants?|code generation|codebases?|code review|programm(ing|ers?)|"
                 r"software (engineer\w*|develop\w*)|developers?|repositor\w+|pull requests?|vibe cod\w+|"
                 r"agentic (coding|engineering|development))\b|\bIDEs?\b", re.I)
FULL = [r["title"] + " " + T.full(r) for r in S.ITEMS]
COLLAB = np.array([any(re.search(p, t, re.I) for p in FAM) and bool(DEV.search(t)) for t in FULL]) & S.WORK
pj = json.load(open(os.path.join(S.ROOT, "research", "flaneur", "out", "probe.json")))
GAMES = {"A5849", "V1590", "V2529"}
MP8 = [d["id"] for d in pj["multiplayer_items"] if d["id"] not in GAMES]
ID = {r["id"]: n for n, r in enumerate(S.ITEMS)}
LINES, OUT = [], {}


def say(*a):
    s = " ".join(str(x) for x in a)
    LINES.append(s)
    print(s, flush=True)


def label(i):
    r = S.ITEMS[i]
    return f"{r['id']:7} {r['lens']:8} {T.title(r)[:84]}"


QPREFIX = {"BAAI/bge-base-en-v1.5": "Represent this sentence for searching relevant passages: ",
           "mixedbread-ai/mxbai-embed-large-v1": "Represent this sentence for searching relevant passages: ",
           "nomic-ai/nomic-embed-text-v1.5": "search_query: ", "google/embeddinggemma-300m": "task: search result | query: "}
R = json.load(open(os.path.join(HERE, "results.json")))
models = {}
QMODE = os.environ.get("RICH_QUERY", "query")  # query: the seed embedded as a search query (the model's query prefix);
                                               # text: embedded like an item (the space's own prefix)
for name in sys.argv[1:]:
    v = R[name]["variant"]
    src = v["src"][0] if isinstance(v["src"], list) else v["src"]
    meta = json.load(open(os.path.join(HERE, "emb", src + ".json")))
    if meta["model"] not in models:
        models[meta["model"]] = TextEmbedding(model_name=meta["model"], threads=8)
    qp = QPREFIX.get(meta["model"], meta["prefix"]) if QMODE == "query" else meta["prefix"]
    q = np.array(list(models[meta["model"]].embed([qp + SEED]))[0], dtype=np.float32)
    q /= np.linalg.norm(q)
    sp = S.Space(v)
    Q = sp.query(q)
    s = np.full(S.N, -9.0, dtype=np.float32)
    for L in S.LENSES:
        m = S.LENS == L
        s[m] = sp.X[m] @ Q[L]
    s[~S.WORK] = -9
    order = np.argsort(-s)
    rank = np.empty(S.N, int)
    rank[order] = np.arange(1, S.N + 1)
    say(f"\n==== {name}   (seed placed as {QMODE})")
    o = {"per_lens": {}, "mix30": {}, "seed_as": QMODE}
    for L in S.LENSES:
        top = [i for i in order[:3000] if S.LENS[i] == L][:5]
        say(f"-- {L}")
        for i in top:
            say(f"   {s[i]:.3f} #{rank[i]:<5} {label(i)}")
        o["per_lens"][L] = [{"id": S.ITEMS[i]["id"], "cos": round(float(s[i]), 3), "rank": int(rank[i])} for i in top]
    o["mix30"] = {L: int((S.LENS[order[:30]] == L).sum()) for L in S.LENSES}
    say("lens mix of the 30 nearest:", o["mix30"])
    mp = sorted((int(rank[ID[i]]), i) for i in MP8)
    o["multiplayer8"] = {"ranks": mp, "median": float(np.median([r for r, _ in mp])),
                         "top100": sum(r <= 100 for r, _ in mp), "top500": sum(r <= 500 for r, _ in mp)}
    say("multiplayer-8 (by hand) ranks:", mp, "median", o["multiplayer8"]["median"])
    cr = rank[COLLAB]
    o["collab_dev"] = {"n": int(COLLAB.sum()), "median": float(np.median(cr)), "top100": int((cr <= 100).sum()),
                       "top500": int((cr <= 500).sum()), "share_of_top100": round(float(COLLAB[order[:100]].mean()), 3)}
    say("collab-dev works:", o["collab_dev"], f"(base rate {COLLAB.sum() / S.WORK.sum():.3f})")
    say("collab-dev in the 15 nearest:", [label(i) for i in order[:40] if COLLAB[i]][:6])
    rows, nn = S.knn(sp.X, k=8, rows=np.array([ID[e] for e in EXAMPLES]))
    o["examples"] = {}
    for r, row in zip(rows, nn):
        say(f"-- neighbours of {label(r)}")
        for j in row:
            say(f"      {float(sp.X[r] @ sp.X[j]):.3f} {label(j)}")
        o["examples"][S.ITEMS[r]["id"]] = [S.ITEMS[j]["id"] for j in row]
    OUT[name] = o
sfx = "" if QMODE == "query" else "-astext"
json.dump(OUT, open(os.path.join(HERE, f"probe{sfx}.json"), "w"), indent=1)
open(os.path.join(HERE, f"probe{sfx}.txt"), "w").write("\n".join(LINES) + "\n")
