"""(b, continued) Does meaning already hold the product link? For each product phrase found in research and in
another lens, are items naming the same product among a paper's 15 nearest items? Space: the title-only space the
map used on 3 Dec 2026 (bge-base, centred per lens), rows in the order of corpus/items.jsonl. No fetch."""
import collections, json, re
import numpy as np
from common import *

its = items(); by_id = {it["id"]: it for it in its}
LENS = {it["id"]: it["lens"] for it in its}
P = json.load(open(os.path.join(ROOT, "corpus", "phrases.json")))["phrases"]
PT = {p["key"]: p for p in P if p.get("keep")}
prod = [p for p in PT.values() if p["type"] in ("product", "org")]
cross = [p for p in prod if p["df_lens"].get("research", 0) >= 3 and sum(1 for l, c in p["df_lens"].items() if l != "research" and c >= 3) >= 1]
J = {}
# 5. does meaning already hold the product link? (title-only space, centred: the map's space on 3 Dec)
E = np.load(os.path.join(ROOT, "corpus", "work", "emb-bge-base-en-v1.5-short-centred.npy")).astype(np.float32)
eid = json.load(open(os.path.join(ROOT, "corpus", "work", "emb-ids.json")))
assert eid == [it["id"] for it in its]
assert len(eid) == len(E), (len(eid), E.shape)
epos = {i: k for k, i in enumerate(eid)}
E /= np.linalg.norm(E, axis=1, keepdims=True)
res = []
for p in sorted(cross, key=lambda p: -p["df"]):
    if p["type"] != "product":
        continue
    ids = [i for i in p["ids"] if i in epos]
    r_ids = [i for i in ids if LENS[i] == "research"]; o_ids = [i for i in ids if LENS[i] != "research"]
    if len(r_ids) < 5 or len(o_ids) < 5:
        continue
    key = p["key"]
    in_title = [i for i in r_ids if re.search(r"\b" + re.escape(p["display"]) + r"\b", by_id[i]["title"], re.I)]
    only_abs = [i for i in r_ids if i not in in_title]
    S = E[[epos[i] for i in r_ids]] @ E.T
    carriers = np.zeros(len(E), bool); carriers[[epos[i] for i in ids]] = True
    hit15 = []
    for k, i in enumerate(r_ids):
        s = S[k].copy(); s[epos[i]] = -9
        top = np.argpartition(-s, 15)[:15]
        hit15.append(int(carriers[top].sum()))
    res.append(dict(product=p["display"], research=len(r_ids), other_lenses=len(o_ids), research_name_in_title=len(in_title),
                    research_name_only_in_abstract=len(only_abs),
                    papers_with_no_carrier_among_15_nearest=sum(1 for h in hit15 if h == 0),
                    papers_with_no_carrier_among_15_nearest_name_only_in_abstract=sum(1 for h, i in zip(hit15, r_ids) if h == 0 and i in only_abs)))
J["meaning_vs_product"] = res
tr = sum(r["research"] for r in res); tn = sum(r["papers_with_no_carrier_among_15_nearest"] for r in res); ta = sum(r["research_name_only_in_abstract"] for r in res)
J["meaning_vs_product_total"] = dict(products=len(res), paper_product_links=tr, name_only_in_abstract=ta, no_same_product_item_among_15_nearest=tn)
print("meaning against product links (title-only space):", J["meaning_vs_product_total"])
for r in res[:25]:
    print("   ", r)
json.dump(J, open(os.path.join(OUT, "product_vs_meaning.json"), "w"), ensure_ascii=False, indent=1, default=str)
