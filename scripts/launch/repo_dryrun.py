#!/usr/bin/env python3
"""Dry run of the public code repo: an allowlist copy with a fresh one-commit history, scanned, and run. Nothing is
pushed; the copy has no remote.

  python3 scripts/launch/repo_dryrun.py [--corpus corpus] [--out release/repo-dryrun]

Steps: take the tracked files that match scripts/launch/repo-allowlist.txt (labels only where MANIFEST.json says
publishable); copy them to --out with a README, CREDITS, the MIT LICENSE for the code and the data LICENCE.md; `git init` and one commit; run
release_scan.py over it; list code that reads folders the copy does not have; then run three things from the copy:
byte-compile every Python file, rebuild the data release and compare it with the one in release/, and bundle the app.
Writes release/repo-dryrun-report.json. Standard library only.
"""
import argparse, fnmatch, json, os, pathlib, re, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
import release_scan  # noqa: E402
from release_fields import RELEASE, LICENCE, MAKER, CONTACT, AFFILIATION  # noqa: E402

MIT = """MIT License

Copyright (c) 2026 Peter Kun

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""

MARK = ".dryrun-copy"
# folders of the private repo the public copy does not carry; code that opens them will not run from the copy
OUTSIDE = re.compile(r"""["'/](research|data|jev-compass|context|deploy|design|attic|sketches|proposals|site|atlas|atlas-v2|corpus/work)/""")
GIT_ENV = {"GIT_AUTHOR_NAME": "atlas dry run", "GIT_AUTHOR_EMAIL": "dryrun@example.invalid",
           "GIT_COMMITTER_NAME": "atlas dry run", "GIT_COMMITTER_EMAIL": "dryrun@example.invalid",
           "GIT_AUTHOR_DATE": "2026-12-05T00:00:00Z", "GIT_COMMITTER_DATE": "2026-12-05T00:00:00Z"}


def allowlist(path):
    inc, exc = [], []
    for line in pathlib.Path(path).read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        (exc if line.startswith("!") else inc).append(line.lstrip("!"))
    return inc, exc


def pick(tracked, inc, exc, manifest):
    keep = [f for f in tracked if any(fnmatch.fnmatch(f, g) for g in inc) and not any(fnmatch.fnmatch(f, g) for g in exc)]
    unpublishable = {f"areas/ai-discourse/labels/{k}" for k, v in manifest.get("files", {}).items() if not v.get("publishable", False)}
    left = sorted(set(keep) & unpublishable)
    return sorted(set(keep) - unpublishable), left


def git(args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env={**os.environ, **GIT_ENV})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=os.environ.get("ATLAS_CORPUS", str(ROOT / "corpus")))
    ap.add_argument("--out", default=str(ROOT / "release" / "repo-dryrun"))
    args = ap.parse_args()
    out = pathlib.Path(args.out)
    if out.exists():
        assert (out / MARK).exists(), f"{out} exists and is not a dry-run copy; not touching it"
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / MARK).write_text("made by scripts/launch/repo_dryrun.py; safe to delete\n")

    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    tracked = [t for t in tracked if t]
    inc, exc = allowlist(HERE / "repo-allowlist.txt")
    manifest = json.loads((ROOT / "areas/ai-discourse/labels/MANIFEST.json").read_text())
    files, unpub = pick(tracked, inc, exc, manifest)
    for f in files:
        (out / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / f, out / f)
    rel = ROOT / "release" / RELEASE
    (out / "LICENSE").write_text(MIT)
    for name in ("CREDITS.md", "LICENCE.md"):
        if (rel / name).exists():
            shutil.copy2(rel / name, out / name)
    (out / "README.md").write_text(
        "# Discourse Atlas\n\nA map of what AI builders and HCI research say about interfaces, products and design.\n\n"
        "- `atlas-v4/` the app: `python3 atlas-v4/build.py` bundles `src/` and `atlas.v1.json` into `index.html`.\n"
        "- `scripts/corpus/` the pipeline, stage by stage (fetch, corpus, text, embed, map, phrases, currents, names).\n"
        "- `areas/ai-discourse/labels/` the committed model answers the pipeline reads.\n"
        f"- `scripts/launch/` the data release ({RELEASE}) and the scans that guard what goes public.\n\n"
        "Fetched text is not in this repo: the pipeline fetches it again under each source's terms. Credits: CREDITS.md.\n"
        f"Licence: the code is {LICENCE['code']['name']} (LICENSE); the data release is {LICENCE['data']['name']} (LICENCE.md).\n\n"
        f"{MAKER} Corrections and takedowns: {CONTACT}. {AFFILIATION}\n")
    (out / ".gitignore").write_text("/release/\n__pycache__/\n*.pyc\n/corpus/\n.venv/\n")

    r = git(["init", "-q", "-b", "main"], out)
    assert r.returncode == 0, r.stderr
    git(["add", "-A"], out)
    r = git(["commit", "-q", "-m", "Discourse Atlas: first public commit (dry run)"], out)
    assert r.returncode == 0, r.stderr
    remotes = git(["remote"], out).stdout.split()
    assert not remotes, "the dry-run copy must have no remote"
    commits = int(git(["rev-list", "--count", "HEAD"], out).stdout.strip())
    in_git = [l for l in git(["ls-files"], out).stdout.split("\n") if l]

    findings = release_scan.scan_text(out, [out / f for f in in_git])
    reads_outside = {}
    for f in in_git:
        if f.endswith((".py", ".js")):
            hits = sorted({m.group(1) for m in OUTSIDE.finditer((out / f).read_text(errors="replace"))})
            if hits:
                reads_outside[f] = hits

    runs = {}
    bad = []
    for f in in_git:
        if f.endswith(".py"):
            try:
                compile((out / f).read_bytes(), f, "exec")
            except SyntaxError as e:
                bad.append(f"{f}: {str(e)[:200]}")
    runs["byte-compile every Python file"] = {"ok": not bad, "detail": bad or f"{sum(f.endswith('.py') for f in in_git)} files"}

    r = subprocess.run([sys.executable, "scripts/launch/build_release.py", "--corpus", args.corpus, "--out", "release/" + RELEASE],
                       cwd=out, capture_output=True, text=True)
    same = None
    if r.returncode == 0 and (rel / "manifest.json").exists():
        a = json.loads((rel / "manifest.json").read_text())["files"]
        b = json.loads((out / "release" / RELEASE / "manifest.json").read_text())["files"]
        same = sorted(k for k in a if a[k]["sha256"] == b.get(k, {}).get("sha256"))
        diff = sorted(k for k in a if k not in same)
        runs["rebuild the data release from the copy"] = {"ok": not diff, "detail": f"{len(same)} of {len(a)} files byte-identical"
                                                           + (f"; differ: {diff}" if diff else "")}
    else:
        runs["rebuild the data release from the copy"] = {"ok": False, "detail": (r.stderr or r.stdout)[-400:]}

    # build.py writes a scratch file into atlas-v4/checks/, a folder git does not keep when it is empty: give it one,
    # and say so, so the next blocker shows
    (out / "atlas-v4" / "checks").mkdir(exist_ok=True)
    r = subprocess.run([sys.executable, "atlas-v4/build.py"], cwd=out, capture_output=True, text=True)
    err = (r.stderr or "").strip().splitlines()
    runs["bundle the app from the copy"] = {
        "ok": r.returncode == 0,
        "detail": ("(atlas-v4/checks/ made by hand first) "
                   + (r.stdout.strip()[-300:] if r.returncode == 0 else (err[-1] if err else "")[:300]))}

    by_rule = {}
    for rule, path, line, ex in findings:
        by_rule.setdefault(rule, {})
        by_rule[rule][path] = by_rule[rule].get(path, 0) + 1
    report = {
        "out": str(out), "commits": commits, "remotes": remotes, "files": len(in_git),
        "bytes": sum((out / f).stat().st_size for f in in_git),
        "allowlist": {"include": inc, "exclude": exc}, "labels_left_out_unpublishable": unpub,
        "tracked_in_private_repo": len(tracked),
        "scan": {"findings": len(findings), "by_rule": by_rule,
                 "first": [dict(zip(("rule", "path", "line", "excerpt"), f)) for f in findings[:40]]},
        "reads_outside_copy": reads_outside, "runs": runs, "file_list": in_git,
    }
    (ROOT / "release").mkdir(exist_ok=True)
    (ROOT / "release" / "repo-dryrun-report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(in_git)} files, {commits} commit, no remote; scan: {len(findings)} findings in "
          f"{len({f[1] for f in findings})} files; {len(reads_outside)} files read folders the copy lacks")
    for k, v in by_rule.items():
        print(f"  {k}: {sum(v.values())} in {len(v)} files")
    for k, v in runs.items():
        print(f"  run: {k}: {'ok' if v['ok'] else 'FAILS'} ({str(v['detail'])[:160]})")


if __name__ == "__main__":
    main()
