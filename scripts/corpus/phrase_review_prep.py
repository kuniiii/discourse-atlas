"""Step 2 prep: merge hyphen/space variants by code, then write 4 review files grouped by head word.
Each row: key, display, document frequency, frequency per lens, one example title (shortest item with the phrase)."""
import json, os, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import paths  # noqa: E402  the area: areas/<name>/ (--area or DAP_AREA; default ai-discourse)
W = os.path.join(ROOT, "corpus", "work")
LABELS = paths.LABELS  # committed model and human answers (pipeline/DESIGN.md step 2)
C = json.load(open(os.path.join(W, "candidates.json")))
items = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(ROOT, "corpus", "items.jsonl"))}
groups = collections.defaultdict(list)
for c in C:
    groups[c["key"].replace("-", " ")].append(c)
merged = []
for g in groups.values():
    g.sort(key=lambda c: -c["df"])
    top = dict(g[0])
    if len(g) > 1:
        ids = set().union(*[set(c["ids"]) for c in g])
        lens = collections.Counter(items[i]["lens"] for i in ids)
        top.update(ids=sorted(ids), df=len(ids), df_lens=dict(lens), variants=[c["key"] for c in g[1:]])
    merged.append(top)
json.dump(merged, open(os.path.join(LABELS, "candidates_merged.json"), "w"), ensure_ascii=False)
merged.sort(key=lambda c: (c["head"], -c["df"]))
import glob, sys
if "--new" in sys.argv:  # only candidates no reviewer has typed yet, in N files (default 3)
    seen = set()
    for f in glob.glob(os.path.join(LABELS, "review-out-*.tsv")):
        seen |= {l.split("\t")[0] for l in open(f).read().splitlines()[1:]}
    merged = [c for c in merged if c["key"] not in seen]
    nfiles = int(sys.argv[sys.argv.index("--new") + 1]) if len(sys.argv) > sys.argv.index("--new") + 1 else 3
    size = len(merged) / nfiles
    chunks, cur = [], []
    for c in merged:
        if len(cur) >= size and cur[-1]["head"] != c["head"] and len(chunks) < nfiles - 1:
            chunks.append(cur); cur = []
        cur.append(c)
    chunks.append(cur)
    first = int(sys.argv[sys.argv.index("--start") + 1]) if "--start" in sys.argv else 1  # keep earlier rounds' files
    for k, ch in enumerate(chunks, first):
        with open(os.path.join(W, f"review-in-new{k}.tsv"), "w") as f:
            f.write("key\tdisplay\tdf\ttalks\tresearch\tnews\tyc\tpodcasts\texample\n")
            for c in ch:
                ex = min(((items[i].get("one_liner") or items[i]["title"]) if items[i]["lens"] == "yc" else items[i]["title"] for i in c["ids"]), key=len)[:90]
                l = c["df_lens"]
                f.write(f"{c['key']}\t{c['display']}\t{c['df']}\t{l.get('talks',0)}\t{l.get('research',0)}\t{l.get('news',0)}\t{l.get('yc',0)}\t{l.get('podcasts',0)}\t{ex}\n")
        print("new", k, len(ch))
    open(os.path.join(W, "all-keys.txt"), "w").write("\n".join(sorted(c["key"] for c in json.load(open(os.path.join(LABELS, "candidates_merged.json"))))) + "\n")
    sys.exit(0)
# group by head into 4 roughly equal chunks without splitting a head
chunks, cur, size = [], [], len(merged) / 4
for c in merged:
    if len(cur) >= size and cur[-1]["head"] != c["head"] and len(chunks) < 3:
        chunks.append(cur); cur = []
    cur.append(c)
chunks.append(cur)
for k, ch in enumerate(chunks, 1):
    with open(os.path.join(W, f"review-in-{k}.tsv"), "w") as f:
        f.write("key\tdisplay\tdf\ttalks\tresearch\tnews\tyc\texample\n")
        for c in ch:
            ex = min(((items[i].get("one_liner") or items[i]["title"]) if items[i]["lens"] == "yc" else items[i]["title"] for i in c["ids"]), key=len)[:90]
            l = c["df_lens"]
            f.write(f"{c['key']}\t{c['display']}\t{c['df']}\t{l.get('talks',0)}\t{l.get('research',0)}\t{l.get('news',0)}\t{l.get('yc',0)}\t{ex}\n")
    print(k, len(ch), ch[0]["head"], "->", ch[-1]["head"])
print(len(merged), "after merging hyphen variants")
open(os.path.join(W, "all-keys.txt"), "w").write("\n".join(sorted(c["key"] for c in merged)) + "\n")
