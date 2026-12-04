"""(c, continued) Hacker News stories about a corpus paper under another URL: the story's title is the paper's title,
its start, or its part before the colon (5+ words). No fetch. Writes out/hn_title_match.json."""
import json, re
from common import *
its = items()
def norm(t):
    t = re.sub(r"\s*\[(pdf|video)\]|\s*\((19|20)\d\d\)\s*$", "", t or "", flags=re.I)
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()
res = [(norm(it["title"]), it) for it in its if it["lens"] == "research" and not it.get("twin_of")]
full = {}; head = {}
for t, it in res:
    full.setdefault(t, it)
    h = norm(it["title"].split(":")[0])
    if len(h.split()) >= 5:
        head.setdefault(h, it)
out = []
for it in its:
    if it["lens"] != "news":
        continue
    t = norm(re.sub(r"^(show hn|ask hn|tell hn):\s*", "", it["title"], flags=re.I))
    if len(t.split()) < 5:
        continue
    hit = full.get(t) or head.get(t) or next((p for pt, p in res if pt.startswith(t + " ")), None) or \
          next((p for pt, p in res if len(pt.split()) >= 5 and t.startswith(pt + " ")), None)
    if hit:
        out.append(dict(hn=it["id"], hn_title=it["title"], points=it.get("hn_points"), url=it.get("ext_url"), paper=hit["id"], paper_title=hit["title"],
                        venue=hit.get("venue") or hit["source_label"]))
json.dump(out, open(os.path.join(OUT, "hn_title_match.json"), "w"), ensure_ascii=False, indent=1)
print("HN stories that are a corpus paper by title:", len(out), "of", sum(1 for it in its if it["lens"] == "news"))
for o in out:
    print("   ", o["hn"], o["points"], "|", o["hn_title"][:70], "|", (o["url"] or "")[:45], "->", o["paper"], o["venue"], "|", o["paper_title"][:60])
