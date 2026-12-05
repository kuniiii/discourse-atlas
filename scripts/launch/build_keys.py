#!/usr/bin/env python3
"""The stable key of every work, for links to one work (INTENT-AND-PLAN 3.5: "#it=<key>").

  python3 scripts/launch/build_keys.py [--corpus DIR]

atlas.v1.json names works by ids (T1, H11011) that may move when the corpus is rebuilt; corpus/items.jsonl gives every
item a key that does not (pipeline migration step 4: "yt:D7_ipDqhtwk", "hn:46886735", "doi:10.1145/..."). This writes
atlas-v4/keys.v1.json: {"version": "keys.v1", "atlas": {"sha256": first 16 hex of atlas.v1.json}, "keys": [one per atlas
item, in its order]}. The page fetches it only to make or open a link to one work. Reads corpus/ (read only).
"""
import argparse, hashlib, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=pathlib.Path, default=ROOT / "corpus")
    a = ap.parse_args()
    atlas = ROOT / "atlas-v4" / "atlas.v1.json"
    raw = atlas.read_bytes()
    D = json.loads(raw)
    key = {}
    with open(a.corpus / "items.jsonl") as f:
        for line in f:
            o = json.loads(line)
            key[o["id"]] = o["key"]
    ids = D["items"]["id"]
    missing = [i for i in ids if i not in key]
    assert not missing, f"{len(missing)} atlas ids have no corpus key, e.g. {missing[:5]}"
    keys = [key[i] for i in ids]
    assert len(set(keys)) == len(keys), "two works share a key"
    out = {"version": "keys.v1", "atlas": {"sha256": hashlib.sha256(raw).hexdigest()[:16]}, "keys": keys}
    p = ROOT / "atlas-v4" / "keys.v1.json"
    p.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    print(f"{p} {p.stat().st_size / 1e3:.0f} kB: {len(keys)} keys")


if __name__ == "__main__":
    main()
