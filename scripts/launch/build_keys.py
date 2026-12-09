#!/usr/bin/env python3
"""The stable key of every work, for links to one work ("#it=<key>" in the address).

  python3 scripts/launch/build_keys.py [--corpus DIR]
  python3 scripts/launch/build_keys.py --corpus RUN_DIR --atlas FILE --out FILE    another area (atlas-v4/build_area.py
      runs it): an item without a key, or with one another item has, is known by its id

atlas.v1.json names works by ids (T1, H11011) that may move when the corpus is rebuilt; corpus/items.jsonl gives every
item a key that does not (pipeline migration step 4: "yt:D7_ipDqhtwk", "hn:46886735", "doi:10.1145/..."). This writes
atlas-v4/keys.v1.json: {"version": "keys.v1", "atlas": {"sha256": first 16 hex of atlas.v1.json}, "keys": [one per atlas
item, in its order]}. The page fetches it only to make or open a link to one work. Reads corpus/ (read only).
"""
import argparse, collections, hashlib, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", type=pathlib.Path, default=ROOT / "corpus")
    ap.add_argument("--atlas", type=pathlib.Path, default=ROOT / "atlas-v4" / "atlas.v1.json")
    ap.add_argument("--out", type=pathlib.Path, default=ROOT / "atlas-v4" / "keys.v1.json")
    a = ap.parse_args()
    atlas = a.atlas
    own = atlas.resolve() == ROOT / "atlas-v4" / "atlas.v1.json"   # the AI discourse area: every key there, and its own
    raw = atlas.read_bytes()
    D = json.loads(raw)
    key = {}
    with open(a.corpus / "items.jsonl") as f:
        for line in f:
            o = json.loads(line)
            key[o["id"]] = o["key"] if own else str(o.get("key") or o["id"])
    ids = D["items"]["id"]
    missing = [i for i in ids if i not in key]
    assert not missing, f"{len(missing)} atlas ids have no corpus key, e.g. {missing[:5]}"
    keys = [key[i] for i in ids]
    if not own:
        n = collections.Counter(keys)
        keys = [k if n[k] == 1 else i for k, i in zip(keys, ids)]
    assert len(set(keys)) == len(keys), "two works share a key"
    out = {"version": "keys.v1", "atlas": {"sha256": hashlib.sha256(raw).hexdigest()[:16]}, "keys": keys}
    p = a.out
    p.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False))
    print(f"{p} {p.stat().st_size / 1e3:.0f} kB: {len(keys)} keys")


if __name__ == "__main__":
    main()
