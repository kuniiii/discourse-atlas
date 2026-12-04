"""items.json, abstracts.json, news_text.json: every item of the three lenses in one flat list.

Run: .venv/bin/python scripts/build_items.py
"""
from collections import Counter

from common import (LENS_LONG, bluesky_title, dump, is_bare_url, load_currents, load_items,
                    load_themes, norm_space, parse_talks, period_of, source_info, split_hn_points)


def main():
    rows = load_items()
    themes = load_themes()
    cur = load_currents()["currents"]

    theme_of = {}
    for key, t in themes.items():
        for i in t["ids"]:
            assert i not in theme_of, i
            theme_of[i] = key
    currents_of_theme = {}
    for ci, c in enumerate(cur):
        for tk in c["themes"]:
            currents_of_theme.setdefault(tk, []).append(ci)
    key_in = {}
    for ci, c in enumerate(cur):
        for i in c["key_ids"]:
            key_in.setdefault(i, []).append(ci)

    talk_rows = [r for r in rows if r["_lens"] == "talks"]
    parses = dict(zip((r["id"] for r in talk_rows), parse_talks([r["title"] for r in talk_rows])))

    items, abstracts, news_text = [], {}, {}
    for r in rows:
        lens = r["_lens"]
        label, kind, group = source_info(r)
        title = norm_space(r["title"])
        it = {
            "id": r["id"],
            "lens": lens,
            "source": r["source"],
            "source_label": label,
            "source_kind": kind,
            "source_group": group,
            "date": r["date"],
            "month": r["date"][:7],
            "period": period_of(r["date"]),
            "title": r["title"],
            "clean_title": title,
            "title_from_text": False,
            "url": r["url"],
            "ext_url": None,
            "views": r.get("views"),
            "cites": r.get("cites"),
            "hn_points": None,
            "speakers": None,
            "org": None,
            "theme": theme_of.get(r["id"]),
            "currents": sorted(currents_of_theme.get(theme_of.get(r["id"]), [])),
            "key_in": sorted(key_in.get(r["id"], [])),
        }
        if lens == "talks":
            p = parses[r["id"]]
            it["speakers"] = p["speakers"]
            it["org"] = p["org"]
            it["clean_title"] = p["talk_title"] if (p["speakers"] or p["org"]) else title
        elif lens == "research":
            abstracts[r["id"]] = r["text"] or ""
        else:
            if r["source"] == "Hacker News":
                clean, pts = split_hn_points(title)
                it["clean_title"], it["hn_points"] = clean, pts
            if not title:
                it["clean_title"] = bluesky_title(r["text"])
                it["title_from_text"] = True
            text = (r["text"] or "").strip()
            if is_bare_url(text):
                if text != r["url"]:
                    it["ext_url"] = text
            elif text:
                news_text[r["id"]] = r["text"]
        items.append(it)

    dump(items, "items.json")
    dump(abstracts, "abstracts.json")
    dump(news_text, "news_text.json")

    by_lens = Counter(i["lens"] for i in items)
    print("items", len(items), dict(by_lens))
    print("talks with speakers", sum(1 for i in items if i["speakers"]),
          "with org", sum(1 for i in items if i["org"]),
          "empty titles", sum(1 for i in items if not i["clean_title"]))
    print("hn points", sum(1 for i in items if i["hn_points"] is not None),
          "ext_url", sum(1 for i in items if i["ext_url"]), "news_text", len(news_text))
    print("no theme", [i["id"] for i in items if i["theme"] is None])
    print("lens long names", LENS_LONG)


if __name__ == "__main__":
    main()
