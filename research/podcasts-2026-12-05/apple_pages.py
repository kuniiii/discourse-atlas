import csv, os, re, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "net"))
import polite
D = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(D, "cache", "apple-pages"); os.makedirs(C, exist_ok=True)
AG = "canon-atlas/0.4 (podcast research)"
out = {}
for r in csv.DictReader(open(os.path.join(D, "candidates.tsv")), delimiter="\t"):
    f = os.path.join(C, r["apple_id"] + ".html")
    if not os.path.exists(f):
        try:
            open(f, "wb").write(polite.get(f"https://podcasts.apple.com/us/podcast/id{r['apple_id']}", agent=AG, timeout=60))
        except Exception as e:
            print(r["key"], "FAILED", repr(e)[:150]); continue
    h = open(f, encoding="utf-8", errors="replace").read()
    m = re.search(r"([0-9.,]+K?) Ratings", h); a = re.search(r'ratingAverage":([0-9.]+)', h)
    n = m.group(1) if m else None
    nv = None
    if n:
        nv = float(n.rstrip("K").replace(",", "")) * (1000 if n.endswith("K") else 1)
    out[r["key"]] = {"ratings": nv, "ratings_text": n, "avg": float(a.group(1)) if a else None, "url": f"https://podcasts.apple.com/us/podcast/id{r['apple_id']}"}
    print(r["key"], n, a.group(1) if a else None, flush=True)
json.dump(out, open(os.path.join(D, "apple-ratings.json"), "w"), indent=1)
