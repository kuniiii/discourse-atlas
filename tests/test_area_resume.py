"""A cut or repeated run of an area goes on from where it was (scripts/corpus/stages.py): a text embedded before is not
embedded again, vectors another area made are reused, and a stage whose inputs are the same is skipped. The embedding
model is a stand-in; each case runs in its own Python, since stages.py reads its area when it is imported."""
import json, os, pathlib, subprocess, sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
AREA = """
area: made-up
window: {start: 2025-01-01, end: 2025-02-28}
lenses: [notes]
sources: [{id: mine, kind: frozen_jsonl, path: notes.jsonl, lens: notes, label: Notes}, {id: old, kind: frozen_jsonl, path: old.jsonl, lens: notes, label: Old, fields: {key: key}}]
text: {fields: [title], explain: {"=Fable": the model}}
embed: {kind: gemma, reuse: [{vectors: VEC, items: ITEMS, sources: [old]}]}
"""
FAKE = """
import sys, types, os, json
import numpy as np
m = types.ModuleType("embed_rich")
m.MODEL, m.PREFIX, m.model = "stand-in", "p: ", lambda threads: None
def run(model, strings, batch):
    open(os.environ["DONE"], "a").write("".join(s + "\\n" for s in strings))
    return np.array([[1.0, len(s)] for s in strings], dtype=np.float32)
m.run = run
sys.modules["embed_rich"] = m
sys.path.insert(0, sys.argv[1])
import stages
"""


def test_embed_once_reuse_and_stamps(tmp_path):
    area, out, done = tmp_path / "area", tmp_path / "out", tmp_path / "done.txt"
    area.mkdir()
    other = tmp_path / "other"
    other.mkdir()
    np.save(other / "v.npy", np.array([[0, 1], [1, 0]], dtype=np.float32))
    (other / "v.ids.json").write_text('["X1", "X2"]')
    (other / "v.json").write_text('{"model": "stand-in"}')
    (other / "items.jsonl").write_text('{"id": "X1", "key": "k:1"}\n{"id": "X2", "key": "k:2"}\n')
    (area / "area.yaml").write_text(AREA.replace("VEC", str(other / "v.npy")).replace("ITEMS", str(other / "items.jsonl")))
    (area / "old.jsonl").write_text('{"id": "o2", "key": "k:2", "title": "An old one", "date": "2025-01-05"}\n')
    notes = [{"id": f"n{n}", "title": t, "date": "2025-01-09"} for n, t in enumerate(["One", "On Fable", "A fable"])]
    (area / "notes.jsonl").write_text("\n".join(json.dumps(n) for n in notes) + "\n")
    env = {**os.environ, "DAP_AREA": "made-up", "DAP_AREA_DIR": str(area), "DAP_OUT": str(out), "DONE": str(done)}

    def run(code):
        r = subprocess.run([sys.executable, "-I", "-c", FAKE + code, str(ROOT / "scripts" / "corpus")], env=env, capture_output=True, text=True, cwd=ROOT)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-3000:]
        return r.stdout
    stages = "\nos.makedirs(stages.W, exist_ok=True)\nfor s in ('normalise', 'select', 'text', 'embed'): stages.STAGES[s]()\nprint('STAMP', stages.reads('text'))"
    first = run(stages)
    assert sorted(done.read_text().splitlines()) == ["A fable", "On Fable (the model)", "One"]    # the old one's vector is reused
    X = np.load(out / "work" / "emb-gemma.npy")
    ids = json.loads((out / "work" / "emb-gemma.ids.json").read_text())
    assert X[ids.index("old:o2")].tolist() == [1.0, 0.0]
    assert "3 to do" in first
    again = run(stages)
    assert "0 to do" in again and first.split("STAMP")[1] == again.split("STAMP")[1]
    (area / "notes.jsonl").write_text((area / "notes.jsonl").read_text() + '{"id": "n9", "title": "New", "date": "2025-02-01"}\n')
    third = run(stages)
    assert "1 to do" in third and third.split("STAMP")[1] != first.split("STAMP")[1]
