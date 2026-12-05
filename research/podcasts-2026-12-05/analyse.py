"""Per candidate show: episodes in the window, and crossover with our conference speakers and UIST/S2 venue authors."""
import csv, json, os, re, sys, statistics, collections, html
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "corpus"))
from parse_podcasts import episodes
D = os.path.dirname(os.path.abspath(__file__))
WT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SP = os.path.join(WT, "corpus/raw/spoken")
items = [json.loads(l) for l in open(os.path.join(WT, "corpus/items.jsonl"))]
NAME_OK = re.compile(r"^[A-Z][a-zA-Z'’.-]+( [A-Z][a-zA-Z'’.-]+){1,3}$")
spk = collections.defaultdict(set)   # name -> set of talk groups
for i in items:
    if i["lens"] == "talks":
        for s in i.get("speakers") or []:
            s = s.strip()
            if NAME_OK.match(s) and len(s) >= 7:
                spk[s].add("design" if i["source_group"] in ("Figma Config", "Hatch") else "aie")
auth = set()
for p in json.load(open(os.path.join(WT, "corpus/raw/uist-s2.json"))):
    for a in p.get("authors") or []:
        n = a.get("name") or ""
        if NAME_OK.match(n) and not re.search(r"\b[A-Z]\.", n) and len(n) >= 9:
            auth.add(n)
v = json.load(open(os.path.join(WT, "corpus/raw/venue-abstracts-s2.json")))
for p in (v.values() if isinstance(v, dict) else v):
    for a in (p or {}).get("authors") or []:
        n = a.get("name") or ""
        if NAME_OK.match(n) and not re.search(r"\b[A-Z]\.", n) and len(n) >= 9:
            auth.add(n)
auth -= set(spk)
print("speakers", len(spk), "authors", len(auth), file=sys.stderr)
def strip(h): return html.unescape(re.sub(r"<[^>]+>", " ", h or ""))
def rx(names):
    names = sorted(names, key=len, reverse=True)
    return [re.compile(r"(?<![\w])" + "|".join(re.escape(n) for n in names[k:k+400]) + r"(?![\w])") for k in range(0, len(names), 400)]
RS, RA = rx(spk), rx(auth)
out = []
for r in csv.DictReader(open(os.path.join(D, "candidates.tsv")), delimiter="\t"):
    k = r["key"]
    f = os.path.join(SP, k, "feed.xml") if os.path.exists(os.path.join(SP, k)) else os.path.join(D, "cache/feeds", k + ".xml")
    raw = open(f, "rb").read()
    E = [e for e in episodes(raw, "2025-01-01") if e["date"] <= "2026-11-30"]
    full = [e for e in E if (e["episode_type"] or "full") == "full"]
    durs = [e["duration"] for e in full if e["duration"]]
    hits = collections.Counter(); ahits = collections.Counter(); eps_hit = 0
    per_ep = []
    for e in full:
        t = e["title"] + " \n " + strip(e["notes_html"])[:6000]
        s = {m.group(0) for R in RS for m in R.finditer(t)}
        a = {m.group(0) for R in RA for m in R.finditer(t)}
        per_ep.append((s, a))
    n = len(per_ep) or 1
    cnt = collections.Counter(x for s, _ in per_ep for x in s)
    hosts = {x for x, c in cnt.items() if c >= max(4, 0.25 * n)}   # the show's own hosts and sponsors read in every episode
    acnt = collections.Counter(x for _, a in per_ep for x in a)
    ahosts = {x for x, c in acnt.items() if c >= max(4, 0.25 * n)}
    S = collections.Counter(); A = collections.Counter(); eh = 0
    for s, a in per_ep:
        s -= hosts; a -= ahosts
        S.update(s); A.update(a); eh += bool(s)
    out.append({"key": k, "label": r["label"], "side": r["side"], "apple_id": r["apple_id"], "feed": r["feed"],
                "episodes": len(E), "full": len(full), "median_min": round(statistics.median(durs) / 60) if durs else None,
                "first": min((e["date"] for e in E), default=None), "last": max((e["date"] for e in E), default=None),
                "speakers": len(S), "speaker_eps": eh, "speakers_list": S.most_common(40), "hosts_dropped": sorted(hosts),
                "authors": len(A), "authors_list": A.most_common(15), "per_week": round(len(full) / (100 / 1), 2)})
json.dump(out, open(os.path.join(D, "analysis.json"), "w"), indent=1, ensure_ascii=False)
for o in sorted(out, key=lambda o: -o["speakers"]):
    print(f"{o['key']:15s} {o['side']:14s} eps {o['episodes']:4d} full {o['full']:4d} min {o['median_min']} spk {o['speakers']:3d} in {o['speaker_eps']:3d} eps | auth {o['authors']:3d} | hosts {o['hosts_dropped'][:3]} | {[x for x,_ in o['speakers_list'][:6]]}")
