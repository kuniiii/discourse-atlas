"""Tests for the release tools. Standard library only:

  python3 -m unittest scripts/launch/test_release.py -v

The fixture tests always run. The tests on the real release run when release/atlas-data-v1/manifest.json exists
(build it with build_release.py first).
"""
import csv, json, os, pathlib, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import release_scan  # noqa: E402
import repo_dryrun  # noqa: E402
from release_fields import FILES, LEFT_OUT, RIGHTS, LICENCE_OPTIONS, SIGNAL_RIGHTS  # noqa: E402

REL = ROOT / "release" / "atlas-data-v1"


class DenyFile:
    """A throwaway deny list, so the tests never read or need the private one."""
    def __enter__(self):
        self.d = tempfile.TemporaryDirectory()
        p = pathlib.Path(self.d.name) / "deny.txt"
        p.write_text("# test\nacme\\s?corp\n")
        self.old = os.environ.get("ATLAS_DENY_FILE")
        os.environ["ATLAS_DENY_FILE"] = str(p)
        return self

    def __exit__(self, *a):
        if self.old is None:
            os.environ.pop("ATLAS_DENY_FILE", None)
        else:
            os.environ["ATLAS_DENY_FILE"] = self.old
        self.d.cleanup()


def write_fixture(root, long_value=False, left_out=False):
    for name, (_, cols) in FILES.items():
        head = [c[0] for c in cols] + (["speakers"] if left_out and name == "works.csv" else [])
        with open(root / name, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(head)
            row = ["x"] * len(head)
            for i, c in enumerate(head):
                if c in ("url", "ext_url"):
                    row[i] = "https://example.org/a"
                if c == "title" and long_value:
                    row[i] = "t" * 400
                if c == "abstract":
                    row[i] = "a" * 2000          # allowed: arXiv abstracts are the one long text
            w.writerow(row)


class FieldList(unittest.TestCase):
    def test_every_column_has_a_known_rights_class(self):
        for name, (_, cols) in FILES.items():
            for col, typ, rights, desc in cols:
                self.assertIn(rights, RIGHTS, f"{name}.{col}")
                self.assertTrue(desc, f"{name}.{col}")

    def test_no_left_out_field_is_a_column(self):
        for name, (_, cols) in FILES.items():
            self.assertFalse({c[0] for c in cols} & set(LEFT_OUT), name)

    def test_model_text_is_tagged_in_the_column_name(self):
        for name, (_, cols) in FILES.items():
            for col, _, rights, _ in cols:
                if col.startswith(("name", "line")):
                    self.assertTrue(col.endswith("_by_model"), f"{name}.{col}")

    def test_licence_options_have_one_recommendation_each(self):
        for kind, opts in LICENCE_OPTIONS.items():
            self.assertEqual(sum(o["recommended"] for o in opts), 1, kind)
            for o in opts:
                self.assertTrue(o["url"].startswith("https://"))

    def test_signal_rights(self):
        self.assertEqual(SIGNAL_RIGHTS, {"hn_points": "hn", "cites": "s2"})


class Scan(unittest.TestCase):
    def test_text_scan_finds_and_masks(self):
        with DenyFile(), tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "a.py"
            host = "box.tail" + "123.t" + "s.net"
            key = "sk-ant-" + "A" * 30
            p.write_text(f"url = 'https://{host}/x'\nk = '{key}'\nwho = 'Acme Corp'\nok = 1\n")
            found = release_scan.scan_text(d)
            rules = sorted(f[0] for f in found)
            self.assertEqual(rules, ["Anthropic or OpenAI key", "deny list (employer)", "tailnet host"])
            for f in found:
                self.assertNotIn("Acme", f[3])
                self.assertNotIn(key, f[3])

    def test_missing_deny_list_is_a_finding(self):
        old = os.environ.get("ATLAS_DENY_FILE")
        os.environ["ATLAS_DENY_FILE"] = "/nonexistent/deny.txt"
        try:
            with tempfile.TemporaryDirectory() as d:
                self.assertEqual([f[0] for f in release_scan.scan_text(d)], ["deny list missing"])
        finally:
            if old is None:
                os.environ.pop("ATLAS_DENY_FILE", None)
            else:
                os.environ["ATLAS_DENY_FILE"] = old

    def test_scan_does_not_match_itself(self):
        with DenyFile():
            found = release_scan.scan_text(HERE, [HERE / "release_scan.py", HERE / "release_fields.py"])
        self.assertEqual(found, [])

    def test_a_waiver_covers_its_number_of_hits_and_no_more(self):
        w = [{"rule": "home path", "file": r"notes/.*\.md", "hits": 1, "why": "a fixture"}]
        known, new, other = ("home path", "notes/a.md", 3, "x"), ("home path", "notes/b.md", 9, "x"), ("home path", "src/a.py", 1, "x")
        self.assertEqual(release_scan.split_waived([known], w), ([], [(known, "a fixture")], []))
        open_, waived, notes = release_scan.split_waived([known, new, other], w)
        self.assertEqual((open_, waived), ([new, other], [(known, "a fixture")]))
        self.assertIn("1 more found", notes[0])
        self.assertIn("lower the number", release_scan.split_waived([], w)[2][0])

    def test_a_host_waiver_covers_only_the_text_it_names(self):
        w = [{"rule": "tailnet host", "file": r"a\.py", "context": "the bare word", "hits": 2, "why": "a fixture"}]
        word, host = ("tailnet host", "a.py", 1, "# the bare word in a note"), ("tailnet host", "a.py", 2, "url = 'https://box.example'")
        open_, waived, _ = release_scan.split_waived([word, host], w)
        self.assertEqual((open_, [f for f, _ in waived]), ([host], [word]))

    def test_waivers_that_are_refused(self):
        ok = {"rule": "home path", "file": "a", "hits": 1, "why": "a fixture"}
        for bad in ({**ok, "rule": "GitHub token"}, {**ok, "rule": "deny list (employer)"}, {**ok, "rule": "tailnet host"},
                    {**ok, "rule": "no such rule"}, {**ok, "why": ""}, {**ok, "hits": 0}):
            with tempfile.TemporaryDirectory() as d:
                p = pathlib.Path(d) / "w.json"
                p.write_text(json.dumps([bad]))
                with self.assertRaises(SystemExit, msg=str(bad)):
                    release_scan.load_waivers(p)

    def test_the_real_waivers_parse_and_the_scan_does_not_read_them_as_hits(self):
        ws = release_scan.load_waivers()
        self.assertTrue(ws)
        with DenyFile():
            self.assertEqual(release_scan.scan_text(ROOT, [release_scan.WAIVERS]), [])

    def test_data_scan_clean_fixture(self):
        with DenyFile(), tempfile.TemporaryDirectory() as d:
            write_fixture(pathlib.Path(d))
            self.assertEqual(release_scan.scan_data(d), [])

    def test_data_scan_catches_long_text_and_left_out_field(self):
        with DenyFile(), tempfile.TemporaryDirectory() as d:
            write_fixture(pathlib.Path(d), long_value=True, left_out=True)
            rules = {f[0] for f in release_scan.scan_data(d)}
            self.assertIn("value over 300 characters", rules)
            self.assertIn("left-out field present", rules)
            self.assertIn("columns differ from release_fields.py", rules)

    def test_source_words_may_name_a_social_site(self):
        with DenyFile(), tempfile.TemporaryDirectory() as d:
            write_fixture(pathlib.Path(d))
            p = pathlib.Path(d) / "arxiv_abstracts.csv"
            p.write_text("id,arxiv_id,abstract\nA1,2501.1,A study of " + "Blue" + "sky users\n")
            self.assertEqual(release_scan.scan_data(d), [])


class Allowlist(unittest.TestCase):
    def test_pick_excludes_and_drops_unpublishable(self):
        tracked = ["a/x.py", "a/y.py", "a/z.py", "areas/ai-discourse/labels/s.jsonl", "areas/ai-discourse/labels/ok.json", "b/c.py"]
        files, left = repo_dryrun.pick(tracked, ["a/*.py", "areas/ai-discourse/labels/*"], ["a/z.py"],
                                       {"files": {"s.jsonl": {"publishable": False}, "ok.json": {"publishable": True}}})
        self.assertEqual(files, ["a/x.py", "a/y.py", "areas/ai-discourse/labels/ok.json"])
        self.assertEqual(left, ["areas/ai-discourse/labels/s.jsonl"])

    def test_the_real_allowlist_parses(self):
        inc, exc = repo_dryrun.allowlist(HERE / "repo-allowlist.txt")
        self.assertIn("atlas-v4/src/*", inc)
        self.assertIn("scripts/corpus/fetch_spoken.py", exc)


@unittest.skipUnless((REL / "manifest.json").exists(), "no release built")
class RealRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = json.loads((REL / "manifest.json").read_text())

    def test_counts_agree_with_the_page(self):
        for k, v in self.m["checks"].items():
            self.assertEqual(v["release"], v["page"], k)

    def test_every_file_is_there(self):
        for name in FILES:
            self.assertTrue((REL / name).exists(), name)

    def test_scan_is_clean(self):
        if not (os.environ.get("ATLAS_DENY_FILE") or pathlib.Path("~/.config/canon-atlas/deny.txt").expanduser().exists()):
            self.skipTest("no private deny list on this machine")
        self.assertEqual(release_scan.scan_data(REL), [])

    def test_links_and_keys(self):
        with open(REL / "works.csv", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertTrue(all(r["url"].startswith("https://") for r in rows))
        prefixes = {r["key"].split(":", 1)[0] for r in rows}
        self.assertEqual(prefixes, {"arxiv", "doi", "hn", "yt", "yc", "rss"})
        twins = {r["id"]: r["twin"] for r in rows if r["twin"]}
        for a, b in twins.items():
            self.assertEqual(twins.get(b), a, a)

    def test_datapackage_names_every_column(self):
        dp = json.loads((REL / "datapackage.json").read_text())
        self.assertEqual([x["name"] for x in dp["licenses"]], ["CC-BY-NC-4.0"], "the data licence chosen on 5 Dec 2026")
        for res in dp["resources"]:
            with open(REL / res["path"], newline="") as f:
                head = next(csv.reader(f))
            self.assertEqual(head, [x["name"] for x in res["schema"]["fields"]], res["path"])


if __name__ == "__main__":
    unittest.main()
