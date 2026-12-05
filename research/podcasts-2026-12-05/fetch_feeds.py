import csv, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "scripts", "net"))
import polite
D = os.path.dirname(os.path.abspath(__file__))
C = os.path.join(D, "cache", "feeds"); os.makedirs(C, exist_ok=True)
AG = "canon-atlas/0.4 (podcast research)"
SKIP = {"latentspace", "lenny", "howiai", "pragmatic", "diveclub"}   # 5 Dec copies in corpus/raw/spoken
for r in csv.DictReader(open(os.path.join(D, "candidates.tsv")), delimiter="\t"):
    f = os.path.join(C, r["key"] + ".xml")
    if r["key"] in SKIP or os.path.exists(f):
        continue
    try:
        raw = polite.get(r["feed"], agent=AG, timeout=90)
        open(f, "wb").write(raw); print(r["key"], len(raw), flush=True)
    except Exception as e:
        print(r["key"], "FAILED", repr(e)[:200], flush=True)
