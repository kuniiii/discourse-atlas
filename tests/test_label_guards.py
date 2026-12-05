"""names_guard (names fit this build) and labels_check (labels match their MANIFEST hashes)."""
import json

import pytest

import labels_check
import names_guard as ng


@pytest.mark.parametrize("line,want", [
    ("Mostly arXiv preprints and venue papers on robots", {"arXiv", "venue papers"}),
    ("Mostly Hacker News stories, about chips", {"Hacker News"}),
    ("mostly YC companies: agents for sales", {"YC"}),
    ("Mostly talks on agents", {"AI Engineer talks", "design talks"}),
    ("Mostly podcasts and AI Engineer talks on evals", {"podcasts", "AI Engineer talks"}),
    ("Papers on robots", None),
    ("Mostly about agents", None),            # no source named: mostly_claim cannot read it
])
def test_mostly_claim(line, want):
    assert ng.mostly_claim(line) == want


def items_of(n, lens="research", group="arXiv"):
    return {f"i{k}": {"id": f"i{k}", "lens": lens, "source_group": group} for k in range(n)}


def one_group(members, stamped, line="", name="Robots"):
    G = {("cluster", 0): (set(members), set(members))}
    N = {("cluster", 0): {"name": name, "line": line}}
    return G, N, {"cluster 0": sorted(stamped)}


def test_jaccard_bar():
    items = items_of(100)
    ids = sorted(items)
    G, N, fp = one_group(ids[:60], ids[:100])          # 60 / 100 = 0.6: passes
    assert ng.judge(items, G, N, fp) == []
    G, N, fp = one_group(ids[:59], ids[:100])          # 0.59: fails
    assert "Jaccard 0.59" in ng.judge(items, G, N, fp)[0]


def test_a_group_with_no_stamp_fails():
    items = items_of(3)
    G, N, _ = one_group(items, items)
    assert ng.judge(items, G, N, {}) == ["cluster 0: named, but no members stamped (names_guard.py stamp)"]


def test_names_and_groups_must_pair():
    items = items_of(2)
    G = {("cluster", 0): (set(items), set(items))}
    N = {("cluster", 1): {"name": "x", "line": ""}}
    assert ng.judge(items, G, N, {}) == ["cluster 0: no name", "cluster 1: a name with no group"]


def test_mostly_line_must_be_true():
    items = items_of(10) | {f"h{k}": {"id": f"h{k}", "lens": "news", "source_group": "Hacker News"} for k in range(10)}
    G, N, fp = one_group(items, items, line="Mostly Hacker News stories on chips")
    assert ng.judge(items, G, N, fp) == []                          # 50%: enough
    G, N, fp = one_group(list(items)[:15], list(items)[:15], line="Mostly Hacker News stories on chips")
    assert "hold 33%" in ng.judge(items, G, N, fp)[0]


def test_an_unreadable_mostly_line_fails():
    items = items_of(4)
    G, N, fp = one_group(items, items, line="Mostly about agents and their tools")
    assert "names no source the guard knows" in ng.judge(items, G, N, fp)[0]


def test_labels_compare_on_dicts():
    files = {"a.json": {"sha256": "1"}, "review-*.tsv": {"sha256": {"review-1.tsv": "2", "review-2.tsv": "3"}}, "c.json": {}}
    got = {"a.json": {"a.json": "1"}, "review-*.tsv": {"review-1.tsv": "2", "review-3.tsv": "9"}, "c.json": {}}
    bad = labels_check.compare(files, ["a.json", "review-1.tsv", "review-3.tsv", "stray.json", "MANIFEST.json"], got)
    assert bad == ["stray.json: in labels/ but not in MANIFEST.json", "review-2.tsv: missing",
                   "review-3.tsv: not in the MANIFEST", "c.json: no sha256 in MANIFEST.json (labels_check.py stamp)"]


def test_labels_check_on_a_folder(tmp_path, monkeypatch, capsys):
    (tmp_path / "a.json").write_text("{}")
    (tmp_path / "MANIFEST.json").write_text(json.dumps({"files": {"a.json": {"sha256": labels_check.sha(tmp_path / "a.json")}}}))
    monkeypatch.setattr(labels_check, "LABELS", str(tmp_path))
    monkeypatch.setattr(labels_check, "MANIFEST", str(tmp_path / "MANIFEST.json"))
    assert labels_check.check() == 0
    (tmp_path / "a.json").write_text('{"changed": 1}')
    assert labels_check.check() == 1
    assert "a.json: changed since it was stamped" in capsys.readouterr().out
