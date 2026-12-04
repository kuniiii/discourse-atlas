#!/usr/bin/env python3
"""Draw the hand-check sample for codebook v2 (version v2c) and write the blind judge packets.

  .venv/bin/python research/map-stability/codebook/v2/gold/sample.py [PACKET_DIR ...]

Sample: 300 works (dots: items without twin_of), drawn by systematic sampling from the list of works sorted by
stream, then Jev's v2c top option (18 regions or None), then Jev's band (clear, split, lean, nohome, none), then a
seeded random key. One random start, then every N/300-th work. Each stream x top x band stratum gets its share of 300
to within one work, so the sample is self-weighting: plain shares over it estimate shares over all works.

Writes:
  sample.json        the 300 works: sample id (S001..), corpus id, stream, Jev top and band (for scoring only)
  packet/items.jsonl the exact text each judge reads: Jev's text (common.item_text) plus a "Source:" line
  packet/codebook.md the codebook v2c as the judges read it (instruction, 18 regions, None)
and, for each PACKET_DIR given, a judge's copy of the codebook and the items in that judge's own shuffled order
(files of 50). The judge packets hold no Jev answer.
"""
import json, pathlib, random, sys

HERE = pathlib.Path(__file__).resolve().parent
V2 = HERE.parent
sys.path.insert(0, str(V2))
import jev_v2 as J  # noqa: E402  items(), stream(), band(), common, CB

SEED = 20261203
N = 300
VER = "v2c"


def judge_text(r):
    return J.common.item_text(r) + f"\nSource: {r['source']}"


def codebook_md():
    ins, opts = J.CB.codebook(VER)
    shorts = J.CB.shorts(VER)
    lines = ["# Codebook: regions of a map of AI work and research", "", f"Question: {ins}", "",
             "Answer with the short code in brackets.", ""]
    for n, ((name, desc), s) in enumerate(zip(opts, shorts), 1):
        lines.append(f"{n}. [{s}] {name}: {desc}")
    return "\n".join(lines) + "\n"


def jev_probs(its):
    st = json.load(open(J.OUT / f"jev-{VER}.json"))
    assert st["fingerprint"] == J.fingerprint(VER)
    names = J.CB.names(VER)
    out = {}
    for i, r in its.items():
        a = st["answers"][J.common.text_hash(J.common.item_text(r))]
        out[i] = [a["p"][o] for o in names]
    return out


def main(packet_dirs):
    its = J.items()
    dots = [i for i, r in its.items() if not r.get("twin_of")]
    P = jev_probs({i: its[i] for i in dots})
    shorts = J.CB.shorts(VER)
    K = len(shorts) - 1
    rng = random.Random(SEED)
    key = {i: rng.random() for i in sorted(dots)}
    meta = {}
    for i in dots:
        v = P[i]
        top = max(range(K + 1), key=lambda j: (v[j], -j))      # first max, as numpy argmax
        meta[i] = (J.stream(its[i]), shorts[top], J.band(v, K))
    order = sorted(dots, key=lambda i: (meta[i], key[i]))
    step = len(order) / N
    start = rng.random() * step
    pick = [order[int(start + k * step)] for k in range(N)]
    assert len(set(pick)) == N
    rows = [{"sid": f"S{n:03d}", "id": i, "stream": meta[i][0], "jev_top": meta[i][1], "jev_band": meta[i][2]}
            for n, i in enumerate(pick, 1)]
    S = {"seed": SEED, "version": VER, "n_works": len(dots), "n": N, "method": __doc__.split("Writes:")[0].strip(),
         "rows": rows}
    json.dump(S, open(HERE / "sample.json", "w"), indent=1)

    pk = HERE / "packet"
    pk.mkdir(exist_ok=True)
    (pk / "codebook.md").write_text(codebook_md())
    with open(pk / "items.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps({"sid": r["sid"], "text": judge_text(its[r["id"]])}) + "\n")

    for jn, d in enumerate(packet_dirs):
        d = pathlib.Path(d)
        d.mkdir(parents=True, exist_ok=True)
        (d / "codebook.md").write_text(codebook_md())
        rr = list(rows)
        random.Random(SEED + 1 + jn).shuffle(rr)
        for b in range(0, N, 50):
            with open(d / f"items-{b // 50 + 1}.txt", "w") as f:
                for r in rr[b:b + 50]:
                    f.write(f"=== {r['sid']}\n{judge_text(its[r['id']])}\n\n")
    import collections
    print("streams", collections.Counter(r["stream"] for r in rows))
    print("bands", collections.Counter(r["jev_band"] for r in rows))
    print("tops", collections.Counter(r["jev_top"] for r in rows))
    pop = collections.Counter(meta[i][2] for i in dots)
    print("population bands", {b: round(c / len(dots) * N, 1) for b, c in pop.items()})


if __name__ == "__main__":
    main(sys.argv[1:])
