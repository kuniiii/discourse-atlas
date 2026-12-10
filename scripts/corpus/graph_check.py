"""How well the names are found: precision and recall of graph_names.py on works checked by hand (tests/fixtures/graph/).

  .venv/bin/python -I scripts/corpus/graph_check.py [--show]

names_gold.jsonl is 201 works, read while the list was being typed; names_gold2.jsonl is 108 other works, read after it
was typed and before it was corrected from them. Each row is a work and what its title and first words name: "must" be
found, "may" be, or the work's "own" new name, which nothing else names. The texts themselves are not committed, so
this runs where the maps were built."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import graph_names  # noqa: E402

GOLD = {"names_gold.jsonl": 600, "names_gold2.jsonl": 330}      # and how much of the text was read
HN = [os.path.join(ROOT, "research", "hn-text", "hn_text.jsonl"), os.path.expanduser("~/Development/ai-canon-atlas/research/hn-text/hn_text.jsonl")]


def rows(path):
    return [json.loads(l) for l in open(path, encoding="utf-8")] if os.path.exists(path) else []


def texts():
    page = {"hn:" + str(d["hn_id"]): (d.get("self_text") or "") + " " + (d.get("link_desc") or "") for d in next((rows(p) for p in HN if os.path.exists(p)), [])}
    own = {d["id"]: d.get("self") or "" for d in rows(os.path.join(ROOT, "runs", "hn", "raw", "hn-text.jsonl"))}
    out = {}
    for area, folder in (("hn", "runs/hn"), ("hn-ml", "runs/hn-ml"), ("tools-for-thought", "runs/tools-for-thought"), ("ai-discourse", "corpus")):
        for r in rows(os.path.join(ROOT, folder, "items.jsonl")):
            t = r.get("text") or page.get(r["key"]) or (own.get(r["id"], "") if area == "hn" else "")
            out[area, r["id"]] = (r["title"], " ".join(t.split()))
    return out


def norm(s):
    return re.sub(r"[^a-z0-9+#]+", " ", s.lower()).strip()


def alike(a, b):
    a, b = norm(a), norm(b)
    return bool(a and b) and (a == b or f" {a} " in f" {b} " or f" {b} " in f" {a} " or a.replace(" ", "") == b.replace(" ", ""))


def score(gold, T, cut):
    things = graph_names.load()[0]
    ids = lambda s: {h[0] for h in graph_names.find(s)}
    hit = wrong = 0
    missed, extra = [], []
    for g in gold:
        title, text = T[g["area"], g["id"]]
        found = {}
        for i, w, _ in graph_names.find(text[:cut], title):
            found.setdefault(i, (things[i]["name"], w))
        seen = set()
        for i, ws in found.items():
            ok = [k for k, n in enumerate(g["names"]) if any(alike(n[0], w) for w in ws) or i in ids(n[0])]
            seen.update(ok)
            if any(g["names"][k][2] == "must" for k in ok):
                hit += 1
            elif not ok:
                wrong += 1
                extra.append((title[:50], ws[0]))
        missed += [(title[:50], n[0]) for k, n in enumerate(g["names"]) if n[2] == "must" and k not in seen]
    must = sum(n[2] == "must" for g in gold for n in g["names"])
    return hit / (hit + wrong), (must - len(missed)) / must, must, missed, extra


def main():
    T = texts()
    for f, cut in GOLD.items():
        gold = [g for g in rows(os.path.join(ROOT, "tests", "fixtures", "graph", f)) if (g["area"], g["id"]) in T]
        if not gold:
            print(f"{f}: none of its works are on this machine")
            continue
        p, r, must, missed, extra = score(gold, T, cut)
        print(f"{f}: {len(gold)} works, {must} names. precision {p:.3f}, recall {r:.3f}")
        if "--show" in sys.argv:
            print("  missed:", missed, "\n  found and not in the list checked by hand:", extra)


if __name__ == "__main__":
    main()
