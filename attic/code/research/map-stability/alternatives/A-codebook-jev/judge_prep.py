"""Write the judge's reading file: out/judge-items.txt, the 150 judge items in random order with the exact text Jev
sees, and the codebook. No Jev answer is in it (the judge works blind; the judge file was written before any Jev call)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
from common import load_items, item_text, jpath, codebook, SHORT

now = load_items("now")
S = json.load(open(jpath("sample.json")))
ins, opts = codebook("main")
with open(jpath("judge-items.txt"), "w") as f:
    f.write(ins + "\n\n")
    for j, (n, d) in enumerate(opts):
        f.write(f"{j:2d} {SHORT[j]:10s} {n}: {d}\n")
    f.write("\n")
    for x, k in enumerate(S["judge"]):
        f.write(f"=== J{x:03d}\n{item_text(now[k])}\n\n")
print(os.path.getsize(jpath("judge-items.txt")))
