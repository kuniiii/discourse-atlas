"""leak_guard: private hosts and home folders always fail; the placeholder marker fails only a release.
The test strings are built at run time, so this file passes the export's own scan."""
import pytest

import leak_guard

HOME, USERS, TAIL, MARK = "/ho" + "me/someone/", "/Us" + "ers/someone/", "box-1.tail00." + "ts.net", "PLACE" + "HOLDER"


def test_private_strings_fail(tmp_path):
    (tmp_path / "index.html").write_text(f'<a href="https://{TAIL}:8443/pages/x/">x</a>')
    with pytest.raises(SystemExit, match="ts.net"):
        leak_guard.check([str(tmp_path)])


def test_home_folders_fail(tmp_path):
    (tmp_path / "notes.md").write_text(f"see {HOME}project and {USERS}x")
    hits = leak_guard.scan([str(tmp_path)], leak_guard.PRIVATE)
    assert sorted(t for _, _, t in hits) == [USERS, HOME]


def test_placeholder_warns_then_fails_a_release(tmp_path, capsys):
    (tmp_path / "page.html").write_text(f"<div>TITLE IS A {MARK}</div>")
    assert leak_guard.check([str(tmp_path)]) is True
    assert "unfinished" in capsys.readouterr().out
    with pytest.raises(SystemExit, match=MARK):
        leak_guard.check([str(tmp_path)], release=True)


def test_clean_files_pass_and_binaries_are_skipped(tmp_path):
    (tmp_path / "a.json").write_text('{"url": "https://example.org/"}')
    (tmp_path / "b.png").write_bytes(HOME.encode() + b" in a binary")
    assert leak_guard.check([str(tmp_path)], release=True) is True
