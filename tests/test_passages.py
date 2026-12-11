"""Long texts cut into passages (scripts/corpus/passages.py), on small made-up files: no network, no model."""
import json

import passages as P

TALK = """# A Made-Up Talk

Ann Example

[Talk page](https://ai.engineer/talks/abcdefghijk-x) · [Video](https://www.youtube.com/watch?v=abcdefghijk)

## A Made-Up Talk

The write-up begins with a line about bread and ovens.

### Why bread

[0:24](https://www.youtube.com/watch?v=abcdefghijk&t=24s)

Bread needs [flour](https://example.org), water and **time**, says the write-up.

![A loaf](https://example.org/loaf.png)

```python
print("never a passage")
```

## Key takeaways

- Wait longer than you think you should.

## Slides

### Slide one

Words on a slide that nobody said.

## Full transcript

[0:02](https://www.youtube.com/watch?v=abcdefghijk&t=2s) Hello everyone. [applause] Today is about bread.

[1:01:05](https://www.youtube.com/watch?v=abcdefghijk&t=3665s) Thank you, that was all.
"""


def test_a_talk_page_gives_what_was_said_and_the_write_up():
    d = P.talk_page(TALK)
    assert d["transcript"] == [({"t": 2}, "Hello everyone. Today is about bread."), ({"t": 3665}, "Thank you, that was all.")]
    said = " ".join(t for _, t in d["writeup"])
    assert "flour, water and time" in said and "Wait longer" in said
    assert "never a passage" not in said and "nobody said" not in said and "loaf" not in said
    assert [w for w, t in d["writeup"] if "flour" in t] == [{"h": "Why bread", "t": 24}]


def test_vtt():
    v = "WEBVTT\n\n1\n00:00:00.100 --> 00:00:06.260\nHappy New <b>Year</b>,\nfriends.\n\n2\n01:00:06.960 --> 01:00:15.760\nThe end &amp; more.\n"
    assert P.vtt(v) == [({"t": 0}, "Happy New Year, friends."), ({"t": 3606}, "The end & more.")]


def test_syntax_page():
    h = '<div id="t-70" class="utterance x"><div class="gutter"><p class="speaker">Guest</p></div> <div class="text y"><p>Yeah. I am one.</p></div></div>'
    assert P.syntax_page(h) == [({"t": 70}, "Yeah. I am one.")]


def words(n, tag="w"):
    return " ".join(f"{tag}{i}" for i in range(n))


def test_cut_by_sentences_to_size():
    s = " ".join(f"Sentence {i} {words(17)}." for i in range(40))       # 40 sentences of 19 words
    c = P.cut([({"t": 5}, s), ({"t": 90}, s)])
    assert all(150 <= len(t.split()) <= 270 for _, t in c)
    assert c[0][0] == {"t": 5} and c[-1][0] == {"t": 90}
    assert " ".join(t for _, t in c) == s + " " + s                      # nothing lost, nothing twice
    assert all(t.startswith("Sentence") for _, t in c)


def test_cut_never_runs_over_a_heading():
    c = P.cut([({"h": "One"}, words(300)), ({"h": "Two"}, words(20, "x")), ({"h": "Three"}, words(30, "y"))])
    assert [w["h"] for w, _ in c] == ["One", "One", "Two", "Three"]


def test_a_short_end_joins_the_passage_before():
    c = P.cut([({"t": 0}, words(200)), ({"t": 100}, words(12, "x"))])
    assert len(c) == 1 and c[0][1].endswith("x11") and c[0][0] == {"t": 0}


def test_a_text_without_full_stops_is_still_cut():
    assert [len(t.split()) for _, t in P.cut([({}, words(1000))])] == [200] * 5


def test_page_parts_takes_the_article():
    body = "A paragraph long enough to be read as one, with several words in it, and then some more of them. " * 4
    h = (f"<html><nav><p>{body}</p></nav><article><header><h1>Title</h1></header><h2>First part</h2><p>{body}</p><pre>code {body}</pre>"
         f"<ul><li>A point in a list that is long enough to count.</li></ul><p>{body}<p>No closing tag before this one.</article><footer><p>{body}</p></footer></html>")
    parts = P.page_parts(h)
    assert {w["h"] for w, _ in parts} == {"First part"}
    text = " ".join(t for _, t in parts)
    assert "point in a list" in text and "No closing tag" in text and "code" not in text
    assert text.count("A paragraph long enough") == 8


def test_page_parts_survives_rubbish():
    P.page_parts("<p>never closed <div></p></p></div></article>")
    assert P.page_parts("") == []


def test_paper_parts_stop_at_the_references():
    n = iter(range(1000))
    para = "PARA"
    t = f"A Paper Title\n\nAbstract\n\n{para}\n1 Introduction\n\n{para}\n12\n\n2.1 What people did\n\n{para}\n\n{para}\nReferences\n\n[1] {para}"
    while "PARA" in t:     # no line twice: a line on every page is a running head, and left out
        t = t.replace("PARA", "".join(f"This is line {'abcdefghijklmnopqrstuvwxyz'[next(n) % 26]} of a paragraph about people and tools {'x' * next(n)} they use at work every day.\n" for _ in range(6)), 1)
    parts = P.paper_parts(t)
    assert [w.get("h") for w, _ in parts] == ["Introduction", "What people did", "What people did"]     # the abstract is in the item
    assert "[1]" not in " ".join(x for _, x in parts)


def test_a_passage_opens_where_it_starts():
    yt = {"id": "T1", "lens": "talks", "url": "https://www.youtube.com/watch?v=abc"}
    assert P.opens(yt, "transcript", {"t": 24}) == "https://www.youtube.com/watch?v=abc&t=24s"
    assert P.opens({"url": "https://syntax.fm/870"}, "transcript", {"t": 70}) == "https://syntax.fm/show/870/x/transcript#t-70"
    assert P.opens({"url": "https://news.ycombinator.com/item?id=1", "ext_url": "https://a.org/x"}, "page", {}) == "https://a.org/x"
    assert P.opens({"url": "https://arxiv.org/abs/2501.00001"}, "paper", {"h": "Findings"}) == "https://arxiv.org/abs/2501.00001"


def test_passages_of_a_talk_on_disk(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "STORE", str(tmp_path))
    (tmp_path / "aie").mkdir()
    (tmp_path / "aie" / "abcdefghijk.md").write_text(TALK)
    r = {"id": "T1", "lens": "talks", "key": "yt:abcdefghijk", "url": "https://www.youtube.com/watch?v=abcdefghijk"}
    got = list(P.passages(r))
    assert len(got) == 1 and got[0]["from"] == "transcript" and got[0]["t"] == 2 and got[0]["url"].endswith("&t=2s")
    assert list(P.passages({**r, "key": "yt:zzzzzzzzzzz"})) == []
    json.dumps(got)


def test_arxiv_ids():
    assert P.arxiv_id({"url": "https://arxiv.org/abs/2501.00775", "key": "arxiv:2501.00775"}) == "2501.00775"
    assert P.arxiv_id({"url": "https://doi.org/10.1145/1.2", "key": "doi:10.1145/1.2"}) is None


def test_an_item_placed_by_its_title_alone_is_counted(monkeypatch):
    I = [{"id": "a", "title": "A title", "lens": "stories", "source_label": "Hacker News"},
         {"id": "b", "title": "Another", "lens": "stories", "source_label": "Hacker News"}]
    monkeypatch.setattr(P, "items", lambda: I)
    assert list(P.placed_by({"a": "A title", "b": "Another. " + "x" * 300}, {"b": 900})) == [("stories", "Hacker News", 2, 1, 158, 1, 900)]


def test_vectors_come_from_the_cache(tmp_path, monkeypatch):
    import numpy as np
    monkeypatch.setattr(P, "CACHE", str(tmp_path))
    d = tmp_path / "cluster"
    d.mkdir()
    np.save(d / "x.npy", np.array([[3, 4], [0, 2]], dtype=np.float16))
    (d / "x.json").write_text(json.dumps([P.sha("one"), P.sha("two")]))
    assert P.vectors(["two", "one", "two"], "cluster").tolist() == [[0, 1], [np.float32(.6), np.float32(.8)], [0, 1]]


def test_a_starter_pack_transcript_leaves_out_who_speaks():
    md = '---\ntitle: "X"\n---\n\n**Ann Example** (00:00:05):\nCoding is *fun*.\n\nAnd hard.\n\n**Bo Example** (01:00:00):\nYes.\n'
    assert P.lenny_page(md) == [({"t": 5}, "Coding is fun."), ({"t": 5}, "And hard."), ({"t": 3600}, "Yes.")]


def test_a_paper_keeps_how_it_begins_and_what_it_found():
    cuts = [({"h": h}, f"{h} {k}") for h, n in (("Introduction", 6), ("Method", 20), ("Findings", 6), ("Discussion", 6)) for k in range(n)]
    got = [w["h"] for w, _ in P.chosen("paper", cuts)]
    assert got == ["Introduction"] * 4 + ["Findings"] * 5 + ["Discussion"] * 5
    assert len(P.chosen("page", cuts)) == P.MAX["page"]


def test_every_work_is_embedded_a_little_before_any_is_embedded_whole():
    made = [{"id": i, "n": n, "from": w} for i, w, k in (("page", "page", 2), ("talk", "transcript", 40)) for n in range(k)]
    got = [(made[k]["id"], made[k]["n"]) for k in P.order(made)]
    assert got[:8] == [("talk", n) for n in (0, 6, 11, 17, 22, 28, 33, 39)] and got[40:] == [("page", 0), ("page", 1)]
    assert len(got) == 42 and len(set(got)) == 42


def test_settled_works_stay_where_their_kind_is():
    import numpy as np
    rng = np.random.default_rng(1)
    own = rng.normal(size=(50, 32)) + 2 * np.eye(32)[0]
    own /= np.linalg.norm(own, axis=1, keepdims=True)
    said = own + 5 * np.eye(32)[1]                        # long text, all of it leaning one way
    said /= np.linalg.norm(said, axis=1, keepdims=True)
    new = P.settled(own, said)
    assert abs(new.mean(0)[1] - own.mean(0)[1]) < .05     # the lean is gone
    assert np.allclose(np.linalg.norm(new, axis=1), 1)
    assert (P.settled(own, said, 0) * own).sum(1).min() > .9999


def test_means_read_the_passages_of_each_work(tmp_path):
    import numpy as np
    np.save(tmp_path / "p.npy", np.array([[2, 0], [0, 2], [0, 1], [1, 0]], dtype=np.float16))
    (tmp_path / "p.ids.json").write_text(json.dumps(["a#0", "a#1", "b#0", "left#0"]))
    got = P.means(str(tmp_path / "p"), ["b", "a", "none"])
    assert sorted(got) == [0, 1] and got[0].tolist() == [0, 1] and np.allclose(got[1], [.7071, .7071], atol=1e-3)


def test_a_work_moves_only_on_a_clear_vote():
    import collections
    import place_text as M
    votes = [(None, collections.Counter(c)) for c in ({7: 9, 1: 3, 2: 3}, {7: 9, 1: 5, 2: 1}, {7: 7, 1: 0, 2: 8}, {7: 7, 3: 4, 2: 4}, {1: 15})]
    assert M.moves(votes, [1] * 5) == [(0, 7), (2, 2)]


def test_a_paper_leaves_out_addresses_and_licence_notes():
    say = lambda what: f"{what} " + " ".join("and so on for a while as these paragraphs do in every paper".split() * 4)
    t = "\n\n".join(["I NTRODUCTION", say("People wait for bread"), say("Contact ann@example.org about this"), say("Permission to make digital or hard copies"),
                      "C ONCLUSION", say("They liked it")])
    got = P.paper_parts(t)
    assert [w["h"] for w, _ in got] == ["Introduction", "Conclusion"]
    assert "@" not in str(got) and "Permission" not in str(got)
