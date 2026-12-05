"""What a stranger meets first in the repository: the README's top, the serve target, the package name, the notice,
and the note on what is published. Text checks only: nothing here builds, fetches or needs git, so they run the same
in a clone of the public repository."""
import pathlib, re, tomllib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def read(rel):
    return (ROOT / rel).read_text()


def test_readme_top_names_the_product_and_where_it_lives():
    s = " ".join(read("README.md").split())
    assert s.startswith("# Discourse Atlas ")
    for must in ("https://discourse-atlas.peterkun.com", "https://discourse-atlas.peterkun.com/method/",
                 "Made by [Peter Kun](https://peterkun.com) and his agent buddies", "No affiliation with any source",
                 "Apache 2.0", "CC BY-NC 4.0"):
        assert must in s, must
    for gone in ("AI Discourse Atlas", "AI canon atlas", "private working copy", "not public yet"):
        assert gone not in s, gone


def test_one_minute_commands_need_no_env_and_no_corpus():
    top = read("README.md").split("## See the map in one minute")[1].split("\n## ")[0]
    assert "cd discourse-atlas/atlas-v4" in top and "python3 build.py" in top
    # the targets that need the built corpus or the project environment do not belong in the first minute
    for wrong in ("make page", "make build", "uv sync", ".venv"):
        assert wrong not in top, wrong


def test_serve_target_builds_and_serves_the_v4_page():
    recipe = read("Makefile").split("\nserve:\n")[1].split("\n\n")[0]
    assert "atlas-v4" in recipe and "build.py" in recipe
    assert "atlas-v3" not in recipe


def test_package_name_is_the_product_and_the_lock_agrees():
    name = tomllib.loads(read("pyproject.toml"))["project"]["name"]
    assert name == "discourse-atlas"
    own = [p["name"] for p in tomllib.loads(read("uv.lock"))["package"] if p.get("source") == {"virtual": "."}]
    assert own == [name]


def test_the_two_groups_are_research_and_builders():
    yaml = pytest.importorskip("yaml")
    sides = yaml.safe_load(read("areas/ai-discourse/area.yaml"))["sides"]
    assert {k: v["label"] for k, v in sides.items()} == {"research": "Research", "builders": "Builders"}


def test_notice_credits_the_fonts_the_page_ships():
    s = read("NOTICE")
    assert "SIL Open Font License, Version 1.1" in s
    for font, licence in (("Schibsted Grotesk", "schibsted-grotesk-OFL.txt"), ("Spline Sans Mono", "spline-sans-mono-OFL.txt")):
        assert font in s and licence in s
        if (ROOT / "atlas-v4").exists():   # a narrow export (scripts/export_public.py) leaves the map page out
            assert (ROOT / "atlas-v4" / "fonts" / licence).exists(), licence


def test_published_note_points_at_files_that_are_there():
    if not (ROOT / "atlas-v4" / "atlas.v1.json").exists():
        pytest.skip("a narrow export: the note describes the public repository, which carries more")
    pub = read("pipeline/PUBLISHED.md").split("## Published")[1].split("## Not published")[0]
    named = re.findall(r"`([^`\s]+)`", pub)
    assert len(named) > 15
    for rel in named:
        where = ROOT / rel if "/" in rel else ROOT / "areas" / "ai-discourse" / "labels" / rel
        assert where.exists(), rel


def test_export_copies_the_public_note_and_the_model_answers():
    import export_public
    files = ["pipeline/PUBLISHED.md", "pipeline/PUBLISHING.md", "NOTICE", "LICENSE", "LICENSE-data.md",
             "areas/ai-discourse/labels/jev-about-ai.json", "areas/ai-discourse/labels/jev-labels.json",
             "areas/ai-discourse/exclude_orgs.local.txt", "corpus/items.jsonl", "atlas-v3/data.json"]
    assert export_public.pick(files) == sorted([
        "pipeline/PUBLISHED.md", "NOTICE", "LICENSE", "LICENSE-data.md",
        "areas/ai-discourse/labels/jev-about-ai.json", "areas/ai-discourse/labels/jev-labels.json"])


def test_talk_matcher_keeps_no_organisation_names_in_code():
    """The matcher's exclude pattern comes from the gitignored local list, as in build_corpus.py."""
    path = ROOT / "research" / "talk-abstracts" / "match.py"
    if not path.exists():
        pytest.skip("research/talk-abstracts/match.py is not in this copy")
    s = path.read_text()
    assert "OFF_LIMITS = off_limits()" in s and "exclude_orgs.local.txt" in s
    assert not re.search(r"OFF_LIMITS\s*=\s*re\.compile\(", s)


def test_talk_matcher_stops_without_the_exclude_list(tmp_path):
    """Like build_corpus.py, the matcher refuses to run when the local list is missing; it reads it ignoring case."""
    path = ROOT / "research" / "talk-abstracts" / "match.py"
    if not path.exists():
        pytest.skip("research/talk-abstracts/match.py is not in this copy")
    s = path.read_text()
    ns = {"ROOT": tmp_path, "re": re}
    exec(s[s.index("def off_limits():"):s.index("OFF_LIMITS = off_limits()")], ns)
    with pytest.raises(SystemExit, match="exclude_orgs.local.txt is missing"):
        ns["off_limits"]()
    (tmp_path / "areas" / "ai-discourse").mkdir(parents=True)
    f = tmp_path / "areas" / "ai-discourse" / "exclude_orgs.local.txt"
    f.write_text("# nothing\n")
    assert not ns["off_limits"]().search("Globex")
    f.write_text("Globex\n")
    assert ns["off_limits"]().search("a GLOBEX talk") and not ns["off_limits"]().search("another talk")
