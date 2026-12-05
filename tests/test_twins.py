"""build_corpus.link_twins (venue paper and its preprint) and dedup_news (a story posted twice)."""
from build_corpus import dedup_news, link_twins, norm_title


def venue(i, title, doi=None):
    return {"id": i, "lens": "research", "venue": "CHI", "title": title, "url": f"https://doi.org/{doi}" if doi else None}


def preprint(i, title, doi=None):
    return {"id": i, "lens": "research", "venue": "arXiv cs.HC", "title": title, "url": f"https://arxiv.org/abs/{i}", "doi": doi}


def test_norm_title():
    assert norm_title("Hello, World! (2025)") == "helloworld2025"
    assert norm_title(None) == ""


def test_doi_beats_title():
    v1, v2 = venue("V1", "Same title", "10.1/a"), venue("V2", "Other", "10.1/b")
    a = preprint("A1", "Same title", doi="10.1/b")
    assert link_twins([v1, v2, a]) == 1
    assert a["twin_of"] == "V2" and v2["twin"] == "A1" and v2["preprint_url"] == a["url"] and "twin" not in v1


def test_title_match_after_normalising():
    v, a = venue("V1", "LLMs: A Study!"), preprint("A1", "llms a study")
    assert link_twins([v, a]) == 1 and a["twin_of"] == "V1"


def test_two_preprints_of_one_paper_resolve_the_same_way_each_run():
    rows = lambda: [venue("V1", "Paper", "10.1/a"), preprint("A1", "Paper"), preprint("A2", "Paper", doi="10.1/a")]
    r1, r2 = rows(), rows()
    link_twins(r1), link_twins(r2)
    assert r1 == r2
    assert r1[1]["twin_of"] == r1[2]["twin_of"] == "V1"
    assert r1[0]["twin"] == "A2"            # the last preprint in item order is the one the venue paper names


def test_no_match_no_link():
    rows = [venue("V1", "One"), preprint("A1", "Two")]
    assert link_twins(rows) == 0 and "twin_of" not in rows[1]


def story(i, title, pts, label="HN"):
    return {"id": i, "lens": "news", "title": title, "hn_points": pts, "source_label": label, "source_group": "Hacker News",
            "date": "2025-01-01"}


def test_dedup_keeps_the_higher_points_and_names_it():
    rows = [story("H1", "Same story", 200), story("H2", "Same Story!", 900), story("H3", "Other", 10)]
    drop, dup = dedup_news(rows)
    assert drop == {"H1"}
    assert dup[0]["id"] == "H1" and dup[0]["dropped_because"].endswith("(kept: H2)")
    assert rows[1]["also_in"] == ["HN"]


def test_dedup_tie_keeps_item_order():
    rows = [story("H1", "Tie", 300), story("H2", "Tie", 300)]
    assert dedup_news(rows)[0] == {"H2"}


def test_ainews_issues_with_one_title_all_stay():
    rows = [story("N1", "AINews", 0, "AINews"), story("N2", "AINews", 0, "AINews")]
    assert dedup_news(rows)[0] == set()
