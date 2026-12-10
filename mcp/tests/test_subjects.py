"""A subject of a word or two is answered with the place that is about it, or with nothing (atlas_mcp/subject.py).

  cd mcp && uv run pytest tests/test_subjects.py          made-up works, no model; and, where an area is built on this
                                                          machine, 35 everyday words and 30 subjects of its own
"""
import json
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from atlas_mcp import answer as Q  # noqa: E402
from atlas_mcp import area as A  # noqa: E402
from atlas_mcp import subject as S  # noqa: E402

VECTORS = bool(os.environ.get("ATLAS_VECTORS")) or os.path.exists(os.path.join(A.ROOT, "corpus", "work", "emb-gemma-rich-full.npy"))


# ---- made-up works ----------------------------------------------------------------------------------------------
@pytest.fixture
def town(tmp_path):
    """Places of 60 works: bicycles, parking, plays, a list of links that names everything in its texts, and four more."""
    works = []
    for k in range(60):
        works.append(("Bicycles and their lanes", f"A bicycle lane on street {k}", "New lanes for bicycles." if k % 2 else "Wide lanes."))
        works.append(("Where cars are left", f"Parking on street {k}" if k < 30 else f"A garage on street {k}", "What it costs."))
        works.append(("Plays", f"A play in town {k}", "Wine was served." if k < 2 else "The news came late." if k < 4 else "In the park."))
        works.append(("Links of the week", f"The week, number {k}", "Links on bicycles, parking, wages, gulls and theatre." if k < 40 else "Links."))
        works += [(f"Street {x}", f"House {k} of street {x}", "A door and two windows.") for x in "abcd"]
    names = list(dict.fromkeys(w[0] for w in works))
    with open(tmp_path / "items.jsonl", "w") as f:
        for n, (_, title, text) in enumerate(works):
            f.write(json.dumps({"id": f"w{n}", "lens": "posts", "source": "feeds", "date": "2026-01-05", "month": "2026-01", "url": "", "title": title, "text": text}) + "\n")
    (tmp_path / "map.json").write_text(json.dumps({"items": [{"id": f"w{n}", "region": 0, "cluster": names.index(w[0])} for n, w in enumerate(works)],
                                                   "clusters": [{"level": "region", "id": 0, "name": "The town"}] + [{"level": "cluster", "id": i, "name": x} for i, x in enumerate(names)]}))
    return A.Area("made-up", str(tmp_path), config={"title": "Made up"})


def test_a_place_that_holds_the_words_is_the_answer(town):
    s = S.find(town, "parking")
    assert s.place.name == "Where cars are left" and (s.n, s.titled, s.place.n) == (70, 30, 30)      # not the list of links, which has more
    assert S.find(town, "bicycle").place.name == "Bicycles and their lanes"                          # by its name, in another form


def test_a_word_few_works_mention_has_no_place(town):
    s = S.find(town, "wine")
    assert s.place is None and s.fit == "poor" and s.n == 2
    assert "2 works mention" in S.nowhere_words(s, "wine", town.title)
    s = S.find(town, "zither")
    assert s.n == 0 and "no work mentions it" in S.nowhere_words(s, "zither", town.title)


def test_words_are_whole_and_only_their_own_forms(town):
    assert S.find(town, "parks").n == 56                        # "in the park", and not "parking", which the index joins with it
    assert S.find(town, "news").n == 2                          # not "new lanes"
    assert S.forms("cities") == {"cities", "city"} and S.forms("buses") >= {"buses", "bus"} and S.forms("glass") == {"glass", "glasses"}
    assert S.spotter("e-bikes").search("An e bike") and not S.spotter("rust").search("trust")


def test_a_question_is_not_a_subject(town):
    assert S.find(town, "how do people choose where to park") is None
    assert S.find(town, "the of") is None


def test_place_search_and_currents_say_the_same(town, monkeypatch):
    monkeypatch.setattr(A, "load", lambda name=None: town)
    assert Q.place("wine").startswith("Nothing on this map") and "Plays (2)" in Q.place("wine")
    assert "Where cars are left (cluster" in Q.place("Parking") and "70 works mention" in Q.place("Parking")
    assert "Fit: poor; 2 works mention \"wine\"" in Q.search("wine") and "Fit: good" in Q.search("parking")
    assert Q.currents(topic="wine").startswith("Nothing on this map")


def test_mistakes_are_told(town, monkeypatch):
    monkeypatch.setattr(A, "load", lambda name=None: town)
    for ask in (lambda: Q.search("?!"), lambda: Q.place("..."), lambda: Q.currents(topic="!"), lambda: Q.since("2026-01", about="??"), lambda: Q.search("  ")):
        with pytest.raises(Q.Ask):
            ask()
    for d in ("2026-99", "2026-02-31", "last week", "2026-00", "26-01"):
        with pytest.raises(Q.Ask, match="2026-09"):
            Q.when(d, "since")
    assert Q.when("2026-09", "since") == "2026-09" and Q.when("2028-02-29", "since") and Q.when("2026", "since") == "2026"


def test_a_short_text_is_judged_against_short_texts(monkeypatch):
    """What passed for a fit: a bare word comes as near to a map as a sentence about it does."""
    buckets = [{"what": "a subject", "chars": 9, "values": [.5] * 20, "field": [.52]}, {"what": "one sentence", "chars": 76, "values": [.3] * 20, "field": [.5]}]
    monkeypatch.setattr(Q, "null_of", lambda a: {"buckets": buckets})
    assert Q.nearness(None, .5, 9) == 0 and Q.nearness(None, .5, 76) == 1
    zero, one = Q.scale(None, 9)
    assert one - zero == pytest.approx(.2)                      # the two ends of a word keep a sentence's distance


# ---- the built areas -------------------------------------------------------------------------------------------
EVERYDAY = ("weddings divorce football wine knitting cooking gardening religion dogs cats fashion marriage pregnancy tennis coffee fishing furniture astrology swimming funerals "
            "jewelry baking soccer basketball shoes cheese perfume ballet yoga pizza opera volcano tattoo honeymoon lottery hockey toothpaste").split()
# an everyday word a map does have works on, and the place that is then right
REAL = {"ai-discourse": {"knitting": "textiles", "fashion": "Image", "cooking": "Accessib"}, "urbanism": {"gardening": "green", "cooking": "Food"},
        "hn": {"baking": "Food", "cooking": "Food|Cities", "dogs": "Animals", "cats": "Animals", "fishing": "Animals"}, "hn-ml": {}, "tools-for-thought": {}}
SUBJECTS = {
    "ai-discourse": {"voice": "Voice", "robots": "Robot", "privacy": "Privacy", "education": "Students|teaching", "children": "Children", "accessibility": "Accessib", "music": "Music", "games": "Game",
                     "writing": "Writing|writing", "chips": "GPU|chips", "hiring": "hiring", "law": "Law", "art": "Art", "design tools": "[Dd]esign tools", "virtual reality": "VR|Virtual", "self-driving cars": "vehicles",
                     "mental health": "Mental|mental", "elderly": "Older", "autism": "Autism", "coding agents": "[Cc]oding", "RAG": "RAG", "evals": "[Ee]vals", "recommender systems": "Recommender",
                     "misinformation": "Misinformation", "surveillance": "Surveillance", "browser agents": "Browser", "data visualization": "visuali", "drug discovery": "drug", "payments": "payments", "energy": "energy",
                     "teachers": "Students|teaching", "drones": "Drones", "wearables": "Sensing", "loneliness": "companions", "tax": "finance", "chess": "Games"},
    "hn-ml": {"agents": "[Aa]gents|use", "chips": "Chips", "proteins": "[Pp]rotein", "robots": "Robot", "speech": "Speech", "images": "[Ii]mage", "3D": "3D", "watermarks": "Watermark", "jailbreaks": "Jailbreak",
              "privacy": "[Pp]rivacy", "weather": "weather", "chess": "chess", "mathematics": "mathematics", "copyright": "[Cc]opyright", "jobs": "Jobs", "trading": "money", "theorem proving": "Theorem", "bandits": "Bandits",
              "causal inference": "Causes", "time series": "[Tt]ime series", "graph neural networks": "Graph", "diffusion": "iffusion", "federated learning": "[Ff]ederated", "quantization": "Quantization",
              "video": "[Vv]ideo", "self-driving": "driving", "medical imaging": "Medical", "captcha": "captcha", "recommendation": "Recommendation", "RLHF": "preference", "hallucination": "allucination",
              "Gemini": "Gemini", "cancer": "Medical", "molecules": "olecule"},
    "urbanism": {"housing": "Housing", "buses": "Bus", "trains": "Train", "zoning": "Zoning", "bike lanes": "[Bb]ike lanes", "cycling": "Cycling", "e-bikes": "[Ee]-bikes", "robotaxis": "Robotaxi", "homelessness": "Homeless",
                 "climate": "Climate", "gentrification": "Housing|Neighborhood", "heritage": "Heritage", "congestion pricing": "Congestion", "walkability": "Walkab", "rents": "rents", "elections": "elections",
                 "placemaking": "Placemaking", "children": "Children", "disability": "Disab", "highways": "highway", "traffic deaths": "Traffic deaths", "Seattle": "Seattle", "Portland": "Portland", "Netherlands": "Netherlands",
                 "air pollution": "pollution", "electric vehicles": "Electric", "public space": "public space", "informal settlements": "informal", "machine learning": "Machine learning", "NIMBY": "NIMBY", "sprawl": "growth",
                 "pedestrians": "Traffic deaths|Walkab", "Amtrak": "Trains", "trees": "green"},
    "hn": {"rust": "Rust", "python": "Python", "linux": "Linux", "windows": "Windows", "fonts": "[Ff]onts", "typography": "[Ff]onts", "housing": "housing", "tariffs": "[Tt]ariffs", "satellites": "Space", "airports": "Aviation",
           "music": "[Mm]usic", "video games": "[Gg]ame", "databases": "[Dd]atabases", "postgres": "Postgres|[Dd]atabases", "git": "Git", "docker": "Containers", "electric cars": "electric cars", "nuclear": "power|Space",
           "immigration": "ICE", "hiring": "hiring", "books": "Books|books", "email": "email", "batteries": "batteries", "browsers": "Browsers", "compilers": "compilers", "mathematics": "[Mm]ath|proofs",
           "LLMs": "language models", "privacy": "privacy", "emacs": "Text editors", "cancer": "medicine", "Ukraine": "war", "DNS": "Vulnerab|DNS|[Nn]etwork", "SQL": "SQL", "Firefox": "Browsers", "CSS": "Web development", "Apple": "Apple|Mac"},
    "tools-for-thought": {"spreadsheets": "Spreadsheet", "notebooks": "notebooks", "local-first": "Local-first", "CRDT": "CRDT", "version control": "Version control", "visual programming": "Visual", "live coding": "[Ll]ive",
                          "Smalltalk": "live programming", "literate programming": "Literate", "Emacs": "editors", "vibe coding": "vibe", "Copilot": "Coding assistants", "malleable software": "Malleable", "web automation": "automation",
                          "operating system": "operating system", "HyperCard": "HyperCard", "whiteboards": "Whiteboards", "Excalidraw": "Whiteboards", "ink": "ink", "handwriting": "Handwriting|ink", "Dynamicland": "Dynamicland",
                          "creativity support tools": "reativity", "Zettelkasten": "Zettelkasten", "spaced repetition": "repetition", "Obsidian": "Obsidian", "mind maps": "mind maps", "browser tabs": "browsers", "hypertext": "hypertext",
                          "agents": "agents", "language models": "language models", "creative writing": "Writing", "knowledge workers": "Knowledge work", "interactive articles": "Interactive"}}


@pytest.mark.parametrize("area", list(SUBJECTS))
def test_everyday_words_and_the_maps_own_subjects(area):
    folder = os.path.join(A.ROOT, "corpus" if area == A.DEFAULT else f"runs/{area}")
    if not os.path.exists(os.path.join(folder, "map.json")) or (area == A.DEFAULT and not VECTORS):
        pytest.skip("not built here")
    a = A.load(area)
    wrong = {}
    for w in EVERYDAY:
        s = Q.subject(a, w)
        if s.place and not re.search(REAL[area].get(w, "^$"), s.place.name) or (s.fit == "good" and not s.place):
            wrong[w] = s.place.name if s.place else s.fit
    missed = {w: (s.place.name if s.place else None) for w, want in SUBJECTS[area].items() if not (s := Q.subject(a, w)).place or not re.search(want, s.place.name)}
    print(f"{area}: {len(EVERYDAY) - len(wrong)} of {len(EVERYDAY)} everyday words, {len(SUBJECTS[area]) - len(missed)} of {len(SUBJECTS[area])} subjects right; wrong {wrong}; missed {missed}")
    assert len(wrong) <= .06 * len(EVERYDAY), wrong
    assert len(missed) <= .12 * len(SUBJECTS[area]), missed
