#!/usr/bin/env python3
"""Build site/data.json for the landing page "AI canon atlas".

  .venv/bin/python site/build.py && python3 scripts/assemble.py site

Every number on the landing page comes from here, computed from data/:
  corpus   items per lens, date range, sources, themes per lens, currents
  coverage items per lens per month (the sampling picture: where the data really is)
  cards    the nine proposals, from site/cards.json (written by the lead after the proposals are built), each with a
           thumbnail cut from proposals/NN-slug/screenshot.png as a JPEG data URI (the artifact cannot load images
           from other hosts)
"""
import base64, collections, html, io, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
D = ROOT / "data"


def rows(name):
    return [json.loads(l) for l in open(D / name)]


def month_range(a, b):
    y, m = map(int, a.split("-"))
    out = []
    while f"{y:04d}-{m:02d}" <= b:
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def thumb(path, width=640, crop_h=420):
    try:
        from PIL import Image
    except ImportError:
        return None
    if not path.exists():
        return None
    im = Image.open(path).convert("RGB")
    im = im.crop((0, 0, im.width, min(im.height, int(im.width * crop_h / width))))
    im = im.resize((width, int(im.height * width / im.width)))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=78, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def main():
    lenses = {"talk": rows("talks.jsonl"), "research": rows("research.jsonl"), "news": rows("news.jsonl")}
    months = month_range(min(r["date"][:7] for v in lenses.values() for r in v),
                         max(r["date"][:7] for v in lenses.values() for r in v))
    coverage = {k: [sum(1 for r in v if r["date"][:7] == m) for m in months] for k, v in lenses.items()}
    themes = {k: len(json.load(open(D / f"themes-{f}.json"))["themes"])
              for k, f in (("talk", "talks"), ("research", "research"), ("news", "news"))}
    currents = json.load(open(D / "currents.json"))["currents"]

    def sources(v, n):
        c = collections.Counter(r["source"] for r in v)
        # two Bluesky lists carry private curation names from the source project; keep the account name only
        clean = lambda s: re.sub(r"\s*\((What the crowds read|Wider circle)\)", "", s)
        return [{"name": clean(s), "count": k} for s, k in c.most_common(n)]

    corpus = {}
    for k, v in lenses.items():
        dates = sorted(r["date"] for r in v)
        corpus[k] = {"count": len(v), "first": dates[0], "last": dates[-1], "sources": sources(v, 8),
                     "n_sources": len({r["source"] for r in v}), "themes": themes[k]}
    corpus["research"]["with_abstract"] = sum(1 for r in lenses["research"] if (r.get("text") or "").strip())
    corpus["research"]["with_cites"] = sum(1 for r in lenses["research"] if r.get("cites") is not None)
    corpus["research"]["arxiv"] = sum(1 for r in lenses["research"] if r["source"].startswith("arXiv"))
    corpus["news"]["hn"] = sum(1 for r in lenses["news"] if r["source"] == "Hacker News")
    corpus["talk"]["with_views"] = sum(1 for r in lenses["talk"] if r.get("views") is not None)

    cards_path = ROOT / "site" / "cards.json"
    cards = json.loads(cards_path.read_text()) if cards_path.exists() else []
    for c in cards:
        folder = ROOT / "proposals" / f"{c['nn']}-{c['slug']}"
        c["thumb"] = thumb(folder / "screenshot.png")
        # the question as the page itself states it, so card and page never drift apart
        m = re.search(r'<p class="atlas-question"[^>]*>(.*?)</p>', (folder / "src" / "page.html").read_text(), re.S)
        if m:
            c["question"] = html.unescape(re.sub(r"<[^>]+>", "", m[1])).strip()

    out = {"made": "2026-11-30", "months": months, "coverage": coverage, "corpus": corpus,
           "total": sum(len(v) for v in lenses.values()), "currents": len(currents),
           "themes_total": sum(themes.values()), "cards": cards}
    (ROOT / "site" / "data.json").write_text(json.dumps(out, ensure_ascii=False))
    print(f"site/data.json: {len(cards)} cards, {len(months)} months, total {out['total']}")


if __name__ == "__main__":
    main()
