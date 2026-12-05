"""leak_guard: private hosts and home folders always fail; PLACEHOLDER fails only a release."""
import pytest

import leak_guard


def test_private_strings_fail(tmp_path):
    (tmp_path / "index.html").write_text('<a href="https://box-1.tail00.ts.net:8443/pages/x/">x</a>')
    with pytest.raises(SystemExit, match="ts.net"):
        leak_guard.check([str(tmp_path)])


def test_home_folders_fail(tmp_path):
    (tmp_path / "notes.md").write_text("see /home/someone/project and /Users/someone/x")
    hits = leak_guard.scan([str(tmp_path)], leak_guard.PRIVATE)
    assert sorted(t for _, _, t in hits) == ["/Users/someone/", "/home/someone/"]


def test_placeholder_warns_then_fails_a_release(tmp_path, capsys):
    (tmp_path / "page.html").write_text("<div>TITLE IS A PLACEHOLDER</div>")
    assert leak_guard.check([str(tmp_path)]) is True
    assert "unfinished" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="PLACEHOLDER"):
        leak_guard.check([str(tmp_path)], release=True)


def test_clean_files_pass_and_binaries_are_skipped(tmp_path):
    (tmp_path / "a.json").write_text('{"url": "https://example.org/"}')
    (tmp_path / "b.png").write_bytes(b"/home/x/ in a binary")
    assert leak_guard.check([str(tmp_path)], release=True) is True
